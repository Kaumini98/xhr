.PHONY: help install up down test lint format

help: ## Show the available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

install: ## Install dependencies and the git pre-commit hook
	uv sync
	uv run pre-commit install

up: ## Start the stack (Docker Compose comes in T0.2)
	@echo "make up: added in T0.2"

down: ## Stop the stack (Docker Compose comes in T0.2)
	@echo "make down: added in T0.2"

test: ## Run all tests with coverage
	uv run pytest --cov=app --cov-report=term-missing

lint: ## Check style, formatting and types
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

format: ## Auto-fix style and formatting
	uv run ruff check --fix .
	uv run ruff format .
