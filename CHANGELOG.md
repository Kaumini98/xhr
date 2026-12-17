# Changelog

Important changes to XHR, newest first. Task IDs are in brackets.

## Unreleased - Phase 2: HR self-service tools

### Added
- Data model with a diagram of all tables, and which tables answer which worker question
  (T2.1, [docs/data-model.md](docs/data-model.md),
  [decision 0010](docs/decisions/0010-pay-rules-and-fake-data.md))
- Database tables for shifts, roster, attendance, leave, OT, payroll, payslips, EPF/ETF and
  EPF opening balances. The database refuses wrong OT, EPF and ETF amounts (T2.2)
- `make generate`: 2,000 fake employees in 10 sections, with 6 months of shifts, attendance, leave, OT and
  payslips that agree with each other, and ETF opening balances. The dates fit today, or the day in
  `AS_OF=YYYY-MM-DD` (T2.3,
  [decision 0010](docs/decisions/0010-pay-rules-and-fake-data.md))
- `HRSystem`: the one interface for reading HR data, with a PostgreSQL adapter. Contract tests check
  every adapter in the same way. Months that are not published yet stay hidden (T2.4)
- One rule for dates and times: days are days in Sri Lanka, moments are stored in UTC. The login page
  shows Sri Lankan time on every computer (T2.4, [docs/data-model.md](docs/data-model.md))
- The first four HR tools: payslip, explained deductions, leave balance and OT summary. Without data they
  say "not available yet" and never estimate. They are not connected to the chat yet (T2.5a)
- The last three HR tools: attendance, shift roster ("tomorrow", "next week" or a date) and EPF/ETF
  balance. A day that is not planned yet is never called free (T2.5b)
- Access control: a tool answers only about the worker who logged in with a PIN, and every call is in the
  audit log with the tool name. The API uses its own database role, and PostgreSQL hides the pay and HR
  rows of everyone else (T2.6, [decision 0011](docs/decisions/0011-access-control.md)).
  **Change your `.env` before `make up`:** see "Moving an older `.env`" in the [README](README.md)

## Unreleased - Phase 1: Identity and secure conversation

### Added
- `LLMClient`: one way to call the language model, with a timeout, retries and a log line for
  tokens and cost in LKR; `FakeLLM` for tests (T1.1,
  [decision 0004](docs/decisions/0004-deepseek-for-development.md))
- Database tables for companies, sections, employees and users, with Alembic migrations
  (`make migrate`) and 50 fake employees (`make seed`) (T1.2)
- Registration: look up an Employee ID, confirm it is you and enter your phone number
  (T1.3, [decision 0005](docs/decisions/0005-registration-rules.md))
- PIN, login and 15-minute sessions; 3 wrong PINs lock an account for 30 minutes;
  `make unlock` and `make reset-pin` for admins
  (T1.4, [decision 0006](docs/decisions/0006-pin-and-sessions.md))
- Conversation memory: the last 10 turns, deleted after 30 minutes; `reset` and `help` commands
  (T1.6, [decision 0007](docs/decisions/0007-memory-and-rate-limits.md))
- Rate limits: 20 chat messages a minute per worker; 60 requests a minute per IP address for
  lookup, register, PIN and login (T1.7)
- Audit log: registration, PIN, login, lockout, unlock, reset and logout each add a row that
  cannot be changed or removed (T1.8, [decision 0008](docs/decisions/0008-audit-log.md))
- System prompt v1: the rules XHR sends to the model on every call. Each LLM log line has
  `prompt_version` (T1.9)
- Four languages: XHR replies in Sinhala, Tamil, English or Singlish, to match each message. The
  `language` command sets a fixed one. System prompt v2
  (T1.5, [decision 0009](docs/decisions/0009-languages.md))
- `make eval PHASE=1`: asks the real model 20 test messages and marks the replies. It costs money
  and never runs in `make test` or CI (T1.10)
- The log shows what each login session has cost until now, in LKR (`session_cost_lkr`), without
  saying whose session it is (T1.1)

### Changed
- CI names the test report after the newest phase in the test IDs, instead of always "Phase 0"
- `.env.example` has a planning rate of 335 LKR for one USD, so the logs can show the cost in LKR
  (T1.1, [decision 0004](docs/decisions/0004-deepseek-for-development.md))
- The fake company is now called "ABC Company (Pvt) Ltd", as in the system prompt (T1.9)
- Coverage now counts code that runs after a database call; it was reported as untested (T1.9)
- The chat needs a login, and uses the real model when `LLM_API_KEY` is set (T1.6)
- `httpx` is now installed with the app, not only for tests (T1.1)
- `make up` creates or updates the database tables before the API starts (T1.3)
- The access log shows the path pattern, never what a user typed in the path (T1.3)
- Dates are masked in the logs, because they can be a date of birth (T1.8)

## Unreleased - Phase 0: Foundations

### Added
- Repository layout, Python tooling, Makefile and pre-commit hooks (T0.1)
- Docker Compose stack with the API, PostgreSQL 16 and Redis 7; `/health` checks each one (T0.2)
- REST API under `/api/v1`: one error format, request IDs, CORS, request size limit and
  masked logs (T0.3)
- React web app that shows the API health, started by Docker Compose (T0.4)
- Echo chat: `POST /api/v1/chat` and a chat page; browser test with Playwright (T0.5)
- CI pipeline with a test report by test ID (T0.6); web checks added in T0.4
- README, templates, decision records and handoff documents (T0.7)

### Changed
- Valkey 8.1.13 (BSD) replaces the `redis:7` image, whose licence changed; names and settings
  stay the same ([decision 0003](docs/decisions/0003-indirect-and-tool-licences.md))
- XHR is now a web app instead of a WhatsApp assistant
  ([decision 0001](docs/decisions/0001-remove-whatsapp-move-to-web-app.md))

### Removed
- WhatsApp webhook (old T0.3, PR #4), closed without merging
- Voice in and voice out, from the project scope
