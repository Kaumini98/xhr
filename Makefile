.PHONY: help install up down test lint format

help: ## Show the available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

install: ## Install dependencies and the git pre-commit hook
	uv sync
	uv run pre-commit install

.env: ## Create .env from .env.example if it does not exist yet
	cp .env.example .env

up: .env ## Start API, PostgreSQL and Redis; wait until all are healthy
	docker compose up --build --detach --wait

down: ## Stop the stack (data is kept; add -v by hand to delete it)
	docker compose down

test: ## Run all tests with coverage (CI adds extra options via PYTEST_ARGS)
	uv run pytest --cov=app --cov-report=term-missing $(PYTEST_ARGS)

lint: ## Check style, formatting and types
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

format: ## Auto-fix style and formatting
	uv run ruff check --fix .
	uv run ruff format .
