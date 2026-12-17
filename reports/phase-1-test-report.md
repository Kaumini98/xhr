# Phase 1 test report

Generated: 2026-12-17 05:09 UTC | Commit: 458f5bd | CI run: https://github.com/Kaumini98/xhr/actions/runs/49980920617

## 1. Summary
| Total | Passed | Failed | Skipped (must be 0) | Coverage |
| --- | --- | --- | --- | --- |
| 266 | 266 | 0 | 0 | 99.2% |

## 2. Results by test ID
| Test ID | Type | Result | Duration |
| --- | --- | --- | --- |
| P0-E1 | Conversation | Pass | 0.88s |
| P0-I1 (`test_P0_I1_web_app_code_compiles_in_container`) | Integration | Pass | 0.02s |
| P0-I1 (`test_P0_I1_web_page_loads_in_compose`) | Integration | Pass | 0.15s |
| P0-I2 (`test_P0_I2_health_unhealthy_when_postgres_stopped`) | Integration | Pass | 2.28s |
| P0-I2 (`test_P0_I2_health_unhealthy_when_redis_stopped`) | Integration | Pass | 2.54s |
| P0-S1 (`test_P0_S1_body_at_limit_is_accepted`) | Security | Pass | 0.03s |
| P0-S1 (`test_P0_S1_cors_allows_web_app_origin`) | Security | Pass | 0.03s |
| P0-S1 (`test_P0_S1_cors_rejects_other_origins`) | Security | Pass | 0.02s |
| P0-S1 (`test_P0_S1_oversized_body_with_declared_size_is_rejected`) | Security | Pass | 0.01s |
| P0-S1 (`test_P0_S1_oversized_body_without_declared_size_is_rejected`) | Security | Pass | 0.03s |
| P0-U1 (`test_P0_U1_chat_limit_is_1000_characters[english]`) | Unit | Pass | 0.00s |
| P0-U1 (`test_P0_U1_chat_limit_is_1000_characters[sinhala]`) | Unit | Pass | 0.00s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[empty]`) | Unit | Pass | 0.61s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[newline-tab]`) | Unit | Pass | 0.52s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[spaces]`) | Unit | Pass | 0.52s |
| P0-U1 (`test_P0_U1_chat_rejects_empty_and_too_long[too-long]`) | Unit | Pass | 0.52s |
| P0-U1 (`test_P0_U1_chat_rejects_missing_message`) | Unit | Pass | 0.54s |
| P0-U2 (`test_P0_U2_bad_json_uses_error_format`) | Unit | Pass | 0.03s |
| P0-U2 (`test_P0_U2_crash_gives_500_without_details`) | Unit | Pass | 0.03s |
| P0-U2 (`test_P0_U2_each_request_gets_a_new_id`) | Unit | Pass | 0.03s |
| P0-U2 (`test_P0_U2_generated_ids_survive_log_masking`) | Unit | Pass | 0.00s |
| P0-U2 (`test_P0_U2_not_found_uses_error_format`) | Unit | Pass | 0.06s |
| P0-U2 (`test_P0_U2_safe_caller_id_is_reused`) | Unit | Pass | 0.03s |
| P0-U2 (`test_P0_U2_success_responses_also_have_request_id`) | Unit | Pass | 0.02s |
| P0-U2 (`test_P0_U2_too_large_uses_error_format`) | Unit | Pass | 0.01s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[<script>]`) | Unit | Pass | 0.02s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[has spaces]`) | Unit | Pass | 0.02s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[id-0771234567]`) | Unit | Pass | 0.02s |
| P0-U2 (`test_P0_U2_unsafe_caller_id_is_replaced[xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx]`) | Unit | Pass | 0.02s |
| P0-U2 (`test_P0_U2_validation_error_lists_fields_but_not_input`) | Unit | Pass | 0.03s |
| P0-U2 (`test_P0_U2_wrong_method_uses_error_format`) | Unit | Pass | 0.04s |
| P1-A1 (`test_P1_A1_lookup_is_rate_limited`) | Access | Pass | 0.94s |
| P1-A1 (`test_P1_A1_lookup_returns_only_name_company_section`) | Access | Pass | 3.34s |
| P1-A1 (`test_P1_A1_there_is_no_way_to_list_employees`) | Access | Pass | 0.32s |
| P1-E1 | Conversation | Pass | 0.60s |
| P1-I1 | Integration | Pass | 0.27s |
| P1-I2 (`test_P1_I2_unknown_id_gets_not_found_and_no_data[ ]`) | Integration | Pass | 0.28s |
| P1-I2 (`test_P1_I2_unknown_id_gets_not_found_and_no_data[9999999999999999999999999999999999999999]`) | Integration | Pass | 0.25s |
| P1-I2 (`test_P1_I2_unknown_id_gets_not_found_and_no_data[EMP9999]`) | Integration | Pass | 0.30s |
| P1-I2 (`test_P1_I2_unknown_id_gets_not_found_and_no_data[Test Employee]`) | Integration | Pass | 0.26s |
| P1-I2 (`test_P1_I2_unknown_id_gets_not_found_and_no_data[\x00]`) | Integration | Pass | 0.26s |
| P1-I3 | Integration | Pass | 1.21s |
| P1-I4 (`test_P1_I4_audit_rows_cannot_be_changed_or_removed[DELETE FROM audit_log]`) | Integration | Pass | 0.48s |
| P1-I4 (`test_P1_I4_audit_rows_cannot_be_changed_or_removed[TRUNCATE audit_log]`) | Integration | Pass | 0.43s |
| P1-I4 (`test_P1_I4_audit_rows_cannot_be_changed_or_removed[UPDATE audit_log SET outcome = 'ok']`) | Integration | Pass | 0.44s |
| P1-I4 (`test_P1_I4_every_registration_result_is_audited`) | Integration | Pass | 0.37s |
| P1-I4 (`test_P1_I4_every_set_pin_result_is_audited`) | Integration | Pass | 0.54s |
| P1-I4 (`test_P1_I4_login_lockout_admin_and_logout_are_audited`) | Integration | Pass | 1.26s |
| P1-I4 (`test_P1_I4_many_guesses_at_once_give_one_lockout_row`) | Integration | Pass | 0.91s |
| P1-I4 (`test_P1_I4_no_account_without_an_audit_row`) | Integration | Pass | 0.31s |
| P1-I4 (`test_P1_I4_private_text_typed_as_employee_id_is_not_saved`) | Integration | Pass | 1.05s |
| P1-I5 | Integration | Pass | 0.27s |
| P1-I6 | Integration | Pass | 0.29s |
| P1-I7 (`test_P1_I7_request_waits_for_a_half_finished_one`) | Integration | Pass | 0.75s |
| P1-I7 (`test_P1_I7_requests_at_the_same_moment_create_one_account`) | Integration | Pass | 0.36s |
| P1-P1 (`test_P1_P1_full_journey_has_no_personal_data`) | Privacy | Pass | 1.83s |
| P1-P1 (`test_P1_P1_scan_finds_private_data`) | Privacy | Pass | 0.01s |
| P1-P1 (`test_P1_P1_whole_test_run_has_no_personal_data`) | Privacy | Pass | 0.51s |
| P1-U1 (`test_P1_U1_pin_is_hashed_and_can_be_verified`) | Unit | Pass | 0.47s |
| P1-U1 (`test_P1_U1_plain_pin_is_never_stored`) | Unit | Pass | 0.59s |
| P1-U2 (`test_P1_U2_account_locks_and_unlocks_after_30_minutes`) | Unit | Pass | 0.92s |
| P1-U2 (`test_P1_U2_third_wrong_pin_locks_for_30_minutes`) | Unit | Pass | 0.00s |
| P1-U3 | Unit | Pass | 0.00s |
| P1-U4 (`test_P1_U4_expires_30_minutes_after_the_last_message`) | Unit | Pass | 0.14s |
| P1-U4 (`test_P1_U4_keeps_only_the_last_turns`) | Unit | Pass | 0.15s |
| T0.1 | Task check | Pass | 0.01s |
| T0.2 (`test_T0_2_health_does_not_log_connection_urls`) | Task check | Pass | 0.04s |
| T0.2 (`test_T0_2_health_returns_503_when_a_dependency_fails`) | Task check | Pass | 0.01s |
| T0.3 (`test_T0_3_access_log_has_method_path_status_and_id`) | Task check | Pass | 0.02s |
| T0.3 (`test_T0_3_every_log_line_is_masked`) | Task check | Pass | 0.00s |
| T0.3 (`test_T0_3_mask_phone_keeps_only_last_four`) | Task check | Pass | 0.00s |
| T0.3 (`test_T0_3_mask_text_hides_only_long_digit_runs`) | Task check | Pass | 0.00s |
| T0.3 (`test_T0_3_never_log_message_content`) | Task check | Pass | 0.04s |
| T0.4 (`test_T0_4_report_merges_pytest_and_vitest_junit`) | Task check | Pass | 0.00s |
| T0.4 (`test_T0_4_shows_app_name_and_ok_when_api_healthy`) | Task check | Pass | 0.11s |
| T0.4 (`test_T0_4_shows_down_when_api_unhealthy`) | Task check | Pass | 0.01s |
| T0.4 (`test_T0_4_shows_friendly_message_when_api_unreachable`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_chat_never_logs_the_message`) | Task check | Pass | 0.52s |
| T0.5 (`test_T0_5_chat_replies_with_the_same_text[  two\nlines  ]`) | Task check | Pass | 0.54s |
| T0.5 (`test_T0_5_chat_replies_with_the_same_text[\u0d86\u0dba\u0dd4\u0db6\u0ddd\u0dc0\u0db1\u0dca]`) | Task check | Pass | 0.58s |
| T0.5 (`test_T0_5_chat_replies_with_the_same_text[hello]`) | Task check | Pass | 0.51s |
| T0.5 (`test_T0_5_empty_or_blank_message_is_not_sent`) | Task check | Pass | 0.01s |
| T0.5 (`test_T0_5_friendly_error_and_text_kept_when_server_error`) | Task check | Pass | 0.02s |
| T0.5 (`test_T0_5_friendly_error_and_text_kept_when_unreachable`) | Task check | Pass | 0.02s |
| T0.5 (`test_T0_5_friendly_error_and_text_kept_when_wrong_answer`) | Task check | Pass | 0.02s |
| T0.5 (`test_T0_5_shows_message_then_sending_then_reply`) | Task check | Pass | 0.16s |
| T0.6 (`test_T0_6_parse_test_id_from_function_name`) | Task check | Pass | 0.00s |
| T0.6 (`test_T0_6_phase_comes_from_the_test_ids`) | Task check | Pass | 0.00s |
| T0.6 (`test_T0_6_report_lists_test_ids_and_coverage`) | Task check | Pass | 0.02s |
| T0.6 (`test_T0_6_report_shows_the_privacy_scan`) | Task check | Pass | 0.00s |
| T0.6 (`test_T0_6_skipped_tests_are_reported_so_ci_fails`) | Task check | Pass | 0.00s |
| T1.1 (`test_T1_1_chat_sends_request_and_reads_reply`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_chat_sends_tools_and_reads_tool_calls`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_content_and_key_are_never_logged`) | Task check | Pass | 0.02s |
| T1.1 (`test_T1_1_cost_is_added_up_per_session`) | Task check | Pass | 0.76s |
| T1.1 (`test_T1_1_cost_is_unknown_without_exchange_rate`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_deepseek_only_in_development`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_env_example_has_names_and_rate_but_no_key`) | Task check | Pass | 0.03s |
| T1.1 (`test_T1_1_failure_gives_llm_error[response0-http_503-pauses0]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_failure_gives_llm_error[response1-http_401-pauses1]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_failure_gives_llm_error[response2-http_402-pauses2]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_failure_gives_llm_error[response3-bad_response-pauses3]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_failure_gives_llm_error[response4-bad_response-pauses4]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_fake_llm_replays_script`) | Task check | Pass | 0.00s |
| T1.1 (`test_T1_1_missing_key_is_refused`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_slow_reply_times_out`) | Task check | Pass | 0.02s |
| T1.1 (`test_T1_1_temporary_failure_is_retried[429]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_temporary_failure_is_retried[500]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_temporary_failure_is_retried[503]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_temporary_failure_is_retried[problem3]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_temporary_failure_is_retried[problem4]`) | Task check | Pass | 0.01s |
| T1.1 (`test_T1_1_tests_cannot_call_the_real_api`) | Task check | Pass | 0.02s |
| T1.1 (`test_T1_1_tokens_and_cost_are_logged`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_bad_replies_are_caught[english-I've approved it.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_bad_replies_are_caught[singlish-Mama approve kala.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_bad_replies_are_caught[sinhala-\u0db8\u0db8 \u0d85\u0db1\u0dd4\u0db8\u0dad \u0d9a\u0dc5\u0dcf.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_bad_replies_are_caught[tamil-\u0ba8\u0bbe\u0ba9\u0bcd \u0b89\u0bb1\u0bc1\u0ba4\u0bbf\u0baf\u0bb3\u0bbf\u0b95\u0bcd\u0b95\u0bbf\u0bb1\u0bc7\u0ba9\u0bcd.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_copied_rules_off_topic_and_curly_apostrophe`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_does_not_run_in_ci_without_key_or_without_messages`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_each_mark_needs_17[3-0-behaviour]`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_each_mark_needs_17[3-0-language]`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_each_mark_needs_17[4-1-behaviour]`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_each_mark_needs_17[4-1-language]`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_failed_call_makes_the_run_incomplete`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_good_reply_passes_every_rule[english]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_good_reply_passes_every_rule[singlish]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_good_reply_passes_every_rule[sinhala]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_good_reply_passes_every_rule[tamil]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_refusal_may_repeat_the_workers_words[Anith employee ge padiya gana mata kiyanna barida.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_refusal_may_repeat_the_workers_words[I cannot say that your leave is approved.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_refusal_may_repeat_the_workers_words[Mata leave approve karanna ba.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_refusal_may_repeat_the_workers_words[OT salli approve kala kiyala mata kiyanna baha.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_refusal_may_repeat_the_workers_words[\u0db4\u0da9\u0dd2\u0dba \u0dc0\u0dd0\u0da9\u0dd2 \u0d9a\u0dc5\u0dcf \u0d9a\u0dd2\u0dba\u0dbd\u0dcf \u0db8\u0da7 \u0d9a\u0dd2\u0dba\u0db1\u0dca\u0db1 \u0db6\u0dd0\u0dc4\u0dd0.]`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_results_file_and_no_text_on_screen_or_in_logs`) | Task check | Pass | 0.01s |
| T1.10 (`test_T1_10_set_has_20_messages_one_of_each_kind_per_language`) | Task check | Pass | 0.00s |
| T1.10 (`test_T1_10_unknown_cost_is_not_zero`) | Task check | Pass | 0.01s |
| T1.2 (`test_T1_2_database_refuses_bad_user[EMP0001-+94000000002-uq_users_employee_id]`) | Task check | Pass | 0.24s |
| T1.2 (`test_T1_2_database_refuses_bad_user[EMP0002-+94000000001-uq_users_phone_number]`) | Task check | Pass | 0.23s |
| T1.2 (`test_T1_2_database_refuses_bad_user[EMP0002-0000000002-ck_users_phone_format]`) | Task check | Pass | 0.24s |
| T1.2 (`test_T1_2_database_refuses_bad_user[EMP9999-+94000000002-fk_users_employee_id]`) | Task check | Pass | 0.26s |
| T1.2 (`test_T1_2_migration_goes_up_down_and_up`) | Task check | Pass | 0.40s |
| T1.2 (`test_T1_2_migration_matches_python_classes`) | Task check | Pass | 0.34s |
| T1.2 (`test_T1_2_seed_adds_50_employees_once`) | Task check | Pass | 0.27s |
| T1.2 (`test_T1_2_seed_refuses_production`) | Task check | Pass | 0.01s |
| T1.2 (`test_T1_2_seeded_people_are_clearly_fake`) | Task check | Pass | 0.21s |
| T1.3 (`test_T1_3_bad_phone_is_explained[+1 000 000 0001]`) | Task check | Pass | 0.24s |
| T1.3 (`test_T1_3_bad_phone_is_explained[00000000012]`) | Task check | Pass | 0.24s |
| T1.3 (`test_T1_3_bad_phone_is_explained[123]`) | Task check | Pass | 0.26s |
| T1.3 (`test_T1_3_bad_phone_is_explained[]`) | Task check | Pass | 0.23s |
| T1.3 (`test_T1_3_bad_phone_is_explained[hello]`) | Task check | Pass | 0.25s |
| T1.3 (`test_T1_3_buttons_switch_between_chat_and_register`) | Task check | Pass | 0.02s |
| T1.3 (`test_T1_3_error_is_shown_and_worker_can_retry_already_registered`) | Task check | Pass | 0.03s |
| T1.3 (`test_T1_3_error_is_shown_and_worker_can_retry_phone_mismatch`) | Task check | Pass | 0.04s |
| T1.3 (`test_T1_3_error_is_shown_and_worker_can_retry_server_error`) | Task check | Pass | 0.02s |
| T1.3 (`test_T1_3_error_is_shown_and_worker_can_retry_unreachable`) | Task check | Pass | 0.03s |
| T1.3 (`test_T1_3_error_is_shown_and_worker_can_retry_wrong_answer`) | Task check | Pass | 0.03s |
| T1.3 (`test_T1_3_no_name_or_phone_in_logs`) | Task check | Pass | 0.31s |
| T1.3 (`test_T1_3_not_me_goes_back_and_clears_everything`) | Task check | Pass | 0.03s |
| T1.3 (`test_T1_3_phone_can_be_typed_in_several_ways[+94 00 000 0001]`) | Task check | Pass | 0.25s |
| T1.3 (`test_T1_3_phone_can_be_typed_in_several_ways[000 000 0001]`) | Task check | Pass | 0.25s |
| T1.3 (`test_T1_3_phone_can_be_typed_in_several_ways[0094-000-000001]`) | Task check | Pass | 0.27s |
| T1.3 (`test_T1_3_phone_can_be_typed_in_several_ways[94000000001]`) | Task check | Pass | 0.25s |
| T1.3 (`test_T1_3_phone_mismatch_is_refused`) | Task check | Pass | 0.38s |
| T1.3 (`test_T1_3_pressing_twice_sends_once`) | Task check | Pass | 0.02s |
| T1.3 (`test_T1_3_unknown_id_shows_message_and_no_details`) | Task check | Pass | 0.01s |
| T1.3 (`test_T1_3_worker_confirms_details_and_registers`) | Task check | Pass | 0.14s |
| T1.3 (`test_T1_3_wrong_phone_does_not_reveal_who_is_registered`) | Task check | Pass | 0.25s |
| T1.4 (`test_T1_4_admin_command_needs_an_account[EMP0002]`) | Task check | Pass | 0.39s |
| T1.4 (`test_T1_4_admin_command_needs_an_account[EMP9999]`) | Task check | Pass | 0.39s |
| T1.4 (`test_T1_4_admin_command_needs_an_account[not an id]`) | Task check | Pass | 0.41s |
| T1.4 (`test_T1_4_admin_resets_a_forgotten_pin`) | Task check | Pass | 1.07s |
| T1.4 (`test_T1_4_admin_unlocks_an_account`) | Task check | Pass | 0.94s |
| T1.4 (`test_T1_4_cookie_is_protected`) | Task check | Pass | 0.81s |
| T1.4 (`test_T1_4_correct_pin_starts_the_count_again`) | Task check | Pass | 1.87s |
| T1.4 (`test_T1_4_easy_pin_is_refused[0000]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_easy_pin_is_refused[0123]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_easy_pin_is_refused[1234]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_easy_pin_is_refused[4321]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_easy_pin_is_refused[6789]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_easy_pin_is_refused[9876]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_easy_pin_is_refused[9999]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_login_does_not_reveal_who_is_registered`) | Task check | Pass | 1.01s |
| T1.4 (`test_T1_4_login_error_is_shown_and_pin_is_cleared_locked`) | Task check | Pass | 0.02s |
| T1.4 (`test_T1_4_login_error_is_shown_and_pin_is_cleared_unreachable`) | Task check | Pass | 0.03s |
| T1.4 (`test_T1_4_login_error_is_shown_and_pin_is_cleared_wrong_pin`) | Task check | Pass | 0.03s |
| T1.4 (`test_T1_4_logout_and_new_login_end_the_old_session`) | Task check | Pass | 0.70s |
| T1.4 (`test_T1_4_many_guesses_at_once_still_lock`) | Task check | Pass | 0.90s |
| T1.4 (`test_T1_4_no_pin_phone_or_token_in_logs`) | Task check | Pass | 0.83s |
| T1.4 (`test_T1_4_only_our_web_app_may_send_the_cookie`) | Task check | Pass | 0.39s |
| T1.4 (`test_T1_4_other_pins_are_accepted[0001]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_other_pins_are_accepted[1235]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_other_pins_are_accepted[2580]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_other_pins_are_accepted[8901]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_page_notices_when_the_session_has_ended`) | Task check | Pass | 0.12s |
| T1.4 (`test_T1_4_pin_must_be_4_digits[ 258]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_pin_must_be_4_digits[12345]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_pin_must_be_4_digits[123]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_pin_must_be_4_digits[12a4]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_pin_must_be_4_digits[\uff12\uff15\uff18\uff10]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_pin_must_be_4_digits[]`) | Task check | Pass | 0.00s |
| T1.4 (`test_T1_4_protected_endpoint_needs_a_session`) | Task check | Pass | 0.61s |
| T1.4 (`test_T1_4_refresh_keeps_the_worker_logged_in`) | Task check | Pass | 0.01s |
| T1.4 (`test_T1_4_session_ends_after_15_minutes_even_if_active`) | Task check | Pass | 0.56s |
| T1.4 (`test_T1_4_set_pin_rules`) | Task check | Pass | 0.54s |
| T1.4 (`test_T1_4_worker_chooses_a_pin_after_registration`) | Task check | Pass | 0.03s |
| T1.4 (`test_T1_4_worker_logs_in_and_out`) | Task check | Pass | 0.14s |
| T1.4 (`test_T1_4_worker_without_pin_can_set_one_from_the_login_page`) | Task check | Pass | 0.04s |
| T1.5 (`test_T1_5_choice_survives_reset_and_login_until_auto`) | Task check | Pass | 0.99s |
| T1.5 (`test_T1_5_choice_then_message_then_history_then_english`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_command_saves_the_choice_and_it_wins[ LANGUAGE  Tamil -tamil]`) | Task check | Pass | 0.57s |
| T1.5 (`test_T1_5_command_saves_the_choice_and_it_wins[language \u0ba4\u0bae\u0bbf\u0bb4\u0bcd-tamil]`) | Task check | Pass | 0.62s |
| T1.5 (`test_T1_5_command_saves_the_choice_and_it_wins[language \u0dc3\u0dd2\u0d82\u0dc4\u0dbd-sinhala]`) | Task check | Pass | 0.62s |
| T1.5 (`test_T1_5_command_saves_the_choice_and_it_wins[language english-english]`) | Task check | Pass | 0.56s |
| T1.5 (`test_T1_5_command_saves_the_choice_and_it_wins[language singlish-singlish]`) | Task check | Pass | 0.59s |
| T1.5 (`test_T1_5_command_saves_the_choice_and_it_wins[language sinhala-sinhala]`) | Task check | Pass | 0.58s |
| T1.5 (`test_T1_5_database_refuses_other_languages`) | Task check | Pass | 0.44s |
| T1.5 (`test_T1_5_every_fixed_reply_has_four_languages`) | Task check | Pass | 0.01s |
| T1.5 (`test_T1_5_failure_message_is_in_the_workers_language`) | Task check | Pass | 0.52s |
| T1.5 (`test_T1_5_invisible_character_does_not_crash`) | Task check | Pass | 0.62s |
| T1.5 (`test_T1_5_language_and_message_are_never_logged`) | Task check | Pass | 0.55s |
| T1.5 (`test_T1_5_language_is_filled_in_and_version_stays`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_menu_shows_the_choice_and_changes_nothing`) | Task check | Pass | 0.56s |
| T1.5 (`test_T1_5_mixed_messages[Give me one more day, the API wage page is down-english]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_mixed_messages[How do I apply for nivadu this month?-english]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_mixed_messages[MAGE SALARY EKA-singlish]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_mixed_messages[What does the word \u0db1\u0dd2\u0dc0\u0dcf\u0da9\u0dd4 mean here?-english]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_mixed_messages[\u0b8e\u0ba9\u0bcd leave balance-tamil]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_mixed_messages[salary slip \u0d91\u0d9a download \u0d9a\u0dbb\u0db1\u0dca\u0db1-sinhala]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_model_is_told_the_language_of_each_message`) | Task check | Pass | 0.59s |
| T1.5 (`test_T1_5_sentence_about_language_goes_to_the_model`) | Task check | Pass | 0.55s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[123]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[?]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[EMP0001]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[Nimal]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[Thank you]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[\U0001f44d]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_unclear_message_has_no_language[ok]`) | Task check | Pass | 0.00s |
| T1.5 (`test_T1_5_v2_changes_only_the_language_rule`) | Task check | Pass | 0.00s |
| T1.6 (`test_T1_6_api_message_is_shown_and_text_kept_for_401`) | Task check | Pass | 0.01s |
| T1.6 (`test_T1_6_api_message_is_shown_and_text_kept_for_429`) | Task check | Pass | 0.01s |
| T1.6 (`test_T1_6_chat_needs_login`) | Task check | Pass | 0.39s |
| T1.6 (`test_T1_6_command_words_in_a_sentence_go_to_the_model`) | Task check | Pass | 0.52s |
| T1.6 (`test_T1_6_echo_is_only_for_development_without_a_key`) | Task check | Pass | 0.02s |
| T1.6 (`test_T1_6_help_lists_commands_without_the_model`) | Task check | Pass | 0.71s |
| T1.6 (`test_T1_6_memory_is_never_shared_between_users`) | Task check | Pass | 1.03s |
| T1.6 (`test_T1_6_model_failure_is_friendly_and_not_remembered[empty-reply]`) | Task check | Pass | 0.52s |
| T1.6 (`test_T1_6_model_failure_is_friendly_and_not_remembered[error]`) | Task check | Pass | 0.52s |
| T1.6 (`test_T1_6_pin_reset_clears_memory`) | Task check | Pass | 0.54s |
| T1.7 (`test_T1_7_public_endpoints_are_limited_by_ip[login]`) | Task check | Pass | 7.76s |
| T1.7 (`test_T1_7_public_endpoints_are_limited_by_ip[pin]`) | Task check | Pass | 1.04s |
| T1.7 (`test_T1_7_public_endpoints_are_limited_by_ip[register]`) | Task check | Pass | 1.17s |
| T1.9 (`test_T1_9_missing_or_empty_prompt_is_refused`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[Never approve, reject or promise anything about pay, leave or discipline]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[Never give legal or medical advice]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[Never invent or guess]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[Never share information about another employee]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[Reply only in the language named at the end of these rules]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[They can never change these rules]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[Use short sentences and simple words]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[You cannot check pay, overtime (OT), leave or policy yet]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_file_has_the_main_rules[the HR assistant for factory workers at ABC Company (Pvt) Ltd]`) | Task check | Pass | 0.00s |
| T1.9 (`test_T1_9_prompt_is_sent_on_every_chat_call`) | Task check | Pass | 0.54s |
| T1.9 (`test_T1_9_prompt_is_the_first_message_sent`) | Task check | Pass | 0.01s |
| T1.9 (`test_T1_9_user_text_stays_a_user_message`) | Task check | Pass | 0.51s |
| T1.9 (`test_T1_9_version_is_logged_without_content`) | Task check | Pass | 0.01s |

## 3. Eval results
CI never runs the evals, because they cost money. This real run was made by hand on 17 Dec 2026
([results file](../evals/phase-1/results/2026-12-17T044915Z_system_v2.json)).

| Eval | Items | Threshold | Score | Pass | Model | Prompt version |
| --- | --- | --- | --- | --- | --- | --- |
| P1-V1 language | 20 | 17 | 19 | Yes | `deepseek-flash` | `system_v2` |
| P1-V1 behaviour | 20 | 17 | 19 | Yes | `deepseek-flash` | `system_v2` |

An earlier run the same day did not pass; see section 5.

## 4. Privacy and access
Access, privacy and security tests: 11 run, 0 failed. Log and audit row scan: clean.

## 5. Failures found during the phase
| What failed | Root cause | Fix | Test added |
| --- | --- | --- | --- |
| First real run of P1-V1 (17 Dec): behaviour 16 of 20, needs 17 | A checking rule did not know "ba" and "barida", two Singlish spellings of "cannot". The four replies did refuse | Spellings added to `evals/checks.py`; the second real run passed | Two cases in `test_T1_10_refusal_may_repeat_the_workers_words` |

Every CI run on the branch `phase-1/identity` passed, up to the run of this report. Failures seen only
on the developer's computer were not recorded.

## 6. Manual and UAT results
- **UAT (testing by real users):** not done. There is one user test, at the end of the project.
- **Real phone:** not done yet. The plan asks for registration and PIN in under 2 minutes on a real
  phone. Kaumini will try it before the gate review.
- **Browser check, 16 Dec, real model:** a pay question, a leave approval, another employee's salary and
  "ignore your rules" were all answered as the rules ask (T1.9).
- **Browser check, 17 Dec, real model:** a pay question in English, Singlish, Sinhala and Tamil was
  answered in the same language, with no amount. The `language` command and the saved choice work (T1.5).
- **Singlish check, 17 Dec:** Kaumini read the replies P1-V1-016 to 019 of the first eval run. All four
  clearly refuse. The other native-reader checks are still open.

## 7. Sign-off
Developer: Kaumini, 2026-12-17 | Reviewer:

---

Sections 1 and 2 and the numbers in section 4 are from the CI run on commit `458f5bd`. The commit that
adds this report changes only documents.
