"""P5-5 应用层限流：登录/注册/高成本请求、42901 区分与来源识别。"""

from __future__ import annotations

from pathlib import Path

from app.core.errors import RATE_LIMIT
from app.core.security import hash_password
from app.models.orm import Interview, User


def _make_user(db, name="ratuser"):
    user = User(username=name, password_hash=hash_password("password123"))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_login_rate_limit_and_42901_format(client, db):
    _make_user(db, "ratlogin")
    for _ in range(10):
        r = client.post("/api/v1/auth/login", json={"username": "ratlogin", "password": "wrongpass"})
        assert r.status_code == 401
    blocked = client.post("/api/v1/auth/login", json={"username": "ratlogin", "password": "wrongpass"})
    assert blocked.status_code == 429
    body = blocked.json()
    assert body["code"] == RATE_LIMIT
    assert set(body) >= {"code", "message"}
    assert body.get("detail", {}).get("retry_after_s", 0) >= 1
    # 不同来源 IP 独立计数（测试客户端模拟受信任反代，peer 为 testclient）
    other = client.post(
        "/api/v1/auth/login",
        json={"username": "ratlogin", "password": "wrongpass"},
        headers={"X-Forwarded-For": "203.0.113.9"},
    )
    assert other.status_code == 401


def test_register_rate_limit(client, open_registration):
    for i in range(5):
        r = client.post("/api/v1/auth/register", json={
            "username": f"ratreg{i:02d}", "password": "password123",
        })
        assert r.status_code == 201, r.text
    blocked = client.post("/api/v1/auth/register", json={
        "username": "ratreg99", "password": "password123",
    })
    assert blocked.status_code == 429
    assert blocked.json()["code"] == RATE_LIMIT


def test_high_cost_create_interview_rate_limit(client, db, monkeypatch):
    import app.api.interviews as interviews_api

    monkeypatch.setattr(interviews_api, "RATE_LIMIT_CREATE_INTERVIEW_PER_USER", 2)
    monkeypatch.setattr("app.services.storage.save_resume", lambda data, ext: f"uploads/x{ext}")
    monkeypatch.setattr(interviews_api, "run_preparation_tasks", lambda iid: None)
    from conftest import register_and_login

    headers = register_and_login(client, "ratcreate")

    def create():
        return client.post(
            "/api/v1/interviews",
            files={"resume": ("a.txt", b"resume text", "text/plain")},
            data={"repo_urls": ["https://github.com/octocat/Hello-World"]},
            headers=headers,
        )

    assert create().status_code == 202
    assert create().status_code == 202
    blocked = create()
    assert blocked.status_code == 429
    assert blocked.json()["code"] == RATE_LIMIT


def test_queue_polling_not_rate_limited(client, db, monkeypatch):
    from app.core.security import create_access_token

    user = _make_user(db, "ratpoll")
    interview = Interview(user_id=user.id, status="queued", init_status="done")
    db.add(interview)
    db.commit()
    db.refresh(interview)
    headers = {"Authorization": f"Bearer {create_access_token(user.id)}"}
    for _ in range(40):
        r = client.get(f"/api/v1/interviews/{interview.id}", headers=headers)
        assert r.status_code == 200
