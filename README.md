# Pattern Stack

A Python framework implementing Atomic Architecture v2.5 - a layered architecture pattern for building maintainable applications.

## Key Features

- **🎯 Field Abstraction**: Clean, intuitive model definitions without SQLAlchemy boilerplate
- **🧬 Reusable Patterns**: Mix-and-match behavioral patterns (Catalog, Actor, Temporal, Hierarchical)
- **🏗️ Atomic Architecture**: Clear separation of concerns with unidirectional dependencies
- **🚀 Progressive Enhancement**: Start simple, add complexity only when needed
- **🔄 Event System**: Built-in event bus for decoupled communication
- **💾 Cache Subsystem**: Swappable cache backends (Memory, Redis)
- **🛡️ Type-Safe**: Full type hints with MyPy validation

## Installation

### As a Package Dependency

```bash
# Using uv (recommended)
uv add pattern-stack

# Or with pip
pip install pattern-stack

# Or from git
uv add git+https://github.com/pattern-stack/backend-patterns.git

# Or for local development (editable)
uv add -e /path/to/pattern-stack
```

### For Development

```bash
# Clone the repository
git clone https://github.com/pattern-stack/backend-patterns.git
cd backend-patterns

# Install with uv
uv sync --extra dev --extra test

# Install pre-commit hooks
make pre-commit-install

# Start local services
make services-up-with-ui
```

## Quick Start

```python
from pattern_stack.atoms.patterns import BasePattern, Field, CatalogPattern, ActorPattern
from decimal import Decimal

# Simple model using Field abstraction - no SQLAlchemy knowledge needed!
class Task(BasePattern):
    __tablename__ = "tasks"

    title = Field(str, required=True, max_length=200)
    description = Field(str, nullable=True, max_length=1000)
    completed = Field(bool, default=False)
    priority = Field(int, default=3, min=1, max=5)

# Advanced model combining patterns with Field
class Product(CatalogPattern, ActorPattern):
    __tablename__ = "products"
    __actor_type__ = ActorType.SYSTEM

    # CatalogPattern provides: name, code, description, is_active, display_order
    # ActorPattern provides: actor_id, actor_type, created_by, updated_by

    # Add domain-specific fields using Field abstraction:
    price = Field(Decimal, required=True, min=0.01, max=999999.99)
    stock_quantity = Field(int, default=0, min=0)
    category = Field(str, required=True, choices=["electronics", "clothing", "food"])
```

### Field Abstraction Benefits

Pattern Stack's Field abstraction eliminates the need for SQLAlchemy boilerplate:

```python
# Clean, intuitive field definitions
email = Field(str, required=True, unique=True, max_length=320)
age = Field(int, min=0, max=150)
status = Field(str, default="active", choices=["active", "pending", "archived"])

# Instead of verbose SQLAlchemy syntax:
# email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
```

## Architecture Overview

Pattern Stack follows Atomic Architecture v2.5 with the Pattern/Service/Entity model:

### Core Principles
1. **Unidirectional Dependencies**: Dependencies flow downward only (Organisms → Molecules → Features → Atoms)
2. **Single Responsibility**: Each layer has one clear purpose
3. **Pattern-Based Development**: Reusable patterns for common behaviors
4. **Clean Boundaries**: No business logic in models, no permissions in services

### Architecture Layers

#### 1. **Atoms** - Foundation Building Blocks
Domain-agnostic utilities and base functionality:
- `patterns/` - Reusable behavioral patterns (Base, Catalog, Actor, Temporal, Hierarchical)
- `shared/` - Core dependencies (events, settings, infrastructure)
- `data/` - Database layer (SQLAlchemy base, sessions, mixins)
- `security/` - Authentication, JWT, hashing, permissions
- `validators/` - Reusable field validators
- `api/` - API utilities (pagination, responses, exceptions)
- `cache/` - Caching infrastructure (memory/Redis backends)
- `config/` - Application configuration

#### 2. **Features** - Data Services
Pure data operations for specific models:
- Each feature handles ONE model/table
- Models use patterns for common behaviors
- Services contain CRUD + data-specific logic
- NO cross-feature imports
- NO permission checks (assumed authorized)

#### 3. **Molecules** - Domain Entities & Orchestration
Business logic and multi-service coordination:
- `entities/` - Domain objects composing multiple services
- `apis/` - Permission facades for entity operations
- `workflows/` - Multi-entity orchestration
- `aggregates/` - Complex domain aggregates with invariants

#### 4. **Organisms** - User Interfaces
Protocol-specific interfaces exposing functionality:
- `api/` - HTTP APIs (FastAPI routers)
- `cli/` - Command-line interfaces
- `mcp/` - Model Context Protocol interfaces
- `dependencies/` - Dependency injection
- `middleware/` - Cross-cutting concerns

