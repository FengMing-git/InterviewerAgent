"""项目分析服务（Plan §6.1 ①；SRS 功能模块 3，M5 的分析部分）。

仓库来源改为简历：
  * 准备阶段在抽取简历纯文本后，与 LLM 画像解析并行地用正则抽取 GitHub
    仓库地址 / 个人主页地址（``services.resume_parser.extract_github_refs``）；
  * 仓库地址 ≤3 个时并发分析（``run_analysis`` 内线程池）；
  * 仅个人主页地址时调用 ``GitHubClient.list_user_repos`` 列出公开仓库并做
    启发式项目匹配，候选写入 ``repo_candidates`` 供用户确认（原型默认不自动绑定）；
  * 无地址 / 无可分析仓库 / 候选超过 3 个时置 ``analysis_status=needs_repos``，
    准备页提示补填或选择仓库后通过 ``PUT /interviews/{id}/repos`` 重新触发分析；
  * LLM 解析出的 ``projects[].repo_url`` 仅作为补充候选合并去重；
  * 用户始终不填仓库也可确认画像进入面试（``advance_after_preparation`` 允许 needs_repos）。

每个仓库的流水线（Plan §6.1）：
  元数据 + 语言占比 + README + 递归目录树
    → LLM 从目录树挑 ≤5 个关键文件 → 逐个读取
    → LLM 生成 D2（readme_summary / tech_stack / key_modules / findings /
      related_project_id），repo{} 指标由代码从 API 结果填充
    → findings 的 source_url 校验（必须属于本次运行出现过的 GitHub URL）

降级策略（SRS 3.5 / 表 3-2-2）：
  * 仓库不存在或私有（404）→ 42201，该仓库无报告；
  * 限流 / 超时 → 保留已获取的部分继续，任务标 partial；
  * 全部仓库都失败 → analysis_status=failed，可重试。

findings 编号：入库前统一重排为 F-001..（命名空间见 Plan §5）。
"""

from __future__ import annotations

import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field

from app.agent.llm import get_llm, structured_generate
from app.agent.prompts import (
    KEY_FILES_SYSTEM,
    PROJECT_REPORT_SYSTEM,
    key_files_user_prompt,
    project_report_user_prompt,
)
from app.agent.tools.github import GitHubClient, default_client, parse_repo_url
from app.config import (
    FILE_CONTENT_MAX_CHARS,
    FINDINGS_PER_REPO_MAX,
    GITHUB_FILE_MAX_BYTES,
    GITHUB_README_MAX_BYTES,
    HOMEPAGE_CANDIDATES_MAX,
    HOMEPAGE_MATCH_MIN_SCORE,
    KEY_FILES_MAX,
    MAX_REPOS,
    README_MAX_CHARS,
    REPO_ANALYSIS_MAX_WORKERS,
    TREE_MAX_ENTRIES,
)
from app.core.errors import AppError
from app.core.logger import get_logger
from app.models.orm import Interview
from app.models.schemas import Finding, KeyModule, ProjectReport, RepoMeta
from app.services.tasks import (
    add_warning,
    clear_failure_warnings,
    load_user,
    merge_token_usage,
    task_session,
)

log = get_logger(__name__)

# 关键文件启发式兜底时偏好的代码后缀（LLM 挑不出/输出不合法时用）
_CODE_SUFFIXES = (
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs", ".c", ".cc",
    ".cpp", ".h", ".cs", ".rb", ".php", ".kt", ".swift", ".sql", ".sh",
)
_ENTRY_HINTS = ("main", "index", "app", "server", "core", "config", "settings")

# 主页→项目启发式匹配的中文停用二元组（降低“系统/平台”等泛词误配）
_MATCH_STOP_TOKENS = frozenset({
    "项目", "系统", "平台", "管理", "后台", "实现", "使用", "基于", "开发",
    "一个", "以及", "支持", "功能", "代码", "网站", "设计", "主要", "通过",
    "进行", "可以", "包含", "技术", "相关", "个人", "the", "and", "for",
    "with", "from", "this", "that", "web", "app", "api", "demo",
})


class _KeyFiles(BaseModel):
    """第一步 LLM 输出：关键文件路径列表。"""

    files: list[str] = Field(default_factory=list, max_length=KEY_FILES_MAX)


class _ReportDraft(BaseModel):
    """第二步 LLM 输出：D2 中由模型负责的字段（repo{} 指标由代码填充）。"""

    readme_summary: str | None = None
    tech_stack: list[str] = Field(default_factory=list)
    key_modules: list[KeyModule] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    related_project_id: str | None = None


@dataclass(slots=True)
class RepoAnalysis:
    """单个仓库的分析结果：报告草稿 + 过程提示（进 warnings）+ token 用量。"""

    report: ProjectReport
    notes: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0


