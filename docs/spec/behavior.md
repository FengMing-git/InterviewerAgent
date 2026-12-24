# 行为与状态机不变量

> 手写规范层。描述**当前代码实际保证**的可观察行为和不变量；机器契约（API/字段/错误码/配置/测试清单）见 [generated/](generated/)。
> 每条不变量给出代码事实源与对应测试/验证入口；代码变更导致不变量改变时，必须同步本文件并通过 `spec_check.py`。
> 课程设计文档（[详细设计说明书](../详细设计说明书.docx)）中的算法叙述作为背景说明，冲突时以本文件所列代码事实 + 测试行为为准，并在 [decisions.md](decisions.md) 记录待拍板项。

## 1. 会话与后台任务状态

### INV-001 会话状态迁移（当前实现）

- 状态取值：`preparing`、`awaiting_confirm`、`initializing`、`ready`、`queued`、`running`、`finished`、`aborted`（[orm.py](../../backend/app/models/orm.py) `Interview.status` 注释与 `schemas.py`）。
- `preparing → awaiting_confirm` 仅在 `parse_status=done` 且 `analysis_status∈{done,partial,needs_repos}` 时发生；`needs_repos` 表示简历未提供可分析仓库或候选待用户选择/确认，用户仍可确认画像进入面试（INV-023）；任一任务 `failed` 时停留在 `preparing`，等待 `retry`（[tasks.py](../../backend/app/services/tasks.py) `advance_after_preparation`）。
- `awaiting_confirm → initializing` 由 `PUT /interviews/{id}/profile` 在状态恰为 `awaiting_confirm` 时触发；其他状态返回 `42202`（[interviews.py](../../backend/app/api/interviews.py) `confirm_profile`）。
- `initializing → ready` 在 `init_status=done` 时发生；核验任务不阻塞 `ready`（[interviewer_init.py](../../backend/app/services/interviewer_init.py) `run_init`）。
- `ready/queued → running` 由 `start` 在免费额度与活动会话容量通过后触发（首次开场）；额度不足返回 `42902` 且不改状态；容量已满（10 个 running）时置 `queued` 并返回排队信息，不消耗额度（见 INV-018/INV-019）。
- `running → finished` 由单轮无待问方向或 `POST /finish` 触发；开场失败/停止且尚未落库时 `running → ready` 并返还本次免费额度。
- 已知残留：`aborted` 仍未被后端写入（无整场中止接口，停止生成仅取消当前单轮，不结束整场面试）。
- 验证：`test_interviews_api.py::test_create_full_pipeline_to_awaiting_confirm`、`test_confirm_before_ready_rejected`、`test_retry_parse_recovers_from_failure`、`test_interviewer_init.py::test_run_init_generates_persona_and_directions`、`test_idempotency.py::test_five_stages_and_idempotent_replay`。

### INV-002 五类后台任务状态

- 任务：`parse`、`analysis`、`research`、`init`、`report`，各自独立状态列，映射为 `pending → running → done / partial / failed`；`analysis` 额外允许终态 `needs_repos`（缺少仓库/候选待选择或确认，见 INV-023）。
- `analysis`：至少一份报告且存在仓库失败或软降级记录→`partial`；全部仓库失败→`failed`；否则 `done`；无仓库/仅主页候选/候选超过 3 个→`needs_repos`（[project_analysis.py](../../backend/app/services/project_analysis.py) `run_analysis`）。
- `research`：有条目且正常结束→`done`；有条目但超时/预算/异常→`partial`；零条目→`failed`；条目先落库、追加第 4 阶段方向、最后置终态（[research.py](../../backend/app/services/research.py) `_finalize`）。
- `init`：成功→`done`；异常或模型校验失败→`failed` + warning（不自动生成默认人设/方向）。
- `report`：成功且有有效总分→`done`；材料不足/部分维度无效→`partial`（总分 `null`）；模型/校验异常→`failed`；受理重试时先置 `pending`（[report.py](../../backend/app/services/report.py) `run_report`、[interviews.py](../../backend/app/api/interviews.py) `retry_interview_task`）。
- 启动维护：`running` 且 `updated_at` 超过 `ZOMBIE_TASK_MINUTES=5` 的任务置 `failed` 并追加 warning；所有 `generating` 复位为 `false`；已有 `running/queued` 面试状态保留，重启后按数据库状态继续计数与恢复（[tasks.py](../../backend/app/services/tasks.py) `reset_zombie_tasks`）。
- 简历清理：lifespan 启动执行一次 + 后台守护线程每 `CLEANUP_INTERVAL_SECONDS=6h` 执行，失败只告警不阻断启动（[main.py](../../backend/app/main.py)、[cleanup.py](../../backend/app/services/cleanup.py)）。
- 验证：`test_project_analysis.py::test_run_analysis_one_repo_404_marks_partial`、`test_research_whitelist.py::test_run_research_timeout_keeps_items_partial`、`test_report.py::test_invalid_model_output_and_retry`、`test_report.py::test_no_answer_partial_report_does_not_call_model`。

### INV-023 简历仓库来源与准备阶段并发（REQ-044）

