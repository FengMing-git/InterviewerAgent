"""P1/P2 读侧增量：失败原因、阶段进度、列表统计 / 概览、消息可选筛选。"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select

from app.models.orm import Interview, Message, User
from app.services.interview_views import (
    TASK_FALLBACK_MESSAGES,
    build_overview,
    build_progress,
    latest_task_failure,
)
from app.services.tasks import add_warning, clear_failure_warnings, task_session
from tests.conftest import register_and_login


def _user(client, db, username: str) -> tuple[User, dict[str, str]]:
    headers = register_and_login(client, username)
    db.expire_all()
    user = db.scalar(select(User).where(User.username == username))
    assert user is not None
    return user, headers


def _interview(db, user: User, **overrides) -> Interview:
    fields = {
        "user_id": user.id,
        "status": "finished",
        "stage": 1,
        "parse_status": "done",
        "analysis_status": "done",
        "research_status": "done",
        "init_status": "done",
        "report_status": "done",
    }
    fields.update(overrides)
    row = Interview(**fields)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def _direction(direction_id: str, stage: int, state: str, topic: str = "方向") -> dict:
    return {
        "id": direction_id,
        "stage": stage,
        "topic": topic,
        "evidence_ids": [],
        "priority": 2,
        "state": state,
        "followups_used": 0,
    }


# --------------------------------------------------------------------------- #
# P1：latest_failure 与失败提示清理
# --------------------------------------------------------------------------- #
def test_detail_latest_failure_prefers_marked_failure_and_clears(client, db):
    user, headers = _user(client, db, "failview")
    occurred = datetime(2026, 12, 26, 10, 0, 0).isoformat(timespec="seconds")
    row = _interview(
        db,
        user,
        status="preparing",
        parse_status="failed",
        analysis_status="failed",
        research_status="pending",
        init_status="pending",
        report_status="pending",
        warnings=[
            {"task": "parse", "code": 50000, "message": "简历解析异常：boom",
             "kind": "failure", "occurred_at": occurred},
            {"task": "analysis", "message": "简历文本抽取失败，未进行项目分析：boom",
             "kind": "failure", "occurred_at": occurred},
            # 普通提示晚于失败提示写入，也不能覆盖失败原因
            {"task": "analysis", "message": "候选仓库收尾异常：minor"},
        ],
    )

    detail = client.get(f"/api/v1/interviews/{row.id}", headers=headers).json()
    assert detail["latest_failure"] == {
        "task": "analysis",
        "code": None,
        "message": "简历文本抽取失败，未进行项目分析：boom",
        "occurred_at": occurred,
    }

    # 只恢复 parse：analysis 仍失败，最新失败原因保持不变
    row = db.get(Interview, row.id)
    row.parse_status = "done"
    db.commit()
    detail = client.get(f"/api/v1/interviews/{row.id}", headers=headers).json()
    assert detail["latest_failure"]["task"] == "analysis"

    # 所有失败任务恢复后，即使旧 warning 仍在，也不再暴露 latest_failure
    row = db.get(Interview, row.id)
    row.analysis_status = "done"
    db.commit()
    detail = client.get(f"/api/v1/interviews/{row.id}", headers=headers).json()
    assert detail["latest_failure"] is None


def test_failure_warning_metadata_and_cleanup(db):
    user = User(username="warnclean", password_hash="x")
    db.add(user)
    db.commit()
    row = _interview(
        db,
        user,
        status="preparing",
        parse_status="failed",
        analysis_status="pending",
        research_status="pending",
        init_status="pending",
        report_status="pending",
        warnings=[{"task": "parse", "message": "旧解析提示"}],
    )

    with task_session() as session:
        add_warning(session, row.id, "parse", "最新失败", 50000, failure=True)
    with task_session() as session:
        add_warning(session, row.id, "parse", "普通提示")

    db.rollback()  # 结束 refresh 打开的旧快照，读取其它会话追加的 warning
    db.expire_all()
    row = db.get(Interview, row.id)
    marked = next(item for item in row.warnings if item["message"] == "最新失败")
    assert marked["kind"] == "failure" and marked["code"] == 50000
    assert datetime.fromisoformat(marked["occurred_at"]) is not None

    failure = latest_task_failure(row)
    assert failure is not None
    assert failure.task == "parse" and failure.code == 50000
    assert failure.message == "最新失败" and failure.occurred_at is not None

    clear_failure_warnings(row.id, "parse")
    db.rollback()  # 结束当前快照，读取其它会话刚提交的清理结果
    db.expire_all()
    row = db.get(Interview, row.id)
    assert [item["message"] for item in row.warnings] == ["旧解析提示", "普通提示"]


def test_latest_failure_legacy_warning_and_fallback():
    legacy = Interview(
        id=1, status="preparing", parse_status="failed", analysis_status="pending",
        research_status="pending", init_status="pending", report_status="pending",
        warnings=[{"task": "parse", "message": "旧解析失败"}],
    )
    failure = latest_task_failure(legacy)
    assert failure is not None
    assert failure.task == "parse" and failure.message == "旧解析失败"
    assert failure.code is None and failure.occurred_at is None

    # 没有任何 warning 的失败任务（旧数据 / 刚失败）仍有保底说明
    no_warning = Interview(
        id=2, status="initializing", parse_status="done", analysis_status="done",
        research_status="failed", init_status="done", report_status="pending",
        warnings=None,
    )
    fallback = latest_task_failure(no_warning)
    assert fallback is not None
    assert fallback.task == "research"
    assert fallback.message == TASK_FALLBACK_MESSAGES["research"]
    assert fallback.occurred_at is None

    ok = Interview(
        id=3, status="ready", parse_status="done", analysis_status="done",
        research_status="done", init_status="done", report_status="pending", warnings=[],
    )
    assert latest_task_failure(ok) is None


# --------------------------------------------------------------------------- #
# P2：progress 派生
# --------------------------------------------------------------------------- #
def test_detail_progress_from_directions(client, db):
    assert build_progress(None) is None
    assert build_progress([]) is None
    assert build_progress([{"bad": "entry"}]) is None

    user, headers = _user(client, db, "progressview")
    directions = [
        _direction("Q-001", 1, "done", "自我介绍"),
        _direction("Q-002", 2, "done", "项目贡献"),
        _direction("Q-003", 3, "active", "并发保护"),
        _direction("Q-004", 5, "pending", "邀请反问"),
    ]
    # 派生函数对坏数据容错，跳过非法方向
    assert build_progress([*directions, {"bad": "entry"}]).active_direction_id == "Q-003"
    row = _interview(
        db, user, status="running", stage=3, report_status="pending", directions=directions,
    )

    detail = client.get(f"/api/v1/interviews/{row.id}", headers=headers).json()
    assert detail["progress"] == {
        "active_direction_id": "Q-003",
        "stages": [
            {"stage": 1, "pending": 0, "active": 0, "done": 1},
            {"stage": 2, "pending": 0, "active": 0, "done": 1},
            {"stage": 3, "pending": 0, "active": 1, "done": 0},
            {"stage": 4, "pending": 0, "active": 0, "done": 0},
            {"stage": 5, "pending": 1, "active": 0, "done": 0},
        ],
    }

    # 未生成方向（如准备阶段）时 progress 为空
    empty = _interview(
        db, user, status="awaiting_confirm", report_status="pending", directions=None,
    )
    detail = client.get(f"/api/v1/interviews/{empty.id}", headers=headers).json()
    assert detail["progress"] is None


# --------------------------------------------------------------------------- #
# P2：列表统计与概览聚合
# --------------------------------------------------------------------------- #
def test_list_summary_stats_and_overview(client, db):
    user, headers = _user(client, db, "metricsview")
    now = datetime.now().replace(microsecond=0)

    def finished_row(days_ago: int, **extra) -> Interview:
        duration_s = extra.pop("duration", 100)
        ended = now - timedelta(days=days_ago)
        fields = {
            "status": "finished",
            "report_status": "done",
            "created_at": ended - timedelta(seconds=duration_s),
            "started_at": ended - timedelta(seconds=duration_s),
            "ended_at": ended,
        }
        fields.update(extra)
        return _interview(db, user, **fields)

    recent_one = finished_row(3, total_score=80.0, duration=1000)
    previous = finished_row(40, total_score=70.0, duration=2000)
    recent_two = finished_row(10, total_score=90.0, duration=1500)
    recent_partial = finished_row(5, total_score=None, report_status="partial", duration=500)
    running = _interview(
        db,
        user,
        status="running",
        stage=2,
        report_status="pending",
        created_at=now - timedelta(days=1),
    )

    db.add_all([
        Message(interview_id=recent_one.id, seq=1, role="candidate", content="回答 1", stage=1),
        Message(interview_id=recent_one.id, seq=2, role="interviewer", content="问题", stage=1),
        Message(interview_id=recent_one.id, seq=3, role="candidate", content="回答 2", stage=1),
        Message(interview_id=recent_two.id, seq=1, role="candidate", content="回答 3", stage=1),
        Message(interview_id=running.id, seq=1, role="candidate", content="进行中回答", stage=1),
    ])
    db.commit()

    overview = client.get("/api/v1/interviews/overview", headers=headers).json()
    assert overview == {
        "total_count": 5,
        "completed_count": 4,
        "scored_count": 3,
        "average_score": 80.0,
        "recent_count": 3,
        "recent_scored_count": 2,
        "recent_average_score": 85.0,
        "previous_scored_count": 1,
        "previous_average_score": 70.0,
        "recent_score_change": 15.0,
        "total_answers": 4,
        "total_duration_s": 5000,
        "window_days": 30,
    }

    listing = client.get("/api/v1/interviews", headers=headers).json()
    by_id = {item["id"]: item for item in listing}
    assert by_id[recent_one.id]["answer_count"] == 2
    assert by_id[recent_one.id]["duration_s"] == 1000
    assert by_id[recent_one.id]["report_status"] == "done"
    assert by_id[running.id]["answer_count"] == 1
    assert by_id[running.id]["duration_s"] is None
    assert by_id[previous.id]["answer_count"] == 0

    # 另一个账号看不到当前用户的数据
    other_headers = register_and_login(client, "metricsother")
    other = client.get("/api/v1/interviews/overview", headers=other_headers).json()
    assert other["total_count"] == 0 and other["completed_count"] == 0
    assert other["average_score"] is None and other["recent_score_change"] is None
    assert other["recent_average_score"] is None and other["total_answers"] == 0

    assert client.get("/api/v1/interviews/overview").status_code == 401


def test_build_overview_windows_and_rounding():
    now = datetime(2026, 12, 26, 12, 0, 0)

    def row(row_id: int, *, score: float | None, ended: datetime | None,
            duration_s: int, status: str = "finished") -> Interview:
        started = ended - timedelta(seconds=duration_s) if ended else None
        return Interview(
            id=row_id, user_id=1, status=status, stage=1, total_score=score,
            started_at=started, ended_at=ended, created_at=started or now - timedelta(days=1),
            report_status="done" if status == "finished" else "pending",
        )

    rows = [
        row(1, score=80.0, ended=now - timedelta(days=1), duration_s=100),
        row(2, score=80.1, ended=now - timedelta(days=2), duration_s=200),
        row(3, score=70.0, ended=now - timedelta(days=40), duration_s=300),
        row(4, score=None, ended=now - timedelta(days=5), duration_s=50),
        row(5, score=None, ended=None, duration_s=0, status="running"),
    ]
    counts = {1: 3, 2: 1, 3: 2}

    result = build_overview(rows, counts, now=now)
    assert result.total_count == 5 and result.completed_count == 4 and result.scored_count == 3
    assert result.average_score == 76.7
    assert result.recent_count == 3 and result.recent_scored_count == 2
    # HALF_UP：80.05 -> 80.1；80.05 - 70.0 = 10.05 -> 10.1（不能二进制浮点或银行家舍入）
    assert result.recent_average_score == 80.1
    assert result.previous_scored_count == 1 and result.previous_average_score == 70.0
    assert result.recent_score_change == 10.1
    assert result.total_answers == 6 and result.total_duration_s == 650
    assert result.window_days == 30

    # 上一窗口没有评分样本：变化值为 None，不补零
    only_recent = build_overview(rows[:2], {1: 1, 2: 1}, now=now)
    assert only_recent.previous_scored_count == 0
    assert only_recent.previous_average_score is None
    assert only_recent.recent_score_change is None

    empty = build_overview([], {}, now=now)
    assert empty.total_count == 0 and empty.average_score is None
    assert empty.recent_score_change is None and empty.total_duration_s == 0


# --------------------------------------------------------------------------- #
# P2：消息按阶段 / 证据筛选（保留 after_seq 与归属校验）
# --------------------------------------------------------------------------- #
def test_messages_optional_filters(client, db):
    user, headers = _user(client, db, "msgfilter")
    row = _interview(db, user, status="running", stage=3, report_status="pending")
    verified = lambda vid: {"id": vid, "status": "verified", "note": "核实说明", "evidence": []}
    db.add_all([
        Message(interview_id=row.id, seq=1, role="interviewer", stage=1, content="q1",
                evidence_ids=["F-001"]),
        Message(interview_id=row.id, seq=2, role="candidate", stage=2, content="a2",
                verify_result=verified("V-002")),
        Message(interview_id=row.id, seq=3, role="interviewer", stage=2, content="q3",
                evidence_ids=["F-002", "C-001"]),
        Message(interview_id=row.id, seq=4, role="candidate", stage=3, content="a4",
                verify_result=verified("V-004")),
        Message(interview_id=row.id, seq=5, role="interviewer", stage=3, content="q5",
                evidence_ids=["V-004", "F-002"]),
    ])
    db.commit()

    path = f"/api/v1/interviews/{row.id}/messages"

    def seqs(query: str = "") -> list[int]:
        response = client.get(path + query, headers=headers)
        assert response.status_code == 200, response.text
        return [item["seq"] for item in response.json()]

    assert seqs() == [1, 2, 3, 4, 5]
    assert seqs("?after_seq=2") == [3, 4, 5]
    assert seqs("?stage=2") == [2, 3]
    assert seqs("?stage=2&after_seq=2") == [3]
    assert seqs("?evidence_id=F-001") == [1]
    assert seqs("?evidence_id=V-002") == [2]
    assert seqs("?evidence_id=V-004") == [4, 5]
    assert seqs("?evidence_id=F-002") == [3, 5]
    assert seqs("?stage=3&evidence_id=V-004") == [4, 5]
    assert seqs("?evidence_id=F-999") == []

    # 参数校验失败沿用统一 40000 / HTTP 400；筛选不绕过归属校验
    for bad in ("?stage=0", "?stage=6", "?after_seq=-1", "?evidence_id=" + "X" * 33):
        response = client.get(path + bad, headers=headers)
        assert response.status_code == 400, bad
        assert response.json()["code"] == 40000
    other_headers = register_and_login(client, "msgfilter2")
    assert client.get(path + "?stage=2", headers=other_headers).status_code == 403
    assert client.get(path + "?stage=2").status_code == 401
