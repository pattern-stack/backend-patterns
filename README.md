# Pattern Stack

A Python framework implementing Atomic Architecture v2.1 - a layered architecture pattern for building maintainable applications.

## Key Features

- **🎯 Field Abstraction**: Clean, intuitive model definitions without SQLAlchemy boilerplate
- **🧬 Reusable Patterns**: Mix-and-match behavioral patterns (Catalog, Actor, Event, Categorical, Relational)
- **🏗️ Atomic Architecture**: Clear separation of concerns with unidirectional dependencies
- **🚀 Progressive Enhancement**: Start simple, add complexity only when needed
- **🔄 Event System**: Built-in event bus for decoupled communication
- **💾 Cache Subsystem**: Swappable cache backends (Memory, Redis)
- **🛡️ Type-Safe**: Full type hints with MyPy validation

## Installation

### As a Package Dependency

**Note:** Pattern Stack is not yet published to PyPI. Install from GitHub:

```bash
# Using uv (recommended)
uv add git+https://github.com/pattern-stack/backend-patterns.git

# Or with pip
pip install git+https://github.com/pattern-stack/backend-patterns.git

# For a specific version/tag
uv add git+https://github.com/pattern-stack/backend-patterns.git@v0.1.0

# For local development (editable install)
git clone https://github.com/pattern-stack/backend-patterns.git
cd backend-patterns
uv add -e .
```

**Coming soon:** PyPI package installation with `uv add pattern-stack`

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

### Zero-Config FastAPI Application

Get started with a fully configured application in seconds:

```python
from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.config.settings import get_settings

# Create app with automatic event system, database, and API setup
app = create_app(get_settings())

# That's it! You now have:
# - Event system with auto-configured backend (database/memory)
# - Health and readiness endpoints (/health, /ready)
# - CORS and logging middleware
# - Exception handling
```

### Simple Models with Field Abstraction

```python
from pattern_stack.atoms.patterns import BasePattern, Field, CatalogPattern, EventPattern
from decimal import Decimal

# Simple model using Field abstraction - no SQLAlchemy knowledge needed!
class Task(BasePattern):
    __tablename__ = "tasks"

    title = Field(str, required=True, max_length=200)
    description = Field(str, nullable=True, max_length=1000)
    completed = Field(bool, default=False)
    priority = Field(int, default=3, min=1, max=5)

# Advanced model combining patterns with Field
class Product(CatalogPattern, EventPattern):
    """Product with inventory management and lifecycle states."""
    __tablename__ = "products"

    class Pattern:
        # CatalogPattern config
        entity = "product"
        reference_prefix = "PROD"

        # EventPattern config - state machine
        states = {
            "draft": ["published", "discontinued"],
            "published": ["out_of_stock", "discontinued"],
            "out_of_stock": ["published", "discontinued"],
            "discontinued": []
        }
        initial_state = "draft"

        # Both patterns support change tracking
        track_changes = True
        emit_state_transitions = True

    # CatalogPattern provides: name, code, description, is_active, display_order,
    #                          stock_quantity, reserved_quantity, pricing fields
    # EventPattern provides: state, state transitions, event emission

    # Add domain-specific fields using Field abstraction:
    warranty_months = Field(int, default=12, min=0, max=120)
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

Pattern Stack is a **framework** implementing Atomic Architecture v2.1 principles. The framework provides building blocks (atoms/) that users integrate into their applications to build features/, molecules/, and organisms/.

### Core Principles
1. **Unidirectional Dependencies**: Dependencies flow downward only (Organisms → Molecules → Features → Atoms)
2. **Single Responsibility**: Each layer has one clear purpose
3. **Pattern-Based Development**: Reusable patterns for common behaviors
4. **Clean Boundaries**: No business logic in models, no permissions in services

### Framework Structure (atoms/ only)

#### **Atoms** - Foundation Building Blocks
Domain-agnostic utilities and base functionality:
- `app/` - Application factory (`create_app()`, lifespan, middleware, health endpoints)
- `patterns/` - Reusable behavioral patterns (Base, Catalog, Actor, Event, Categorical, Relational)
- `shared/` - Core dependencies (events, settings, infrastructure)
- `data/` - Database layer (SQLAlchemy base, sessions, mixins)
- `security/` - Authentication, JWT, hashing, permissions
- `validators/` - Reusable field validators
- `api/` - API utilities (pagination, responses, exceptions)
- `cache/` - Caching infrastructure (memory/Redis backends)
- `config/` - Application configuration

### User Application Structure

Users build their own features, molecules, and organisms in their applications:

#### **Features** - Data Services (your app)
Pure data operations for specific models:
- Each feature handles ONE model/table
- Models use patterns for common behaviors
- Services contain CRUD + data-specific logic
- NO cross-feature imports
- NO permission checks (assumed authorized)

#### **Molecules** - Domain Entities & Orchestration (your app)
Business logic and multi-service coordination:
- `entities/` - Domain objects composing multiple services
- `apis/` - Permission facades for entity operations
- `workflows/` - Multi-entity orchestration
- `aggregates/` - Complex domain aggregates with invariants

#### **Organisms** - User Interfaces (your app)
Protocol-specific interfaces exposing functionality:
- `api/` - HTTP APIs (FastAPI routers)
- `cli/` - Command-line interfaces
- `mcp/` - Model Context Protocol interfaces
- `dependencies/` - Dependency injection
- `middleware/` - Cross-cutting concerns

## Pattern System

The Pattern System provides reusable behaviors that can be mixed into models.

**All patterns inherit from BasePattern**, which provides foundational functionality (ID, timestamps, change tracking). Higher-level patterns add specialized behaviors on top of this foundation.

### Pattern Hierarchy

```
BasePattern (id, created_at, updated_at, change tracking)
    ├── CatalogPattern (inventory, stock, pricing)
    ├── ActorPattern (identity, contact, activity)
    ├── EventPattern (state machine, transitions)
    ├── CategoricalPattern (tags, labels, categories)
    └── RelationalPattern (many-to-many relationships)
