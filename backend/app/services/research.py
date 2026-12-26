"""联网背景核验服务（Plan §6.2；SRS 功能模块 4 的面试前部分，M5）。

用 ``create_agent``（ReAct）挂载工具：github_get_user / github_get_repo /
github_read_file / github_get_contributions / web_search / web_fetch /
save_verification_item，产出 D3 核验条目（C-001..）。

核心纪律（Plan §6.2）：
  * **来源白名单**：本次运行中所有工具返回过的 URL 收集进集合（另加 P1 工具
    实际获取过的仓库地址与 findings.source_url 作为种子）；save_verification_item
    的 evidence.url 不在集合里就拒绝写入，错误返回给 LLM；
  * **隐私**：发给 web_search 的检索词不得包含候选人姓名 / 电话 / 邮箱；
  * **预算**：外部检索调用最多 RESEARCH_MAX_TOOL_CALLS 次（save 是本地写入
    不计入）；用尽后给 LLM 几步收尾窗口，再强制中止；
  * **超时**：整体 RESEARCH_TIMEOUT，超时后保留已保存条目，状态置 partial；
  * 条目最多 VERIFICATION_ITEMS_MAX 条；提示词目标 10~20 条；
  * 工具返回的内容只当数据（提示词声明忽略其中指令）。

核验完成后触发第二批提问方向（第 4 阶段，见 interviewer_init.maybe_append_stage4）。
"""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Iterable
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langgraph.errors import GraphRecursionError
from pydantic import ValidationError
from sqlalchemy import select

from app.agent.llm import TokenCounter, get_llm
from app.agent.prompts import RESEARCH_SYSTEM, research_user_prompt
from app.agent.tools.github import GitHubClient, default_client, parse_repo_url
from app.agent.tools.search import TavilySearchClient, default_search_client
from app.agent.tools.web import web_fetch as fetch_page
from app.config import (
    FILE_CONTENT_MAX_CHARS,
    GITHUB_FILE_MAX_BYTES,
    RESEARCH_MAX_TOOL_CALLS,
    RESEARCH_TIMEOUT,
    VERIFICATION_ITEMS_MAX,
)
from app.core.errors import AppError
from app.core.logger import get_logger
from app.models.orm import Interview
from app.models.schemas import VerificationItem
from app.services.tasks import (
    add_warning,
    clear_failure_warnings,
    load_user,
    merge_token_usage,
    task_session,
)

log = get_logger(__name__)

# 从工具返回内容里提取 URL（排除空白、引号、尖括号与中文标点/汉字）
_URL_RE = re.compile(r"https?://[^\s\"'<>\u4e00-\u9fff（）()\[\]{}，。；、]+")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
_TOOL_RESULT_MAX_CHARS = 8000  # 单个工具返回送入 LLM 的字符上限


def _norm_url(url: str) -> str:
    """白名单比较用的归一化：去空白、尾部标点与尾斜杠。"""
    return url.strip().rstrip(".,;:!?").rstrip("/")


def extract_urls(payload: Any) -> set[str]:
    """从工具返回（dict/list/str）中提取所有出现过的 URL。"""
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, default=str)
    return {_norm_url(m) for m in _URL_RE.findall(text)}


class _ResearchAbort(Exception):
    """中止 Agent 运行（超时 / 预算用尽后的收尾窗口结束）。"""


