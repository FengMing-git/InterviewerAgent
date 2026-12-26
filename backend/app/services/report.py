"""面试评估（Plan §6.5）：只用本场记录回查引文，确定性计分，保存可导出的快照。"""

import json
import re
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select

from app.agent.llm import TokenCounter, get_llm, structured_generate
from app.agent.prompts import REPORT_SYSTEM
from app.config import SCORE_LABELS, SCORE_WEIGHTS
from app.core.errors import AppError
from app.core.logger import get_logger
from app.models.orm import Interview, Message, User
from app.models.schemas import (
    Evidence, EvidenceCitation, InterviewReport, MessageCitation, ReportDimension,
    ReportDraft, ReportReferences, StagePerformance,
)
from app.services.interview_engine import messages_query
from app.services.state_machine import STAGE_NAMES
from app.services.tasks import clear_failure_warnings, task_session

log = get_logger(__name__)


def calculate_total_score(scores: dict[str, int]) -> Decimal:
    """只在最终求和后四舍五入；从十进制字符串构造权重，避免二进制浮点误差。"""
    weights = {k: Decimal(str(w)) for k, w in SCORE_WEIGHTS.items()}
    if (weights.keys() != SCORE_LABELS.keys() or any(not w.is_finite() or w < 0 for w in weights.values())
            or sum(weights.values()) != 1):
        raise ValueError("评分权重必须齐备、非负且合计为 1")
    if scores.keys() != weights.keys() or any(type(s) is not int or not 0 <= s <= 100 for s in scores.values()):
        raise ValueError("五维分数必须齐备且为 0~100 的整数")
    total = sum(scores[k] * w for k, w in weights.items())
    return total.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _evidence(interview: Interview, messages: list[Message]) -> dict[str, EvidenceCitation]:
    """F/C/V 编号只在本场、对应类型内有效；URL 和摘要均来自原始记录。"""
    entries = {}
    for project in interview.project_reports or []:
        for f in project.get("findings") or []:
            if re.fullmatch(r"F-\d{3}", f["id"]):
                entries[f["id"]] = EvidenceCitation(
                    kind="finding", id=f["id"], text=f["text"],
                    sources=[Evidence(url=f["source_url"])] if f.get("source_url") else [],
                )
    for item in interview.verification_items or []:
        if re.fullmatch(r"C-\d{3}", item["id"]):
            entries[item["id"]] = EvidenceCitation(
                kind="verification", id=item["id"], text=item["claim"], status=item["status"],
                note=item.get("note"), sources=item.get("evidence") or [],
            )
    for message in messages:
        item = message.verify_result
        if item and re.fullmatch(r"V-\d{3}", item["id"]):
            entries[item["id"]] = EvidenceCitation(
                kind="answer", id=item["id"], text=item["note"], status=item["status"],
                sources=item.get("evidence") or [],
            )
    return entries


def _prompt(interview: Interview, messages: list[Message], evidence: dict[str, EvidenceCitation]) -> str:
    return json.dumps({
        "dimensions": SCORE_LABELS, "stages": STAGE_NAMES, "config": interview.config,
        "profile": {k: v for k, v in (interview.profile or {}).items() if k != "basic"},
        "messages": [{
            "id": m.id, "role": m.role, "stage": m.stage, "content": m.content,
            "is_followup": m.is_followup, "evidence_ids": m.evidence_ids,
            "verify_id": (m.verify_result or {}).get("id"),
            "answer_duration_s": m.answer_duration_s, "response_ms": m.response_ms,
        } for m in messages],
        "evidence": [e.model_dump(exclude_none=True) for e in evidence.values()],
    }, ensure_ascii=False)


