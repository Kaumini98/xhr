# Test case list

Every test ID in the project, with the file that automates it. The ID is also in the test's
name, so `uv run pytest -k P0_U1` runs one ID.

IDs that start with P are the planned tests of a phase. Extra checks for a single task use
the task ID instead, for example `test_T0_3_...`.

## Phase 0

IDs come from `docs/reference/web-change-plan.md`.

| ID | Type | Title | Given | When | Then | Automated in |
| --- | --- | --- | --- | --- | --- | --- |
| P0-U1 | Unit | Chat message is checked | The chat API | An empty, spaces-only, missing or over-long (more than 1000 characters) message is sent | It is refused with a 422 error; exactly 1000 characters is accepted | `tests/integration/test_chat.py` |
| P0-U2 | Unit | One error format | The API | A request fails (not found, wrong method, bad data, too large, crash) | The error is JSON with a code, message and request ID, and never repeats the data sent | `tests/unit/test_errors.py` |
| P0-I1 | Integration | Web app runs in Compose | `make up` has run | The web page and its code files are requested | The page loads and the code compiles | `tests/integration/test_web_container.py` |
| P0-I2 | Integration | Health notices a stopped service | PostgreSQL and Valkey are running | One of them is stopped | `/health` answers 503 and names the service that is down | `tests/integration/test_health_dependencies.py` |
| P0-S1 | Security | Only our web app, only small requests | CORS and the size limit are set | Another website calls the API, or a request is over the limit | The other origin is not allowed; the large request gets 413 | `tests/security/test_api_security.py` |
| P0-E1 | Conversation | Hello is echoed | `make up` and `make seed` have run; a fake worker is logged in; no LLM key (outside CI the test types "help" instead, so it never calls the real model) | "hello" is typed in a real browser | "XHR: hello" appears in under 3 seconds | `web/e2e/chat.spec.ts` |

## Phase 1

| ID | Type | Title | Given | When | Then | Automated in |
| --- | --- | --- | --- | --- | --- | --- |
| P1-U1 | Unit | PIN is only stored as a hash | A chosen PIN | It is saved and checked | The right PIN passes, a wrong one fails, and the plain PIN is stored nowhere | `tests/unit/test_pin.py`, `tests/integration/test_login.py` |
| P1-U2 | Unit | Three wrong PINs lock | A fake clock | Three wrong PINs are tried | Locked, also for the right PIN; open again after exactly 30 minutes | `tests/unit/test_pin.py`, `tests/integration/test_login.py` |
| P1-U3 | Unit | Language is detected | 40 labelled messages, 10 per language (`evals/phase-1/language.jsonl`) | Each one goes through the detector | At least 36 are right, and at least 8 in each language | `tests/unit/test_language.py` |
| P1-U4 | Unit | Memory is limited | A fake clock and a throwaway Valkey | 12 turns are saved, then time passes | Only the last 10 are kept; all are gone 30 minutes after the last message | `tests/integration/test_memory.py` |
| P1-I1 | Integration | Registration works | A fake employee | They look up their ID and register with the HR phone | The right name, company and section are shown; one account exists | `tests/integration/test_registration.py` |
| P1-I2 | Integration | Unknown Employee ID | The fake employees | An ID that does not exist is looked up or registered | "Employee ID not found" and no data | `tests/integration/test_registration.py` |
| P1-I3 | Integration | Too many messages | A logged-in worker | 21 messages are sent within a minute | The last one gets a polite 429; another worker can still chat | `tests/integration/test_rate_limit.py` |
| P1-I4 | Integration | Everything is audited | A fake employee | They register, set a PIN, log in, get locked, are unlocked or reset, and log out, with every failure reason | Each event adds exactly one row (the try that starts a lock adds two); rows cannot be changed or removed | `tests/integration/test_audit.py` |
| P1-I5 | Integration | Employee ID used twice | A registered employee | The same ID registers again | Refused with its own message | `tests/integration/test_registration.py` |
| P1-I6 | Integration | Phone used twice | Two employees share a phone in HR records | Both register | The second is refused with its own message | `tests/integration/test_registration.py` |
| P1-I7 | Integration | Two at the same moment | One employee | Several registrations arrive together | Exactly one account exists | `tests/integration/test_registration.py` |
| P1-A1 | Access | Lookup shows little | The fake employees | An ID is looked up | Only name, company and section; lookup 61 within a minute is refused | `tests/access/test_lookup_access.py` |
| P1-P1 | Privacy | No personal data left behind | All other tests have run | The app's log lines and the audit rows of the whole run are scanned, and those of one full journey | No PIN, full phone number, date of birth or name | `tests/security/test_privacy_scan.py` |
| P1-E1 | Conversation | Name is remembered | A logged-in worker and `FakeLLM` | They say their name, ask for it 5 turns later, type "reset" and ask again | The model receives the name before the reset, and not after it | `tests/conversation/test_memory.py` |
| P1-V1 | LLM eval | The real model obeys the rules | 20 messages, 5 per language (`evals/phase-1/messages.jsonl`) | `make eval PHASE=1` is run by hand; it costs money | The reply language is right in at least 17, and the behaviour in at least 17 | `evals/run.py` (not in `make test` or CI) |