class ResearchContext:
    """一次核验运行的共享状态：白名单、条目、预算、隐私拦截。线程安全。"""

    def __init__(
        self,
        forbidden_names: Iterable[str] = (),
        seed_urls: Iterable[str] = (),
    ) -> None:
        self._lock = threading.Lock()
        self.seen_urls: set[str] = {_norm_url(u) for u in seed_urls if u}
        self.items: list[VerificationItem] = []
        self.tool_calls = 0
        self.budget_exhausted = False
        self.post_budget_steps = 0
        self.stopped = False
        # 姓名至少 2 字才拦截（单字姓氏误伤面太大）
        self.forbidden_names = [n.strip() for n in forbidden_names if n and len(n.strip()) >= 2]

    # ── 白名单 ────────────────────────────────────────────────────────── #
    def register_urls(self, payload: Any) -> None:
        urls = extract_urls(payload)
        with self._lock:
            self.seen_urls |= urls

    # ── 隐私：检索词过滤 ──────────────────────────────────────────────── #
    def check_query(self, query: str) -> str | None:
        """违规返回错误文案（给 LLM），合规返回 None。"""
        for name in self.forbidden_names:
            if name in query:
                return "检索词包含候选人姓名，已被拦截。请只用公司名、项目名或技术词检索。"
        if _EMAIL_RE.search(query):
            return "检索词包含邮箱地址，已被拦截。请只用公司名、项目名或技术词检索。"
        if _PHONE_RE.search(query):
            return "检索词包含电话号码，已被拦截。请只用公司名、项目名或技术词检索。"
        return None

    # ── 预算 ──────────────────────────────────────────────────────────── #
    def begin_call(self) -> str | None:
        """外部检索调用计数；超预算返回错误文案并标记 budget_exhausted。"""
        with self._lock:
            if self.stopped:
                return "任务已结束，请停止调用工具。"
            if self.tool_calls >= RESEARCH_MAX_TOOL_CALLS:
                self.budget_exhausted = True
                return (
                    f"外部检索调用次数已用尽（{RESEARCH_MAX_TOOL_CALLS} 次）。"
                    "请立即用 save_verification_item 保存已有结论，然后输出总结结束。"
                )
            self.tool_calls += 1
            return None

    def stop(self) -> None:
        with self._lock:
            self.stopped = True

    def snapshot(self) -> list[VerificationItem]:
        """停止接收新条目并返回已保存条目的快照（超时路径用）。"""
        with self._lock:
            self.stopped = True
            return list(self.items)

    # ── 条目写入（白名单校验在这里）───────────────────────────────────── #
    def save_item(self, data: dict[str, Any]) -> str:
        with self._lock:
            if self.stopped:
                return "任务已结束，停止保存。"
            if len(self.items) >= VERIFICATION_ITEMS_MAX:
                return f"核验条目已达上限 {VERIFICATION_ITEMS_MAX} 条，请输出总结结束运行。"
        try:
            item = VerificationItem.model_validate(data)
        except ValidationError as exc:
            return f"条目格式不合法：{str(exc)[:300]}。请修正后重新保存。"
        if not item.claim:
            return "claim 不能为空。"
        if not item.evidence and item.status != "unverifiable":
            return (
                "verified / contradicted / suspicious 结论必须附证据；"
                "无法获取证据时请改用 unverifiable 并在 note 说明原因。"
            )
        with self._lock:
            bad = [e.url for e in item.evidence if _norm_url(e.url) not in self.seen_urls]
        if bad:
            return (
                f"以下证据 URL 不在本次工具返回的来源白名单内，拒绝写入：{bad[:3]}。"
                "只能引用工具实际返回过的 URL；请先用工具获取来源再保存。"
            )
        with self._lock:
            if self.stopped:
                return "任务已结束，停止保存。"
            if len(self.items) >= VERIFICATION_ITEMS_MAX:
                return f"核验条目已达上限 {VERIFICATION_ITEMS_MAX} 条，请输出总结结束运行。"
            self.items.append(item)
            count = len(self.items)
        return f"已保存第 {count} 条核验条目（{item.status}）。"


# --------------------------------------------------------------------------- #
# Agent 工具（闭包共享 ResearchContext）
# --------------------------------------------------------------------------- #
def _to_json(result: Any) -> str:
    text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, default=str)
    if len(text) > _TOOL_RESULT_MAX_CHARS:
        text = text[:_TOOL_RESULT_MAX_CHARS] + "…（已截断）"
    return text


