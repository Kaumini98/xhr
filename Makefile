.PHONY: help install up down migrate seed generate unlock reset-pin test lint format py-test eval web-install web-lint web-test web-format web-e2e e2e-install

help: ## Show the available commands
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

install: web-install ## Install dependencies (Python and web) and the git pre-commit hook
	uv sync
	uv run pre-commit install

.env: ## Create .env from .env.example if it does not exist yet
	cp .env.example .env

up: .env ## Start web app, API, PostgreSQL and Valkey; wait until all are healthy
	docker compose up --build --detach --wait

down: ## Stop the stack (data is kept; add -v by hand to delete it)
	docker compose down

migrate: ## Create or update the database tables (run `make up` first)
	uv run alembic upgrade head
	uv run python -m app.db_role

seed: ## Add 50 fake employees to the database (run `make migrate` first)
	uv run python -m tools.seed_employees

generate: ## REPLACE all time, leave and pay data with fresh fake data; optional AS_OF=YYYY-MM-DD
	uv run python -m data.generate $(if $(AS_OF),--as-of "$(AS_OF)")

unlock: ## Admin: unlock an account after 3 wrong PINs, e.g. make unlock ID=EMP0001
	docker compose exec api python -m app.admin unlock "$(ID)"

reset-pin: ## Admin: remove a forgotten PIN, e.g. make reset-pin ID=EMP0001
	docker compose exec api python -m app.admin reset-pin "$(ID)"

test: web-test py-test web-e2e ## Run all tests: Vitest, pytest and the browser test (Playwright)

py-test: ## Python: run pytest with coverage (CI adds extra options via PYTEST_ARGS)
	uv run pytest --cov=app --cov-report=term-missing $(PYTEST_ARGS)

eval: ## Ask the real model the eval messages; COSTS MONEY, e.g. make eval PHASE=1
	uv run python -m evals.run --phase "$(PHASE)"

lint: web-lint ## Check style, formatting and types (Python and web)
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

format: web-format ## Auto-fix style and formatting (Python and web)
	uv run ruff check --fix .
	uv run ruff format .

# --- Web app (web/) - needs Node.js 22 and npm -------------------------------

web-install: ## Install the web app's packages exactly as in package-lock.json
	cd web && npm ci

web-lint: ## Web: ESLint, Prettier check and TypeScript type check
	cd web && npm run lint

web-test: ## Web: run Vitest tests (CI adds extra options via VITEST_ARGS)
	cd web && npm test -- $(VITEST_ARGS)

web-format: ## Web: auto-fix formatting and lint issues
	cd web && npm run format

e2e-install: ## Web: download the test browser for Playwright (needed once)
	cd web && npx playwright install chromium

web-e2e: ## Web: run browser tests; skipped if the stack is not running (CI uses E2E_ARGS)
	cd web && npm run e2e -- $(E2E_ARGS)
