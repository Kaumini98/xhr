# XHR – web HR assistant (company confidential)

Specs: docs/reference/Plan.pdf, Phases.pdf, Templates.pdf. Read the relevant phase before planning.
docs/reference/web-change-plan.md overrides Phases.pdf and Plan.pdf where they differ.

## About me
I am a beginner programmer. Explain what you do in simple words, and explain new files after creating them.

## Stack
- Backend: Python 3.12 (managed with uv), FastAPI REST API under /api/v1, Pydantic v2, PostgreSQL 16, Valkey 8.1 (BSD replacement for Redis; the service and REDIS_* names stay "redis").
- Frontend: React + TypeScript + Vite in web/, ESLint, Prettier, Vitest, Playwright for browser tests.
- Docker Compose, GitHub Actions, pytest.
- No WhatsApp and no speech (voice in/out): both are removed from scope.

- LLM: DeepSeek for development only (synthetic data), always through `LLMClient` in app/core/llm.py. Review before any pilot with real data (decision 0004).

## Agreements with my senior (2026-12-16; details at the top of web-change-plan.md)
- 3 weeks: week 1 = Phases 1-2, week 2 = Phases 3-4, week 3 = Phases 5-7 + handover.
- One PR per phase, one gate review per week, eval sets of 20 items, one user test at the end. All automatic tests and privacy checks stay.
- Four languages: Sinhala, Tamil, English and Singlish (T1.5, decision 0009, 2026-12-17). Replies match the worker; web pages stay in English.
- PIN after registration. Lookup shows name, company and section only (one company, several sections).
- Phone must match HR records and not be already used. Staff accounts are created by an admin.

## Rules
- Work only on the task ID I give you. Do not start later-phase features.
- Every test function includes its test ID: e.g. `def test_P0_U2_error_has_request_id()`.
- Synthetic data only. Never log PINs, full phone numbers, NIC, bank accounts or pay amounts (mask them).
- Secrets only in `.env`; commit `.env.example` with names, no real values. `.env` must be in .gitignore.
- ruff for lint/format, mypy on app/core and app/tools, type hints on public functions.
- New dependency: pin the version, permissive licence only (MIT/Apache-2.0/BSD), and tell me why.
- Keep changes small (under ~400 lines per task).
- Commit messages: Conventional Commits (feat:, fix:, test:, docs:, chore:, ci:).
- Normal tests never call the real LLM API: use `FakeLLM`. Never log message content, only counts, model, timing and cost.
- Run `make lint` and `make test` before saying a task is done.