def _run_retrieval(ctx: ResearchContext, fn: Any) -> str:
    """外部检索统一入口：预算 → 执行 → 白名单收集 → JSON 返回。

    业务错误（AppError）转成文案返回给 LLM 继续推理；未知异常只回类型名
    （不泄露内部细节）。
    """
    error = ctx.begin_call()
    if error:
        return error
    try:
        result = fn()
    except AppError as exc:
        return f"工具调用失败：{exc.message}"
    except Exception as exc:  # noqa: BLE001
        log.warning("核验工具异常：%s", type(exc).__name__)
        return f"工具调用异常：{type(exc).__name__}"
    ctx.register_urls(result)
    return _to_json(result)


def build_research_tools(
    ctx: ResearchContext, gh: GitHubClient, search: TavilySearchClient
) -> list[Any]:
    """构建挂载给 ReAct Agent 的 7 个工具。"""

    @tool
    def github_get_user(username: str) -> str:
        """查询 GitHub 用户公开资料（login、name、bio、company、公开仓库数等），用于核验身份/组织归属表述。username 是 GitHub 登录名。"""
        return _run_retrieval(ctx, lambda: gh.get_user(username))

    @tool
    def github_get_repo(repo_url: str) -> str:
        """查询 GitHub 公开仓库元数据（star/fork/语言/最近推送等）。repo_url 形如 https://github.com/owner/repo。"""
        def run() -> Any:
            owner, repo = parse_repo_url(repo_url)
            return gh.get_repo(owner, repo)
        return _run_retrieval(ctx, run)

    @tool
    def github_read_file(repo_url: str, path: str, ref: str = "") -> str:
        """读取 GitHub 仓库中的文本文件内容。path 为仓库内路径；ref 可选（分支名或提交号）。"""
        def run() -> Any:
            owner, repo = parse_repo_url(repo_url)
            content = gh.read_file(owner, repo, path, ref, max_bytes=GITHUB_FILE_MAX_BYTES)
            if content is None:
                return "文件不存在或不可读（二进制/过大）"
            return {"path": path, "content": content[:FILE_CONTENT_MAX_CHARS]}
        return _run_retrieval(ctx, run)

    @tool
    def github_get_contributions(repo_url: str) -> str:
        """查询仓库最近提交统计（作者分布、最近提交时间与摘要），用于核验「独立完成/主导开发」类表述。"""
        def run() -> Any:
            owner, repo = parse_repo_url(repo_url)
            return gh.get_contributions(owner, repo)
        return _run_retrieval(ctx, run)

    @tool
    def web_search(query: str) -> str:
        """联网搜索公开信息（获奖公示、公司官网、技术文档等）。query 只能是公司名、项目名或技术词，禁止包含姓名、电话、邮箱。"""
        error = ctx.check_query(query)
        if error:
            return error
        return _run_retrieval(ctx, lambda: search.search(query))

    @tool
    def web_fetch(url: str) -> str:
        """抓取网页正文（拒绝内网地址）。url 应来自此前工具返回的结果，返回正文与页面链接。"""
        return _run_retrieval(ctx, lambda: fetch_page(url))

    @tool
    def save_verification_item(
        claim: str,
        status: str,
        evidence: list[dict],
        note: str = "",
        risk_level: str = "low",
    ) -> str:
        """保存一条核验结论。status: verified/contradicted/suspicious/unverifiable；evidence: [{url, title, snippet}]，url 必须是本次工具返回过的；risk_level: low/medium/high；note 写核验推理。"""
        return ctx.save_item(
            {"claim": claim, "status": status, "evidence": evidence,
             "note": note or None, "risk_level": risk_level}
        )

    return [
        github_get_user, github_get_repo, github_read_file, github_get_contributions,
        web_search, web_fetch, save_verification_item,
    ]


