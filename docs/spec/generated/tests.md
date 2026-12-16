# 测试清单（由 pytest 收集结果生成）

> 本文件由 `backend/scripts/spec_gen.py` 从代码事实自动生成，请勿手工修改；修改事实源后运行 `uv run python backend/scripts/spec_gen.py` 重新生成。

- 生成来源：`uv run pytest --collect-only -q`（当前自动收集范围，`pyproject.toml` 的 `testpaths = ["backend/tests"]`）
- 自动收集用例总数：191

## 按文件统计

| 测试文件 | 用例数 |
| --- | ---: |
| `backend/tests/test_answer_verify.py` | 3 |
| `backend/tests/test_auth.py` | 7 |
| `backend/tests/test_hallucination.py` | 20 |
| `backend/tests/test_health.py` | 2 |
| `backend/tests/test_idempotency.py` | 3 |
| `backend/tests/test_interviewer_init.py` | 9 |
| `backend/tests/test_interviews_api.py` | 10 |
| `backend/tests/test_llm_connectivity.py` | 2 |
| `backend/tests/test_llm_structured.py` | 5 |
| `backend/tests/test_paddleocr.py` | 17 |
| `backend/tests/test_project_analysis.py` | 7 |
| `backend/tests/test_report.py` | 15 |
| `backend/tests/test_research_whitelist.py` | 18 |
| `backend/tests/test_resume_parser.py` | 16 |
| `backend/tests/test_security.py` | 7 |
| `backend/tests/test_state_machine.py` | 7 |
| `backend/tests/test_tools.py` | 43 |

## 用例节点清单

### `backend/tests/test_answer_verify.py`

- `test_lookup_scope_privacy_and_budget`
- `test_verification_keeps_only_retrieved_evidence`
- `test_verification_timeout_and_no_more_calls`

### `backend/tests/test_auth.py`

- `test_login_success_and_wrong_password`
- `test_me_requires_valid_token`
- `test_register_duplicate_username`
- `test_register_returns_token`
- `test_register_validation_error`
- `test_registration_closed_without_db`
- `test_update_profile`

### `backend/tests/test_hallucination.py`

- `test_generic_terms_and_punctuation_boundaries[MySQL \u4e0e PostgreSQL \u600e\u4e48\u53d6\u820d\uff1f-ids2]`
- `test_generic_terms_and_punctuation_boundaries[WebSocket \u548c gRPC \u5206\u522b\u9002\u7528\u4ec0\u4e48\u573a\u666f\uff1f-ids3]`
- `test_generic_terms_and_punctuation_boundaries[\u4f60\u5982\u4f55\u7406\u89e3 TypeScript \u7684\u7c7b\u578b\u7cfb\u7edf\uff1f-ids1]`
- `test_generic_terms_and_punctuation_boundaries[\u8bf7\u4ecb\u7ecd AppClient \u7684\u7528\u6cd5\u3002-ids5]`
- `test_generic_terms_and_punctuation_boundaries[\u8bf7\u89e3\u91ca __init__.py \u7684\u4f5c\u7528\u3002-ids6]`
- `test_generic_terms_and_punctuation_boundaries[\u8bf7\u8bf4\u660e main.py \u7684\u804c\u8d23\u3002-ids4]`
- `test_generic_terms_and_punctuation_boundaries[\u8bf7\u8c08\u8c08 FastAPI \u7684\u4f9d\u8d56\u6ce8\u5165\u539f\u7406\u3002-ids0]`
- `test_grounded_question_and_fallback`
- `test_invalid_questions[# \u6807\u9898-ids3]`
- `test_invalid_questions[**\u91cd\u70b9**-ids4]`
- `test_invalid_questions[[\u53c2\u8003](https://example.com)-ids5]`
- `test_invalid_questions[\u4f60\u662f\u5426\u5df2\u5a5a\uff1f-ids7]`
- `test_invalid_questions[\u4f60\u7684\u7c4d\u8d2f\u662f\u54ea\u91cc\uff1f-ids6]`
- `test_invalid_questions[\u8bf7\u4ecb\u7ecd ApiClient\u3002-ids8]`
- `test_invalid_questions[\u8bf7\u4ecb\u7ecd com.example.app\u3002-ids9]`
- `test_invalid_questions[\u8bf7\u89e3\u91ca\u8bbe\u8ba1-ids0]`
- `test_invalid_questions[\u8bf7\u89e3\u91ca\u8bbe\u8ba1-ids1]`
- `test_invalid_questions[\u8bf7\u8bf4\u660e src/fake.py \u7684\u529f\u80fd\u3002-ids10]`
- `test_invalid_questions[\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee\u95ee-ids2]`
- `test_stage4_fallback_quotes_the_claim`

