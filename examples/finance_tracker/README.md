# Finance Tracker Demo Application

A fully functional demonstration application showcasing Pattern Stack's capabilities for building production-ready financial applications using Atomic Architecture v2.1.

## Overview

This finance tracker demonstrates how Pattern Stack's layered architecture enables rapid development of complex CRM-style applications with proper separation of concerns, type safety, and maintainability. The application is a **complete MVP** with all CRUD operations, business logic, API endpoints, and a rich interactive demo.

## Architecture

The application follows Pattern Stack's Atomic Architecture:

```
examples/finance_tracker/
├── atoms/              # Domain-specific exceptions and utilities
│   └── exceptions.py   # Custom business rule errors
├── features/           # Data services (CRUD for single models)
│   ├── households/     # Household management (ActorPattern)
│   ├── finance_users/  # User profiles with financial context (ActorPattern)
│   ├── accounts/       # Bank accounts, credit cards, etc. (ActorPattern)
│   ├── categories/     # Transaction categorization (CategoricalPattern)
│   ├── transactions/   # Financial transactions (EventPattern)
│   ├── user_households/# User-household relationships (RelationalPattern)
│   └── user_accounts/  # User-account access control (RelationalPattern)
├── molecules/          # Business logic & orchestration (planned)
│   ├── entities/       # Domain objects composing multiple services
│   └── workflows/      # Multi-entity business processes
├── organisms/          # User interfaces
│   └── api/            # REST API endpoints with FastAPI
└── config/             # Application configuration
```

## Features

### Implemented

- **Multi-household Support**: Manage finances for multiple households with role-based membership
- **User Management**: Finance users with profiles, preferences, and household memberships
- **Account Management**: Track multiple account types (checking, savings, credit cards, investments)
- **Transaction Tracking**: Categorized income and expense tracking with state machine workflow
- **Category Hierarchy**: Hierarchical categorization system with parent/child relationships
- **Access Control**: User-account permissions (view/write access) and user-household roles (owner/admin/member/viewer)
- **State Management**: Transaction lifecycle (pending → active) with automatic state transitions
- **Rich Demo**: Interactive console demonstration with progress bars, tables, and visualizations

### Pattern Stack Patterns Demonstrated

1. **BasePattern**: Foundation for all entities (ID, timestamps, versioning, change tracking)
2. **ActorPattern**: Households, FinanceUsers, and Accounts with reference numbers and profiles
3. **EventPattern**: Transactions and UserHouseholds with state machines and transitions
4. **CategoricalPattern**: Categories with hierarchical classification and display ordering
5. **RelationalPattern**: UserHousehold and UserAccount relationships with lifecycle management

## Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (for local development)
- Pattern Stack framework (install from repository root)

### Quick Start (Recommended)

The finance tracker is **self-contained** - all commands run from the `examples/finance_tracker/` directory:

```bash
# Navigate to the finance tracker
cd examples/finance_tracker

# Install dependencies
make install

# Start PostgreSQL
make db-up

# Run the demo with sample data
make demo-seed

# Start the API
make api
```

That's it! The demo creates a complete finance tracker with households, users, accounts, transactions, and categories.

**Available Commands:**
```bash
make help          # Show all available commands
make demo          # Run demo (no data)
make demo-seed     # Run demo with sample data
make api           # Start API server (http://localhost:8000)
make test          # Run tests
make db-shell      # PostgreSQL shell
make db-reset      # Reset database (WARNING: deletes data)
make clean         # Clean temporary files
```

The Makefile is a **self-contained example** showing how to manage a Pattern Stack application. It uses Pattern Stack's infrastructure but manages everything from the finance_tracker directory.

### Infrastructure Overview

The finance tracker leverages **Pattern Stack's built-in infrastructure** rather than maintaining its own. This provides:

- **PostgreSQL** - Main database (port 5432)
- **Redis** - Caching and sessions (port 6379)
- **MinIO** - S3-compatible object storage (ports 9000/9001)
- **Adminer** - PostgreSQL web UI (port 8080, optional)
- **Redis Commander** - Redis web UI (port 8081, optional)

All services are managed via Docker Compose with health checks and automatic initialization.

### How Commands Work

**Where to run commands:**
- **Infrastructure commands** (`make services-up`, `make db-up`, etc.) → Run from **repository root**
- **Application commands** (running demo, API, tests) → Run from **anywhere** (use full path)

**Which database is used:**
```bash
# Default Pattern Stack database (created by docker/postgres/init.d/01-init-database.sql)
Database: pattern_stack (localhost:5432)
User: pattern_stack
Password: password

# Finance Tracker database (created automatically by demo_rich.py)
Database: finance_tracker_demo (localhost:5432)
User: pattern_stack (shared)
Password: password (shared)
```

The finance tracker creates its own database (`finance_tracker_demo`) but uses the same PostgreSQL instance as Pattern Stack. This is configured in [config/settings.py](config/settings.py:22):

```python
DATABASE_URL = "postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo"
```

