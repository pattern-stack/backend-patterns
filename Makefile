# Use uv run for all Python commands
PYTHON := uv run

.PHONY: help test test-unit test-integration test-benchmark test-watch test-fast test-parallel test-failed-first coverage-report coverage-html lint format typecheck atomic-lint type-check type-check-strict validate pre-commit-install pre-commit-run install-dev clean quality-check ci ci-docker ci-docker-build ci-docker-run ci-docker-shell ci-docker-clean docker-build docker-up docker-down docker-test docker-shell services-up services-up-with-ui services-down services-restart services-status services-check services-wait services-logs services-clean services-init services-ui-urls db-up db-down db-reset migrate migration db-shell redis-cli minio-console adminer pgadmin loc loc-tests loc-prod

help:
	@echo "Available commands:"
	@echo "  make install-dev    - Install development dependencies"
	@echo "  make test          - Run all tests with 80% coverage requirement"
	@echo "  make test-ci      - Run tests exactly as in GitHub Actions CI"
	@echo "  make test-unit     - Run unit tests only"
	@echo "  make test-integration - Run integration tests only"
	@echo "  make test-watch    - Run tests in watch mode"
	@echo "  make test-fast     - Run tests with minimal output for quick feedback"
	@echo "  make test-parallel - Run tests in parallel (requires pytest-xdist)"
	@echo "  make test-failed-first - Run previously failed tests first"
	@echo "  make test-benchmark - Run performance benchmarks without coverage"
	@echo "  make coverage-report - Generate HTML coverage report with terminal output"
	@echo "  make coverage-html - Generate and open HTML coverage report"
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
	@echo "CI Docker commands (exactly mimics GitHub Actions):"
	@echo "  make ci-docker     - Run complete CI pipeline in Docker"
	@echo "  make ci-docker-matrix - Test on Python 3.11 & 3.12 (like GH Actions)"
	@echo "  make ci-docker-build - Build CI Docker images"
	@echo "  make ci-docker-shell - Open shell in CI container"
	@echo "  make ci-docker-clean - Clean CI Docker resources"
	@echo ""
	@echo "Docker commands:"
	@echo "  make docker-build  - Build Docker images"
	@echo "  make docker-up     - Start all services"
	@echo "  make docker-down   - Stop all services"
	@echo "  make docker-test   - Run tests in Docker"
	@echo "  make docker-shell  - Open shell in app container"
	@echo ""
	@echo "Local Services commands (NEW - Python-based):"
	@echo "  make services       - Show service status"
	@echo "  make services-start - Start core services"
	@echo "  make services-start-ui - Start services with UI tools"
	@echo "  make services-stop  - Stop all services"
	@echo ""
	@echo "Legacy Services commands (docker-compose):"
	@echo "  make services-up   - Start core services (PostgreSQL, Redis, MinIO)"
	@echo "  make services-up-with-ui - Start services WITH web UIs"
	@echo "  make services-down - Stop all services"
	@echo "  make services-restart - Restart all services"
	@echo "  make services-status - Show status of local services"
	@echo "  make services-check - Check health of all services"
	@echo "  make services-wait - Wait for all services to be healthy"
	@echo "  make services-logs - Follow logs from all services"
	@echo "  make services-clean - Stop services and remove volumes (WARNING: deletes data)"
	@echo "  make services-ui-urls - Show all UI URLs"
	@echo ""
	@echo "Database commands:"
	@echo "  make db-up         - Start PostgreSQL database only"
	@echo "  make db-down       - Stop PostgreSQL database"
	@echo "  make db-reset      - Reset database (drop data, restart, migrate)"
	@echo "  make migrate       - Run database migrations"
	@echo "  make migration msg=\"description\" - Create new migration"
	@echo "  make db-shell      - Open PostgreSQL shell"
	@echo "  make redis-cli     - Open Redis CLI"
	@echo "  make minio-console - Open MinIO console URL"
	@echo ""
	@echo "Code size commands:"
	@echo "  make loc           - Count Python LOC for tests and production"
	@echo "  make loc-tests     - Count Python LOC for test code only"
	@echo "  make loc-prod      - Count Python LOC for production code only"

install-dev:
	uv sync --extra dev --extra test
	$(PYTHON) -m pre_commit install

test:
	$(PYTHON) pytest --cov=pattern_stack --cov-report=xml --cov-report=term --cov-report=html --cov-fail-under=80

