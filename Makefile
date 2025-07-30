# Use uv run for all Python commands
PYTHON := uv run

.PHONY: help test test-unit test-integration test-benchmark test-watch test-fast test-parallel test-failed-first coverage-report lint format typecheck atomic-lint type-check type-check-strict validate pre-commit-install pre-commit-run install-dev clean quality-check ci docker-build docker-up docker-down docker-test docker-shell db-up db-down db-reset migrate migration db-shell

help:
	@echo "Available commands:"
	@echo "  make install-dev    - Install development dependencies"
	@echo "  make test          - Run all tests"
	@echo "  make test-unit     - Run unit tests only"
	@echo "  make test-integration - Run integration tests only"
	@echo "  make test-watch    - Run tests in watch mode"
	@echo "  make test-fast     - Run tests with minimal output for quick feedback"
	@echo "  make test-parallel - Run tests in parallel (requires pytest-xdist)"
	@echo "  make test-failed-first - Run previously failed tests first"
	@echo "  make test-benchmark - Run performance benchmarks without coverage"
	@echo "  make coverage-report - Generate and open HTML coverage report"
	@echo "  make lint          - Run linting checks"
	@echo "  make format        - Format code"
	@echo "  make typecheck     - Run type checking (alias for type-check)"
	@echo "  make type-check    - Run MyPy type checking"
	@echo "  make type-check-strict - Run MyPy with stricter settings"
	@echo "  make atomic-lint   - Run atomic architecture linter"
	@echo "  make validate      - Run architecture validation"
	@echo "  make pre-commit-install - Install pre-commit hooks"
	@echo "  make pre-commit-run - Run all pre-commit hooks"
	@echo "  make quality-check - Run all quality checks (lint, type-check, atomic-lint)"
	@echo "  make ci            - Run all CI checks locally"
	@echo "  make clean         - Clean temporary files"
	@echo ""
	@echo "Docker commands:"
	@echo "  make docker-build  - Build Docker images"
	@echo "  make docker-up     - Start all services"
	@echo "  make docker-down   - Stop all services"
	@echo "  make docker-test   - Run tests in Docker"
	@echo "  make docker-shell  - Open shell in app container"
	@echo ""
	@echo "Database commands:"
	@echo "  make db-up         - Start PostgreSQL database only"
	@echo "  make db-down       - Stop PostgreSQL database"
	@echo "  make db-reset      - Reset database (drop data, restart, migrate)"
	@echo "  make migrate       - Run database migrations"
	@echo "  make migration msg=\"description\" - Create new migration"
	@echo "  make db-shell      - Open PostgreSQL shell"

install-dev:
	uv sync --extra dev --extra test
	$(PYTHON) -m pre_commit install

test:
	$(PYTHON) pytest

test-unit:
	$(PYTHON) pytest -m unit --cov-fail-under=0

test-integration:
	$(PYTHON) pytest -m integration --cov-fail-under=0

test-watch:
	$(PYTHON) pytest-watch -- -vv

test-fast:
	$(PYTHON) pytest -q --tb=short --no-header --no-summary -m "not slow"

test-parallel:
	@if $(PYTHON) -c "import pytest_xdist" 2>/dev/null; then \
		$(PYTHON) pytest -n auto --dist loadscope; \
	else \
		echo "pytest-xdist not installed. Install with: uv pip install pytest-xdist"; \
		echo "Running tests without parallelization..."; \
		$(PYTHON) pytest; \
	fi

test-failed-first:
	$(PYTHON) pytest --failed-first --last-failed-no-failures all

test-benchmark:
	$(PYTHON) pytest tests/test_performance_benchmarks.py \
		--benchmark-only \
		--benchmark-json=benchmark.json \
		--benchmark-min-rounds=5 \
		--benchmark-autosave \
		--no-cov

coverage-report:
	$(PYTHON) pytest --cov=app --cov-report=html --cov-report=term
	@echo "Opening coverage report..."
	@if command -v open >/dev/null 2>&1; then \
		open htmlcov/index.html; \
	elif command -v xdg-open >/dev/null 2>&1; then \
		xdg-open htmlcov/index.html; \
	else \
		echo "Coverage report generated at htmlcov/index.html"; \
	fi

lint:
	$(PYTHON) ruff check .

format:
	$(PYTHON) ruff format .

typecheck:
	$(PYTHON) mypy app

type-check:
	$(PYTHON) mypy app tools

type-check-strict:
	$(PYTHON) mypy app tools --strict --warn-return-any --disallow-any-explicit

atomic-lint:
	$(PYTHON) -m tools.linters.cli app

validate:
	$(PYTHON) -m pattern_stack.cli.validate --verbose

pre-commit-install:
	$(PYTHON) -m pre_commit install
	@echo "Pre-commit hooks installed successfully!"

pre-commit-run:
	$(PYTHON) -m pre_commit run --all-files

quality-check: lint type-check atomic-lint
	@echo "All quality checks passed!"

ci: lint type-check validate test
	@echo "All CI checks passed!"

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".coverage" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +

# Docker commands
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d
	@echo "Waiting for services to be ready..."
	@sleep 3
	@echo "Services are running!"
	@echo "  - App: http://localhost:8000"
	@echo "  - PostgreSQL: localhost:5432"
	@echo "  - Redis: localhost:6379"

docker-down:
	docker-compose down

docker-test:
	docker-compose run --rm app uv run pytest

docker-shell:
	docker-compose run --rm app /bin/bash

# Database-specific commands
db-up:
	docker-compose up -d postgres
	@echo "Waiting for PostgreSQL to be ready..."
	@sleep 3
	@echo "PostgreSQL is running on localhost:5432"

db-down:
	docker-compose stop postgres

db-reset: db-down
	docker-compose down -v
	$(MAKE) db-up
	@sleep 3
	$(MAKE) migrate

migrate:
	$(PYTHON) alembic upgrade head

migration:
	@if [ -z "$(msg)" ]; then \
		echo "Error: Please provide a migration message. Usage: make migration msg=\"your message\""; \
		exit 1; \
	fi
	$(PYTHON) alembic revision --autogenerate -m "$(msg)"

db-shell:
	docker-compose exec postgres psql -U fantasy_user -d fantasy_basketball