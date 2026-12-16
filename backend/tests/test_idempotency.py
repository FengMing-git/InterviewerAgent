import json
from threading import Event, Thread

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.core import db as db_module
from app.core.db import get_db
from app.main import create_app
from app.models.orm import Interview, User
from app.models.schemas import Evidence, QuestionDirection
from app.services import interview_engine
from conftest import register_and_login


@pytest.fixture
def room(db, open_registration):
    app = create_app()

    def request_db():
        with db_module.SessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = request_db
    client = TestClient(app)
    headers = register_and_login(client)
    user = db.query(User).filter_by(username="tester01").one()
    interview = Interview(
        user_id=user.id, status="ready", init_status="done",
        persona={"opening": "欢迎参加本次技术面试。", "name": "面试官", "style": "严谨", "position": "后端"},
        project_reports=[{"repo": {"url": "https://github.com/org/repo"},
                          "findings": [{"id": "F-001", "text": "项目使用缓存", "source_url": "https://github.com/org/repo"}]}],
        verification_items=[{"id": "C-001", "claim": "缓存命中率", "status": "suspicious"}],
        directions=[QuestionDirection(id=f"Q-{stage:03d}", stage=stage, topic="缓存",
                                      evidence_ids=["F-001"]).model_dump() for stage in (1, 2, 3, 5)],
    )
    db.add(interview)
    db.commit()
    path = f"/api/v1/interviews/{interview.id}"
    return client, headers, path


def _model(*responses):
    return GenericFakeChatModel(messages=iter(AIMessage(content=json.dumps(r)) for r in responses))


def _events(response):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    return [(e.removeprefix("event: "), json.loads(d.removeprefix("data: ")))
            for e, d in (frame.splitlines() for frame in response.text.strip().split(chr(10) * 2))]


def _reply(client, headers, path, seq):
    return client.post(f"{path}/answers", headers=headers, json={"content": "我的回答", "client_msg_id": f"msg-{seq}"})


def test_five_stages_and_idempotent_replay(room, monkeypatch):
    client, headers, path = room
    dispatched, completed = [], Event()

    def record_report(interview_id):
        dispatched.append(interview_id)
        completed.set()

    monkeypatch.setattr("app.api.stream.run_report", record_report)
    llms = {"question": _model(
        {"text": "缓存怎样实现？", "evidence_ids": ["F-001"]},
        {"text": "缓存如何失效？", "evidence_ids": ["F-001"]},
        {"text": "**你是否已婚？**", "evidence_ids": ["invented"]},
        {"text": "请解释 FakeClient 的实现。", "evidence_ids": ["C-001"]},
    ), "verify": _model(*[{"action": "next"}] * 3)}
    monkeypatch.setattr(interview_engine, "get_llm", lambda _, purpose: llms[purpose])
    first = _events(client.post(f"{path}/start", headers=headers))
    assert first[-1][0] == "done"
    assert "欢迎参加" in "".join(d["text"] for e, d in first if e == "token")
    for index in range(1, 6):
        events = _events(_reply(client, headers, path, index))
        assert next(d["stage"] for e, d in events if e == "stage") == min(index + 1, 5)
        assert events[-1][1]["interview_status"] == ("finished" if index == 5 else "running")
        assert _events(_reply(client, headers, path, index))[-1] == events[-1]
    assert completed.wait(3) and dispatched == [int(path.split("/")[-1])]
    messages = client.get(f"{path}/messages?after_seq=4", headers=headers).json()
    assert [m["seq"] for m in messages] == list(range(5, 12))
    challenge = next(m for m in messages if m["role"] == "interviewer" and m["stage"] == 4)
    assert challenge["corrected"] == "fallback"
    assert challenge["original_content"] == "**你是否已婚？**"
    assert challenge["evidence_ids"] == ["C-001"]
    assert "FakeClient" not in challenge["content"]


def test_failure_releases_lock_and_reuses_pending_answer(room, monkeypatch):
    client, headers, path = room
    client.post(f"{path}/start", headers=headers)
    entered, resume = Event(), Event()
    results = []

    def fail(*args, **kwargs):
        entered.set()
        assert resume.wait(5)
        raise RuntimeError("test failure")

    monkeypatch.setattr(interview_engine, "get_llm", fail)
    thread = Thread(target=lambda: results.append(_reply(client, headers, path, 1)))
    thread.start()
    try:
        assert entered.wait(5)
        for route in ("skip", "finish", "start"):
            response = client.post(f"{path}/{route}", headers=headers)
            if route != "start":
                assert response.status_code == 409 and response.json()["code"] == 40901
        assert _reply(client, headers, path, 2).status_code == 409
        assert _reply(client, headers, path, 1).status_code == 409
    finally:
        resume.set()
        thread.join(5)
    assert _events(results[0])[-1][0] == "error"
    assert not client.get(path, headers=headers).json()["generating"]
    monkeypatch.setattr(interview_engine, "get_llm", lambda *_a, **_kw: _model(
        {"text": "缓存怎样实现？", "evidence_ids": ["F-001"]},
    ))
    assert _events(_reply(client, headers, path, 1))[-1][0] == "done"
    messages = client.get(f"{path}/messages", headers=headers).json()
    assert [m["role"] for m in messages] == ["interviewer", "candidate", "interviewer"]


def test_answer_verification_is_saved_with_question(room, monkeypatch):
    client, headers, path = room
    llms = {"question": _model(
        {"text": "请解释缓存功能。", "evidence_ids": ["F-001"]},
        {"text": "请解释 CachePolicy 的实现。", "evidence_ids": ["V-004"]},
    ), "verify": _model(
        {"action": "followup", "need_verify": True, "verify_targets": [{"tool": "web_search", "query": "缓存"}]},
        {"status": "verified", "note": "资料明确提到缓存策略", "source_indices": [0]},
    )}
    monkeypatch.setattr(interview_engine, "get_llm", lambda _, purpose: llms[purpose])
    monkeypatch.setattr(interview_engine.Verification, "_fetch", lambda *_: [
        Evidence(url="https://example.org/docs", snippet="CachePolicy 负责缓存策略"),
    ])
    _events(client.post(f"{path}/start", headers=headers))
    _events(_reply(client, headers, path, 1))
    events = _events(_reply(client, headers, path, 2))
    assert ("status", {"text": "正在核实……"}) in events
    assert events[-1][0] == "done"
    answer, question = client.get(f"{path}/messages?after_seq=3", headers=headers).json()
    assert answer["verify_result"]["status"] == "verified"
    assert question["is_followup"] and question["evidence_ids"] == [answer["verify_result"]["id"]]
