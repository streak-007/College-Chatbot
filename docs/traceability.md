# Requirement Traceability Matrix

| Req ID | Target Stage(s) | Tagged Tests |
|---|---|---|
| FR-01 | 3 | `tests/e2e/test_chat_ui.py::test_chat_ui_flow_and_mobile_viewport`<br>`tests/unit/test_chat.py::test_chat_happy_path_returns_documented_json` |
| FR-02 | 2, 3 | `tests/unit/test_chat.py::test_chat_happy_path_returns_documented_json`<br>`tests/unit/test_lexical.py::test_index_returns_exact_question_as_top1`<br>`tests/unit/test_lexical.py::test_non_approved_faqs_never_returned` |
| FR-03 | 2, 6 | `tests/unit/test_chaos_hybrid.py::test_semantic_never_called_when_lexical_step1_passes`<br>`tests/unit/test_chaos_hybrid.py::test_suggest_returns_at_most_3_approved_questions`<br>`tests/unit/test_chaos_hybrid.py::test_flask_client_reproduces_golden_dev_top1`<br>`tests/unit/test_chat.py::test_chat_oos_returns_fallback_with_verified_contacts`<br>`tests/unit/test_router.py::test_decide_lexical_thresholds_and_margin`<br>`tests/unit/test_router.py::test_decide_hybrid_part34_rows`<br>`tests/unit/test_router.py::test_is_compound` |
| FR-04 | 3 | `tests/unit/test_chaos_hybrid.py::test_fallback_includes_verified_office_contacts`<br>`tests/unit/test_chat.py::test_chat_rejects_invalid_inputs_without_tracebacks` |
| FR-05 | 3 | `tests/e2e/test_chat_ui.py::test_chat_ui_flow_and_mobile_viewport`<br>`tests/unit/test_chaos_hybrid.py::test_semantic_never_called_when_lexical_step1_passes`<br>`tests/unit/test_chaos_hybrid.py::test_flags_budget_breaker_force_lexical_only`<br>`tests/unit/test_chaos_hybrid.py::test_semantic_helpers_edge_cases`<br>`tests/unit/test_record_embeddings.py::test_record_embeddings_fixture_writes_valid_json`<br>`tests/unit/test_router.py::test_decide_hybrid_part34_rows`<br>`tests/unit/test_suggestions.py::test_suggestions_returns_at_least_six_questions_and_contacts` |
| FR-06 | 4 | `tests/unit/test_chaos_hybrid.py::test_grounding_validator_failure_falls_back_to_curated`<br>`tests/unit/test_logs_repo.py::test_logs_repo_feedback_redacts_and_purges_by_retention` |
| FR-07 | 5, 6 | `tests/unit/test_grounding.py::test_validate_composer_output_table`<br>`tests/unit/test_semantic.py::test_combine_scores_math_edges_and_tie_break` |
| FR-08 | 6 | `tests/unit/test_chat.py::test_chat_degraded_true_when_supabase_unavailable`<br>`tests/unit/test_faq_repo.py::test_faq_repo_cache_ttl_and_degraded_fallback` |
| FR-09 | 7 | _Pending_ |
| FR-10 | 1, 4 | `tests/unit/test_lexical.py::test_non_approved_faqs_never_returned`<br>`tests/unit/test_validate_kb.py::test_grounding_fails_on_ungrounded_phone_number`<br>`tests/unit/test_validate_kb.py::test_approved_entry_without_provenance_fails` |
| FR-11 | 0, 4 | `tests/unit/test_health.py::test_health_returns_200_with_exact_keys`<br>`tests/unit/test_health.py::test_health_never_exposes_env_secrets`<br>`tests/unit/test_health.py::test_health_db_ok_and_degraded_without_leaking_url` |
| FR-12 | 4, 9 | `tests/unit/test_cron.py::test_cron_daily_auth_and_purge` |
| FR-13 | 2, 4, 5 | `tests/unit/test_logs_repo.py::test_logs_repo_redacts_pii_and_hashes_ip`<br>`tests/unit/test_redact.py::test_redact_patterns`<br>`tests/unit/test_redact.py::test_redact_mixed_idempotent_and_no_false_positives` |
| FR-14 | 3 | `tests/e2e/test_chat_ui.py::test_chat_ui_flow_and_mobile_viewport` |
| NFR-01 | 8, 9 | `tests/unit/test_chaos_hybrid.py::test_local_p95_latency_under_800ms` |
| NFR-02 | 6, 9 | `tests/unit/test_chaos_hybrid.py::test_flags_budget_breaker_force_lexical_only`<br>`tests/unit/test_chaos_hybrid.py::test_chaos_gemini_failures_degrade_gracefully`<br>`tests/unit/test_chaos_hybrid.py::test_chaos_supabase_down_and_both_down`<br>`tests/unit/test_chaos_hybrid.py::test_chaos_missing_snapshot_returns_503` |
| NFR-03 | 3, 7, 8 | `tests/integration/test_db_live.py::test_live_rls_blocks_publishable_key_and_allows_secret_key`<br>`tests/unit/test_chat.py::test_chat_xss_and_static_security_headers`<br>`tests/unit/test_headers.py::test_security_headers_present_on_all_responses` |
| NFR-04 | 4, 8 | `tests/unit/test_cron.py::test_cron_daily_auth_and_purge`<br>`tests/unit/test_logs_repo.py::test_logs_repo_redacts_pii_and_hashes_ip` |
| NFR-05 | 6 | `tests/unit/test_eval_retrieval.py::test_thresholds_json_has_provenance`<br>`tests/unit/test_grounding.py::test_validate_composer_output_table`<br>`tests/unit/test_prompts.py::test_prompt_builder_isolates_user_question_and_blocks_malicious_outputs` |
| NFR-06 | 3, 8 | `tests/e2e/test_chat_ui.py::test_chat_ui_axe_accessibility` |
| NFR-07 | 5, 9 | `tests/unit/test_budget.py::test_budget_guard_caps_and_fails_closed` |
| NFR-08 | all | `tests/unit/test_trace_matrix.py::test_trace_matrix_passes_and_fails_on_fixtures` |
| NFR-09 | 8 | _Pending_ |
| NFR-10 | 10 | _Pending_ |