def analyze_repo(llm: Any, client: GitHubClient, repo_url: str, profile: dict | None) -> RepoAnalysis:
    """分析单个仓库。仓库级硬失败（404 / LLM 两次不可解析）抛 AppError；
    过程中的软失败（限流、超时、单个文件读取失败）记进 notes，报告保留已有部分。
    """
    owner, repo = parse_repo_url(repo_url)
    notes: list[str] = []
    input_tokens = output_tokens = 0

    # ── 1. 元数据（404 → 42201，硬失败）─────────────────────────────────
    meta = client.get_repo(owner, repo)  # 42201 / 42901 / 50401
    branch = meta["default_branch"]
    repo_page = meta["html_url"] or f"https://github.com/{owner}/{repo}"
    blob_template = f"{repo_page}/blob/{branch}/"

    # ── 2. 语言占比（软失败）────────────────────────────────────────────
    language_ratio: dict[str, float] | None = None
    try:
        language_ratio = client.get_languages(owner, repo) or None
    except AppError as exc:
        notes.append(f"语言统计获取失败（{exc.message}），已跳过")

    # ── 3. README（软失败）──────────────────────────────────────────────
    readme_text: str | None = None
    try:
        readme_text = client.get_readme(owner, repo, max_bytes=GITHUB_README_MAX_BYTES)
    except AppError as exc:
        notes.append(f"README 获取失败（{exc.message}），已跳过")
    if readme_text is None:
        readme_text = "（未获取到 README）"

    # ── 4. 目录树（软失败：拿不到就没有关键文件环节）──────────────────────
    tree: list[dict[str, Any]] = []
    tree_ok = True
    try:
        tree = client.list_tree(owner, repo, branch, max_entries=TREE_MAX_ENTRIES)
    except AppError as exc:
        tree_ok = False
        notes.append(f"目录树获取失败（{exc.message}），关键文件环节已跳过")
    tree_paths = {entry["path"] for entry in tree if entry.get("type") == "blob"}

    # ── 5. LLM 挑关键文件 → 读取 ────────────────────────────────────────
    file_contents: dict[str, str] = {}
    if tree_ok and tree_paths:
        key_paths, usage = _select_key_files(llm, meta, readme_text, tree)
        input_tokens += usage[0]
        output_tokens += usage[1]
        if key_paths is None:
            notes.append("模型未能选出关键文件，已按启发式规则选取")
            key_paths = _heuristic_key_files(tree)
        for path in key_paths[:KEY_FILES_MAX]:
            try:
                content = client.read_file(
                    owner, repo, path, branch, max_bytes=GITHUB_FILE_MAX_BYTES
                )
            except AppError as exc:
                notes.append(f"文件读取失败：{path}（{exc.message}）")
                continue
            if content is None:
                notes.append(f"文件不可读（二进制或过大）：{path}")
                continue
            file_contents[path] = content[:FILE_CONTENT_MAX_CHARS]

    # ── 6. LLM 生成 D2（硬失败：两次都不可解析 → 本仓库无报告）───────────
    draft, usage = _generate_report_draft(llm, meta, readme_text, file_contents, profile, blob_template)
    input_tokens += usage[0]
    output_tokens += usage[1]

    report = ProjectReport(
        repo=RepoMeta(
            url=repo_page,
            stars=meta.get("stars"),
            forks=meta.get("forks"),
            language_ratio=language_ratio,
            last_commit_at=meta.get("pushed_at"),
        ),
        readme_summary=draft.readme_summary,
        tech_stack=draft.tech_stack,
        key_modules=[m for m in draft.key_modules if _module_ok(m, tree_paths, file_contents)],
        findings=_sanitize_findings(draft.findings, repo_page, blob_template, file_contents),
        related_project_id=_valid_project_id(draft.related_project_id, profile),
    )
    return RepoAnalysis(
        report=report, notes=notes, input_tokens=input_tokens, output_tokens=output_tokens
    )


# --------------------------------------------------------------------------- #
# 后台任务入口
# --------------------------------------------------------------------------- #
def run_analysis(interview_id: int, *, text: str | None = None) -> None:
    """POST /interviews 准备分支 / retry(analysis) / PUT /repos 的后台任务。

    ``text`` 为准备阶段第 1 步已抽取的简历纯文本（与 LLM 画像解析并行）。
    没有 text 且 repo_urls 为空时（如重试），会重新从简历原件抽文本并做正则提取。
    """
    try:
        scope = _resolve_analysis_scope(interview_id, text)
        if scope is None:
            return
        repo_urls, append = scope
        _analyze_urls_and_store(interview_id, repo_urls, append=append)
    except AppError as exc:
        _fail_analysis_for_interview(interview_id, exc.message, exc.code)
    except Exception as exc:  # noqa: BLE001
        log.exception("项目分析任务异常：interview_id=%s", interview_id)
        _fail_analysis_for_interview(interview_id, f"项目分析异常：{exc}")