- 上传接口 `POST /interviews` 不再必填 `repo_urls`（仍兼容可选手工提交 1~3 个）；仓库来源改为简历文本。
- 准备阶段第 1 阶段先统一 `extract_text` 抽取简历纯文本（PDF 链接注解 URI 与 DOCX hyperlink relationship 目标补回正文，避免显示文字不是 URL 时丢地址）；之后两个分支并行：A 分支 LLM 解析 D1 画像；B 分支正则抽取 `github.com/<owner>/<repo>` 与 `github.com/<user>`（归一化、去重、过滤保留路径/非 github.com 域名、最多分析 3 个仓库）。LLM 输出的 `projects[].repo_url` 仅在两分支汇合后作为补充候选合并去重，不替代正则结果。
- `run_analysis` 用线程池并发分析多个仓库（`REPO_ANALYSIS_MAX_WORKERS=3`），worker 只读 DB 并做 GitHub/LLM I/O，报告/warnings/token/状态由主线程汇总写入；并发写 `warnings` / `token_usage` 继续通过 `SELECT ... FOR UPDATE` 保证不丢更新（[project_analysis.py](../../backend/app/services/project_analysis.py)、[tasks.py](../../backend/app/services/tasks.py)）。
- 无仓库、仅主页未匹配到可自动绑定的仓库、或候选地址超过 3 个时 `analysis_status=needs_repos`，候选写入 `repo_candidates`；仅主页时调用 `GitHubClient.list_user_repos` 列出公开仓库并按画像项目打分（低于 `HOMEPAGE_MATCH_MIN_SCORE=0.10` 不归属项目）。**主页匹配出的仓库自动绑定**：每个项目取最高分匹配，匹配数 1~3 时直接写回画像项目 `repo_url`、置 `repo_urls` 并触发并发分析，无需用户二次确认；匹配数 >3 或匹配数为 0 时保持 `needs_repos`。
- `needs_repos` 交互为准备页弹窗（可关闭后稍后再说）：用户填写/选择 1~3 个仓库后通过 `PUT /interviews/{id}/repos` 重新触发分析；候选仓库超过 3 个且存在画像项目时，弹窗展示“简历项目 → 匹配仓库”，由用户自己匹配项目，请求体可带 `project_matches[{url, project_id}]`，后端校验后写回画像项目 `repo_url` 并更新候选项目归属。不填仓库也可确认画像进入面试（与 `needs_repos` 不阻塞 `awaiting_confirm` 一致）。
- 验证：`test_resume_parser.py::test_extract_pdf_keeps_link_annotation_target`、`test_extract_docx_keeps_hyperlink_relationship_target`、`test_extract_github_refs_rules`、`test_extract_github_refs_real_resume_samples`、`test_tools.py::test_list_user_repos_normalizes_public_list`、`test_project_analysis.py::test_run_analysis_analyzes_repos_concurrently`、`test_match_profile_to_repos_ranks_and_thresholds`、`test_concurrent_warnings_and_token_usage_no_loss`、`test_interviews_api.py::test_create_extracts_repo_from_resume_text`、`test_create_too_many_repos_needs_selection_and_can_select`、`test_create_no_repo_needs_repos_and_confirm_without_repo`、`test_create_homepage_only_auto_binds_matched_repo`、`test_create_homepage_only_unmatched_stays_needs_repos`、`test_create_homepage_more_than_three_matched_requires_user_matching`、`test_update_repos_validation_and_state_rules`；实验见 [experiments/repo-source-experiments.md](experiments/repo-source-experiments.md)。

## 2. 单轮面试与并发

### INV-003 单轮预约、幂等与互斥

- 候选人消息的幂等键为 `client_msg_id`；同场比较大小写不敏感（[interview_engine.py](../../backend/app/services/interview_engine.py) `reserve`）。
  - 已存在该键且后面已有面试官消息：直接回放已有面试官消息并推送 `stage/token/done`，不调用 LLM、不新增消息。
  - 只存在候选人消息、尚无后续面试官定稿：复用该候选人消息继续生成，不重复写入作答。
- `generating=true` 时新请求（skip/finish/start 或不同键回答）返回 `40901`；置 `generating=true` 与新候选人消息在同一事务提交。
- 生成失败（SSE 已建立）：写 `error` 事件，后台按 `generation_id` 条件尝试 `release()` 复位 `generating`；已提交候选人消息保留，可用原键重试（[stream.py](../../backend/app/api/stream.py) `_stream`）。开场尚未落库失败时恢复 ready 并返还本次免费额度。
- 用户停止生成：`POST /interviews/{id}/stop`（别名 `/stop-generation`、`/cancel`）递增 `generation_id` 并使旧任务结果失效，重置 `generating=false`；旧任务返回/异常时按 generation 校验丢弃结果，不清新任务锁、不推进阶段、不触发报告（INV-022）。
- 定稿在独立后台线程完成；浏览器断开/刷新不取消定稿与数据库写入；本轮导致 `finished` 时，SSE 队列结束之后仍调用 `run_report`（[stream.py](../../backend/app/api/stream.py) `_stream`）。
- 验证：`test_idempotency.py::test_five_stages_and_idempotent_replay`、`test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer`、`test_report.py::test_finish_once_download_and_access`。

