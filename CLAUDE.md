# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Pattern Stack is a Python framework implementing Atomic Architecture v2.1 - a layered architecture pattern for building maintainable CRM-style applications. The project is currently in Phase 1 development (Core Framework).

## Strategic Context

**backend-patterns** is the core Python package providing Pattern classes, Field metadata, and BaseService. It is a foundational component of the broader Pattern Stack ecosystem.

Pattern Stack Python is evolving into a **unified data platform** for Data Engineers. See:
- `../pattern-stack/docs/PLAN-python-data-platform.md` - Full product vision
- `../pattern-stack/CLAUDE.md` - CLI and codegen context

**Why this matters for backend-patterns:**
- The `Field` class with semantic metadata (`measure`, `dimension`, `ui_*`) is the core innovation
- Pattern classes (Actor, Event, Catalog) provide domain modeling primitives
- These concepts translate directly to data engineering (dbt entities, metrics, dimensions)
- The framework stays Python because the data ecosystem (dbt, SQLMesh, MetricFlow, dlt) is Python

## Claude Code Workflows

**For AI-assisted development workflows**, see `.claude/commands/README.md` for:
- `/plan` - Decompose requirements into Linear issues with specs
- `/feature` - Generate detailed implementation specs
- `/implement` - TDD implementation with quality gates
- `/test` - Run comprehensive quality checks
- `/pr` - Create pull requests with full traceability

Complete workflow system with session logging, branch safety, and Linear integration.

## Commands

### Development Setup
```bash
# Install dependencies with uv
uv sync --extra dev --extra test

# Install pre-commit hooks
make pre-commit-install
```

### Testing
```bash
# Run all tests with 80% coverage requirement
make test

# Run tests exactly as in CI
make test-ci

# Run specific test types
make test-unit        # Unit tests only
make test-integration # Integration tests
make test-minio       # MinIO storage tests (requires: make services-up)
make test-benchmark   # Performance benchmarks
make test-watch      # Watch mode for development
make test-fast       # Quick tests without slow tests
```

### Code Quality
```bash
# Run all quality checks (lint, type-check, validate )
make ci

# Individual checks
make lint            # Run ruff linting
make format          # Auto-format code with ruff
make typecheck       # Run MyPy type checking
make validate        # Run architecture validation
```

### Docker & Database
```bash
# CI Docker (mimics GitHub Actions)
make ci-docker       # Run complete CI pipeline in Docker
make ci-docker-matrix # Test on Python 3.11 & 3.12

# Local Development Services
make services-up     # Start core services (PostgreSQL, Redis, MinIO)
make services-up-with-ui # Include web UIs (Adminer, Redis Commander)
make services-init   # Initialize databases with schemas and data
make services-down   # Stop all services
make services-clean  # Remove all data (WARNING!)

# Database operations
make db-up           # Start PostgreSQL only
make db-down         # Stop PostgreSQL
make db-reset        # Reset database
make migrate         # Run migrations
make db-shell        # PostgreSQL CLI
make redis-cli       # Redis CLI
make adminer         # Open PostgreSQL web UI
```

## Architecture

Pattern Stack is a framework implementing Atomic Architecture v2.1 principles. The framework itself is **atoms-only**, providing building blocks for user applications to build their own features, molecules, and organisms.

### Pattern Stack Framework (atoms/ only)

**Foundation building blocks** - Domain-agnostic utilities and base functionality
- `app/`: Application factory (`create_app()`, lifespan, middleware, health endpoints)
- `api/`: API utilities (pagination, responses, exceptions)
- `cache/`: Caching subsystem with memory/Redis backends
- `config/`: Application configuration and settings
- `data/`: Database layer (SQLAlchemy base, sessions, mixins)
- `patterns/`: Pattern base classes (BasePattern, CatalogPattern, etc.)
- `security/`: Authentication, JWT, hashing
- `shared/`: Core dependencies (events, logging, config)
- `validators/`: Reusable field validators

