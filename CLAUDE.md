# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Pattern Stack is a Python framework implementing Atomic Architecture v2.1 - a layered architecture pattern for building maintainable CRM-style applications. The project is currently in Phase 1 development (Core Framework).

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

# Database operations
make db-up           # Start PostgreSQL
make db-down         # Stop PostgreSQL
make db-reset        # Reset database
make migrate         # Run migrations
```

## Architecture

Pattern Stack follows Atomic Architecture v2.1 with four distinct layers:

### 1. Atoms Layer (`pattern_stack/atoms/`)
**Foundation building blocks** - Domain-agnostic utilities and base functionality
- `shared/`: Core dependencies (settings, events, infra)
- `data/`: Database layer (SQLAlchemy base, sessions, mixins)
- `security/`: Authentication, JWT, hashing
- `config/`: Application configuration
- `validators/`: Reusable field validators
- `api/`: API utilities (pagination, responses, exceptions)

**Infrastructure Subsystems** (atoms with swappable backends):
- `cache/`: Caching with memory/Redis backends
- `rate_limit/`: Rate limiting (planned)
- See `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` for details

**Import Rules**: Atoms can only import from other atoms (preferably `shared/`)

### 2. Features Layer (`pattern_stack/features/`)
**Data Services** - CRUD operations for specific database models
- Each feature handles ONE model/table only
- Structure: `models.py`, `schemas/`, `service.py`, `repository.py`
- Services contain pure data operations, NO cross-feature logic
- Models are pure data representation with NO behavior methods

**Import Rules**: Features can only import from atoms, never from other features

### 3. Molecules Layer (`pattern_stack/molecules/`)
**Domain Entities & Orchestration** - Compose services into business objects
- `entities/`: Domain objects that compose multiple services
- `apis/`: Permission facades for entities
- `workflows/`: Multi-entity orchestration

**Import Rules**: Molecules can import from features and atoms

### 4. Organisms Layer (`pattern_stack/organisms/`)
**User Interfaces** - Expose functionality through various protocols
- `api/`: HTTP APIs (FastAPI)
- `cli/`: Command-line interfaces
- `mcp/`: Model Context Protocol interfaces

**Import Rules**: Organisms can import from all lower layers

### Key Principles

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

## Testing Strategy

- Tests mirror the architecture structure in `pattern_stack/__tests__/`
- Each layer has dedicated test directories
- Test markers: `unit`, `integration`, `slow`, `postgres`, `architecture`
- Minimum 80% coverage requirement
- Use `pattern_stack.testing` utilities for test fixtures and factories

## Current Development Status

The framework is in Phase 1 (Core Framework) development:
- ✅ Core loader, registry, and validator implemented
- ✅ Built-in atoms (data, security, validators, config, api)
- ✅ Testing framework with fixtures and factories
- ✅ Architecture validation CLI
- 🚧 Additional features and molecules being developed
- 📋 Phase 2 (CRM Intelligence with entity base classes) planned for Q2 2025

## Important Notes

- Python 3.11+ required
- Uses `uv` for dependency management
- SQLAlchemy 2.0+ for ORM
- FastAPI for HTTP APIs
- Async-first design
- Type hints throughout (enforced by MyPy)
- Ruff for linting and formatting
