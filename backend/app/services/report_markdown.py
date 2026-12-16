"""将已保存的报告转成 Markdown；不重新请求模型或外部来源。"""

import re
from datetime import datetime
from html import escape

from app.models.schemas import InterviewReport, MessageCitation, ReportReferences
from app.services.state_machine import STAGE_NAMES

_STATUS = {
    "verified": "已核实", "contradicted": "存在矛盾", "suspicious": "有疑点", "unverifiable": "无法核验",
}


def _text(value: str) -> str:
    # 模型、用户和网页正文不能插入 HTML、图片、链接或额外标题。
    value = escape(value, quote=False)
    return re.sub(r"([\\`*_{}\[\]#!|~])", r"\\\1", " ".join(value.splitlines()))


def _time(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else "未记录"


def _duration(seconds: int) -> str:
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def _refs(item: ReportReferences) -> str:
    ids = [f"消息 #{mid}" for mid in item.message_ids] + item.evidence_ids
    return "（依据：" + "、".join(ids) + "）"


def render_markdown(report: InterviewReport) -> str:
    score = f"{report.total_score:.1f} / 100" if report.total_score is not None else "材料不足，未评分"
    duration = _duration(report.duration_s) if report.duration_s is not None else "未记录"
    lines = [f"# 面试评估报告 · #{report.interview_id}", "", f"> {report.notice}", ""]
    if cfg := report.config:
        lines.append(f"- 岗位：{_text(cfg.position)} · 风格：{cfg.style} · 难度：{cfg.difficulty}")
    lines.extend([
        f"- 时间：{_time(report.started_at)} 至 {_time(report.ended_at)}",
        f"- 时长：{duration} · 作答：{report.answer_count} 次",
        f"- **总分：{score}**", "", _text(report.summary), "",
    ])
    if report.dimensions:
        lines.extend(["## 维度评分", ""])
        for d in report.dimensions:
            lines.extend([f"### {d.label} · {d.score} 分（权重 {d.weight * 100:g}%）", "",
                          _text(d.comment) + _refs(d), ""])
    if report.stage_performance:
        lines.extend(["## 各阶段表现", ""])
        for s in report.stage_performance:
            lines.append(f"- **{s.stage}. {STAGE_NAMES[s.stage]}**：{_text(s.comment)}")
    if report.issues:
        lines.extend(["", "## 问题点", ""])
        for issue in report.issues:
            lines.append(f"- {_text(issue.problem)}{_refs(issue)}")
    if report.improvement_plan:
        lines.extend(["", "## 改进计划", ""])
        for step in report.improvement_plan:
            lines.append(f"- **优先级 {step.priority} · {_text(step.problem)}**：{_text(step.action)}")
    if report.citations:
        lines.extend(["", "## 引文与来源", ""])
    for c in report.citations:
        if isinstance(c, MessageCitation):
            role = "候选人" if c.role == "candidate" else "面试官"
            timing = f" · 作答 {_duration(c.answer_duration_s)}" if c.answer_duration_s is not None else ""
            lines.extend([f"### 消息 #{c.id} · 第 {c.seq} 条 · {role}{timing}", ""])
            lines.extend("> " + _text(line) for line in c.text.splitlines())
        else:
            status = _STATUS[c.status] if c.status else "项目分析"
            lines.extend([f"### {c.id} · {status}", "", f"> {_text(c.text)}"])
            if c.note:
                lines.extend(["", _text(c.note)])
            for source in c.sources:
                lines.append("")
                if re.fullmatch(r"https?://[^\s<>]+", source.url, re.I):
                    lines.append(f"- {_text(source.title or '来源')}：<{source.url}>")
                if source.snippet:
                    lines.extend("> " + _text(line) for line in source.snippet.splitlines())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
