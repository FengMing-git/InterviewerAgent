"""P3/P5：面试 SSE、控制指令（跳过/结束/停止生成）和消息恢复。"""

from datetime import datetime
from queue import Empty, SimpleQueue
from threading import Thread

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.responses import StreamingResponse
from openai import APITimeoutError
from sqlalchemy.orm import Session

from app.config import (
    RATE_LIMIT_LLM_ROUND_PER_USER,
    RATE_LIMIT_REPORT_RETRY_PER_USER,
)
from app.core.db import get_db
from app.core.deps import get_owned_interview
from app.core.errors import INTERNAL, STATE_INVALID, UPSTREAM_TIMEOUT, AppError
from app.core.logger import get_logger
from app.core.rate_limit import enforce
from app.core.sse import sse_event
from app.models.orm import Interview, Message
from app.models.schemas import AnswerRequest, InterviewCreated, MessageOut, StopGenerationResponse
from app.services.interview_engine import (
    GenerationCancelled,
    lock_interview,
    messages_query,
    release,
    require_idle,
    reserve,
    run_round,
)
from app.services.quota import QueueResult, refund_start_quota
from app.services.report import run_report
from app.services.state_machine import STAGE_NAMES
from app.services.tasks import task_session

router = APIRouter(prefix="/interviews", tags=["面试"])
log = get_logger(__name__)


def _message_events(message: MessageOut, status: str):
    yield sse_event("stage", {"stage": message.stage, "name": STAGE_NAMES[message.stage]})
    for i in range(0, len(message.content), 12):
        yield sse_event("token", {"text": message.content[i:i + 12]})
    yield sse_event("done", {"message_id": message.id, "interview_status": status})


def _queue_events(result: QueueResult):
    yield sse_event("status", {"text": result.message})
    yield sse_event("done", {"message_id": 0, "interview_status": result.status})


def _current_status(interview_id: int) -> str | None:
    try:
        with task_session() as db:
            row = db.get(Interview, interview_id)
            return row.status if row else None
    except Exception:  # noqa: BLE001
        return None


def _stream(db: Session, interview: Interview, action: str, body: AnswerRequest | None = None):
    interview_id = interview.id
    turn = reserve(db, interview_id, action, body)
    if isinstance(turn, MessageOut):
        frames = _message_events(turn, _current_status(interview_id) or interview.status)
    elif isinstance(turn, QueueResult):
        frames = _queue_events(turn)
    else:
        events: SimpleQueue[str | None] = SimpleQueue()

        def work() -> None:
            cancelled = False
            final_status = turn.interview.status
            try:
                message, final_status = run_round(
                    turn, lambda event, data: events.put(sse_event(event, data)),
                )
            except GenerationCancelled:
                cancelled = True
                final_status = _current_status(interview_id) or final_status
                try:
                    release(interview_id, turn.generation_id)
                except Exception:  # noqa: BLE001 —— 停止后的清理失败不影响新任务
                    log.warning("已取消任务清理失败：interview_id=%s", interview_id)
                events.put(sse_event("status", {"text": "已停止本轮生成"}))
                events.put(sse_event("done", {"message_id": 0, "interview_status": final_status}))
            except Exception as exc:
                try:
                    # 仅当该 generation 仍是当前任务时才复位，避免旧任务误清新任务的锁
                    release(interview_id, turn.generation_id)
                except Exception:
                    log.error("生成标记复位失败：interview_id=%s", interview_id)
                log.warning("面试生成失败：interview_id=%s type=%s", interview_id, type(exc).__name__)
                code = exc.code if isinstance(exc, AppError) else (
                    UPSTREAM_TIMEOUT if isinstance(exc, APITimeoutError) else INTERNAL
                )
                events.put(sse_event("error", {"code": code, "message": "生成失败，请重试本轮"}))
            else:
                for frame in _message_events(message, final_status):
                    events.put(frame)
            finally:
                events.put(None)
            # 先结束 SSE，再在独立的单轮线程中生成报告；刷新或断线不影响派发。
            if not cancelled and final_status == "finished":
                run_report(interview_id)

        # 独立完成定稿和复位，浏览器主动断开或刷新不会中断数据库写入。
        try:
            Thread(target=work, name="ia-interview-round", daemon=True).start()
        except RuntimeError:
            release(interview_id, turn.generation_id)
            raise

        def consume():
            while True:
                try:
                    frame = events.get(timeout=10)
                except Empty:
                    yield ": keep-alive\n\n"
                    continue
                if frame is None:
                    return
                yield frame

        frames = consume()
    return StreamingResponse(frames, media_type="text/event-stream", headers={
        "Cache-Control": "no-cache", "X-Accel-Buffering": "no",
    })


