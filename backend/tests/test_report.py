"""P4 报告评分、引文、结束/重试和导出。仅使用合成数据及假模型。"""

import json
from datetime import datetime
from decimal import Decimal
from threading import Event, Thread

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from pydantic import ValidationError

from app.config import SCORE_LABELS, SCORE_WEIGHTS
from app.models.orm import Interview, Message, User
from app.models.schemas import InterviewReport, ReportDraft
from app.services import report
from app.services.report_markdown import render_markdown
from conftest import register_and_login

URL = "https://example.org/source"
SCORES = dict(zip(SCORE_LABELS, [80, 80, 80, 79, 81]))


def draft(mid=42):
    return {
        "dimensions": [dict(key=k, score=v, comment="有依据的评价", message_ids=[mid], evidence_ids=[])
                       for k, v in reversed(SCORES.items())],
        "stage_performance": [{"stage": 2, "comment": "能说明处理流程"}],
        "issues": [{"problem": "缺少边界条件", "message_ids": [mid], "evidence_ids": ["F-001"]}],
        "improvement_plan": [{"problem": "缺少边界条件", "action": "列举反例", "priority": 1}],
        "summary": "熟悉项目流程",
        "total_score": 100, "citations": [{"id": mid, "text": "模型改写的引文"}],
    }


def fake(monkeypatch, *outputs):
    messages = [AIMessage(content=json.dumps(o, ensure_ascii=False) if isinstance(o, dict) else o,
                          usage_metadata={"input_tokens": 10, "output_tokens": 6, "total_tokens": 16})
                for o in outputs]
    model = GenericFakeChatModel(messages=iter(messages))
    calls = []

    def get_llm(user, purpose):
        calls.append((user.id, purpose))
        return model

    monkeypatch.setattr(report, "get_llm", get_llm)
    return calls


def test_half_up_and_weight_validation(monkeypatch):
    assert report.calculate_total_score(SCORES) == Decimal("80.0")  # 79.95
    assert report.calculate_total_score(dict(SCORES, expression_logic=77)) == Decimal("79.7")  # 79.65
    assert report.calculate_total_score(dict.fromkeys(SCORES, 0)) == Decimal("0.0")
    assert report.calculate_total_score(dict.fromkeys(SCORES, 100)) == Decimal("100.0")
    for weights in ({}, dict(SCORE_WEIGHTS, expression_logic=0.05),
                    dict(SCORE_WEIGHTS, expression_logic=-0.05, evidence_consistency=0.30)):
        monkeypatch.setattr(report, "SCORE_WEIGHTS", weights)
        with pytest.raises(ValueError):
            report.calculate_total_score(SCORES)


@pytest.mark.parametrize("score", [None, -1, 101, 1.1, 50.0, True, "70"])
def test_strict_scores(score):
    data = draft()
    data["dimensions"][0]["score"] = score
    with pytest.raises(ValidationError):
        ReportDraft.model_validate(data)


def test_duplicate_or_missing_dimension():
    data = draft()
    data["dimensions"][1] = data["dimensions"][0]
    with pytest.raises(ValidationError):
        ReportDraft.model_validate(data)
    data["dimensions"].pop()
    with pytest.raises(ValidationError):
        ReportDraft.model_validate(data)


def test_citation_lookup_is_scoped_by_interview_and_kind(monkeypatch):
    interview = Interview(
        id=1, project_reports=[{"findings": [{"id": "F-001", "text": "本场发现", "source_url": URL}]}],
        verification_items=[{"id": "C-001", "claim": "缓存", "status": "unverifiable", "note": "未公开",
                             "evidence": [{"url": URL, "snippet": "项目文档原文"}]}],
    )
    answer = Message(id=42, interview_id=1, role="candidate", stage=2, seq=2, answer_duration_s=65,
                     content="真实回答\n![图片](https://example.org) <script>1</script>",
                     verify_result={"id": "V-002", "status": "verified", "note": "回答核实原文"})
    other = Message(id=99, interview_id=2, seq=2, role="candidate", content="另一场的回答",
                    verify_result={"id": "V-002", "status": "verified", "note": "另一场的核实"})
    data = draft()
    data["dimensions"][0].update(message_ids=[42, 99, 42], evidence_ids=["F-001", "V-002", "C-001", "C-002", "42"])
    data["issues"].append({"problem": "无效问题", "message_ids": [99], "evidence_ids": []})
    data["stage_performance"].append({"stage": 4, "comment": "没经历过的阶段"})
    fake(monkeypatch, data)
    result, warnings = report.generate_report(interview, [answer, other], User(), report.TokenCounter())
    assert warnings and result.total_score == 80.0
    assert [d.key for d in result.dimensions] == list(SCORES)
    assert result.dimensions[-1].message_ids == [42]
    assert result.dimensions[-1].evidence_ids == ["F-001", "V-002", "C-001"]
    assert [c.id for c in result.citations] == [42, "F-001", "C-001", "V-002"]
    assert result.citations[0].text == answer.content
    md = render_markdown(result)
    for text in ("本场发现", "项目文档原文", URL, "回答核实原文", "01:05", "无法核验"):
        assert text in md
    for text in ("另一场", "模型改写", "C-002", "无效问题", "没经历过的阶段", "![图片]", "<script>"):
        assert text not in md


