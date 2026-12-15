.PHONY: help install up down test lint format py-test web-install web-lint web-test web-format

help: ## Show the available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

install: web-install ## Install dependencies (Python and web) and the git pre-commit hook
	uv sync
	uv run pre-commit install

.env: ## Create .env from .env.example if it does not exist yet
	cp .env.example .env

up: .env ## Start web app, API, PostgreSQL and Redis; wait until all are healthy
	docker compose up --build --detach --wait

down: ## Stop the stack (data is kept; add -v by hand to delete it)
	docker compose down

test: web-test py-test ## Run all tests: web app (Vitest) and Python (pytest)

py-test: ## Python: run pytest with coverage (CI adds extra options via PYTEST_ARGS)
	uv run pytest --cov=app --cov-report=term-missing $(PYTEST_ARGS)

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
