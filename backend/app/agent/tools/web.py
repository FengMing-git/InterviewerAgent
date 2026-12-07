"""网页抓取工具（Plan §3：agent/tools/web.py；模块 M14 的一部分）。

``web_fetch(url)`` 抓取公开网页并抽取正文（stdlib HTMLParser，不引入 bs4）：
  * 拒绝内网 / 本地地址（SSRF 防护）：scheme 仅 http/https；主机名解析出的
    所有 IP 必须是公网地址（is_global），localhost / .local 等直接拒绝；
  * 重定向手动跟随（最多 WEB_FETCH_MAX_REDIRECTS 跳），每一跳都重新做
    内网校验，防止「公网 URL 302 到内网」绕过；
  * 只接受文本类内容（text/*、json、xml/xhtml），下载与正文都有上限；
  * 返回 {url(最终地址), title, text, links}，links 是页面里的绝对链接
    （供核验 Agent 的来源白名单收集与进一步抓取）。

说明：DNS 校验与请求之间存在理论上的 rebinding 窗口（课设阶段接受该风险，
生产化可改为按已校验 IP 直连 + Host 头）。
"""

from __future__ import annotations

import ipaddress
import re
import socket
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

from app.config import (
    HTTP_TIMEOUT,
    WEB_FETCH_MAX_BYTES,
    WEB_FETCH_MAX_CHARS,
    WEB_FETCH_MAX_REDIRECTS,
    settings,
)
from app.core.errors import NOT_FOUND, PARAM_INVALID, UPSTREAM_TIMEOUT, AppError
from app.core.logger import get_logger

log = get_logger(__name__)

_BLOCKED_HOST_SUFFIXES = (".local", ".internal", ".localhost", ".lan")
_TEXT_CONTENT_TYPES = ("text/", "application/json", "application/xml", "application/xhtml+xml")
_MAX_LINKS = 30  # 返回给 LLM 的页面链接数上限


# --------------------------------------------------------------------------- #
# SSRF 防护
# --------------------------------------------------------------------------- #
def ensure_public_url(url: str) -> None:
    """校验 URL 指向公网地址；内网 / 本地 / 非法 scheme 一律抛 AppError(40000)。"""
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        raise AppError(PARAM_INVALID, f"拒绝访问：仅支持 http/https 地址（{url[:80]}）")
    host = parsed.hostname
    if not host:
        raise AppError(PARAM_INVALID, "拒绝访问：URL 缺少主机名")
    lowered = host.lower()
    if lowered == "localhost" or lowered.endswith(_BLOCKED_HOST_SUFFIXES):
        raise AppError(PARAM_INVALID, f"拒绝访问内网/本地地址：{host}")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80),
                                   proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise AppError(NOT_FOUND, f"域名无法解析：{host}", status=404) from exc
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global or ip.is_multicast:
            raise AppError(PARAM_INVALID, f"拒绝访问内网/本地地址：{host} → {ip}")


# --------------------------------------------------------------------------- #
# HTML 正文抽取（stdlib HTMLParser）
# --------------------------------------------------------------------------- #
class _TextExtractor(HTMLParser):
    """抽正文：跳过 script/style 等；块级标签换行；表格单元格用 | 分隔；收集链接。"""

    _SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
    _BLOCK_TAGS = {"p", "div", "br", "li", "tr", "section", "article", "header", "footer",
                   "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "table"}
    _CELL_TAGS = {"td", "th"}

    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self._base_url = base_url
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag == "title":
            self._in_title = True
        elif tag in self._BLOCK_TAGS:
            self.text_parts.append("\n")
        elif tag in self._CELL_TAGS:
            self.text_parts.append(" | ")
        elif tag == "a" and len(self.links) < _MAX_LINKS:
            href = dict(attrs).get("href")
            if href and not href.startswith(("#", "javascript:", "mailto:")):
                self.links.append(urljoin(self._base_url, href))

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if tag == "title":
            self._in_title = False
        elif tag in self._BLOCK_TAGS:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title and not self._skip_depth:
            self.title_parts.append(data)
        elif not self._skip_depth:
            self.text_parts.append(data)


def _collapse(text: str) -> str:
    """压缩空白：行内空白归一为单空格，连续空行归一为单换行。"""
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    return re.sub(r"\n{2,}", "\n", text).strip()


# --------------------------------------------------------------------------- #
# 对外接口
# --------------------------------------------------------------------------- #
def web_fetch(
    url: str,
    *,
    timeout: float = HTTP_TIMEOUT,
    proxy: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    """抓取网页正文。返回 {url, title, text, links}；失败抛 AppError。

    transport 供测试注入 MockTransport；proxy 缺省取 .env 配置。
    """
    current = url
    # 测试注入 transport 时不套用默认代理（避免 MockTransport 被代理旁路）
    if transport is None and proxy is None:
        proxy = settings.proxy_url
    with httpx.Client(
        timeout=timeout,
        proxy=proxy,
        transport=transport,
        follow_redirects=False,  # 手动跟随，每跳重新做内网校验
        headers={"User-Agent": "InterviewerAgent/0.1 (course project; public-page fetch)"},
    ) as client:
        for _ in range(WEB_FETCH_MAX_REDIRECTS + 1):
            ensure_public_url(current)
            try:
                response = client.get(current)
            except httpx.TimeoutException as exc:
                raise AppError(UPSTREAM_TIMEOUT, f"网页抓取超时：{current[:80]}", status=504) from exc
            except httpx.HTTPError as exc:
                raise AppError(UPSTREAM_TIMEOUT, f"网页抓取失败：{exc}", status=504) from exc

            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location:
                    raise AppError(50000, "网页重定向缺少 Location 头", status=502)
                current = urljoin(current, location)
                continue
            if response.status_code >= 400:
                raise AppError(
                    NOT_FOUND if response.status_code == 404 else 50000,
                    f"网页返回 HTTP {response.status_code}：{current[:80]}",
                    status=404 if response.status_code == 404 else 502,
                )
            break
        else:
            raise AppError(50000, f"网页重定向超过 {WEB_FETCH_MAX_REDIRECTS} 跳", status=502)

    content_type = response.headers.get("content-type", "").lower()
    if content_type and not any(content_type.startswith(t) for t in _TEXT_CONTENT_TYPES):
        raise AppError(PARAM_INVALID, f"不支持的内容类型：{content_type.split(';')[0]}")

    raw = response.content[:WEB_FETCH_MAX_BYTES]
    encoding = response.charset_encoding or "utf-8"
    html = raw.decode(encoding, errors="replace")

    if "html" in content_type or not content_type:
        extractor = _TextExtractor(current)
        extractor.feed(html)
        extractor.close()
        title = _collapse("".join(extractor.title_parts))[:200]
        text = _collapse("".join(extractor.text_parts))
        links = extractor.links
    else:
        title, text, links = "", _collapse(html), []

    return {
        "url": current,
        "title": title,
        "text": text[:WEB_FETCH_MAX_CHARS],
        "links": links,
    }