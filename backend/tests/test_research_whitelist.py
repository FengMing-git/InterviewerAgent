"""联网核验（services/research.py）测试：白名单、隐私、预算、超时 partial、任务闭环。

Agent 用替身（不跑真实 ReAct 循环，GenericFakeChatModel 不支持 bind_tools），
LLM / GitHub / Tavily 均不发生真实调用。白名单与隐私逻辑直接测 ResearchContext
和工具闭包；任务闭环用 FakeAgent 操纵 ctx 模拟 LLM 的工具调用行为。
"""

from __future__ import annotations

import time
from typing import Any

import pytest

from app.core.errors import AppError
from app.core.security import hash_password
from app.models.orm import Interview, User
from app.services import research
from app.services.research import ResearchContext, build_research_tools, run_research

REPO_URL = "https://github.com/octocat/Hello-World"
BLOB_URL = f"{REPO_URL}/blob/main/main.py"
SEARCH_URL = "https://example.com/award-notice"

_PROFILE = {
    "basic": {"name": "张三", "school": "某大学"},
    "skills": ["Python"],
    "projects": [{"id": "P1", "name": "订单系统", "tech_stack": ["FastAPI"]}],
    "awards": [{"name": "蓝桥杯", "level": "省级"}],
    "internships": [],
}
_REPORTS = [
    {"repo": {"url": REPO_URL},
     "findings": [{"id": "F-001", "text": "main.py 实现了入口逻辑", "source_url": BLOB_URL}]}
]


# --------------------------------------------------------------------------- #
# 替身
# --------------------------------------------------------------------------- #
class StubGitHub:
    def __enter__(self):
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def get_user(self, username: str) -> dict[str, Any]:
        return {"login": username, "html_url": f"https://github.com/{username}"}

    def get_repo(self, owner: str, repo: str) -> dict[str, Any]:
        return {"full_name": f"{owner}/{repo}", "html_url": REPO_URL, "stars": 42}

    def read_file(self, owner: str, repo: str, path: str, ref: str = "", *, max_bytes: int) -> str | None:
        return "print('hi')"

    def get_contributions(self, owner: str, repo: str, *, limit: int = 30) -> dict[str, Any]:
        return {"count": 1, "authors": {"octocat": 1}}


class StubSearch:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def __enter__(self):
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def search(self, query: str, **_kwargs: Any) -> dict[str, Any]:
        self.queries.append(query)
        return {"results": [{"title": "获奖公示", "url": SEARCH_URL, "content": "名单公示"}]}


class FakeAgent:
    """invoke 时执行预设动作（模拟 LLM 调工具），不跑真实循环。"""

    def __init__(self, action: Any) -> None:
        self.action = action

    def invoke(self, inputs: Any, config: Any = None) -> dict[str, Any]:
        self.action()
        return {"messages": []}


def _tools(ctx: ResearchContext, gh: Any = None, search: Any = None) -> dict[str, Any]:
    return {t.name: t for t in build_research_tools(ctx, gh or StubGitHub(), search or StubSearch())}


def _item(url: str, status: str = "verified") -> dict[str, Any]:
    return {"claim": "获得蓝桥杯省级奖", "status": status,
            "evidence": [{"url": url, "title": "公示", "snippet": "名单"}],
            "note": "公示名单可查", "risk_level": "medium"}


# --------------------------------------------------------------------------- #
# 来源白名单（Plan §6.2 核心纪律）
# --------------------------------------------------------------------------- #
def test_save_rejects_url_outside_whitelist():
    ctx = ResearchContext()
    message = ctx.save_item(_item("https://evil.example.com/fake"))
    assert "白名单" in message and "拒绝写入" in message
    assert ctx.items == []


def test_save_accepts_tool_returned_url():
    ctx = ResearchContext()
    ctx.register_urls({"results": [{"url": SEARCH_URL, "title": "t", "content": "c"}]})
    message = ctx.save_item(_item(SEARCH_URL + "/"))  # 尾斜杠归一化后命中
    assert message.startswith("已保存")
    assert len(ctx.items) == 1


