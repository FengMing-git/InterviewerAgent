"""P3：面试 SSE、控制指令和消息恢复。"""

from datetime import datetime
from queue import Empty, SimpleQueue
from threading import Thread

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from openai import APITimeoutError
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_owned_interview
from app.core.errors import INTERNAL, STATE_INVALID, UPSTREAM_TIMEOUT, AppError
from app.core.logger import get_logger
from app.core.sse import sse_event
from app.models.orm import Interview, Message
from app.models.schemas import AnswerRequest, InterviewCreated, MessageOut
from app.services.interview_engine import (
    lock_interview, messages_query, release, require_idle, reserve, run_round,
)
from app.services.state_machine import STAGE_NAMES

router = APIRouter(prefix="/interviews", tags=["面试"])
log = get_logger(__name__)


def _message_events(message: MessageOut, status: str):
    yield sse_event("stage", {"stage": message.stage, "name": STAGE_NAMES[message.stage]})
    for i in range(0, len(message.content), 12):
        yield sse_event("token", {"text": message.content[i:i + 12]})
    yield sse_event("done", {"message_id": message.id, "interview_status": status})


def _stream(db: Session, interview: Interview, action: str, body: AnswerRequest | None = None):
    interview_id = interview.id
    turn = reserve(db, interview_id, action, body)
    if isinstance(turn, MessageOut):
        frames = _message_events(turn, interview.status)
    else:
        events: SimpleQueue[str | None] = SimpleQueue()

        def work() -> None:
            try:
                message, status = run_round(turn, lambda event, data: events.put(sse_event(event, data)))
            except Exception as exc:
                try:
                    release(interview_id)
                except Exception:
                    log.error("生成标记复位失败：interview_id=%s", interview_id)
                log.warning("面试生成失败：interview_id=%s type=%s", interview_id, type(exc).__name__)
                code = exc.code if isinstance(exc, AppError) else (
                    UPSTREAM_TIMEOUT if isinstance(exc, APITimeoutError) else INTERNAL
                )
                events.put(sse_event("error", {"code": code, "message": "生成失败，请重试本轮"}))
            else:
                for frame in _message_events(message, status):
                    events.put(frame)
            finally:
                events.put(None)

        # 独立完成定稿和复位，浏览器主动断开或刷新不会中断数据库写入。
        try:
            Thread(target=work, name="ia-interview-round", daemon=True).start()
        except RuntimeError:
            release(interview_id)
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
def start(interview: Interview = Depends(get_owned_interview), db: Session = Depends(get_db)):
    return _stream(db, interview, "start")


@router.post("/{interview_id}/answers")
def answer(body: AnswerRequest, interview: Interview = Depends(get_owned_interview), db: Session = Depends(get_db)):
    return _stream(db, interview, "next", body)


@router.post("/{interview_id}/skip")
def skip(interview: Interview = Depends(get_owned_interview), db: Session = Depends(get_db)):
    return _stream(db, interview, "skip")


@router.post("/{interview_id}/finish", response_model=InterviewCreated)
def finish(interview: Interview = Depends(get_owned_interview), db: Session = Depends(get_db)):
    interview = lock_interview(db, interview.id)
    require_idle(interview)
    if interview.status not in ("running", "finished"):
        raise AppError(STATE_INVALID, "当前状态不允许结束面试", status=422)
    if interview.status == "running":
        interview.status = "finished"
        interview.ended_at = datetime.now()
        interview.directions = [dict(d, state="done") for d in interview.directions or []]
        db.commit()  # 报告生成由 P4 接入
    return InterviewCreated(id=interview.id, status=interview.status)


@router.get("/{interview_id}/messages", response_model=list[MessageOut])
def messages(after_seq: int = Query(default=0, ge=0), interview: Interview = Depends(get_owned_interview),
             db: Session = Depends(get_db)):
    return db.scalars(messages_query(interview.id).where(Message.seq > after_seq)).all()