**Service connectivity:**
```
Repository Root (make services-up)
  ↓
Docker Compose starts:
  - PostgreSQL (pattern_stack user, multiple databases)
  - Redis (16 databases, 0-15)
  - MinIO (with buckets)
  ↓
Finance Tracker connects to:
  - PostgreSQL → finance_tracker_demo database
  - Redis → database 0 (optional, for caching)
  - MinIO → pattern-stack bucket (optional, for file storage)
```

### Development vs Deployment

#### Development (Local)

Use Pattern Stack's Makefile commands from the **repository root**:

```bash
# Start core services (PostgreSQL, Redis, MinIO)
make services-up

# Start with web UIs for debugging
make services-up-with-ui

# Check service status
make services-status

# View service logs
make services-logs

# Stop all services
make services-down

# Reset everything (WARNING: deletes all data)
make services-clean
```

**Database Management:**
```bash
# PostgreSQL only
make db-up
make db-down
make db-reset

# Run migrations (when available)
make migrate

# PostgreSQL shell
make db-shell

# Redis CLI
make redis-cli

# Web UIs
make adminer      # Opens PostgreSQL UI (http://localhost:8080)
make minio-console # Opens MinIO UI (http://localhost:9001)
```

#### Deployment (Production)

For production deployment, the finance tracker would use:

- **Managed databases** (AWS RDS, Google Cloud SQL, etc.)
- **Container orchestration** (Kubernetes, AWS ECS, etc.)
- **Environment variables** for configuration (see `.env.example`)
- **Infrastructure as Code** (Terraform, CloudFormation, etc.)

The application is containerizable and follows 12-factor app principles.

### Detailed Installation

If you need more control over the setup process:

1. **Install dependencies** (from repository root):
```bash
uv sync --extra dev --extra test
# Or with pip
pip install -e .
```

2. **Configure environment** (optional):
```bash
# Copy and customize environment variables
cp examples/finance_tracker/.env.example examples/finance_tracker/.env

# Edit with your settings
# Key variables:
#   FINANCE_TRACKER_DATABASE_URL - Database connection
#   FINANCE_TRACKER_REDIS_URL - Redis connection (optional)
#   FINANCE_TRACKER_DEBUG - Enable debug mode
```

3. **Start infrastructure**:
```bash
# Option A: Use Pattern Stack's infrastructure
make services-up && make services-init

# Option B: Manual setup (advanced)
docker run -d -p 5432:5432 \
  -e POSTGRES_USER=pattern_stack \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=finance_tracker_demo \
  postgres:15-alpine

# Create the database
createdb finance_tracker_demo
```

4. **Initialize the database**:
```bash
# The demo script handles schema creation automatically
python examples/finance_tracker/demo_rich.py --seed
```

### Common Workflows

**First time setup:**
```bash
# From repository root
make services-up          # Start infrastructure
make services-init        # Initialize services

# Run the demo
python examples/finance_tracker/demo_rich.py --seed
```

**Daily development:**
```bash
# Check if services are running
make services-status      # From repo root

# If not running, start them
make services-up

# Work on your code, run tests, etc.
pytest examples/finance_tracker/__tests__/ -v

# Stop services when done
make services-down
```

**Reset and start fresh:**
```bash
# From repository root
make services-clean       # Stops and removes ALL data
make services-up
make services-init

# Re-seed finance tracker data
python examples/finance_tracker/demo_rich.py --seed
```

**Running with web UIs for debugging:**
```bash
# From repository root
make services-up-with-ui  # Includes Adminer & Redis Commander
make services-ui-urls     # Show UI URLs

# Open UIs in browser:
# - PostgreSQL: http://localhost:8080
# - Redis: http://localhost:8081
# - MinIO: http://localhost:9001
```

### Running the Demo

The finance tracker includes a comprehensive Rich console demo that creates sample data and demonstrates all patterns:

```bash
# From repository root OR examples/finance_tracker/
python examples/finance_tracker/demo_rich.py --seed

# Demo options:
--seed         # Generate sample data (household, users, accounts, transactions)
--skip-init    # Skip database initialization (use existing schema)

# Examples:
python examples/finance_tracker/demo_rich.py              # Just init, no data
python examples/finance_tracker/demo_rich.py --seed       # Full demo with data
python examples/finance_tracker/demo_rich.py --seed --skip-init  # Add data to existing DB
```

The demo will:
- Initialize the database schema (tables for all 7 features)
- Generate sample household, users, accounts, categories, and transactions
- Demonstrate state transitions (accepting memberships, activating transactions)
- Display beautiful tables showing accounts, transactions, categories, and relationships
- Show pattern usage statistics and hierarchy

**Output includes:**
- Pattern overview with entity counts
- Account summary with balances
- Transaction history with categorization
- Household members with roles
- Category hierarchy visualization
- Pattern statistics and state distributions

### Running the API

```bash
# Start the FastAPI server
uvicorn examples.finance_tracker.organisms.api.app:app --reload

# API will be available at:
# - http://localhost:8000
# - API docs: http://localhost:8000/docs
# - Health check: http://localhost:8000/health
```

### API Endpoints

