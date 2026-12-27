"""面试读侧视图（P1/P2）：从现有三张表派生失败原因、进度与概览统计。

这些结果只用于接口展示，不落库、不改变任务状态机：
  * latest_task_failure：当前仍为 failed 的任务里，取最近一条失败提示；重试成功后
    任务状态离开 failed，该字段自然清空，同时成功收尾会清理对应的失败 warning；
  * build_progress：由 D5 提问方向的 state 派生各阶段计数和当前方向；
  * build_overview：按本人面试记录与作答聚合，均分与变化只在有评分样本时给出。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from pydantic import ValidationError

from app.models.orm import Interview
from app.models.schemas import (
    InterviewOverview,
    InterviewProgress,
    QuestionDirection,
    StageProgress,
    TaskFailure,
)

TASK_ORDER: tuple[str, ...] = ("parse", "analysis", "research", "init", "report")
TASK_FALLBACK_MESSAGES: dict[str, str] = {
    "parse": "简历解析失败，请重试解析任务",
    "analysis": "项目分析失败，请重试项目分析任务",
    "research": "联网核验失败，可重试后继续",
    "init": "面试官初始化失败，请重试初始化任务",
    "report": "评估报告生成失败，请重试生成报告",
}
_ONE_DECIMAL = Decimal("0.1")


def interview_duration(started_at: datetime | None, ended_at: datetime | None) -> int | None:
    """面试时长（秒）；缺少任一时间戳或时间倒挂时返回 None。"""
    if started_at is None or ended_at is None:
        return None
    return max(0, int((ended_at - started_at).total_seconds()))


def latest_task_failure(interview: Interview) -> TaskFailure | None:
    """当前失败任务中最近的一条失败说明；无失败任务时返回 None。

    新记录由 ``add_warning(failure=True)`` 写入 kind=failure 与 occurred_at；
    旧记录没有 kind 时，按“任务当前仍为 failed”兼容识别。只要任务状态离开
    failed（例如重试成功或仍在重试中），本函数就不会再返回它。
    """
    failed_tasks = [
        task for task in TASK_ORDER
        if getattr(interview, f"{task}_status", None) == "failed"
    ]
    if not failed_tasks:
        return None

    # 新记录优先：只挑 failure=True 写入的失败项，避免后续普通提示覆盖失败原因；
    # 旧记录没有 kind 字段时再退回按 failed 任务匹配任意 warning。
    entries = [entry for entry in (interview.warnings or []) if isinstance(entry, dict)]
    for allowed_kinds in (("failure",), (None,)):
        found: TaskFailure | None = None
        for entry in entries:
            task = entry.get("task")
            if task not in failed_tasks or entry.get("kind") not in allowed_kinds:
                continue
            message = str(entry.get("message") or "").strip() or TASK_FALLBACK_MESSAGES.get(
                str(task), "任务执行失败，请重试"
            )
            raw_time = entry.get("occurred_at")
            occurred_at = None
            if isinstance(raw_time, str):
                try:
                    occurred_at = datetime.fromisoformat(raw_time)
                except ValueError:
                    occurred_at = None
            code = entry.get("code")
            found = TaskFailure(
                task=str(task),
                code=code if isinstance(code, int) and not isinstance(code, bool) else None,
                message=message,
                occurred_at=occurred_at,
            )
        if found is not None:
            return found

    # 失败任务尚无 warning（旧数据或任务刚被标记失败）时的保底说明。
    task = failed_tasks[-1]
    return TaskFailure(
        task=task,
        code=None,
        message=TASK_FALLBACK_MESSAGES.get(task, "任务执行失败，请重试"),
        occurred_at=None,
    )


def build_progress(directions: list[dict] | None) -> InterviewProgress | None:
    """由 D5 提问方向派生五阶段计数；尚未生成方向时返回 None。"""
    if not directions:
        return None

    buckets: dict[int, dict[str, int]] = {
        stage: {"pending": 0, "active": 0, "done": 0} for stage in range(1, 6)
    }
    active_direction_id: str | None = None
    valid_count = 0

    for raw in directions:
        try:
            direction = (
                raw if isinstance(raw, QuestionDirection) else QuestionDirection.model_validate(raw)
            )
        except ValidationError:
            continue
        valid_count += 1
        buckets[direction.stage][direction.state] += 1
        if direction.state == "active" and active_direction_id is None:
            active_direction_id = direction.id

    if valid_count == 0:
        return None

    return InterviewProgress(
        active_direction_id=active_direction_id,
        stages=[
            StageProgress(stage=stage, **buckets[stage])
            for stage in range(1, 6)
        ],
    )


def _average(scores: list[float | Decimal]) -> Decimal | None:
    if not scores:
        return None
    values = [Decimal(str(score)) for score in scores]
    return sum(values, Decimal("0")) / Decimal(len(values))


def _round_one(value: Decimal | None) -> float | None:
    if value is None:
        return None
    rounded = float(value.quantize(_ONE_DECIMAL, rounding=ROUND_HALF_UP))
    return 0.0 if rounded == 0 else rounded


def build_overview(
    interviews: list[Interview],
    answer_counts: dict[int, int],
    *,
    now: datetime | None = None,
    window_days: int = 30,
) -> InterviewOverview:
    """聚合本人面试概览（纯计算，不访问数据库）。

    统计口径：
      * completed_count：status=finished 的场次；
      * average_score：全部已评分（total_score 非空）的已结束面试均分；
      * recent_*：以 ended_at（缺失时回落 created_at）落在最近 window_days 天内；
      * previous_*：再往前一个等长窗口内，用来计算 recent_score_change；
      * 均分/变化保留 1 位小数，任一侧没有评分样本时变化值为 None，不补零。
    """
    current = now or datetime.now()
    recent_start = current - timedelta(days=window_days)
    previous_start = recent_start - timedelta(days=window_days)

    finished = [item for item in interviews if item.status == "finished"]
    scored = [item for item in finished if item.total_score is not None]

    recent: list[Interview] = []
    previous: list[Interview] = []
    for item in finished:
        ended = item.ended_at or item.created_at
        if ended is None:
            continue
        if ended >= recent_start:
            recent.append(item)
        elif ended >= previous_start:
            previous.append(item)

    recent_scored = [item for item in recent if item.total_score is not None]
    previous_scored = [item for item in previous if item.total_score is not None]

    average_exact = _average([item.total_score for item in scored])
    recent_exact = _average([item.total_score for item in recent_scored])
    previous_exact = _average([item.total_score for item in previous_scored])
    change_exact = (
        recent_exact - previous_exact
        if recent_exact is not None and previous_exact is not None
        else None
    )

    total_answers = sum(max(0, int(answer_counts.get(item.id, 0))) for item in interviews)
    total_duration = sum(
        interview_duration(item.started_at, item.ended_at) or 0 for item in finished
    )

    return InterviewOverview(
        total_count=len(interviews),
        completed_count=len(finished),
        scored_count=len(scored),
        average_score=_round_one(average_exact),
        recent_count=len(recent),
        recent_scored_count=len(recent_scored),
        recent_average_score=_round_one(recent_exact),
        previous_scored_count=len(previous_scored),
        previous_average_score=_round_one(previous_exact),
        recent_score_change=_round_one(change_exact),
        total_answers=total_answers,
        total_duration_s=total_duration,
        window_days=window_days,
    )
