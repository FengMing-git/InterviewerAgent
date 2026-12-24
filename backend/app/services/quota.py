"""每日免费额度与活动会话计数（P5）。

设计要点：
  * 免费额度扣除在「开始面试预约」的同一数据库事务内完成，并与全局命名锁
    ``GET_LOCK('ia_start_session')`` 串行化，保证并发不突破上限；
  * 排队只改状态为 queued，不提前消耗额度；
  * 是否使用自定义模型与 ``agent.llm.resolve_llm_target`` 共用同一判定
    （解密失败回落项目密钥时按免费额度计）；
  * 开场生成失败/取消且尚未成功持久化开场时返还本次额度，避免故障空耗；
  * 日期按应用服务器本地日期跨日重置（部署文档约定服务器为东八区）。
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterator

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.agent.llm import uses_custom_llm
from app.config import FREE_INTERVIEWS_PER_DAY, MAX_ACTIVE_SESSIONS
from app.core.errors import INTERNAL, QUOTA_EXCEEDED, STATE_INVALID, AppError
from app.core.logger import get_logger
from app.models.orm import Interview, User

log = get_logger(__name__)

START_LOCK_NAME = "ia_start_session"


@dataclass(slots=True)
class QueueResult:
    interview_id: int
    status: str
    position: int
    message: str


def today() -> date:
    """额度统计日期（独立函数便于测试冻结时间）。"""
    return datetime.now().date()


def effective_quota_used(user: User, on_date: date | None = None) -> int:
    on_date = on_date or today()
    if user.quota_date != on_date:
        return 0
    return max(0, int(user.quota_used or 0))


def quota_remaining(user: User, using_custom: bool | None = None, on_date: date | None = None) -> int:
    if using_custom is None:
        using_custom = uses_custom_llm(user)
    if using_custom:
        return FREE_INTERVIEWS_PER_DAY
    return max(0, FREE_INTERVIEWS_PER_DAY - effective_quota_used(user, on_date))


def running_session_count(db: Session) -> int:
    return int(db.scalar(
        select(func.count()).select_from(Interview).where(Interview.status == "running")
    ) or 0)


def queued_position(db: Session, interview: Interview) -> int:
    """排队位置（按进入排队时间估算，仅作展示；不承诺严格 FIFO 抢占）。"""
    earlier = db.scalar(
        select(func.count()).select_from(Interview).where(
            Interview.status == "queued",
            Interview.id != interview.id,
            Interview.updated_at <= interview.updated_at,
        )
    )
    return int(earlier or 0) + 1


@contextmanager
def start_serialization_lock(db: Session, timeout: int = 30) -> Iterator[None]:
    """使用独立 MySQL 连接持有全局命名锁，覆盖活跃计数+额度+状态提交。

    独立连接避免与业务事务的 commit/rollback 生命周期耦合；连接池已扩容以
    支持并发 start 请求同时持有锁连接与会话连接。
    """
    bind = db.get_bind()
    engine = getattr(bind, "engine", bind)
    lock_conn = engine.connect()
    try:
        acquired = lock_conn.execute(
            text("SELECT GET_LOCK(:name, :timeout)"),
            {"name": START_LOCK_NAME, "timeout": timeout},
        ).scalar()
        if acquired != 1:
            raise AppError(INTERNAL, "服务繁忙，请稍后重试", status=503)
        try:
            yield
        finally:
            lock_conn.execute(text("SELECT RELEASE_LOCK(:name)"), {"name": START_LOCK_NAME})
            lock_conn.commit()
    finally:
        lock_conn.close()


def prepare_start_slot(db: Session, interview: Interview, user: User) -> QueueResult | None:
    """在已持有面试行锁（与全局锁）的事务内执行额度/容量判定。

    返回 QueueResult 表示已置 queued（调用方提交事务后返回排队信息）；
    返回 None 表示允许开始，调用方需在同一事务继续置 running 并扣额度。
    这里的容量检查与状态更新由调用方在同一锁/事务内完成。
    """
    using_custom = uses_custom_llm(user)
    # 先确认额度（不扣费）：额度不足直接 42902，不进入 running/queued
    if not using_custom:
        on_date = today()
        used = effective_quota_used(user, on_date)
        if used >= FREE_INTERVIEWS_PER_DAY:
            raise AppError(
                QUOTA_EXCEEDED,
                f"今日免费面试额度已用完（每日 {FREE_INTERVIEWS_PER_DAY} 场），明天重置或配置自定义模型",
                detail={"limit": FREE_INTERVIEWS_PER_DAY, "used": used},
                status=429,
            )

    if running_session_count(db) >= MAX_ACTIVE_SESSIONS:
        interview.status = "queued"
        db.flush()
        position = queued_position(db, interview)
        return QueueResult(
            interview_id=interview.id,
            status="queued",
            position=position,
            message=f"当前面试人数已达上限（{MAX_ACTIVE_SESSIONS} 个），已进入排队第 {position} 位，请稍候……",
        )

    # 允许开始：在同一事务扣额度/置 running/记录本场是否占用免费额度
    if using_custom:
        interview.uses_free_quota = False
    else:
        on_date = today()
        used = effective_quota_used(user, on_date)
        user.quota_date = on_date
        user.quota_used = used + 1
        interview.uses_free_quota = True
    interview.status = "running"
    return None


def refund_start_quota(db: Session, interview: Interview) -> None:
    """开场未成功持久化时返还本场免费额度（幂等，调用方需已锁面试行）。"""
    if not interview.uses_free_quota:
        return
    on_date = today()
    user = db.scalar(select(User).where(User.id == interview.user_id).with_for_update())
    if user is not None and user.quota_date == on_date and (user.quota_used or 0) > 0:
        user.quota_used = int(user.quota_used) - 1
    interview.uses_free_quota = False


def queue_start_or_validate_status(interview: Interview) -> None:
    """兼容占位：状态检查由 interview_engine.reserve 统一执行。"""
    if interview.status not in ("ready", "queued"):
        raise AppError(STATE_INVALID, "当前状态不允许开始面试", status=422)
