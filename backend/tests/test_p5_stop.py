"""P5-6 停止生成：取消业务写回、立即重试、旧任务隔离与幂等。"""

from __future__ import annotations

import json
from datetime import date
from threading import Event, Thread
from time import monotonic

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.core import db as db_module
from app.core.db import get_db
from app.core.security import create_access_token, encrypt_secret, hash_password
from app.main import create_app
from app.models.orm import Interview, Message, User
from app.models.schemas import QuestionDirection
from app.services import interview_engine


def _events(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    if not response.text.strip():
        return []
    return [(e.removeprefix("event: "), json.loads(d.removeprefix("data: ")))
            for e, d in (frame.splitlines() for frame in response.text.strip().split(chr(10) * 2))]


def _setup(db):
    user = User(username="stopuser", password_hash=hash_password("password123"),
                quota_date=date.today(), quota_used=0)
    db.add(user)
    db.commit()
    db.refresh(user)
    interview = Interview(
        user_id=user.id, status="ready", init_status="done",
        persona={"opening": "欢迎参加本次技术面试。", "name": "面试官", "style": "严谨", "position": "后端"},
        project_reports=[{"repo": {"url": "https://github.com/org/repo"},
                          "findings": [{"id": "F-001", "text": "项目使用缓存", "source_url": "https://github.com/org/repo"}]}],
        directions=[QuestionDirection(id=f"Q-{stage:03d}", stage=stage, topic="缓存",
                                      evidence_ids=["F-001"]).model_dump() for stage in (1, 2, 3, 5)],
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    app = create_app()

    def request_db():
        with db_module.SessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = request_db
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}
    return app, user, interview, headers


def _model_response(text: str):
    return GenericFakeChatModel(messages=iter([
        AIMessage(content=json.dumps({"text": text, "evidence_ids": ["F-001"]}, ensure_ascii=False)),
    ]))


def test_stop_during_generation_discards_old_and_allows_immediate_retry(db, monkeypatch):
    app, user, interview, headers = _setup(db)
    client = TestClient(app)
    path = f"/api/v1/interviews/{interview.id}"
    first = _events(client.post(f"{path}/start", headers=headers))
    assert first[-1][1]["interview_status"] == "running"

    entered, release = Event(), Event()
    calls = {"n": 0}

    class SlowModel:
        def invoke(self, _messages):
            entered.set()
            assert release.wait(10)
            return AIMessage(content=json.dumps(
                {"text": "旧任务生成的问题？", "evidence_ids": ["F-001"]}, ensure_ascii=False))

    def blocking_llm(_user, purpose):
        calls["n"] += 1
        if calls["n"] == 1:
            return SlowModel()
        return _model_response("新任务生成的问题？")

    monkeypatch.setattr(interview_engine, "get_llm", blocking_llm)
    old_result = []

    def ask_old():
        c = TestClient(app)
        try:
            old_result.append(c.post(f"{path}/answers", headers=headers,
                                     json={"content": "我的回答", "client_msg_id": "msg-1"}))
        finally:
            c.close()

    old_thread = Thread(target=ask_old)
    old_thread.start()
    assert entered.wait(10)

    # 停止接口响应迅速，不等待上游模型调用返回
    started = monotonic()
    stopped = client.post(f"{path}/stop", headers=headers)
    elapsed = monotonic() - started
    assert stopped.status_code == 200, stopped.text
    assert stopped.json()["stopped"] is True and stopped.json()["generating"] is False
    assert elapsed < 2.0

    detail = client.get(path, headers=headers).json()
    assert detail["generating"] is False and detail["status"] == "running"
    messages = client.get(f"{path}/messages", headers=headers).json()
    assert [m["role"] for m in messages] == ["interviewer", "candidate"]

    # 重复停止幂等
    again = client.post(f"{path}/stop", headers=headers)
    assert again.status_code == 200 and again.json()["stopped"] is False

    # 本地等待在取消后快速结束（即使上游调用仍被阻塞在守护线程中）
    old_thread.join(3)
    assert not old_thread.is_alive()
    old_events_early = _events(old_result[0])
    assert old_events_early[-1][0] == "done" and old_events_early[-1][1]["message_id"] == 0

    # 旧任务仍在模型调用中时立即重试同一回答（幂等键复用已保存候选人消息）
    retry = _events(client.post(f"{path}/answers", headers=headers,
                                json={"content": "我的回答", "client_msg_id": "msg-1"}))
    assert retry[-1][0] == "done"
    messages_after_new = client.get(f"{path}/messages", headers=headers).json()
    assert [m["role"] for m in messages_after_new] == ["interviewer", "candidate", "interviewer"]
    assert messages_after_new[-1]["content"] == "新任务生成的问题？"

    # 放行旧任务：它必须识别已取消并丢弃结果，不能覆盖新问题/推进阶段/触发报告
    release.set()
    old_thread.join(10)
    assert not old_thread.is_alive()
    old_events = _events(old_result[0])
    assert old_events[-1][0] == "done" and old_events[-1][1]["message_id"] == 0
    messages_final = client.get(f"{path}/messages", headers=headers).json()
    assert len(messages_final) == 3
    assert messages_final[-1]["content"] == "新任务生成的问题？"
    assert all("旧任务" not in m["content"] for m in messages_final)
    detail = client.get(path, headers=headers).json()
    assert detail["status"] == "running" and detail["generating"] is False
    assert detail["report_status"] == "pending"
    assert detail["stage"] == 2
    with db_module.SessionLocal() as fresh:
        row = fresh.get(Interview, interview.id)
        assert row.generation_id >= 2 and row.generating is False
        assert fresh.query(Message).filter_by(interview_id=interview.id).count() == 3


def test_stop_failed_free_start_refunds_and_restores_ready(db):
    app, user, interview, headers = _setup(db)
    cipher, nonce = encrypt_secret("unused")
    with db_module.SessionLocal() as session:
        row = session.get(Interview, interview.id)
        row.status = "running"
        row.generating = True
        row.generation_id = 7
        row.started_at = None
        row.uses_free_quota = True
        u = session.get(User, user.id)
        u.quota_date = date.today()
        u.quota_used = 1
        session.commit()
    client = TestClient(app)
    response = client.post(f"/api/v1/interviews/{interview.id}/stop", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"id": interview.id, "status": "ready", "generating": False, "stopped": True}
    with db_module.SessionLocal() as fresh:
        row = fresh.get(Interview, interview.id)
        assert row.status == "ready" and row.generating is False
        assert row.generation_id == 8 and row.uses_free_quota is False
        assert fresh.get(User, user.id).quota_used == 0


def test_stop_auth_ownership_and_stale_release(db):
    app, user, interview, headers = _setup(db)
    other = User(username="stopother", password_hash=hash_password("password123"))
    db.add(other)
    db.commit()
    db.refresh(other)
    client = TestClient(app)
    path = f"/api/v1/interviews/{interview.id}"
    assert client.post(f"{path}/stop").status_code == 401
    other_headers = {"Authorization": f"Bearer {create_access_token(other.id)}"}
    assert client.post(f"{path}/stop", headers=other_headers).status_code == 403
    assert client.post(f"{path}/stop-generation", headers=headers).json()["stopped"] is False
    assert client.post(f"{path}/cancel", headers=headers).status_code == 200

    with db_module.SessionLocal() as session:
        row = session.get(Interview, interview.id)
        row.status = "running"
        row.generating = True
        row.generation_id = 5
        session.commit()
    interview_engine.release(interview.id, 4)
    with db_module.SessionLocal() as fresh:
        row = fresh.get(Interview, interview.id)
        assert row.generating is True and row.generation_id == 5
    interview_engine.release(interview.id, 5)
    with db_module.SessionLocal() as fresh:
        assert fresh.get(Interview, interview.id).generating is False