def test_seed_urls_from_repos_and_findings():
    ctx = ResearchContext(seed_urls=[REPO_URL, BLOB_URL])
    assert ctx.save_item(_item(REPO_URL)).startswith("已保存")
    assert ctx.save_item(_item(BLOB_URL)).startswith("已保存")


def test_items_capped_at_max():
    from app.config import VERIFICATION_ITEMS_MAX

    ctx = ResearchContext(seed_urls=[REPO_URL])
    for _ in range(VERIFICATION_ITEMS_MAX):
        assert ctx.save_item(_item(REPO_URL)).startswith("已保存")
    assert "上限" in ctx.save_item(_item(REPO_URL))
    assert len(ctx.items) == VERIFICATION_ITEMS_MAX


def test_invalid_status_rejected():
    ctx = ResearchContext(seed_urls=[REPO_URL])
    assert "格式不合法" in ctx.save_item(_item(REPO_URL, status="maybe"))
    assert ctx.items == []


def test_verified_requires_evidence_unverifiable_does_not():
    ctx = ResearchContext()
    assert "必须附证据" in ctx.save_item(
        {"claim": "x", "status": "verified", "evidence": []}
    )
    assert ctx.save_item(
        {"claim": "x", "status": "unverifiable", "evidence": [], "note": "来源无法访问"}
    ).startswith("已保存")


# --------------------------------------------------------------------------- #
# 隐私：检索词过滤
# --------------------------------------------------------------------------- #
def test_query_with_candidate_name_blocked():
    ctx = ResearchContext(forbidden_names=["张三"])
    assert "姓名" in ctx.check_query("张三 蓝桥杯 获奖")
    assert ctx.check_query("蓝桥杯 获奖公示") is None


def test_query_with_phone_or_email_blocked():
    ctx = ResearchContext()
    assert "电话" in ctx.check_query("查询 13800138000")
    assert "邮箱" in ctx.check_query("联系 zhangsan@example.com")
    assert ctx.check_query("FastAPI 缓存最佳实践") is None


def test_web_search_tool_blocks_privacy_before_call():
    ctx = ResearchContext(forbidden_names=["张三"])
    search = StubSearch()
    tools = _tools(ctx, search=search)
    message = tools["web_search"].invoke({"query": "张三 实习经历"})
    assert "拦截" in message
    assert search.queries == []  # 未发生外部调用
    assert ctx.tool_calls == 0


# --------------------------------------------------------------------------- #
# 工具闭包：白名单收集 / 错误文案 / 预算
# --------------------------------------------------------------------------- #
def test_search_tool_registers_urls_then_save_passes():
    ctx = ResearchContext()
    tools = _tools(ctx)
    result = tools["web_search"].invoke({"query": "蓝桥杯 获奖公示"})
    assert SEARCH_URL in result
    assert tools["save_verification_item"].invoke(_item(SEARCH_URL)).startswith("已保存")


def test_github_tool_registers_urls():
    ctx = ResearchContext()
    tools = _tools(ctx)
    tools["github_get_repo"].invoke({"repo_url": REPO_URL})
    assert ctx.save_item(_item(REPO_URL)).startswith("已保存")


def test_tool_error_returned_as_text():
    class FailGitHub(StubGitHub):
        def get_repo(self, owner: str, repo: str) -> dict[str, Any]:
            raise AppError(42201, "仓库不存在或不是公开仓库", status=422)

    ctx = ResearchContext()
    tools = _tools(ctx, gh=FailGitHub())
    message = tools["github_get_repo"].invoke({"repo_url": REPO_URL})
    assert message.startswith("工具调用失败")
    assert ctx.items == []


def test_retrieval_budget_exhausted():
    from app.config import RESEARCH_MAX_TOOL_CALLS

    ctx = ResearchContext()
    tools = _tools(ctx)
    for _ in range(RESEARCH_MAX_TOOL_CALLS):
        assert "用尽" not in tools["web_search"].invoke({"query": "技术词"})
    message = tools["web_search"].invoke({"query": "技术词"})
    assert "用尽" in message and ctx.budget_exhausted
    # save 是本地写入，不占外部检索预算
    ctx.register_urls({"url": SEARCH_URL})
    assert tools["save_verification_item"].invoke(_item(SEARCH_URL)).startswith("已保存")


