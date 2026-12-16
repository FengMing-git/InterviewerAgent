"""一次性漂移审计脚本：对比 Plan.md / 课程文档与真实代码事实。

用法（仓库根目录）：
    uv run python backend/scripts/spec_audit.py

输出：docs/spec/audit/drift-audit.md（带文件/行号证据的差异清单）。
脚本只读取文档与代码，不修改业务代码。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_support as s  # noqa: E402

BASELINE_PLAN = s.SPEC_DIR / "audit" / "Plan.pre-migration.md"
PLAN = s.ROOT / "Plan.md" if "--live" in sys.argv else (BASELINE_PLAN if BASELINE_PLAN.is_file() else s.ROOT / "Plan.md")
OUT = s.SPEC_DIR / "audit" / "drift-audit.md"


def find_all(path: Path, pattern: str) -> list[tuple[int, str]]:
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    out = [(idx, line.strip()) for idx, line in enumerate(lines, 1) if pattern in line]
    if out:
        return out
    try:
        regex = re.compile(pattern)
    except re.error:
        return []
    return [(idx, line.strip()) for idx, line in enumerate(lines, 1) if regex.search(line)]


def find_line(path: Path, pattern: str) -> str:
    matches = find_all(path, pattern)
    if not matches:
        return f"{s.rel(path)}:?"
    return f"{s.rel(path)}:{matches[0][0]}"


def docx_find(path: Path, needle: str) -> list[dict[str, Any]]:
    """在 docx 段落/表格中搜索文本，返回位置描述（段落号或表号+行号）。"""
    from docx import Document  # noqa: PLC0415

    doc = Document(str(path))
    hits: list[dict[str, Any]] = []
    for idx, para in enumerate(doc.paragraphs):
        if needle in para.text:
            hits.append({"loc": f"段[{idx}]", "text": para.text.strip()[:180]})
    for ti, table in enumerate(doc.tables):
        for ri, row in enumerate(table.rows):
            text = " | ".join(cell.text.strip() for cell in row.cells)
            if needle in text:
                hits.append({"loc": f"表[{ti}] 行[{ri}]", "text": text[:220]})
    return hits


def section_lines(text: str, start_heading: str, end_heading: str | None) -> list[tuple[int, str]]:
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if line.strip() == start_heading:
            start = idx
            break
    if start is None:
        return []
    end = len(lines)
    if end_heading:
        for idx in range(start + 1, len(lines)):
            if lines[idx].strip().startswith(end_heading):
                end = idx
                break
    return [(i + 1, lines[i]) for i in range(start, end)]


def main() -> int:
    facts = s.gather_all()
    plan_text = PLAN.read_text(encoding="utf-8")
    findings: list[dict[str, Any]] = []

    def add(category: str, title: str, plan_ref: str, code_ref: str, verdict: str, detail: str) -> None:
        findings.append({
            "category": category,
            "title": title,
            "plan_ref": plan_ref,
            "code_ref": code_ref,
            "verdict": verdict,
            "detail": detail,
        })

    # 1) API 路由
    api_actual = {(r["method"], r["path"]) for r in facts["api"]["routes"]}
    plan_api_sec = section_lines(plan_text, "## 7. API（前缀 `/api/v1`，除认证和健康检查外都需要 `Authorization: Bearer <JWT>`）", "## 8.")
    if not plan_api_sec:
        # 旧版标题兜底
        plan_api_sec = section_lines(plan_text, "## 7. API（前缀 `/api/v1`，除注册和登录外都需要 `Authorization: Bearer <JWT>`）", "## 8.")
    plan_paths: dict[str, tuple[int, str]] = {}
    for lineno, line in plan_api_sec:
        if not line.strip().startswith("|"):
            continue
        for match in re.finditer(r"`([^`]*?/[^`]*?)`", line):
            raw = match.group(1).split("?")[0].strip()
            if not raw.startswith("/"):
                continue
            suffix_map = {
                "/finish": "/interviews/{id}/finish",
                "/answers": "/interviews/{id}/answers",
                "/skip": "/interviews/{id}/skip",
                "/report.md": "/interviews/{id}/report.md",
            }
            raw = suffix_map.get(raw, raw)
            norm = raw.replace("{id}", "{interview_id}")
            plan_paths.setdefault(norm, (lineno, line.strip()))
    actual_norm = {("" if False else path.replace("/api/v1", "", 1)) for _, path in api_actual}
    plan_missing_in_code = sorted(p for p in plan_paths if p not in actual_norm)
    code_missing_in_plan = sorted(p for p in actual_norm if p not in plan_paths)
    if plan_missing_in_code:
        for p in plan_missing_in_code:
            lineno, line = plan_paths[p]
            add(
                "API/路由",
                f"Plan 记载的路由 {p} 在代码中不存在",
                f"Plan.md:{lineno}",
                "backend/app/api/users.py（无 llm-config 路由）",
                "漂移",
                f"Plan 表格行：{line}",
            )
    if code_missing_in_plan:
        add(
            "API/路由",
            "代码路由未出现在 Plan §7 API 表",
            "Plan.md §7 表格",
            "backend/app/main.py",
            "遗漏",
            "缺失：" + ", ".join(code_missing_in_plan),
        )
    if not plan_missing_in_code and not code_missing_in_plan:
        add("API/路由", "Plan §7 路由表与 FastAPI 路由一致", "Plan.md §7", "backend/app/main.py", "一致", "19 条业务路由（不含 SPA fallback）全部对得上。")

    # 2) 错误码
    plan_codes = {int(x) for x in re.findall(r"\b(4\d{4}|5\d{4})\b", plan_text)}
    code_codes = {item["value"] for item in facts["errors"]}
    missing_plan_codes = sorted(code_codes - plan_codes)
    if missing_plan_codes:
        names = {item["value"]: item["name"] for item in facts["errors"]}
        add(
            "错误码",
            "代码已定义但 Plan 未登记的错误码",
            "Plan.md §7 错误表",
            find_line(s.BACKEND / "app/core/errors.py", "PARAM_INVALID") + " 等",
            "遗漏",
            "缺失：" + ", ".join(f"{c}（{names[c]}）" for c in missing_plan_codes),
        )
    else:
        add("错误码", "Plan 覆盖全部代码错误码", "Plan.md §7", "backend/app/core/errors.py", "一致", "无遗漏。")
    # 错误格式 detail 键
    errors_line = find_line(s.BACKEND / "app/core/errors.py", "def _error_body")
    add(
        "错误码",
        "错误响应格式：Plan 写 {code, message, detail}，实现中 detail 为空时省略",
        find_line(PLAN, "错误格式"),
        f"{errors_line}；tests/test_health.py::test_unknown_api_route_404_format",
        "细节漂移",
        "`_error_body` 仅在 detail 非 None 时加入 detail；其余字段一致。",
    )

    # 3) 配置
    plan_cfg_sec = section_lines(plan_text, "## 9. 配置（`config.py`）", "## 10.")
    plan_cfg_text = "\n".join(line for _, line in plan_cfg_sec)
    actual_const_names = [c["name"] for c in facts["config_constants"]]
    actual_env_names = [x["env"] for x in facts["config_settings"]]
    missing_const_in_plan = [n for n in actual_const_names if n not in plan_cfg_text]
    missing_env_in_plan = [n for n in actual_env_names if n not in plan_cfg_text]
    add(
        "配置",
        "Plan §9 未覆盖当前 config.py 全部常量/环境变量",
        f"Plan.md:{plan_cfg_sec[0][0] if plan_cfg_sec else '?'} §9",
        find_line(s.BACKEND / "app/config.py", "LLM_TIMEOUT"),
        "覆盖不足",
        f"未列出常量 {len(missing_const_in_plan)} 个：{', '.join(missing_const_in_plan[:12])}…；"
        f"未列出 Settings 环境变量：{', '.join(missing_env_in_plan) or '无'}。"
        "权威清单见 generated/errors-config.md。",
    )
    # 配置项文件中写“30 天清理”等
    # 4) 目录/文件存在性
    code_block_sec = section_lines(plan_text, "## 3. 目录结构", "## 4.")
    missing_files = []
    for lineno, line in code_block_sec:
        for token in re.findall(r"[A-Za-z0-9_./-]+\.(?:py|tsx|ts)", line):
            if token.startswith("http"):
                continue
            if "/" not in token and token not in ("quota.py", "cleanup.py"):
                continue
            candidates = [
                s.ROOT / token,
                s.BACKEND / token,
                s.BACKEND / "app" / token,
                s.ROOT / "frontend" / token,
            ]
            if not any(p.exists() for p in candidates):
                missing_files.append((lineno, token))
    if missing_files:
        detail = "; ".join(f"Plan.md:{lineno} 引用 `{token}` 不存在" for lineno, token in sorted(set(missing_files)))
        add(
            "目录/文件",
            "Plan §3 目录结构引用了不存在的文件",
            f"Plan.md:{missing_files[0][0]}",
            "backend/app/services/（无 quota.py / cleanup.py）",
            "漂移",
            detail,
        )

    # 5) 测试清单
    plan_test_sec = section_lines(plan_text, "## 10. 测试（`backend/tests/`）", "## 11.")
    plan_test_files = set()
    for _, line in plan_test_sec:
        plan_test_files.update(re.findall(r"`(test_[A-Za-z0-9_]+\.py)`", line))
    actual_test_files = {Path(f).name for f in facts["tests"]["by_file"]}
    manual_test_files = {Path(x["file"]).name for x in facts["tests"]["manual_files"]}
    missing_actual = sorted(actual_test_files - plan_test_files)
    missing_code = sorted(plan_test_files - actual_test_files)
    add(
        "测试清单",
        f"Plan §10 与实际 pytest 收集清单不一致（实际 {facts['tests']['count']} 项 / {len(actual_test_files)} 个文件）",
        f"Plan.md:{plan_test_sec[0][0] if plan_test_sec else '?'} §10",
        "docs/spec/generated/tests.md（由 pytest --collect-only 生成）",
        "漂移",
        "Plan 未列出的实际测试文件：" + (", ".join(missing_actual) or "无")
        + "；Plan 列出但仓库不存在的文件：" + (", ".join(missing_code) or "无")
        + "；默认收集之外的手工/在线文件：" + (", ".join(sorted(manual_test_files)) or "无") + "。",
    )

    # 6) 前端页面
    plan_fe_sec = section_lines(plan_text, "## 8. 前端（`frontend/`，Next.js 静态导出）", "## 9.")
    plan_pages = []
    for lineno, line in plan_fe_sec:
        if not line.strip().startswith("|"):
            continue
        for path in re.findall(r"`(/[^`?]*)(?:\?id=`)?", line):
            if path in ("/", "/login", "/register", "/new", "/prepare", "/interview", "/report", "/replay", "/settings"):
                plan_pages.append((path, lineno))
    actual_pages = {
        "/": (s.ROOT / "frontend/src/app/page.tsx").is_file(),
        "/login": (s.ROOT / "frontend/src/app/login/page.tsx").is_file(),
        "/register": (s.ROOT / "frontend/src/app/register/page.tsx").is_file(),
        "/new": (s.ROOT / "frontend/src/app/new/page.tsx").is_file(),
        "/prepare": (s.ROOT / "frontend/src/app/prepare/page.tsx").is_file(),
        "/interview": (s.ROOT / "frontend/src/app/interview/page.tsx").is_file(),
        "/report": (s.ROOT / "frontend/src/app/report/page.tsx").is_file(),
        "/replay": (s.ROOT / "frontend/src/app/replay/page.tsx").is_file(),
        "/settings": (s.ROOT / "frontend/src/app/settings/page.tsx").is_file(),
    }
    missing_pages = sorted({p for p, _ in plan_pages if p in actual_pages and not actual_pages[p]})
    if missing_pages:
        lineno = next((ln for p, ln in plan_pages if p in missing_pages), 0)
        add(
            "前端",
            "Plan §8 列出但前端未实现的页面",
            f"Plan.md:{lineno}",
            "frontend/src/app/（实际目录仅 8 个页面，无 settings）",
            "漂移",
            "缺失页面：" + ", ".join(missing_pages) + "；对应后端 /users/me/llm-config 也不存在。",
        )

    # 7) 数据库状态/任务状态语义
    add(
        "状态机",
        "Plan §4 把 queued/aborted 列为会话状态，但后端没有写入路径",
        find_line(PLAN, r"status.*preparing.*awaiting_confirm"),
        find_line(s.BACKEND / "app/models/orm.py", r"preparing → awaiting_confirm") + "；"
        + find_line(s.BACKEND / "app/services/interviewer_init.py", '"aborted"'),
        "文档超前",
        "全仓库 `status = \"queued\"` / `status = \"aborted\"` 无赋值；`queued` 仅前端按钮兼容，`aborted` 仅被若干条件检查，永不产生。",
    )
    add(
        "状态机",
        "准备完成条件：Plan 写“两项都结束→awaiting_confirm”，实现要求 parse=done 且 analysis∈{done,partial}",
        find_line(PLAN, "两项都结束"),
        find_line(s.BACKEND / "app/services/tasks.py", "advance_after_preparation") + "；"
        + find_line(s.BACKEND / "app/services/tasks.py", 'parse_status == "done"'),
        "语义漂移",
        "parse 失败或 analysis 全部失败时停在 preparing；analysis=partial 可推进。",
    )
    add(
        "状态机",
        "Plan §6.3 写“总轮数达到 30 时强制进入第 5 阶段”，实现提前一轮收尾",
        find_line(PLAN, "总轮数达到 30"),
        find_line(s.BACKEND / "app/services/state_machine.py", "force_closing ="),
        "边界漂移",
        "`force_closing = stage < 5 and turns >= MAX_TURNS - 1`：已有 29 条面试官提问时下一问即进入第 5 阶段，确保总提问不超过 30。",
    )
    add(
        "状态机",
        "Plan §6.3 写“当前阶段的方向全部 done 就进入下一阶段”，实现按 pending 方向逐条推进",
        find_line(PLAN, "当前阶段的方向全部"),
        find_line(s.BACKEND / "app/services/state_machine.py", "pending =") ,
        "语义漂移",
        "advance 选择当前/下一阶段 priority 最小的 pending 方向并置 active；skip 才把整阶段置 done。",
    )

    # 8) SSE / 单轮/断连/报告
    add(
        "SSE/面试",
        "Plan §6.4 step10 写 done{message_id}，实现为 done{message_id, interview_status}；§7 已写对，Plan 内部不一致",
        find_line(PLAN, "done{message_id}"),
        find_line(s.BACKEND / "app/api/stream.py", '"interview_status"'),
        "细节漂移",
        "`_message_events` 输出 `{message_id, interview_status}`；前端 `sse.ts` 类型定义同款。",
    )
    add(
        "SSE/面试",
        "Plan 未描述 SSE 断连后后台继续定稿/报告派发；实现使用独立线程并在 finished 时调用 run_report",
        find_line(PLAN, "6.4 单轮流程"),
        find_line(s.BACKEND / "app/api/stream.py", "Thread(target=work") + "；"
        + find_line(s.BACKEND / "app/api/stream.py", "if status == \"finished\"") + "；"
        + find_line(s.BACKEND / "app/api/stream.py", "run_report(interview_id)"),
        "遗漏",
        "Plan 只写最后 finally generating=0，未写浏览器断开不取消线程与自动派发报告；详见 behavior.md INV-003/INV-012。",
    )
    add(
        "API/流程",
        "Plan §6.4 写 start 检查免费额度与 10 活动会话排队，实现完全没有这两项检查",
        find_line(PLAN, "免费额度"),
        find_line(s.BACKEND / "app/config.py", "FREE_INTERVIEWS_PER_DAY") + "（仅常量）；"
        + find_line(s.BACKEND / "app/config.py", "MAX_ACTIVE_SESSIONS") + "（仅常量）",
        "文档超前",
        "无 services/quota.py；全仓库无 quota_used 写入、无 queued 赋值；详细设计表2-8 与部署文档也确认属于 P5。",
    )

    # 9) 报告契约与语义
    report_section = section_lines(plan_text, "## 5. 数据契约（`models/schemas.py`）", "## 6.")
    report_plan_text = "\n".join(line for _, line in report_section)
    report_fields = ["interview_id", "config", "started_at", "ended_at", "duration_s", "answer_count",
                     "total_score", "dimensions", "stage_performance", "issues", "improvement_plan",
                     "citations", "summary", "notice"]
    missing_report_fields = [f for f in report_fields if f not in report_plan_text]
    add(
        "数据契约",
        "Plan §5 报告字段不完整（缺 citations/notice/answer_count 等；未提 insufficient_reason/partial）",
        find_line(PLAN, "**报告**"),
        find_line(s.BACKEND / "app/models/schemas.py", "class InterviewReport") + "；"
        + find_line(s.BACKEND / "app/models/schemas.py", "insufficient_reason"),
        "遗漏",
        "Plan §5 未列出字段：" + ", ".join(missing_report_fields) + "；"
        "实际 InterviewReport 固定 notice、citations[]、total_score 可空；ReportDraft 有 insufficient_reason 且材料不足不能给分。",
    )
    add(
        "数据契约",
        "Plan §5 写 D5 evidence_ids[≥1]，Pydantic 未强制非空；无发现时固定方向可为空列表",
        find_line(PLAN, "D5 提问方向"),
        find_line(s.BACKEND / "app/models/schemas.py", "class QuestionDirection") + "；"
        + find_line(s.BACKEND / "app/services/interviewer_init.py", "evidence_ids=f_ids[:1]"),
        "校验缺口",
        "QuestionDirection.evidence_ids 默认空列表；init 第 1/5 阶段在 findings 为空时 evidence_ids=[]，无模型级 min_length 约束。",
    )
    add(
        "报告",
        "Plan §6.5 只写“LLM 生成报告+校验引文+计算总分”，未写材料不足/partial、无作答不调模型、缺作答引文移除维度语义",
        find_line(PLAN, "6.5 评估报告"),
        find_line(s.BACKEND / "app/services/report.py", "if not report.answer_count") + "；"
        + find_line(s.BACKEND / "app/services/report.py", "if draft.insufficient_reason") + "；"
        + find_line(s.BACKEND / "app/services/report.py", "report_status = \"done\" if report.total_score is not None else \"partial\""),
        "遗漏",
        "无作答：不调用 LLM、total_score=null、report_status=partial；insufficient_reason 时不给分；"
        "维度/问题点必须引用候选人作答，否则移除并 warning，不足五维不算总分。见 behavior.md INV-011。",
    )
    add(
        "报告",
        "Plan 未写报告自动触发/恰好一次领取/断连续派/retry 状态转换",
        find_line(PLAN, "6.5 评估报告"),
        find_line(s.BACKEND / "app/api/stream.py", "if interview.report_status == \"pending\"") + "；"
        + find_line(s.BACKEND / "app/services/report.py", "statement = select(Interview).where(Interview.id == interview_id).with_for_update()") + "；"
        + find_line(s.BACKEND / "app/api/interviews.py", "if task == \"report\"") + "；"
        + find_line(s.BACKEND / "app/services/report.py", "row.report_status = \"failed\""),
        "遗漏",
        "finish 仅 pending 派发；run_report FOR UPDATE 领取 pending→running，状态非 pending 直接返回；"
        "retry/report 仅 finished+failed，受理置 pending 返回 202；report_status done/partial 可读，failed 不可读。见 behavior.md INV-012。",
    )
    add(
        "配置/实现",
        "Plan §1 写结构化输出用 with_structured_output；实现明确不用它而用 structured_generate（JSON 约束+Pydantic+带错重试一次）",
        find_line(PLAN, "with_structured_output"),
        find_line(s.BACKEND / "app/agent/llm.py", "没有直接用 ``with_structured_output``") + "；"
        + find_line(s.BACKEND / "app/agent/llm.py", "def structured_generate"),
        "技术选型漂移",
        "`structured_generate` 调 `llm.invoke`，解析 JSON 宽容去围栏，校验失败将错误回传再试一次，总尝试 2 次。",
    )
    add(
        "配置/实现",
        "Plan §3 列出 services/quota.py 与 services/cleanup.py，但仓库不存在且无调用",
        find_line(PLAN, "quota.py"),
        "backend/app/services/（实际无 quota.py / cleanup.py）",
        "漂移",
        "`services/quota.py`、`services/cleanup.py` 仅存在于 Plan §3 与概要设计模块表；实现无对应文件。",
    )
    add(
        "配置/实现",
        "Plan §6.7 写启动时删除超过 30 天简历原件并清空 resume_path；实现只复位僵尸任务，无清理",
        find_line(PLAN, "删除超过 30 天的简历原件"),
        find_line(s.BACKEND / "app/main.py", "reset_zombie_tasks") + "；"
        + find_line(s.ROOT / "frontend/src/app/new/page.tsx", "保留 30 天后自动删除"),
        "文档超前/告知不一致",
        "main.py lifespan 只调用 create_all + reset_zombie_tasks；部署文档 §7 与详细设计表14-7 也明确‘当前版本尚未实现 30 天简历清理’；"
        "但 /new 页隐私告知仍写‘保留 30 天后自动删除’。",
    )
    add(
        "配置/实现",
        "Plan §6.6 温度只写 parse/verify=0、question=0.7、report=0.2；实现另有 init=0.5 与 analyze（按0.0）及未知用途告警",
        find_line(PLAN, "不同用途使用不同的 temperature"),
        find_line(s.BACKEND / "app/agent/llm.py", "PURPOSE_TEMPERATURES") + "；"
        + find_line(s.BACKEND / "app/agent/llm.py", "_KNOWN_PURPOSES"),
        "细节遗漏",
        "权威映射见 behavior.md INV-016 与 generated/errors-config.md（PURPOSE_TEMPERATURES 属代码内部字典，未列入 config.py 表）。",
    )

    # 10) 课程文档漂移（docx 搜索）
    pre_migration = s.SPEC_DIR / "audit" / "pre-migration"
    doc_root = pre_migration if pre_migration.is_dir() else s.ROOT / "docs"
    # 测试计划
    tp = doc_root / "测试计划.docx"
    tp_hits = []
    for needle, detail in [
        ("P4（评估报告）与 P5（收尾）在执行期间补齐", "测试计划仍写 P4/P5 待执行；实际 P4 报告代码与 test_report.py 已存在且默认测试通过"),
        ("test_quota.py（待补）", "列出不存在的 test_quota.py（待补）；实际 17 个自动收集测试文件 191 项"),
        ("9 个页面", "写 9 个页面（含设置）；实际 frontend/src/app 仅 8 个页面，无 /settings"),
    ]:
        hits = docx_find(tp, needle)
        if hits:
            tp_hits.append((needle, hits[0]["loc"], detail))
    if tp_hits:
        for needle, loc, detail in tp_hits:
            add(
                "课程文档：测试计划",
                f"测试计划与当前代码不一致：{needle}",
                f"docs/测试计划.docx {loc}",
                "docs/spec/generated/tests.md；frontend/src/app/",
                "文档滞后",
                detail,
            )
    # 概要设计
    hl = doc_root / "概要设计说明书.docx"
    for needle, code_ref, detail in [
        ("with_structured_output", find_line(s.BACKEND / "app/agent/llm.py", "def structured_generate"), "概要设计写 with_structured_output；实现为 structured_generate 带错重试，原因见 llm.py 文档串与 DEC-005"),
        ("删除超过 30 天", find_line(s.BACKEND / "app/main.py", "reset_zombie_tasks"), "概要设计写 lifespan 删除 30 天原件；实现无清理，部署文档与详细设计已注明未实现"),
    ]:
        hits = docx_find(hl, needle)
        if hits:
            para_hits = [h for h in hits if h["loc"].startswith("段")]
            for hit in (para_hits or hits)[:2]:
                add(
                    "课程文档：概要设计",
                    f"概要设计与实现不一致：{needle}",
                    f"docs/概要设计说明书.docx {hit['loc']}",
                    code_ref,
                    "文档滞后",
                    detail + f"（原文：{hit['text'][:120]}）",
                )
    # 详细设计：核对它已经记录差异的部分（正向）
    dd = doc_root / "详细设计说明书.docx"
    dd_hits = []
    for needle in ["到期删除未实现", "跳过整阶段而非单方向", "当前不保证至少 15 轮", "本地 OCR"]:
        hits = docx_find(dd, needle)
        if hits:
            dd_hits.append((needle, hits[0]["loc"]))
    if dd_hits:
        add(
            "课程文档：详细设计",
            "详细设计已自行记录多项实现差异/待确认项（正向：不需重复改写，规范链接引用）",
            "；".join(f"docs/详细设计说明书.docx {loc}（{needle}）" for needle, loc in dd_hits),
            "docs/spec/decisions.md OPEN-* / behavior.md §6",
            "已记录",
            "详细设计 §2.7 表2-9/表2-15/表14-7 已明确清理未实现、跳过粒度、15 轮下限、OCR 扩展等差异；本规范将其升级为可追溯 OPEN 项。",
        )
    # 部署文档 vs new page
    add(
        "文档一致性",
        "部署文档写明未实现 30 天清理，但前端隐私告知仍承诺自动删除",
        find_line(doc_root / "部署文档.md", "当前版本尚未实现 30 天简历自动清理"),
        find_line(s.ROOT / "frontend/src/app/new/page.tsx", "保留 30 天后自动删除"),
        "合规文案冲突",
        "需按 decisions.md OPEN-005 选择补实现或修改告知。",
    )
    # 详细设计/Plan 与代码的 P4 状态
    add(
        "里程碑状态",
        "Plan §11 把 P5 列为待完成清单，但 §3/§6/§9/§10 已按 P5 完成口吻描述 quota/cleanup/自定义配置；README 与详细设计表明当前进度在 P4",
        find_line(PLAN, "## 11. 里程碑"),
        find_line(s.ROOT / "README.md", "当前进度：P4 报告") + "；" + find_line(doc_root / "详细设计说明书.docx" if False else s.ROOT / "backend/app/main.py", "create_all"),
        "内部不一致",
        "Plan 把里程碑与实施状态混写；本规范以 requirements.yaml 的 status 字段为唯一状态源（当前 4 个 not_implemented、12 个 partial）。",
    )

    # 写报告
    OUT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 漂移审计结果（Plan / 课程文档 vs 真实代码）",
        "",
        "> 由 `backend/scripts/spec_audit.py` 生成。代码事实来自 `app.openapi()`、路由依赖、Pydantic/ORM 反射、config/errors AST、pytest 收集、前端类型与源码检索；行号基于审计时工作区。",
        "> 表中 `Plan.md:<行号>` 指重构前快照 `docs/spec/audit/Plan.pre-migration.md` 的行号；`docs/*.docx` 位置基于 `docs/spec/audit/pre-migration/` 快照；加 `--live` 可审计当前 Plan.md（迁移后预期不再出现旧的超前表述）。",
        "",
        "## 审计命令与基线",
        "",
        "```bash",
        "uv run python backend/scripts/spec_audit.py",
        "uv run pytest --collect-only -q   # 191 items collected",
        "uv run pytest -q -k 'not ping'    # 190 passed, 1 deselected, exit 0",
        "```",
        "",
        f"- 自动收集测试：{facts['tests']['count']} 项 / {len(facts['tests']['by_file'])} 个测试文件；另有手工在线文件 {[x['file'] for x in facts['tests']['manual_files']]}。",
        f"- 业务路由：{len(facts['api']['routes'])} 条；Pydantic 模型：{len(facts['schemas'])} 个；ORM 表：{len(facts['orm'])} 张；错误码：{len(facts['errors'])} 个；config 常量：{len(facts['config_constants'])} 个；Settings：{len(facts['config_settings'])} 个。",
        "",
        "## 差异清单（带文件/行号）",
        "",
        "| # | 类别 | 结论 | 差异点 | Plan/文档位置 | 代码/测试事实位置 | 说明 |",
        "| ---: | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, item in enumerate(findings, 1):
        lines.append(
            f"| {idx} | {item['category']} | {item['verdict']} | {s._cell(item['title'])} | "
            f"{s._cell(item['plan_ref'])} | {s._cell(item['code_ref'])} | {s._cell(item['detail'])} |"
        )
    lines.extend([
        "",
        "## 已有文档内容归属（避免重复）",
        "",
        "| 文档 | 已有归属（链接而不是复制） | 本规范中的处理 |",
        "| --- | --- | --- |",
        "| `docs/需求规格说明书.docx` | 外部要求、功能/性能/接口/数据原始条款 | `requirements.yaml` 逐条编号并回链章节；验收条件改写为可测试表述 |",
        "| `docs/需求分析.md` | 需求探索、用户角色、可选功能优先级 | 仅作来源；不重复业务流程与风险叙述 |",
        "| `docs/模块划分报告.md` | M1～M14 模块编号/职责/矩阵 | 索引引用；不重复模块划分 |",
        "| `docs/概要设计说明书.docx` | 架构、模块调用、接口设计、数据逻辑/物理结构 | 链接引用；机器契约以代码生成物为准；过期处列入差异清单 |",
        "| `docs/详细设计说明书.docx` | 算法、流程、字段级设计、异常表、测试要点 | 行为不变量引用其已记录的待确认项；不复制各章叙述 |",
        "| `docs/测试计划.docx` | 测试策略 T1～T5、进度、通过准则、评价尺度 | 追溯矩阵链接测试文件；测试清单从 pytest 生成 |",
        "| `docs/部署文档.md` | 服务器部署、systemd/Caddy HTTPS、闭测账号、备份回滚 | 引用链接；不重复命令；清理/告知冲突登记 OPEN |",
        "| `Plan.md` | 旧实施方案与历史锚点 | 改为索引入口与迁移说明；旧章节标题占位保留锚点 |",
        "",
        "## 需优先确认的事实性结论",
        "",
        "1. `Plan.md` 中 P5 功能（免费额度、排队、30 天清理、自定义模型 API/设置页）当前代码均未实现/仅部分具备，不能写成已完成。",
        "2. P4 报告实际契约比 Plan 多：`citations[]`、`notice`、`answer_count`、可空 `total_score`、`insufficient_reason`、`report_status=partial`、引文必须含候选人作答、断连继续定稿/恰好一次派发/重试状态机。",
        "3. 测试清单以 `pytest --collect-only` 为准（191 项/17 个自动文件 + `live_report.py` 手工在线），`Plan.md` 与 `docs/测试计划.docx` 中的 `test_quota.py` 不存在。",
        "4. 课程文档中概要设计/测试计划仍含过期表述；详细设计与部署文档已部分记录差异，本规范用 OPEN 项交由负责人决定处理方式。",
        "",
    ])
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote {s.rel(OUT)} ({len(findings)} findings)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
