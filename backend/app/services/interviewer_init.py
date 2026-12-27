"""面试官初始化服务（Plan §6.1 ②；SRS 功能模块 5，M6）。

两批提问方向（D5）：
  * **第一批**（run_init）：D4 人设 + 第 1、2、3、5 阶段方向，证据引用 F-xxx；
    完成后 init_status=done、status=ready（核验不阻塞开始面试）。
    第 1 阶段固定 1 个方向（自我介绍）、第 5 阶段固定收尾反问，由代码生成；
    第 2、3 阶段由 LLM 生成并做证据校验。
  * **第二批**（maybe_append_stage4）：核验完成后追加第 4 阶段方向，
    只针对 contradicted / suspicious 条目，证据引用 C-xxx；一条都没有就
    不生成（状态机进入第 4 阶段时按 Plan §6.3 跳过）。

两个任务并行，谁后完成谁触发追加；用进程内锁 + 行锁 + 「已有第 4 阶段方向
就跳过」保证只追加一次（单进程部署，Plan §1）。

方向编号 Q-001..；运行时字段 state=pending / followups_used=0（P3 状态机维护）。
"""

from __future__ import annotations

import json
import re
import threading
from typing import Literal

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select

from app.agent.llm import get_llm, structured_generate
from app.agent.prompts import INIT_SYSTEM, STAGE4_SYSTEM, init_user_prompt, stage4_user_prompt
from app.config import (
    DIRECTIONS_STAGE2_MAX,
    DIRECTIONS_STAGE3_MAX,
    DIRECTIONS_STAGE4_MAX,
    QUESTION_MAX_CHARS,
)
from app.core.errors import AppError
from app.core.logger import get_logger
from app.models.orm import Interview
from app.models.schemas import Persona, QuestionDirection
from app.services.tasks import (
    add_warning,
    clear_failure_warnings,
    load_user,
    merge_token_usage,
    task_session,
)

log = get_logger(__name__)

# 追加第 4 阶段方向的进程内互斥（init / research 两个线程都可能触发）
_append_lock = threading.Lock()


# --------------------------------------------------------------------------- #
# LLM 输出契约
# --------------------------------------------------------------------------- #
class _DirectionDraft(BaseModel):
    stage: Literal[2, 3]
    topic: str
    evidence_ids: list[str] = Field(default_factory=list)
    priority: Literal[1, 2, 3] = 2


class _InitDraft(BaseModel):
    persona_name: str = "面试官"
    opening: str
    directions: list[_DirectionDraft] = Field(default_factory=list)


class _Stage4Direction(BaseModel):
    topic: str
    evidence_ids: list[str] = Field(default_factory=list)
    priority: Literal[1, 2, 3] = 2


class _Stage4Draft(BaseModel):
    directions: list[_Stage4Direction] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# 第一批：人设 + 第 1、2、3、5 阶段方向
# --------------------------------------------------------------------------- #
def run_init(interview_id: int) -> None:
    """PUT /profile / retry(init) 的后台任务：D4 + 第一批 D5 → ready。"""
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is None or interview.status not in ("initializing", "ready"):
            log.warning("面试官初始化任务丢弃：interview_id=%s 状态不符", interview_id)
            return
        interview.init_status = "running"
        db.commit()
        profile = dict(interview.profile or {})
        config = dict(interview.config or {})
        reports = list(interview.project_reports or [])
        # 重试场景保留已生成的第 4 阶段方向（核验结果未变时不重复生成）
        existing_stage4 = [d for d in interview.directions or [] if d.get("stage") == 4]
        user = load_user(db, interview.user_id)

    try:
        llm = get_llm(user, purpose="init")
        result = structured_generate(
            llm,
            INIT_SYSTEM,
            init_user_prompt(
                config, json.dumps(profile, ensure_ascii=False), _evidence_text(reports)
            ),
            _InitDraft,
            purpose="面试官初始化",
        )
        persona, directions, notes = _assemble(
            result.parsed, config, reports, existing_stage4
        )
    except AppError as exc:
        _fail_init(interview_id, exc.message, exc.code)
        return
    except Exception as exc:  # noqa: BLE001
        log.exception("面试官初始化任务异常：interview_id=%s", interview_id)
        _fail_init(interview_id, f"面试官初始化异常：{exc}")
        return

    with task_session() as db:
        statement = select(Interview).where(Interview.id == interview_id).with_for_update()
        interview = db.execute(statement).scalar_one_or_none()
        if interview is None:
            return
        interview.persona = persona.model_dump()
        assembled = [d.model_dump() for d in directions]
        # 并发防护：若核验侧在本任务运行期间已追加第 4 阶段方向，
        # 以库里的为准（不用启动时的旧快照覆盖），重新排序编号
        db_stage4 = [d for d in interview.directions or [] if d.get("stage") == 4]
        if db_stage4:
            assembled = [d for d in assembled if d.get("stage") != 4] + db_stage4
            assembled.sort(key=lambda d: d.get("stage") or 0)
            for index, d in enumerate(assembled, start=1):
                d["id"] = f"Q-{index:03d}"
        interview.directions = assembled
        interview.init_status = "done"
        if interview.status == "initializing":
            interview.status = "ready"  # 核验不阻塞开始面试（Plan §6.1）
        db.commit()

    clear_failure_warnings(interview_id, "init")
    with task_session() as db:
        for note in notes:
            add_warning(db, interview_id, "init", note)
    merge_token_usage(interview_id, result.input_tokens, result.output_tokens)
    log.info(
        "面试官初始化完成：interview_id=%s 人设「%s」方向 %d 条",
        interview_id, persona.name, len(directions),
    )

    # 核验可能已先完成（两个任务并行）：此时由本侧触发第二批追加
    maybe_append_stage4(interview_id)


