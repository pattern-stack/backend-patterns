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
# Run all quality checks (lint, type-check, validate)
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

## AI Workflows & Commands

> **Session Reminder**: When starting a new session, consider using one of these structured workflows:
> - `"Let's start a discovery on [topic]"` - For new features or architectural decisions
> - `"Review my notes in the design docs"` - For design review and feedback
> - `"Convert the [topic] decision to issues"` - For creating Linear tickets from designs

### Available Workflows

#### 1. Discovery Workflow (`discovery-*`)
**Purpose**: Explore technical decisions and create actionable work items

**Commands**:
- `discovery-init`: Start exploration with problem statement
- `discovery-analyze`: Compare approaches systematically
- `discovery-decide`: Document decision in ADR
- `discovery-to-issues`: Generate Linear/GitHub issues

**Example Usage**:
```
User: "Let's start a discovery on caching strategy"
User: "Let's analyze the caching approaches"
User: "Document the Redis decision"
User: "Convert this to Linear issues"
```

#### 2. Design Workflow (`design-*`)
**Purpose**: Create and refine architectural designs iteratively

**Commands**:
- `design-explore`: Create multiple design drafts
- `design-review`: Review inline notes systematically
- `design-consolidate`: Organize and finalize documents

**Example Usage**:
```
User: "Let's explore how Pattern Stack handles multi-tenancy"
User: "Review my notes in the design docs"
User: "Let's consolidate these designs"
```

#### 3. AI-Assisted Design Process
**Purpose**: Collaborative design iteration with structured phases

**Process**:
1. Open exploration of approaches
2. Challenge and refine proposals
3. Validate with real examples
4. Document decisions in ADRs

**Key Phrases**:
- "This doesn't feel right" - Triggers refinement
- "How does this handle [case]?" - Prompts validation
- "Let's go with [option]" - Makes decisions
- "Document this decision" - Creates ADR

#### 4. Linear Integration Workflow
**Purpose**: Manage Linear issues directly from design decisions

**Commands**:
- Create epics from design documents
- Update issue states based on progress
- Add implementation notes to issues
- Link issues to ADRs and specs

**Example Usage**:
```
User: "Create a Linear epic for the Pattern Stack framework"
User: "Update BE-10 to in-progress"
User: "Add these notes to the issue"
```

### Workflow Best Practices

1. **Start with Discovery**: For new features or major decisions
2. **Use Design Review**: When you have notes/questions in documents
3. **Document in ADRs**: Capture the "why" behind decisions
4. **Create Issues Early**: Convert decisions to actionable work items
5. **Link Everything**: ADRs → Issues → PRs → Documentation

### Quick Reference

| Need | Command/Phrase | Creates |
|------|---------------|---------|
| Explore new feature | "Let's start a discovery on X" | Context doc, exploration drafts |
| Compare approaches | "Let's analyze the X approaches" | Comparison matrix, recommendations |
| Make decision | "Document the decision for X" | ADR with rationale |
| Create work items | "Convert this to Linear issues" | Epic and task hierarchy |
| Review design | "Review my notes" | Structured feedback document |
| Refine design | "This doesn't feel right" | Alternative approaches |

### Session Startup Checklist

When starting a new session, consider:
- [ ] Any pending discoveries to continue?
- [ ] Design documents with unresolved notes?
- [ ] ADRs that need Linear issues created?
- [ ] Implementation work that needs design first?

Use the workflows above to maintain structured, traceable development from idea to implementation