```

### Available Patterns

#### **BasePattern**
Foundation for all patterns with change tracking, IDs, and timestamps:
- Provides: `id` (UUID), `created_at`, `updated_at`, change tracking via events
- **All other patterns inherit from BasePattern**
- Use directly for: Simple models that don't need specialized catalog, actor, or state features
- Example: Simple entities like notes, comments, or basic records

#### **CatalogPattern** (extends BasePattern)
For inventory/catalog items with stock and pricing:
- **Inherits:** All BasePattern fields (id, timestamps, change tracking)
- **Adds:** `name`, `code`, `description`, `display_order`, `is_active`, `metadata`
- **Adds:** `stock_quantity`, `reserved_quantity`, `available_quantity` (calculated)
- **Adds:** `base_price`, `sale_price`, `cost_price`, `weight`, `dimensions`
- **Adds:** Stock operations (reserve, release, adjust, bulk updates)
- Use for: Products, inventory items, rentals, services with pricing
- Example: E-commerce products, rental equipment, service catalog

#### **ActorPattern** (extends BasePattern)
For entities that perform actions in the system:
- **Inherits:** All BasePattern fields (id, timestamps, change tracking)
- **Adds:** `display_name`, `actor_type`, `email`, `phone`, `profile_data`
- **Adds:** `external_id`, `integration_metadata` for external systems
- **Adds:** `last_activity_at`, `activity_count`, `record_activity()` method
- **Adds:** `reference_number` (e.g., "ACT-2024-ABC123")
- Actor types: `user`, `organization`, `system`, `service`, `account`
- Use for: User accounts, organizations, system services, API clients
- Example: User model, Organization model, SystemActor, ServiceAccount

#### **EventPattern** (extends BasePattern)
For entities with lifecycle state machines:
- **Inherits:** All BasePattern fields (id, timestamps, change tracking)
- **Adds:** `state`, `transition_to()`, state validation, event emission
- **Adds:** Configurable state machine via `Pattern.states` dict
- **Adds:** State transition hooks and event emission
- Use for: Entities with workflows (orders, tickets, approvals, rentals)
- Example: Transaction (pending → active), Order (draft → confirmed → shipped)

#### **CategoricalPattern** (extends BasePattern)
For flat categorization and tagging:
- **Inherits:** All BasePattern fields (id, timestamps, change tracking)
- **Adds:** `name`, `slug`, `color`, `icon`, `is_active`, `metadata`
- **Adds:** Tag and category management without hierarchy
- Use for: Tags, labels, types, statuses, simple categories
- Example: Blog tags, product types, ticket categories
- **Note:** For hierarchical categories, this pattern can be composed with future HierarchicalPattern

#### **RelationalPattern** (extends BasePattern)
For many-to-many relationships with metadata:
- **Inherits:** All BasePattern fields (id, timestamps, change tracking)
- **Adds:** `entity_a_type`, `entity_a_id`, `entity_b_type`, `entity_b_id`
- **Adds:** `relationship_type`, `relationship_metadata`, lifecycle fields
- **Adds:** Bidirectional relationship queries
- Use for: Memberships, favorites, follows, assignments, connections
- Example: User-Organization membership, User-Project assignment

### Pattern Composition
Patterns can be combined through multiple inheritance:

```python
from pattern_stack.atoms.patterns import ActorPattern, EventPattern