### INV-004 阶段推进与轮次边界

- 状态机 `advance(stage, directions, action, difficulty, turns, risk_items)` 是纯函数，不修改输入方向对象（[state_machine.py](../../backend/app/services/state_machine.py)）。
- `start` 保证阶段 1/2/3/5 至少有一个方向（缺失时按固定主题补建）；阶段 1 固定“自我介绍”，阶段 5 固定“邀请反问”。
- 追问仅在 `action=followup`、`stage∈{2,3,4}`、当前有 `active` 方向且 `followups_used < MAX_FOLLOWUPS[difficulty]` 时发生；难度 1/2/3 对应上限 0/1/2。`followup` 不满足条件时按正常推进处理（当前 active 标记 done 并进入下一方向）。
- `skip`：当前阶段所有方向置 `done`，再选择后续阶段待问方向；不是只跳过一个方向。
- 强制收尾：`stage < 5` 且已发提问数 `turns >= MAX_TURNS - 1`（29）时，`force_closing=true`，阶段 `<5` 的方向全部完成，下一问选择阶段 5 的待问方向。
- 第 4 阶段动态构造：若 `stage` 推进到 4 且不存在阶段 4 方向，则从 `risk_items` 中取 `status∈{contradicted,suspicious}` 的条目，按 `DIRECTIONS_STAGE4_MAX=4` 生成方向，`evidence_ids=[C-id]`，topic 为 claim（截断 200 字）；无风险条目则跳过第 4 阶段。
- 无待问方向时返回 `stage=5, active=None`，调用方将会话置 `finished`。
- 验证：`test_state_machine.py::test_followup_limits`、`test_skip_entire_stage_and_build_challenge`、`test_challenge_without_claim_uses_generic_topic`、`test_round_limit_reserves_last_question_for_closing`。

### INV-005 问题校验、修正与证据引用

- 证据 ID 命名空间：`C-001..`（D3 核验条目）、`F-001..`（D2 findings）、`V-xxx`（面试中回答核实，数字取作答消息 `seq`）；三者只在**本场**内按类型回查（[report.py](../../backend/app/services/report.py) `_evidence`、[schemas.py](../../backend/app/models/schemas.py)）。
- 单轮可用证据：当前方向 `evidence_ids` 对应的 F/C 条目文本；若本轮回答核实得到 V 项，额外加入该 V 项来源文本（[interview_engine.py](../../backend/app/services/interview_engine.py) `_evidence`、`run_round`）。
- 规则校验 `hallucination.check`（[hallucination.py](../../backend/app/services/hallucination.py)）：
  - 问题非空且长度 1～`QUESTION_MAX_CHARS=300`；
  - 不含 Markdown 标记（标题/链接/代码围栏/列表/引用/表格/HTML 标签等；`_` 不按强调定界符处理）；
  - 不涉及性别、地域、婚育词表；
  - `require_evidence=true` 时 `evidence_ids` 非空且全部属于本轮可用证据；
  - 提取出的仓库细节标识（路径、带点包/文件名、函数/类名、CamelCase/snake_case 命名）必须出现在所引证据文本中；`_TECH_TERMS` 中的通用技术词豁免。
- 修正流程：首检失败→推送 `status` “正在调整问题……”→让 LLM 返回 `Correction` 一次（仅在有候选人回答时允许 `supplement` 用一个 `github_read_file` 补证，V 编号引用本轮作答 seq）；复检失败/异常→用 `hallucination.fallback` 生成备选问题，`corrected=fallback`；首检即失败且无可用证据时直接通用模板（`evidence_ids=[]`）。定稿持久化 `content`、`original_content`、`corrected`、`evidence_ids`、`response_ms`（[interview_engine.py](../../backend/app/services/interview_engine.py) `_question`、`_persist`）。
- 第 1/5 阶段固定模板；阶段 1 会尝试拼入人设 `opening`，仅当拼接文本通过 `check` 时使用。`corrected` 取值 `none / fixed / fallback`。
- 验证：`test_hallucination.py::test_invalid_questions`、`test_generic_terms_and_punctuation_boundaries`、`test_grounded_question_and_fallback`、`test_stage4_fallback_quotes_the_claim`、`test_idempotency.py::test_five_stages_and_idempotent_replay`。

### INV-006 SSE 传输协议

- 手写帧格式：`event: <name>\ndata: <payload>\n\n`；dict/list 以 `ensure_ascii=False` JSON 序列化（[sse.py](../../backend/app/core/sse.py)）。
- 事件集合：`stage {stage, name}`、`status {text}`、`token {text}`、`done {message_id, interview_status}`、`error {code, message}`。
- 成功或回放统一发送：`stage`（消息 stage 名称）→ 按 12 字符切片的多条 `token` → `done`；`token` 是对已定稿 `content` 的切片，不是模型实时流（[stream.py](../../backend/app/api/stream.py) `_message_events`）。
- 排队时发送 `status`（含排队位置文案）与 `done {message_id: 0, interview_status: "queued"}`；停止生成被旧任务感知时发送 `status`“已停止本轮生成”与 `done {message_id: 0, interview_status: 当前状态}`。`message_id=0` 仅用于无新定稿消息的控制结果。
- 队列 10 秒无事件输出 `: keep-alive\n\n` 注释；响应头 `text/event-stream`、`Cache-Control: no-cache`、`X-Accel-Buffering: no`。
- 前端 `postStream` 解析事件；缺少 `done` 视为连接中断并触发同步；`error` 事件转为带 code 的异常（[sse.ts](../../frontend/src/lib/sse.ts)）。
- 验证：`test_idempotency.py::test_five_stages_and_idempotent_replay`、`test_idempotency.py::test_answer_verification_is_saved_with_question`；手动验证见详细设计表3-9。

