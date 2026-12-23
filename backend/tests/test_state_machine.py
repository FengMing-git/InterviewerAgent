import pytest

from app.config import MAX_TURNS
from app.models.schemas import QuestionDirection
from app.services.state_machine import advance


@pytest.mark.parametrize("difficulty,limit", [(1, 0), (2, 1), (3, 2)])
def test_followup_limits(difficulty, limit):
    directions = [QuestionDirection(id="Q-001", stage=2, topic="实现", state="active"),
                  QuestionDirection(id="Q-002", stage=3, topic="原理")]
    for used in range(limit + 1):
        move = advance(2, directions, action="followup", difficulty=difficulty)
        assert move.is_followup == (used < limit)
        assert move.stage == (2 if used < limit else 3)
        assert directions[0].followups_used == used  # 输入不变
        directions = move.directions


@pytest.mark.parametrize("risk,expected", [("verified", 5), ("suspicious", 4)])
def test_skip_entire_stage_and_build_challenge(risk, expected):
    directions = [QuestionDirection(id=f"Q-{i:03d}", stage=stage, topic="方向", state=state)
                  for i, (stage, state) in enumerate([(3, "active"), (3, "pending"), (5, "pending")], 1)]
    move = advance(3, directions, action="skip",
                   risk_items=[{"id": "C-001", "claim": "简历称缓存命中率 95%", "status": risk}])
    assert move.stage == expected
    assert all(d.state == "done" for d in move.directions[:2])
    if expected == 4:
        assert move.active.evidence_ids == ["C-001"]
        assert move.active.topic == "简历称缓存命中率 95%"


def test_challenge_without_claim_uses_generic_topic():
    move = advance(2, [QuestionDirection(id="Q-001", stage=2, topic="实现", state="active")],
                   action="skip", risk_items=[{"id": "C-001", "status": "suspicious"}])
    assert move.stage == 4
    assert move.active.topic == "待澄清的陈述"


def test_round_limit_reserves_last_question_for_closing():
    start = advance(1, [], action="start")
    assert start.active.stage == 1
    closing = advance(1, start.directions, action="next", turns=MAX_TURNS - 1)
    assert closing.active.stage == 5
    done = advance(5, closing.directions, action="next", turns=MAX_TURNS)
    assert done.active is None
    assert all(d.state == "done" for d in done.directions)