def _assemble(
    draft: _InitDraft,
    config: dict,
    reports: list[dict],
    existing_stage4: list[dict],
) -> tuple[Persona, list[QuestionDirection], list[str]]:
    """组装 D4 + 第一批 D5：固定方向（代码）+ LLM 方向（证据校验）+ 兜底。"""
    notes: list[str] = []
    findings = [
        f for r in reports for f in r.get("findings") or [] if f.get("id")
    ]
    f_ids = [f["id"] for f in findings]
    f_set = set(f_ids)

    persona = Persona(
        name=(draft.persona_name or "面试官").strip()[:32] or "面试官",
        style=config.get("style") or "严谨",
        difficulty=config.get("difficulty") or 2,
        position=config.get("position") or "后端",
        opening=_plain_text(draft.opening)[:QUESTION_MAX_CHARS],
    )

    directions: list[QuestionDirection] = []
    # 第 1 阶段固定 1 个方向（自我介绍，Plan §6.3）
    directions.append(QuestionDirection(
        stage=1, topic="自我介绍：教育背景、技能与项目经历概览",
        evidence_ids=f_ids[:1], priority=1,
    ))

    # 第 2、3 阶段：LLM 生成，证据 ID 必须属于 F 集合
    kept: dict[int, list[QuestionDirection]] = {2: [], 3: []}
    for d in draft.directions:
        topic = d.topic.strip()
        ids = [i for i in d.evidence_ids if i in f_set]
        if not topic:
            continue
        if not ids:
            notes.append(f"丢弃无有效证据的第 {d.stage} 阶段方向：{topic[:40]}")
            continue
        kept[d.stage].append(QuestionDirection(
            stage=d.stage, topic=topic[:200], evidence_ids=ids, priority=d.priority,
        ))
    for stage, cap in ((2, DIRECTIONS_STAGE2_MAX), (3, DIRECTIONS_STAGE3_MAX)):
        stage_dirs = kept[stage][:cap]
        if not stage_dirs and findings:
            stage_dirs = [_fallback_direction(stage, findings[0])]
            notes.append(f"第 {stage} 阶段方向缺失，已按证据模板生成兜底方向")
        directions.extend(stage_dirs)

    # 重试场景：保留已生成的第 4 阶段方向
    for raw in existing_stage4:
        try:
            directions.append(QuestionDirection.model_validate(raw))
        except ValidationError:
            log.warning("丢弃不合法的第 4 阶段方向记录")

    # 第 5 阶段固定收尾（先邀请反问再结束，Plan §6.3）
    directions.append(QuestionDirection(
        stage=5, topic="邀请候选人反问，解答疑问并收尾",
        evidence_ids=f_ids[:1], priority=3,
    ))
    if not f_ids:
        notes.append("项目分析未产出证据（F-xxx），开场与收尾方向暂无证据引用")

    directions.sort(key=lambda d: d.stage)  # 稳定排序，同阶段保持原顺序
    _renumber(directions)
    return persona, directions, notes


def _fallback_direction(stage: int, finding: dict) -> QuestionDirection:
    text = (finding.get("text") or "")[:60]
    topic = (
        f"项目深挖：围绕「{text}」追问实现细节与个人贡献"
        if stage == 2
        else f"原理追问：围绕「{text}」涉及的技术原理与选型权衡"
    )
    return QuestionDirection(stage=stage, topic=topic, evidence_ids=[finding["id"]], priority=1)  # type: ignore[arg-type]


def _plain_text(text: str) -> str:
    """开场白去 Markdown 记号、压缩空白（面试官消息一律纯文本）。"""
    text = re.sub(r"[*#`>]+", "", text or "")
    return " ".join(text.split())


def _renumber(directions: list[QuestionDirection], start: int = 1) -> None:
    for offset, direction in enumerate(directions):
        direction.id = f"Q-{start + offset:03d}"