## 3. 核验与初始化

### INV-007 面试前核验白名单、隐私与预算

- 来源白名单：本次运行所有工具返回内容中提取到的 URL 并归一化（去空白/尾部标点/尾斜杠），加上种子 URL（绑定仓库 + D2 findings.source_url）；`save_verification_item` 的每个 `evidence.url` 不在集合内则拒绝写入并向 LLM 返回错误（[research.py](../../backend/app/services/research.py) `ResearchContext`）。
- 隐私：`web_search` 查询词命中候选人姓名（长度 ≥2）、邮箱或手机号即拒绝；工具返回内容截断到 8000 字符（[research.py](../../backend/app/services/research.py) `check_query`、`_to_json`）。
- 预算：`github_*`/`web_search`/`web_fetch` 计入 `RESEARCH_MAX_TOOL_CALLS=12`；`save_verification_item` 不计入；预算耗尽后再给最多 4 步收尾窗口然后中止。
- 超时：Agent 在守护线程中运行，等待 `RESEARCH_TIMEOUT=120 s`；超时后 `ctx.stop()` 停止接收新条目与新调用，已保存条目保留并置 `partial`。
- 数量/内容：最多 `VERIFICATION_ITEMS_MAX=20` 条；`verified/contradicted/suspicious` 必须附证据，`unverifiable` 可不附但需 note；`status`/`risk_level` 由 Pydantic Literal 校验。
- 白名单校验前先做 Pydantic 校验；条目编号入库前统一重排 `C-001..`（[research.py](../../backend/app/services/research.py) `_persist_items`）。
- 验证：`test_research_whitelist.py::test_save_rejects_url_outside_whitelist`、`test_save_accepts_tool_returned_url`、`test_seed_urls_from_repos_and_findings`、`test_items_capped_at_max`、`test_invalid_status_rejected`、`test_verified_requires_evidence_unverifiable_does_not`、`test_query_with_candidate_name_blocked`、`test_query_with_phone_or_email_blocked`、`test_retrieval_budget_exhausted`。

### INV-008 回答核实

- 触发：单轮决策 `Decision{action, need_verify, verify_targets}`；仅 `need_verify=true` 时执行（[answer_verify.py](../../backend/app/services/answer_verify.py)）。
- 工具白名单：`github_get_repo`、`github_read_file`、`web_search`；仓库读取只能访问本场 `repo_urls` 解析出的 `(owner, repo)`；路径拒绝空段、`.`/`..`、反斜杠/控制字符；`web_search` 查询做隐私过滤。
- 限额：`ANSWER_VERIFY_MAX_TOOL_CALLS=3`、整体 `ANSWER_VERIFY_TIMEOUT=10 s`（线程取结果超时后丢弃）；每次 `web_search` 最多 3 条结果；GitHub 文件片段截断 3000 字符。
- 结论：模型返回 `Conclusion{status, note, source_indices}`；只有输入 sources 中有效下标的来源被引用；无来源/无引用/超时 → 记 `unverifiable`，不阻断面试。
- 编号：`V-{作答消息 seq:03d}`；结果存入候选人消息的 `verify_result`（与定稿同一事务），可在本轮问题中作为证据引用。
- 验证：`test_answer_verify.py::test_verification_keeps_only_retrieved_evidence`、`test_verification_timeout_and_no_more_calls`、`test_lookup_scope_privacy_and_budget`、`test_idempotency.py::test_answer_verification_is_saved_with_question`。

### INV-009 初始化与第 4 阶段方向幂等追加

- `run_init` 生成 D4 + 第 1/2/3/5 阶段方向；第 2/3 阶段证据只接受 F 集合；每阶段上限 `DIRECTIONS_STAGE2_MAX=4` / `DIRECTIONS_STAGE3_MAX=3`；无方向且存在 findings 时用第一条 finding 生成兜底方向；保留既有第 4 阶段方向并重排 `Q-001..`（[interviewer_init.py](../../backend/app/services/interviewer_init.py) `_assemble`）。
- `maybe_append_stage4` 前置条件：`init_status=done`、`stage<5`、已有方向且不存在阶段 4 方向、存在 `contradicted/suspicious` 条目；在进程锁 + 行锁内复查，保证单进程只追加一次；LLM 失败/无有效输出时按条目模板兜底，最多 4 条；新编号接在现有 Q 编号之后。
- 验证：`test_interviewer_init.py::test_run_init_generates_persona_and_directions`、`test_run_init_fallback_directions_when_llm_gives_none`、`test_run_init_retry_preserves_stage4`、`test_append_stage4_only_risk_items`、`test_append_stage4_idempotent`、`test_append_stage4_skips_without_risk_items`、`test_append_stage4_waits_for_init_and_items`、`test_append_stage4_llm_failure_falls_back_to_template`。