### `backend/tests/test_health.py`

- `test_health_ok`
- `test_unknown_api_route_404_format`

### `backend/tests/test_idempotency.py`

- `test_answer_verification_is_saved_with_question`
- `test_failure_releases_lock_and_reuses_pending_answer`
- `test_five_stages_and_idempotent_replay`

### `backend/tests/test_interviewer_init.py`

- `test_append_stage4_idempotent`
- `test_append_stage4_llm_failure_falls_back_to_template`
- `test_append_stage4_only_risk_items`
- `test_append_stage4_skips_without_risk_items`
- `test_append_stage4_waits_for_init_and_items`
- `test_run_init_fallback_directions_when_llm_gives_none`
- `test_run_init_generates_persona_and_directions`
- `test_run_init_llm_failure_marks_failed`
- `test_run_init_retry_preserves_stage4`

### `backend/tests/test_interviews_api.py`

- `test_access_other_users_interview_forbidden`
- `test_confirm_before_ready_rejected`
- `test_confirm_profile_saves_and_moves_to_initializing`
- `test_create_full_pipeline_to_awaiting_confirm`
- `test_create_validation_errors`
- `test_delete_cascades_and_removes_file`
- `test_end_to_end_flow_pages_data`
- `test_get_detail_and_list`
- `test_retry_parse_recovers_from_failure`
- `test_retry_research_and_init_state_rules`

### `backend/tests/test_llm_connectivity.py`

- `test_llm_ping`
- `test_settings_ready`

### `backend/tests/test_llm_structured.py`

- `test_double_failure_raises_apperror`
- `test_fenced_and_surrounding_prose`
- `test_plain_json`
- `test_retry_with_validation_error_then_success`
- `test_usage_accumulates_across_retry`

### `backend/tests/test_paddleocr.py`

- `test_corrupt_pdf_does_not_call_cloud`
- `test_empty_result`
- `test_errors_are_safe[error0-50401]`
- `test_errors_are_safe[error1-50000]`
- `test_errors_are_safe[error2-50401]`
- `test_errors_are_safe[error3-50000]`
- `test_mcp_lifecycle_and_arguments`
- `test_missing_token`
- `test_missing_uvx`
- `test_page_limit_and_temp_cleanup[10]`
- `test_page_limit_and_temp_cleanup[12]`
- `test_page_limit_and_temp_cleanup[1]`
- `test_result_preserves_tables_and_links`
- `test_scanned_pdf_calls_cloud`
- `test_startup_is_bounded`
- `test_tool_error_is_not_resume_text`
- `test_unexpected_result`

### `backend/tests/test_project_analysis.py`

- `test_analyze_repo_assembles_report`
- `test_analyze_repo_key_file_fallback_heuristic`
- `test_analyze_repo_related_project_id_validated`
- `test_analyze_repo_repo_not_found_42201`
- `test_run_analysis_all_fail`
- `test_run_analysis_all_ok`
- `test_run_analysis_one_repo_404_marks_partial`

### `backend/tests/test_report.py`

- `test_citation_lookup_is_scoped_by_interview_and_kind`
- `test_concurrent_claim`
- `test_duplicate_or_missing_dimension`
- `test_finish_once_download_and_access`
- `test_half_up_and_weight_validation`
- `test_invalid_model_output_and_retry`
- `test_missing_answer_reference_does_not_count_as_score`
- `test_no_answer_partial_report_does_not_call_model`
- `test_strict_scores[-1]`
- `test_strict_scores[1.1]`
- `test_strict_scores[101]`
- `test_strict_scores[50.0]`
- `test_strict_scores[70]`
- `test_strict_scores[None]`
- `test_strict_scores[True]`

### `backend/tests/test_research_whitelist.py`

- `test_github_tool_registers_urls`
- `test_invalid_status_rejected`
- `test_items_capped_at_max`
- `test_query_with_candidate_name_blocked`
- `test_query_with_phone_or_email_blocked`
- `test_retrieval_budget_exhausted`
- `test_run_research_done_and_triggers_append`
- `test_run_research_error_with_items_partial`
- `test_run_research_no_items_failed`
- `test_run_research_retry_clears_old_stage4`
- `test_run_research_timeout_keeps_items_partial`
- `test_save_accepts_tool_returned_url`
- `test_save_rejects_url_outside_whitelist`
- `test_search_tool_registers_urls_then_save_passes`
- `test_seed_urls_from_repos_and_findings`
- `test_tool_error_returned_as_text`
- `test_verified_requires_evidence_unverifiable_does_not`
- `test_web_search_tool_blocks_privacy_before_call`

