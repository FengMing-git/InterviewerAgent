"""P5-1 自定义模型配置：接口校验、加密存储、隔离、回落与业务接入。"""

from __future__ import annotations

from app.agent.llm import get_llm, resolve_llm_target, uses_custom_llm
from app.config import settings
from app.core.security import decrypt_secret
from app.models.orm import User
from conftest import register_and_login


def _put(client, headers, **overrides):
    body = {
        "base_url": "https://api.example.com/v1",
        "model": "custom-model",
        "api_key": "sk-custom-secret-123",
    }
    body.update(overrides)
    return client.put("/api/v1/users/me/llm-config", json=body, headers=headers)


def test_llm_config_put_encrypts_and_never_returns_key(client, db):
    headers = register_and_login(client, "llmowner")
    response = _put(client, headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["has_custom_llm"] is True
    assert body["llm_model"] == "custom-model"
    assert body["llm_base_url"] == "https://api.example.com/v1"
    dump = response.text
    assert "sk-custom-secret-123" not in dump
    assert "llm_key_cipher" not in dump

    user = db.query(User).filter_by(username="llmowner").one()
    db.refresh(user)
    assert user.has_custom_llm
    assert user.llm_key_cipher and b"sk-custom-secret-123" not in user.llm_key_cipher
    assert user.llm_key_nonce and len(user.llm_key_nonce) == 12
    assert decrypt_secret(user.llm_key_cipher, user.llm_key_nonce) == "sk-custom-secret-123"

    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["has_custom_llm"] is True
    assert "sk-custom-secret-123" not in me.text


def test_llm_config_validation_and_auth(client):
    headers = register_and_login(client, "llmval")
    assert client.put("/api/v1/users/me/llm-config", json={
        "base_url": "https://api.example.com/v1", "model": "m", "api_key": "k",
    }).status_code == 401
    for bad in (
        {"base_url": "http://api.example.com/v1"},
        {"base_url": "https://localhost/v1"},
        {"base_url": "https://127.0.0.1/v1"},
        {"base_url": "https://user:pass@api.example.com/v1"},
        {"base_url": "https://api.example.com/v1?x=1"},
        {"base_url": "not-a-url"},
        {"model": "   "},
        {"api_key": "   "},
    ):
        response = _put(client, headers, **bad)
        assert response.status_code == 400, bad
        assert response.json()["code"] == 40000
    assert client.get("/api/v1/users/me", headers=headers).json()["has_custom_llm"] is False


def test_llm_config_delete_and_isolation(client, db):
    owner = register_and_login(client, "llmiso1")
    other = register_and_login(client, "llmiso2")
    assert _put(client, owner).status_code == 200
    owner_user = db.query(User).filter_by(username="llmiso1").one()
    other_user = db.query(User).filter_by(username="llmiso2").one()
    assert uses_custom_llm(owner_user) is True
    assert uses_custom_llm(other_user) is False
    assert resolve_llm_target(other_user).model == settings.llm_model
    assert client.get("/api/v1/users/me", headers=other).json()["has_custom_llm"] is False

    deleted = client.delete("/api/v1/users/me/llm-config", headers=owner)
    assert deleted.status_code == 204
    db.refresh(owner_user)
    assert owner_user.llm_base_url is None and owner_user.llm_model is None
    assert owner_user.llm_key_cipher is None and owner_user.llm_key_nonce is None
    assert uses_custom_llm(owner_user) is False
    me = client.get("/api/v1/users/me", headers=owner).json()
    assert me["has_custom_llm"] is False
    # 幂等删除
    assert client.delete("/api/v1/users/me/llm-config", headers=owner).status_code == 204


def test_get_llm_uses_custom_and_falls_back_on_decrypt_failure(client, db, monkeypatch):
    headers = register_and_login(client, "llmapply")
    assert _put(client, headers, base_url="https://gateway.example.com/openai",
                model="my-model", api_key="sk-real-key").status_code == 200
    user = db.query(User).filter_by(username="llmapply").one()
    db.refresh(user)

    captured = []

    class DummyChat:
        def __init__(self, **kwargs):
            captured.append(kwargs)

    monkeypatch.setattr("app.agent.llm.ChatOpenAI", DummyChat)
    get_llm(user, purpose="question")
    assert captured[-1]["base_url"] == "https://gateway.example.com/openai"
    assert captured[-1]["model"] == "my-model"
    assert captured[-1]["api_key"] == "sk-real-key"
    assert captured[-1]["temperature"] == 0.7

    # 密文损坏：解密失败回退项目密钥且不抛 500，额度判定也随之为“非自定义”
    user.llm_key_cipher = b"broken-cipher"
    db.commit()
    get_llm(user, purpose="parse")
    assert captured[-1]["base_url"] == settings.llm_base_url
    assert captured[-1]["api_key"] == settings.llm_api_key
    assert uses_custom_llm(user) is False
    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["quota_remaining"] == 4
