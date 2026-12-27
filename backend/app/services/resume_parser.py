"""简历解析服务（Plan §6.1 ①；SRS 功能模块 2 / 模块 M4）。

流水线：抽文本（PyMuPDF / python-docx / 直读，并把 PDF 链接注解与
DOCX hyperlink 关系目标补回文本）→ 截断 → LLM 结构化输出 D1
（Pydantic 校验 + 失败带错重试一次）→ 项目 id 重排 P1..Pn → 入库。

另提供 ``extract_github_refs``：直接从简历纯文本用正则抽取 GitHub
仓库地址与个人主页地址（github.com/<user>），供准备阶段与 LLM 解析并行执行。
LLM 解析出的 projects[].repo_url 只作为补充候选合并去重。

错误码（SRS O4）：40001 格式不支持、40002 超过 10 MB（API 层校验）、
40003 无法提取有效文本（含 OCR 后仍为空）。扫描件使用 PaddleOCR-VL 云端 OCR。
任务失败不抛出接口（后台执行），落成 parse_status=failed
+ warning，前端可重试。
"""

from __future__ import annotations

import re
from pathlib import Path

import pymupdf
from docx import Document as DocxDocument
from docx.opc.constants import RELATIONSHIP_TYPE as RT

from app.agent.llm import get_llm, structured_generate, StructuredOutput
from app.agent.prompts import RESUME_PARSE_SYSTEM, resume_parse_user_prompt
from app.config import RESUME_TEXT_MAX_CHARS
from app.core.errors import (
    RESUME_FORMAT_UNSUPPORTED,
    RESUME_NO_TEXT,
    AppError,
)
from app.core.logger import get_logger
from app.models.orm import Interview
from app.models.schemas import ResumeProfile, normalize_profile
from app.services.tasks import (
    add_warning,
    clear_failure_warnings,
    load_user,
    merge_token_usage,
    task_session,
)
from app.services.paddleocr import ocr_pdf

log = get_logger(__name__)

# PDF 抽出文本低于该字符数视为扫描件（无文字层）
_MIN_PDF_TEXT_CHARS = 20

# GitHub 一级路径中不是用户名的保留路径（避免把 /features/copilot 等当仓库）
_RESERVED_GITHUB_PATHS = frozenset({
    "about", "apps", "codespaces", "collections", "contact", "customer-stories",
    "education", "enterprise", "events", "explore", "features", "git-guides",
    "issues", "join", "login", "marketplace", "mobile", "new", "notifications",
    "orgs", "organizations", "pricing", "pulls", "readme", "resources", "search",
    "security", "settings", "signup", "site", "sponsors", "team", "topics",
    "trending", "users",
})

_OWNER = r"[A-Za-z0-9][A-Za-z0-9._-]{0,38}"
_REPO = r"[A-Za-z0-9._-]+"
_BOUND = r"(?<![A-Za-z0-9._-])"
_REPO_PATH_RE = re.compile(
    _BOUND
    + r"(?:https?://)?(?:www\.)?github\.com/("
    + _OWNER
    + r")/("
    + _REPO
    + r")(?:/[^\s<>\"')\]}，。；;、]*)?",
    re.IGNORECASE,
)
_PROFILE_RE = re.compile(
    _BOUND
    + r"(?:https?://)?(?:www\.)?github\.com/("
    + _OWNER
    + r")/?(?:[?#][^\s<>\"')\]}，。；;、]*)?(?=$|[\s<>\"')\]}，。；;、])",
    re.IGNORECASE,
)
_SSH_REPO_RE = re.compile(
    r"git@github\.com:(" + _OWNER + r")/(" + _REPO + r")", re.IGNORECASE
)
# 仓库名/用户名允许的合法字符（与 parse_repo_url 的 [\w.-]+ 一致）
_VALID_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def _append_missing_urls(text: str, urls: list[str]) -> str:
    """把抽取过程中发现但正文里没有的链接目标追加到文本末尾（去重）。"""
    extra: list[str] = []
    seen: set[str] = set()
    lowered_text = text.lower()
    for url in urls:
        url = (url or "").strip()
        if not url or url in seen:
            continue
        seen.add(url)
        if url.lower() not in lowered_text:
            extra.append(url)
    if not extra:
        return text
    return text.rstrip() + "\n" + "\n".join(extra)