def _resolve_analysis_scope(interview_id: int, text: str | None) -> tuple[list[str], bool] | None:
    """决定本次要分析哪些仓库；写入 needs_repos/homepage 候选时返回 None。"""
    from app.services.resume_parser import extract_github_refs, extract_resume_text_for_task

    homepage_urls: list[str] = []
    candidates: list[dict[str, Any]] = []
    repo_urls: list[str] = []
    status = "pending"
    has_reports = False
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None:
            log.warning("项目分析任务丢弃：interview_id=%s 不存在", interview_id)
            return None
        repo_urls = list(interview.repo_urls or [])
        homepage_urls = list(interview.homepage_urls or [])
        candidates = list(interview.repo_candidates or [])
        status = interview.analysis_status
        has_reports = bool(interview.project_reports)

    # 已有绑定仓库（手工补填 / 候选选择 / 重试）直接分析，不覆盖用户选择。
    if repo_urls:
        return repo_urls, False

    # 已有主页候选：重试时保持待确认，不重复拉 GitHub 列表。
    if homepage_urls and candidates:
        _mark_needs_repos(interview_id, "候选仓库待用户确认，请选择不超过 3 个仓库后重新分析")
        return None

    if text is None and not candidates and not homepage_urls:
        with task_session() as db:
            interview = db.get(Interview, interview_id)
            resume_path = interview.resume_path if interview else None
        if resume_path:
            text = extract_resume_text_for_task(interview_id)

    if text is not None:
        repos, profiles = extract_github_refs(text)
        if profiles:
            homepage_urls = list(dict.fromkeys([*homepage_urls, *profiles]))
        # 合并已有候选 + 正则结果（去重，保留首次来源）
        seen = {c.get("url", "").lower() for c in candidates if c.get("url")}
        for url in repos:
            if url.lower() in seen:
                continue
            seen.add(url.lower())
            candidates.append(_make_candidate(url, "resume_regex"))

        if len(repos) > MAX_REPOS:
            _save_needs_repos_state(
                interview_id,
                repo_urls=[],
                candidates=candidates,
                homepage_urls=homepage_urls,
                message=(
                    f"简历中发现 {len(repos)} 个 GitHub 仓库地址，超过上限 {MAX_REPOS} 个，"
                    "请手工选择不超过 3 个仓库后重新分析"
                ),
            )
            return None

        if repos:
            with task_session() as db:
                interview = db.get(Interview, interview_id)
                if interview is None:
                    return None
                interview.repo_urls = repos
                interview.repo_candidates = candidates
                interview.homepage_urls = homepage_urls or None
                interview.analysis_status = "running"
                db.commit()
            return repos, False

        if homepage_urls:
            with task_session() as db:
                interview = db.get(Interview, interview_id)
                if interview is None:
                    return None
                interview.repo_urls = []
                interview.repo_candidates = candidates
                interview.homepage_urls = homepage_urls
                interview.analysis_status = "running"
                db.commit()
            homepage_candidates, warnings = _fetch_homepage_repos(homepage_urls)
            merged = _merge_candidates(candidates, homepage_candidates)
            _save_needs_repos_state(
                interview_id,
                repo_urls=[],
                candidates=merged[:HOMEPAGE_CANDIDATES_MAX] if homepage_candidates else merged,
                homepage_urls=homepage_urls,
                message=(
                    "简历仅提供 GitHub 个人主页，已列出公开仓库候选，"
                    "请确认不超过 3 个仓库后重新分析"
                    if homepage_candidates
                    else "简历仅提供 GitHub 个人主页，但未能列出公开仓库，请手工补填仓库地址"
                ),
                extra_warnings=warnings,
            )
            return None

        # 完全未发现仓库或主页：先置 needs_repos，等待 LLM 补充候选（编排层 finalize 合并）
        _save_needs_repos_state(
            interview_id,
            repo_urls=[],
            candidates=candidates,
            homepage_urls=homepage_urls,
            message="未从简历中识别到 GitHub 仓库地址，请补填仓库地址后重新分析（也可直接确认画像）",
        )
        return None

    # 无 text、无 repo_urls、无 homepage：保持/置 needs_repos
    _mark_needs_repos(interview_id, "缺少可分析的 GitHub 仓库地址，请补填后重新分析")
    return None