@router.post("/{interview_id}/start")
def start(
    request: Request,
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
):
    enforce(request, "llm-round", limit=RATE_LIMIT_LLM_ROUND_PER_USER, user_id=interview.user_id)
    return _stream(db, interview, "start")


@router.post("/{interview_id}/answers")
def answer(
    request: Request,
    body: AnswerRequest,
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
):
    enforce(request, "llm-round", limit=RATE_LIMIT_LLM_ROUND_PER_USER, user_id=interview.user_id)
    return _stream(db, interview, "next", body)


@router.post("/{interview_id}/skip")
def skip(
    request: Request,
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
):
    enforce(request, "llm-round", limit=RATE_LIMIT_LLM_ROUND_PER_USER, user_id=interview.user_id)
    return _stream(db, interview, "skip")


@router.post("/{interview_id}/stop", response_model=StopGenerationResponse)
@router.post("/{interview_id}/stop-generation", response_model=StopGenerationResponse)
@router.post("/{interview_id}/cancel", response_model=StopGenerationResponse)
def stop_generation(
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
) -> StopGenerationResponse:
    """停止当前生成（幂等）：取消业务结果提交并立即释放生成锁。

    注意：底层模型供应商请求可能仍在上游执行（无法保证立即中止推理/计费）；
    这里保证本地不再等待结果、旧任务返回后不会写回或推进阶段/触发报告。
    """
    interview = lock_interview(db, interview.id)
    interview_id = interview.id
    if interview.generating:
        # 开场尚未成功落库：回到 ready 并返还本次免费额度
        if interview.started_at is None and interview.status == "running":
            interview.status = "ready"
            refund_start_quota(db, interview)
        # 递增 generation 使旧任务结果失效；新任务可立即预约新的 generation
        interview.generation_id = int(interview.generation_id or 0) + 1
        interview.generating = False
        status = interview.status
        db.commit()
        log.info("用户停止生成：interview_id=%s", interview_id)
        return StopGenerationResponse(
            id=interview_id, status=status, generating=False, stopped=True,
        )
    status = interview.status
    db.rollback()
    return StopGenerationResponse(
        id=interview_id, status=status, generating=False, stopped=False,
    )


@router.post("/{interview_id}/finish", response_model=InterviewCreated)
def finish(
    request: Request,
    background_tasks: BackgroundTasks,
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
):
    enforce(request, "report", limit=RATE_LIMIT_REPORT_RETRY_PER_USER, user_id=interview.user_id)
    interview = lock_interview(db, interview.id)
    require_idle(interview)
    if interview.status not in ("running", "finished"):
        raise AppError(STATE_INVALID, "当前状态不允许结束面试", status=422)
    if interview.status == "running":
        interview.status = "finished"
        interview.ended_at = datetime.now()
        interview.directions = [dict(d, state="done") for d in interview.directions or []]
    # 允许对升级前已结束、尚未派发的面试补生成；任务内持行锁领取，避免重复计费。
    if interview.report_status == "pending":
        background_tasks.add_task(run_report, interview.id)
    db.commit()
    return InterviewCreated(id=interview.id, status=interview.status)


def _has_evidence(message: Message, key: str) -> bool:
    """消息是否引用指定证据：提问依据或回答核实（V-xxx）均算命中。"""
    if not key:
        return False
    if key in (message.evidence_ids or []):
        return True
    verify = message.verify_result
    return isinstance(verify, dict) and verify.get("id") == key


@router.get("/{interview_id}/messages", response_model=list[MessageOut])
def messages(
    after_seq: int = Query(default=0, ge=0),
    stage: int | None = Query(default=None, ge=1, le=5, description="可选：只返回指定面试阶段的消息"),
    evidence_id: str | None = Query(
        default=None, min_length=1, max_length=32,
        description="可选：只返回引用该证据编号（F/C/V）的消息",
    ),
    interview: Interview = Depends(get_owned_interview),
    db: Session = Depends(get_db),
):
    """按 seq 返回消息；after_seq / stage / evidence_id 为可选且同时生效（AND）。"""
    rows = list(db.scalars(messages_query(interview.id).where(Message.seq > after_seq)))
    if stage is not None:
        rows = [message for message in rows if message.stage == stage]
    if evidence_id is not None:
        key = evidence_id.strip()
        rows = [message for message in rows if _has_evidence(message, key)]
    return rows