## Pattern System

The Pattern System provides reusable behaviors that can be mixed into models:

### Available Patterns

#### **BasePattern**
Foundation for all patterns with change tracking, IDs, and timestamps:
- Provides: `id`, `created_at`, `updated_at`, change tracking
- Use for: All domain models

#### **CatalogPattern**
For reference/lookup data (categories, types, statuses):
- Provides: `name`, `code`, `description`, `display_order`, `is_active`, `metadata`
- Use for: Reference data, configuration items, lookup tables

#### **ActorPattern**
For entities with ownership/authorship:
- Provides: `actor_type`, `actor_id`, `created_by`, `updated_by`
- Use for: User-owned resources, audit trails

#### **TemporalPattern**
For time-series and versioned data:
- Provides: `valid_from`, `valid_to`, `is_current`, `version`
- Use for: Historical data, versioning, time-based validity

#### **HierarchicalPattern**
For tree structures and nested entities:
- Provides: `parent_id`, `path`, `depth`, `position`, parent/children relationships
- Use for: Organizations, folders, category trees

### Pattern Composition
Patterns can be combined through multiple inheritance:

```python
class Document(BasePattern, ActorPattern, TemporalPattern, HierarchicalPattern):
    """Document with ownership, versioning, and folder structure."""
    __tablename__ = "documents"
    __actor_type__ = ActorType.USER

    # All pattern fields are inherited
    # Only add domain-specific fields using Field abstraction
    content = Field(str, required=True, description="Document content")
    mime_type = Field(str, max_length=100, default="text/plain")
    file_size = Field(int, min=0, description="Size in bytes")
```

## Services vs Entities: The Key Distinction

### Services (Features Layer)
- Handle data operations for **ONE** model/table
- Pure CRUD + data-specific logic
- No cross-domain knowledge
- No permission checks
- Example: `CategoryService` only manages Category records

### Domain Entities (Molecules Layer)
- Compose **multiple** services
- Implement business logic and rules
- Handle cross-domain operations
- Coordinate complex workflows
- Example: `FinancialEntity` combines Account, Transaction, and Budget services

```python
# Service: focused on one model
class CategoryService:
    async def create(self, db, data, actor_id) -> Category:
        # Just creates a category

# Entity: orchestrates multiple services
class FinancialEntity:
    async def create_transaction_with_budget_check(self, ...):
        # Uses budget service, category service, AND transaction service
```

## Infrastructure Subsystems

### Cache Subsystem
Pluggable caching with swappable backends:
- Memory backend (default)
- Redis backend (for distributed systems)
- Decorator-based caching
- Automatic serialization/deserialization

### Event System
Unified event handling:
- Event bus for pub/sub
- Async and sync event handlers
- Event persistence options
- Integration with patterns for automatic events

### Rate Limiting (Planned)
Request throttling and quota management

### Local Development Services

Start pre-configured services:

```bash
# PostgreSQL, Redis, MinIO with web UIs
make services-up-with-ui

# Access web UIs
# PostgreSQL: http://localhost:8080 (Adminer)
# Redis: http://localhost:8081 (Redis Commander)
# MinIO: http://localhost:9001 (MinIO Console)
```

## Testing

```bash
# Run all tests
make test

# Run specific test types
make test-unit
make test-integration
make test-benchmark

# Run with watch mode
make test-watch
```

## Code Quality

```bash
# Run all checks (lint, type-check, validate)
make ci

# Individual checks
make lint       # Ruff linting
make format     # Auto-format code
make typecheck  # MyPy type checking
make validate   # Architecture validation
```

## Requirements

- Python 3.11+
- PostgreSQL 15+ (for persistence)
- Redis 7+ (optional, for caching)
- Docker (for local services)

## Documentation

- [Architecture v2.5 Guide](./.claude/ai-docs/architecture-v2.5.md) - Complete architecture reference
- [Field Abstraction Guide](./docs/FIELD_ABSTRACTION.md) - Clean model field definitions
- [Field Migration Guide](./docs/FIELD_MIGRATION_GUIDE.md) - Migrating from SQLAlchemy
- [Local Services Setup](./LOCAL_SERVICES.md) - Docker services configuration
- [Claude AI Integration](./CLAUDE.md) - AI assistant configuration

## Current Status

Phase 1 (Core Framework) - In Development:
- ✅ Core loader, registry, validator
- ✅ Built-in atoms (data, security, validators, config, api)
- ✅ Cache subsystem with Redis support
- ✅ Unified event system
- ✅ Testing framework
- ✅ Local development services
- 🚧 Additional patterns and features

## License

MIT