def _analyze_urls_and_store(interview_id: int, repo_urls: list[str], *, append: bool = False) -> None:
    """并发分析指定仓库 → 主线程汇总写入 project_reports / warnings / token_usage。"""
    if not repo_urls:
        _mark_needs_repos(interview_id, "缺少可分析的 GitHub 仓库地址，请补填后重新分析")
        return

    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None:
            return
        existing_status = interview.analysis_status if append else None
        existing_reports = (
            [ProjectReport.model_validate(r) for r in (interview.project_reports or [])]
            if append
            else []
        )
        interview.analysis_status = "running"
        db.commit()

    outcomes = _analyze_repos_concurrent(interview_id, repo_urls)

    input_tokens = output_tokens = 0
    analyses: list[RepoAnalysis] = []
    failures: list[str] = []
    warning_items: list[tuple[str, str, int | None, str | None]] = []

    for repo_url, analysis, exc in outcomes:
        if analysis is not None:
            analyses.append(analysis)
            input_tokens += analysis.input_tokens
            output_tokens += analysis.output_tokens
            for note in analysis.notes:
                warning_items.append(("analysis", note, None, repo_url))
        elif isinstance(exc, AppError):
            failures.append(f"{repo_url}：{exc.message}")
            warning_items.append(("analysis", exc.message, exc.code, repo_url))
        else:
            message = f"项目分析异常：{exc}" if exc is not None else "项目分析异常"
            log.exception("仓库分析异常：interview_id=%s repo=%s err=%s", interview_id, repo_url, exc)
            failures.append(f"{repo_url}：{message}")
            warning_items.append(("analysis", message, None, repo_url))

    # 先把各仓库 warning 落库（独立提交；与 parse 分支 add_warning 行锁串行）
    if warning_items:
        with task_session() as db:
            for task, message, code, repo in warning_items:
                add_warning(db, interview_id, task, message, code, repo=repo)

    if analyses:
        report_models: list[ProjectReport] = list(existing_reports) if append else []
        report_models.extend(analysis.report for analysis in analyses)
        _renumber_findings(report_models)

        has_partial = bool(failures) or any(a.notes for a in analyses)
        if existing_status == "partial":
            has_partial = True
        new_status = "partial" if has_partial else "done"

        with task_session() as db:
            interview = db.get(Interview, interview_id)
            if interview is None:
                return
            interview.project_reports = [r.model_dump() for r in report_models]
            interview.analysis_status = new_status
            db.commit()

        clear_failure_warnings(interview_id, "analysis")
        merge_token_usage(interview_id, input_tokens, output_tokens)
        _relink_related_project_ids(interview_id)
        log.info(
            "项目分析完成：interview_id=%s 仓库 %d/%d 成功，状态 %s",
            interview_id,
            len(analyses),
            len(repo_urls),
            new_status,
        )
        return

    if append and existing_reports:
        # 补充候选全失败：保留旧报告，标 partial
        with task_session() as db:
            interview = db.get(Interview, interview_id)
            if interview is not None:
                interview.analysis_status = "partial"
                db.commit()
        clear_failure_warnings(interview_id, "analysis")
        return

    _fail_analysis_for_interview(
        interview_id, f"所有仓库分析失败：{'；'.join(failures) or '未知原因'}"
    )


def _analyze_repos_concurrent(
    interview_id: int, repo_urls: list[str]
) -> list[tuple[str, RepoAnalysis | None, Exception | None]]:
    """线程池并发分析多个仓库；每个 worker 自己开会话与 LLM/HTTP 客户端。"""
    if not repo_urls:
        return []
    workers = max(1, min(len(repo_urls), REPO_ANALYSIS_MAX_WORKERS))
    outcomes: dict[str, tuple[RepoAnalysis | None, Exception | None]] = {}

    def worker(repo_url: str) -> RepoAnalysis:
        with task_session() as db:
            interview = db.get(Interview, interview_id)
            if interview is None:
                raise AppError(40401, "面试记录不存在", status=404)
            user = load_user(db, interview.user_id)
            profile = dict(interview.profile) if interview.profile else None
        llm = get_llm(user, purpose="parse")  # 分析用低温度（Plan §6.6）
        with default_client() as client:
            return analyze_repo(llm, client, repo_url, profile)

    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="ia-repo") as pool:
        future_map = {pool.submit(worker, url): url for url in repo_urls}
        for future in as_completed(future_map):
            url = future_map[future]
            try:
                outcomes[url] = (future.result(), None)
            except Exception as exc:  # noqa: BLE001 —— 单仓库失败不拖垮其它仓库
                outcomes[url] = (None, exc)
    return [(url, *outcomes.get(url, (None, RuntimeError("未返回分析结果")))) for url in repo_urls]


def _fail_analysis_for_interview(interview_id: int, message: str, code: int | None = None) -> None:
    with task_session() as db:
        _fail_analysis(db, interview_id, message, code)


def _fail_analysis(db, interview_id: int, message: str, code: int | None = None) -> None:
    db.rollback()
    interview = db.get(Interview, interview_id)
    if interview is not None:
        interview.analysis_status = "failed"
        db.commit()
    add_warning(db, interview_id, "analysis", message, code, failure=True)


# --------------------------------------------------------------------------- #
# 简历地址候选 / 主页匹配 / 补充候选合并
# --------------------------------------------------------------------------- #
def _make_candidate(url: str, source: str, **extra: Any) -> dict[str, Any]:
    candidate: dict[str, Any] = {
        "url": url,
        "source": source,
        "project_id": None,
        "project_name": None,
        "score": None,
        "description": None,
        "language": None,
        "stars": None,
    }
    candidate.update(extra)
    return candidate


