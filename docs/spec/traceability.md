# 需求覆盖与追溯矩阵

> 本文件由 `backend/scripts/spec_gen.py` 从 `docs/spec/requirements.yaml` 与 `pytest --collect-only` 结果生成；请勿手工修改。

- 需求总数：42
- 状态统计：暂不实现 `deferred` = 4；已实现（指标正式豁免） `exempt` = 2；已实现 `implemented` = 30；人工/部署验证 `manual` = 1；部分实现/未验证 `partial` = 5
- 自动收集测试节点：191（来源：[generated/tests.md](generated/tests.md)；手工/在线文件：['backend/tests/live_report.py']）

## 覆盖矩阵

| 需求 | 标题 | 状态 | 自动化测试引用数 | 人工验证 | 已知缺口 |
| --- | --- | --- | ---: | --- | --- |
| [REQ-001](requirements.md#req-001) | 用户注册、登录与个人资料 | `implemented` | 6/6 | 0 | 0 |
| [REQ-002](requirements.md#req-002) | 公开注册开关与注册状态查询 | `implemented` | 2/2 | 1 | 0 |
| [REQ-003](requirements.md#req-003) | 自定义模型配置与密钥加密存储 | `partial` | 3/3 | 0 | 2 |
| [REQ-004](requirements.md#req-004) | 每日免费面试额度（4 场/日） | `deferred` | 0/0 | 0 | 1 |
| [REQ-005](requirements.md#req-005) | 简历上传校验与仓库地址约束 | `implemented` | 4/4 | 0 | 0 |
| [REQ-006](requirements.md#req-006) | 简历文本抽取（PDF/DOCX/TXT/MD） | `implemented` | 6/6 | 0 | 0 |
| [REQ-007](requirements.md#req-007) | 简历结构化画像 D1 | `implemented` | 6/6 | 1 | 1 |
| [REQ-008](requirements.md#req-008) | 扫描件 PDF 云端 OCR 与隐私保护 | `implemented` | 9/9 | 1 | 1 |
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
| [REQ-019](requirements.md#req-019) | SSE 流式事件协议 | `implemented` | 3/3 | 1 | 2 |
| [REQ-020](requirements.md#req-020) | 幂等提交、生成互斥与异常复位 | `implemented` | 3/3 | 0 | 0 |
| [REQ-021](requirements.md#req-021) | 断线后后台继续定稿与报告派发 | `implemented` | 3/3 | 1 | 1 |
| [REQ-022](requirements.md#req-022) | 面试官提问幻觉校验、修正与备选问题 | `implemented` | 5/5 | 0 | 0 |
| [REQ-023](requirements.md#req-023) | 跳过当前阶段与结束面试 | `implemented` | 2/2 | 0 | 0 |
| [REQ-024](requirements.md#req-024) | 面试评估报告生成、校验与总分 | `implemented` | 5/5 | 0 | 0 |
| [REQ-025](requirements.md#req-025) | 材料不足、partial 与未评分语义 | `implemented` | 3/3 | 1 | 1 |
| [REQ-026](requirements.md#req-026) | 报告自动触发、恰好一次与重试状态转换 | `implemented` | 4/4 | 0 | 0 |
| [REQ-027](requirements.md#req-027) | 报告查看、导出、AI 标识与回放页面 | `implemented` | 3/3 | 1 | 1 |
| [REQ-028](requirements.md#req-028) | 数据持久化、归属校验与级联删除 | `implemented` | 4/4 | 0 | 0 |
| [REQ-029](requirements.md#req-029) | 简历原件保留 30 天后自动清理 | `deferred` | 0/0 | 0 | 1 |
| [REQ-030](requirements.md#req-030) | 活动会话上限 10 与排队 | `deferred` | 0/0 | 0 | 1 |
| [REQ-031](requirements.md#req-031) | 请求限流与 42901 语义 | `partial` | 2/2 | 0 | 1 |
| [REQ-032](requirements.md#req-032) | 结构化输出校验、重试与 LLM 适配 | `implemented` | 5/5 | 1 | 0 |
| [REQ-033](requirements.md#req-033) | 统一错误格式与错误码 | `partial` | 5/5 | 0 | 1 |
| [REQ-034](requirements.md#req-034) | 安全保密与访问控制 | `partial` | 6/6 | 1 | 2 |
| [REQ-035](requirements.md#req-035) | 合规：隐私告知、AI 标识与公开数据 | `partial` | 3/3 | 1 | 2 |
| [REQ-036](requirements.md#req-036) | 三步准备流程与页面状态反馈 | `implemented` | 2/2 | 1 | 0 |
| [REQ-037](requirements.md#req-037) | 可维护性与可测试性 | `implemented` | 5/5 | 2 | 1 |
| [REQ-038](requirements.md#req-038) | 精度与结果质量指标 | `exempt` | 2/2 | 1 | 1 |
| [REQ-039](requirements.md#req-039) | 时间特性与超时/重试降级 | `exempt` | 5/5 | 1 | 1 |
| [REQ-040](requirements.md#req-040) | 运行环境与闭测部署 | `manual` | 2/2 | 1 | 1 |
| [REQ-041](requirements.md#req-041) | 暂不实现与 P5 后续迭代项 | `deferred` | 0/0 | 0 | 1 |
| [REQ-042](requirements.md#req-042) | 健康检查与配置外置 | `implemented` | 2/2 | 1 | 1 |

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

- 状态：`partial`（部分实现/未验证）
- 自动化验证节点：
  - `backend/tests/test_security.py::test_aes_gcm_roundtrip` ✅ 已收集
  - `backend/tests/test_security.py::test_aes_gcm_tamper_detected` ✅ 已收集
  - `backend/tests/test_llm_connectivity.py::test_settings_ready` ✅ 已收集
- 缺口：PUT/DELETE /users/me/llm-config 未实现，前端无 /settings 页面，用户无法写入自定义配置。
- 缺口：SRS I7 要求 base_url 以 https 开头、model 非空，尚无接口级校验测试。

### REQ-004 每日免费面试额度（4 场/日）

- 状态：`deferred`（暂不实现）
- 自动化验证节点：无
- 缺口：延期 P5（DEC-012），本期不纳入验收；仅保留字段与常量，无 quota 服务与调用点。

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
- 人工/在线验证：T4：真实扫描件识别与 AI Studio 授权告知核验
- 缺口：新建页隐私告知尚未明确写出‘扫描件前 10 页发送至 AI Studio’（REQ-035，P5 待办）。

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
  - `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden` ✅ 已收集
- 人工/在线验证：T4：浏览器逐段显示与刷新恢复走查（详细设计表3-9）
- 缺口：token 事件是对已定稿文本切片，不是模型真实流式输出；首字时间指标按 EXEMPT-001 豁免（DEC-013）。
- 缺口：无独立自动化测试验证客户端拼接 text 与库内 content 逐字一致（T4 手动/设计用例）。

### REQ-020 幂等提交、生成互斥与异常复位

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden` ✅ 已收集

### REQ-021 断线后后台继续定稿与报告派发

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_idempotency.py::test_five_stages_and_idempotent_replay` ✅ 已收集
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
  - `backend/tests/test_report.py::test_concurrent_claim` ✅ 已收集
- 人工/在线验证：T4：提交后关闭页面/刷新，确认定稿与报告仍生成（详细设计表3-9 用例 06/07）
- 缺口：后台线程定稿有单测覆盖，但浏览器主动断连场景无自动化测试（依赖手动 T4）。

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

- 状态：`deferred`（暂不实现）
- 自动化验证节点：无
- 缺口：延期 P5（DEC-012），当前版本未实现自动清理；新建页隐私告知仍写‘保留 30 天后自动删除’，为待修复合规项。

### REQ-030 活动会话上限 10 与排队

- 状态：`deferred`（暂不实现）
- 自动化验证节点：无
- 缺口：延期 P5（DEC-012），当前未实现；queued 仅作为状态/前端兼容值。

### REQ-031 请求限流与 42901 语义

- 状态：`partial`（部分实现/未验证）
- 自动化验证节点：
  - `backend/tests/test_tools.py::test_rate_limited_403_maps_42901` ✅ 已收集
  - `backend/tests/test_tools.py::test_search_429_maps_42901` ✅ 已收集
- 缺口：应用层请求频率限制延期 P5（DEC-012）；上游 GitHub/Tavily 42901 映射已实现并有测试。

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

- 状态：`partial`（部分实现/未验证）
- 自动化验证节点：
  - `backend/tests/test_health.py::test_unknown_api_route_404_format` ✅ 已收集
  - `backend/tests/test_auth.py::test_register_validation_error` ✅ 已收集
  - `backend/tests/test_auth.py::test_registration_closed_without_db` ✅ 已收集
  - `backend/tests/test_idempotency.py::test_failure_releases_lock_and_reuses_pending_answer` ✅ 已收集
  - `backend/tests/test_tools.py::test_get_repo_404_maps_42201` ✅ 已收集
- 缺口：42902（额度用完）与 42901（应用层限流）因对应功能未实现，当前不可达。

### REQ-034 安全保密与访问控制

- 状态：`partial`（部分实现/未验证）
- 自动化验证节点：
  - `backend/tests/test_security.py::test_password_hash_roundtrip` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_expired` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_garbage` ✅ 已收集
  - `backend/tests/test_security.py::test_jwt_wrong_signature` ✅ 已收集
  - `backend/tests/test_security.py::test_aes_gcm_roundtrip` ✅ 已收集
  - `backend/tests/test_interviews_api.py::test_access_other_users_interview_forbidden` ✅ 已收集
- 人工/在线验证：部署文档 §4～§6：systemd + Caddy HTTPS + 健康检查验收
- 缺口：HTTPS 由部署反代保证，应用本身不强制；自定义模型配置接口缺失使用户 Key 写入路径未闭环。
- 缺口：尚无 Nginx/Caddy 访问日志脱敏与审计测试。

### REQ-035 合规：隐私告知、AI 标识与公开数据

- 状态：`partial`（部分实现/未验证）
- 自动化验证节点：
  - `backend/tests/test_research_whitelist.py::test_query_with_candidate_name_blocked` ✅ 已收集
  - `backend/tests/test_research_whitelist.py::test_query_with_phone_or_email_blocked` ✅ 已收集
  - `backend/tests/test_report.py::test_finish_once_download_and_access` ✅ 已收集
- 人工/在线验证：T4：/new 未勾选不提交、浏览器三处 AI 标识检查
- 缺口：30 天简历自动清理延期 P5（DEC-012），新建页隐私告知仍写自动删除，需在 P5 前修复告知或实现清理。
- 缺口：扫描件 OCR 将前 10 页发送至 AI Studio，告知文案未明确披露（P5 待办）。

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
- 人工/在线验证：cd frontend && npm run lint && npm run build
- 人工/在线验证：uv run pytest -q -k 'not ping'（当前实测 190 passed, 1 deselected）
- 缺口：前端按测试计划只做 ESLint/next build 静态检查，无组件/E2E 自动化（设计约定）。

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

### REQ-041 暂不实现与 P5 后续迭代项

- 状态：`deferred`（暂不实现）
- 自动化验证节点：无
- 缺口：TTS/ASR 与 M3、M10 模块在总体设计保留为可选，不在当前测试范围。

### REQ-042 健康检查与配置外置

- 状态：`implemented`（已实现）
- 自动化验证节点：
  - `backend/tests/test_health.py::test_health_ok` ✅ 已收集
  - `backend/tests/test_llm_connectivity.py::test_settings_ready` ✅ 已收集
- 人工/在线验证：部署文档 §4：curl /api/v1/health 检查 JSON 是否 ok
- 缺口：lifespan 的 create_all/reset_zombie_tasks 无直接集成测试（有 test_health 与代码检查）。