def test_missing_answer_reference_does_not_count_as_score(monkeypatch):
    messages = [Message(id=42, interview_id=1, role="candidate", stage=2, seq=2, content="回答")]
    data = draft()
    data["dimensions"][0].update(message_ids=[999], comment="无依据评语")
    fake(monkeypatch, data)
    result, warnings = report.generate_report(Interview(id=1), messages, User(), report.TokenCounter())
    assert warnings and result.total_score is None and "材料不足" in result.summary
    assert "无依据评语" not in result.model_dump_json()


@pytest.fixture
def session_data(client, db):
    headers = register_and_login(client)
    user = db.query(User).one()
    interview = Interview(
        user_id=user.id, status="running", stage=2, started_at=datetime.now(),
        config={"position": "后端"}, token_usage={"input": 5, "output": 3},
        project_reports=[{"repo": {"url": URL}, "findings": [
            {"id": "F-001", "text": "原始发现", "source_url": URL},
        ]}],
    )
    db.add(interview)
    db.flush()
    answer = Message(interview_id=interview.id, seq=2, role="candidate", content="真实回答", stage=2)
    db.add_all([Message(interview_id=interview.id, seq=1, role="interviewer", stage=2, content="问题"), answer])
    db.commit()
    return headers, f"/api/v1/interviews/{interview.id}", interview, answer.id


def test_finish_once_download_and_access(session_data, db, client, monkeypatch):
    headers, path, row, mid = session_data
    data = draft(mid)
    data["dimensions"][0]["evidence_ids"] = ["F-999"]
    calls = fake(monkeypatch, data)
    assert client.get(path + "/report", headers=headers).status_code == 422
    assert client.post(path + "/retry/report", headers=headers).status_code == 422
    for _ in range(2):
        assert client.post(path + "/finish", headers=headers).status_code == 200
        db.rollback()
        db.refresh(row)
    assert calls == [(row.user_id, "report")]
    assert row.status == "finished" and row.report_status == "done" and row.total_score == 80
    assert row.token_usage == {"input": 15, "output": 9}
    assert row.warnings[-1]["task"] == "report"
    assert client.post(path + "/retry/report", headers=headers).status_code == 422
    result = client.get(path + "/report", headers=headers)
    assert result.status_code == 200
    saved = InterviewReport.model_validate(result.json())
    assert saved.total_score == 80 and saved.interview_id == row.id
    exported = client.get(path + "/report.md", headers=headers)
    assert exported.headers["content-type"].startswith("text/markdown")
    assert "attachment" in exported.headers["content-disposition"]
    assert exported.text == render_markdown(saved)
    for text in ("内容由 AI 生成，仅供训练参考", "真实回答", "原始发现", "列举反例", "80.0"):
        assert text in exported.text
    other = register_and_login(client, "other_account")
    for suffix in ("/report", "/report.md", "/messages"):
        assert client.get(path + suffix, headers=other).status_code == 403
        assert client.get(path + suffix).status_code == 401
    assert client.post(path + "/retry/report", headers=other).status_code == 403


def test_invalid_model_output_and_retry(session_data, db, client, monkeypatch):
    headers, path, row, mid = session_data
    calls = fake(monkeypatch, "非 JSON", "仍不是 JSON", draft(mid))
    assert client.post(path + "/finish", headers=headers).status_code == 200
    db.refresh(row)
    assert row.status == "finished" and row.report_status == "failed"
    assert row.total_score is None and row.report is None
    assert row.warnings[-1]["task"] == "report" and "无法解析" in row.warnings[-1]["message"]
    assert client.get(path + "/report.md", headers=headers).status_code == 422
    assert client.post(path + "/retry/report", headers=headers).status_code == 202
    db.rollback()
    db.refresh(row)
    assert row.report_status == "done" and row.token_usage == {"input": 35, "output": 21}
    assert client.get(path + "/messages", headers=headers).json()[-1]["content"] == "真实回答"
    assert len(calls) == 2


def test_no_answer_partial_report_does_not_call_model(session_data, db, client, monkeypatch):
    headers, path, row, mid = session_data
    db.delete(db.get(Message, mid))
    db.commit()
    calls = fake(monkeypatch)
    client.post(path + "/finish", headers=headers)
    db.refresh(row)
    assert not calls and row.report_status == "partial" and row.total_score is None
    result = client.get(path + "/report", headers=headers).json()
    assert result["dimensions"] == [] and result["total_score"] is None
    assert "未评分" in client.get(path + "/report.md", headers=headers).text


def test_concurrent_claim(session_data, db, monkeypatch):
    _, _, row, mid = session_data
    row.status = "finished"
    db.commit()
    calls = fake(monkeypatch, draft(mid))
    entered, resume = Event(), Event()
    generate = report.generate_report

    def wait(*args):
        entered.set()
        assert resume.wait(5)
        return generate(*args)

    monkeypatch.setattr(report, "generate_report", wait)
    worker = Thread(target=report.run_report, args=(row.id,))
    worker.start()
    try:
        assert entered.wait(5)
        report.run_report(row.id)
    finally:
        resume.set()
        worker.join(5)
    db.refresh(row)
    assert len(calls) == 1 and row.report_status == "done"