def _assemble(
    report: InterviewReport, draft: ReportDraft, messages: list[Message], evidence: dict[str, EvidenceCitation],
) -> list[str]:
    """过滤越界编号，合并重复引文。无可回查作答的评价不能计分。"""
    warnings = []
    by_id = {m.id: m for m in messages}
    answers = {m.id for m in messages if m.role == "candidate"}
    stages = {by_id[mid].stage for mid in answers}
    cited_messages: set[int] = set()
    cited_evidence: set[str] = set()

    def check(item: ReportReferences) -> bool:
        mids = [i for i in dict.fromkeys(item.message_ids) if i in by_id]
        eids = [i for i in dict.fromkeys(item.evidence_ids) if i in evidence]
        if set(item.message_ids) - set(mids) or set(item.evidence_ids) - set(eids):
            warnings.append("已丢弃不属于本场的消息或证据编号。")
        if not answers.intersection(mids):
            warnings.append("部分评价缺少可回查的作答，已移除。")
            return False
        item.message_ids, item.evidence_ids = mids, eids
        cited_messages.update(mids)
        cited_evidence.update(eids)
        return True

    dimensions = {d.key: d for d in draft.dimensions}
    for key, label in SCORE_LABELS.items():
        dimension = dimensions[key]
        if check(dimension):
            report.dimensions.append(ReportDimension(
                **dimension.model_dump(), label=label, weight=SCORE_WEIGHTS[key],
            ))
    if len(report.dimensions) == len(SCORE_LABELS):
        report.total_score = float(calculate_total_score({d.key: d.score for d in report.dimensions}))
        report.summary = draft.summary
    else:
        report.summary = "部分维度缺少有效作答引文，材料不足，未计算总分。"

    comments = {s.stage: s for s in draft.stage_performance}
    if comments.keys() - stages:
        warnings.append("已移除没有作答的阶段评语。")
    report.stage_performance = [
        comments.get(s) or StagePerformance(stage=s, comment="本阶段暂无单独评语。")
        for s in STAGE_NAMES if s in stages
    ]
    report.issues = [issue for issue in draft.issues if check(issue)]
    if report.dimensions or report.issues:
        report.improvement_plan = sorted(draft.improvement_plan, key=lambda item: item.priority)
    report.citations = [
        MessageCitation(id=m.id, seq=m.seq, role=m.role, text=m.content, answer_duration_s=m.answer_duration_s)
        for m in messages if m.id in cited_messages
    ]
    report.citations.extend(e for k, e in evidence.items() if k in cited_evidence)
    return list(dict.fromkeys(warnings))


def generate_report(
    interview: Interview, messages: list[Message], user: User, counter: TokenCounter,
) -> tuple[InterviewReport, list[str]]:
    messages = [m for m in messages if m.interview_id == interview.id]
    duration = None
    if interview.started_at and interview.ended_at:
        duration = max(0, int((interview.ended_at - interview.started_at).total_seconds()))
    report = InterviewReport(
        interview_id=interview.id, config=interview.config, started_at=interview.started_at,
        ended_at=interview.ended_at, duration_s=duration,
        answer_count=sum(m.role == "candidate" for m in messages),
        summary="本场未收到作答，材料不足，无法评分。下次请先回答面试问题再结束。",
    )
    if not report.answer_count:
        return report, []
    evidence = _evidence(interview, messages)
    llm = get_llm(user, purpose="report").with_config(callbacks=[counter])
    draft = structured_generate(
        llm, REPORT_SYSTEM, _prompt(interview, messages, evidence), ReportDraft, purpose="面试评估报告",
    ).parsed
    if draft.insufficient_reason:
        report.summary = f"材料不足，未评分。{draft.insufficient_reason}"
        return report, []
    warnings = _assemble(report, draft, messages, evidence)
    return report, warnings


def run_report(interview_id: int) -> None:
    """领取一次 pending 任务；模型调用期间不持锁、不占用数据库连接。"""
    statement = select(Interview).where(Interview.id == interview_id).with_for_update()
    with task_session() as db:
        interview = db.scalar(statement)
        if not interview or interview.status != "finished" or interview.report_status != "pending":
            return
        interview.report_status = "running"
        db.commit()

    counter = TokenCounter()
    report = None
    failure_code: int | None = None
    try:
        with task_session() as db:
            user = db.get(User, interview.user_id)
            messages = list(db.scalars(messages_query(interview_id)))
        if not user:
            return  # 用户和所属面试已级联删除
        report, warnings = generate_report(interview, messages, user, counter)
    except Exception as exc:
        log.warning("报告生成失败：interview_id=%s type=%s", interview_id, type(exc).__name__)
        failure_code = exc.code if isinstance(exc, AppError) else None
        warnings = [exc.message if isinstance(exc, AppError) else "报告生成失败，请稍后重试。"]

    succeeded = report is not None
    with task_session() as db:
        row = db.scalar(statement)
        if not row or row.report_status != "running":
            return
        if report is not None:
            row.report = report.model_dump(mode="json")
            row.total_score = report.total_score
            row.report_status = "done" if report.total_score is not None else "partial"
        else:
            row.report_status = "failed"
        if warnings:
            occurred_at = datetime.now().isoformat(timespec="seconds")
            entries: list[dict] = []
            for message in warnings:
                entry: dict = {"task": "report", "message": message}
                if not succeeded:
                    # 失败才进入 latest_failure；成功生成的引文微调提示保持普通 warning。
                    entry["kind"] = "failure"
                    entry["occurred_at"] = occurred_at
                    if failure_code is not None:
                        entry["code"] = failure_code
                entries.append(entry)
            row.warnings = (row.warnings or []) + entries
        usage = row.token_usage or {}
        row.token_usage = {
            "input": usage.get("input", 0) + counter.input_tokens,
            "output": usage.get("output", 0) + counter.output_tokens,
        }
        db.commit()
    if succeeded:
        clear_failure_warnings(interview_id, "report")
