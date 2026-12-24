"""外部工具（agent/tools/）测试：httpx MockTransport，无真实网络。

GitHub（P1）+ Tavily 搜索与网页抓取（P2，含内网地址拒绝）。
网页抓取测试用 IP 字面量地址，避免真实 DNS 查询。
"""

from __future__ import annotations

import base64

import httpx
import pytest

from app.agent.tools.github import GitHubClient, parse_repo_url
from app.core.errors import AppError


# --------------------------------------------------------------------------- #
# 仓库地址解析（SRS I3）
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("url", "owner", "repo"),
    [
        ("https://github.com/octocat/Hello-World", "octocat", "Hello-World"),
        ("https://github.com/octocat/Hello-World/", "octocat", "Hello-World"),
        ("https://github.com/user.name/repo.name", "user.name", "repo.name"),
        # SRS I3 正则的 [\w.-]+ 覆盖带点名字；粘贴克隆地址时常见的 .git 后缀剥掉
        ("https://github.com/octocat/Hello-World.git", "octocat", "Hello-World"),
    ],
)
def test_parse_repo_url_ok(url: str, owner: str, repo: str):
    assert parse_repo_url(url) == (owner, repo)


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/octocat/Hello-World",  # 必须 https
        "https://gitee.com/octocat/Hello-World",  # 仅支持 GitHub
        "https://github.com/octocat/Hello-World/tree/main",  # 不接受子路径
        "github.com/octocat/Hello-World",  # 缺协议
        "",
        "not a url",
    ],
)
def test_parse_repo_url_rejected(url: str):
    with pytest.raises(AppError) as exc_info:
        parse_repo_url(url)
    assert exc_info.value.code == 40000


def test_parse_repo_url_owner_repo():
    owner, repo = parse_repo_url("https://github.com/octocat/Hello-World/")
    assert (owner, repo) == ("octocat", "Hello-World")


# --------------------------------------------------------------------------- #
# REST 客户端（MockTransport）
# --------------------------------------------------------------------------- #
def _client(handler) -> GitHubClient:
    return GitHubClient(transport=httpx.MockTransport(handler))


def test_list_user_repos_normalizes_public_list():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/users/octocat/repos"
        assert request.url.params["sort"] == "updated"
        return httpx.Response(200, json=[{
            "name": "Hello-World", "full_name": "octocat/Hello-World",
            "description": "demo", "html_url": "https://github.com/octocat/Hello-World",
            "topics": ["demo"], "language": "Python", "stargazers_count": 42,
            "forks_count": 7, "fork": False,
            "pushed_at": "2026-01-02T03:04:05Z", "default_branch": "main",
        }])

    with _client(handler) as gh:
        repos = gh.list_user_repos("octocat", limit=20)
    assert repos == [{
        "name": "Hello-World", "full_name": "octocat/Hello-World",
        "description": "demo", "html_url": "https://github.com/octocat/Hello-World",
        "topics": ["demo"], "language": "Python", "stars": 42, "forks": 7,
        "fork": False, "pushed_at": "2026-01-02T03:04:05Z", "default_branch": "main",
    }]


def test_list_user_repos_404_maps_error():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"message": "Not Found"})

    with _client(handler) as gh:
        with pytest.raises(AppError) as exc_info:
            gh.list_user_repos("no-such-user")
    assert exc_info.value.code == 40401


def test_get_repo_ok():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/repos/octocat/Hello-World"
        return httpx.Response(200, json={
            "full_name": "octocat/Hello-World",
            "html_url": "https://github.com/octocat/Hello-World",
            "stargazers_count": 2100,
            "forks_count": 1800,
            "language": None,
            "topics": ["demo"],
            "default_branch": "master",
            "pushed_at": "2026-01-02T03:04:05Z",
        })

    with _client(handler) as gh:
        meta = gh.get_repo("octocat", "Hello-World")
    assert meta["full_name"] == "octocat/Hello-World"
    assert meta["stars"] == 2100 and meta["default_branch"] == "master"


def test_get_repo_404_maps_42201():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"message": "Not Found"})

    with _client(handler) as gh:
        with pytest.raises(AppError) as exc_info:
            gh.get_repo("octocat", "no-such-repo")
    assert exc_info.value.code == 42201  # SRS O4：仓库不存在或非公开


def test_rate_limited_403_maps_42901():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "rate limit exceeded"},
                              headers={"x-ratelimit-remaining": "0"})

    with _client(handler) as gh:
        with pytest.raises(AppError) as exc_info:
            gh.get_repo("octocat", "Hello-World")
    assert exc_info.value.code == 42901