# --------------------------------------------------------------------------- #
# run_research 任务闭环（db 夹具）
# --------------------------------------------------------------------------- #
def _setup_interview(db, *, status: str = "initializing") -> int:
    user = User(username=f"rs{int(time.time() * 1000) % 100000:05d}",
                password_hash=hash_password("password123"))
    db.add(user)
    db.commit()
    interview = Interview(
        user_id=user.id, status=status, profile=_PROFILE,
        repo_urls=[REPO_URL], project_reports=_REPORTS,
    )
    db.add(interview)
    db.commit()
    return interview.id


@pytest.fixture()
def patched_research(monkeypatch):
    """替换 LLM / 外部客户端 / Agent 构建 / 第二批追加，返回记录器。"""
    from types import SimpleNamespace

    calls: list[str] = []
    monkeypatch.setattr(research, "get_llm", lambda *a, **k: None)
    monkeypatch.setattr(research, "default_client", lambda: StubGitHub())
    monkeypatch.setattr(research, "default_search_client", lambda: StubSearch())
    monkeypatch.setattr(
        "app.services.interviewer_init.maybe_append_stage4",
        lambda iid: calls.append("append"),
    )
    return SimpleNamespace(calls=calls, monkeypatch=monkeypatch)


def _patch_agent(monkeypatch, action: Any) -> None:
    monkeypatch.setattr(research, "_build_agent", lambda llm, tools, ctx: FakeAgent(lambda: action(ctx)))


def test_run_research_done_and_triggers_append(db, patched_research):
    interview_id = _setup_interview(db)
    _patch_agent(patched_research.monkeypatch,
                 lambda ctx: ctx.save_item(_item(REPO_URL)))

    run_research(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.research_status == "done"
    assert interview.verification_items[0]["id"] == "C-001"
    assert interview.verification_items[0]["status"] == "verified"
    assert patched_research.calls == ["append"]  # 完成后触发第二批方向


def test_run_research_timeout_keeps_items_partial(db, patched_research):
    interview_id = _setup_interview(db)
    patched_research.monkeypatch.setattr(research, "RESEARCH_TIMEOUT", 0.2)

    def slow_action(ctx: ResearchContext) -> None:
        ctx.save_item(_item(REPO_URL))
        time.sleep(1.0)  # 超过整体超时

    _patch_agent(patched_research.monkeypatch, slow_action)

    run_research(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.research_status == "partial"
    assert len(interview.verification_items) == 1  # 已保存条目保留
    assert any("超时" in w["message"] for w in interview.warnings)


def test_run_research_error_with_items_partial(db, patched_research):
    interview_id = _setup_interview(db)

    def broken_action(ctx: ResearchContext) -> None:
        ctx.save_item(_item(REPO_URL))
        raise RuntimeError("llm boom")

    _patch_agent(patched_research.monkeypatch, broken_action)

    run_research(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.research_status == "partial"
    assert len(interview.verification_items) == 1


def test_run_research_no_items_failed(db, patched_research):
    interview_id = _setup_interview(db)
    _patch_agent(patched_research.monkeypatch, lambda ctx: None)

    run_research(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.research_status == "failed"
    assert interview.verification_items is None
    assert any("未能生成" in w["message"] for w in interview.warnings)


def test_run_research_retry_clears_old_stage4(db, patched_research):
    interview_id = _setup_interview(db, status="ready")
    db.expire_all()
    interview = db.get(Interview, interview_id)
    interview.directions = [
        {"id": "Q-001", "stage": 2, "topic": "旧方向", "evidence_ids": ["F-001"],
         "priority": 2, "state": "pending", "followups_used": 0},
        {"id": "Q-002", "stage": 4, "topic": "旧挑战方向", "evidence_ids": ["C-001"],
         "priority": 1, "state": "pending", "followups_used": 0},
    ]
    db.commit()
    _patch_agent(patched_research.monkeypatch, lambda ctx: ctx.save_item(_item(REPO_URL)))

    run_research(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.research_status == "done"
    assert [d["stage"] for d in interview.directions] == [2]  # 旧第 4 阶段方向被清理待重建