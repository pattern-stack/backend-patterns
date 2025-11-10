# Pattern Stack AI Agent Guide

**For AI Assistants working with Pattern Stack projects**

This guide provides comprehensive information about Pattern Stack's capabilities, architecture, and development patterns. It's designed to help AI agents quickly understand what the framework can do and how to work with it effectively.

---

## Table of Contents

1. [What is Pattern Stack?](#what-is-pattern-stack)
2. [Architecture Overview](#architecture-overview)
3. [Available Patterns & Capabilities](#available-patterns--capabilities)
4. [Building Features](#building-features)
5. [Infrastructure Capabilities](#infrastructure-capabilities)
6. [Testing Approach](#testing-approach)
7. [Development Workflows](#development-workflows)
8. [Quick Reference: Where to Find Things](#quick-reference-where-to-find-things)

---

## What is Pattern Stack?

Pattern Stack is a Python framework implementing **Atomic Architecture v2.1** - a layered architecture pattern for building maintainable CRM-style applications with type safety, testability, and clear separation of concerns.

### Key Characteristics

- **Python 3.11+** with full type hints
- **Async-first** design using SQLAlchemy 2.0+
- **FastAPI** for HTTP APIs
- **TDD-focused** with comprehensive testing utilities
- **Architecture validation** - enforces layer boundaries automatically
- **Zero-configuration** auto-discovery via `AtomicLoader`

### Current Status

- Phase 1: Core Framework (STABLE)
- Phase 2: CRM Intelligence (Planned Q2 2025)

---

## Architecture Overview

Pattern Stack enforces **unidirectional dependencies** through four distinct layers:

```
┌─────────────────────────────────────────────┐
│ ORGANISMS - User Interfaces                 │
│ • api/ - FastAPI HTTP endpoints             │
│ • cli/ - Command-line interfaces            │
│ • mcp/ - Model Context Protocol             │
│ Imports: ↓ All layers                       │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│ MOLECULES - Business Logic & Orchestration  │
│ • entities/ - Domain objects                │
│ • apis/ - Permission facades                │
│ • workflows/ - Multi-entity orchestration   │
│ Imports: ↓ Features + Atoms                 │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│ FEATURES - Data Services (CRUD)             │
│ • One model per feature                     │
│ • models.py, schemas/, service.py           │
│ • Pure data operations only                 │
│ • NO cross-feature imports                  │
│ Imports: ↓ Atoms only                       │
└─────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────┐
│ ATOMS - Foundation Building Blocks          │
│ • shared/ - Core dependencies               │
│ • data/ - Database layer                    │
│ • security/ - Auth, JWT, hashing            │
│ • config/ - Application settings            │
│ • cache/ - Caching subsystem                │
│ • api/ - API utilities                      │
│ Imports: ↓ Other atoms only                 │
└─────────────────────────────────────────────┘
```

### Core Principles

1. **Unidirectional Dependencies** - Dependencies only flow downward
2. **Feature Isolation** - Features never import from each other
3. **Clean Boundaries** - No business logic in models, no permissions in services
4. **Services vs Entities**:
   - **Services** (Features): Handle CRUD for ONE model
   - **Entities** (Molecules): Compose multiple services into domain objects

### Architecture Validation

The framework automatically validates import directions:

```bash
# Validate architecture compliance
make validate

# Runs ArchitectureValidator to check:
# - No upward imports (features → molecules)
# - No cross-feature imports
# - No organism → organism imports
```

Located: `pattern_stack/core/validator.py`

---

## Available Patterns & Capabilities

Pattern Stack provides reusable patterns that models can inherit to gain specific capabilities.

### 1. ActorPattern

**Purpose**: Represents entities with identity, contact info, and activity tracking

**Provides**:
- `reference_number` - Unique identifier (e.g., `USR-2024-ABC123`)
- `display_name` - Primary display text
- `email`, `phone` - Contact information
- `profile_data` - Flexible JSONB metadata
- `activity_count` - Number of interactions
- `last_activity_at` - Timestamp of last activity
- `is_active` - Soft delete flag

**Configuration**:
```python
from pattern_stack.atoms.patterns import ActorPattern, Field
from uuid import UUID

class FinanceUser(ActorPattern):
    __tablename__ = "finance_users"

    # Configure the actor type and reference prefix
    actor_type = "user"
    reference_prefix = "USR"

    # Add domain-specific fields
    first_name = Field(str, required=True, max_length=100)
    last_name = Field(str, required=True, max_length=100)
    preferences = Field(dict, default={})

    # Computed properties
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
```

**Actor Types**: `"user"`, `"organization"`, `"account"`, or custom

**Example**: [examples/finance_tracker/features/finance_users/models.py](../examples/finance_tracker/features/finance_users/models.py)

---

### 2. CategoricalPattern

**Purpose**: Classification with visual elements and optional hierarchy

**Provides**:
- `name` - Category name
- `slug` - URL-friendly identifier
- `description` - Category description
- `color` - Hex color code (e.g., `#FF5733`)
- `icon` - Icon identifier
- `is_active` - Enable/disable flag
- `sort_order` - Display ordering

**Configuration**:
```python
from pattern_stack.atoms.patterns import CategoricalPattern, Field
from uuid import UUID

class Category(CategoricalPattern):
    __tablename__ = "categories"

    # Add hierarchy support (optional)
    parent_id = Field(UUID, foreign_key="categories.id", nullable=True, index=True)

    # Domain-specific fields
    category_type = Field(str, max_length=20, required=True, choices=["income", "expense"])
    default_budget_amount = Field(Decimal, nullable=True, min=0)

    # Computed properties
    @property
    def is_parent(self) -> bool:
        return self.parent_id is None

    @property
    def level(self) -> int:
        return 1 if self.is_parent else 2
```

**Example**: [examples/finance_tracker/features/categories/models.py](../examples/finance_tracker/features/categories/models.py)

---

### 3. EventPattern

**Purpose**: State machine management with automatic event emission

**Provides**:
- `state` - Current state
- State transition methods
- Automatic event emission on state changes
- Change tracking for field modifications

**Configuration**:
```python
from pattern_stack.atoms.patterns import EventPattern, Field
from uuid import UUID

class Transaction(EventPattern):
    __tablename__ = "transactions"

    # Configure state machine
    initial_state = "pending"
    valid_states = ["pending", "active"]
    valid_transitions = {
        "pending": ["active"],  # Only pending → active allowed
    }

    # Configure event behavior
    emit_state_transitions = True  # Emit events on state changes
    track_changes = True           # Track field changes
    change_retention = "2555d"     # 7 years for financial records

    # Domain fields
    account_id = Field(UUID, foreign_key="accounts.id", required=True, index=True)
    amount = Field(Decimal, required=True)
    description = Field(str, max_length=500, required=True)
    transaction_date = Field(date, required=True, index=True)

    # Convenience properties for state checking
    @property
    def is_pending(self) -> bool:
        return self.state == "pending"

    @property
    def is_active(self) -> bool:
        return self.state == "active"

# Usage
transaction = await service.get(db, transaction_id)
await transaction.transition_to("active")  # Emits state_changed event
```

**Events Automatically Created**:
- `state` events - State transitions
- `change` events - Field modifications (when `track_changes=True`)

**Event Storage**: All events stored in `system_events` table

**Example**: [examples/finance_tracker/features/transactions/models.py](../examples/finance_tracker/features/transactions/models.py)

---

### 4. RelationalPattern

**Purpose**: Represents relationships between two entities

**Provides**:
- `entity_a_id` - First entity ID
- `entity_b_id` - Second entity ID
- `relationship_metadata` - JSONB for flexible data
- `created_at`, `updated_at` - Timestamps

**Configuration**:
```python
from pattern_stack.atoms.patterns import RelationalPattern, Field
from uuid import UUID

class UserAccount(RelationalPattern):
    __tablename__ = "user_accounts"

    # Add permission flags
    can_view = Field(bool, default=True)
    can_write = Field(bool, default=False)

    # Convenience properties for semantic naming
    @property
    def user_id(self) -> UUID:
        return self.entity_a_id

    @property
    def account_id(self) -> UUID:
        return self.entity_b_id
```

**Combined Patterns**:

You can combine patterns for complex behavior:

```python
from pattern_stack.atoms.patterns import RelationalPattern, EventPattern

class UserHousehold(RelationalPattern, EventPattern):
    """Relationship with state machine (invitation workflow)"""
    __tablename__ = "user_households"

    # State machine configuration
    initial_state = "invited"
    valid_states = ["invited", "active", "suspended", "removed"]
    valid_transitions = {
        "invited": ["active", "removed"],
        "active": ["suspended", "removed"],
        "suspended": ["active", "removed"],
    }

    # Relationship fields
    role = Field(str, required=True, choices=["OWNER", "ADMIN", "MEMBER", "VIEWER"])
    invited_by = Field(UUID, nullable=True)
    invited_at = Field(datetime, default_factory=datetime.utcnow)
```

**Example**: [examples/finance_tracker/features/user_households/models.py](../examples/finance_tracker/features/user_households/models.py)

---

### 5. BasePattern

**Purpose**: Foundation for all patterns - provides core database functionality

**Provides**:
- `id` - UUID primary key
- `created_at` - Creation timestamp
- `updated_at` - Modification timestamp
- `reference_number` - Optional unique identifier
- SQLAlchemy metadata management

**Direct Usage** (when no pattern fits):
```python
from pattern_stack.atoms.patterns import BasePattern, Field

class CustomEntity(BasePattern):
    __tablename__ = "custom_entities"

    # Your custom fields
    name = Field(str, required=True, max_length=100)
    data = Field(dict, default={})
```

**Pattern Inheritance Chain**:
```
BasePattern
    ↓
ActorPattern / CategoricalPattern / EventPattern / RelationalPattern
    ↓
Your Models
```

**Location**: `pattern_stack/atoms/patterns/base.py`

---

## Building Features

### Feature Structure

Every feature follows this template:

```
features/
└── feature_name/
    ├── __init__.py         # Export public interface
    ├── models.py           # Database models (inherit from patterns)
    ├── schemas/            # Pydantic schemas
    │   ├── __init__.py
    │   ├── create.py       # Input validation
    │   ├── update.py       # Update validation
    │   └── response.py     # Output serialization
    ├── repository.py       # Database queries (optional)
    └── service.py          # Business logic for this model only
```

### 1. Models (Database Layer)

Use **Field abstraction** for clean model definitions:

```python
from pattern_stack.atoms.patterns import ActorPattern, Field
from decimal import Decimal
from uuid import UUID

class Account(ActorPattern):
    __tablename__ = "accounts"

    # Pattern configuration
    actor_type = "account"
    reference_prefix = "ACCT"

    # Domain fields with Field abstraction
    household_id = Field(
        UUID,
        foreign_key="households.id",
        required=True,
        index=True,
        description="Household that owns this account"
    )

    account_type = Field(
        str,
        max_length=20,
        required=True,
        index=True,
        choices=["checking", "savings", "credit_card", "investment"]
    )

    current_balance = Field(
        Decimal,
        default=Decimal("0.00"),
        required=True,
        description="Current account balance"
    )

    status = Field(
        str,
        max_length=20,
        default="active",
        required=True,
        choices=["active", "frozen", "closed"]
    )

    # Computed properties only (no behavior methods)
    @property
    def is_active(self) -> bool:
        return self.status == "active"

    @property
    def can_transact(self) -> bool:
        return self.status == "active" and self.current_balance >= 0
```

**Field Parameters**:
- `required=True` - Non-nullable
- `nullable=True` - Explicitly nullable
- `default=value` - Python default
- `server_default=text("NOW()")` - SQL default
- `unique=True` - Unique constraint
- `index=True` - Database index
- `max_length=N` - String max length
- `min=N`, `max=N` - Numeric bounds
- `choices=[...]` - Valid values
- `foreign_key="table.column"` - FK constraint
- `description="..."` - Documentation

**Documentation**:
- [docs/FIELD_ABSTRACTION.md](FIELD_ABSTRACTION.md) - Complete guide
- [docs/FIELD_MIGRATION_GUIDE.md](FIELD_MIGRATION_GUIDE.md) - Migration from SQLAlchemy

---

### 2. Schemas (Validation Layer)

Use Pydantic for input validation and output serialization:

**Input Schemas** (validation):
```python
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal
from uuid import UUID
from datetime import date

class TransactionCreate(BaseModel):
    """Validate incoming transaction data"""

    account_id: UUID
    amount: Decimal = Field(..., gt=0, description="Transaction amount (positive)")
    description: str = Field(..., min_length=1, max_length=500)
    transaction_date: date
    subcategory_id: UUID | None = None

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip()

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v

class TransactionUpdate(BaseModel):
    """Partial updates allowed"""

    description: str | None = Field(None, min_length=1, max_length=500)
    subcategory_id: UUID | None = None
    transaction_date: date | None = None
```

**Output Schemas** (serialization):
```python
from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime, date
from decimal import Decimal

class TransactionResponse(BaseModel):
    """API response format"""

    model_config = ConfigDict(
        from_attributes=True,  # Allow from ORM models
        json_encoders={
            Decimal: lambda v: str(v),  # Custom serialization
        }
    )

    # Core fields
    id: UUID
    reference_number: str
    account_id: UUID
    amount: Decimal
    description: str
    transaction_date: date
    state: str

    # Optional fields
    subcategory_id: UUID | None = None

    # Timestamps
    created_at: datetime
    updated_at: datetime

    # Computed properties from model
    is_pending: bool
    is_active: bool
    needs_categorization: bool
```

---

### 3. Services (Business Logic)

Inherit from `BaseService` to get CRUD operations:

```python
from pattern_stack.atoms.patterns.services import BaseService
from examples.finance_tracker.features.transactions.models import Transaction
from examples.finance_tracker.features.transactions.schemas import (
    TransactionCreate,
    TransactionUpdate,
)
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

class TransactionService(BaseService[Transaction, TransactionCreate, TransactionUpdate]):
    """Service for transaction management"""

    model = Transaction  # Specify the model

    # BaseService provides automatically:
    # - create(db, data) -> Transaction
    # - get(db, id) -> Transaction | None
    # - update(db, id, data) -> Transaction
    # - delete(db, id, soft=True) -> bool
    # - list(db, offset=0, limit=100, **filters) -> tuple[list[Transaction], int]
    # - exists(db, **filters) -> bool
    # - count(db, **filters) -> int

    # Add domain-specific methods
    async def import_transaction(
        self,
        db: AsyncSession,
        data: TransactionCreate,
    ) -> Transaction:
        """Import a new transaction in pending state"""
        return await self.create(db, data)

    async def assign_subcategory(
        self,
        db: AsyncSession,
        transaction_id: UUID,
        subcategory_id: UUID,
    ) -> Transaction:
        """Assign a subcategory to transaction"""
        # Validate subcategory exists
        from examples.finance_tracker.features.categories.service import CategoryService
        category_service = CategoryService()
        category = await category_service.get(db, subcategory_id)
        if not category:
            raise ValueError(f"Category {subcategory_id} not found")

        # Update transaction
        update_data = TransactionUpdate(subcategory_id=subcategory_id)
        return await self.update(db, transaction_id, update_data)

    async def activate(
        self,
        db: AsyncSession,
        transaction_id: UUID,
    ) -> Transaction:
        """Move transaction from pending to active"""
        transaction = await self.get(db, transaction_id)
        if not transaction:
            raise ValueError(f"Transaction {transaction_id} not found")

        # Transition state (emits event if configured)
        await transaction.transition_to("active")
        await db.commit()
        await db.refresh(transaction)
        return transaction

    async def get_pending(
        self,
        db: AsyncSession,
        account_id: UUID | None = None,
    ) -> list[Transaction]:
        """Get all pending transactions"""
        filters = {"state": "pending"}
        if account_id:
            filters["account_id"] = account_id

        transactions, _ = await self.list(db, **filters)
        return transactions
```

**Important Service Rules**:
1. Services handle ONE model only
2. NO cross-feature service imports in services (do it in molecules)
3. Pure data operations - complex orchestration goes in molecules
4. Use BaseService methods when possible

**Location**: `pattern_stack/atoms/patterns/services/base.py`

---

### 4. API Layer (Organisms)

FastAPI routers expose service functionality:

```python
from fastapi import APIRouter, HTTPException, status
from pattern_stack.organisms.api.dependencies.database import DatabaseSession
from examples.finance_tracker.features.transactions.service import TransactionService
from examples.finance_tracker.features.transactions.schemas import (
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
)
from examples.finance_tracker.atoms.exceptions import NotFoundError, BusinessRuleError
from uuid import UUID

router = APIRouter(prefix="/transactions", tags=["transactions"])
service = TransactionService()

@router.post("/", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    data: TransactionCreate,
    db: DatabaseSession,
) -> TransactionResponse:
    """Import a new transaction"""
    transaction = await service.import_transaction(db, data)
    return TransactionResponse.model_validate(transaction)

@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: UUID,
    db: DatabaseSession,
) -> TransactionResponse:
    """Get a specific transaction"""
    transaction = await service.get(db, transaction_id)
    if not transaction:
        raise NotFoundError(message=f"Transaction {transaction_id} not found")
    return TransactionResponse.model_validate(transaction)

@router.post("/{transaction_id}/activate", response_model=TransactionResponse)
async def activate_transaction(
    transaction_id: UUID,
    db: DatabaseSession,
) -> TransactionResponse:
    """Move transaction to active state"""
    try:
        transaction = await service.activate(db, transaction_id)
        return TransactionResponse.model_validate(transaction)
    except ValueError as e:
        if "not found" in str(e).lower():
            raise NotFoundError(message=str(e)) from e
        raise BusinessRuleError(message=str(e)) from e

@router.get("/", response_model=list[TransactionResponse])
async def list_transactions(
    db: DatabaseSession,
    account_id: UUID | None = None,
    state: str | None = None,
    offset: int = 0,
    limit: int = 100,
) -> list[TransactionResponse]:
    """List transactions with filters"""
    filters = {}
    if account_id:
        filters["account_id"] = account_id
    if state:
        filters["state"] = state

    transactions, total = await service.list(db, offset=offset, limit=limit, **filters)
    return [TransactionResponse.model_validate(t) for t in transactions]
```

**DatabaseSession Dependency**:
- Type: `Annotated[AsyncSession, Depends(get_db)]`
- Import: `from pattern_stack.organisms.api.dependencies.database import DatabaseSession`
- Provides: Async database session with automatic cleanup

**Example Application**: [examples/finance_tracker/organisms/api/app.py](../examples/finance_tracker/organisms/api/app.py)

---

### 5. Centralized Model Registry

**CRITICAL for SQLAlchemy Foreign Key Resolution**

Create `features/__init__.py` to import all models:

```python
"""
Centralized model registry for SQLAlchemy foreign key resolution.

This file imports all models to ensure they're registered with SQLAlchemy's
metadata before any foreign key relationships are processed. This prevents
NoReferencedTableError exceptions.
"""

# Import all models
from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.categories.models import Category
from examples.finance_tracker.features.finance_users.models import FinanceUser
from examples.finance_tracker.features.households.models import Household
from examples.finance_tracker.features.transactions.models import Transaction
from examples.finance_tracker.features.user_accounts.models import UserAccount
from examples.finance_tracker.features.user_households.models import UserHousehold

__all__ = [
    "Account",
    "Category",
    "FinanceUser",
    "Household",
    "Transaction",
    "UserAccount",
    "UserHousehold",
]
```

**Usage in scripts**:
```python
# Import from centralized registry instead of individual files
from examples.finance_tracker.features import Transaction, Category, Account
```

**Why This Matters**:
- SQLAlchemy needs all models loaded before resolving foreign keys
- Prevents `NoReferencedTableError` in scripts
- Similar to Django's model registry pattern

**Documentation**: [examples/finance_tracker/SQLALCHEMY_FK_RESOLUTION.md](../examples/finance_tracker/SQLALCHEMY_FK_RESOLUTION.md)

---

## Infrastructure Capabilities

### 1. Database Management

**Session Management**:
```python
from pattern_stack.atoms.data import AsyncSessionLocal

# Manual session (scripts)
async with AsyncSessionLocal() as db:
    result = await service.get(db, id)

# FastAPI dependency injection (API routes)
from pattern_stack.organisms.api.dependencies.database import DatabaseSession

@router.get("/items/{item_id}")
async def get_item(item_id: UUID, db: DatabaseSession):
    return await service.get(db, item_id)
```

**Database Configuration**:
- Location: `pattern_stack/atoms/data/database.py`
- Settings: `pattern_stack/atoms/config/settings.py`
- Connection: Async PostgreSQL via `asyncpg`

**Docker Services**:
```bash
# Start PostgreSQL + Redis + MinIO
make services-up

# Start with web UIs (Adminer, Redis Commander)
make services-up-with-ui

# Initialize databases
make services-init

# Stop services
make services-down

# Reset everything (WARNING: deletes data)
make services-clean
```

**Database Operations**:
```bash
make db-up        # Start PostgreSQL
make db-down      # Stop PostgreSQL
make db-reset     # Drop and recreate database
make db-shell     # PostgreSQL CLI
make adminer      # Open web UI (http://localhost:8080)
```

---

### 2. Event System

Pattern Stack provides automatic event tracking for state transitions and field changes.

**Event Types**:
1. **State Events** - Emitted when EventPattern models transition states
2. **Change Events** - Emitted when tracked fields are modified
3. **Business Events** - Custom events you emit manually

**Event Structure**:
```python
class SystemEvent(BasePattern):
    __tablename__ = "system_events"

    event_category: str      # "state", "change", "business"
    event_type: str          # e.g., "transaction.state_changed"
    entity_type: str         # "Transaction", "Account", etc.
    entity_id: UUID          # ID of affected entity

    # For state events
    state_from: str | None   # Previous state
    state_to: str | None     # New state

    # For change events
    field_name: str | None   # Changed field name

    # Flexible metadata
    event_metadata: dict     # Additional context

    timestamp: datetime      # When event occurred
```

**Configuration in Models**:
```python
class Transaction(EventPattern):
    # Enable automatic event emission
    emit_state_transitions = True
    track_changes = True
    change_retention = "2555d"  # 7 years
```

**Querying Events**:
```python
from pattern_stack.atoms.shared.events.models import SystemEvent
from sqlalchemy import select

# Get events for a specific entity
async def get_entity_events(db: AsyncSession, entity_id: UUID):
    stmt = (
        select(SystemEvent)
        .where(SystemEvent.entity_id == entity_id)
        .order_by(SystemEvent.timestamp.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()

# Get state transition events
async def get_state_transitions(db: AsyncSession, entity_type: str):
    stmt = (
        select(SystemEvent)
        .where(
            SystemEvent.event_category == "state",
            SystemEvent.entity_type == entity_type,
        )
        .order_by(SystemEvent.timestamp.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()
```

**Location**:
- Event models: `pattern_stack/atoms/shared/events/models.py`
- Event service: `pattern_stack/atoms/shared/events/service.py`

---

### 3. Caching System

Pattern Stack provides a caching subsystem with swappable backends.

**Available Backends**:
- **Memory** - In-memory cache (development)
- **Redis** - Distributed cache (production)

**Usage**:
```python
from pattern_stack.atoms.cache import get_cache

cache = get_cache()  # Auto-selects backend based on settings

# Basic operations
await cache.set("key", "value", ttl=3600)  # Set with 1 hour TTL
value = await cache.get("key")              # Get value
await cache.delete("key")                   # Delete
await cache.clear()                         # Clear all

# Batch operations
await cache.set_many({"key1": "val1", "key2": "val2"})
values = await cache.get_many(["key1", "key2"])
await cache.delete_many(["key1", "key2"])

# Pattern-based operations
await cache.delete_pattern("user:*")  # Delete all keys matching pattern
```

**Configuration**:
```python
# settings.py
CACHE_BACKEND = "redis"  # or "memory"
REDIS_URL = "redis://localhost:6379/0"
CACHE_DEFAULT_TTL = 3600  # 1 hour
```

**Location**: `pattern_stack/atoms/cache/`

---

### 4. Exception Handling

Create application-specific exceptions that map to HTTP status codes:

```python
# atoms/exceptions.py
from pattern_stack.atoms.api.exceptions import (
    APIException,
    NotFoundException,
    ValidationException,
    BusinessRuleException,
)

class FinanceTrackerError(Exception):
    """Base exception for all finance tracker errors"""
    pass

class NotFoundError(FinanceTrackerError, NotFoundException):
    """Resource not found (404)"""
    def __init__(self, message: str = "Resource not found", **kwargs):
        super().__init__(message=message, **kwargs)

class ValidationError(FinanceTrackerError, ValidationException):
    """Invalid input data (400)"""
    def __init__(self, message: str = "Invalid input", **kwargs):
        super().__init__(message=message, **kwargs)

class BusinessRuleError(FinanceTrackerError, BusinessRuleException):
    """Business logic violation (422)"""
    def __init__(self, message: str = "Business rule violation", **kwargs):
        super().__init__(message=message, **kwargs)
```

**Usage in Services**:
```python
async def activate_transaction(self, db: AsyncSession, transaction_id: UUID):
    transaction = await self.get(db, transaction_id)
    if not transaction:
        raise NotFoundError(message=f"Transaction {transaction_id} not found")

    if not transaction.subcategory_id:
        raise BusinessRuleError(
            message="Cannot activate transaction without category",
            details={"transaction_id": str(transaction_id)}
        )

    await transaction.transition_to("active")
    return transaction
```

**FastAPI Integration**:

Exceptions automatically convert to proper HTTP responses:
- `NotFoundError` → 404 Not Found
- `ValidationError` → 400 Bad Request
- `BusinessRuleError` → 422 Unprocessable Entity

**Location**: `pattern_stack/atoms/api/exceptions.py`

---

### 5. Configuration Management

Use Pydantic Settings for type-safe configuration:

```python
# config/settings.py
from pattern_stack.atoms.config.settings import Settings as BaseSettings
from functools import lru_cache

class FinanceTrackerSettings(BaseSettings):
    """Application-specific settings"""

    # Override base settings
    APP_NAME: str = "Finance Tracker"

    # Add custom settings
    DEMO_MODE: bool = True
    MAX_TRANSACTIONS_PER_IMPORT: int = 1000
    DEFAULT_CURRENCY: str = "USD"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:pass@localhost/db"

    # Feature flags
    ENABLE_NOTIFICATIONS: bool = False
    ENABLE_ANALYTICS: bool = True

    model_config = {
        "env_file": ".env",
        "env_prefix": "FINANCE_TRACKER_",
        "case_sensitive": True,
    }

@lru_cache
def get_settings() -> FinanceTrackerSettings:
    """Cached settings instance"""
    return FinanceTrackerSettings()

settings = get_settings()
```

**Environment Variables**:
```bash
# .env file
FINANCE_TRACKER_DATABASE_URL=postgresql+asyncpg://...
FINANCE_TRACKER_DEMO_MODE=true
FINANCE_TRACKER_MAX_TRANSACTIONS_PER_IMPORT=5000
```

**Usage**:
```python
from examples.finance_tracker.config.settings import settings

# Access settings anywhere
if settings.DEMO_MODE:
    # Demo-specific logic
    pass

max_imports = settings.MAX_TRANSACTIONS_PER_IMPORT
```

**Base Settings** (Pattern Stack):
- Location: `pattern_stack/atoms/config/settings.py`
- Provides: Common settings like `DATABASE_URL`, `DEBUG`, `LOG_LEVEL`

---

## Testing Approach

### Test Structure

Tests mirror the application architecture:

```
__tests__/
├── atoms/
│   ├── test_exceptions.py
│   └── test_validators.py
├── features/
│   ├── accounts/
│   │   ├── conftest.py       # Feature-specific fixtures
│   │   └── test_account.py
│   ├── transactions/
│   └── categories/
├── molecules/
│   └── entities/
└── organisms/
    └── api/
```

### Test Markers

Use pytest markers to categorize tests:

```python
import pytest

@pytest.mark.unit
async def test_simple_logic():
    """Fast test, no database"""
    assert calculate_something(10) == 20

@pytest.mark.integration
@pytest.mark.postgres
async def test_database_operation(db_session):
    """Requires database"""
    result = await service.create(db_session, data)
    assert result.id is not None

@pytest.mark.slow
async def test_complex_workflow(db_session):
    """Long-running test"""
    # Complex multi-step test
    pass
```

**Run Specific Tests**:
```bash
make test-unit        # Only unit tests
make test-integration # Integration tests
make test-fast        # Exclude slow tests
make test             # All tests with coverage
```

### Testing Utilities

**BaseServiceTest**:

Base class for testing services:

```python
from pattern_stack.testing.base import BaseServiceTest
from examples.finance_tracker.features.households.service import HouseholdService
from examples.finance_tracker.features.households.models import Household
import pytest

class TestHouseholdService(BaseServiceTest):
    """Test household service operations"""

    @pytest.fixture
    def service(self) -> HouseholdService:
        return HouseholdService()

    @pytest.mark.integration
    async def test_create_household(self, db_session, service):
        """Test household creation"""
        data = HouseholdCreate(
            display_name="Smith Family",
            email="smith@example.com"
        )

        household = await service.create(db_session, data)
        assert household.id is not None
        assert household.display_name == "Smith Family"

        # Verify in database using utility method
        db_household = await self.assert_db_object_exists(
            db_session,
            Household,
            id=household.id
        )
        assert db_household.reference_number.startswith("HH-")

    @pytest.mark.integration
    async def test_update_household(self, db_session, service, sample_household):
        """Test household updates"""
        update_data = HouseholdUpdate(display_name="Updated Name")

        updated = await service.update(db_session, sample_household.id, update_data)
        assert updated.display_name == "Updated Name"

        # Verify change persisted
        db_household = await self.assert_db_object_exists(
            db_session,
            Household,
            id=sample_household.id,
            display_name="Updated Name"
        )
```

**Test Fixtures** (Pattern Stack provides):

```python
from pattern_stack.testing.fixtures.database import (
    async_engine,      # AsyncEngine instance
    database_url,      # Test database URL
    db_session,        # AsyncSession for tests
    postgres_container,# Testcontainers PostgreSQL
)
```

**Custom Fixtures**:

```python
# conftest.py
import pytest
from examples.finance_tracker.features.households.models import Household
from examples.finance_tracker.features.households.service import HouseholdService

@pytest.fixture
async def sample_household(db_session):
    """Create a test household"""
    service = HouseholdService()
    data = HouseholdCreate(
        display_name="Test Household",
        email="test@example.com"
    )
    household = await service.create(db_session, data)
    yield household
    # Cleanup happens via database rollback
```

### Test Coverage

Pattern Stack requires **80% minimum coverage**:

```bash
# Run with coverage report
make test

# CI-exact test run
make test-ci

# Coverage reports generated in:
# - Terminal output
# - htmlcov/ directory (open htmlcov/index.html)
```

**Coverage Configuration**: `.coveragerc`

**Location**: `pattern_stack/testing/`

---

## Development Workflows

### Local Development

**1. Setup**:
```bash
# Install dependencies
uv sync --extra dev --extra test

# Install pre-commit hooks
make pre-commit-install

# Start services
make services-up-with-ui

# Initialize database
make services-init
```

**2. Development Cycle**:
```bash
# Run tests in watch mode
make test-watch

# Format code
make format

# Run linting
make lint

# Type check
make typecheck

# Run all quality checks
make ci
```

**3. Database Operations**:
```bash
# Reset database
make db-reset

# Run migrations
make migrate

# Access database
make db-shell

# View in browser
make adminer  # http://localhost:8080
```

### Testing Workflows

**Finance Tracker Example**:

```bash
# Two approaches to interact with finance tracker

# 1. Interactive Demo (Direct DB Access)
cd examples/finance_tracker
python scripts/interactive_demo.py
# - View pending transactions
# - Assign categories
# - Activate transactions
# - View events

# 2. API Demo (HTTP Client)
# Terminal 1: Start server
python scripts/start_server.py

# Terminal 2: Run API client
python scripts/api_demo.py
# - Creates household, user, account
# - Imports transactions
# - Demonstrates API usage
```

### AI-Assisted Workflows

Pattern Stack includes `/plan` slash commands for AI-assisted development:

```bash
# Decompose requirements into issues
/plan:1-decompose-requirements "Add expense tracking feature"

# Create Linear issues from plan
/plan:2-create-issues issue-plan.yaml --team=BE

# Generate implementation spec
/plan:3-generate-spec BE-123
```

**Features**:
- Session logging
- Branch safety checks
- Linear integration
- Full traceability

**Documentation**: `.claude/commands/README.md`

### TP (Task Patterns) CLI

Comprehensive task management tool:

```bash
# View current work status
tp context

# Quick task creation
tp add "Implement transaction categories"

# Mark as in progress
tp working TASK-123

# Mark complete
tp done TASK-123

# View task details
tp show TASK-123

# AI context for agents
tp ai-context
```

**Features**:
- Multi-team support (19 teams)
- Hierarchical labels
- Workflow management
- Linear integration
- Sprint planning
- Team analytics

**Location**: Uses `tp` command (installed separately)

### Code Quality Gates

Pattern Stack enforces quality through make targets:

```bash
# Complete CI pipeline (runs all checks)
make ci

# Individual checks
make lint           # Ruff linting
make format         # Auto-format with ruff
make typecheck      # MyPy type checking
make validate       # Architecture validation
make test          # Tests with 80% coverage

# CI Docker (exact GitHub Actions environment)
make ci-docker

# Test on multiple Python versions
make ci-docker-matrix  # Python 3.11 & 3.12
```

**Pre-commit Hooks**:

Automatically run on commit:
- Code formatting (ruff)
- Linting (ruff)
- Type checking (mypy)
- Architecture validation

**Configuration Files**:
- `pyproject.toml` - Tool configuration
- `.pre-commit-config.yaml` - Pre-commit hooks
- `Makefile` - All commands

---

## Quick Reference: Where to Find Things

### Core Framework

| Component | Location | Purpose |
|-----------|----------|---------|
| AtomicLoader | `pattern_stack/core/loader.py` | Auto-discovery of components |
| DomainRegistry | `pattern_stack/core/registry.py` | Component tracking & DI |
| ArchitectureValidator | `pattern_stack/core/validator.py` | Enforce layer boundaries |

### Patterns

| Pattern | Location | Use For |
|---------|----------|---------|
| BasePattern | `pattern_stack/atoms/patterns/base.py` | Foundation for all models |
| ActorPattern | `pattern_stack/atoms/patterns/actor.py` | Entities with identity |
| CategoricalPattern | `pattern_stack/atoms/patterns/categorical.py` | Classification |
| EventPattern | `pattern_stack/atoms/patterns/event.py` | State machines |
| RelationalPattern | `pattern_stack/atoms/patterns/relational.py` | Relationships |
| Field | `pattern_stack/atoms/patterns/field.py` | Model field abstraction |

### Services & Infrastructure

| Component | Location | Purpose |
|-----------|----------|---------|
| BaseService | `pattern_stack/atoms/patterns/services/base.py` | CRUD operations |
| Database | `pattern_stack/atoms/data/database.py` | DB connection & sessions |
| Events | `pattern_stack/atoms/shared/events/` | Event system |
| Cache | `pattern_stack/atoms/cache/` | Caching subsystem |
| Config | `pattern_stack/atoms/config/settings.py` | Base settings |
| Exceptions | `pattern_stack/atoms/api/exceptions.py` | API exceptions |

### API & Dependencies

| Component | Location | Purpose |
|-----------|----------|---------|
| DatabaseSession | `pattern_stack/organisms/api/dependencies/database.py` | FastAPI DB dependency |
| API App Setup | `pattern_stack/organisms/api/app.py` | FastAPI application |

### Testing

| Component | Location | Purpose |
|-----------|----------|---------|
| BaseServiceTest | `pattern_stack/testing/base.py` | Service test base class |
| Database Fixtures | `pattern_stack/testing/fixtures/database.py` | Test DB setup |
| Factories | `pattern_stack/testing/factories/` | Test data factories |

### Documentation

| Document | Location | Content |
|----------|----------|---------|
| CLAUDE.md | `/CLAUDE.md` | Project overview for Claude |
| Field Abstraction | `docs/FIELD_ABSTRACTION.md` | Complete Field guide |
| Field Migration | `docs/FIELD_MIGRATION_GUIDE.md` | SQLAlchemy migration |
| Infrastructure | `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` | Subsystems guide |
| AI Commands | `.claude/commands/README.md` | Slash commands |

### Examples

| Example | Location | Demonstrates |
|---------|----------|--------------|
| Finance Tracker | `examples/finance_tracker/` | Complete application |
| Models | `examples/finance_tracker/features/*/models.py` | Pattern usage |
| Services | `examples/finance_tracker/features/*/service.py` | Service patterns |
| API Routers | `examples/finance_tracker/organisms/api/routers/` | API layer |
| Tests | `examples/finance_tracker/__tests__/` | Testing patterns |
| Interactive Demo | `examples/finance_tracker/scripts/interactive_demo.py` | Direct DB usage |
| API Demo | `examples/finance_tracker/scripts/api_demo.py` | HTTP client |

---

## Common Patterns & Best Practices

### 1. Import Organization

```python
# Standard library
from datetime import datetime
from decimal import Decimal
from uuid import UUID

# Third-party
from sqlalchemy import select
from pydantic import BaseModel, Field

# Pattern Stack atoms
from pattern_stack.atoms.patterns import ActorPattern, Field as DBField
from pattern_stack.atoms.patterns.services import BaseService

# Application features (same layer only)
from examples.finance_tracker.features.accounts.models import Account

# Never import from higher layers (molecules, organisms)
```

### 2. Service Composition (Molecules Layer)

For cross-feature operations, create entities in molecules:

```python
# molecules/entities/transaction_manager.py
from examples.finance_tracker.features.transactions.service import TransactionService
from examples.finance_tracker.features.categories.service import CategoryService
from examples.finance_tracker.features.accounts.service import AccountService

class TransactionManager:
    """Compose multiple services for complex operations"""

    def __init__(self):
        self.transaction_service = TransactionService()
        self.category_service = CategoryService()
        self.account_service = AccountService()

    async def process_transaction(
        self,
        db: AsyncSession,
        transaction_id: UUID,
        category_id: UUID,
    ):
        """Multi-service orchestration"""
        # Get transaction
        transaction = await self.transaction_service.get(db, transaction_id)

        # Validate category
        category = await self.category_service.get(db, category_id)

        # Update account balance
        account = await self.account_service.update_balance(
            db, transaction.account_id, transaction.amount
        )

        # Assign category and activate
        await self.transaction_service.assign_subcategory(db, transaction_id, category_id)
        await self.transaction_service.activate(db, transaction_id)
```

### 3. Pattern Configuration

Always configure patterns completely:

```python
class MyEventEntity(EventPattern):
    __tablename__ = "my_entities"

    # REQUIRED: Configure ALL pattern settings
    initial_state = "draft"
    valid_states = ["draft", "active", "archived"]
    valid_transitions = {
        "draft": ["active"],
        "active": ["archived"],
    }
    emit_state_transitions = True
    track_changes = True
    change_retention = "365d"

    # Your fields
    name = Field(str, required=True)
```

### 4. Error Handling Pattern

```python
# In services
async def perform_operation(self, db: AsyncSession, id: UUID):
    entity = await self.get(db, id)
    if not entity:
        raise NotFoundError(message=f"Entity {id} not found")

    if not entity.is_valid():
        raise BusinessRuleError(
            message="Entity is not in valid state",
            details={"entity_id": str(id), "state": entity.state}
        )

    # Perform operation
    return entity

# In API routers
@router.post("/process/{id}")
async def process_entity(id: UUID, db: DatabaseSession):
    try:
        return await service.perform_operation(db, id)
    except ValueError as e:
        # Convert generic errors to appropriate API exceptions
        raise BusinessRuleError(message=str(e)) from e
```

### 5. Testing Pattern

```python
# Feature-level conftest.py
import pytest
from examples.finance_tracker.features.my_feature.service import MyService
from examples.finance_tracker.features.my_feature.models import MyModel

@pytest.fixture
def service() -> MyService:
    return MyService()

@pytest.fixture
async def sample_entity(db_session, service):
    """Reusable test entity"""
    data = MyModelCreate(name="Test Entity")
    entity = await service.create(db_session, data)
    yield entity
    # Cleanup via transaction rollback

# Test file
class TestMyService(BaseServiceTest):
    @pytest.mark.integration
    async def test_create(self, db_session, service):
        data = MyModelCreate(name="Test")
        result = await service.create(db_session, data)

        assert result.id is not None
        assert result.name == "Test"

        await self.assert_db_object_exists(
            db_session,
            MyModel,
            id=result.id
        )
```

---

## Getting Help

### Documentation

1. **Project README**: `/README.md` - Project overview
2. **Claude Instructions**: `/CLAUDE.md` - Development guidance
3. **Field Guide**: `docs/FIELD_ABSTRACTION.md` - Field abstraction details
4. **Examples**: `examples/finance_tracker/` - Working implementation
5. **AI Commands**: `.claude/commands/README.md` - Workflow automation

### Development Commands

```bash
# See all available commands
make help

# Run quality checks
make ci

# Run tests
make test

# View documentation
cat docs/FIELD_ABSTRACTION.md
cat examples/finance_tracker/README.md
```

### Architecture Questions

```bash
# Validate architecture
make validate

# View architecture violations
uv run python -m pattern_stack.core.validator
```

### Common Issues

**Foreign Key Errors**:
- Ensure centralized model registry in `features/__init__.py`
- Import all models before creating tables
- See: `examples/finance_tracker/SQLALCHEMY_FK_RESOLUTION.md`

**Import Errors**:
- Check layer boundaries (atoms → features → molecules → organisms)
- No cross-feature imports in features
- Use molecules for cross-feature orchestration

**Pattern Configuration**:
- All pattern settings must be configured
- Use `__abstract__ = True` for base classes
- Set `field_defaults` for pattern-level defaults

---

## Summary

Pattern Stack provides:

### Architecture
- **4 Layers**: Atoms → Features → Molecules → Organisms
- **Unidirectional Dependencies**: Clear boundaries enforced
- **Auto-discovery**: Zero-configuration component loading
- **Validation**: Automatic architecture compliance checking

### Patterns
- **ActorPattern**: Identity, contact, activity
- **CategoricalPattern**: Classification with visuals
- **EventPattern**: State machines with events
- **RelationalPattern**: Entity relationships
- **Field Abstraction**: Clean model definitions

### Infrastructure
- **BaseService**: Automatic CRUD operations
- **Event System**: State & change tracking
- **Caching**: Memory/Redis backends
- **Testing**: Comprehensive utilities & fixtures
- **API**: FastAPI integration with dependency injection

### Development
- **TDD Workflow**: 80% coverage requirement
- **Quality Gates**: Lint, type-check, validate
- **Docker Services**: PostgreSQL, Redis, MinIO
- **AI Integration**: `/plan` commands, `tp` CLI
- **Documentation**: Comprehensive guides & examples

### Examples
- **Finance Tracker**: Production-ready reference implementation
- **All Patterns**: Demonstrated with real use cases
- **Testing**: Comprehensive test coverage
- **Scripts**: Interactive & API demos

---

**Next Steps**:

1. **Explore the finance_tracker example**: [examples/finance_tracker/](../examples/finance_tracker/)
2. **Read the Field guide**: [docs/FIELD_ABSTRACTION.md](FIELD_ABSTRACTION.md)
3. **Run the interactive demo**: `python examples/finance_tracker/scripts/interactive_demo.py`
4. **Review the tests**: `examples/finance_tracker/__tests__/`
5. **Build your first feature**: Follow the feature structure template

Pattern Stack handles the boilerplate so you can focus on business logic. The framework enforces best practices through architecture validation while providing flexibility through patterns and field abstraction.