class User(ActorPattern, EventPattern):
    """User account with identity and lifecycle states."""
    __tablename__ = "users"

    class Pattern:
        # ActorPattern config
        entity = "user"
        reference_prefix = "USR"
        field_defaults = {"actor_type": "user"}

        # EventPattern config
        states = {
            "pending": ["active", "rejected"],
            "active": ["suspended", "archived"],
            "suspended": ["active", "archived"],
            "archived": []
        }
        initial_state = "pending"

        # Shared config
        track_changes = True
        emit_state_transitions = True

    # All pattern fields are inherited automatically
    # Add domain-specific fields using Field abstraction
    username = Field(str, required=True, unique=True, max_length=50)
    bio = Field(str, nullable=True, max_length=500)
```

### Real-World Pattern Examples

See `examples/pattern_composition.py` for complete working examples including:
- Simple inventory (CatalogPattern only)
- Stateful products (CatalogPattern + EventPattern)
- Categories with states (CategoricalPattern + EventPattern)
- Memberships (RelationalPattern + EventPattern)

### Ownership and Audit Tracking

**Important:** ActorPattern is NOT for tracking who created/updated records.

For ownership and audit trails, use:

#### **AuditMixin** - For created_by/updated_by tracking
```python
from pattern_stack.atoms.data.mixins import AuditMixin

class Transaction(AuditMixin, BasePattern):
    __tablename__ = "transactions"

    # AuditMixin adds: created_by (UUID), updated_by (UUID)
    amount = Field(Decimal, required=True)
    description = Field(str, max_length=500)
```

#### **Foreign Keys** - For simple ownership
```python
class Account(ActorPattern):
    __tablename__ = "accounts"

    # Direct ownership via foreign key
    household_id = Field(UUID, foreign_key="households.id", required=True)
```

#### **RelationalPattern** - For complex relationships
```python
class UserHousehold(RelationalPattern):
    """Many-to-many with role metadata."""
    __tablename__ = "user_households"

    # Inherits entity_a/b fields, relationship_type, metadata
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
    async def create(self, db, data) -> Category:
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
Zero-configuration event system with auto-configured backend:
- **Auto-Configuration**: Database backend in production, memory in testing
- **Event Bus**: Pub/sub for real-time notifications
- **Event Store**: Persistent audit trail with queryable history
- **Pattern Integration**: Automatic events for state changes and field updates
- **Intent Methods**: `notify()`, `audit()`, `broadcast()` for clear semantics
- **Hierarchical Control**: Configure behavior globally, per-pattern, or per-event

See [Event System Quick Start](./docs/events/quickstart.md) for zero-config usage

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
# Run all tests with 80% coverage requirement
make test

# Run tests exactly as in CI
make test-ci

# Run specific test types
make test-unit         # Unit tests only
make test-integration  # Integration tests
make test-benchmark    # Performance benchmarks

# Run with watch mode
make test-watch

# Run quick tests (skip slow tests)
make test-fast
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

- [Atomic Architecture Guide](./CLAUDE.md#architecture) - Complete architecture reference
- [Pattern Stack 2.5 Overview](./.claude/ai-docs/patternstack-2.5.md) - Detailed implementation guide
- [Field Abstraction Guide](./docs/FIELD_ABSTRACTION.md) - Clean model field definitions
- [Field Migration Guide](./docs/FIELD_MIGRATION_GUIDE.md) - Migrating from SQLAlchemy
- [Activity Tracking](./docs/activity_tracking.md) - Automatic activity tracking for ActorPattern
- [Local Services Setup](./LOCAL_SERVICES.md) - Docker services configuration
- [Pattern Composition Examples](./examples/pattern_composition.py) - Working code examples

## Current Status

Phase 1 (Core Framework) - In Development:
- ✅ Core loader, registry, validator
- ✅ Built-in atoms (data, security, validators, config, api)
- ✅ Cache subsystem with Redis support
- ✅ Unified event system
- ✅ Testing framework
- ✅ Local development services
- ✅ Pattern system (Base, Catalog, Actor, Event, Categorical, Relational)
- 🚧 Additional patterns (Temporal, Hierarchical - planned)

## License

MIT