**Infrastructure Subsystems** (atoms with swappable backends):
- `cache/`: Caching with memory/Redis backends
- See `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` for details

**Import Rules**: Atoms can only import from other atoms (preferably `shared/`)

### Building User Applications

Users build features, molecules, and organisms in their own applications:

**Features Layer** (your app)
- **Data Services** - CRUD operations for specific database models
- Each feature handles ONE model/table only
- Structure: `models.py`, `schemas/`, `service.py`, `repository.py`
- Services contain pure data operations, NO cross-feature logic
- Import Rules: Can only import from atoms, never from other features

**Molecules Layer** (your app)
- **Domain Entities & Orchestration** - Compose services into business objects
- `entities/`: Domain objects that compose multiple services
- `apis/`: Permission facades for entities
- `workflows/`: Multi-entity orchestration
- Import Rules: Can import from your features and atoms

**Organisms Layer** (your app)
- **User Interfaces** - Expose functionality through various protocols
- `api/`: HTTP APIs (FastAPI)
- `cli/`: Command-line interfaces
- `mcp/`: Model Context Protocol interfaces
- Import Rules: Can import from all your lower layers and atoms

### Creating Applications

```python
from pattern_stack.atoms.app import create_app
from my_app.config import get_settings

# Create pre-configured FastAPI app
app = create_app(get_settings())

# Add your routes
from my_app.organisms.api import routers
app.include_router(routers.users)
app.include_router(routers.products)
```

See `examples/finance_tracker/` for a complete reference implementation.

### Atomic Architecture Principles

1. **Unidirectional Dependencies**: Dependencies flow downward only (Organisms → Molecules → Features → Atoms)
2. **Services vs Entities**:
   - Services (Features) handle data for ONE model
   - Entities (Molecules) compose multiple services into domain objects
3. **No Cross-Feature Imports**: Features are isolated from each other
4. **Clean Boundaries**: No business logic in models, no permissions in services

## Core Framework Components

### AtomicLoader (`pattern_stack/core/loader.py`)
Auto-discovers and loads atomic components at runtime with zero configuration.

### DomainRegistry (`pattern_stack/core/registry.py`)
Tracks all components to enable framework services and dependency injection.

### ArchitectureValidator (`pattern_stack/core/validator.py`)
Enforces Atomic Architecture rules and validates import directions.

### Field Abstraction (`pattern_stack/atoms/patterns/field.py`)
Clean, intuitive model field definitions without SQLAlchemy boilerplate.

**Key Benefits:**
- No need to understand `Mapped[]` or `mapped_column()` syntax
- Progressive enhancement: start simple, add constraints as needed
- Type-safe with built-in validation
- Consistent with modern Python frameworks

**Basic Usage:**
```python
from pattern_stack.atoms.patterns import BasePattern, Field

class Product(BasePattern):
    __tablename__ = "products"

    # Simple fields - just type and constraints
    name = Field(str, required=True, max_length=100)
    price = Field(Decimal, required=True, min=0.01)
    stock = Field(int, default=0, min=0)
    status = Field(str, default="draft", choices=["draft", "published"])

    # Foreign keys made simple
    category_id = Field(UUID, foreign_key="categories.id", required=True, index=True)
```

**Common Parameters:**
- `required=True` - Non-nullable field
- `nullable=True` - Explicitly nullable
- `default=value` - Python default value
- `server_default=text("NOW()")` - SQL default
- `unique=True` - Unique constraint
- `index=True` - Create database index
- `max_length=N` - String max length
- `min=N`, `max=N` - Numeric bounds
- `choices=[...]` - Valid values list
- `foreign_key="table.column"` - Foreign key constraint

**Documentation:**
- [FIELD_ABSTRACTION.md](docs/FIELD_ABSTRACTION.md) - Complete Field guide
- [FIELD_MIGRATION_GUIDE.md](docs/FIELD_MIGRATION_GUIDE.md) - Migration from SQLAlchemy

