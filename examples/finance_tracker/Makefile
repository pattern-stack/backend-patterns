# Finance Tracker Makefile
# Self-contained example showing how to manage a Pattern Stack application

# Use uv for Python commands (matches Pattern Stack)
PYTHON := uv run

.PHONY: help demo demo-seed api test test-watch db-up db-init db-down db-reset db-delete db-shell db-info clean install

help:
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo "Finance Tracker - Self-Contained Example Application"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo ""
	@echo "Quick Start:"
	@echo "  make install        - Install dependencies"
	@echo "  make db-up          - Start PostgreSQL"
	@echo "  make db-init        - Create finance_tracker_demo database"
	@echo "  make demo-seed      - Initialize schema + add sample data"
	@echo "  make api            - Start API server"
	@echo ""
	@echo "Demo & API:"
	@echo "  make demo           - Run demo (no data seeding)"
	@echo "  make demo-seed      - Run demo with sample data"
	@echo "  make api            - Start FastAPI server (port 8000)"
	@echo ""
	@echo "Database:"
	@echo "  make db-up          - Start PostgreSQL (port 5432)"
	@echo "  make db-init        - Create finance_tracker_demo database"
	@echo "  make db-down        - Stop PostgreSQL"
	@echo "  make db-reset       - Reset database (drop + recreate)"
	@echo "  make db-delete      - Delete finance_tracker_demo database"
	@echo "  make db-shell       - Open PostgreSQL shell"
	@echo "  make db-info        - Show connection details (for DataGrip, etc.)"
	@echo ""
	@echo "Testing:"
	@echo "  make test           - Run tests"
	@echo "  make test-watch     - Run tests in watch mode"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean          - Clean temporary files"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo ""
	@echo "💡 Note: This example uses Pattern Stack's infrastructure"
	@echo "   You can also run: cd ../.. && make services-up"

# ================================
# Installation
# ================================

install:
	@echo "Installing Pattern Stack and dependencies..."
	cd ../.. && uv sync --extra dev --extra test
	@echo "✅ Installation complete!"

# ================================
# Demo & Application Commands
# ================================

demo:
	@echo "🏦 Running Finance Tracker demo..."
	@unset CORS_ALLOW_METHODS CORS_ALLOW_ORIGINS CORS_ALLOW_CREDENTIALS CORS_ALLOW_HEADERS && \
	FINANCE_TRACKER_DATABASE_URL="postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo" $(PYTHON) demo_rich.py

demo-seed:
	@echo "🏦 Running Finance Tracker demo with seed data..."
	@unset CORS_ALLOW_METHODS CORS_ALLOW_ORIGINS CORS_ALLOW_CREDENTIALS CORS_ALLOW_HEADERS && \
	FINANCE_TRACKER_DATABASE_URL="postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo" $(PYTHON) demo_rich.py --seed

api:
	@echo "🚀 Starting Finance Tracker API..."
	@echo ""
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo "  API:    http://localhost:8000"
	@echo "  Docs:   http://localhost:8000/docs"
	@echo "  Health: http://localhost:8000/health"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo ""
	$(PYTHON) uvicorn organisms.api.app:app --reload --host 0.0.0.0 --port 8000

# ================================
# Database Commands
# ================================

db-up:
	@echo "Starting PostgreSQL for Finance Tracker..."
	@if ! docker ps | grep -q pattern-stack-postgres; then \
		cd ../.. && make db-up; \
	else \
		echo "✅ PostgreSQL already running"; \
	fi
	@echo ""
	@echo "💡 PostgreSQL started. Run 'make db-init' to create finance_tracker_demo database."

db-init:
	@echo "Creating finance_tracker_demo database..."
	@if ! docker ps | grep -q pattern-stack-postgres; then \
		echo "❌ PostgreSQL is not running. Run 'make db-up' first."; \
		exit 1; \
	fi
	@if docker exec pattern-stack-postgres psql -U pattern_stack -lqt | cut -d \| -f 1 | grep -qw finance_tracker_demo; then \
		echo "✅ Database 'finance_tracker_demo' already exists"; \
	else \
		echo "Creating database..."; \
		docker exec pattern-stack-postgres psql -U pattern_stack -d postgres -c "CREATE DATABASE finance_tracker_demo WITH OWNER pattern_stack ENCODING 'UTF8';" && \
		echo "✅ Database 'finance_tracker_demo' created successfully"; \
	fi
	@echo ""
	@echo "Next steps:"
	@echo "  make db-migrate - Run Pattern Stack migrations"
	@echo "  make demo       - Initialize schema (no data)"
	@echo "  make demo-seed  - Initialize schema with sample data"
	@echo "  make db-info    - Show connection details"

db-migrate:
	@echo "Running Pattern Stack migrations on finance_tracker_demo..."
	@cd ../.. && DATABASE_URL="postgresql+psycopg2://pattern_stack:password@localhost:5432/finance_tracker_demo" uv run alembic upgrade head
	@echo "✅ Migrations complete"

db-down:
	@echo "Stopping PostgreSQL..."
	cd ../.. && make db-down