def test_timeout_maps_50401():
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timed out")

    with _client(handler) as gh:
        with pytest.raises(AppError) as exc_info:
            gh.get_repo("octocat", "Hello-World")
    assert exc_info.value.code == 50401


def test_get_user():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/users/octocat"
        return httpx.Response(200, json={
            "login": "octocat", "name": "The Octocat", "bio": None,
            "public_repos": 8, "followers": 9000,
            "html_url": "https://github.com/octocat",
            "created_at": "2011-01-25T18:44:36Z",
        })

    with _client(handler) as gh:
        user = gh.get_user("octocat")
    assert user["login"] == "octocat" and user["public_repos"] == 8


def test_get_languages_percentage():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"Python": 900, "JavaScript": 100})

    with _client(handler) as gh:
        ratio = gh.get_languages("octocat", "Hello-World")
    assert ratio == {"Python": 90.0, "JavaScript": 10.0}


def test_get_readme_decodes_base64():
    payload = {"content": base64.b64encode("# Hello\n世界".encode()).decode(),
               "encoding": "base64", "size": 13}
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    with _client(handler) as gh:
        text = gh.get_readme("octocat", "Hello-World", max_bytes=1024)
    assert text == "# Hello\n世界"


def test_get_readme_missing_returns_none():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"message": "Not Found"})

    with _client(handler) as gh:
        assert gh.get_readme("octocat", "Hello-World", max_bytes=1024) is None


def test_list_tree_truncates():
    tree = [{"path": f"src/file{i}.py", "type": "blob", "size": 10} for i in range(10)]
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"tree": tree, "truncated": False})

    with _client(handler) as gh:
        entries = gh.list_tree("octocat", "Hello-World", "main", max_entries=5)
    assert len(entries) == 5
    assert entries[0]["path"] == "src/file0.py"


def test_read_file_decodes_and_404_none():
    content = base64.b64encode("print('hi')".encode()).decode()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/contents/missing.py"):
            return httpx.Response(404, json={"message": "Not Found"})
        return httpx.Response(200, json={"content": content, "encoding": "base64", "size": 12})

    with _client(handler) as gh:
        assert gh.read_file("octocat", "Hello-World", "main.py", max_bytes=1024) == "print('hi')"
        assert gh.read_file("octocat", "Hello-World", "missing.py", max_bytes=1024) is None


def test_get_contributions():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[
            {"sha": "a" * 40, "author": {"login": "octocat"},
             "commit": {"author": {"name": "The Octocat", "date": "2026-02-01T00:00:00Z"},
                        "message": "init"}},
            {"sha": "b" * 40, "author": None,
             "commit": {"author": {"name": "Bob", "date": "2026-01-01T00:00:00Z"},
                        "message": "fix"}},
        ])

    with _client(handler) as gh:
        result = gh.get_contributions("octocat", "Hello-World")
    assert result["count"] == 2
    assert result["authors"] == {"octocat": 1, "Bob": 1}
    assert result["last_commit_at"] == "2026-02-01T00:00:00Z"


def test_json_body_sent_with_headers():
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(200, json={})

    with GitHubClient(token="tok123", transport=httpx.MockTransport(handler)) as gh:
        gh._request("GET", "/user")
    assert seen.get("authorization") == "Bearer tok123"
    assert "intervieweragent" in seen.get("user-agent", "").lower()


# --------------------------------------------------------------------------- #
# Tavily 搜索（P2，agent/tools/search.py）
# --------------------------------------------------------------------------- #
from app.agent.tools.search import TavilySearchClient  # noqa: E402


def _search_client(handler) -> TavilySearchClient:
    return TavilySearchClient(api_key="tvly-test", transport=httpx.MockTransport(handler))


def test_search_ok_normalizes_results():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/search"
        assert request.headers["authorization"] == "Bearer tvly-test"
        import json as _json
        body = _json.loads(request.content)
        assert body["query"] == "蓝桥杯 获奖公示"
        return httpx.Response(200, json={"results": [
            {"title": "公示", "url": "https://example.com/notice", "content": "名单" * 400, "score": 0.9},
            {"title": "无地址", "content": "会被过滤"},
        ]})

    with _search_client(handler) as client:
        result = client.search("蓝桥杯 获奖公示")
    assert len(result["results"]) == 1
    item = result["results"][0]
    assert item["url"] == "https://example.com/notice"
    assert len(item["content"]) <= 500  # 摘要截断