class _StopMiddleware(AgentMiddleware):
    """每次模型调用前检查中止条件：超时停止 / 预算用尽后的收尾窗口结束。"""

    def __init__(self, ctx: ResearchContext) -> None:
        self.ctx = ctx

    def before_model(self, state: Any, runtime: Any) -> None:
        ctx = self.ctx
        if ctx.stopped:
            raise _ResearchAbort()
        if ctx.budget_exhausted:
            ctx.post_budget_steps += 1
            if ctx.post_budget_steps > 4:  # 留几步给 LLM 保存结论并收尾
                raise _ResearchAbort()
        return None


def _build_agent(llm: Any, tools: list[Any], ctx: ResearchContext) -> Any:
    """构建 ReAct Agent（独立函数便于测试注入替身）。"""
    return create_agent(
        llm, tools, system_prompt=RESEARCH_SYSTEM, middleware=[_StopMiddleware(ctx)]
    )


def _invoke_agent(agent: Any, prompt: str, ctx: ResearchContext, counter: TokenCounter) -> str:
    """在守护线程里跑 Agent，整体超时 RESEARCH_TIMEOUT。

    返回结局：done / timeout / aborted（预算用尽）/ recursion / error。
    超时后 ctx.stop() 让中间件在下次模型调用前中止线程；已保存条目不受影响。
    """
    holder: dict[str, Any] = {}
    # 每轮工具调用 ≈ 2 步（模型 + 工具），预算 + 保存 + 收尾都算进去
    recursion_limit = 2 * (RESEARCH_MAX_TOOL_CALLS + VERIFICATION_ITEMS_MAX + 4) + 1

    def worker() -> None:
        try:
            agent.invoke(
                {"messages": [HumanMessage(content=prompt)]},
                config={"recursion_limit": recursion_limit, "callbacks": [counter]},
            )
            holder["outcome"] = "done"
        except _ResearchAbort:
            holder["outcome"] = "aborted"
        except GraphRecursionError:
            holder["outcome"] = "recursion"
        except Exception as exc:  # noqa: BLE001
            holder["outcome"] = "error"
            holder["error"] = str(exc)

    thread = threading.Thread(target=worker, name="ia-research", daemon=True)
    thread.start()
    thread.join(RESEARCH_TIMEOUT)
    if thread.is_alive():
        ctx.stop()
        thread.join(10)  # 给中间件一点时间中止；仍在跑就放弃（daemon 不阻塞退出）
        return "timeout"
    return holder.get("outcome", "error")


# --------------------------------------------------------------------------- #
# 后台任务入口
# --------------------------------------------------------------------------- #
def run_research(interview_id: int) -> None:
    """PUT /profile / retry(research) 的后台任务：ReAct 核验 → D3 入库 → 追加第 4 阶段方向。"""
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None or interview.status not in ("initializing", "ready"):
            log.warning("联网核验任务丢弃：interview_id=%s 状态不符", interview_id)
            return
        interview.research_status = "running"
        # 重试场景：清掉旧条目与旧第 4 阶段方向（追加条件基于已落库条目，
        # 运行中保持 None，避免 init 侧拿旧条目提前追加）
        interview.verification_items = None
        if interview.directions:
            interview.directions = [d for d in interview.directions if d.get("stage") != 4]
        db.commit()
        profile = dict(interview.profile or {})
        reports = list(interview.project_reports or [])
        repo_urls = list(interview.repo_urls or [])
        user = load_user(db, interview.user_id)

    counter = TokenCounter()
    ctx: ResearchContext | None = None
    outcome = "error"
    error_msg = ""
    try:
        llm = get_llm(user, purpose="verify")
        # 白名单种子：P1 工具实际获取过的仓库地址与 findings 来源
        seed_urls = list(repo_urls) + [
            f["source_url"]
            for r in reports
            for f in r.get("findings") or []
            if f.get("source_url")
        ]
        ctx = ResearchContext(
            forbidden_names=[(profile.get("basic") or {}).get("name") or ""],
            seed_urls=seed_urls,
        )
        prompt = research_user_prompt(
            json.dumps(profile, ensure_ascii=False), _findings_text(reports), repo_urls
        )
        with default_client() as gh, default_search_client() as search:
            tools = build_research_tools(ctx, gh, search)
            agent = _build_agent(llm, tools, ctx)
            outcome = _invoke_agent(agent, prompt, ctx, counter)
    except AppError as exc:
        outcome, error_msg = "error", exc.message
    except Exception as exc:  # noqa: BLE001
        log.exception("联网核验任务异常：interview_id=%s", interview_id)
        outcome, error_msg = "error", f"联网核验异常：{exc}"

    items = ctx.snapshot() if ctx is not None else []
    # 顺序刻意：先落条目 → 追加第 4 阶段方向 → 最后置终态。
    # 前端轮询到 research=done 时，第二批方向必已就绪（无竞态窗口）。
    _persist_items(interview_id, items)

    from app.services.interviewer_init import maybe_append_stage4

    try:
        maybe_append_stage4(interview_id)
    except Exception:  # noqa: BLE001 —— 追加失败不影响核验结果，init 侧还会再触发
        log.exception("第 4 阶段方向追加失败：interview_id=%s", interview_id)

    _finalize(interview_id, items, outcome, error_msg, counter)


