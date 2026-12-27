"""面试 CRUD 与准备流程（Plan §7：/interviews 系列）。

P1：创建（multipart 上传 + 仓库地址 → 202 后台解析 ∥ 分析）、
列表 / 详情（向导页轮询）、确认画像与面试配置、重试任务、删除。
P2：确认后派发「面试官初始化 ∥ 联网核验」，重试支持 research / init。
P3 的流式对话与控制接口见 api/stream.py。

上传校验顺序（SRS O4 错误码）：扩展名 40001 → 大小 40002 → 仓库地址 40000。
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import (
    ALLOWED_EXTENSIONS,
    MAX_REPOS,
    RATE_LIMIT_CREATE_INTERVIEW_PER_USER,
    RATE_LIMIT_REPORT_RETRY_PER_USER,
    UPLOAD_MAX_BYTES,
)
from app.core.db import get_db
from app.core.deps import get_current_user, get_owned_interview
from app.core.errors import PARAM_INVALID, RESUME_FORMAT_UNSUPPORTED, RESUME_TOO_LARGE, STATE_INVALID, AppError
from app.core.logger import get_logger
from app.core.rate_limit import enforce
from app.models.orm import Interview, Message, User
from app.models.schemas import (
    InterviewConfig,
    InterviewCreated,
    InterviewDetail,
    InterviewOverview,
    InterviewSummary,
    Persona,
    ProfileConfirmRequest,
    QuestionDirection,
    RetryAccepted,
    RepoCandidate,
    RepoSelectionRequest,
    ResumeProfile,
    VerificationItem,
    normalize_profile,
    ProjectReport,
)
from app.services import storage
from app.services.interview_engine import lock_interview, require_idle
from app.services.interview_views import (
    build_overview,
    build_progress,
    interview_duration,
    latest_task_failure,
)
from app.services.quota import queued_position
from app.services.tasks import retry_task, run_confirmation_tasks, run_preparation_tasks

log = get_logger(__name__)

router = APIRouter(prefix="/interviews", tags=["面试"])

# 可重试任务与对应的面试状态
_RETRY_ALLOWED_STATES: dict[str, tuple[str, ...]] = {
    "parse": ("preparing",),
    "analysis": ("preparing",),
    "research": ("initializing", "ready"),
    "init": ("initializing", "ready"),
    "report": ("finished",),
}


@router.post("", response_model=InterviewCreated, status_code=202)
def create_interview(
    request: Request,
    background_tasks: BackgroundTasks,
    resume: Annotated[UploadFile, File(description="简历文件（pdf/docx/txt/md，≤10MB）")],
    repo_urls: Annotated[
        list[str] | None,
        Form(description="可选：手工指定 GitHub 公开仓库 1~3 个；不填则从简历文本自动识别"),
    ] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewCreated:
    """上传简历（仓库来源默认改为简历自动识别；仍兼容可选手工 repo_urls）。

    落盘建记录后后台：抽文本 → 「LLM 简历解析 ∥ 正则抽地址+并发仓库分析」。
    """
    enforce(request, "create-interview", limit=RATE_LIMIT_CREATE_INTERVIEW_PER_USER, user_id=user.id)
    # ── 简历文件校验 ──────────────────────────────────────────────────────
    filename = resume.filename or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    dotted = f".{ext}"
    if dotted not in ALLOWED_EXTENSIONS:
        raise AppError(
            RESUME_FORMAT_UNSUPPORTED,
            f"简历格式不支持：仅支持 {' / '.join(ALLOWED_EXTENSIONS)}",
            status=400,
        )
    data = resume.file.read()
    if not data:
        raise AppError(RESUME_FORMAT_UNSUPPORTED, "简历文件为空", status=400)
    if len(data) > UPLOAD_MAX_BYTES:
        raise AppError(RESUME_TOO_LARGE, f"简历文件超过 {UPLOAD_MAX_BYTES // (1024 * 1024)} MB 上限", status=400)

    # ── 仓库地址校验（可选手工覆盖；不填时由简历文本抽取）─────────────────
    urls = _validate_repo_urls(repo_urls, required=False)

    # ── 落盘 + 建记录 ────────────────────────────────────────────────────
    relative_path = storage.save_resume(data, dotted)
    interview = Interview(
        user_id=user.id,
        status="preparing",
        resume_path=relative_path,
        repo_urls=urls,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    log.info(
        "创建面试：interview_id=%s user_id=%s 简历 %d 字节 仓库 %d 个",
        interview.id,
        user.id,
        len(data),
        len(urls),
    )

    # ── 后台：简历解析 ∥ 项目分析（Plan §6.1 ①）─────────────────────────
    background_tasks.add_task(run_preparation_tasks, interview.id)
    return InterviewCreated(id=interview.id, status=interview.status)


@router.put("/{interview_id}/repos", response_model=RetryAccepted, status_code=202)
def update_interview_repos(
    body: RepoSelectionRequest,
    background_tasks: BackgroundTasks,
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
) -> RetryAccepted:
    """用户补填/选择 1~3 个仓库后重新触发项目分析（needs_repos / 候选选择场景）。"""
    if interview.status not in ("preparing", "awaiting_confirm"):
        raise AppError(
            STATE_INVALID,
            "当前状态不允许修改仓库地址",
            detail={"status": interview.status},
            status=422,
        )
    if interview.analysis_status in ("pending", "running"):
        raise AppError(
            STATE_INVALID,
            "项目分析正在进行中，请等待当前任务结束",
            detail={"analysis_status": interview.analysis_status},
            status=422,
        )
    urls = _validate_repo_urls(body.repo_urls, required=True)
    urls_lower = {u.lower() for u in urls}
    profile = dict(interview.profile) if interview.profile else None
    projects = list((profile or {}).get("projects") or [])
    project_by_id = {str(p.get("id")): p for p in projects if p.get("id")}
    # 用户手动匹配：只接受本次选中仓库 + 本场画像中存在的项目 id
    project_to_url: dict[str, str] = {}
    url_to_project: dict[str, tuple[str, str]] = {}
    for match in body.project_matches:
        url = (match.url or "").strip()
        pid = (match.project_id or "").strip()
        if not url or url.lower() not in urls_lower:
            continue
        project = project_by_id.get(pid)
        if project is None:
            continue
        project_to_url[pid] = url
        url_to_project[url.lower()] = (pid, str(project.get("name") or ""))
    if profile is not None and project_to_url:
        for project in projects:
            pid = str(project.get("id") or "")
            if pid in project_to_url:
                project["repo_url"] = project_to_url[pid]
        profile["projects"] = projects
        interview.profile = profile
    candidates = list(interview.repo_candidates or [])
    seen = {str(c.get("url") or "").lower() for c in candidates if c.get("url")}
    for url in urls:
        assigned = url_to_project.get(url.lower())
        if url.lower() not in seen:
            seen.add(url.lower())
            candidates.append(
                {
                    "url": url,
                    "source": "manual",
                    "project_id": assigned[0] if assigned else None,
                    "project_name": assigned[1] if assigned else None,
                    "score": None,
                    "description": None,
                    "language": None,
                    "stars": None,
                }
            )
        elif assigned:
            for candidate in candidates:
                if str(candidate.get("url") or "").lower() == url.lower():
                    candidate["project_id"] = assigned[0]
                    candidate["project_name"] = assigned[1]
    interview.repo_urls = urls
    interview.repo_candidates = candidates or None
    interview.project_reports = None
    interview.analysis_status = "pending"
    db.commit()
    background_tasks.add_task(retry_task, interview.id, "analysis")
    log.info("用户提交仓库选择：interview_id=%s 仓库 %d 个", interview.id, len(urls))
    return RetryAccepted(id=interview.id, task="analysis", status=interview.status)


@router.get("", response_model=list[InterviewSummary])
def list_interviews(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InterviewSummary]:
    """本人历史面试（首页列表）。"""
    interviews = db.scalars(
        select(Interview)
        .where(Interview.user_id == user.id)
        .order_by(Interview.created_at.desc(), Interview.id.desc())
    ).all()
    counts = _candidate_answer_counts(db, user.id)
    return [_summary(iv, counts.get(iv.id, 0)) for iv in interviews]


@router.get("/overview", response_model=InterviewOverview)
def get_interview_overview(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewOverview:
    """本人训练档案概览（实时聚合，不落库；未评分/样本不足时不补零）。"""
    interviews = db.scalars(select(Interview).where(Interview.user_id == user.id)).all()
    counts = _candidate_answer_counts(db, user.id)
    return build_overview(list(interviews), counts)


@router.get("/{interview_id}", response_model=InterviewDetail)
def get_interview(
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
) -> InterviewDetail:
    """详情：五个任务状态 + D1/D2（向导页轮询本接口，Plan §7）。"""
    return _detail(interview, db)


@router.put("/{interview_id}/profile", response_model=InterviewDetail)
def confirm_profile(
    body: ProfileConfirmRequest,
    background_tasks: BackgroundTasks,
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
) -> InterviewDetail:
    """确认画像与面试配置（Plan §6.1 ②）。

    保存用户修改后的 D1 与 config，状态 → initializing，后台并行：
      * 面试官初始化（第一批）：D4 + 第 1、2、3、5 阶段方向 → ready；
      * 联网核验：D3 → 完成后追加第 4 阶段方向（核验不阻塞开始）。
    """
    if interview.status != "awaiting_confirm":
        raise AppError(
            STATE_INVALID,
            "当前状态不允许确认画像（需先完成简历解析与项目分析）",
            detail={"status": interview.status},
            status=422,
        )

    profile = normalize_profile(body.profile)
    interview.profile = profile.model_dump()
    interview.config = body.config.model_dump()
    interview.status = "initializing"
    db.commit()
    db.refresh(interview)
    log.info("画像已确认：interview_id=%s config=%s", interview.id, body.config.model_dump())

    # 后台：面试官初始化 ∥ 联网核验（Plan §6.1 ②）
    background_tasks.add_task(run_confirmation_tasks, interview.id)
    return _detail(interview, db)


@router.post("/{interview_id}/retry/{task}", response_model=RetryAccepted, status_code=202)
def retry_interview_task(
    task: str,
    request: Request,
    background_tasks: BackgroundTasks,
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
) -> RetryAccepted:
    """重试失败的后台任务（Plan §6.7 / §7）。"""
    if task in ("report", "research", "init"):
        enforce(request, "report", limit=RATE_LIMIT_REPORT_RETRY_PER_USER, user_id=interview.user_id)
    if task not in _RETRY_ALLOWED_STATES:
        raise AppError(
            PARAM_INVALID,
            f"不支持的任务类型 {task!r}（当前支持：{' / '.join(_RETRY_ALLOWED_STATES)}）",
            status=400,
        )
    if task == "report":
        interview = lock_interview(db, interview.id)
    if interview.status not in _RETRY_ALLOWED_STATES[task]:
        raise AppError(
            STATE_INVALID,
            "当前状态不允许重试该任务",
            detail={"status": interview.status, "task": task},
            status=422,
        )
    if getattr(interview, f"{task}_status") != "failed":
        raise AppError(
            STATE_INVALID,
            f"任务 {task} 当前状态为 {getattr(interview, f'{task}_status')}，无需重试",
            status=422,
        )

    if task == "report":
        interview.report_status = "pending"
        db.commit()
    background_tasks.add_task(retry_task, interview.id, task)
    log.info("重试任务：interview_id=%s task=%s", interview.id, task)
    return RetryAccepted(id=interview.id, task=task, status=interview.status)


@router.delete("/{interview_id}", status_code=204)
def delete_interview(
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
) -> None:
    """删除面试：级联删除消息（外键 ON DELETE CASCADE）与简历原件。"""
    interview = lock_interview(db, interview.id)
    require_idle(interview)
    if interview.resume_path and storage.remove_resume(interview.resume_path):
        log.info("已删除简历原件：interview_id=%s", interview.id)
    db.delete(interview)
    db.commit()
    log.info("已删除面试：interview_id=%s", interview.id)


# --------------------------------------------------------------------------- #
# 内部工具
# --------------------------------------------------------------------------- #
def _validate_repo_urls(repo_urls: list[str] | None, *, required: bool = True) -> list[str]:
    from app.agent.tools.github import parse_repo_url

    # 去空白去重，保持顺序
    seen: dict[str, None] = {}
    for url in repo_urls or []:
        url = (url or "").strip()
        if url:
            seen.setdefault(url, None)
    urls = list(seen)
    if not urls:
        if required:
            raise AppError(PARAM_INVALID, "请提供 1~3 个 GitHub 公开仓库地址", status=400)
        return []
    # 数量上限按原始条目判断（仅公开仓库 1~3 个）
    raw_count = len(repo_urls or [])
    if not (1 <= raw_count <= MAX_REPOS):
        raise AppError(
            PARAM_INVALID,
            f"仓库地址数量须为 1~{MAX_REPOS} 个（收到 {raw_count} 个）",
            status=400,
        )
    for url in urls:
        parse_repo_url(url)  # 不合法 → 40000（报错信息含具体地址）
    return urls


def _candidate_answer_counts(db: Session, user_id: int) -> dict[int, int]:
    """一次分组查询取本人各场面试的候选人作答数，避免列表 N+1。"""
    rows = db.execute(
        select(Message.interview_id, func.count(Message.id))
        .join(Interview, Interview.id == Message.interview_id)
        .where(Interview.user_id == user_id, Message.role == "candidate")
        .group_by(Message.interview_id)
    ).all()
    return {int(interview_id): int(count) for interview_id, count in rows}


def _summary(iv: Interview, answer_count: int = 0) -> InterviewSummary:
    return InterviewSummary(
        id=iv.id,
        status=iv.status,
        stage=iv.stage,
        position=(iv.config or {}).get("position"),
        total_score=float(iv.total_score) if iv.total_score is not None else None,
        report_status=iv.report_status,
        answer_count=answer_count,
        duration_s=interview_duration(iv.started_at, iv.ended_at),
        created_at=iv.created_at,
    )


def _detail(iv: Interview, db: Session | None = None) -> InterviewDetail:
    position = None
    if db is not None and iv.status == "queued":
        try:
            position = queued_position(db, iv)
        except Exception:  # noqa: BLE001
            position = None
    return InterviewDetail(
        id=iv.id,
        status=iv.status,
        stage=iv.stage,
        parse_status=iv.parse_status,
        analysis_status=iv.analysis_status,
        research_status=iv.research_status,
        init_status=iv.init_status,
        report_status=iv.report_status,
        generating=iv.generating,
        repo_urls=iv.repo_urls,
        repo_candidates=(
            [RepoCandidate.model_validate(c) for c in iv.repo_candidates]
            if iv.repo_candidates
            else None
        ),
        homepage_urls=iv.homepage_urls,
        profile=ResumeProfile.model_validate(iv.profile) if iv.profile else None,
        project_reports=(
            [ProjectReport.model_validate(r) for r in iv.project_reports]
            if iv.project_reports
            else None
        ),
        verification_items=(
            [VerificationItem.model_validate(i) for i in iv.verification_items]
            if iv.verification_items
            else None
        ),
        persona=Persona.model_validate(iv.persona) if iv.persona else None,
        directions=(
            [QuestionDirection.model_validate(d) for d in iv.directions]
            if iv.directions
            else None
        ),
        config=InterviewConfig.model_validate(iv.config) if iv.config else None,
        queue_position=position,
        warnings=iv.warnings,
        latest_failure=latest_task_failure(iv),
        progress=build_progress(iv.directions),
        total_score=float(iv.total_score) if iv.total_score is not None else None,
        created_at=iv.created_at,
        started_at=iv.started_at,
        ended_at=iv.ended_at,
    )