## 4. 评估报告

### INV-010 报告草稿校验与确定性总分

- `ReportDraft`（[schemas.py](../../backend/app/models/schemas.py)）：
  - `insufficient_reason` 非空时 `dimensions` 必须为空；否则 `dimensions` 的 `key` 集合必须恰好等于 `SCORE_LABELS` 五个键（不允许多、缺、重复）。
  - 五个维度 `score` 为 `StrictInt` 0～100（拒绝 bool/float/字符串）；`comment`、`problem`、`action`、`summary` 非空；`stage` 1～5；`priority` 1～3。
- 总分 `calculate_total_score`（[report.py](../../backend/app/services/report.py)）：
  - 权重从 `SCORE_WEIGHTS` 以 `Decimal(str(w))` 读取，必须键齐、非负、合计为 1，否则 `ValueError`。
  - 分数必须五键齐且是裸 `int` 0～100；加权求和后 `quantize(Decimal("0.1"), ROUND_HALF_UP)`。
- 验证：`test_report.py::test_half_up_and_weight_validation`、`test_strict_scores`、`test_duplicate_or_missing_dimension`。

### INV-011 引文回查、材料不足与 partial

- 无候选人作答：`generate_report` 不调用 LLM，直接返回 `answer_count=0`、`total_score=null`、`summary` 为材料不足说明；`run_report` 将 `report_status=partial`（[report.py](../../backend/app/services/report.py) `generate_report`、`run_report`）。
- 模型返回 `insufficient_reason`：`summary="材料不足，未评分。" + 原因`，不评分，`total_score=null`，`report_status=partial`。
- 引文回查（[report.py](../../backend/app/services/report.py) `_assemble`）：
  - `message_ids`/`evidence_ids` 去重后只保留本场消息 ID 与本场 F/C/V 证据 ID；越界项丢弃并追加 warning。
  - 每个维度、每个 issue 必须至少引用一条**候选人作答消息**；否则该项被移除（说明性 warning）；维度不足 5 个时不算总分，`summary` 改为材料不足说明。
  - 阶段评语只保留存在候选人作答的阶段，缺失阶段用“本阶段暂无单独评语。”补位；无作答阶段评语被丢弃并 warning。
  - `improvement_plan` 仅在存在维度或问题时按 `priority` 升序保留。
  - `citations`：按消息顺序输出被引用的消息原文（来自库内 `content`，不采用模型改写），再按证据字典顺序输出被引用的 F/C/V 证据；每条含来源。
- 报告状态写入：`report is not None` → 保存 `report` JSON、`total_score`、`report_status = "done" if total_score is not None else "partial"`；否则 `report_status=failed`；warning 追加 `{task:"report", message:...}`；token 使用量累加。
- 验证：`test_report.py::test_citation_lookup_is_scoped_by_interview_and_kind`、`test_missing_answer_reference_does_not_count_as_score`、`test_no_answer_partial_report_does_not_call_model`、在线 `backend/tests/live_report.py`（不进默认收集）。

### INV-012 报告恰好一次领取与重试转换

- 触发入口：`POST /interviews/{id}/finish` 仅当 `status∈{running,finished}` 且 `generating=false`；`running→finished` 时写 `ended_at` 并把全部方向置 `done`；仅当 `report_status=pending` 时 `background_tasks.add_task(run_report, id)`；重复 finish 不改结束时间、不重复派发（[stream.py](../../backend/app/api/stream.py) `finish`）。
- 单轮自然收尾：`_stream` 在线程结束推送完 SSE 后，若 `status=="finished"` 调用 `run_report`。
- 领取：`SELECT ... FOR UPDATE` 锁行；仅 `status=finished` 且 `report_status=pending` 时置 `running` 并提交；否则直接返回，不调用模型（[report.py](../../backend/app/services/report.py) `run_report`）。
- 写回：再次锁行，仅当 `report_status=="running"` 时写结果；若期间被其他流程改变则不覆盖。
- 重试：`POST /interviews/{id}/retry/report` 仅允许 `task="report"`、`status=finished`、`report_status=failed`；先锁行，非上述条件返回 `42202`；受理时置 `report_status=pending` 并提交，后台执行 `run_report`，返回 202。
- 读取门槛：`GET /report` 与 `/report.md` 要求 `status=finished` 且 `report_status∈{"done","partial"}` 且存在 report；否则 `42202`（[reports.py](../../backend/app/api/reports.py)）。
- 验证：`test_report.py::test_finish_once_download_and_access`、`test_concurrent_claim`、`test_invalid_model_output_and_retry`、`test_interviews_api.py` 中 retry 规则。

### INV-013 Markdown 导出安全