The application exposes complete REST APIs for all features:

- **Households**: `/api/households` - CRUD operations for households
- **Users**: `/api/users` - User management with profile data
- **Accounts**: `/api/accounts` - Account CRUD and balance management
- **Categories**: `/api/categories` - Hierarchical category management
- **Transactions**: `/api/transactions` - Transaction CRUD plus business operations:
  - `POST /api/transactions/{id}/categorize` - Assign category
  - `POST /api/transactions/{id}/assign-users` - Assign users
  - `POST /api/transactions/{id}/activate` - Activate transaction
  - `GET /api/transactions/pending/` - Get pending transactions
  - `GET /api/transactions/by-account/{account_id}` - Filter by account
- **Memberships**: `/api/memberships` - User-household relationships with role management
- **Ownership**: `/api/ownership` - User-account access control

## Troubleshooting

### Database Connection Issues

**Error:** `connection refused` or `database does not exist`

```bash
# Check if PostgreSQL is running
make services-status

# If not running, start it
make services-up

# Check if finance_tracker_demo database exists
make db-shell
# Then in psql:
\l  # List databases
# If finance_tracker_demo is missing, run the demo to create it:
python examples/finance_tracker/demo_rich.py --seed
```

### Port Already in Use

**Error:** `port 5432 already in use`

```bash
# Check what's using the port
lsof -i :5432  # macOS/Linux

# Option 1: Stop the conflicting service
# If it's another PostgreSQL instance, stop it first

# Option 2: Change the port in docker-compose.yml
# Edit: DB_PORT=5433 in .env (then use 5433 in DATABASE_URL)
```

### Services Won't Start

```bash
# Clean everything and start fresh
make services-clean  # WARNING: Deletes all data
make services-up
make services-init

# Check Docker logs
docker-compose logs postgres
docker-compose logs redis
```

### Demo Script Fails

```bash
# Make sure services are running and healthy
make services-status
make services-check

# Try without seeding first
python examples/finance_tracker/demo_rich.py

# If that works, try with seed
python examples/finance_tracker/demo_rich.py --seed

# Check database URL is correct
python -c "from examples.finance_tracker.config.settings import settings; print(settings.DATABASE_URL)"
```

### Can't Connect to Web UIs

```bash
# Make sure you started with UI profile
make services-up-with-ui

# Check URLs
make services-ui-urls

# Verify containers are running
docker ps | grep pattern-stack
```

## Development

### Running Tests

```bash
# From repository root, run finance tracker tests
pytest examples/finance_tracker/__tests__/ -v

# Run with coverage
pytest examples/finance_tracker/__tests__/ --cov=examples.finance_tracker
```

The test suite includes:
- Unit tests for all features
- Model validation tests
- Service layer tests
- Pattern behavior verification

### Project Structure

Each feature follows a consistent structure:
```
features/[feature_name]/
├── __init__.py         # Exports for clean imports
├── models.py           # SQLAlchemy model with Pattern configuration
├── service.py          # Business logic and data operations
└── schemas/
    ├── input.py        # Pydantic schemas for creation/updates
    └── output.py       # Pydantic schemas for API responses
```

## Development Status

This is a **complete MVP implementation** demonstrating the full Pattern Stack framework:

- ✅ Phase 1: Project structure and models (BE-49)
- ✅ Phase 2: Data services with BaseService integration (BE-50, BE-52, BE-59)
- ✅ Phase 3: Business logic and state management (BE-78)
- ✅ Phase 4: API endpoints with FastAPI routers (BE-78)
- ✅ Phase 5: Rich demo with sample data and visualization (BE-79)

### Future Enhancements

- [ ] Molecules layer: Domain entities composing multiple services
- [ ] Workflows: Multi-entity orchestration (e.g., bulk transaction import)
- [ ] Budget management: Monthly budgets by category
- [ ] Financial reports: Analytics and spending insights
- [ ] Recurring transactions: Automated transaction creation
- [ ] Data export: CSV/Excel export functionality

## Technology Stack

- **Framework**: Pattern Stack (Atomic Architecture v2.1)
- **Database**: PostgreSQL with SQLAlchemy 2.0+ ORM
- **API**: FastAPI with Pydantic validation
- **Demo UI**: Rich console library for beautiful terminal output
- **Testing**: Pytest with 80% coverage requirement
- **Type Safety**: Full type hints with MyPy validation

## Key Learnings

This demo showcases several Pattern Stack best practices:

1. **Clean Separation**: Features are isolated, molecules compose them, organisms expose them
2. **Pattern Composition**: Single entity uses multiple patterns (e.g., Transaction is both Event and Actor)
3. **Type Safety**: Pydantic schemas ensure API contract compliance
4. **State Machines**: EventPattern provides built-in state management
5. **Hierarchies**: CategoricalPattern enables parent/child relationships
6. **Relationships**: RelationalPattern manages entity connections with lifecycle
7. **Field Abstraction**: Simple, intuitive field definitions without SQLAlchemy boilerplate

## License

This demo application is part of the Pattern Stack framework and follows the same license terms.
