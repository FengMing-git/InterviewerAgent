"""P5-4 简历原件 30 天自动清理：边界、失败恢复、目录安全与并发删除。"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from threading import Event

from fastapi.testclient import TestClient

from app.core import db as db_module
from app.core.db import get_db
from app.core.security import create_access_token, hash_password
from app.main import create_app
from app.models.orm import Interview, Message, User
from app.services import cleanup


def _user(db, name="cleanupuser"):
    user = User(username=name, password_hash=hash_password("password123"))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _old_interview(db, user, tmp_path: Path, name: str, created_at: datetime, *, write_file=True):
    path = tmp_path / name
    if write_file:
        path.write_bytes(b"synthetic resume content")
    interview = Interview(
        user_id=user.id, status="finished", created_at=created_at,
        resume_path=f"uploads/{name}", report={"summary": "保留"}, total_score=80.0,
    )
    db.add(interview)
    db.flush()
    db.add(Message(interview_id=interview.id, seq=1, role="candidate", content="保留回答",
                   stage=2, created_at=created_at))
    db.commit()
    db.refresh(interview)
    return interview, path


def test_cleanup_boundary_retains_recent_and_preserves_records(db, tmp_path):
    now = datetime(2026, 1, 1, 12, 0, 0)
    user = _user(db)
    old, old_path = _old_interview(db, user, tmp_path, "old.txt", now - timedelta(days=31))
    boundary, boundary_path = _old_interview(db, user, tmp_path, "boundary.txt", now - timedelta(days=30))
    recent, recent_path = _old_interview(db, user, tmp_path, "recent.txt", now - timedelta(days=29))

    stats = cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)
    assert stats["deleted_files"] == 1 and stats["cleared_records"] == 1
    assert not old_path.exists() and boundary_path.exists() and recent_path.exists()
    db.expire_all()
    assert db.get(Interview, old.id).resume_path is None
    assert db.get(Interview, old.id).report == {"summary": "保留"}
    assert db.get(Interview, old.id).total_score == 80.0
    assert db.query(Message).filter_by(interview_id=old.id).count() == 1
    assert db.get(Interview, boundary.id).resume_path == "uploads/boundary.txt"
    assert db.get(Interview, recent.id).resume_path == "uploads/recent.txt"

    again = cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)
    assert again["cleared_records"] == 0 and again["deleted_files"] == 0


def test_cleanup_missing_file_clears_path(db, tmp_path):
    now = datetime(2026, 1, 1, 12, 0, 0)
    user = _user(db, "cleanupmissing")
    interview, path = _old_interview(db, user, tmp_path, "gone.txt",
                                     now - timedelta(days=31), write_file=False)
    stats = cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)
    assert stats["missing_files"] == 1 and stats["cleared_records"] == 1
    db.expire_all()
    assert db.get(Interview, interview.id).resume_path is None
    # 再次执行幂等
    assert cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)["scanned"] == 0
    assert not path.exists()


def test_cleanup_delete_failure_keeps_path_for_retry(db, tmp_path, monkeypatch):
    now = datetime(2026, 1, 1, 12, 0, 0)
    user = _user(db, "cleanupfail")
    # 用目录占位同名路径：unlink 目录会抛 OSError，模拟删除失败
    interview, path = _old_interview(db, user, tmp_path, "blocked.txt",
                                     now - timedelta(days=31), write_file=False)
    path.mkdir()
    stats = cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)
    assert stats["failed_files"] == 1 and stats["cleared_records"] == 0
    db.expire_all()
    interview = db.get(Interview, interview.id)
    assert interview.resume_path == "uploads/blocked.txt"
    path.rmdir()
    retry = cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)
    assert retry["missing_files"] == 1 and retry["cleared_records"] == 1


def test_cleanup_db_failure_recovers_next_run(db, tmp_path, monkeypatch):
    now = datetime(2026, 1, 1, 12, 0, 0)
    user = _user(db, "cleanupdb")
    interview, path = _old_interview(db, user, tmp_path, "dbfail.txt", now - timedelta(days=31))
    original_commit = db.commit
    calls = {"n": 0}

    def flaky_commit():
        calls["n"] += 1
        if calls["n"] >= 2:
            raise RuntimeError("simulated db failure")
        return original_commit()

    with monkeypatch.context() as m:
        m.setattr(db, "commit", flaky_commit)
        stats = cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)
    assert stats["failed_db"] == 1 and stats["cleared_records"] == 0
    assert not path.exists()
    # 文件已删除但 DB 未更新；下一次清理因文件缺失补清 resume_path
    stats2 = cleanup.cleanup_expired_resumes(now=now, upload_dir=tmp_path, db=db)
    assert stats2["missing_files"] == 1 and stats2["cleared_records"] == 1
    db.expire_all()
    assert db.get(Interview, interview.id).resume_path is None


def test_cleanup_never_deletes_outside_upload_dir(db, tmp_path):
    now = datetime(2026, 1, 1, 12, 0, 0)
    user = _user(db, "cleanupoutside")
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("must stay")
    interview = Interview(
        user_id=user.id, status="finished", created_at=now - timedelta(days=60),
        resume_path=str(outside),
    )
    db.add(interview)
    db.commit()
    stats = cleanup.cleanup_expired_resumes(now=now, upload_dir=upload_dir, db=db)
    assert stats["cleared_records"] == 0 and stats["failed_files"] == 0
    assert outside.exists()
    interview.resume_path = "uploads/../outside.txt"
    db.commit()
    stats = cleanup.cleanup_expired_resumes(now=now, upload_dir=upload_dir, db=db)
    assert stats["cleared_records"] == 0
    assert outside.exists()


def test_run_cleanup_once_never_raises(monkeypatch):
    def fail(**_kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(cleanup, "cleanup_expired_resumes", fail)
    result = cleanup.run_cleanup_once()
    assert result["scanned"] == 0


def test_cleanup_and_user_delete_serialize(db, tmp_path, monkeypatch):
    now = datetime(2026, 1, 1, 12, 0, 0)
    user = _user(db, "cleanuprank")
    interview, path = _old_interview(db, user, tmp_path, "rank.txt", now - timedelta(days=31))
    app = create_app()

    def request_db():
        with db_module.SessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = request_db
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}

    # 删除接口与清理使用同一上传目录映射
    def resolve(relative):
        return tmp_path / Path(relative).name if relative else None

    monkeypatch.setattr("app.services.storage.resolve_resume_path", resolve)
    entered, release = Event(), Event()
    original_guard = cleanup._safe_upload_path

    def guarded(relative, upload_dir):
        entered.set()
        assert release.wait(5)
        return original_guard(relative, upload_dir)

    monkeypatch.setattr(cleanup, "_safe_upload_path", guarded)
    with ThreadPoolExecutor(max_workers=2) as pool:
        cleanup_future = pool.submit(cleanup.cleanup_expired_resumes, now=now,
                                     upload_dir=tmp_path, db=None)
        assert entered.wait(5)
        delete_future = pool.submit(client.delete, f"/api/v1/interviews/{interview.id}",
                                    headers=headers)
        # 删除请求会等待清理持有的行锁；放行后二者串行完成且不报错
        release.set()
        stats = cleanup_future.result(timeout=10)
        response = delete_future.result(timeout=10)
    assert response.status_code == 204
    assert stats["cleared_records"] == 1
    assert not path.exists()
    with db_module.SessionLocal() as fresh:
        assert fresh.get(Interview, interview.id) is None
