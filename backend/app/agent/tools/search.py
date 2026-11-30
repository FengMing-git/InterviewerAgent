"""Tavily 联网搜索工具（Plan §3：agent/tools/search.py；模块 M14 的一部分）。

实现说明：直接走 Tavily REST API（httpx 同步），与 GitHubClient 同款纪律——
统一超时 / 错误码映射 / 代理 / MockTransport 可注入（Plan §10 test_tools 要求
httpx mock）。langchain-tavily 的 TavilySearch 内部走 requests，无法套用本项目
的 httpx 测试与错误映射体系，故这里做等价直连封装。

错误映射（与 github.py 一致）：
  * 401/403（key 无效或受限）/ 429 → 42901
  * 网络超时 / 连接失败 → 50401
  * 其它上游错误 → 50000（HTTP 502）

隐私纪律：检索词由调用方（核验 Agent）负责过滤个人信息，本模块只做传输。
"""

from __future__ import annotations

from typing import Any

import httpx

from app.config import HTTP_TIMEOUT, SEARCH_MAX_RESULTS, settings
from app.core.errors import RATE_LIMIT, UPSTREAM_TIMEOUT, AppError
from app.core.logger import get_logger

log = get_logger(__name__)

TAVILY_API_BASE = "https://api.tavily.com"
SEARCH_SNIPPET_MAX_CHARS = 500  # 单条结果摘要送入 LLM 的字符上限


class TavilySearchClient:
    """Tavily /search 的最小封装（同步 httpx）。"""

    def __init__(
        self,
        api_key: str = "",
        *,
        timeout: float = HTTP_TIMEOUT,
        proxy: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=TAVILY_API_BASE,
            headers={
                "Authorization": f"Bearer {api_key or settings.tavily_api_key}",
                "User-Agent": "InterviewerAgent/0.1 (course project)",
            },
            timeout=timeout,
            proxy=proxy,
            transport=transport,  # 测试注入 MockTransport
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> TavilySearchClient:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def search(self, query: str, *, max_results: int = SEARCH_MAX_RESULTS) -> dict[str, Any]:
        """联网搜索，返回归一化结果 {results: [{title, url, content}]}。"""
        try:
            response = self._client.post(
                "/search",
                json={
                    "query": query,
                    "max_results": max_results,
                    "search_depth": "basic",
                    "topic": "general",
                    "include_answer": False,
                },
            )
        except httpx.TimeoutException as exc:
            raise AppError(UPSTREAM_TIMEOUT, f"Tavily 搜索超时：{query[:50]}", status=504) from exc
        except httpx.HTTPError as exc:
            raise AppError(UPSTREAM_TIMEOUT, f"Tavily 搜索失败：{exc}", status=504) from exc

        if response.status_code in (401, 403, 429):
            raise AppError(
                RATE_LIMIT,
                "Tavily 接口受限（API Key 无效或配额不足），请稍后重试",
                status=429,
            )
        if response.status_code >= 400:
            raise AppError(
                50000,
                f"Tavily 接口错误（HTTP {response.status_code}）：{response.text[:200]}",
                status=502,
            )

        data = response.json()
        results = [
            {
                "title": item.get("title"),
                "url": item.get("url"),
                "content": (item.get("content") or "")[:SEARCH_SNIPPET_MAX_CHARS],
            }
            for item in data.get("results") or []
            if item.get("url")
        ]
        return {"results": results}


def default_search_client() -> TavilySearchClient:
    """按 .env 配置（key / 代理）构造客户端。"""
    return TavilySearchClient(proxy=settings.proxy_url)