- `render_markdown` 只读已保存的 `InterviewReport`，不重新调用模型或外部来源（[report_markdown.py](../../backend/app/services/report_markdown.py)）。
- 所有来自模型/用户/网页的文本先 `html.escape`，再转义 Markdown 特殊字符（`\`、反引号、`*`、`_`、`{}`、`[]`、`#`、`!`、`|`、`~` 等），多行压缩为单行；URL 仅当匹配 `https?://` 且无空白/尖括号才渲染为链接。标题/链接/图片/脚本不能注入新结构。
- 无总分时输出“材料不足，未评分”；始终包含 AI 标识。

## 5. 持久化、安全与配置

### INV-014 三表约束、归属与删除

- 表：`users`、`interviews`、`messages`；`users.username` 唯一；`messages` 唯一约束 `(interview_id, client_msg_id)` 与普通索引 `(interview_id, seq)`；外键 `ondelete="CASCADE"`（[orm.py](../../backend/app/models/orm.py)）。
- 归属依赖 `get_owned_interview`：不存在→`40401`，非本人→`40301`；未登录/无效令牌→`40101`（[deps.py](../../backend/app/core/deps.py)）。
- 删除面试：先 `lock_interview` + `require_idle`（生成中 40901），删除简历原件文件（存在时），再删除记录（消息依赖 ORM/外键级联）；文件删除失败只告警不阻断记录删除（[interviews.py](../../backend/app/api/interviews.py) `delete_interview`、[storage.py](../../backend/app/services/storage.py)）。
- 初始化/确认任务失败等并发写 warning/token 使用 `SELECT FOR UPDATE` 读改写（[tasks.py](../../backend/app/services/tasks.py) `add_warning`、`merge_token_usage`）。
- 验证：`test_interviews_api.py::test_delete_cascades_and_removes_file`、`test_access_other_users_interview_forbidden`、`test_report.py::test_finish_once_download_and_access`。

### INV-015 认证、错误封装与健康检查

- 密码 bcrypt 哈希；JWT HS256，payload 含 `sub/iat/exp`，过期或无效统一 `40101`；AES-256-GCM 使用 `APP_ENCRYPTION_KEY` 的 base64 32 字节密钥，nonce 12 字节（[security.py](../../backend/app/core/security.py)）。
- 错误响应统一 `{code, message, detail?}`；`detail` 为空时不输出该键；`RequestValidationError` → 400/40000，未命中路由→404/40401，未处理异常→500/50000 且只记日志（[errors.py](../../backend/app/core/errors.py)）。
- 健康检查：`config_ok` 检查 6 个必填配置非空（LLM 三项、Tavily、JWT、加密密钥），`db_ok` 执行 `SELECT 1`；`status = ok iff config_ok and db_ok`，HTTP 始终 200（[health.py](../../backend/app/api/health.py)）。
- 验证：`test_security.py::test_password_hash_roundtrip`、`test_jwt_expired`、`test_jwt_garbage`、`test_jwt_wrong_signature`、`test_aes_gcm_roundtrip`、`test_aes_gcm_tamper_detected`、`test_health.py::test_health_ok`、`test_auth.py::test_register_validation_error`、`test_health.py::test_unknown_api_route_404_format`。

### INV-016 结构化输出与 LLM 用量

- `get_llm(user, purpose)`：已知用途 `parse/verify/init/question/report/analyze`；未知用途告警并按 `parse` (0.0)；`PURPOSE_TEMPERATURES` 为 0.0/0.0/0.5/0.7/0.2；统一 `LLM_TIMEOUT=120`、`LLM_MAX_RETRIES=2`；用户自定义配置完整时优先，解密异常回退并告警（[llm.py](../../backend/app/agent/llm.py)）。
- `structured_generate`：把 Pydantic JSON schema 拼入用户消息，要求只输出 JSON；宽容剥离代码围栏与前后说明文本；校验失败将截断错误（300 字）回传模型再试，`max_attempts=2`；仍失败抛 `AppError(50000)`；跨尝试累计 input/output token（[llm.py](../../backend/app/agent/llm.py)）。
- `TokenCounter` 回调线程安全累计 `usage_metadata` 的输入/输出 token；服务层写入 `interviews.token_usage` 或本轮累计。
- 验证：`test_llm_structured.py::test_plain_json`、`test_fenced_and_surrounding_prose`、`test_retry_with_validation_error_then_success`、`test_double_failure_raises_apperror`、`test_usage_accumulates_across_retry`。

## 6. P5 额度、排队、清理、限流与停止生成

### INV-017 自定义模型配置与统一模型解析

