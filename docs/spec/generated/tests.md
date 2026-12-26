# 测试清单（由 pytest 收集结果生成）

> 本文件由 `backend/scripts/spec_gen.py` 从代码事实自动生成，请勿手工修改；修改事实源后运行 `uv run python backend/scripts/spec_gen.py` 重新生成。

- 生成来源：`uv run pytest --collect-only -q`（当前自动收集范围，`pyproject.toml` 的 `testpaths = ["backend/tests"]`）
- 自动收集用例总数：252

## 按文件统计

| 测试文件 | 用例数 |
| --- | ---: |
| `backend/tests/test_answer_verify.py` | 3 |
| `backend/tests/test_auth.py` | 7 |
| `backend/tests/test_hallucination.py` | 20 |
| `backend/tests/test_health.py` | 2 |
| `backend/tests/test_idempotency.py` | 3 |
| `backend/tests/test_interview_insights.py` | 7 |
| `backend/tests/test_interviewer_init.py` | 9 |
| `backend/tests/test_interviews_api.py` | 17 |
| `backend/tests/test_llm_connectivity.py` | 2 |
| `backend/tests/test_llm_structured.py` | 5 |
| `backend/tests/test_p5_cleanup.py` | 7 |
| `backend/tests/test_p5_llm_config.py` | 4 |
| `backend/tests/test_p5_quota_queue.py` | 8 |
| `backend/tests/test_p5_rate_limit.py` | 4 |
| `backend/tests/test_p5_stop.py` | 3 |
| `backend/tests/test_paddleocr.py` | 17 |
| `backend/tests/test_project_analysis.py` | 10 |
| `backend/tests/test_report.py` | 15 |
| `backend/tests/test_research_whitelist.py` | 18 |
| `backend/tests/test_resume_parser.py` | 32 |
| `backend/tests/test_security.py` | 7 |
| `backend/tests/test_state_machine.py` | 7 |
| `backend/tests/test_tools.py` | 45 |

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

### `backend/tests/test_interview_insights.py`

- `test_build_overview_windows_and_rounding`
- `test_detail_latest_failure_prefers_marked_failure_and_clears`
- `test_detail_progress_from_directions`
- `test_failure_warning_metadata_and_cleanup`
- `test_latest_failure_legacy_warning_and_fallback`
- `test_list_summary_stats_and_overview`
- `test_messages_optional_filters`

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
- `test_create_extracts_repo_from_resume_text`
- `test_create_full_pipeline_to_awaiting_confirm`
- `test_create_homepage_more_than_three_matched_requires_user_matching`
- `test_create_homepage_only_auto_binds_matched_repo`
- `test_create_homepage_only_unmatched_stays_needs_repos`
- `test_create_no_repo_needs_repos_and_confirm_without_repo`
- `test_create_too_many_repos_needs_selection_and_can_select`
- `test_create_validation_errors`
- `test_delete_cascades_and_removes_file`
- `test_end_to_end_flow_pages_data`
- `test_get_detail_and_list`
- `test_retry_parse_recovers_from_failure`
- `test_retry_research_and_init_state_rules`
- `test_update_repos_validation_and_state_rules`

### `backend/tests/test_llm_connectivity.py`

- `test_llm_ping`
- `test_settings_ready`

### `backend/tests/test_llm_structured.py`

- `test_double_failure_raises_apperror`
- `test_fenced_and_surrounding_prose`
- `test_plain_json`
- `test_retry_with_validation_error_then_success`
- `test_usage_accumulates_across_retry`

### `backend/tests/test_p5_cleanup.py`

- `test_cleanup_and_user_delete_serialize`
- `test_cleanup_boundary_retains_recent_and_preserves_records`
- `test_cleanup_db_failure_recovers_next_run`
- `test_cleanup_delete_failure_keeps_path_for_retry`
- `test_cleanup_missing_file_clears_path`
- `test_cleanup_never_deletes_outside_upload_dir`
- `test_run_cleanup_once_never_raises`