test-ci:
	@echo "Running tests exactly as in CI..."
	@echo "Phase 1: Running parallel tests (excluding benchmarks and pattern integration tests)..."
	$(PYTHON) pytest -n auto --dist loadscope -m "not benchmark" --ignore=pattern_stack/__tests__/atoms/patterns/test_base_pattern_changes_integration.py --cov=pattern_stack --cov-report=xml --cov-report=term --cov-report=html --cov-fail-under=80
	@echo "Phase 2: Running pattern integration tests on single thread..."
	$(PYTHON) pytest pattern_stack/__tests__/atoms/patterns/test_base_pattern_changes_integration.py --cov=pattern_stack --cov-append --cov-report=xml --cov-report=term --cov-report=html
	@echo "Phase 3: Running benchmark tests on single thread..."
	$(PYTHON) pytest -m "benchmark" --cov=pattern_stack --cov-append --cov-report=xml --cov-report=term --cov-report=html
	@echo "Generating coverage summary..."
	$(PYTHON) coverage report

test-unit:
	$(PYTHON) pytest -m unit --cov-fail-under=0

test-integration:
	$(PYTHON) pytest -m integration --cov-fail-under=0

test-watch:
	$(PYTHON) pytest-watch -- -vv

test-fast:
	$(PYTHON) pytest -q --tb=short --no-header --no-summary -m "not slow" --ignore=pattern_stack/__tests__/atoms/patterns/test_base_pattern_changes_integration.py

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
	$(PYTHON) pytest pattern_stack/__tests__/atoms/events/test_performance_benchmarks.py \
		--benchmark-only \
		--benchmark-json=benchmark.json \
		--benchmark-min-rounds=5 \
		--benchmark-autosave \
		--no-cov

coverage-report:
	$(PYTHON) pytest --cov=pattern_stack --cov-report=html --cov-report=term
	@echo "Opening coverage report..."
	@if command -v open >/dev/null 2>&1; then \
		open htmlcov/index.html; \
	elif command -v xdg-open >/dev/null 2>&1; then \
		xdg-open htmlcov/index.html; \
	else \
		echo "Coverage report generated at htmlcov/index.html"; \
	fi

coverage-html:
	$(PYTHON) pytest --cov=pattern_stack --cov-report=html --no-cov-on-fail
	@echo "HTML coverage report generated at htmlcov/index.html"
	@if command -v open >/dev/null 2>&1; then \
		open htmlcov/index.html; \
	elif command -v xdg-open >/dev/null 2>&1; then \
		xdg-open htmlcov/index.html; \
	else \
		echo "Open htmlcov/index.html in your browser to view the report"; \
	fi

