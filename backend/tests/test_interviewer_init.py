"""面试官初始化（services/interviewer_init.py）测试：假 LLM，不发生真实调用。

覆盖：第一批（D4 + 第 1/2/3/5 阶段方向、证据校验、兜底、ready 推进）、
第二批（只针对 contradicted/suspicious、证据过滤、幂等、模板兜底、触发条件）。
"""

from __future__ import annotations

import json

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.core.security import hash_password
from app.models.orm import Interview, User
from app.services import interviewer_init
from app.services.interviewer_init import maybe_append_stage4, run_init

REPO_URL = "https://github.com/octocat/Hello-World"

_PROFILE = {"basic": {"name": "张三"}, "skills": ["Python", "Redis"], "projects": [], "awards": [], "internships": []}
_CONFIG = {"style": "严谨", "difficulty": 2, "position": "后端"}
_REPORTS = [
    {"repo": {"url": REPO_URL},
     "findings": [
         {"id": "F-001", "text": "main.py 实现了入口逻辑", "source_url": f"{REPO_URL}/blob/main/main.py"},
         {"id": "F-002", "text": "使用 Redis 做订单缓存", "source_url": REPO_URL},
     ]}
]

_INIT_JSON = json.dumps({
    "persona_name": "林远",
    "opening": "你好，我是面试官林远。今天我们将按自我介绍、项目深挖、原理追问、挑战提问和收尾反问五个环节进行，请放松作答。",
    "directions": [
        {"stage": 2, "topic": "深挖订单缓存的实现细节", "evidence_ids": ["F-002"], "priority": 1},
        {"stage": 2, "topic": "无有效证据的方向", "evidence_ids": ["F-999"], "priority": 2},
        {"stage": 3, "topic": "Redis 持久化机制与选型权衡", "evidence_ids": ["F-002", "F-888"], "priority": 2},
    ],
}, ensure_ascii=False)


def _fake_llm(*contents: str) -> GenericFakeChatModel:
    return GenericFakeChatModel(messages=iter([AIMessage(content=c) for c in contents]))


def _setup_interview(db, *, status="initializing", init_status="pending",
                     research_status="pending", directions=None, verification_items=None) -> int:
    from sqlalchemy import select

    seq = db.scalar(select(User.id).order_by(User.id.desc())) or 0
    user = User(username=f"init{seq + 1:04d}", password_hash=hash_password("password123"))
    db.add(user)
    db.commit()
    interview = Interview(
        user_id=user.id, status=status, profile=_PROFILE, config=_CONFIG,
        project_reports=_REPORTS, init_status=init_status, research_status=research_status,
        directions=directions, verification_items=verification_items,
    )
    db.add(interview)
    db.commit()
    return interview.id


@pytest.fixture()
def patched_llm(monkeypatch):
    def patch(*contents: str) -> None:
        monkeypatch.setattr(interviewer_init, "get_llm", lambda *a, **k: _fake_llm(*contents))
    return patch