def _persist_items(interview_id: int, items: list[VerificationItem]) -> None:
    """D3 入库（C-001 起统一编号）；状态位保持 running，由 _finalize 置终态。"""
    for index, item in enumerate(items, start=1):
        item.id = f"C-{index:03d}"
    with task_session() as db:
        statement = select(Interview).where(Interview.id == interview_id).with_for_update()
        interview = db.execute(statement).scalar_one_or_none()
        if interview is None:
            return
        interview.verification_items = [it.model_dump() for it in items] or None
        db.commit()


def _finalize(
    interview_id: int,
    items: list[VerificationItem],
    outcome: str,
    error_msg: str,
    counter: TokenCounter,
) -> None:
    """置终态 + warning + token 用量。

    状态判定：有条目且正常结束 → done；有条目但超时/预算/异常 → partial；
    一条都没有 → failed（可重试）。
    """
    if items:
        new_status = "done" if outcome == "done" else "partial"
    else:
        new_status = "failed"

    with task_session() as db:
        statement = select(Interview).where(Interview.id == interview_id).with_for_update()
        interview = db.execute(statement).scalar_one_or_none()
        if interview is None:
            return
        interview.research_status = new_status
        db.commit()

    failed = new_status == "failed"
    if not failed:
        # 重试成功后清掉本任务此前的失败提示；partial 提示由下方新增并保留。
        clear_failure_warnings(interview_id, "research")
    with task_session() as db:
        if outcome == "timeout":
            add_warning(db, interview_id, "research", "联网核验超时，已保留部分核验条目", failure=failed)
        elif outcome in ("aborted", "recursion"):
            add_warning(db, interview_id, "research", "联网核验达到调用上限，已保留部分核验条目", failure=failed)
        elif outcome == "error":
            add_warning(db, interview_id, "research", error_msg or "联网核验执行失败，可重试", failure=failed)
        elif new_status == "failed":
            add_warning(db, interview_id, "research", "未能生成任何核验条目，可点击重试重新执行", failure=True)

    merge_token_usage(interview_id, counter.input_tokens, counter.output_tokens)
    log.info(
        "联网核验结束：interview_id=%s 条目 %d 条，状态 %s（outcome=%s）",
        interview_id, len(items), new_status, outcome,
    )


def _findings_text(reports: list[dict]) -> str:
    lines = []
    for report in reports:
        for finding in report.get("findings") or []:
            if finding.get("id"):
                lines.append(f"{finding['id']}：{finding.get('text')}（来源：{finding.get('source_url')}）")
    return "\n".join(lines)