def _merge_candidates(
    existing: list[dict[str, Any]], incoming: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    merged = list(existing)
    seen = {str(c.get("url") or "").lower() for c in merged if c.get("url")}
    for item in incoming:
        key = str(item.get("url") or "").lower()
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(item)
    return merged


def _save_needs_repos_state(
    interview_id: int,
    *,
    repo_urls: list[str],
    candidates: list[dict[str, Any]],
    homepage_urls: list[str],
    message: str,
    extra_warnings: list[str] | None = None,
) -> None:
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None:
            return
        interview.repo_urls = repo_urls or None
        interview.repo_candidates = candidates or None
        interview.homepage_urls = homepage_urls or None
        interview.analysis_status = "needs_repos"
        db.commit()
    clear_failure_warnings(interview_id, "analysis")
    for msg in [message, *(extra_warnings or [])]:
        with task_session() as db:
            add_warning(db, interview_id, "analysis", msg)


def _mark_needs_repos(interview_id: int, message: str) -> None:
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None:
            return
        if interview.analysis_status != "needs_repos":
            interview.analysis_status = "needs_repos"
            db.commit()
    clear_failure_warnings(interview_id, "analysis")
    with task_session() as db:
        add_warning(db, interview_id, "analysis", message)


def _fetch_homepage_repos(homepage_urls: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
    """列出主页用户的公开仓库，生成 homepage_match 候选（尚未匹配项目）。"""
    candidates: list[dict[str, Any]] = []
    warnings: list[str] = []
    usernames: list[str] = []
    for url in homepage_urls:
        name = url.rstrip("/").rsplit("/", 1)[-1]
        if name and name not in usernames:
            usernames.append(name)
    try:
        with default_client() as client:
            for username in usernames[:3]:
                try:
                    repos = client.list_user_repos(username, limit=100)
                except AppError as exc:
                    warnings.append(f"GitHub 主页 {username} 的公开仓库获取失败（{exc.message}）")
                    continue
                for repo in repos:
                    full_name = repo.get("full_name") or ""
                    url = repo.get("html_url") or (
                        f"https://github.com/{full_name}" if full_name else ""
                    )
                    if not url:
                        continue
                    try:
                        parse_repo_url(url)
                    except AppError:
                        continue
                    candidates.append(
                        _make_candidate(
                            url,
                            "homepage_match",
                            description=repo.get("description"),
                            language=repo.get("language"),
                            stars=repo.get("stars"),
                            score=0.0,
                        )
                    )
    except Exception as exc:  # noqa: BLE001 —— 列表失败作为提示，不影响 needs_repos
        warnings.append(f"GitHub 主页仓库列表获取异常：{exc}")
    deduped = _merge_candidates([], candidates)
    # API 已按最近更新排序；截断到配置上限，避免候选 JSON 无界增长
    return deduped[:HOMEPAGE_CANDIDATES_MAX], warnings


def _tokenize_for_match(text: str) -> set[str]:
    text = (text or "").lower()
    tokens: set[str] = set()
    for word in re.findall(r"[a-z0-9]+", text):
        if len(word) >= 2 and word not in _MATCH_STOP_TOKENS:
            tokens.add(word)
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        for index in range(len(run) - 1):
            bigram = run[index : index + 2]
            if bigram not in _MATCH_STOP_TOKENS:
                tokens.add(bigram)
    return tokens


def _repo_text_for_match(repo: dict[str, Any]) -> str:
    return " ".join([
        str(repo.get("name") or ""),
        str(repo.get("description") or ""),
        " ".join(repo.get("topics") or []),
        str(repo.get("language") or ""),
    ])


def match_profile_to_repos(profile: dict[str, Any], repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """启发式把主页公开仓库与画像项目匹配，返回按得分降序的候选列表。

    仅作候选排序参考：得分低于 ``HOMEPAGE_MATCH_MIN_SCORE`` 时不给项目归属，
    是否自动绑定由产品决定（原型默认要求用户确认）。
    """
    projects = list(profile.get("projects") or [])
    if not projects or not repos:
        return []
    repo_entries: list[tuple[dict[str, Any], set[str], str]] = []
    df: dict[str, int] = {}
    for repo in repos:
        url = str(repo.get("url") or repo.get("html_url") or "")
        name = repo.get("name") or (url.rstrip("/").rsplit("/", 1)[-1] if url else "")
        normalized = {**repo, "name": name, "url": url}
        tokens = _tokenize_for_match(_repo_text_for_match(normalized))
        repo_entries.append((normalized, tokens, url))
        for token in tokens:
            df[token] = df.get(token, 0) + 1
    repo_count = len(repo_entries)
    best: dict[str, dict[str, Any]] = {}
    for project in projects:
        project_text = " ".join([
            str(project.get("name") or ""),
            str(project.get("description") or ""),
            " ".join(project.get("tech_stack") or []),
        ])
        p_tokens = _tokenize_for_match(project_text)
        if not p_tokens:
            continue
        idf = {
            token: math.log((repo_count + 1) / (df.get(token, 0) + 1)) + 1
            for token in p_tokens
        }
        denom = sum(idf.values()) or 1.0
        p_name = str(project.get("name") or "").lower()
        for repo, repo_tokens, url in repo_entries:
            matched = p_tokens & repo_tokens
            score = sum(idf[t] for t in matched) / denom if matched else 0.0
            r_name = str(repo.get("name") or "").lower()
            if p_name and r_name and (r_name in p_name or p_name in r_name):
                score += 0.3
            if repo.get("fork"):
                score *= 0.8
            score = round(score, 3)
            key = url.lower()
            current = best.get(key)
            if current is None or score > current["score"]:
                best[key] = {
                    "url": url,
                    "score": score,
                    "project_id": project.get("id"),
                    "project_name": project.get("name"),
                    "description": repo.get("description"),
                    "language": repo.get("language"),
                    "stars": repo.get("stars"),
                }
    candidates = []
    for url, item in best.items():
        confident = item["score"] >= HOMEPAGE_MATCH_MIN_SCORE
        candidates.append({
            "url": item["url"],
            "source": "homepage_match",
            "project_id": item["project_id"] if confident else None,
            "project_name": item["project_name"] if confident else None,
            "score": item["score"],
            "description": item["description"],
            "language": item["language"],
            "stars": item["stars"],
        })
    candidates.sort(key=lambda c: (-(c.get("score") or 0.0), str(c.get("url") or "").lower()))
    return candidates


def finalize_repo_candidates(interview_id: int) -> None:
    """准备阶段两分支汇合后：主页候选按画像匹配并自动绑定 + 合并 LLM repo_url。

    产品口径（负责人 2026-12-23 确认）：
      * 仅主页地址时，主页列出的仓库与画像项目匹配后**自动绑定**（每个项目取最高分
        匹配，最多 MAX_REPOS 个），直接触发并发分析；
      * 若自动匹配出的仓库超过 3 个，或没有任何达到阈值的匹配，则留在 needs_repos，
        由准备页弹窗让用户自己把候选仓库与项目匹配并选择 ≤3 个；
      * LLM projects[].repo_url 仍只作为补充候选合并去重。
    """
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None:
            return
        profile = dict(interview.profile) if interview.profile else None
        candidates = list(interview.repo_candidates or [])
        homepage_urls = list(interview.homepage_urls or [])
        repo_urls = list(interview.repo_urls or [])
        reports = list(interview.project_reports or [])
        status = interview.analysis_status

    changed = False
    new_urls: list[str] = []
    had_candidates_before = bool(candidates)
    auto_bound_urls: list[str] = []
    auto_bound_matches: dict[str, str] = {}  # project_id -> repo_url
    homepage_too_many = False
    if profile:
        # 1) 主页候选按画像项目重新打分/排序
        homepage_candidates = [c for c in candidates if c.get("source") == "homepage_match"]
        if homepage_candidates:
            matched = match_profile_to_repos(profile, homepage_candidates)
            matched_by_url = {c["url"].lower(): c for c in matched}
            updated_homepage = []
            for candidate in homepage_candidates:
                replacement = matched_by_url.get(str(candidate.get("url") or "").lower())
                updated_homepage.append(replacement or candidate)
            updated_homepage.sort(key=lambda c: -(c.get("score") or 0.0))
            others = [c for c in candidates if c.get("source") != "homepage_match"]
            candidates = updated_homepage + others
            changed = True

            # 每个项目取最高分匹配；≤3 个自动绑定，>3 个交用户自己匹配项目
            best_by_project: dict[str, dict[str, Any]] = {}
            for candidate in updated_homepage:
                pid = candidate.get("project_id")
                if not pid:
                    continue
                current = best_by_project.get(str(pid))
                if current is None or (candidate.get("score") or 0.0) > (current.get("score") or 0.0):
                    best_by_project[str(pid)] = candidate
            matched_repos = sorted(
                best_by_project.values(),
                key=lambda c: (-(c.get("score") or 0.0), str(c.get("url") or "").lower()),
            )
            if len(matched_repos) > MAX_REPOS:
                homepage_too_many = True
            elif (
                matched_repos
                and status == "needs_repos"
                and not repo_urls
                and not reports
            ):
                auto_bound_urls = [str(c["url"]) for c in matched_repos]
                auto_bound_matches = {
                    str(pid): str(c["url"]) for pid, c in best_by_project.items()
                }

        # 2) 合并 LLM 解析出的 projects[].repo_url（仅补充候选，去重）
        from app.services.resume_parser import extract_github_refs

        seen = {str(c.get("url") or "").lower() for c in candidates if c.get("url")}
        seen.update(u.lower() for u in repo_urls)
        seen.update(
            str((r.get("repo") or {}).get("url") or "").lower()
            for r in reports
            if isinstance(r, dict)
        )
        for project in profile.get("projects") or []:
            raw = project.get("repo_url")
            if not raw:
                continue
            urls, _ = extract_github_refs(str(raw))
            for url in urls:
                if url.lower() in seen:
                    continue
                seen.add(url.lower())
                candidates.append(
                    _make_candidate(
                        url,
                        "llm_profile",
                        project_id=project.get("id"),
                        project_name=project.get("name"),
                    )
                )
                new_urls.append(url)
                changed = True

    # 自动绑定主页匹配仓库：写回画像项目 repo_url 后直接进入并发分析
    if auto_bound_urls:
        if profile is not None:
            projects = list(profile.get("projects") or [])
            for project in projects:
                pid = str(project.get("id") or "")
                if pid in auto_bound_matches:
                    project["repo_url"] = auto_bound_matches[pid]
            profile["projects"] = projects
        with task_session() as db:
            interview = db.get(Interview, interview_id)
            if interview is not None:
                interview.profile = profile or interview.profile
                interview.repo_candidates = candidates or None
                interview.homepage_urls = homepage_urls or None
                interview.repo_urls = auto_bound_urls
                db.commit()
        log.info(
            "主页匹配自动绑定仓库：interview_id=%s 仓库 %d 个",
            interview_id,
            len(auto_bound_urls),
        )
        run_analysis(interview_id)
        return

    if changed or homepage_too_many:
        with task_session() as db:
            interview = db.get(Interview, interview_id)
            if interview is not None:
                interview.repo_candidates = candidates or None
                interview.homepage_urls = homepage_urls or None
                db.commit()

    if homepage_too_many:
        with task_session() as db:
            add_warning(
                db,
                interview_id,
                "analysis",
                f"主页匹配到超过 {MAX_REPOS} 个项目的候选仓库，请手动匹配项目并选择不超过 {MAX_REPOS} 个仓库后重新分析",
            )

    # 3) LLM 补充候选若有新仓库且总绑定数不超过上限，按需触发并发分析
    if new_urls:
        report_urls = {
            str((r.get("repo") or {}).get("url") or "").lower()
            for r in reports
            if isinstance(r, dict)
        }
        actionable = [
            u for u in new_urls
            if u.lower() not in {x.lower() for x in repo_urls} and u.lower() not in report_urls
        ]
        if actionable:
            combined = list(dict.fromkeys([*repo_urls, *actionable]))
            if len(combined) <= MAX_REPOS:
                if status == "needs_repos" and not reports and not had_candidates_before:
                    with task_session() as db:
                        interview = db.get(Interview, interview_id)
                        if interview is not None:
                            interview.repo_urls = combined
                            db.commit()
                    run_analysis(interview_id)
                elif status in ("done", "partial") and repo_urls:
                    with task_session() as db:
                        interview = db.get(Interview, interview_id)
                        if interview is not None:
                            interview.repo_urls = combined
                            db.commit()
                    _analyze_urls_and_store(interview_id, actionable, append=True)
                elif status == "needs_repos" and not had_candidates_before:
                    with task_session() as db:
                        interview = db.get(Interview, interview_id)
                        if interview is not None:
                            interview.repo_urls = combined
                            db.commit()
                    run_analysis(interview_id)
            else:
                with task_session() as db:
                    add_warning(
                        db,
                        interview_id,
                        "analysis",
                        f"补充候选合并后超过 {MAX_REPOS} 个仓库，请手工选择不超过 3 个后重新分析",
                    )

    _relink_related_project_ids(interview_id)


def _relink_related_project_ids(interview_id: int) -> None:
    """解析分支可能晚于分析完成：按画像 projects[].repo_url 与报告仓库地址确定性回填关联。"""
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None or not interview.profile or not interview.project_reports:
            return
        profile = interview.profile
        valid_ids = {p.get("id") for p in profile.get("projects") or []}
        by_repo: dict[str, str] = {}
        from app.services.resume_parser import extract_github_refs

        for project in profile.get("projects") or []:
            pid = project.get("id")
            raw = project.get("repo_url")
            if not pid or not raw:
                continue
            urls, _ = extract_github_refs(str(raw))
            for url in urls:
                by_repo.setdefault(url.lower(), pid)
        reports = list(interview.project_reports or [])
        changed = False
        for report in reports:
            url = str((report.get("repo") or {}).get("url") or "").lower()
            pid = by_repo.get(url)
            if pid and pid in valid_ids and report.get("related_project_id") != pid:
                report["related_project_id"] = pid
                changed = True
        if changed:
            interview.project_reports = reports
            db.commit()


# --------------------------------------------------------------------------- #
# 内部步骤
# --------------------------------------------------------------------------- #
def _select_key_files(
    llm: Any, meta: dict[str, Any], readme_text: str, tree: list[dict[str, Any]]
) -> tuple[list[str] | None, tuple[int, int]]:
    """LLM 从目录树挑关键文件；输出不可解析/路径全不合法时返回 None（走启发式）。"""
    tree_text = "\n".join(
        f"{entry.get('path')}  ({entry.get('type')}, {entry.get('size')}B)" for entry in tree
    )
    repo_context = _repo_context_text(meta)
    try:
        result = structured_generate(
            llm,
            KEY_FILES_SYSTEM,
            key_files_user_prompt(repo_context, tree_text),
            _KeyFiles,
            purpose="关键文件选择",
        )
    except AppError as exc:
        log.warning("关键文件选择失败，走启发式：%s", exc.message)
        return None, (0, 0)

    tree_paths = {entry.get("path") for entry in tree if entry.get("type") == "blob"}
    valid = [p for p in result.parsed.files if p in tree_paths]
    return (valid or None), (result.input_tokens, result.output_tokens)


def _heuristic_key_files(tree: list[dict[str, Any]]) -> list[str]:
    """兜底：LLM 挑不出关键文件时按简单规则选取（名字带入口提示的优先、
    代码文件优先、目录层级浅的优先）。"""

    def score(path: str) -> tuple[int, int, int]:
        name = path.rsplit("/", 1)[-1].lower()
        hint = int(any(h in name for h in _ENTRY_HINTS))
        code = int(path.endswith(_CODE_SUFFIXES))
        shallow = int(path.count("/") <= 2)
        return (hint, code, shallow)

    files = [entry["path"] for entry in tree if entry.get("type") == "blob" and entry.get("path")]
    files.sort(key=score, reverse=True)
    return files[:KEY_FILES_MAX]


def _generate_report_draft(
    llm: Any,
    meta: dict[str, Any],
    readme_text: str,
    file_contents: dict[str, str],
    profile: dict | None,
    blob_template: str,
) -> tuple[_ReportDraft, tuple[int, int]]:
    """LLM 生成 D2 的模型侧字段；失败重试后仍失败 → 抛 AppError（该仓库无报告）。"""
    repo_context = _repo_context_text(meta)
    files_text = "\n\n".join(
        f"── 文件：{path}（在线地址：{blob_template}{path}）\n{content}"
        for path, content in file_contents.items()
    )
    resume_projects_text = _resume_projects_text(profile)
    result = structured_generate(
        llm,
        PROJECT_REPORT_SYSTEM,
        project_report_user_prompt(repo_context, readme_text[:README_MAX_CHARS], files_text, resume_projects_text),
        _ReportDraft,
        purpose="项目分析报告",
    )
    return result.parsed, (result.input_tokens, result.output_tokens)


def _repo_context_text(meta: dict[str, Any]) -> str:
    parts = [
        f"仓库：{meta.get('full_name')}",
        f"主页：{meta.get('html_url')}",
        f"默认分支：{meta.get('default_branch')}",
        f"stars：{meta.get('stars')}，forks：{meta.get('forks')}",
        f"主题：{', '.join(meta.get('topics') or []) or '无'}",
        f"最近推送：{meta.get('pushed_at')}",
        f"简介：{meta.get('description') or '无'}",
    ]
    return "\n".join(parts)


def _resume_projects_text(profile: dict | None) -> str:
    if not profile:
        return ""
    lines = []
    for project in profile.get("projects") or []:
        repo_url = project.get("repo_url") or "无仓库地址"
        tech = ", ".join(project.get("tech_stack") or []) or "未标注"
        lines.append(
            f"- {project.get('id')}：{project.get('name')}（{project.get('role') or '角色未知'}，"
            f"技术栈：{tech}，仓库：{repo_url}）"
        )
    return "\n".join(lines)


def _module_ok(module: KeyModule, tree_paths: set[str | None], file_contents: dict[str, str]) -> bool:
    """key_modules 校验：名字非空；path 必须是本次读过的文件或目录树中的路径。"""
    if not module.name:
        return False
    if module.path is None:
        return True
    return module.path in tree_paths or module.path in file_contents


def _sanitize_findings(
    findings: list[Finding], repo_page: str, blob_template: str, file_contents: dict[str, str]
) -> list[Finding]:
    """findings 裁剪与校验：

    * 数量上限 FINDINGS_PER_REPO_MAX；
    * source_url 只允许本次出现过的 URL（仓库主页 / blob 文件地址）——
      不在集合里的丢弃（证据白名单思想的轻量版，Plan §6.2 同款纪律）。
    """
    allowed = {repo_page} | {f"{blob_template}{path}" for path in file_contents}
    kept = [f for f in findings if f.text and f.source_url in allowed]
    dropped = len(findings) - len(kept)
    if dropped:
        log.info("丢弃 %d 条 source_url 不在证据集合内的 findings", dropped)
    return kept[:FINDINGS_PER_REPO_MAX]


def _valid_project_id(related_project_id: str | None, profile: dict | None) -> str | None:
    if not related_project_id or not profile:
        return None
    valid_ids = {p.get("id") for p in profile.get("projects") or []}
    return related_project_id if related_project_id in valid_ids else None


def _renumber_findings(reports: list[ProjectReport]) -> None:
    """F-001 起跨仓库统一编号（Plan §5 证据 ID 命名空间，与存库顺序一致）。"""
    counter = 1
    for report in reports:
        for finding in report.findings:
            finding.id = f"F-{counter:03d}"
            counter += 1
