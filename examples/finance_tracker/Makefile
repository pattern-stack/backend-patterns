.PHONY: help reset seed server dev demo clean test

# Default target
.DEFAULT_GOAL := help

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Finance Tracker Demo - Available Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-15s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(YELLOW)Quick Start:$(NC)"
	@echo "  1. make reset        # Reset DB and seed demo data"
	@echo "  2. make dev          # Start server with auto-reload"
	@echo "  3. make demo         # Run interactive demo"

reset: ## Reset database and seed with demo data (with confirmation)
	@echo "$(BLUE)Resetting database and seeding demo data...$(NC)"
	@uv run python scripts/reset_db.py

reset-y: ## Reset database and seed (skip confirmation)
	@echo "$(BLUE)Resetting database and seeding demo data...$(NC)"
	@uv run python scripts/reset_db.py -y

reset-no-seed: ## Reset database without seeding data
	@echo "$(BLUE)Resetting database (no seed data)...$(NC)"
	@uv run python scripts/reset_db.py --no-seed -y

seed: reset-y ## Alias for reset-y

server: ## Start API server (production mode)
	@echo "$(BLUE)Starting Finance Tracker API server...$(NC)"
	@DATABASE_URL="postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo" \
		uv run python scripts/start_server.py

dev: ## Start API server with auto-reload (development mode)
	@echo "$(BLUE)Starting Finance Tracker API server (development mode)...$(NC)"
	@unset CORS_ALLOW_ORIGINS CORS_ALLOW_CREDENTIALS CORS_ALLOW_METHODS CORS_ALLOW_HEADERS && \
		DATABASE_URL="postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo" \
		uv run python scripts/start_server.py --reload

server-debug: ## Start API server with debug logging
	@echo "$(BLUE)Starting Finance Tracker API server (debug mode)...$(NC)"
	@uv run python scripts/start_server.py --reload --log-level debug

demo: ## Run interactive demo script (direct DB access)
	@echo "$(BLUE)Starting interactive demo (direct DB access)...$(NC)"
	@unset CORS_ALLOW_ORIGINS CORS_ALLOW_CREDENTIALS CORS_ALLOW_METHODS CORS_ALLOW_HEADERS && \
		DATABASE_URL="postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo" \
		uv run python scripts/interactive_demo.py

demo-api: ## Run API-based demo (requires server running)
	@echo "$(BLUE)Starting API demo (HTTP calls to server)...$(NC)"
	@echo "$(YELLOW)Note: Server must be running (make dev in another terminal)$(NC)"
	@uv run python scripts/api_demo.py

quick-start: reset-y ## Quick start: reset DB and launch dev server
	@echo "$(GREEN)Quick start complete! Database ready.$(NC)"
	@echo "$(YELLOW)Starting development server...$(NC)"
	@uv run python scripts/start_server.py --reload

test-events: ## Run event tracking test (one-time state transition)
	@echo "$(BLUE)Running event tracking test...$(NC)"
	@unset CORS_ALLOW_ORIGINS CORS_ALLOW_CREDENTIALS CORS_ALLOW_METHODS CORS_ALLOW_HEADERS && \
		DATABASE_URL="postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo" \
		uv run python test_events.py

demo-rich: ## Run rich console demo (visual output)
	@echo "$(BLUE)Running rich demo...$(NC)"
	@unset CORS_ALLOW_ORIGINS CORS_ALLOW_CREDENTIALS CORS_ALLOW_METHODS CORS_ALLOW_HEADERS && uv run python demo_rich.py --seed

api-docs: ## Open API documentation in browser
	@echo "$(BLUE)Opening API documentation...$(NC)"
	@open http://localhost:8000/docs || xdg-open http://localhost:8000/docs || echo "Visit http://localhost:8000/docs"

db-shell: ## Open PostgreSQL shell for finance_tracker_demo
	@echo "$(BLUE)Opening PostgreSQL shell...$(NC)"
	@docker exec -it pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo

db-events: ## Show recent events in database
	@echo "$(BLUE)Recent system events:$(NC)"
	@docker exec -it pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo -c "\
		SELECT \
			event_category, \
			event_type, \
			state_from, \
			state_to, \
			TO_CHAR(timestamp, 'HH24:MI:SS') as time \
		FROM system_events \
		ORDER BY timestamp DESC \
		LIMIT 20;"

db-transactions: ## Show recent transactions
	@echo "$(BLUE)Recent transactions:$(NC)"
	@docker exec -it pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo -c "\
		SELECT \
			reference_number, \
			description, \
			amount, \
			state, \
			TO_CHAR(created_at, 'MM-DD HH24:MI') as created \
		FROM transactions \
		ORDER BY created_at DESC \
		LIMIT 10;"

clean: ## Clean up Python cache files
	@echo "$(BLUE)Cleaning Python cache files...$(NC)"
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@echo "$(GREEN)Clean complete!$(NC)"

status: ## Show database and server status
	@echo "$(BLUE)System Status:$(NC)"
	@echo ""
	@echo "$(YELLOW)PostgreSQL:$(NC)"
	@docker ps --filter "name=postgres" --format "  Status: {{.Status}}" || echo "  Not running"
	@echo ""
	@echo "$(YELLOW)Database Tables:$(NC)"
	@docker exec pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo -c "\dt" 2>/dev/null | grep -E "public\|" | awk '{print "  " $$3}' || echo "  Database not accessible"
	@echo ""
	@echo "$(YELLOW)Event Count:$(NC)"
	@docker exec pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo -t -c "SELECT COUNT(*) FROM system_events;" 2>/dev/null | xargs -I {} echo "  Total events: {}" || echo "  Database not accessible"
	@echo ""
	@echo "$(YELLOW)Transaction Count:$(NC)"
	@docker exec pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo -t -c "SELECT COUNT(*) FROM transactions;" 2>/dev/null | xargs -I {} echo "  Total transactions: {}" || echo "  Database not accessible"

info: ## Show connection information
	@echo "$(BLUE)Finance Tracker Connection Info:$(NC)"
	@echo ""
	@echo "$(YELLOW)API Server:$(NC)"
	@echo "  URL:     http://localhost:8000"
	@echo "  Docs:    http://localhost:8000/docs"
	@echo "  ReDoc:   http://localhost:8000/redoc"
	@echo "  Health:  http://localhost:8000/health"
	@echo ""
	@echo "$(YELLOW)Database (DataGrip/PostgreSQL):$(NC)"
	@echo "  Host:     localhost"
	@echo "  Port:     5432"
	@echo "  Database: finance_tracker_demo"
	@echo "  User:     pattern_stack"
	@echo "  Password: password"
	@echo ""
	@echo "$(YELLOW)Useful Queries:$(NC)"
	@echo "  State events:    SELECT * FROM system_events WHERE event_category = 'state';"
	@echo "  Recent events:   SELECT * FROM system_events ORDER BY timestamp DESC LIMIT 20;"
	@echo "  Pending txns:    SELECT * FROM transactions WHERE state = 'pending';"

# Development workflow targets
workflow: ## Complete development workflow (reset + dev server)
	@$(MAKE) reset-y
	@echo ""
	@echo "$(GREEN)✅ Database reset and seeded$(NC)"
	@echo "$(YELLOW)Starting development server...$(NC)"
	@echo ""
	@$(MAKE) dev

# Convenience aliases
r: reset-y ## Alias for reset-y
s: server ## Alias for server
d: dev ## Alias for dev
i: demo ## Alias for demo (interactive)