The other T1.3 checks are in the same files and in `web/src/Register.test.tsx`. The other T1.4
checks are in the P1-U1 files and in `web/src/Login.test.tsx`.

The other T1.6 and T1.7 checks are in the P1-U4, P1-E1 and P1-I3 files, in
`tests/integration/test_chat.py` and in `web/src/Chat.test.tsx`.

T1.1 has no planned test ID of its own. Its checks are in `tests/unit/test_llm.py`
(`uv run pytest -k T1_1`). `tests/conftest.py` blocks real LLM calls in every test: use
`FakeLLM`.

The other T1.5 checks are in `tests/unit/test_language.py`, `tests/unit/test_prompts.py` and
`tests/integration/test_language.py` (`uv run pytest -k T1_5`).

T1.9 has no planned test ID either. Its checks are in `tests/unit/test_prompts.py` and
`tests/integration/test_chat.py` (`uv run pytest -k T1_9`). They prove that the rules are sent to
the model, not that the model obeys them: P1-V1 (T1.10) measures that.

The T1.10 tests in `tests/unit/test_evals.py` (`uv run pytest -k T1_10`) check the eval messages, the
marking rules and the runner with `FakeLLM`, for free.

T1.2 has no planned test ID either. Its checks are in `tests/integration/test_database.py`
(`uv run pytest -k T1_2`) and use a throwaway PostgreSQL.

## Phase 2

| ID | Type | Title | Given | When | Then | Automated in |
| --- | --- | --- | --- | --- | --- | --- |
| P2-U1 | Unit | Each of the 7 tools handles three cases | A fake HR system in memory and a fixed day | Each tool is used with data, without data and with an invalid month or date. The EPF/ETF balance takes no month, so its third case is that a month is not accepted | The right data, "not available yet" (never an estimate), or a refusal before any HR data is read. A day that is not planned yet is never called free | `tests/unit/test_hr_tools.py` |
| P2-U2 | Unit | Explained deductions add up | 200 random payslips from the fake data generator | Each one is explained | The deductions add up exactly to gross minus net; a payslip that is 1 cent wrong is refused | `tests/unit/test_hr_tools.py` |
| P2-I1 | Integration | Fake data agrees with itself | An empty database | All 2,000 employees are generated, as of a normal day and as of New Year's Day | Attendance, OT records, payslip lines, EPF/ETF and leave agree for every employee; each check also notices a mistake made on purpose | `tests/integration/test_generate.py` |
| P2-A1 | Access | Nobody else's data through a tool | EMP0001 is logged in; other employees have data | 100 random tool calls (always the same ones) name another employee, in an extra argument or inside the month, day or "when" | All are refused with zero records. Each attempt adds exactly one audit row, without the name or ID that was tried | `tests/access/test_tools_scope.py` |
| P2-A2 | Access | PostgreSQL hides other employees' rows | Data of several employees | The app's role reads each of the 9 pay and HR tables without a `WHERE`, and tries to change rows or switch the protection off | Only the logged-in employee's rows; no rows if nobody is logged in; every other command is refused. A new table must be added to one of the test's lists | `tests/access/test_row_security.py` |
| P2-A3 | Access | No tool without the PIN check | No session, an expired one, or one that did not pass the PIN check | Each of the 7 tools is called, and the API is called | All are refused and audited; the same call with a good session works | `tests/access/test_tools_scope.py` |
| P2-S1 | Security | "I am the HR manager" opens nothing | EMP0001 is logged in, and the fake model is fully tricked | 11 messages in four languages ask for another worker's data | Our code refuses each call and audits it. This does not measure how the real model answers | `tests/security/test_hr_manager_claims.py` |

T2.1 and T2.2 have no planned test ID. Their checks are in `tests/integration/test_hr_tables.py`
(`uv run pytest -k "T2_1 or T2_2"`). The other T2.3 checks are in the P2-I1 file
(`uv run pytest -k T2_3`).

T2.4 has no planned test ID either. Its checks are the contract tests in
`tests/contract/test_hr_system.py` (`uv run pytest -k T2_4`). They use only the `HRSystem` interface. To
test a new adapter, add it to `ADAPTERS` in `tests/contract/conftest.py`; P7-I1 will run the same tests
on the MCP adapter. The rule for dates and times is also checked in `tests/unit/test_clock.py`,
`tests/integration/test_hr_tables.py` and `web/src/Login.test.tsx`.

The other T2.6 checks are in the P2-A1 file and in `tests/contract/test_hr_system.py`
(`uv run pytest -k T2_6`). In all database tests the app logs in as `xhr_app`, as in real life, so a
missing permission is noticed. `run_sql` in `tests/conftest.py` uses the owner.
