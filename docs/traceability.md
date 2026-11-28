# Requirement Traceability Matrix

| Req ID | Target Stage(s) | Tagged Tests |
|---|---|---|
| FR-01 | 3 | `tests/e2e/test_chat_ui.py::test_chat_ui_flow_and_mobile_viewport`<br>`tests/unit/test_chat.py::test_chat_happy_path_returns_documented_json` |
| FR-02 | 2, 3 | `tests/unit/test_chat.py::test_chat_happy_path_returns_documented_json`<br>`tests/unit/test_lexical.py::test_index_returns_exact_question_as_top1`<br>`tests/unit/test_lexical.py::test_non_approved_faqs_never_returned` |
| FR-03 | 2, 6 | `tests/unit/test_chat.py::test_chat_oos_returns_fallback_with_verified_contacts`<br>`tests/unit/test_router.py::test_decide_lexical_thresholds_and_margin` |
| FR-04 | 3 | `tests/unit/test_chat.py::test_chat_rejects_invalid_inputs_without_tracebacks` |
| FR-05 | 3 | `tests/e2e/test_chat_ui.py::test_chat_ui_flow_and_mobile_viewport`<br>`tests/unit/test_suggestions.py::test_suggestions_returns_at_least_six_questions_and_contacts` |
| FR-06 | 4 | _Pending_ |
| FR-07 | 5, 6 | _Pending_ |
| FR-08 | 6 | _Pending_ |
| FR-09 | 7 | _Pending_ |
| FR-10 | 1, 4 | `tests/unit/test_lexical.py::test_non_approved_faqs_never_returned`<br>`tests/unit/test_validate_kb.py::test_grounding_fails_on_ungrounded_phone_number`<br>`tests/unit/test_validate_kb.py::test_approved_entry_without_provenance_fails` |
| FR-11 | 0, 4 | `tests/unit/test_health.py::test_health_returns_200_with_exact_keys`<br>`tests/unit/test_health.py::test_health_never_exposes_env_secrets` |
| FR-12 | 4, 9 | _Pending_ |
| FR-13 | 2, 4, 5 | `tests/unit/test_redact.py::test_redact_patterns`<br>`tests/unit/test_redact.py::test_redact_mixed_idempotent_and_no_false_positives` |
| FR-14 | 3 | `tests/e2e/test_chat_ui.py::test_chat_ui_flow_and_mobile_viewport` |
| NFR-01 | 8, 9 | _Pending_ |
| NFR-02 | 6, 9 | _Pending_ |
| NFR-03 | 3, 7, 8 | `tests/unit/test_chat.py::test_chat_xss_and_static_security_headers`<br>`tests/unit/test_headers.py::test_security_headers_present_on_all_responses` |
| NFR-04 | 4, 8 | _Pending_ |
| NFR-05 | 6 | _Pending_ |
| NFR-06 | 3, 8 | `tests/e2e/test_chat_ui.py::test_chat_ui_axe_accessibility` |
| NFR-07 | 5, 9 | _Pending_ |
| NFR-08 | all | `tests/unit/test_trace_matrix.py::test_trace_matrix_passes_and_fails_on_fixtures` |
| NFR-09 | 8 | _Pending_ |
| NFR-10 | 10 | _Pending_ |
