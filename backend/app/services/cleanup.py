"""简历原件 30 天自动清理（P5，REQ-029/REQ-035）。

约束：
  * 只处理 interviews.resume_path 指向 backend/uploads/ 下的随机文件名，
    任何解析到上传目录之外的路径都跳过，不删除其它文件；
  * 删除成功或文件已不存在才清空 resume_path；删除失败保留路径供下次重试；
  * 文件删除成功但 DB 更新失败时，下次运行会因文件缺失而补清 DB 路径；
  * 不删除面试记录/消息/画像/报告，不记录简历正文或文件名等敏感内容。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import RESUME_RETENTION_DAYS, settings
from app.core.logger import get_logger
from app.models.orm import Interview
from app.services.tasks import task_session

log = get_logger(__name__)


@dataclass
class CleanupStats:
    scanned: int = 0
    deleted_files: int = 0
    missing_files: int = 0
    failed_files: int = 0
    failed_db: int = 0
    cleared_records: int = 0

    def as_dict(self) -> dict[str, int]:
        return asdict(self)


def _safe_upload_path(relative: str | None, upload_dir: Path) -> Path | None:
    if not relative:
        return None
    # resume_path 约定为 uploads/{uuid}{ext}；拒绝绝对路径、穿越段及其它目录
    normalized = relative.replace("\\", "/")
    if normalized.startswith("/") or ".." in normalized.split("/"):
        return None
    parts = normalized.split("/")
    if len(parts) != 2 or parts[0] != "uploads" or not parts[1]:
        return None
    name = parts[1]
    if name in {".", ".."} or "/" in name:
        return None
    root = upload_dir.resolve()
    candidate = (upload_dir / name).resolve()
    if candidate.parent != root:
        return None
    return candidate


def cleanup_expired_resumes(
    *,
    now: datetime | None = None,
    upload_dir: Path | None = None,
    db: Session | None = None,
    retention_days: int = RESUME_RETENTION_DAYS,
) -> dict[str, int]:
    """清理超过保留期的简历原件并清空 resume_path；可重复执行、失败可恢复。"""
    stats = CleanupStats()
    cutoff = (now or datetime.now()) - timedelta(days=retention_days)
    base_dir = upload_dir or settings.upload_dir

    def run(session: Session) -> dict[str, int]:
        nonlocal stats
        ids = list(session.scalars(
            select(Interview.id).where(
                Interview.resume_path.is_not(None),
                Interview.created_at < cutoff,
            ).order_by(Interview.id)
        ).all())
        session.commit()
        for interview_id in ids:
            stats.scanned += 1
            try:
                row = session.scalar(
                    select(Interview).where(Interview.id == interview_id)
                    .with_for_update().execution_options(populate_existing=True)
                )
                if row is None:
                    session.rollback()
                    continue
                if not row.resume_path or row.created_at >= cutoff:
                    session.commit()
                    continue
                path = _safe_upload_path(row.resume_path, base_dir)
                if path is None:
                    log.warning("清理跳过：resume_path 不在上传目录内 interview_id=%s", interview_id)
                    session.rollback()
                    continue
                if path.exists():
                    try:
                        path.unlink()
                        stats.deleted_files += 1
                    except OSError as exc:
                        stats.failed_files += 1
                        log.warning(
                            "清理删除简历原件失败：interview_id=%s err_type=%s",
                            interview_id,
                            type(exc).__name__,
                        )
                        session.rollback()
                        continue
                else:
                    stats.missing_files += 1
                row.resume_path = None
                try:
                    session.commit()
                    stats.cleared_records += 1
                except Exception as exc:  # noqa: BLE001
                    stats.failed_db += 1
                    session.rollback()
                    log.warning(
                        "清理更新 resume_path 失败：interview_id=%s err_type=%s",
                        interview_id,
                        type(exc).__name__,
                    )
            except Exception as exc:  # noqa: BLE001
                stats.failed_db += 1
                session.rollback()
                log.warning(
                    "清理记录异常：interview_id=%s err_type=%s",
                    interview_id,
                    type(exc).__name__,
                )
        return stats.as_dict()

    if db is not None:
        return run(db)
    with task_session() as session:
        return run(session)


def run_cleanup_once(now: datetime | None = None, upload_dir: Path | None = None) -> dict[str, int]:
    """生命周期入口：清理永不抛出异常，失败只告警不阻断启动/服务。"""
    try:
        stats = cleanup_expired_resumes(now=now, upload_dir=upload_dir)
        if any(value for value in stats.values()):
            log.info(
                "简历原件清理完成：scanned=%s deleted=%s missing=%s failed_file=%s failed_db=%s cleared=%s",
                stats.get("scanned", 0),
                stats.get("deleted_files", 0),
                stats.get("missing_files", 0),
                stats.get("failed_files", 0),
                stats.get("failed_db", 0),
                stats.get("cleared_records", 0),
            )
        return stats
    except Exception as exc:  # noqa: BLE001 —— 启动期不中断
        log.warning("简历原件清理任务失败（不影响服务）：err_type=%s", type(exc).__name__)
        return CleanupStats().as_dict()
