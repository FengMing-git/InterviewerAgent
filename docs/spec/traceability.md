# 需求覆盖与追溯矩阵

> 本文件由 `backend/scripts/spec_gen.py` 从 `docs/spec/requirements.yaml` 与 `pytest --collect-only` 结果生成；请勿手工修改。

- 需求总数：45
- 状态统计：暂不实现 `deferred` = 1；已实现（指标正式豁免） `exempt` = 2；已实现 `implemented` = 41；人工/部署验证 `manual` = 1
- 自动收集测试节点：252（来源：[generated/tests.md](generated/tests.md)；手工/在线文件：['backend/tests/live_p5.py', 'backend/tests/live_report.py']）

## 覆盖矩阵

| 需求 | 标题 | 状态 | 自动化测试引用数 | 人工验证 | 已知缺口 |
| --- | --- | --- | ---: | --- | --- |
| [REQ-001](requirements.md#req-001) | 用户注册、登录与个人资料 | `implemented` | 6/6 | 0 | 0 |
| [REQ-002](requirements.md#req-002) | 公开注册开关与注册状态查询 | `implemented` | 2/2 | 1 | 0 |
| [REQ-003](requirements.md#req-003) | 自定义模型配置与密钥加密存储 | `implemented` | 7/7 | 2 | 0 |
| [REQ-004](requirements.md#req-004) | 每日免费面试额度（4 场/日） | `implemented` | 5/5 | 1 | 0 |
| [REQ-005](requirements.md#req-005) | 简历上传校验与仓库地址约束 | `implemented` | 4/4 | 0 | 0 |
| [REQ-006](requirements.md#req-006) | 简历文本抽取（PDF/DOCX/TXT/MD） | `implemented` | 6/6 | 0 | 0 |
| [REQ-007](requirements.md#req-007) | 简历结构化画像 D1 | `implemented` | 6/6 | 1 | 1 |
| [REQ-008](requirements.md#req-008) | 扫描件 PDF 云端 OCR 与隐私保护 | `implemented` | 9/9 | 1 | 0 |
| [REQ-009](requirements.md#req-009) | 项目分析 D2（公开仓库） | `implemented` | 5/5 | 0 | 0 |
| [REQ-010](requirements.md#req-010) | 项目分析降级、部分完成与重试 | `implemented` | 5/5 | 0 | 0 |
| [REQ-011](requirements.md#req-011) | 面试前联网背景核验 D3 | `implemented` | 4/4 | 1 | 1 |
| [REQ-012](requirements.md#req-012) | 核验来源白名单、隐私拦截与预算/超时 | `implemented` | 6/6 | 0 | 0 |
| [REQ-013](requirements.md#req-013) | 联网核验终态语义与重试 | `implemented` | 5/5 | 0 | 0 |
| [REQ-014](requirements.md#req-014) | 面试官初始化 D4 与第一批 D5 | `implemented` | 5/5 | 0 | 0 |
| [REQ-015](requirements.md#req-015) | 第 4 阶段挑战方向（第二批 D5） | `implemented` | 6/6 | 0 | 0 |
| [REQ-016](requirements.md#req-016) | 面试中回答核实（V-xxx） | `implemented` | 4/4 | 0 | 0 |
| [REQ-017](requirements.md#req-017) | 五阶段状态机、追问上限与强制收尾 | `implemented` | 5/5 | 0 | 0 |
| [REQ-018](requirements.md#req-018) | 面试轮次上限与提前结束 | `implemented` | 1/1 | 0 | 0 |
| [REQ-019](requirements.md#req-019) | SSE 流式事件协议 | `implemented` | 5/5 | 1 | 1 |
| [REQ-020](requirements.md#req-020) | 幂等提交、生成互斥与异常复位 | `implemented` | 5/5 | 0 | 0 |
| [REQ-021](requirements.md#req-021) | 断线后后台继续定稿与报告派发 | `implemented` | 4/4 | 1 | 0 |
| [REQ-022](requirements.md#req-022) | 面试官提问幻觉校验、修正与备选问题 | `implemented` | 5/5 | 0 | 0 |
| [REQ-023](requirements.md#req-023) | 跳过当前阶段与结束面试 | `implemented` | 2/2 | 1 | 0 |
| [REQ-024](requirements.md#req-024) | 面试评估报告生成、校验与总分 | `implemented` | 5/5 | 0 | 0 |
| [REQ-025](requirements.md#req-025) | 材料不足、partial 与未评分语义 | `implemented` | 3/3 | 1 | 1 |
| [REQ-026](requirements.md#req-026) | 报告自动触发、恰好一次与重试状态转换 | `implemented` | 4/4 | 0 | 0 |
| [REQ-027](requirements.md#req-027) | 报告查看、导出、AI 标识与回放页面 | `implemented` | 3/3 | 1 | 1 |
| [REQ-028](requirements.md#req-028) | 数据持久化、归属校验与级联删除 | `implemented` | 4/4 | 0 | 0 |
| [REQ-029](requirements.md#req-029) | 简历原件保留 30 天后自动清理 | `implemented` | 7/7 | 1 | 0 |
| [REQ-030](requirements.md#req-030) | 活动会话上限 10 与排队 | `implemented` | 4/4 | 1 | 0 |
| [REQ-031](requirements.md#req-031) | 请求限流与 42901 语义 | `implemented` | 6/6 | 0 | 1 |
| [REQ-032](requirements.md#req-032) | 结构化输出校验、重试与 LLM 适配 | `implemented` | 5/5 | 1 | 0 |
| [REQ-033](requirements.md#req-033) | 统一错误格式与错误码 | `implemented` | 8/8 | 0 | 0 |
| [REQ-034](requirements.md#req-034) | 安全保密与访问控制 | `implemented` | 8/8 | 1 | 1 |
| [REQ-035](requirements.md#req-035) | 合规：隐私告知、AI 标识与公开数据 | `implemented` | 4/4 | 1 | 0 |
| [REQ-036](requirements.md#req-036) | 三步准备流程与页面状态反馈 | `implemented` | 2/2 | 1 | 0 |
| [REQ-037](requirements.md#req-037) | 可维护性与可测试性 | `implemented` | 7/7 | 5 | 1 |
| [REQ-038](requirements.md#req-038) | 精度与结果质量指标 | `exempt` | 2/2 | 1 | 1 |
| [REQ-039](requirements.md#req-039) | 时间特性与超时/重试降级 | `exempt` | 5/5 | 1 | 1 |
| [REQ-040](requirements.md#req-040) | 运行环境与闭测部署 | `manual` | 2/2 | 1 | 1 |
| [REQ-041](requirements.md#req-041) | 暂不实现与后续迭代项 | `deferred` | 0/0 | 0 | 1 |
| [REQ-042](requirements.md#req-042) | 健康检查与配置外置 | `implemented` | 2/2 | 1 | 1 |
| [REQ-043](requirements.md#req-043) | 停止生成控制 | `implemented` | 3/3 | 2 | 1 |
| [REQ-044](requirements.md#req-044) | 简历仓库来源与准备阶段并发（地址抽取/并发分析/needs_repos/主页候选） | `implemented` | 16/16 | 1 | 0 |
| [REQ-045](requirements.md#req-045) | 前端改版配套读侧增量（失败原因/进度/概览/消息筛选） | `implemented` | 7/7 | 0 | 1 |

## 需求明细与验证映射

### REQ-001 用户注册、登录与个人资料

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_auth.py::test_register_returns_token` ✅ 已收集
  - `backend/tests/test_auth.py::test_register_duplicate_username` ✅ 已收集
  - `backend/tests/test_auth.py::test_login_success_and_wrong_password` ✅ 已收集
  - `backend/tests/test_auth.py::test_me_requires_valid_token` ✅ 已收集
  - `backend/tests/test_auth.py::test_update_profile` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_expired` ✅ 已收集

### REQ-002 公开注册开关与注册状态查询

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_auth.py::test_registration_closed_without_db` ✅ 已收集
  - `backend/tests/test_auth.py::test_register_returns_token` ✅ 已收集
- 人工/在线验证：部署文档 §6 第 2～3 步：/login 隐藏注册入口、直接访问 /register 显示关闭提示

### REQ-003 自定义模型配置与密钥加密存储

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_p5_llm_config.py::test_llm_config_put_encrypts_and_never_returns_key` ✅ 已收集
  - `backend/tests/test_p5_llm_config.py::test_llm_config_validation_and_auth` ✅ 已收集
  - `backend/tests/test_p5_llm_config.py::test_llm_config_delete_and_isolation` ✅ 已收集
  - `backend/tests/test_p5_llm_config.py::test_get_llm_uses_custom_and_falls_back_on_decrypt_failure` ✅ 已收集
  - `backend/tests/test_security.py::test_aes_gcm_roundtrip` ✅ 已收集
  - `backend/tests/test_security.py::test_aes_gcm_tamper_detected` ✅ 已收集
  - `backend/tests/test_llm_connectivity.py::test_settings_ready` ✅ 已收集
- 人工/在线验证：backend/tests/live_p5.py::test_live_custom_llm_config_applies_and_delete_restores（真实模型验证配置生效与删除恢复）
- 人工/在线验证：backend/tests/e2e_p5_browser.py（Chrome 设置页保存/删除配置）

### REQ-004 每日免费面试额度（4 场/日）

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_p5_quota_queue.py::test_free_quota_limit_idempotent_and_not_running` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_quota_resets_across_day_and_custom_skips_quota` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_failed_opening_refunds_quota_and_restores_ready` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_concurrent_starts_only_one_uses_last_quota` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_failed_free_start_refunds_and_restores_ready` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py（开始面试后首页展示剩余 3/4 场）

### REQ-005 简历上传校验与仓库地址约束

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_interviews_api.py::test_create_validation_errors` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_full_pipeline_to_awaiting_confirm` ✅ 已收集
  - `backend/tests/test_tools.py::test_parse_repo_url_ok` ✅ 已收集
  - `backend/tests/test_tools.py::test_parse_repo_url_rejected` ✅ 已收集

### REQ-006 简历文本抽取（PDF/DOCX/TXT/MD）

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_resume_parser.py::test_extract_txt_utf8` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_txt_gbk_fallback` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_docx_including_tables` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_pdf_with_text` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_unsupported_extension` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_empty_plain_file` ✅ 已收集

### REQ-007 简历结构化画像 D1

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_resume_parser.py::test_parse_resume_normalizes_ids_and_dedupes` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_parse_resume_llm_failure_raises` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_run_parse_happy_path` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_run_parse_failure_sets_failed_and_warning` ✅ 已收集
  - `backend/tests/test_llm_structured.py::test_retry_with_validation_error_then_success` ✅ 已收集
  - `backend/tests/test_llm_structured.py::test_double_failure_raises_apperror` ✅ 已收集
- 人工/在线验证：T4：≥10 份人工标注简历统计字段准确率（目标 ≥90%，当前无正式样本与记录）
- 缺口：字段抽取准确率 ≥90% 属人工评估指标，尚无标注集与实测报告。

### REQ-008 扫描件 PDF 云端 OCR 与隐私保护

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_resume_parser.py::test_extract_pdf_without_text_layer` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_run_parse_pdf_scan_cloud_success` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_run_parse_pdf_scan_returns_40003_warning` ✅ 已收集
  - `backend/tests/test_paddleocr.py::test_scanned_pdf_calls_cloud` ✅ 已收集
  - `backend/tests/test_paddleocr.py::test_page_limit_and_temp_cleanup` ✅ 已收集
  - `backend/tests/test_paddleocr.py::test_missing_token` ✅ 已收集
  - `backend/tests/test_paddleocr.py::test_missing_uvx` ✅ 已收集
  - `backend/tests/test_paddleocr.py::test_errors_are_safe` ✅ 已收集
  - `backend/tests/test_paddleocr.py::test_startup_is_bounded` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py 检查 /new 页面云端 OCR 明确告知

### REQ-009 项目分析 D2（公开仓库）

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_project_analysis.py::test_analyze_repo_assembles_report` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_analyze_repo_related_project_id_validated` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_analyze_repo_key_file_fallback_heuristic` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_run_analysis_all_ok` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_full_pipeline_to_awaiting_confirm` ✅ 已收集

### REQ-010 项目分析降级、部分完成与重试

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_project_analysis.py::test_analyze_repo_repo_not_found_42201` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_run_analysis_one_repo_404_marks_partial` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_run_analysis_all_fail` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_retry_parse_recovers_from_failure` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_retry_research_and_init_state_rules` ✅ 已收集

### REQ-011 面试前联网背景核验 D3

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_research_whitelist.py::test_items_capped_at_max` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_invalid_status_rejected` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_verified_requires_evidence_unverifiable_does_not` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_run_research_done_and_triggers_append` ✅ 已收集
- 人工/在线验证：T4：核验状态与人工判断一致率 ≥80%（需标注样本与判断依据）
- 缺口：核验一致率 ≥80% 按 EXEMPT-002 正式豁免硬验收，列为后续 T4 人工评估目标。

### REQ-012 核验来源白名单、隐私拦截与预算/超时

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_research_whitelist.py::test_save_rejects_url_outside_whitelist` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_save_accepts_tool_returned_url` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_seed_urls_from_repos_and_findings` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_query_with_candidate_name_blocked` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_query_with_phone_or_email_blocked` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_retrieval_budget_exhausted` ✅ 已收集

### REQ-013 联网核验终态语义与重试

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_research_whitelist.py::test_run_research_done_and_triggers_append` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_run_research_timeout_keeps_items_partial` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_run_research_error_with_items_partial` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_run_research_no_items_failed` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_run_research_retry_clears_old_stage4` ✅ 已收集

### REQ-014 面试官初始化 D4 与第一批 D5

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_interviewer_init.py::test_run_init_generates_persona_and_directions` ✅ 已收集
  - `backend/tests/test_interviewer_init.py::test_run_init_llm_failure_marks_failed` ✅ 已收集
  - `backend/tests/test_interviewer_init.py::test_run_init_fallback_directions_when_llm_gives_none` ✅ 已收集
  - `backend/tests/test_interviewer_init.py::test_run_init_retry_preserves_stage4` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_confirm_profile_saves_and_moves_to_initializing` ✅ 已收集

### REQ-015 第 4 阶段挑战方向（第二批 D5）

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_interviewer_init.py::test_append_stage4_only_risk_items` ✅ 已收集
  - `backend/tests/test_interviewer_init.py::test_append_stage4_idempotent` ✅ 已收集
  - `backend/tests/test_interviewer_init.py::test_append_stage4_skips_without_risk_items` ✅ 已收集
  - `backend/tests/test_interviewer_init.py::test_append_stage4_waits_for_init_and_items` ✅ 已收集
  - `backend/tests/test_interviewer_init.py::test_append_stage4_llm_failure_falls_back_to_template` ✅ 已收集
  - `backend/tests/test_state_machine.py::test_skip_entire_stage_and_build_challenge` ✅ 已收集

### REQ-016 面试中回答核实（V-xxx）

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_answer_verify.py::test_verification_keeps_only_retrieved_evidence` ✅ 已收集
  - `backend/tests/test_answer_verify.py::test_verification_timeout_and_no_more_calls` ✅ 已收集
  - `backend/tests/test_answer_verify.py::test_lookup_scope_privacy_and_budget` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_answer_verification_is_saved_with_question` ✅ 已收集

### REQ-017 五阶段状态机、追问上限与强制收尾

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_state_machine.py::test_followup_limits` ✅ 已收集
  - `backend/tests/test_state_machine.py::test_skip_entire_stage_and_build_challenge` ✅ 已收集
  - `backend/tests/test_state_machine.py::test_challenge_without_claim_uses_generic_topic` ✅ 已收集
  - `backend/tests/test_state_machine.py::test_round_limit_reserves_last_question_for_closing` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay` ✅ 已收集

### REQ-018 面试轮次上限与提前结束

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_state_machine.py::test_round_limit_reserves_last_question_for_closing` ✅ 已收集

### REQ-019 SSE 流式事件协议

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_answer_verification_is_saved_with_question` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_queue_when_ten_running_and_resume_after_finish` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py 浏览器逐段展示、刷新恢复、排队与停止控制走查
- 缺口：token 事件是对已定稿文本切片，不是模型真实流式输出；首字时间指标按 EXEMPT-001 豁免（DEC-013）。

### REQ-020 幂等提交、生成互斥与异常复位

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_auth_ownership_and_stale_release` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden` ✅ 已收集

### REQ-021 断线后后台继续定稿与报告派发

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay` ✅ 已收集
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
  - `backend/tests/test_report.py::test_concurrent_claim` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py（真实浏览器继续/停止/恢复/报告流程）

### REQ-022 面试官提问幻觉校验、修正与备选问题

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_hallucination.py::test_invalid_questions` ✅ 已收集
  - `backend/tests/test_hallucination.py::test_generic_terms_and_punctuation_boundaries` ✅ 已收集
  - `backend/tests/test_hallucination.py::test_grounded_question_and_fallback` ✅ 已收集
  - `backend/tests/test_hallucination.py::test_stage4_fallback_quotes_the_claim` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay` ✅ 已收集

### REQ-023 跳过当前阶段与结束面试

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer` ✅ 已收集
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py（结束面试与报告）

### REQ-024 面试评估报告生成、校验与总分

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_report.py::test_half_up_and_weight_validation` ✅ 已收集
  - `backend/tests/test_report.py::test_strict_scores` ✅ 已收集
  - `backend/tests/test_report.py::test_duplicate_or_missing_dimension` ✅ 已收集
  - `backend/tests/test_report.py::test_citation_lookup_is_scoped_by_interview_and_kind` ✅ 已收集
  - `backend/tests/test_report.py::test_missing_answer_reference_does_not_count_as_score` ✅ 已收集

### REQ-025 材料不足、partial 与未评分语义

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_report.py::test_missing_answer_reference_does_not_count_as_score` ✅ 已收集
  - `backend/tests/test_report.py::test_no_answer_partial_report_does_not_call_model` ✅ 已收集
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
- 人工/在线验证：在线质量脚本 backend/tests/live_report.py 的 greeting 分支（不进入默认 pytest 收集）
- 缺口：insufficient_reason 的 ReportDraft 校验与报告输出缺少独立离线单测（仅 live_report 覆盖问候场景）。

### REQ-026 报告自动触发、恰好一次与重试状态转换

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
  - `backend/tests/test_report.py::test_concurrent_claim` ✅ 已收集
  - `backend/tests/test_report.py::test_invalid_model_output_and_retry` ✅ 已收集
  - `backend/tests/test_report.py::test_no_answer_partial_report_does_not_call_model` ✅ 已收集

### REQ-027 报告查看、导出、AI 标识与回放页面

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
  - `backend/tests/test_report.py::test_citation_lookup_is_scoped_by_interview_and_kind` ✅ 已收集
  - `backend/tests/test_report.py::test_no_answer_partial_report_does_not_call_model` ✅ 已收集
- 人工/在线验证：T4：报告页雷达图、打印 PDF、回放页跳转与证据展开走查
- 缺口：前端无自动化测试（按测试计划 T5 仅 ESLint + next build）。

### REQ-028 数据持久化、归属校验与级联删除

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_interviews_api.py::test_delete_cascades_and_removes_file` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden` ✅ 已收集
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_roundtrip` ✅ 已收集

### REQ-029 简历原件保留 30 天后自动清理

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_p5_cleanup.py::test_cleanup_boundary_retains_recent_and_preserves_records` ✅ 已收集
  - `backend/tests/test_p5_cleanup.py::test_cleanup_missing_file_clears_path` ✅ 已收集
  - `backend/tests/test_p5_cleanup.py::test_cleanup_delete_failure_keeps_path_for_retry` ✅ 已收集
  - `backend/tests/test_p5_cleanup.py::test_cleanup_db_failure_recovers_next_run` ✅ 已收集
  - `backend/tests/test_p5_cleanup.py::test_cleanup_never_deletes_outside_upload_dir` ✅ 已收集
  - `backend/tests/test_p5_cleanup.py::test_run_cleanup_once_never_raises` ✅ 已收集
  - `backend/tests/test_p5_cleanup.py::test_cleanup_and_user_delete_serialize` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py 检查 /new 隐私告知与 30 天清理说明一致

### REQ-030 活动会话上限 10 与排队

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_p5_quota_queue.py::test_queue_when_ten_running_and_resume_after_finish` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_concurrent_starts_respect_active_limit` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_queued_retry_race_for_one_released_slot` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_restart_preserves_states_and_clears_generating` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py（触发排队、释放空位后自动恢复面试）

### REQ-031 请求限流与 42901 语义

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_p5_rate_limit.py::test_login_rate_limit_and_42901_format` ✅ 已收集
  - `backend/tests/test_p5_rate_limit.py::test_register_rate_limit` ✅ 已收集
  - `backend/tests/test_p5_rate_limit.py::test_high_cost_create_interview_rate_limit` ✅ 已收集
  - `backend/tests/test_p5_rate_limit.py::test_queue_polling_not_rate_limited` ✅ 已收集
  - `backend/tests/test_tools.py::test_rate_limited_403_maps_42901` ✅ 已收集
  - `backend/tests/test_tools.py::test_search_429_maps_42901` ✅ 已收集
- 缺口：单进程内存限流在多 worker 部署下不共享计数（部署文档固定 --workers 1）。

### REQ-032 结构化输出校验、重试与 LLM 适配

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_llm_structured.py::test_plain_json` ✅ 已收集
  - `backend/tests/test_llm_structured.py::test_fenced_and_surrounding_prose` ✅ 已收集
  - `backend/tests/test_llm_structured.py::test_retry_with_validation_error_then_success` ✅ 已收集
  - `backend/tests/test_llm_structured.py::test_double_failure_raises_apperror` ✅ 已收集
  - `backend/tests/test_llm_structured.py::test_usage_accumulates_across_retry` ✅ 已收集
- 人工/在线验证：backend/tests/test_llm_connectivity.py 真实连通性用例（默认全量包含；-k 'not ping' 时排除）

### REQ-033 统一错误格式与错误码

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_health.py::test_unknown_api_route_404_format` ✅ 已收集
  - `backend/tests/test_auth.py::test_register_validation_error` ✅ 已收集
  - `backend/tests/test_auth.py::test_registration_closed_without_db` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer` ✅ 已收集
  - `backend/tests/test_tools.py::test_get_repo_404_maps_42201` ✅ 已收集
  - `backend/tests/test_p5_llm_config.py::test_llm_config_validation_and_auth` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_free_quota_limit_idempotent_and_not_running` ✅ 已收集
  - `backend/tests/test_p5_rate_limit.py::test_login_rate_limit_and_42901_format` ✅ 已收集

### REQ-034 安全保密与访问控制

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_security.py::test_password_hash_roundtrip` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_expired` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_garbage` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_wrong_signature` ✅ 已收集
  - `backend/tests/test_security.py::test_aes_gcm_roundtrip` ✅ 已收集
  - `backend/tests/test_p5_llm_config.py::test_llm_config_put_encrypts_and_never_returns_key` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_auth_ownership_and_stale_release` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden` ✅ 已收集
- 人工/在线验证：部署文档 §4～§6：systemd + Caddy HTTPS + 健康检查验收
- 缺口：反代访问日志脱敏与审计仍由部署侧配置负责（未纳入自动化）。

### REQ-035 合规：隐私告知、AI 标识与公开数据

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_research_whitelist.py::test_query_with_candidate_name_blocked` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_query_with_phone_or_email_blocked` ✅ 已收集
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
  - `backend/tests/test_p5_cleanup.py::test_cleanup_boundary_retains_recent_and_preserves_records` ✅ 已收集
- 人工/在线验证：backend/tests/e2e_p5_browser.py（未勾选禁用提交、隐私告知文案、面试/报告/回放/Markdown AI 标识）

### REQ-036 三步准备流程与页面状态反馈

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_interviews_api.py::test_create_full_pipeline_to_awaiting_confirm` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_end_to_end_flow_pages_data` ✅ 已收集
- 人工/在线验证：T4：按测试计划验收单走查 8 个页面（登录、注册、首页、新建、准备、面试、报告、回放；设置页延期 P5）

### REQ-037 可维护性与可测试性

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_state_machine.py::test_followup_limits` ✅ 已收集
  - `backend/tests/test_hallucination.py::test_grounded_question_and_fallback` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_save_rejects_url_outside_whitelist` ✅ 已收集
  - `backend/tests/test_report.py::test_half_up_and_weight_validation` ✅ 已收集
  - `backend/tests/test_security.py::test_password_hash_roundtrip` ✅ 已收集
  - `backend/tests/test_p5_quota_queue.py::test_concurrent_starts_respect_active_limit` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry` ✅ 已收集
- 人工/在线验证：cd frontend && npm run lint && npm run build
- 人工/在线验证：uv run pytest -q -k 'not ping'
- 人工/在线验证：uv run pytest backend/tests/live_p5.py -s
- 人工/在线验证：uv run --with playwright python backend/tests/e2e_p5_browser.py
- 人工/在线验证：uv run python backend/scripts/p5_experiments.py
- 缺口：前端交互自动化以独立 Playwright 验收脚本执行，不纳入默认 npm 脚本/CI 依赖。

### REQ-038 精度与结果质量指标

- 状态：`exempt`（已实现（指标正式豁免））
- 自动化验证节点：
  - `backend/tests/test_hallucination.py::test_invalid_questions` ✅ 已收集
  - `backend/tests/test_report.py::test_citation_lookup_is_scoped_by_interview_and_kind` ✅ 已收集
- 人工/在线验证：T4：人工标注集与报告统计（尚未执行）
- 正式豁免：`EXEMPT-002`
- 缺口：EXEMPT-002 正式豁免 90%/80% 硬验收（DEC-014）；证据引用口径按 DEC-011 限定；不宣称已达成准确率/一致率。

### REQ-039 时间特性与超时/重试降级

- 状态：`exempt`（已实现（指标正式豁免））
- 自动化验证节点：
  - `backend/tests/test_answer_verify.py::test_verification_timeout_and_no_more_calls` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_run_research_timeout_keeps_items_partial` ✅ 已收集
  - `backend/tests/test_paddleocr.py::test_startup_is_bounded` ✅ 已收集
  - `backend/tests/test_tools.py::test_timeout_maps_50401` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer` ✅ 已收集
- 人工/在线验证：scripts/parse_resume_timing.py、tests/test_llm_connectivity.py、T4 验收计时（尚未形成 20 次 P90 报告）
- 正式豁免：`EXEMPT-001`
- 缺口：EXEMPT-001 正式豁免全部 P90 时间硬验收（DEC-013）；未形成 ECS 10 并发 20 次 P90 报告；首字 3 s 与 token 切片口径差异一并记录。

### REQ-040 运行环境与闭测部署

- 状态：`manual`（人工/部署验证）
- 自动化验证节点：
  - `backend/tests/test_health.py::test_health_ok` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_roundtrip` ✅ 已收集
- 人工/在线验证：部署文档 §5 创建测试账号；§6 上线验收 1～5 步；§7 备份/回滚
- 缺口：自动化验证仅覆盖健康检查与配置必需项；服务部署/HTTPS/备份恢复依赖人工验收。

### REQ-041 暂不实现与后续迭代项

- 状态：`deferred`（暂不实现）
- 自动化验证节点：无
- 缺口：TTS/ASR 与 M3/M10 模块仍为可选，不在当前测试范围。

### REQ-042 健康检查与配置外置

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_health.py::test_health_ok` ✅ 已收集
  - `backend/tests/test_llm_connectivity.py::test_settings_ready` ✅ 已收集
- 人工/在线验证：部署文档 §4：curl /api/v1/health 检查 JSON 是否 ok
- 缺口：lifespan 的 create_all/reset_zombie_tasks 无直接集成测试（有 test_health 与代码检查）。

### REQ-043 停止生成控制

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_p5_stop.py::test_stop_during_generation_discards_old_and_allows_immediate_retry` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_failed_free_start_refunds_and_restores_ready` ✅ 已收集
  - `backend/tests/test_p5_stop.py::test_stop_auth_ownership_and_stale_release` ✅ 已收集
- 人工/在线验证：backend/tests/live_p5.py::test_live_default_interview_stop_continue_and_report（真实模型生成中停止、重试、报告）
- 人工/在线验证：backend/tests/e2e_p5_browser.py（浏览器停止按钮与重试/继续面试）
- 缺口：同步 SDK 无法验证真正终止上游推理/计费（仅取消业务写回与本地等待）。

### REQ-044 简历仓库来源与准备阶段并发（地址抽取/并发分析/needs_repos/主页候选）

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_resume_parser.py::test_extract_pdf_keeps_link_annotation_target` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_docx_keeps_hyperlink_relationship_target` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_github_refs_rules` ✅ 已收集
  - `backend/tests/test_resume_parser.py::test_extract_github_refs_real_resume_samples` ✅ 已收集
  - `backend/tests/test_tools.py::test_list_user_repos_normalizes_public_list` ✅ 已收集
  - `backend/tests/test_tools.py::test_list_user_repos_404_maps_error` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_run_analysis_analyzes_repos_concurrently` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_match_profile_to_repos_ranks_and_thresholds` ✅ 已收集
  - `backend/tests/test_project_analysis.py::test_concurrent_warnings_and_token_usage_no_loss` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_extracts_repo_from_resume_text` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_too_many_repos_needs_selection_and_can_select` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_no_repo_needs_repos_and_confirm_without_repo` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_homepage_only_auto_binds_matched_repo` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_homepage_only_unmatched_stays_needs_repos` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_create_homepage_more_than_three_matched_requires_user_matching` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_update_repos_validation_and_state_rules` ✅ 已收集
- 人工/在线验证：backend/scripts/repo_source_experiments.py（离线抽取/正则；--live-match 真实 GitHub 主页匹配）

### REQ-045 前端改版配套读侧增量（失败原因/进度/概览/消息筛选）

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_interview_insights.py::test_detail_latest_failure_prefers_marked_failure_and_clears` ✅ 已收集
  - `backend/tests/test_interview_insights.py::test_failure_warning_metadata_and_cleanup` ✅ 已收集
  - `backend/tests/test_interview_insights.py::test_latest_failure_legacy_warning_and_fallback` ✅ 已收集
  - `backend/tests/test_interview_insights.py::test_detail_progress_from_directions` ✅ 已收集
  - `backend/tests/test_interview_insights.py::test_list_summary_stats_and_overview` ✅ 已收集
  - `backend/tests/test_interview_insights.py::test_build_overview_windows_and_rounding` ✅ 已收集
  - `backend/tests/test_interview_insights.py::test_messages_optional_filters` ✅ 已收集
- 缺口：前端目前仅同步类型定义，尚未在界面接入 latest_failure/progress/overview 与消息筛选（保持本期仅后端增量范围）。