def test_search_401_maps_42901():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"detail": "invalid key"})

    with _search_client(handler) as client:
        with pytest.raises(AppError) as exc_info:
            client.search("x")
    assert exc_info.value.code == 42901


def test_search_429_maps_42901():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="rate limited")

    with _search_client(handler) as client:
        with pytest.raises(AppError) as exc_info:
            client.search("x")
    assert exc_info.value.code == 42901


def test_search_timeout_maps_50401():
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    with _search_client(handler) as client:
        with pytest.raises(AppError) as exc_info:
            client.search("x")
    assert exc_info.value.code == 50401


# --------------------------------------------------------------------------- #
# 网页抓取（P2，agent/tools/web.py）
# --------------------------------------------------------------------------- #
from app.agent.tools.web import ensure_public_url, web_fetch  # noqa: E402
from app.config import WEB_FETCH_MAX_CHARS  # noqa: E402

PUBLIC_IP_URL = "https://93.184.216.34/page"  # IP 字面量，测试不发起真实 DNS

_HTML = """<html><head><title>示例标题</title><script>var secret = 1;</script></head>
<body><h1>标题一</h1><p>正文第一段</p>
<table><tr><td>甲</td><td>乙</td></tr></table>
<a href="/next">链接</a><a href="javascript:void(0)">坏链接</a></body></html>"""


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:8000/x",
    "http://localhost:8000/",
    "http://10.0.0.1/",
    "http://192.168.1.1/",
    "http://172.16.0.1/",
    "http://169.254.169.254/latest/meta-data/",  # 云元数据
    "http://[::1]/",
    "http://printer.local/",
    "ftp://93.184.216.34/",
    "not a url",
])
def test_web_fetch_rejects_internal_addresses(url: str):
    with pytest.raises(AppError) as exc_info:
        ensure_public_url(url)
    assert exc_info.value.code in (40000, 40401)


def test_web_fetch_extracts_text_and_links():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=_HTML, headers={"content-type": "text/html; charset=utf-8"})

    result = web_fetch(PUBLIC_IP_URL, transport=httpx.MockTransport(handler))
    assert result["url"] == PUBLIC_IP_URL
    assert result["title"] == "示例标题"
    assert "正文第一段" in result["text"]
    assert "甲 | 乙" in result["text"]  # 表格单元格分隔保留
    assert "secret" not in result["text"]  # script 被剔除
    assert "https://93.184.216.34/next" in result["links"]  # 相对链接转绝对
    assert all(not link.startswith("javascript:") for link in result["links"])


def test_web_fetch_redirect_to_internal_rejected():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"location": "http://127.0.0.1/admin"})

    with pytest.raises(AppError) as exc_info:
        web_fetch(PUBLIC_IP_URL, transport=httpx.MockTransport(handler))
    assert exc_info.value.code == 40000  # 每一跳都重新做内网校验


def test_web_fetch_redirect_followed_to_public():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/page":
            return httpx.Response(302, headers={"location": "/final"})
        return httpx.Response(200, text="<p>终点正文</p>", headers={"content-type": "text/html"})

    result = web_fetch(PUBLIC_IP_URL, transport=httpx.MockTransport(handler))
    assert result["url"] == "https://93.184.216.34/final"
    assert "终点正文" in result["text"]


def test_web_fetch_non_text_content_rejected():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"\x00\x01", headers={"content-type": "application/octet-stream"})

    with pytest.raises(AppError) as exc_info:
        web_fetch(PUBLIC_IP_URL, transport=httpx.MockTransport(handler))
    assert exc_info.value.code == 40000


def test_web_fetch_truncates_long_text():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="长" * (WEB_FETCH_MAX_CHARS + 5000),
                              headers={"content-type": "text/plain"})

    result = web_fetch(PUBLIC_IP_URL, transport=httpx.MockTransport(handler))
    assert len(result["text"]) <= WEB_FETCH_MAX_CHARS


def test_web_fetch_404_and_timeout():
    def handler_404(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="not found")

    with pytest.raises(AppError) as exc_info:
        web_fetch(PUBLIC_IP_URL, transport=httpx.MockTransport(handler_404))
    assert exc_info.value.code == 40401

    def handler_timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timed out")

    with pytest.raises(AppError) as exc_info:
        web_fetch(PUBLIC_IP_URL, transport=httpx.MockTransport(handler_timeout))
    assert exc_info.value.code == 50401
