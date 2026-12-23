"""纯状态迁移：不读数据库，不调用模型，也不修改输入方向。"""

from dataclasses import dataclass

from app.config import DIRECTIONS_STAGE4_MAX, MAX_FOLLOWUPS, MAX_TURNS
from app.models.schemas import QuestionDirection

STAGE_NAMES = {1: "开场", 2: "项目深挖", 3: "原理追问", 4: "挑战提问", 5: "收尾"}


@dataclass
class Transition:
    stage: int
    directions: list[QuestionDirection]
    active: QuestionDirection | None = None
    is_followup: bool = False


def advance(
    stage: int,
    directions: list[QuestionDirection],
    *,
    action: str,
    difficulty: int = 2,
    turns: int = 0,
    risk_items: list[dict] | None = None,
) -> Transition:
    """turns 为已发出的提问数；预留最后一轮邀请反问。"""
    directions = [d.model_copy() for d in directions]
    next_id = max((int(d.id.removeprefix("Q-")) for d in directions
                   if d.id.startswith("Q-") and d.id[2:].isdigit()), default=0) + 1

    def add(value: int, topic: str, evidence_ids: list[str] | None = None, priority: int = 2):
        nonlocal next_id
        directions.append(QuestionDirection(
            id=f"Q-{next_id:03d}", stage=value, topic=topic,
            evidence_ids=evidence_ids or [], priority=priority,
        ))
        next_id += 1

    if action == "start":
        for value, topic in ((1, "自我介绍"), (2, "项目实现与个人贡献"),
                             (3, "技术原理与选型"), (5, "邀请反问")):
            if not any(d.stage == value for d in directions):
                add(value, topic)

    force_closing = stage < 5 and turns >= MAX_TURNS - 1
    current = next((d for d in directions if d.stage == stage and d.state == "active"), None)
    if (action == "followup" and not force_closing and stage in (2, 3, 4) and current
            and current.followups_used < MAX_FOLLOWUPS[difficulty]):
        current.followups_used += 1
        return Transition(stage, directions, current, is_followup=True)

    for d in directions:
        if d.state == "active" or (action == "skip" and d.stage == stage) or (force_closing and d.stage < 5):
            d.state = "done"

    for value in range(5 if force_closing else stage, 6):
        if value == 4 and not any(d.stage == 4 for d in directions):
            items = [i for i in risk_items or [] if i.get("id") and
                     i.get("status") in ("contradicted", "suspicious")]
            for item in items[:DIRECTIONS_STAGE4_MAX]:
                # topic 直接用条目陈述：挑战问题、备选问题和核实提示才能指明在问哪一条
                claim = str(item.get("claim") or "").strip()[:200]
                add(4, claim or "待澄清的陈述", [item["id"]],
                    priority=1 if item.get("risk_level") == "high" else 2)
        pending = [d for d in directions if d.stage == value and d.state == "pending"]
        if pending:
            active = min(pending, key=lambda d: d.priority)
            active.state = "active"
            return Transition(value, directions, active)
    return Transition(5, directions)