### `backend/tests/test_p5_llm_config.py`

- `test_get_llm_uses_custom_and_falls_back_on_decrypt_failure`
- `test_llm_config_delete_and_isolation`
- `test_llm_config_put_encrypts_and_never_returns_key`
- `test_llm_config_validation_and_auth`

### `backend/tests/test_p5_quota_queue.py`

- `test_concurrent_starts_only_one_uses_last_quota`
- `test_concurrent_starts_respect_active_limit`
- `test_failed_opening_refunds_quota_and_restores_ready`
- `test_free_quota_limit_idempotent_and_not_running`
- `test_queue_when_ten_running_and_resume_after_finish`
- `test_queued_retry_race_for_one_released_slot`
- `test_quota_resets_across_day_and_custom_skips_quota`
- `test_restart_preserves_states_and_clears_generating`

### `backend/tests/test_p5_rate_limit.py`

- `test_high_cost_create_interview_rate_limit`
- `test_login_rate_limit_and_42901_format`
- `test_queue_polling_not_rate_limited`
- `test_register_rate_limit`

### `backend/tests/test_p5_stop.py`

- `test_stop_auth_ownership_and_stale_release`
- `test_stop_during_generation_discards_old_and_allows_immediate_retry`
- `test_stop_failed_free_start_refunds_and_restores_ready`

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
- `test_concurrent_warnings_and_token_usage_no_loss`
- `test_match_profile_to_repos_ranks_and_thresholds`
- `test_run_analysis_all_fail`
- `test_run_analysis_all_ok`
- `test_run_analysis_analyzes_repos_concurrently`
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
- `test_extract_docx_keeps_hyperlink_relationship_target`
- `test_extract_empty_plain_file`
- `test_extract_github_refs_real_resume_samples`
- `test_extract_github_refs_rules[Git \u4ed3\u5e93\uff1ahttps://github.com/LiXin1229-expected_repos1-expected_profiles1]`
- `test_extract_github_refs_rules[[\u9879\u76ee](https://github.com/foo/bar)-expected_repos5-expected_profiles5]`
- `test_extract_github_refs_rules[\u4e3b\u9875 https://github.com/foo?tab=repositories-expected_repos8-expected_profiles8]`
- `test_extract_github_refs_rules[\u4ed3\u5e93\uff1ahttps://github.com/octocat/Hello-World-expected_repos0-expected_profiles0]`
- `test_extract_github_refs_rules[\u94fe\u63a5\uff1ahttps://github.com/foo/bar/\u3002-expected_repos4-expected_profiles4]`
- `test_extract_github_refs_rules[clone http://github.com/user.name/repo.name.git-expected_repos2-expected_profiles2]`
- `test_extract_github_refs_rules[git@github.com:foo/bar.git-expected_repos6-expected_profiles6]`
- `test_extract_github_refs_rules[github.com/foo/bar/tree/main-expected_repos3-expected_profiles3]`
- `test_extract_github_refs_rules[https://gist.github.com/foo/123-expected_repos12-expected_profiles12]`
- `test_extract_github_refs_rules[https://github.com/Foo/Bar \u548c https://github.com/foo/bar-expected_repos9-expected_profiles9]`
- `test_extract_github_refs_rules[https://github.com/features/copilot-expected_repos10-expected_profiles10]`
- `test_extract_github_refs_rules[https://notgithub.com/foo/bar-expected_repos11-expected_profiles11]`
- `test_extract_github_refs_rules[https://www.github.com/foo/bar-expected_repos7-expected_profiles7]`
- `test_extract_md`
- `test_extract_pdf_keeps_link_annotation_target`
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
- `test_list_user_repos_404_maps_error`
- `test_list_user_repos_normalizes_public_list`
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

- `backend/tests/live_p5.py`：`test_live_custom_llm_config_applies_and_delete_restores`, `test_live_default_interview_stop_continue_and_report`
- `backend/tests/live_report.py`：`test_live_report`