- `PUT /users/me/llm-config` 校验 `base_url`（仅 `https://`、必须主机名、禁止凭据/查询串/片段、禁止 localhost/内网/回环 IP）、`model` 与 `api_key` 非空；`api_key` 使用 AES-256-GCM（12 字节随机 nonce）加密入库，接口响应（`UserOut`）只返回 `has_custom_llm`、`llm_base_url`、`llm_model`，从不返回明文/密文/密钥片段（[users.py](../../backend/app/api/users.py)、[schemas.py](../../backend/app/models/schemas.py)、[security.py](../../backend/app/core/security.py)）。
- `DELETE /users/me/llm-config` 清空四列并用 204 幂等返回；不同用户配置完全隔离。
- `agent.llm.resolve_llm_target(user)` 是模型选择与免费额度判定唯一事实源：配置完整且密钥可解密时使用用户模型；解密失败记录 warning（不记密文/密钥）并回落项目密钥；`get_llm(user, purpose)` 全部业务调用点（简历解析、项目分析、核验、初始化/第 4 阶段、单轮面试/回答核实、报告）均传入当前 interview 所属 user。
- 自定义目标真实调用失败不自动回退项目模型、不抛 50000 配置错误到无关接口；配置修改/删除从下一次模型解析起生效，进行中的轮次使用开始时解析的目标。
- 验证：`test_p5_llm_config.py::test_llm_config_put_encrypts_and_never_returns_key`、`test_llm_config_validation_and_auth`、`test_llm_config_delete_and_isolation`、`test_get_llm_uses_custom_and_falls_back_on_decrypt_failure`；在线 `live_p5.py` 验证自定义配置生效与删除恢复。

### INV-018 每日免费额度与一致性

- 未有效使用自定义模型的用户按服务器本地日期每日最多开始 `FREE_INTERVIEWS_PER_DAY=4` 场；`quota_date != today` 视作 0 并跨日重置（[quota.py](../../backend/app/services/quota.py)）。
- 使用有效自定义模型（与 `resolve_llm_target` 同一判定）的用户不占免费额度且 `uses_free_quota=false`；解密失败回落默认模型时按免费额度计。
- 开始预约在 `GET_LOCK('ia_start_session')` 全局锁 + 面试行锁 + 用户行锁的同一事务中完成：先查额度/容量（不足 `42902`/满则 queued，均不扣费），允许开始才扣额度并置 `status=running`、`uses_free_quota` 与 `generation_id`；并发请求不超过每日上限和 10 会话上限。
- 重复 `start` 已有开场消息时直接回放，不重复扣费；同 `client_msg_id` 幂等规则不变。开场尚未成功落库即失败或被停止时恢复 ready、返还本次免费额度并清除 `uses_free_quota`；排队期间不消耗额度。
- 验证：`test_p5_quota_queue.py::test_free_quota_limit_idempotent_and_not_running`、`test_quota_resets_across_day_and_custom_skips_quota`、`test_failed_opening_refunds_quota_and_restores_ready`、`test_concurrent_starts_only_one_uses_last_quota`、`test_p5_stop.py::test_stop_failed_free_start_refunds_and_restores_ready`。

### INV-019 活动会话上限 10 与排队

- `status=running` 全局计数达到 `MAX_ACTIVE_SESSIONS=10` 时，新 `start` 置该面试 `status=queued`、返回 `status` 文案含排队位置并 `done{interview_status:"queued"}`，不扣额度、不写消息；`GET /interviews/{id}` 对 queued 返回 `queue_position`。
- 全局命名锁串行化“计数 + 状态提交”，不存在“先查询数量再无保护更新”；空闲空位由 finish、自然结束（状态变 finished）或删除立即释放，重启后按数据库状态恢复。
- 已开始会话不受新请求排队影响；排队用户归属校验、生成互斥与幂等规则不变。前端在 queued 状态每 3s 自动重试 `start`，遇 `42902` 暂停自动重试；不承诺严格 FIFO（见 DEC-016）。
- 验证：`test_p5_quota_queue.py::test_queue_when_ten_running_and_resume_after_finish`、`test_concurrent_starts_respect_active_limit`、`test_queued_retry_race_for_one_released_slot`、`test_restart_preserves_states_and_clears_generating`。

### INV-020 简历原件 30 天自动清理

- 清理条件为 `resume_path` 非空且 `interviews.created_at < now - RESUME_RETENTION_DAYS(30天)`（恰好 30 天不删除）；只处理形如 `uploads/<文件名>` 且解析后位于上传目录内的路径，绝对路径/`..`/其它目录一律跳过，不删除上传目录外文件（[cleanup.py](../../backend/app/services/cleanup.py)）。
- 删除成功或文件已不存在时清空 `resume_path`；文件删除失败保留路径供下次重试；文件已删但 DB 更新失败时下次因缺失补清；周期/重复执行幂等。面试记录、消息、画像、报告不受影响。
- 生命周期：lifespan 启动执行一次并启动周期守护线程（6h），任何清理异常只告警不阻断启动/服务；日志只记录统计与 interview_id/异常类型，不输出简历正文或文件名。
- 验证：`test_p5_cleanup.py::test_cleanup_boundary_retains_recent_and_preserves_records`、`test_cleanup_missing_file_clears_path`、`test_cleanup_delete_failure_keeps_path_for_retry`、`test_cleanup_db_failure_recovers_next_run`、`test_cleanup_never_deletes_outside_upload_dir`、`test_run_cleanup_once_never_raises`、`test_cleanup_and_user_delete_serialize`。

### INV-021 应用层请求限流

