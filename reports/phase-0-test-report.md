# Phase 0 test report

Generated: 2026-12-15 10:19 UTC | Commit: 2028725 | CI run: https://github.com/Kaumini98/xhr/actions/runs/49516944122

## 1. Summary
| Total | Passed | Failed | Skipped (must be 0) | Coverage |
| --- | --- | --- | --- | --- |
| 55 | 55 | 0 | 0 | 96.9% |

## 2. Results by test ID
| Test ID | Type | Result | Duration |
| --- | --- | --- | --- |
| P0-E1 | Conversation | Pass | 0.43s |
| P0-I1 (`test_P0_I1_web_app_code_compiles_in_container`) | Integration | Pass | 0.01s |
| P0-I1 (`test_P0_I1_web_page_loads_in_compose`) | Integration | Pass | 0.07s |
| P0-I2 (`test_P0_I2_health_unhealthy_when_postgres_stopped`) | Integration | Pass | 4.78s |
| P0-I2 (`test_P0_I2_health_unhealthy_when_redis_stopped`) | Integration | Pass | 3.14s |
| P0-S1 (`test_P0_S1_body_at_limit_is_accepted`) | Security | Pass | 0.01s |
| P0-S1 (`test_P0_S1_cors_allows_web_app_origin`) | Security | Pass | 0.01s |
| P0-S1 (`test_P0_S1_cors_rejects_other_origins`) | Security | Pass | 0.01s |
| P0-S1 (`test_P0_S1_oversized_body_with_declared_size_is_rejected`) | Security | Pass | 0.01s |
| P0-S1 (`test_P0_S1_oversized_body_without_declared_size_is_rejected`) | Security | Pass | 0.01s |
| P0-U1 (`test_P0_U1_chat_limit_is_1000_characters[english]`) | Unit | Pass | 0.00s |
| P0-U1 (`test_P0_U1_chat_limit_is_1000_characters[sinhala]`) | Unit | Pass | 0.00s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[empty]`) | Unit | Pass | 0.01s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[newline-tab]`) | Unit | Pass | 0.01s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[spaces]`) | Unit | Pass | 0.01s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[too-long]`) | Unit | Pass | 0.01s |
| P0-U1 (`test_P0_U1_chat_rejects_missing_message`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_bad_json_uses_error_format`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_crash_gives_500_without_details`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_each_request_gets_a_new_id`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_generated_ids_survive_log_masking`) | Unit | Pass | 0.00s |
| P0-U2 (`test_P0_U2_not_found_uses_error_format`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_safe_caller_id_is_reused`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_success_responses_also_have_request_id`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_too_large_uses_error_format`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[<script>]`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[has spaces]`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[id-0771234567]`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx]`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_validation_error_lists_fields_but_not_input`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_wrong_method_uses_error_format`) | Unit | Pass | 0.01s |
| T0.1 | Task check | Pass | 0.00s |
| T0.2 (`test_T0_2_health_does_not_log_connection_urls`) | Task check | Pass | 0.01s |
| T0.2 (`test_T0_2_health_returns_503_when_a_dependency_fails`) | Task check | Pass | 0.00s |
| T0.3 (`test_T0_3_access_log_has_method_path_status_and_id`) | Task check | Pass | 0.01s |
| T0.3 (`test_T0_3_every_log_line_is_masked`) | Task check | Pass | 0.00s |
| T0.3 (`test_T0_3_mask_phone_keeps_only_last_four`) | Task check | Pass | 0.00s |
| T0.3 (`test_T0_3_mask_text_hides_only_long_digit_runs`) | Task check | Pass | 0.00s |
| T0.3 (`test_T0_3_never_log_message_content`) | Task check | Pass | 0.01s |
| T0.4 (`test_T0_4_report_merges_pytest_and_vitest_junit`) | Task check | Pass | 0.00s |
| T0.4 (`test_T0_4_shows_app_name_and_ok_when_api_healthy`) | Task check | Pass | 0.07s |
| T0.4 (`test_T0_4_shows_down_when_api_unhealthy`) | Task check | Pass | 0.01s |
| T0.4 (`test_T0_4_shows_friendly_message_when_api_unreachable`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_chat_never_logs_the_message`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_chat_replies_with_the_same_text[  two\nlines  ]`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_chat_replies_with_the_same_text[\u0d86\u0dba\u0dd4\u0db6\u0ddd\u0dc0\u0db1\u0dca]`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_chat_replies_with_the_same_text[hello]`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_empty_or_blank_message_is_not_sent`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_friendly_error_and_text_kept_when_server_error`) | Task check | Pass | 0.02s |
| T0.5 (`test_T0_5_friendly_error_and_text_kept_when_unreachable`) | Task check | Pass | 0.02s |
| T0.5 (`test_T0_5_friendly_error_and_text_kept_when_wrong_answer`) | Task check | Pass | 0.02s |
| T0.5 (`test_T0_5_shows_message_then_sending_then_reply`) | Task check | Pass | 0.14s |
| T0.6 (`test_T0_6_parse_test_id_from_function_name`) | Task check | Pass | 0.00s |
| T0.6 (`test_T0_6_report_lists_test_ids_and_coverage`) | Task check | Pass | 0.00s |
| T0.6 (`test_T0_6_skipped_tests_are_reported_so_ci_fails`) | Task check | Pass | 0.00s |

## 3. Eval results
No evals in this run.

## 4. Privacy and access
Access, privacy and security tests: 5 run, 0 failed. Log scan: not run. Data scan: not run.

## 5. Failures found during the phase
| What failed | Root cause | Fix | Test added |
| --- | --- | --- | --- |
| First CI runs on PR #2 (11 Dec) | The workflow used `astral-sh/setup-uv@v10`, but that tag does not exist | Pinned `v10.4.2` (commit `b7a9f9f`) | None: the CI run itself proves it |

All later CI runs passed. This list comes from the CI history. Failures seen only on the
developer's computer were not recorded.

## 6. Manual and UAT results
- UAT (testing by real users): not done. Phase 0 has no UAT test.
- Command-line check on 15 Dec, after `make up`: all four services healthy, `/health` ok,
  `/docs` opens, chat returns "hello", and an empty message gets a 422 error with a request ID.
- Manual browser check: 15 Dec, Kaumini, Chrome on Windows: opened <http://localhost:5173> after
  `make up`. API health showed ok. Sent "hello" and "nice to meet you"; both were echoed
  correctly. No problems found.

## 7. Sign-off
Developer: Kaumini, 2026-12-15 | Reviewer:

---

Sections 1 to 4 are from the CI run on PR #7, before the T0.7 documents were added. Replace
them with the report from `main` after all Phase 0 pull requests are merged.
