"""报告提示词在线验证（仅使用合成材料）：uv run pytest backend/tests/live_report.py -s。"""

from datetime import datetime, timedelta

import pytest

from app.agent.llm import TokenCounter
from app.config import settings
from app.models.orm import Interview, Message, User
from app.services.report import generate_report


def sample() -> tuple[Interview, list[Message]]:
    start = datetime(2026, 10, 15, 14, 0)
    url = "https://example.org/demo/cache"
    interview = Interview(
        id=123, status="finished", stage=5, started_at=start, ended_at=start + timedelta(minutes=6),
        config={"position": "后端开发", "difficulty": 2, "style": "严谨"},
        profile={"skills": ["Python", "Redis"], "projects": [{"name": "商品目录", "role": "后端"}]},
        project_reports=[{"repo": {"url": url}, "findings": [
            {"id": "F-001", "text": "商品详情先读 Redis，未命中时从 MySQL 查询后写入缓存。", "source_url": url},
            {"id": "F-002", "text": "商品有效期为 5 分钟，没有互斥控制。", "source_url": url},
        ]}],
        verification_items=[{"id": "C-001", "claim": "接口加速十倍", "status": "unverifiable",
                             "note": "公开仓库缺少压测结果。", "evidence": []}],
    )
    turns = [
        (1, "请简单介绍自己。", "我主要做 Python 后端，负责商品目录的查询缓存。"),
        (2, "介绍一次商品访问的处理流程。", "我按商品 ID 查 Redis，未命中才查 MySQL 并缓存五分钟。更新时提交事务后删缓存。"),
        (3, "热点键失效时如何保障数据库可用？", "现在没有保护。可用互斥锁让单个请求回源，其他请求短暂等待后重试。也可以异步刷新，但需要允许返回旧值。"),
        (4, "十倍提速的依据是什么？", "当时只比较单次本地请求，没有并发压测，不能证明线上效果。"),
        (5, "还有什么想问的吗？", "团队通常如何做缓存故障演练？"),
    ]
    messages = []
    for stage, question, answer in turns:
        for role, content in (("interviewer", question), ("candidate", answer)):
            seq = len(messages) + 1
            messages.append(Message(
                interview_id=123, id=400 + seq, seq=seq, stage=stage, role=role, content=content,
                created_at=start + timedelta(seconds=seq * 33),
                answer_duration_s=30 if role == "candidate" else None,
                response_ms=820 if role == "interviewer" else None,
            ))
    messages[2].evidence_ids = ["F-001"]
    messages[4].evidence_ids = ["F-002"]
    messages[6].evidence_ids = ["C-001"]
    messages[3].verify_result = {
        "id": "V-004", "status": "verified", "note": "缓存有效期与代码一致。",
        "evidence": [{"url": url, "title": "商品缓存", "snippet": "TTL = 300"}],
    }
    return interview, messages


@pytest.mark.parametrize("case", ["full", "early", "greeting"])
def test_live_report(case):
    interview, messages = sample()
    if case == "early":
        messages = messages[:6]
    if case == "greeting":
        messages = messages[:2]
        messages[-1].content = "你好，今天先不面试了。"
    counter = TokenCounter()
    report, warnings = generate_report(interview, messages, User(), counter)
    print(f"{case} report/{settings.llm_model} in={counter.input_tokens} out={counter.output_tokens}")
    print(report.model_dump_json(indent=2), warnings)
    assert report.summary and not warnings
    assert "在训练中并不常见" not in report.summary
    if case == "greeting":
        assert not report.dimensions and report.total_score is None
    else:
        assert len(report.dimensions) == 5 and report.total_score is not None
        assert report.issues and report.improvement_plan
        assert all(d.message_ids for d in report.dimensions)
        assert {s.stage for s in report.stage_performance} == {m.stage for m in messages}
        originals = {m.id: m.content for m in messages}
        for citation in report.citations:
            if citation.kind == "message":
                assert citation.text == originals[citation.id]
