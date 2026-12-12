# XHR – WhatsApp HR assistant (company confidential)

Specs: docs/reference/Plan.pdf, Phases.pdf, Templates.pdf. Read the relevant phase before planning.

## About me
I am a beginner programmer. Explain what you do in simple words, and explain new files after creating them.

## Stack
Python 3.12 (managed with uv), FastAPI, Pydantic v2, PostgreSQL 16, Redis 7, Docker Compose, GitHub Actions, pytest.

## Rules
- Work only on the task ID I give you. Do not start later-phase features.
- Every test function includes its test ID: e.g. `def test_P0_U1_valid_signature_accepted()`.
- Synthetic data only. Never log PINs, full phone numbers, NIC, bank accounts or pay amounts (mask them).
- Secrets only in `.env`; commit `.env.example` with names, no real values. `.env` must be in .gitignore.
- ruff for lint/format, mypy on app/core, app/tools and app/channel, type hints on public functions.
- New dependency: pin the version, permissive licence only (MIT/Apache-2.0/BSD), and tell me why.
- Keep changes small (under ~400 lines per task).
- Commit messages: Conventional Commits (feat:, fix:, test:, docs:, chore:, ci:).
- Run `make lint` and `make test` before saying a task is done.