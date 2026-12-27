"""后台任务公共设施（Plan §6.1/§6.7 的胶水层）。

FastAPI 接口返回 202 之后，业务任务通过 ``BackgroundTasks`` 在进程内执行
（Plan §1：单进程部署，不引入 Celery/Redis）。任务函数自行开会话、自行
管理状态位，本模块把这些公共动作收敛到这里：

  * ``task_session``         —— 任务专用会话（运行时取 ``db.SessionLocal``，测试可替换）
  * ``add_warning``          —— interviews.warnings 的并发安全追加（SELECT ... FOR UPDATE）
  * ``advance_after_preparation`` —— 解析+分析都完成后置 awaiting_confirm（Plan §6.1 ①）
  * ``run_preparation_tasks`` / ``run_confirmation_tasks`` / ``retry_task`` —— 派发入口（API 层调用）
  * ``reset_zombie_tasks``   —— 启动时复位僵死任务（main.py lifespan 调用）

隐私纪律：日志只记 interview_id 与长度，不记简历内容。
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import ZOMBIE_TASK_MINUTES
from app.core.logger import get_logger
from app.models.orm import Interview, User

log = get_logger(__name__)

# 后台任务状态机（SRS）：pending → running → done / partial / failed
TASK_STATUSES = ("parse", "analysis", "research", "init", "report")


@contextmanager
def task_session() -> Generator[Session, None, None]:
    """任务线程自己的会话。运行时从 ``app.core.db`` 取 SessionLocal，
    便于测试里把 SessionLocal 替换成测试库会话工厂。"""
    from app.core import db as db_module

    session = db_module.SessionLocal()
    try:
        yield session
    finally:
        session.close()


def add_warning(
    db: Session,
    interview_id: int,
    task: str,
    message: str,
    code: int | None = None,
    *,
    failure: bool = False,
    **extra: object,
) -> None:
    """并发安全地追加一条 warning（解析/分析两个线程可能同时写）。

    以 FOR UPDATE 独占该行读-改-写，避免丢更新；独立提交，即使调用方
    之后回滚也不会丢掉提示信息。

    ``failure=True`` 用于任务失败（而非 partial 提示），额外记录
    ``kind="failure"`` 与 ``occurred_at``，供 GET /interviews/{id} 派生
    ``latest_failure``；任务重试成功后由 ``clear_failure_warnings`` 清理。
    """
    statement = select(Interview).where(Interview.id == interview_id).with_for_update()
    interview = db.execute(statement).scalar_one_or_none()
    if interview is None:
        return
    warning: dict[str, object] = {"task": task, "message": message}
    if code is not None:
        warning["code"] = code
    warning.update(extra)
    if failure:
        warning["kind"] = "failure"
        warning["occurred_at"] = datetime.now().isoformat(timespec="seconds")
    warnings = list(interview.warnings or [])
    warnings.append(warning)
    interview.warnings = warnings
    db.commit()


def clear_failure_warnings(interview_id: int, task: str) -> None:
    """任务成功后清理该任务此前的失败提示（只删 kind=failure，不动 partial 等提示）。

    独立事务 + FOR UPDATE，与 add_warning 的并发追加串行，避免丢失其它任务的提示。
    """
    with task_session() as db:
        statement = select(Interview).where(Interview.id == interview_id).with_for_update()
        interview = db.execute(statement).scalar_one_or_none()
        if interview is None or not interview.warnings:
            return
        retained = [
            item for item in interview.warnings
            if not (
                isinstance(item, dict)
                and item.get("task") == task
                and item.get("kind") == "failure"
            )
        ]
        if len(retained) == len(interview.warnings):
            return
        interview.warnings = retained or None
        db.commit()


def merge_token_usage(interview_id: int, input_tokens: int, output_tokens: int) -> None:
    """把 token 用量累加进 interviews.token_usage（Plan §6.6）。

    独立会话 + FOR UPDATE：解析/分析两个线程可能同时完成，避免读-改-写丢更新。
    失败只告警——用量统计丢了不影响业务状态。
    """
    if input_tokens <= 0 and output_tokens <= 0:
        return
    try:
        with task_session() as db:
            statement = (
                select(Interview).where(Interview.id == interview_id).with_for_update()
            )
            interview = db.execute(statement).scalar_one_or_none()
            if interview is None:
                return
            usage = dict(interview.token_usage or {})
            usage["input"] = int(usage.get("input") or 0) + input_tokens
            usage["output"] = int(usage.get("output") or 0) + output_tokens
            interview.token_usage = usage
            db.commit()
    except Exception as exc:  # noqa: BLE001
        log.warning("token 用量累计失败：interview_id=%s err=%s", interview_id, exc)


def advance_after_preparation(interview_id: int) -> None:
    """简历解析与项目分析都「成功结束」后，把状态推进到 awaiting_confirm。

    结束的定义（Plan §6.1 ①）：parse 为 done，analysis 为 done/partial/needs_repos
    （部分失败或缺少仓库不影响确认画像；needs_repos 时用户仍可确认进入面试，
    也可在准备页补填/选择仓库后重新触发分析）；任一 failed 则停在 preparing，等用户重试。
    """
    with task_session() as db:
        statement = select(Interview).where(Interview.id == interview_id).with_for_update()
        interview = db.execute(statement).scalar_one_or_none()
        if interview is None or interview.status != "preparing":
            return
        if interview.parse_status == "done" and interview.analysis_status in (
            "done", "partial", "needs_repos"
        ):
            interview.status = "awaiting_confirm"
            db.commit()
            log.info("准备阶段完成，进入待确认：interview_id=%s", interview_id)


def run_preparation_tasks(interview_id: int) -> None:
    """POST /interviews 的后台任务。

    第 1 阶段抽取简历纯文本；之后两个分支并发：
      A. LLM 解析画像；
      B. 正则抽取 GitHub 地址 → 校验归一化 → 并发分析仓库（或主页列仓库候选）。
    两分支汇合后合并 LLM projects[].repo_url 补充候选、回填关联项目并推进状态。
    """
    from app.core.errors import AppError
    from app.services.project_analysis import finalize_repo_candidates, run_analysis
    from app.services.resume_parser import (
        extract_resume_text_for_task,
        record_parse_failure,
        run_parse,
    )

    try:
        text = extract_resume_text_for_task(interview_id)
    except AppError as exc:
        record_parse_failure(interview_id, exc.code, exc.message)
        _fail_analysis_after_extract_error(interview_id, exc.message, exc.code)
        return
    except Exception as exc:  # noqa: BLE001 —— 后台任务兜底
        log.exception("准备阶段抽取简历文本异常：interview_id=%s", interview_id)
        message = f"简历解析异常：{exc}"
        record_parse_failure(interview_id, None, message)
        _fail_analysis_after_extract_error(interview_id, message, None)
        return

    _run_parallel(
        lambda: run_parse(interview_id, text=text),
        lambda: run_analysis(interview_id, text=text),
    )
    try:
        finalize_repo_candidates(interview_id)
    except Exception as exc:  # noqa: BLE001 —— 候选合并失败不应阻断确认画像
        log.exception("准备阶段候选仓库收尾异常：interview_id=%s", interview_id)
        with task_session() as db:
            add_warning(db, interview_id, "analysis", f"候选仓库收尾异常：{exc}")
    advance_after_preparation(interview_id)


def _fail_analysis_after_extract_error(
    interview_id: int, message: str, code: int | None
) -> None:
    """第 1 阶段文本抽取失败时项目分析也无法提取地址，标 failed 供后续重试。"""
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is not None:
            interview.analysis_status = "failed"
            db.commit()
    with task_session() as db:
        add_warning(
            db, interview_id, "analysis", f"简历文本抽取失败，未进行项目分析：{message}", code,
            failure=True,
        )


def run_confirmation_tasks(interview_id: int) -> None:
    """PUT /interviews/{id}/profile 的后台任务（Plan §6.1 ②）：
    面试官初始化（第一批）∥ 联网核验；核验完成后追加第二批方向。
    初始化完成即置 ready，核验不阻塞开始面试。"""
    from app.services.interviewer_init import run_init
    from app.services.research import run_research

    _run_parallel(
        lambda: run_init(interview_id),
        lambda: run_research(interview_id),
    )


def retry_task(interview_id: int, task: str) -> None:
    """POST /interviews/{id}/retry/{task} 的后台任务。"""
    if task == "parse":
        from app.services.project_analysis import finalize_repo_candidates
        from app.services.resume_parser import run_parse

        run_parse(interview_id)
        try:
            finalize_repo_candidates(interview_id)
        except Exception:  # noqa: BLE001
            log.exception("重试解析后合并候选仓库异常：interview_id=%s", interview_id)
        advance_after_preparation(interview_id)
    elif task == "analysis":
        from app.services.project_analysis import run_analysis

        run_analysis(interview_id)
        advance_after_preparation(interview_id)
    elif task == "research":
        from app.services.research import run_research

        run_research(interview_id)
    elif task == "init":
        from app.services.interviewer_init import run_init

        run_init(interview_id)
    elif task == "report":
        from app.services.report import run_report

        run_report(interview_id)
    else:
        log.warning("重试了未实现的任务类型：%s（interview_id=%s）", task, interview_id)


def _run_parallel(*fns: Callable[[], None]) -> None:
    """并行跑多个任务函数并等待全部结束（BackgroundTasks 本身是串行的）。"""
    threads = [threading.Thread(target=fn, name="ia-task", daemon=False) for fn in fns]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


# --------------------------------------------------------------------------- #
# 启动期维护（main.py lifespan）
# --------------------------------------------------------------------------- #
def reset_zombie_tasks(db: Session) -> int:
    """启动时复位僵死任务（Plan §6.7）：

    * 任务状态为 running 且 updated_at 超过 ZOMBIE_TASK_MINUTES 分钟 → failed +
      warning「服务重启导致任务中断」，用户可通过 retry 接口重新执行；
    * ``generating=1`` 一律复位为 0（P3 的并发互斥标记）。

    返回处理的记录数（仅日志用）。
    """
    cutoff = datetime.now() - timedelta(minutes=ZOMBIE_TASK_MINUTES)
    handled = 0

    # 逐任务列判断（五个状态列任一 running 且超时即僵死）
    zombie_ids: set[int] = set()
    for column in (
        Interview.parse_status,
        Interview.analysis_status,
        Interview.research_status,
        Interview.init_status,
        Interview.report_status,
    ):
        rows = db.execute(
            select(Interview.id).where(Interview.updated_at < cutoff, column == "running")
        ).scalars().all()
        zombie_ids.update(rows)

    for interview_id in zombie_ids:
        interview = db.get(Interview, interview_id)
        if interview is None:
            continue
        for task in TASK_STATUSES:
            if getattr(interview, f"{task}_status") == "running":
                setattr(interview, f"{task}_status", "failed")
                add_warning(
                    db,
                    interview_id,
                    task,
                    "服务重启导致任务中断，可点击重试重新执行",
                    failure=True,
                )
                handled += 1
    db.execute(update(Interview).where(Interview.generating).values(generating=False))
    db.commit()
    if handled:
        log.info("启动期复位僵死任务 %d 个（阈值 %s 分钟）", handled, ZOMBIE_TASK_MINUTES)
    return handled


def load_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)
