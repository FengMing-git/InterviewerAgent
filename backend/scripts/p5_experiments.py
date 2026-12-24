"""P5 技术方案对照实验（隔离 MySQL 数据库 + 临时上传目录，不触碰业务数据）。

复现：
    uv run python backend/scripts/p5_experiments.py

覆盖：
  1. 免费额度竞争：无锁先查后改 vs GET_LOCK+行锁（实际代码 reserve）
  2. 10 活动会话上限竞争：无锁先查后改 vs 单行 FOR UPDATE 锁 vs GET_LOCK（实际代码 reserve）
  3. 空位释放后多排队者竞争：无锁 vs GET_LOCK
  4. 停止生成：无失效令牌（旧任务照常写回） vs generation_id 失效 + 本地等待中止
  5. 限流算法：固定窗口 vs 滑动窗口 vs 令牌桶（合成时间序列）
  6. 清理调度：仅启动时执行 vs 生命周期后台定时执行
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Barrier, Event, Thread

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from dotenv import dotenv_values  # noqa: E402
from sqlalchemy import create_engine, func, select, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

EXP_DB = "intervieweragent_p5_experiment"
_env = dotenv_values(BACKEND / ".env")
_base_url = make_url(_env.get("DATABASE_URL") or "")
if _base_url.get_backend_name() != "mysql":
    raise SystemExit("本实验需要 MySQL DATABASE_URL")
_server_url = _base_url.set(database="")
_exp_url = _base_url.set(database=EXP_DB)
os.environ["DATABASE_URL"] = _exp_url.render_as_string(hide_password=False)

from app.config import MAX_ACTIVE_SESSIONS  # noqa: E402
from app.core import db as db_module  # noqa: E402
from app.core.errors import AppError  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.models.orm import Base, Interview, Message, User  # noqa: E402
from app.models.schemas import QuestionDirection  # noqa: E402
from app.services.interview_engine import reserve  # noqa: E402
from app.services.quota import start_serialization_lock  # noqa: E402
from app.services import cleanup  # noqa: E402

engine = db_module.engine
SessionLocal = db_module.SessionLocal


def reset_data() -> None:
    with SessionLocal() as db:
        db.query(Message).delete()
        db.query(Interview).delete()
        db.query(User).delete()
        db.commit()


def add_user(username: str, quota_used: int = 0, quota_date=None) -> int:
    from datetime import date

    with SessionLocal() as db:
        user = User(username=username, password_hash=hash_password("password123"),
                    quota_used=quota_used, quota_date=quota_date or date.today())
        db.add(user)
        db.commit()
        return user.id


def add_interview(user_id: int, status: str = "ready") -> int:
    with SessionLocal() as db:
        iv = Interview(
            user_id=user_id, status=status, init_status="done",
            persona={"opening": "欢迎", "name": "面试官", "style": "严谨", "position": "后端"},
            project_reports=[{"repo": {"url": "https://github.com/o/r"},
                              "findings": [{"id": "F-001", "text": "项目使用缓存",
                                            "source_url": "https://github.com/o/r"}]}],
            directions=[QuestionDirection(id=f"Q-{s:03d}", stage=s, topic="缓存",
                                          evidence_ids=["F-001"]).model_dump() for s in (1, 2, 3, 5)],
        )
        db.add(iv)
        db.commit()
        return iv.id


def run_concurrent(fn, items):
    barrier = Barrier(len(items))

    def wrapped(item):
        barrier.wait(timeout=10)
        started = time.perf_counter()
        try:
            value = fn(item)
            return {"value": value, "elapsed_ms": round((time.perf_counter() - started) * 1000, 1)}
        except Exception as exc:  # noqa: BLE001
            return {"error": type(exc).__name__, "code": getattr(exc, "code", None),
                    "elapsed_ms": round((time.perf_counter() - started) * 1000, 1)}

    with ThreadPoolExecutor(max_workers=len(items)) as pool:
        return list(pool.map(wrapped, items))


def counts() -> dict[str, int]:
    with SessionLocal() as db:
        running = db.scalar(select(func.count()).select_from(Interview).where(Interview.status == "running")) or 0
        queued = db.scalar(select(func.count()).select_from(Interview).where(Interview.status == "queued")) or 0
        used = db.scalar(select(func.sum(User.quota_used))) or 0
        return {"running": int(running), "queued": int(queued), "quota_used_sum": int(used)}


def actual_start(iid: int) -> str:
    with SessionLocal() as db:
        result = reserve(db, iid, "start")
        return type(result).__name__


def naive_start(iid: int, active_limit: int | None = None, quota_limit: int | None = None) -> str:
    """无锁先查后改基线（带小延迟放大竞争窗口）。"""
    with SessionLocal() as db:
        db.rollback()
        iv = db.get(Interview, iid)
        user = db.get(User, iv.user_id)
        if quota_limit is not None and (user.quota_used or 0) >= quota_limit:
            raise AppError(42902, "quota", status=429)
        if active_limit is not None:
            running = db.scalar(select(func.count()).select_from(Interview).where(
                Interview.status == "running")) or 0
            if running >= active_limit:
                iv.status = "queued"
                db.commit()
                return "Queued"
        time.sleep(0.02)
        if quota_limit is not None:
            user.quota_used = int(user.quota_used or 0) + 1
        iv.status = "running"
        if quota_limit is not None:
            iv.uses_free_quota = True
        db.commit()
        return "Round"


def singleton_lock_table() -> None:
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS p5_exp_lock (id INT PRIMARY KEY, name VARCHAR(32) NOT NULL)"))
        conn.execute(text("INSERT IGNORE INTO p5_exp_lock (id, name) VALUES (1, 'start')"))


def singleton_lock_start(iid: int) -> str:
    with SessionLocal() as db:
        db.rollback()
        db.execute(text("SELECT id FROM p5_exp_lock WHERE id = 1 FOR UPDATE")).scalar_one()
        result = reserve(db, iid, "start")
        db.commit()
        return type(result).__name__


def experiment_quota() -> dict:
    results = {}
    attempts = 10
    # naive
    reset_data()
    uid = add_user("expq0", quota_used=3)
    ids = [add_interview(uid) for _ in range(attempts)]
    out = run_concurrent(lambda iid: naive_start(iid, quota_limit=4), ids)
    results["naive_check_then_update"] = {
        "success_running": sum(1 for r in out if r.get("value") == "Round"),
        "errors": sum(1 for r in out if "error" in r),
        "final": counts(),
        "max_elapsed_ms": max(r["elapsed_ms"] for r in out),
    }
    # actual code (GET_LOCK + row lock + reserve)
    reset_data()
    uid = add_user("expq1", quota_used=3)
    ids = [add_interview(uid) for _ in range(attempts)]
    out = run_concurrent(actual_start, ids)
    results["get_lock_and_row_lock"] = {
        "success_running": sum(1 for r in out if r.get("value") == "Round"),
        "quota_errors_42902": sum(1 for r in out if r.get("code") == 42902),
        "errors": sum(1 for r in out if "error" in r),
        "final": counts(),
        "max_elapsed_ms": max(r["elapsed_ms"] for r in out),
    }
    return results


def experiment_active_limit() -> dict:
    results = {}
    attempts = 10
    # naive
    reset_data()
    for i in range(9):
        uid = add_user(f"expan{i}")
        add_interview(uid, status="running")
    racers = []
    for i in range(attempts):
        uid = add_user(f"expar{i}")
        racers.append(add_interview(uid))
    out = run_concurrent(lambda iid: naive_start(iid, active_limit=MAX_ACTIVE_SESSIONS), racers)
    results["naive_check_then_update"] = {
        "running_responses": sum(1 for r in out if r.get("value") == "Round"),
        "queued_responses": sum(1 for r in out if r.get("value") == "Queued"),
        "final": counts(),
        "max_elapsed_ms": max(r["elapsed_ms"] for r in out),
    }
    # singleton row FOR UPDATE alternative
    singleton_lock_table()
    reset_data()
    for i in range(9):
        uid = add_user(f"expsan{i}")
        add_interview(uid, status="running")
    racers = []
    for i in range(attempts):
        uid = add_user(f"expsar{i}")
        racers.append(add_interview(uid))
    out = run_concurrent(singleton_lock_start, racers)
    results["singleton_row_for_update"] = {
        "running_responses": sum(1 for r in out if r.get("value") == "Round"),
        "queued_responses": sum(1 for r in out if r.get("value") == "QueueResult"),
        "errors": sum(1 for r in out if "error" in r),
        "final": counts(),
        "max_elapsed_ms": max(r["elapsed_ms"] for r in out),
    }
    # chosen GET_LOCK via actual reserve
    reset_data()
    for i in range(9):
        uid = add_user(f"expan2_{i}")
        add_interview(uid, status="running")
    racers = []
    for i in range(attempts):
        uid = add_user(f"expar2_{i}")
        racers.append(add_interview(uid))
    out = run_concurrent(actual_start, racers)
    results["get_lock_chosen"] = {
        "running_responses": sum(1 for r in out if r.get("value") == "Round"),
        "queued_responses": sum(1 for r in out if r.get("value") == "QueueResult"),
        "errors": sum(1 for r in out if "error" in r),
        "final": counts(),
        "max_elapsed_ms": max(r["elapsed_ms"] for r in out),
    }
    return results


def experiment_queued_retry() -> dict:
    results = {}
    attempts = 4
    for key, fn in (("naive_check_then_update", naive_start), ("get_lock_chosen", actual_start)):
        reset_data()
        for i in range(10):
            uid = add_user(f"exprun_{key}_{i}")
            add_interview(uid, status="running")
        queued_users = []
        queued_ids = []
        for i in range(attempts):
            uid = add_user(f"expque_{key}_{i}")
            queued_users.append(uid)
            queued_ids.append(add_interview(uid, status="queued"))
        # 释放一个空位
        with SessionLocal() as db:
            row = db.scalar(select(Interview).where(Interview.status == "running"))
            row.status = "finished"
            db.commit()
        if key == "naive_check_then_update":
            out = run_concurrent(lambda iid: fn(iid, active_limit=MAX_ACTIVE_SESSIONS, quota_limit=4), queued_ids)
        else:
            out = run_concurrent(fn, queued_ids)
        results[key] = {
            "running_responses": sum(1 for r in out if r.get("value") in ("Round", "QueueResult") and counts()["running"] >= 1),
            "success_value_round": sum(1 for r in out if r.get("value") == "Round"),
            "queued_value": sum(1 for r in out if r.get("value") == "QueueResult"),
            "errors": sum(1 for r in out if "error" in r),
            "final": counts(),
            "max_elapsed_ms": max(r["elapsed_ms"] for r in out),
        }
        # 清理计数修正（上面 running_responses 表达式无意义，保留明确字段）
        results[key].pop("running_responses", None)
    return results


def experiment_rate_limit() -> dict:
    """合成时间序列：每分钟 10 次限额，在窗口边界附近突发 20 次请求。"""
    times = [59.9 + i * 0.01 for i in range(20)]  # 59.9 .. 60.09

    # 固定窗口：floor(t/60) 分桶
    buckets: dict[int, int] = {}
    fixed_allowed = 0
    for t in times:
        b = int(t // 60)
        if buckets.get(b, 0) < 10:
            buckets[b] = buckets.get(b, 0) + 1
            fixed_allowed += 1

    # 滑动窗口日志
    window: list[float] = []
    sliding_allowed = 0
    for t in times:
        window = [x for x in window if x > t - 60]
        if len(window) < 10:
            window.append(t)
            sliding_allowed += 1

    # 令牌桶：capacity=10, refill=10/60 per second，初始满桶
    tokens = 10.0
    last = times[0]
    bucket_allowed = 0
    for t in times:
        tokens = min(10.0, tokens + (t - last) * (10 / 60))
        last = t
        if tokens >= 1.0:
            tokens -= 1.0
            bucket_allowed += 1

    return {
        "pattern": "20 requests around 60s boundary, limit 10/60s",
        "fixed_window_allowed": fixed_allowed,
        "sliding_window_allowed": sliding_allowed,
        "token_bucket_initial_full_allowed": bucket_allowed,
        "note": "sliding window 在任意 60s 窗口严格不超过 10；固定窗口边界可双倍突发",
    }


def experiment_cleanup_scheduling() -> dict:
    """模拟服务长期运行期间新过期的简历：仅启动时执行 vs 定时执行。"""
    reset_data()
    now = datetime(2026, 1, 1, 12, 0, 0)
    with tempfile.TemporaryDirectory() as tmp:
        upload_dir = Path(tmp)
        file_path = upload_dir / "future-expire.txt"
        file_path.write_text("synthetic")
        uid = add_user("expclean")
        with SessionLocal() as db:
            iv = Interview(user_id=uid, status="finished", created_at=now - timedelta(days=20),
                           resume_path="uploads/future-expire.txt")
            db.add(iv)
            db.commit()
            iid = iv.id
        start_stats = cleanup.cleanup_expired_resumes(now=now, upload_dir=upload_dir)
        after_startup_exists = file_path.exists()
        # 不重启，时间推进 11 天后由定时任务再次执行
        later = now + timedelta(days=11)
        periodic_stats = cleanup.cleanup_expired_resumes(now=later, upload_dir=upload_dir)
        after_periodic_exists = file_path.exists()
        return {
            "startup_only_after_future_expiry_file_exists": after_startup_exists,
            "startup_run_cleared": start_stats["cleared_records"],
            "periodic_run_cleared": periodic_stats["cleared_records"],
            "periodic_after_future_expiry_file_exists": after_periodic_exists,
        }


def experiment_stop_generation() -> dict:
    """用真实 SQLAlchemy/Thread 时序对比：无失效令牌（旧结果写回） vs generation_id 失效。"""
    from langchain_core.messages import AIMessage
    from app.services import interview_engine
    from app.services.tasks import task_session

    reset_data()
    uid = add_user("expstop", quota_used=0)
    iid = add_interview(uid, status="running")
    # 先放一条面试官提问，模拟第二轮回答（阶段 1 方向已激活）
    with SessionLocal() as db:
        iv = db.get(Interview, iid)
        dirs = [dict(d) for d in iv.directions or []]
        for d in dirs:
            if d.get("stage") == 1:
                d["state"] = "active"
        iv.directions = dirs
        db.add(Message(interview_id=iid, seq=1, role="interviewer", stage=1,
                       direction_id="Q-001", content="请自我介绍"))
        db.commit()
    from app.models.schemas import AnswerRequest

    entered, release = Event(), Event()

    class SlowModel:
        def invoke(self, _messages):
            entered.set()
            release.wait(10)
            return AIMessage(content=json.dumps(
                {"text": "旧任务的问题？", "evidence_ids": ["F-001"]}, ensure_ascii=False))

    old_get_llm = interview_engine.get_llm
    call_no = {"n": 0}

    def fake_get_llm(_user, purpose):
        call_no["n"] += 1
        if call_no["n"] == 1:
            return SlowModel()
        from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
        return GenericFakeChatModel(messages=iter([AIMessage(content=json.dumps(
            {"text": "新任务的问题？", "evidence_ids": ["F-001"]}, ensure_ascii=False))]))

    interview_engine.get_llm = fake_get_llm
    try:
        # 1) 无停止控制基线：客户端不读取 SSE（模拟断线/取消读取），后台任务仍提交写回
        with SessionLocal() as db:
            turn = interview_engine.reserve(db, iid, "next", AnswerRequest(
                content="我的回答", client_msg_id="m-old"))
        baseline_msgs: list[str] = []

        def run_round_thread():
            interview_engine.run_round(turn, lambda *_a: None)
            with SessionLocal() as db:
                baseline_msgs.extend(m.content for m in db.scalars(
                    select(Message).where(Message.interview_id == iid, Message.role == "interviewer")))

        th = Thread(target=run_round_thread)
        th.start()
        assert entered.wait(5)
        # 模拟客户端断开：不改变 DB generation，等待后台自动完成
        release.set()
        th.join(5)
        baseline_writeback = len(baseline_msgs) >= 2

        # 2) 方案：停止接口递增 generation + 本地等待中止 + 立即重试
        reset_data()
        uid = add_user("expstop2", quota_used=0)
        iid = add_interview(uid, status="running")
        with SessionLocal() as db:
            iv = db.get(Interview, iid)
            dirs = [dict(d) for d in iv.directions or []]
            for d in dirs:
                if d.get("stage") == 1:
                    d["state"] = "active"
            iv.directions = dirs
            db.add(Message(interview_id=iid, seq=1, role="interviewer", stage=1,
                           direction_id="Q-001", content="请自我介绍"))
            db.commit()
        entered2, release2 = Event(), Event()

        class SlowModel2:
            def invoke(self, _messages):
                entered2.set()
                release2.wait(10)
                return AIMessage(content=json.dumps(
                    {"text": "旧任务的问题？", "evidence_ids": ["F-001"]}, ensure_ascii=False))

        call_no["n"] = 0

        def fake_get_llm2(_user, purpose):
            call_no["n"] += 1
            if call_no["n"] == 1:
                return SlowModel2()
            from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
            return GenericFakeChatModel(messages=iter([AIMessage(content=json.dumps(
                {"text": "新任务的问题？", "evidence_ids": ["F-001"]}, ensure_ascii=False))]))

        interview_engine.get_llm = fake_get_llm2
        with SessionLocal() as db:
            turn2 = interview_engine.reserve(db, iid, "next", AnswerRequest(
                content="我的回答", client_msg_id="m-new"))
        outcome: dict = {}
        old_done = Event()

        def run_cancelled():
            try:
                message, status = interview_engine.run_round(turn2, lambda *_a: None)
                outcome["messages"] = [message.content]
            except interview_engine.GenerationCancelled:
                outcome["cancelled"] = True
            except Exception as exc:  # noqa: BLE001
                outcome["error"] = type(exc).__name__
            finally:
                old_done.set()

        th2 = Thread(target=run_cancelled)
        th2.start()
        assert entered2.wait(5)

        # 模拟停止接口（与 api.stop_generation 相同的 DB 操作）
        stop_started = time.perf_counter()
        with task_session() as db:
            row = interview_engine.lock_interview(db, iid)
            row.generation_id = int(row.generation_id or 0) + 1
            row.generating = False
            db.commit()
            row_id, gen = row.id, row.generation_id
        stop_ms = (time.perf_counter() - stop_started) * 1000
        assert old_done.wait(3), "本地等待未在取消后快速结束"
        local_abort_ms = (time.perf_counter() - stop_started) * 1000

        # 立即重试新回答（复用同一幂等键）
        with SessionLocal() as db:
            turn3 = interview_engine.reserve(db, iid, "next", AnswerRequest(
                content="我的回答", client_msg_id="m-new"))
        try:
            new_message, new_status = interview_engine.run_round(turn3, lambda *_a: None)
            retry_ok = True
            new_content = new_message.content
        except Exception as exc:  # noqa: BLE001
            retry_ok = False
            new_content = type(exc).__name__

        upstream_finished_before_release = not release2.is_set() and entered2.is_set()
        release2.set()
        with SessionLocal() as db:
            final_messages = [m.content for m in db.scalars(
                select(Message).where(Message.interview_id == iid).order_by(Message.seq))]
            final_generating = db.get(Interview, iid).generating
        stale_writeback = any("旧任务" in c for c in final_messages)
        return {
            "baseline_client_disconnect_only_unique_interviewer_after_round": len(baseline_msgs) - 1,
            "baseline_stale_writeback": baseline_writeback,
            "chosen_old_task_outcome": outcome,
            "stop_db_update_ms": round(stop_ms, 2),
            "local_wait_abort_ms": round(local_abort_ms, 2),
            "stale_writeback_after_stop": stale_writeback,
            "generating_after_stop_and_retry": final_generating,
            "immediate_retry_ok": retry_ok,
            "immediate_retry_content": new_content,
            "final_message_count": len(final_messages),
            "upstream_request_still_blocked_at_stop_return": upstream_finished_before_release,
            "upstream_physically_terminated": False,
            "note": "同步 SDK 无法撤回已发上游请求；停止后本地等待中止、业务结果丢弃，供应商侧仍可能计费",
        }
    finally:
        interview_engine.get_llm = old_get_llm


def main() -> None:
    if not EXP_DB.endswith("_experiment"):
        raise SystemExit("拒绝在非实验库运行")
    server_engine = create_engine(_server_url)
    with server_engine.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {EXP_DB}"))
        conn.execute(text(f"CREATE DATABASE {EXP_DB} CHARACTER SET utf8mb4"))
        conn.commit()
    server_engine.dispose()
    Base.metadata.create_all(engine)
    try:
        results = {
            "quota_race": experiment_quota(),
            "active_limit_race": experiment_active_limit(),
            "queued_retry_race": experiment_queued_retry(),
            "stop_generation": experiment_stop_generation(),
            "rate_limit_algorithms": experiment_rate_limit(),
            "cleanup_scheduling": experiment_cleanup_scheduling(),
        }
        print(json.dumps(results, ensure_ascii=False, indent=2))
    finally:
        engine.dispose()
        server_engine = create_engine(_server_url)
        with server_engine.connect() as conn:
            conn.execute(text(f"DROP DATABASE IF EXISTS {EXP_DB}"))
            conn.commit()
        server_engine.dispose()


if __name__ == "__main__":
    main()
