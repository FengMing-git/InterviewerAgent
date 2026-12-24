"""P5 真实 LLM 在线验证（合成简历/测试账号/隔离测试库；不进默认 pytest 收集）。

运行：
    uv run pytest backend/tests/live_p5.py -s
"""

from __future__ import annotations

import json
import time
from threading import Thread

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agent.llm import get_llm, resolve_llm_target, structured_generate, uses_custom_llm
from app.config import settings
from app.core import db as db_module
from app.core.db import get_db
from app.core.security import encrypt_secret
from app.main import create_app
from app.models.orm import Interview, Message, User
from app.models.schemas import QuestionDirection
from conftest import register_and_login


class Echo(BaseModel):
    ok: bool
    note: str


def _events(response):
    assert response.status_code == 200, response.text
    return [(e.removeprefix("event: "), json.loads(d.removeprefix("data: ")))
            for e, d in (frame.splitlines() for frame in response.text.strip().split(chr(10) * 2))]


def _live_app(db):
    app = create_app()

    def request_db():
        with db_module.SessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = request_db
    return app


def _ready_interview(db, username: str):
    client = TestClient(_live_app(db))
    headers = register_and_login(client, username)
    user = db.query(User).filter_by(username=username).one()
    interview = Interview(
        user_id=user.id, status="ready", init_status="done",
        config={"position": "后端", "style": "严谨", "difficulty": 1},
        persona={"opening": "欢迎参加本次技术面试。", "name": "面试官", "style": "严谨",
                 "position": "后端", "difficulty": 1},
        profile={"basic": {"name": "测试候选人"}, "skills": ["Python"], "projects": [], "awards": [], "internships": []},
        project_reports=[{"repo": {"url": "https://github.com/octocat/Hello-World"},
                          "findings": [{"id": "F-001", "text": "项目使用缓存优化查询",
                                        "source_url": "https://github.com/octocat/Hello-World"}]}],
        directions=[QuestionDirection(id=f"Q-{s:03d}", stage=s, topic=hint,
                                      evidence_ids=["F-001"]).model_dump()
                    for s, hint in ((1, "自我介绍"), (2, "项目缓存实现"), (3, "缓存原理"), (5, "反问"))],
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return client, headers, user, interview


def test_live_custom_llm_config_applies_and_delete_restores(db, open_registration):
    client = TestClient(_live_app(db))
    headers = register_and_login(client, "livecfg")
    # 1) 自定义模型指向不存在的模型名：必须实际走自定义配置并失败，而不是悄悄用默认模型成功
    bad = client.put("/api/v1/users/me/llm-config", headers=headers, json={
        "base_url": settings.llm_base_url,
        "model": settings.llm_model + "-definitely-invalid",
        "api_key": settings.llm_api_key,
    })
    assert bad.status_code == 200, bad.text
    assert "llm_api_key" not in bad.text and settings.llm_api_key not in bad.text
    db.rollback()
    user = db.query(User).filter_by(username="livecfg").one()
    db.refresh(user)
    assert uses_custom_llm(user) is True
    target = resolve_llm_target(user)
    assert target.using_custom and target.model.endswith("-definitely-invalid")
    failed = False
    try:
        llm = get_llm(user, purpose="parse")
        llm.invoke([SystemMessage(content="只输出 JSON"), HumanMessage(content='{"ok":true,"note":"x"}')])
    except Exception:
        failed = True
    assert failed, "无效自定义模型应真实调用失败，证明未回退默认模型"

    # 2) 保存有效自定义配置并完成一次真实结构化调用
    good = client.put("/api/v1/users/me/llm-config", headers=headers, json={
        "base_url": settings.llm_base_url,
        "model": settings.llm_model,
        "api_key": settings.llm_api_key,
    })
    assert good.status_code == 200 and good.json()["has_custom_llm"] is True
    db.rollback()
    user = db.query(User).filter_by(username="livecfg").one()
    db.refresh(user)
    assert settings.llm_api_key not in good.text
    result = structured_generate(
        get_llm(user, purpose="parse"),
        "只输出 JSON，note 写“custom-ok”。",
        "输出 {\"ok\": true, \"note\": \"custom-ok\"}",
        Echo,
    )
    assert result.parsed.ok is True and result.input_tokens > 0

    # 3) 删除配置后回退项目默认模型
    deleted = client.delete("/api/v1/users/me/llm-config", headers=headers)
    assert deleted.status_code == 204
    db.rollback()
    user = db.query(User).filter_by(username="livecfg").one()
    db.refresh(user)
    assert uses_custom_llm(user) is False
    assert resolve_llm_target(user).model == settings.llm_model
    result2 = structured_generate(
        get_llm(user, purpose="parse"),
        "只输出 JSON，note 写“default-ok”。",
        "输出 {\"ok\": true, \"note\": \"default-ok\"}",
        Echo,
    )
    assert result2.parsed.ok is True and result2.input_tokens > 0


def test_live_default_interview_stop_continue_and_report(db, open_registration):
    client, headers, user, interview = _ready_interview(db, "liveflow")
    path = f"/api/v1/interviews/{interview.id}"
    first = _events(client.post(f"{path}/start", headers=headers))
    assert first[-1][1]["interview_status"] == "running"
    opening = "".join(d["text"] for e, d in first if e == "token")
    assert opening.strip()

    # 第一轮真实模型生成下一问
    answer1 = _events(client.post(f"{path}/answers", headers=headers,
                                  json={"content": "我负责用 Python 编写了缓存模块，减少了重复查询。",
                                        "client_msg_id": "live-a1"}))
    assert answer1[-1][0] == "done"
    messages = client.get(f"{path}/messages", headers=headers).json()
    assert len(messages) == 3 and messages[-1]["role"] == "interviewer"
    assert messages[-1]["content"].strip()

    # 第二轮提交后用独立线程等待 SSE，同时轮询生成状态并调用停止接口
    stopped = False
    stop_attempts = 0
    for attempt in range(4):
        stop_attempts += 1
        cid = f"live-stop-{attempt}"
        holder = []

        def ask(cid=cid):
            c = TestClient(_live_app(db))
            try:
                holder.append(c.post(f"{path}/answers", headers=headers,
                                     json={"content": "我在项目里用缓存降低了数据库压力，并处理了失效策略。",
                                           "client_msg_id": cid}))
            finally:
                c.close()

        thread = Thread(target=ask)
        thread.start()
        seen_generating = False
        deadline = time.time() + 15
        while time.time() < deadline:
            detail = client.get(path, headers=headers).json()
            if detail["generating"]:
                seen_generating = True
                break
            if holder:
                break
            time.sleep(0.01)
        if seen_generating:
            stop = client.post(f"{path}/stop", headers=headers)
            assert stop.status_code == 200
            if stop.json()["stopped"]:
                stopped = True
                thread.join(10)
                assert not thread.is_alive()
                detail = client.get(path, headers=headers).json()
                assert detail["generating"] is False and detail["status"] == "running"
                # 停止后立即重试同一回答（幂等键复用已保存候选人消息）
                retry = _events(client.post(f"{path}/answers", headers=headers,
                                            json={"content": "我在项目里用缓存降低了数据库压力，并处理了失效策略。",
                                                  "client_msg_id": cid}))
                assert retry[-1][0] == "done"
                break
        thread.join(30)
    assert stopped, f"未能在真实模型生成期间命中停止窗口（尝试 {stop_attempts} 次）"

    messages = client.get(f"{path}/messages", headers=headers).json()
    candidate_msgs = [m for m in messages if m["role"] == "candidate"]
    assert candidate_msgs
    # 结束面试并触发真实报告生成
    finished = client.post(f"{path}/finish", headers=headers)
    assert finished.status_code == 200, finished.text
    db.rollback()
    row = db.get(Interview, interview.id)
    db.refresh(row)
    assert row.status == "finished"
    assert row.report_status in ("done", "partial"), row.warnings
    assert row.report is not None
    exported = client.get(f"{path}/report.md", headers=headers)
    assert exported.status_code == 200
    assert "内容由 AI 生成，仅供训练参考" in exported.text