def _evidence_text(reports: list[dict]) -> str:
    lines = []
    for report in reports:
        repo_url = (report.get("repo") or {}).get("url") or ""
        for finding in report.get("findings") or []:
            if finding.get("id"):
                lines.append(f"{finding['id']}：{finding.get('text')}（仓库：{repo_url}）")
    return "\n".join(lines)


def _fail_init(interview_id: int, message: str, code: int | None = None) -> None:
    with task_session() as db:
        interview = db.get(Interview, interview_id)
        if interview is not None:
            interview.init_status = "failed"
            db.commit()
        add_warning(db, interview_id, "init", message, code, failure=True)


# --------------------------------------------------------------------------- #
# 第二批：第 4 阶段挑战提问方向（只针对 contradicted / suspicious）
# --------------------------------------------------------------------------- #
def maybe_append_stage4(interview_id: int) -> None:
    """核验条目落库且初始化完成后，按风险条目追加第 4 阶段方向（幂等）。

    触发条件：init_status=done 且已有第一批方向且尚无第 4 阶段方向且
    存在 contradicted/suspicious 条目。核验运行中 verification_items 保持
    None（重试时旧条目已清），因此「条目存在」即代表核验已落库，
    无需再看 research_status（也避免了 init 先完成时拿旧条目提前追加）。
    LLM 失败时用模板兜底，保证风险条目仍会被追问。
    """
    with _append_lock:
        with task_session() as db:
            interview = db.get(Interview, interview_id)
            if interview is None or interview.init_status != "done" or interview.stage >= 5:
                return
            directions = list(interview.directions or [])
            if not directions or any(d.get("stage") == 4 for d in directions):
                return
            items = [
                i for i in interview.verification_items or []
                if i.get("status") in ("contradicted", "suspicious") and i.get("id")
            ]
            if not items:
                return  # 无风险条目 → 第 4 阶段无方向，状态机届时跳过
            user = load_user(db, interview.user_id)

        input_tokens = output_tokens = 0
        drafts: list[_Stage4Direction] = []
        try:
            llm = get_llm(user, purpose="init")
            result = structured_generate(
                llm, STAGE4_SYSTEM, stage4_user_prompt(_items_text(items)),
                _Stage4Draft, purpose="挑战提问方向",
            )
            drafts = result.parsed.directions
            input_tokens, output_tokens = result.input_tokens, result.output_tokens
        except AppError as exc:
            log.warning("挑战提问方向生成失败，走模板兜底：%s", exc.message)
        except Exception:  # noqa: BLE001
            log.exception("挑战提问方向生成异常，走模板兜底：interview_id=%s", interview_id)

        allowed = {i["id"] for i in items}
        new_dirs: list[QuestionDirection] = []
        for d in drafts[:DIRECTIONS_STAGE4_MAX]:
            ids = [i for i in d.evidence_ids if i in allowed]
            topic = d.topic.strip()
            if not ids or not topic:
                continue
            new_dirs.append(QuestionDirection(
                stage=4, topic=topic[:200], evidence_ids=ids, priority=d.priority,
            ))
        if not new_dirs:
            new_dirs = [
                QuestionDirection(
                    stage=4,
                    topic=f"请候选人就「{(i.get('claim') or '')[:80]}」补充说明或提供依据",
                    evidence_ids=[i["id"]],
                    priority=1 if i.get("risk_level") == "high" else 2,
                )
                for i in items[:DIRECTIONS_STAGE4_MAX]
            ]

        with task_session() as db:
            statement = select(Interview).where(Interview.id == interview_id).with_for_update()
            interview = db.execute(statement).scalar_one_or_none()
            if interview is None or interview.stage >= 5 or interview.status in ("finished", "aborted"):
                return
            existing = list(interview.directions or [])
            if any(d.get("stage") == 4 for d in existing):
                return  # 行锁内复查：另一线程已追加
            next_num = _next_q_number(existing)
            _renumber(new_dirs, start=next_num)
            interview.directions = existing + [d.model_dump() for d in new_dirs]
            db.commit()

        merge_token_usage(interview_id, input_tokens, output_tokens)
        log.info("第 4 阶段方向已追加：interview_id=%s 共 %d 条", interview_id, len(new_dirs))


def _next_q_number(directions: list[dict]) -> int:
    max_num = 0
    for d in directions:
        match = re.fullmatch(r"Q-(\d+)", str(d.get("id") or ""))
        if match:
            max_num = max(max_num, int(match.group(1)))
    return max_num + 1


def _items_text(items: list[dict]) -> str:
    lines = []
    for item in items:
        evidence = "；".join(
            e.get("url") or "" for e in item.get("evidence") or [] if e.get("url")
        )
        lines.append(
            f"{item['id']} [{item.get('status')}/{item.get('risk_level')}] "
            f"{item.get('claim')}（note：{item.get('note') or '无'}；证据：{evidence or '无'}）"
        )
    return "\n".join(lines)