## Testing Strategy

- Framework tests in `pattern_stack/__tests__/`
- Test markers: `unit`, `integration`, `slow`, `postgres`, `architecture`, `minio`
- Minimum 80% coverage requirement on framework code
- Use `pattern_stack.testing` utilities for test fixtures and factories
- User application tests follow same structure in their own projects

### MinIO Integration Tests

- Storage subsystem tests are marked with `@pytest.mark.minio`
- **CI Behavior**: MinIO tests are excluded from CI runs (too slow, requires service setup)
- **Local Testing**: Run `make services-up` first, then `make test-minio`
- **Future**: Dedicated integration test workflow planned for storage-related PRs

## Current Development Status

The framework is in Phase 1 (Core Framework) development:
- ✅ Core loader, registry, and validator implemented
- ✅ Built-in atoms (app factory, data, security, validators, config, api, cache)
- ✅ Application factory with health/ready endpoints
- ✅ Testing framework with fixtures and factories
- ✅ Architecture validation CLI
- ✅ Clear atoms-only framework boundary
- 📋 Phase 2 (CRM Intelligence with entity base classes) planned for Q2 2025

See `examples/finance_tracker/` for reference implementation showing how users build features, molecules, and organisms in their applications.

## Important Notes

- Python 3.11+ required
- Uses `uv` for dependency management
- SQLAlchemy 2.0+ for ORM
- FastAPI for HTTP APIs
- Async-first design
- Type hints throughout (enforced by MyPy)
- Ruff for linting and formatting

## TP (Task Patterns) CLI

The `tp` command is a comprehensive task management tool designed for AI-assisted development workflows in the Pattern Stack project.

### Core Task Management
- **`tp context`** - Shows current work status (in progress, todo, completed)
- **`tp add "task title"`** - Quick task creation during conversations
- **`tp working <ID>`** - Mark tasks as in progress
- **`tp done <ID>`** - Mark tasks complete (with celebration!)
- **`tp show <ID>`** - View detailed task information
- **`tp update <ID>`** - Update task fields
- **`tp comment <ID> <message>`** - Add comments to tasks

### Team & Organization Management
- **Team Operations**: List, create, show stats, set defaults, apply templates
- **Multi-team Support**: 19 teams available (BE, DUG, TASK, etc.)
- **Team Analytics**: Performance metrics and statistics
- **Team Templates**: Standardized team creation

### Label System
- **Hierarchical Labels**: `group:label` format (e.g., `type:feature`, `area:tasks`)
- **Label Templates**: Pre-configured label sets (`task-patterns`, `engineering`)
- **Label Groups**: `type`, `area`, `stage`, `layer`, `backend`
- **Bulk Operations**: Create multiple labels efficiently

### Workflow Management
- **`tp refine`** - Move issues between workflow states (sprint planning)
- **Dry-run Support** - Preview changes before applying
- **State Transitions** - Manage issue lifecycle (draft → in progress → done)
- **Sprint Planning** - Batch operations for workflow management

### Configuration & Setup
- **Local/Global Config** - Project-specific and global settings
- **Team Filtering** - Focus on specific teams
- **Backend Support** - Currently Linear, more backends planned
- **Environment Management** - Development, staging, production modes

### AI Integration Features
- **`tp ai-context`** - Comprehensive context for AI assistants
- **Collaborative Workflow** - Designed for human-AI task collaboration
- **Architecture Awareness** - Understands Pattern Stack's atomic architecture
- **Auto-documentation** - Suggests Co-Authored-By: Claude commits

### Current Project Context
- **Version**: 1.1.0
- **Active Team**: BE (backend-patterns)
- **Backend**: Linear integration
- **Current Work**: Complex patterns implementation (Catalog, Actor, Temporal, Hierarchical)
- **Architecture**: Atoms → Features → Molecules → Organisms layers

The tool integrates seamlessly with Linear for issue tracking while maintaining abstraction for future backends.
