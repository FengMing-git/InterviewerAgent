"""P5-2/P5-3 每日免费额度、幂等扣费、活动会话上限与排队（含真实 MySQL 并发）。"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.core import db as db_module
from app.core.db import get_db
from app.core.errors import QUOTA_EXCEEDED, RATE_LIMIT
from app.core.security import create_access_token, encrypt_secret, hash_password
from app.main import create_app
from app.models.orm import Interview, Message, User
from app.models.schemas import QuestionDirection


def _events(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    if not response.text.strip():
        return []
    return [(e.removeprefix("event: "), json.loads(d.removeprefix("data: ")))
            for e, d in (frame.splitlines() for frame in response.text.strip().split(chr(10) * 2))]


def _make_user(db, name: str, *, quota_used: int = 0, quota_date: date | None = None,
               custom: bool = False) -> User:
    user = User(
        username=name, password_hash=hash_password("password123"),
        quota_date=quota_date if quota_date is not None else date.today(),
        quota_used=quota_used,
    )
    if custom:
        cipher, nonce = encrypt_secret("sk-custom-key")
        user.llm_base_url = "https://api.example.com/v1"
        user.llm_model = "custom-model"
        user.llm_key_cipher = cipher
        user.llm_key_nonce = nonce
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


def _ready_interview(db, user: User, **kwargs) -> Interview:
    interview = Interview(
        user_id=user.id, status=kwargs.pop("status", "ready"),
        init_status="done", parse_status="done", analysis_status="done",
        persona={"opening": "欢迎参加本次技术面试。", "name": "面试官", "style": "严谨", "position": "后端"},
        project_reports=[{"repo": {"url": "https://github.com/org/repo"},
                          "findings": [{"id": "F-001", "text": "项目使用缓存", "source_url": "https://github.com/org/repo"}]}],
        directions=[QuestionDirection(id=f"Q-{stage:03d}", stage=stage, topic="缓存",
                                      evidence_ids=["F-001"]).model_dump() for stage in (1, 2, 3, 5)],
        **kwargs,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview


@pytest.fixture
def live_client(db):
    """每个请求独立 Session 的 TestClient，供多线程真实并发请求使用。"""
    app = create_app()

    def request_db():
        with db_module.SessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = request_db
    return app, TestClient(app)


def test_free_quota_limit_idempotent_and_not_running(client, db):
    user = _make_user(db, "quota01")
    headers = _headers(user)
    interviews = [_ready_interview(db, user) for _ in range(5)]

    first = _events(client.post(f"/api/v1/interviews/{interviews[0].id}/start", headers=headers))
    assert first[-1][1]["interview_status"] == "running"
    # 重复 start 回放已有开场，不重复扣费
    replay = _events(client.post(f"/api/v1/interviews/{interviews[0].id}/start", headers=headers))
    assert replay[-1][0] == "done" and replay[-1][1]["message_id"] == first[-1][1]["message_id"]

    for index in range(1, 4):
        _events(client.post(f"/api/v1/interviews/{interviews[index].id}/start", headers=headers))

    db.rollback()
    user = db.get(User, user.id)
    assert user.quota_date == date.today() and user.quota_used == 4
    first_row = db.get(Interview, interviews[0].id)
    assert first_row.uses_free_quota is True

    denied = client.post(f"/api/v1/interviews/{interviews[4].id}/start", headers=headers)
    assert denied.status_code == 429
    assert denied.json()["code"] == QUOTA_EXCEEDED
    db.rollback()
    assert db.get(Interview, interviews[4].id).status == "ready"
    assert db.get(Interview, interviews[4].id).uses_free_quota is False
    assert db.scalars(
        Message.__table__.select().where(Message.interview_id == interviews[4].id)
    ).all() == []


def test_quota_resets_across_day_and_custom_skips_quota(client, db):
    yesterday = date.today() - timedelta(days=1)
    reset_user = _make_user(db, "quota02", quota_used=4, quota_date=yesterday)
    interview = _ready_interview(db, reset_user)
    events = _events(client.post(f"/api/v1/interviews/{interview.id}/start", headers=_headers(reset_user)))
    assert events[-1][1]["interview_status"] == "running"
    db.rollback()
    reset_user = db.get(User, reset_user.id)
    assert reset_user.quota_date == date.today() and reset_user.quota_used == 1

    custom_user = _make_user(db, "quota03", quota_used=4, custom=True)
    custom_interview = _ready_interview(db, custom_user)
    events = _events(client.post(f"/api/v1/interviews/{custom_interview.id}/start", headers=_headers(custom_user)))
    assert events[-1][1]["interview_status"] == "running"
    db.rollback()
    assert db.get(User, custom_user.id).quota_used == 4
    assert db.get(Interview, custom_interview.id).uses_free_quota is False

    # 解密失败时回退默认模型，必须按免费额度计费
    broken = _make_user(db, "quota04", quota_used=4, custom=True)
    broken.llm_key_cipher = b"corrupted"
    db.commit()
    broken_interview = _ready_interview(db, broken)
    denied = client.post(f"/api/v1/interviews/{broken_interview.id}/start", headers=_headers(broken))
    assert denied.status_code == 429 and denied.json()["code"] == QUOTA_EXCEEDED


def test_queue_when_ten_running_and_resume_after_finish(client, db):
    active_users = [_make_user(db, f"active{i:02d}") for i in range(10)]
    active = [_ready_interview(db, u, status="running") for u in active_users]
    queued_user = _make_user(db, "queuer01")
    queued_interview = _ready_interview(db, queued_user)

    events = _events(client.post(f"/api/v1/interviews/{queued_interview.id}/start",
                                 headers=_headers(queued_user)))
    assert events[-1][1]["interview_status"] == "queued"
    assert any(e == "status" and "排队" in d["text"] for e, d in events)
    db.rollback()
    row = db.get(Interview, queued_interview.id)
    assert row.status == "queued" and row.uses_free_quota is False
    assert db.get(User, queued_user.id).quota_used == 0
    detail = client.get(f"/api/v1/interviews/{queued_interview.id}", headers=_headers(queued_user)).json()
    assert detail["status"] == "queued" and detail["queue_position"] == 1

    # 已开始的会话不受新排队影响
    assert db.get(Interview, active[0].id).status == "running"

    # 结束一个 running 释放空位
    finished = client.post(f"/api/v1/interviews/{active[0].id}/finish", headers=_headers(active_users[0]))
    assert finished.status_code == 200
    events = _events(client.post(f"/api/v1/interviews/{queued_interview.id}/start",
                                 headers=_headers(queued_user)))
    assert events[-1][1]["interview_status"] == "running"
    db.rollback()
    assert db.get(Interview, queued_interview.id).status == "running"
    assert db.get(User, queued_user.id).quota_used == 1


def test_failed_opening_refunds_quota_and_restores_ready(client, db, monkeypatch):
    user = _make_user(db, "quotafail")
    interview = _ready_interview(db, user)
    import app.api.stream as stream_module

    def explode(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(stream_module, "run_round", explode)
    events = _events(client.post(f"/api/v1/interviews/{interview.id}/start", headers=_headers(user)))
    assert events[-1][0] == "error"
    with db_module.SessionLocal() as fresh:
        row = fresh.get(Interview, interview.id)
        assert row.status == "ready" and row.generating is False and row.uses_free_quota is False
        assert fresh.get(User, user.id).quota_used == 0


def test_concurrent_starts_only_one_uses_last_quota(db, live_client):
    app, client = live_client
    user = _make_user(db, "racequota", quota_used=3)
    headers = _headers(user)
    interview_ids = [_ready_interview(db, user).id for _ in range(6)]
    barrier = Barrier(len(interview_ids))

    def call(iid):
        c = TestClient(app)
        try:
            barrier.wait(timeout=10)
            response = c.post(f"/api/v1/interviews/{iid}/start", headers=headers)
            if response.status_code == 200:
                events = _events(response)
                return ("ok", events[-1][1]["interview_status"])
            return ("err", response.status_code, response.json().get("code"))
        finally:
            c.close()

    with ThreadPoolExecutor(max_workers=len(interview_ids)) as pool:
        results = list(pool.map(call, interview_ids))

    assert sum(1 for r in results if r[0] == "ok") == 1, results
    assert sum(1 for r in results if r[0] == "err" and r[2] == QUOTA_EXCEEDED) == 5
    from sqlalchemy import func, select

    with db_module.SessionLocal() as fresh:
        assert fresh.get(User, user.id).quota_used == 4
        running = fresh.scalar(select(func.count()).select_from(Interview).where(
            Interview.id.in_(interview_ids), Interview.status == "running"))
        assert running == 1
        interviewer_messages = fresh.scalar(select(func.count()).select_from(Message).where(
            Message.interview_id.in_(interview_ids), Message.role == "interviewer"))
        assert interviewer_messages == 1


def test_concurrent_starts_respect_active_limit(db, live_client):
    app, _client = live_client
    active_users = [_make_user(db, f"limrun{i:02d}") for i in range(9)]
    for u in active_users:
        _ready_interview(db, u, status="running")
    racers = [_make_user(db, f"limrace{i}") for i in range(5)]
    headers_list = [_headers(u) for u in racers]
    interview_ids = [_ready_interview(db, u).id for u in racers]
    barrier = Barrier(len(racers))

    def call(index):
        c = TestClient(app)
        try:
            barrier.wait(timeout=10)
            response = c.post(f"/api/v1/interviews/{interview_ids[index]}/start",
                              headers=headers_list[index])
            events = _events(response)
            return events[-1][1]["interview_status"]
        finally:
            c.close()

    with ThreadPoolExecutor(max_workers=len(racers)) as pool:
        statuses = list(pool.map(call, range(len(racers))))

    assert statuses.count("running") == 1, statuses
    assert statuses.count("queued") == 4
    from sqlalchemy import func, select

    with db_module.SessionLocal() as fresh:
        assert fresh.scalar(select(func.count()).select_from(Interview).where(Interview.status == "running")) == 10
        assert fresh.scalar(select(func.count()).select_from(Interview).where(Interview.status == "queued")) == 4
        users = [fresh.get(User, u.id) for u in racers]
        assert sorted(u.quota_used for u in users) == [0, 0, 0, 0, 1]


def test_queued_retry_race_for_one_released_slot(db, live_client):
    app, _client = live_client
    active_users = [_make_user(db, f"slotrun{i:02d}") for i in range(10)]
    active = [_ready_interview(db, u, status="running") for u in active_users]
    queued_users = [_make_user(db, f"slotq{i}") for i in range(4)]
    queued = [_ready_interview(db, u, status="queued") for u in queued_users]
    # 直接释放一个 running 空位（等价于结束/删除释放）
    active[0].status = "finished"
    db.commit()
    barrier = Barrier(len(queued))

    def call(index):
        c = TestClient(app)
        try:
            barrier.wait(timeout=10)
            response = c.post(f"/api/v1/interviews/{queued[index].id}/start",
                              headers=_headers(queued_users[index]))
            events = _events(response)
            return events[-1][1]["interview_status"]
        finally:
            c.close()

    with ThreadPoolExecutor(max_workers=len(queued)) as pool:
        statuses = list(pool.map(call, range(len(queued))))

    assert statuses.count("running") == 1, statuses
    assert statuses.count("queued") == 3
    from sqlalchemy import func, select

    with db_module.SessionLocal() as fresh:
        assert fresh.scalar(select(func.count()).select_from(Interview).where(Interview.status == "running")) == 10
        assert fresh.scalar(select(func.count()).select_from(Interview).where(Interview.status == "queued")) == 3
        assert sorted(fresh.get(User, u.id).quota_used for u in queued_users) == [0, 0, 0, 1]


def test_restart_preserves_states_and_clears_generating(db):
    from app.services.tasks import reset_zombie_tasks

    users = [_make_user(db, f"restart{i:02d}") for i in range(10)]
    running = [_ready_interview(db, u, status="running") for u in users]
    queued_user = _make_user(db, "restartqueue")
    queued = _ready_interview(db, queued_user, status="queued")
    target = db.get(Interview, running[0].id)
    target.generating = True
    target.generation_id = 3
    db.commit()
    reset_zombie_tasks(db)
    db.expire_all()
    assert db.get(Interview, target.id).generating is False
    assert db.get(Interview, target.id).status == "running"
    assert db.get(Interview, queued.id).status == "queued"
    # 重启后计数仍以数据库中的 running 状态为准
    from sqlalchemy import func, select

    assert db.scalar(select(func.count()).select_from(Interview).where(Interview.status == "running")) == 10