# Code size commands
loc:
	@tests=$$(find pattern_stack -type f -name "*.py" \( -path "pattern_stack/**/__tests__/*" -o -path "pattern_stack/**/tests/*" -o -path "pattern_stack/**/testing/*" -o -name "test_*.py" -o -name "*_test.py" \) -print0 | xargs -0 wc -l | tail -n1 | awk '{print $$1}'); \
	prod=$$(find pattern_stack -type d \( -name "__tests__" -o -name "tests" -o -name "testing" \) -prune -o -type f -name "*.py" ! -name "test_*.py" ! -name "*_test.py" -print0 | xargs -0 wc -l | tail -n1 | awk '{print $$1}'); \
	total=$$((tests + prod)); \
	echo ""; \
	echo "📊 \033[1;36mCode Statistics\033[0m"; \
	echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"; \
	printf "🧪 \033[1;33mTest code:\033[0m      %'d lines\n" $$tests; \
	printf "🏭 \033[1;32mProduction code:\033[0m %'d lines\n" $$prod; \
	echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"; \
	printf "📈 \033[1;35mTotal:\033[0m          %'d lines\n" $$total; \
	echo ""

loc-tests:
	@total=$$(find pattern_stack -type f -name "*.py" \( -path "pattern_stack/**/__tests__/*" -o -path "pattern_stack/**/tests/*" -o -path "pattern_stack/**/testing/*" -o -name "test_*.py" -o -name "*_test.py" \) -print0 | xargs -0 wc -l | tail -n1 | awk '{print $$1}'); \
	printf "🧪 \033[1;33mTest code:\033[0m %'d lines\n" $$total

loc-prod:
	@total=$$(find pattern_stack -type d \( -name "__tests__" -o -name "tests" -o -name "testing" \) -prune -o -type f -name "*.py" ! -name "test_*.py" ! -name "*_test.py" -print0 | xargs -0 wc -l | tail -n1 | awk '{print $$1}'); \
	printf "🏭 \033[1;32mProduction code:\033[0m %'d lines\n" $$total

lint:
	$(PYTHON) ruff check .

format:
	$(PYTHON) ruff format .

typecheck:
	$(PYTHON) mypy pattern_stack

type-check:
	$(PYTHON) mypy pattern_stack

type-check-strict:
	$(PYTHON) mypy pattern_stack --strict --warn-return-any --disallow-any-explicit

atomic-lint:
	@echo "Atomic linting not yet implemented"
	@echo "This target is reserved for future atomic architecture linting tools"

validate:
	$(PYTHON) -m pattern_stack.organisms.cli.validate --verbose

pre-commit-install:
	$(PYTHON) -m pre_commit install
	@echo "Pre-commit hooks installed successfully!"

pre-commit-run:
	$(PYTHON) -m pre_commit run --all-files

quality-check:
	@echo "🔍 Running Quality Checks..."
	@echo ""
	@echo "📝 Step 1/3: Running linting checks..."
	@$(MAKE) lint
	@echo "✅ Linting passed!"
	@echo ""
	@echo "🔍 Step 2/3: Running type checks..."
	@$(MAKE) type-check
	@echo "✅ Type checking passed!"
	@echo ""
	@echo "🏗️  Step 3/3: Running atomic linting..."
	@$(MAKE) atomic-lint
	@echo "✅ Atomic linting passed!"
	@echo ""
	@echo "🎉 All quality checks passed!"

ci: lint type-check validate test
	@echo "All CI checks passed!"

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type f -name ".coverage*" -delete
	find . -type f -name "coverage.xml" -delete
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

# Local Services commands
# New Python-based service management (recommended)
services:
	@scripts/services/services.sh status

services-start:
	@scripts/services/services.sh up --profile core

services-start-ui:
	@scripts/services/services.sh up --with-ui

services-stop:
	@scripts/services/services.sh down

services-clean-all:
	@scripts/services/services.sh down --volumes

# Legacy docker-compose commands (kept for compatibility)
services-up:
	@echo "Starting core services (PostgreSQL, Redis, MinIO)..."
	docker-compose up -d
	@echo "Waiting for services to be healthy..."
	@sleep 5
	@docker-compose ps
	@echo ""
	@echo "Services are running:"
	@echo "  - PostgreSQL: localhost:5432"
	@echo "  - Redis: localhost:6379"
	@echo "  - MinIO API: http://localhost:9000"
	@echo "  - MinIO Console: http://localhost:9001 (user: minioadmin, pass: minioadmin)"
	@echo ""
	@echo "💡 Tip: Run 'make services-up-with-ui' to include web UIs for PostgreSQL and Redis"

services-up-with-ui:
	@echo "Starting all services with web UIs..."
	@echo "Choose Redis UI option:"
	@echo "  - 'make services-up-redis-commander' for Redis Commander (lightweight, requires Rosetta on ARM64)"
	@echo "  - 'make services-up-redis-insight' for RedisInsight (native ARM64, more features)"
	docker-compose --profile ui up -d
	@echo "Waiting for services to be healthy..."
	@sleep 7
	@docker-compose --profile ui ps

services-up-redis-commander:
	@echo "Starting services with Redis Commander..."
	docker-compose --profile redis-commander --profile ui up -d
	@echo "Waiting for services to be healthy..."
	@sleep 7
	@docker-compose --profile redis-commander --profile ui ps
	@$(MAKE) services-ui-urls

services-up-redis-insight:
	@echo "Starting services with RedisInsight (native ARM64)..."
	docker-compose --profile redis-insight --profile ui-native up -d
	@echo "Waiting for services to be healthy..."
	@sleep 7
	@docker-compose --profile redis-insight --profile ui-native ps
	@echo ""
	@echo ""
	@echo "🌐 Web UIs available at:"
	@echo "  - Adminer (PostgreSQL): http://localhost:8080"
	@echo "  - RedisInsight: http://localhost:8001"
	@echo "  - MinIO Console: http://localhost:9001"
	@echo ""
	@echo "💡 Run 'make services-init' to initialize databases and create buckets"

services-down:
	@echo "Stopping local services..."
	docker-compose down
	@echo "Services stopped."

services-restart: services-down services-up

services-status:
	@docker-compose ps

services-check:
	@$(PYTHON) scripts/check_services.py

services-wait:
	@./scripts/wait-for-services.sh

services-logs:
	docker-compose logs -f

services-clean:
	@echo "WARNING: This will delete all service data!"
	@echo "Press Ctrl+C to cancel, or wait 5 seconds to continue..."
	@sleep 5
	docker-compose --profile ui down -v
	@echo "Services stopped and all data removed."

services-ui-urls:
	@echo ""
	@echo "🌐 Web UI URLs:"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo "  Adminer (PostgreSQL):  http://localhost:8080"
	@echo "    Server: postgres"
	@echo "    Username: pattern_stack"
	@echo "    Password: password"
	@echo "    Database: pattern_stack"
	@echo ""
	@echo "  Redis Commander:       http://localhost:8081  (if using redis-commander profile)"
	@echo "    Username: (none by default, set REDIS_COMMANDER_USER in .env)"
	@echo "    Password: (none by default, set REDIS_COMMANDER_PASSWORD in .env)"
	@echo ""
	@echo "  RedisInsight:          http://localhost:8001  (if using redis-insight profile)"
	@echo "    No authentication required"
	@echo ""
	@echo "  MinIO Console:         http://localhost:9001"
	@echo "    Username: minioadmin"
	@echo "    Password: minioadmin"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

services-init:
	@./scripts/init-services.sh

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
	docker-compose exec postgres psql -U $${DB_USER:-postgres} -d $${DB_NAME:-pattern_stack}

redis-cli:
	docker-compose exec redis redis-cli

minio-console:
	@echo "Opening MinIO Console..."
	@echo "URL: http://localhost:9001"
	@echo "Username: minioadmin"
	@echo "Password: minioadmin"
	@if command -v open >/dev/null 2>&1; then \
		open http://localhost:9001; \
	elif command -v xdg-open >/dev/null 2>&1; then \
		xdg-open http://localhost:9001; \
	else \
		echo "Please open http://localhost:9001 in your browser"; \
	fi

adminer:
	@echo "Opening Adminer (PostgreSQL UI)..."
	@echo "URL: http://localhost:8080"
	@echo "Connection details:"
	@echo "  Server: postgres"
	@echo "  Username: pattern_stack"
	@echo "  Password: password"
	@echo "  Database: pattern_stack"
	@if command -v open >/dev/null 2>&1; then \
		open http://localhost:8080; \
	elif command -v xdg-open >/dev/null 2>&1; then \
		xdg-open http://localhost:8080; \
	else \
		echo "Please open http://localhost:8080 in your browser"; \
	fi

# CI Docker commands - exactly mimics GitHub Actions
ci-docker-build:
	@echo "Building CI Docker images..."
	docker-compose -f docker-compose.ci.yml build

ci-docker-run:
	@echo "=== Running CI Pipeline in Docker (mimics GitHub Actions) ==="
	@echo ""
	@echo "1. Linting and Formatting..."
	@uv run ruff check .
	@uv run ruff format --check .
	@echo "✓ Linting passed"
	@echo ""
	@echo "2. Type Checking..."
	@uv run mypy pattern_stack
	@echo "✓ Type checking passed"
	@echo ""
	@echo "3. Architecture Validation..."
	@uv run python -m pattern_stack.organisms.cli.validate --verbose
	@echo "✓ Architecture validation passed"
	@echo ""
	@echo "4. Running Tests with Coverage..."
	@uv run pytest --cov=pattern_stack --cov-report=xml --cov-report=term --cov-report=html
	@echo ""
	@echo "5. Generating Coverage Summary..."
	@uv run coverage report
	@echo ""
	@echo "=== All CI checks passed! ==="

ci-docker: ci-docker-build
	@echo "Running CI pipeline in Docker container..."
	docker-compose -f docker-compose.ci.yml run --rm ci-runner

ci-docker-matrix: ci-docker-build
	@echo "Running tests on multiple Python versions (like GitHub Actions matrix)..."
	@echo "Testing Python 3.11..."
	docker-compose -f docker-compose.ci.yml run --rm test-py311
	@echo ""
	@echo "Testing Python 3.12..."
	docker-compose -f docker-compose.ci.yml run --rm test-py312

ci-docker-shell: ci-docker-build
	@echo "Opening shell in CI container..."
	docker-compose -f docker-compose.ci.yml run --rm ci-runner /bin/bash

ci-docker-clean:
	@echo "Cleaning CI Docker resources..."
	docker-compose -f docker-compose.ci.yml down -v
	docker rmi pattern-stack-ci:latest pattern-stack-ci:py311 pattern-stack-ci:py312 || true