# --------------------------------------------------------------------------- #
# 第一批：run_init
# --------------------------------------------------------------------------- #
def test_run_init_generates_persona_and_directions(db, patched_llm):
    interview_id = _setup_interview(db)
    patched_llm(_INIT_JSON)

    run_init(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.init_status == "done"
    assert interview.status == "ready"  # 核验不阻塞（research 仍 pending）

    persona = interview.persona
    assert persona["name"] == "林远"
    assert persona["style"] == "严谨" and persona["difficulty"] == 2 and persona["position"] == "后端"
    assert len(persona["opening"]) <= 300

    directions = interview.directions
    stages = [d["stage"] for d in directions]
    assert stages == sorted(stages)
    assert stages.count(1) == 1 and stages.count(5) == 1  # 固定方向
    assert 2 in stages and 3 in stages and 4 not in stages  # 第一批不含第 4 阶段

    f_ids = {"F-001", "F-002"}
    for d in directions:
        assert d["id"].startswith("Q-")
        assert d["state"] == "pending" and d["followups_used"] == 0
        assert set(d["evidence_ids"]) <= f_ids  # F-999/F-888 被过滤
    assert [d["id"] for d in directions] == [f"Q-{i:03d}" for i in range(1, len(directions) + 1)]
    # 无有效证据的方向被丢弃并记 warning
    assert any("无有效证据" in w["message"] for w in interview.warnings)


def test_run_init_llm_failure_marks_failed(db, patched_llm):
    interview_id = _setup_interview(db)
    patched_llm("不是 JSON", "还不是 JSON")

    run_init(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.init_status == "failed"
    assert interview.status == "initializing"  # 未推进，等重试
    assert interview.persona is None
    assert any(w["task"] == "init" for w in interview.warnings)


def test_run_init_fallback_directions_when_llm_gives_none(db, patched_llm):
    interview_id = _setup_interview(db)
    patched_llm(json.dumps({"persona_name": "林远", "opening": "你好", "directions": []}, ensure_ascii=False))

    run_init(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    stages = [d["stage"] for d in interview.directions]
    assert 2 in stages and 3 in stages  # 证据模板兜底
    assert any("兜底" in w["message"] for w in interview.warnings)


def test_run_init_retry_preserves_stage4(db, patched_llm):
    stage4 = {"id": "Q-005", "stage": 4, "topic": "请说明获奖依据", "evidence_ids": ["C-001"],
              "priority": 1, "state": "pending", "followups_used": 0}
    interview_id = _setup_interview(db, status="ready", init_status="failed",
                                    research_status="done", directions=[stage4])
    patched_llm(_INIT_JSON)

    run_init(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    assert interview.init_status == "done"
    assert any(d["stage"] == 4 and d["topic"] == "请说明获奖依据" for d in interview.directions)


# --------------------------------------------------------------------------- #
# 第二批：maybe_append_stage4
# --------------------------------------------------------------------------- #
_FIRST_BATCH = [
    {"id": f"Q-{i:03d}", "stage": stage, "topic": f"方向{stage}", "evidence_ids": ["F-001"],
     "priority": 2, "state": "pending", "followups_used": 0}
    for i, stage in enumerate([1, 2, 3, 5], start=1)
]
_ITEMS = [
    {"id": "C-001", "claim": "获得蓝桥杯省级奖", "status": "verified", "evidence": [], "risk_level": "low"},
    {"id": "C-002", "claim": "独立完成订单系统", "status": "contradicted",
     "evidence": [{"url": REPO_URL}], "note": "提交作者另有其人", "risk_level": "high"},
    {"id": "C-003", "claim": "在某公司实习", "status": "suspicious", "evidence": [], "risk_level": "medium"},
    {"id": "C-004", "claim": "GPA 3.9", "status": "unverifiable", "evidence": [], "risk_level": "low"},
]
_STAGE4_JSON = json.dumps({
    "directions": [
        {"topic": "请说明订单系统的个人贡献依据", "evidence_ids": ["C-002", "C-999"], "priority": 1},
        {"topic": "请补充实习经历的证明材料", "evidence_ids": ["C-003"], "priority": 2},
        {"topic": "无证据方向", "evidence_ids": ["C-001"], "priority": 3},  # verified 条目不在允许集合
    ],
}, ensure_ascii=False)


def test_append_stage4_only_risk_items(db, patched_llm):
    interview_id = _setup_interview(db, status="ready", init_status="done",
                                    research_status="done", directions=list(_FIRST_BATCH),
                                    verification_items=_ITEMS)
    patched_llm(_STAGE4_JSON)

    maybe_append_stage4(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    stage4 = [d for d in interview.directions if d["stage"] == 4]
    assert len(stage4) == 2  # C-001（verified）的方向被过滤
    assert stage4[0]["id"] == "Q-005" and stage4[1]["id"] == "Q-006"  # 编号接续
    assert set(stage4[0]["evidence_ids"]) == {"C-002"}  # C-999 被过滤
    assert stage4[1]["evidence_ids"] == ["C-003"]


def test_append_stage4_idempotent(db, patched_llm):
    interview_id = _setup_interview(db, status="ready", init_status="done",
                                    research_status="done", directions=list(_FIRST_BATCH),
                                    verification_items=_ITEMS)
    patched_llm(_STAGE4_JSON)
    maybe_append_stage4(interview_id)
    db.expire_all()
    count = len(db.get(Interview, interview_id).directions)

    maybe_append_stage4(interview_id)  # 已有第 4 阶段 → 直接返回（不消耗 LLM）

    db.expire_all()
    assert len(db.get(Interview, interview_id).directions) == count


def test_append_stage4_skips_without_risk_items(db, patched_llm):
    items = [dict(i, status="verified") for i in _ITEMS]
    interview_id = _setup_interview(db, status="ready", init_status="done",
                                    research_status="done", directions=list(_FIRST_BATCH),
                                    verification_items=items)
    patched_llm()  # 空迭代器：若误调 LLM 会走兜底追加，下面断言可检出

    maybe_append_stage4(interview_id)

    db.expire_all()
    assert all(d["stage"] != 4 for d in db.get(Interview, interview_id).directions)


def test_append_stage4_waits_for_init_and_items(db, patched_llm):
    # init 未完成 → 不追加
    interview_id = _setup_interview(db, init_status="running", research_status="done",
                                    directions=list(_FIRST_BATCH), verification_items=_ITEMS)
    patched_llm(_STAGE4_JSON)
    maybe_append_stage4(interview_id)
    db.expire_all()
    assert all(d["stage"] != 4 for d in db.get(Interview, interview_id).directions)

    # 核验仍在运行（条目尚未落库，verification_items=None）→ 不追加
    interview_id = _setup_interview(db, status="ready", init_status="done",
                                    research_status="running", directions=list(_FIRST_BATCH),
                                    verification_items=None)
    maybe_append_stage4(interview_id)
    db.expire_all()
    assert all(d["stage"] != 4 for d in db.get(Interview, interview_id).directions)


def test_append_stage4_llm_failure_falls_back_to_template(db, patched_llm):
    interview_id = _setup_interview(db, status="ready", init_status="done",
                                    research_status="partial", directions=list(_FIRST_BATCH),
                                    verification_items=_ITEMS)
    patched_llm("坏输出", "还是坏输出")

    maybe_append_stage4(interview_id)

    db.expire_all()
    interview = db.get(Interview, interview_id)
    stage4 = [d for d in interview.directions if d["stage"] == 4]
    assert len(stage4) == 2  # C-002 / C-003 各一条模板方向
    assert stage4[0]["evidence_ids"] == ["C-002"] and stage4[0]["priority"] == 1  # high → 1
    assert stage4[1]["evidence_ids"] == ["C-003"] and stage4[1]["priority"] == 2