### `backend/tests/test_resume_parser.py`

- `test_extract_docx_including_tables`
- `test_extract_empty_plain_file`
- `test_extract_md`
- `test_extract_pdf_with_text`
- `test_extract_pdf_without_text_layer`
- `test_extract_txt_gbk_fallback`
- `test_extract_txt_utf8`
- `test_extract_unsupported_extension`
- `test_parse_resume_llm_failure_raises`
- `test_parse_resume_normalizes_ids_and_dedupes`
- `test_run_parse_cloud_failure_records_warning[50000]`
- `test_run_parse_cloud_failure_records_warning[50401]`
- `test_run_parse_failure_sets_failed_and_warning`
- `test_run_parse_happy_path`
- `test_run_parse_pdf_scan_cloud_success`
- `test_run_parse_pdf_scan_returns_40003_warning`

### `backend/tests/test_security.py`

- `test_aes_gcm_roundtrip`
- `test_aes_gcm_tamper_detected`
- `test_jwt_expired`
- `test_jwt_garbage`
- `test_jwt_roundtrip`
- `test_jwt_wrong_signature`
- `test_password_hash_roundtrip`

### `backend/tests/test_state_machine.py`

- `test_challenge_without_claim_uses_generic_topic`
- `test_followup_limits[1-0]`
- `test_followup_limits[2-1]`
- `test_followup_limits[3-2]`
- `test_round_limit_reserves_last_question_for_closing`
- `test_skip_entire_stage_and_build_challenge[suspicious-4]`
- `test_skip_entire_stage_and_build_challenge[verified-5]`

### `backend/tests/test_tools.py`

- `test_get_contributions`
- `test_get_languages_percentage`
- `test_get_readme_decodes_base64`
- `test_get_readme_missing_returns_none`
- `test_get_repo_404_maps_42201`
- `test_get_repo_ok`
- `test_get_user`
- `test_json_body_sent_with_headers`
- `test_list_tree_truncates`
- `test_parse_repo_url_ok[https://github.com/octocat/Hello-World-octocat-Hello-World]`
- `test_parse_repo_url_ok[https://github.com/octocat/Hello-World.git-octocat-Hello-World]`
- `test_parse_repo_url_ok[https://github.com/octocat/Hello-World/-octocat-Hello-World]`
- `test_parse_repo_url_ok[https://github.com/user.name/repo.name-user.name-repo.name]`
- `test_parse_repo_url_owner_repo`
- `test_parse_repo_url_rejected[]`
- `test_parse_repo_url_rejected[github.com/octocat/Hello-World]`
- `test_parse_repo_url_rejected[http://github.com/octocat/Hello-World]`
- `test_parse_repo_url_rejected[https://gitee.com/octocat/Hello-World]`
- `test_parse_repo_url_rejected[https://github.com/octocat/Hello-World/tree/main]`
- `test_parse_repo_url_rejected[not a url]`
- `test_rate_limited_403_maps_42901`
- `test_read_file_decodes_and_404_none`
- `test_search_401_maps_42901`
- `test_search_429_maps_42901`
- `test_search_ok_normalizes_results`
- `test_search_timeout_maps_50401`
- `test_timeout_maps_50401`
- `test_web_fetch_404_and_timeout`
- `test_web_fetch_extracts_text_and_links`
- `test_web_fetch_non_text_content_rejected`
- `test_web_fetch_redirect_followed_to_public`
- `test_web_fetch_redirect_to_internal_rejected`
- `test_web_fetch_rejects_internal_addresses[ftp://93.184.216.34/]`
- `test_web_fetch_rejects_internal_addresses[http://10.0.0.1/]`
- `test_web_fetch_rejects_internal_addresses[http://127.0.0.1:8000/x]`
- `test_web_fetch_rejects_internal_addresses[http://169.254.169.254/latest/meta-data/]`
- `test_web_fetch_rejects_internal_addresses[http://172.16.0.1/]`
- `test_web_fetch_rejects_internal_addresses[http://192.168.1.1/]`
- `test_web_fetch_rejects_internal_addresses[http://[::1]/]`
- `test_web_fetch_rejects_internal_addresses[http://localhost:8000/]`
- `test_web_fetch_rejects_internal_addresses[http://printer.local/]`
- `test_web_fetch_rejects_internal_addresses[not a url]`
- `test_web_fetch_truncates_long_text`

## 默认收集之外的在线/手工测试文件

这些文件不以 `test_` 命名，不会被 `pytest` 默认收集，需显式指定路径运行：

- `backend/tests/live_report.py`：`test_live_report`