- 进程内线程安全滑动窗口（以 `app.state.rate_limiter` 隔离，测试/重启清零），统计窗口 `RATE_LIMIT_WINDOW_SECONDS=60`；超限统一 HTTP 429 + `code=42901` + `detail.retry_after_s`，与额度不足 `42902` 区分；上游 GitHub/Tavily 限流映射保持不变（[rate_limit.py](../../backend/app/core/rate_limit.py)）。
- 覆盖：登录 10/IP、注册 5/IP、新建面试 10/用户、单轮 LLM（start/answers/skip）30/用户、报告 finish/retry 10/用户、模型配置写入/删除 20/用户。只统计请求发起，不跟踪 SSE 时长；GET 轮询/消息/详情不限流。
- 来源识别：默认取连接 peer；仅当 peer 为本机回环（Caddy 反代部署）或测试客户端时信任 `X-Forwarded-For` 第一个地址，公网直连伪造头不生效（单进程 `--workers 1` 部署约束见部署文档）。
- 验证：`test_p5_rate_limit.py::test_login_rate_limit_and_42901_format`、`test_register_rate_limit`、`test_high_cost_create_interview_rate_limit`、`test_queue_polling_not_rate_limited`。

### INV-022 停止生成与旧任务隔离

- 每次 `reserve` 递增 `interviews.generation_id` 并置 `generating=true`；`POST /interviews/{id}/stop` 在行锁内：若正在生成则递增 token、置 `generating=false`，若开场未落库（`started_at is null` 且 running）恢复 ready 并返还免费额度；重复停止幂等返回 `stopped=false`；返回当前状态（[stream.py](../../backend/app/api/stream.py)、[interview_engine.py](../../backend/app/services/interview_engine.py)）。
- 模型调用经 `structured_generate(..., cancel_check=...)` 在守护线程执行，每 200ms 检查 generation 是否仍当前；已取消时本地等待在约 0.2s 内抛 `GenerationCancelled` 结束，不再等待上游返回；`_persist` 在行锁内再次校验 generation，旧任务结果绝不写消息、不改阶段/状态、不触发报告；`release(id, generation)` 与异常路径同样按 generation 条件生效，旧任务不会清掉新任务 `generating`。
- 停止后候选人已提交消息保留，不保留部分面试官内容；可立即用原 `client_msg_id` 重试复用该回答并开始新 generation；旧任务随后返回仍被丢弃。停止生成不等于断线续跑：浏览器刷新/断开仍按 INV-003 继续定稿。
- 明确边界：同步 OpenAI SDK 无法保证真正终止已发出的上游推理/计费，系统只保证取消业务结果提交与中止本地等待；前端停止按钮调用后端 `/stop` 并 abort 本地 SSE 读取以立即恢复界面。
- 验证：`test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry`、`test_stop_failed_free_start_refunds_and_restores_ready`、`test_stop_auth_ownership_and_stale_release`；在线 `live_p5.py` 与浏览器 `e2e_p5_browser.py` 验收。

## 7. 已拍板口径与已知缺口（不得在文档中写成已实现）

- **P5 已完成（DEC-015）**：`REQ-003` 自定义模型配置与设置页、`REQ-004` 每日免费额度、`REQ-029` 30 天清理、`REQ-030` 10 会话排队、`REQ-031` 应用层限流、`REQ-023` 停止生成；`REQ-033` 42901/42902 错误码已可达。
- **P5 默认产品口径（DEC-016，可由负责人确认后调整）**：配额按服务器本地日期；开场失败/停止返还额度；解密失败回落默认模型并按免费额度计，自定义真实调用失败不回退不占额度；排队非严格 FIFO；不自动回收空闲 running 会话；限流阈值集中 config；停止生成保留候选人回答可原样重试、不保留部分面试官内容/不提供编辑重发。
- **已确认口径（DEC-011）**：扫描件 PDF 按详细设计走云端 OCR（最多前 10 页、不回退本地 OCR）；初始化失败置 failed 并重试、不自动兜底；每场上限 30 轮、允许跳过当前阶段/提前结束（可少于 15 轮）；核验条目最多 20 条、D5 按证据/风险动态 6～13 条；有可用证据的问题引用率 100%，无证据/开场收尾模板允许空引用；材料不足 `total_score=null`、`report_status=partial`。
- **仓库来源产品口径（DEC-018，负责人 2026-12-23 确认）**：①主页匹配出的仓库自动绑定（每项目取最高分、≤3 个；>3 或 0 匹配转 needs_repos 弹窗）；②`needs_repos` 交互采用准备页弹窗；③候选仓库超过 3 个时由用户在弹窗中自己把候选仓库匹配到简历项目（`PUT /interviews/{id}/repos` 的 `project_matches`）。实验误配数据与 safeguards 见 [experiments/repo-source-experiments.md](experiments/repo-source-experiments.md) §4～§5。
- **已知限制/缺口**：停止生成无法验证/保证终止上游推理及计费；限流为单进程内存实现（部署必须 `--workers 1`，重启清零、多进程不共享）；`aborted` 状态仍无写入路径；空闲 running 会话不自动释放（待产品决定）；OCR/人工准确率指标按 EXEMPT-002 仍不宣称达成。
- 课程文档已按 [decisions.md](decisions.md) 直接修订；重构前快照见 [audit/pre-migration/](audit/pre-migration/)。