def extract_text(path: Path) -> str:
    """按扩展名抽取简历文本。失败抛 AppError（40001 / 40003）。"""
    ext = path.suffix.lower()
    if ext == ".pdf":
        text, link_urls = _extract_pdf_with_links(path)
        if len(text.strip()) < _MIN_PDF_TEXT_CHARS:
            # 无有效文字层时调用 PaddleOCR-VL 云端服务；不再使用本地模型。
            log.info("PDF 未检测到文字层，调用 PaddleOCR-VL")
            text = ocr_pdf(path)
        # 链接注解目标可能只以超链接形式存在（可见文字是「GitHub」等），
        # 无论正文还是 OCR 都需要把 URI 补回纯文本，供后续正则抽取。
        text = _append_missing_urls(text, link_urls)
        if len(text.strip()) < _MIN_PDF_TEXT_CHARS:
            raise AppError(
                RESUME_NO_TEXT,
                "PDF 中未检测到文字层，OCR 也未识别出有效文字，"
                "请换用文字版简历或上传更清晰的扫描件",
                status=400,
            )
        return text
    if ext == ".docx":
        text = _extract_docx(path)
    elif ext in (".txt", ".md"):
        text = _extract_plain(path)
    else:
        raise AppError(RESUME_FORMAT_UNSUPPORTED, f"不支持的简历格式：{ext}", status=400)
    if not text.strip():
        raise AppError(RESUME_NO_TEXT, "简历内容为空，无法抽取文本", status=400)
    return text


def _extract_pdf_with_links(path: Path) -> tuple[str, list[str]]:
    try:
        with pymupdf.open(path) as doc:
            parts: list[str] = []
            links: list[str] = []
            for page in doc:
                parts.append(page.get_text())
                for link in page.get_links():
                    uri = link.get("uri")
                    if isinstance(uri, str) and uri.lower().startswith(("http://", "https://")):
                        links.append(uri)
            return "\n".join(parts), links
    except Exception as exc:  # noqa: BLE001 —— 损坏的 PDF 统一按无文字层处理
        raise AppError(
            RESUME_NO_TEXT, "PDF 文件无法读取，请确认文件未损坏", status=400
        ) from exc