db-reset:
	@echo "⚠️  WARNING: This will delete ALL finance tracker data and recreate the database!"
	@echo "Press Ctrl+C to cancel, or wait 3 seconds..."
	@sleep 3
	@echo "Terminating active connections..."
	@docker exec pattern-stack-postgres psql -U pattern_stack -d postgres -c "\
		SELECT pg_terminate_backend(pid) \
		FROM pg_stat_activity \
		WHERE datname = 'finance_tracker_demo' AND pid <> pg_backend_pid();" > /dev/null 2>&1 || true
	@echo "Dropping database if exists..."
	@docker exec pattern-stack-postgres psql -U pattern_stack -d postgres -c "DROP DATABASE IF EXISTS finance_tracker_demo;" > /dev/null 2>&1 || true
	@echo "Creating finance_tracker_demo database..."
	@docker exec pattern-stack-postgres psql -U pattern_stack -d postgres -c "CREATE DATABASE finance_tracker_demo WITH OWNER pattern_stack ENCODING 'UTF8';" && \
		echo "✅ Database reset complete. Run 'make demo-seed' to populate." || \
		echo "❌ Failed to create database. Check PostgreSQL logs."

db-delete:
	@echo "⚠️  WARNING: This will permanently delete the finance_tracker_demo database!"
	@echo "Press Ctrl+C to cancel, or wait 3 seconds..."
	@sleep 3
	@if ! docker ps | grep -q pattern-stack-postgres; then \
		echo "❌ PostgreSQL is not running."; \
		exit 1; \
	fi
	@echo "Checking if database exists..."
	@if docker exec pattern-stack-postgres psql -U pattern_stack -lqt | cut -d \| -f 1 | grep -qw finance_tracker_demo; then \
		echo "Terminating active connections..."; \
		docker exec pattern-stack-postgres psql -U pattern_stack -d postgres -c "\
			SELECT pg_terminate_backend(pid) \
			FROM pg_stat_activity \
			WHERE datname = 'finance_tracker_demo' AND pid <> pg_backend_pid();" > /dev/null 2>&1; \
		echo "Deleting finance_tracker_demo database..."; \
		docker exec pattern-stack-postgres psql -U pattern_stack -d postgres -c "DROP DATABASE finance_tracker_demo;" && \
		echo "✅ Database 'finance_tracker_demo' deleted successfully" || \
		echo "❌ Failed to delete database. Close all connections and try again."; \
	else \
		echo "ℹ️  Database 'finance_tracker_demo' does not exist (nothing to delete)"; \
	fi
	@echo ""
	@echo "To recreate: make db-init"

db-shell:
	@echo "Opening PostgreSQL shell..."
	docker exec -it pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo

db-info:
	@echo ""
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo "Finance Tracker Database Connection Information"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo ""
	@echo "Database Details:"
	@echo "  Name:     finance_tracker_demo"
	@echo "  Host:     localhost"
	@echo "  Port:     5432"
	@echo "  User:     pattern_stack"
	@echo "  Password: password"
	@echo ""
	@echo "Connection Strings:"
	@echo ""
	@echo "  PostgreSQL (psql):"
	@echo "    postgresql://pattern_stack:password@localhost:5432/finance_tracker_demo"
	@echo ""
	@echo "  Async Python (asyncpg):"
	@echo "    postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo"
	@echo ""
	@echo "  DataGrip / JDBC:"
	@echo "    jdbc:postgresql://localhost:5432/finance_tracker_demo"
	@echo "    User: pattern_stack"
	@echo "    Password: password"
	@echo ""
	@echo "  SQLAlchemy:"
	@echo "    postgresql+psycopg2://pattern_stack:password@localhost:5432/finance_tracker_demo"
	@echo ""
	@echo "Quick Connect:"
	@echo "  make db-shell  # Open psql shell"
	@echo "  make db-up     # Start database if not running"
	@echo ""
	@echo "Status:"
	@if docker ps | grep -q pattern-stack-postgres; then \
		echo "  PostgreSQL: 🟢 Running"; \
		if docker exec pattern-stack-postgres psql -U pattern_stack -lqt | cut -d \| -f 1 | grep -qw finance_tracker_demo; then \
			echo "  Database:   🟢 finance_tracker_demo exists"; \
		else \
			echo "  Database:   🔴 finance_tracker_demo does NOT exist (run 'make db-init')"; \
		fi \
	else \
		echo "  PostgreSQL: 🔴 NOT running (run 'make db-up')"; \
		echo "  Database:   🔴 PostgreSQL not running"; \
	fi
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo ""

# ================================
# Testing Commands
# ================================

test:
	@echo "Running Finance Tracker tests..."
	cd ../.. && $(PYTHON) pytest examples/finance_tracker/__tests__/ -v

test-watch:
	@echo "Running tests in watch mode..."
	cd ../.. && $(PYTHON) pytest-watch examples/finance_tracker/__tests__/ -- -v

test-coverage:
	@echo "Running tests with coverage..."
	cd ../.. && $(PYTHON) pytest examples/finance_tracker/__tests__/ \
		--cov=examples.finance_tracker \
		--cov-report=html \
		--cov-report=term

# ================================
# Utilities
# ================================

clean:
	@echo "Cleaning temporary files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	@echo "✅ Clean complete!"

# ================================
# Development Helpers
# ================================

check-services:
	@echo "Checking Pattern Stack services..."
	@cd ../.. && make services-status

logs:
	@echo "Showing PostgreSQL logs..."
	docker logs -f pattern-stack-postgres

psql:
	@$(MAKE) db-shell