def _extract_docx(path: Path) -> str:
    try:
        doc = DocxDocument(path)
    except Exception as exc:  # noqa: BLE001
        raise AppError(
            RESUME_NO_TEXT, "DOCX 文件无法读取，请确认文件未损坏", status=400
        ) from exc
    parts = [paragraph.text for paragraph in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    # python-docx 的 paragraph.text 只保留可见文字，不包含超链接目标；
    # 显示文字不是 URL 时（如「GitHub 链接」）需要从关系里补回真实地址。
    hyperlinks: list[str] = []
    try:
        for rel in doc.part.rels.values():
            if rel.reltype == RT.HYPERLINK and getattr(rel, "is_external", False):
                hyperlinks.append(rel.target_ref)
    except Exception:  # noqa: BLE001 —— 关系读取异常不阻断正文抽取
        pass
    return _append_missing_urls("\n".join(parts), hyperlinks)


def _extract_plain(path: Path) -> str:
    raw = path.read_bytes()
    # 中文简历 TXT 常见 GBK 编码：UTF-8 解不开时退回 GBK（替换无法解码的字符）
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("gbk", errors="replace")


def extract_github_refs(text: str) -> tuple[list[str], list[str]]:
    """从简历纯文本抽取 GitHub 仓库地址与个人主页地址（归一化、去重）。

    返回 ``(repo_urls, profile_urls)``：
      * 仓库地址统一为 ``https://github.com/<owner>/<repo>``（剥 .git / 子路径 / 尾部标点）；
      * 个人主页地址统一为 ``https://github.com/<user>``；
      * 过滤 GitHub 保留路径、非 github.com 域名（如 gist.github.com / notgithub.com）。
    """
    repos: list[str] = []
    profiles: list[str] = []
    seen_repos: set[str] = set()
    seen_profiles: set[str] = set()

    def add_repo(owner: str, repo: str) -> None:
        repo = repo.rstrip(".,;:!?")
        if repo.lower().endswith(".git"):
            repo = repo[:-4]
        if not repo or repo in (".", ".."):
            return
        if owner.lower() in _RESERVED_GITHUB_PATHS:
            return
        if not _VALID_NAME_RE.match(owner) or not _VALID_NAME_RE.match(repo):
            return
        url = f"https://github.com/{owner}/{repo}"
        key = url.lower()
        if key in seen_repos:
            return
        seen_repos.add(key)
        repos.append(url)

    for match in _REPO_PATH_RE.finditer(text or ""):
        add_repo(match.group(1), match.group(2))
    for match in _SSH_REPO_RE.finditer(text or ""):
        add_repo(match.group(1), match.group(2))
    for match in _PROFILE_RE.finditer(text or ""):
        owner = match.group(1)
        if owner.lower() in _RESERVED_GITHUB_PATHS:
            continue
        if not _VALID_NAME_RE.match(owner):
            continue
        key = owner.lower()
        if key in seen_profiles:
            continue
        seen_profiles.add(key)
        profiles.append(f"https://github.com/{owner}")
    return repos, profiles


def parse_resume(llm: object, resume_text: str) -> tuple[ResumeProfile, StructuredOutput]:
    """调用 LLM 生成 D1 画像（供服务与测试复用）。"""
    truncated = resume_text[:RESUME_TEXT_MAX_CHARS]
    if len(resume_text) > RESUME_TEXT_MAX_CHARS:
        log.info("简历文本超长，截断至 %d 字符", RESUME_TEXT_MAX_CHARS)
    result = structured_generate(
        llm,
        RESUME_PARSE_SYSTEM,
        resume_parse_user_prompt(truncated),
        ResumeProfile,
        purpose="简历画像解析",
    )
    return normalize_profile(result.parsed), result


# --------------------------------------------------------------------------- #
# 后台任务入口
# --------------------------------------------------------------------------- #
def extract_resume_text_for_task(interview_id: int) -> str:
    """准备阶段第 1 步：读取简历原件并抽取纯文本（不写状态，由调用方处理异常）。"""
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None or not interview.resume_path:
            raise AppError(RESUME_NO_TEXT, "简历原件已不存在，请重新上传", status=400)
        from app.services.storage import resolve_resume_path

        path = resolve_resume_path(interview.resume_path)
        if path is None or not path.is_file():
            raise AppError(RESUME_NO_TEXT, "简历原件已不存在，请重新上传", status=400)
        return extract_text(path)


def run_parse(interview_id: int, *, text: str | None = None) -> None:
    """解析分支：抽取文本（未传入时）→ LLM 画像 → 入库。

    ``text`` 由准备编排层在第 1 阶段抽取后传入，避免与仓库分析分支重复抽文本。
    """
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None or not interview.resume_path:
            log.warning("简历解析任务丢弃：interview_id=%s 无原件", interview_id)
            return

        interview.parse_status = "running"
        db.commit()
        try:
            if text is None:
                from app.services.storage import resolve_resume_path

                path = resolve_resume_path(interview.resume_path)
                if path is None or not path.is_file():
                    raise AppError(
                        RESUME_NO_TEXT, "简历原件已不存在，请重新上传", status=400
                    )
                text = extract_text(path)
            user = load_user(db, interview.user_id)
            llm = get_llm(user, purpose="parse")
            profile, result = parse_resume(llm, text)

            interview = db.get(Interview, interview_id)
            interview.profile = profile.model_dump()
            interview.parse_status = "done"
            db.commit()
            clear_failure_warnings(interview_id, "parse")
            merge_token_usage(interview_id, result.input_tokens, result.output_tokens)
            log.info("简历解析完成：interview_id=%s（原文 %d 字符）", interview_id, len(text))
        except AppError as exc:
            _fail_parse(db, interview_id, exc.code, exc.message)
        except Exception as exc:  # noqa: BLE001 —— 后台任务兜底，不能让线程带栈崩溃
            log.exception("简历解析任务异常：interview_id=%s", interview_id)
            _fail_parse(db, interview_id, None, f"简历解析异常：{exc}")


def record_parse_failure(interview_id: int, code: int | None, message: str) -> None:
    """准备阶段第 1 步失败时由编排层调用，落 parse_status=failed + warning。"""
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None:
            return
        _fail_parse(db, interview_id, code, message)


def _fail_parse(db, interview_id: int, code: int | None, message: str) -> None:
    db.rollback()  # 丢弃未提交的中间状态（如 profile 半写）
    interview = db.get(Interview, interview_id)
    if interview is not None:
        interview.parse_status = "failed"
        db.commit()
    add_warning(db, interview_id, "parse", message, code, failure=True)
