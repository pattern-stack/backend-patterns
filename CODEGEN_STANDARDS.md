# Pattern Stack Codegen Standards

This document defines the implementation standards for Pattern Stack features. These standards serve as templates for both manual implementation and future code generation tools.

## 1. File Structure Pattern

Every feature MUST follow this exact directory structure:

```
features/{feature_name}/
├── __init__.py          # Package exports
├── models.py            # SQLAlchemy model definition
├── service.py           # Business logic layer
├── repository.py        # (Optional) Data access layer
└── schemas/
    ├── __init__.py      # Schema re-exports for convenience
    ├── input.py         # Request schemas (Create, Update, etc.)
    ├── output.py        # Response schemas (Response, PublicResponse)
    └── internal.py      # (Optional) Internal DTOs
```

## 2. Model Implementation Standards

### 2.1 ActorPattern Configuration

```python
# models.py
from pattern_stack.atoms.patterns import ActorPattern
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String

class EntityName(ActorPattern):
    """Entity description."""

    __tablename__ = "table_name"

    class Pattern:
        entity = "entity_name"
        reference_prefix = "PREFIX"  # 2-4 uppercase letters

        # ActorPattern specific
        # actor_type is configured in __init__ if fixed

        # Change tracking
        track_changes = True
        change_retention = "730d"  # Format: "{days}d"

    # Additional fields beyond pattern defaults
    custom_field: Mapped[str] = mapped_column(String(100), nullable=False)

    def __init__(self, **kwargs):
        """Initialize with specific actor type if needed."""
        # Force actor_type if entity has fixed type
        kwargs["actor_type"] = "organization"  # or "user", "system", etc.
        super().__init__(**kwargs)
```

### 2.2 EventPattern Configuration

```python
# models.py
from pattern_stack.atoms.patterns import EventPattern
from typing import ClassVar

class EntityName(EventPattern):
    """Entity with state management."""

    __tablename__ = "table_name"

    class Pattern:
        entity = "entity_name"
        reference_prefix = "PREFIX"

        # State machine configuration
        states: ClassVar = {
            "initial": ["next_state"],
            "next_state": ["final"],
            "final": []  # Terminal state
        }
        initial_state = "initial"

        # Event configuration
        emit_state_transitions = True
        event_retention = "365d"

        # Change tracking
        track_changes = True
        change_retention = "2555d"  # 7 years for financial

    # State transition hooks
    async def on_enter_state_name(self):
        """Actions when entering state."""
        pass

    async def on_exit_state_name(self):
        """Actions when exiting state."""
        pass
```

## 3. Service Implementation Standards

### 3.1 Using BaseService (Recommended)

**All services should extend BaseService for standard CRUD operations:**

```python
from pattern_stack.atoms.patterns.services import BaseService
from .models import Entity
from .schemas import EntityCreate, EntityUpdate

class EntityService(BaseService[Entity, EntityCreate, EntityUpdate]):
    """Service for entity operations."""

    # REQUIRED: Specify the model class
    model = Entity

    # BaseService provides these methods automatically:
    # - create(db, data: CreateSchema) -> Model
    # - get(db, id: UUID) -> Model | None
    # - get_by_field(db, field_name: str, value: Any) -> Model | None
    # - update(db, id: UUID, data: UpdateSchema) -> Model
    # - delete(db, id: UUID, soft: bool = True) -> bool
    # - list(db, offset=0, limit=100, **filters) -> tuple[list[Model], int]
    # - exists(db, **filters) -> bool
    # - count(db, **filters) -> int

    # Only add custom methods for entity-specific operations
    async def get_by_reference(
        self,
        db: AsyncSession,
        reference_number: str
    ) -> Entity | None:
        """Get entity by reference number."""
        return await self.get_by_field(db, "reference_number", reference_number)
```

### 3.2 Manual Service Implementation (When BaseService doesn't fit)

```python
# service.py (manual implementation)
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from .models import EntityName
from .schemas import EntityCreate, EntityUpdate

class EntityNameService:
    """Service for entity operations.

    Handles all data operations for EntityName. Business logic only,
    no authentication or authorization checks.
    """

    # ============================================================
    # Core CRUD Operations
    # ============================================================

    async def create(
        self,
        db: AsyncSession,
        data: EntityCreate,
    ) -> EntityName:
        """Create a new entity.

        Args:
            db: Database session
            data: Creation data

        Returns:
            Created entity instance

        Raises:
            ValueError: If validation fails
        """
        # Implementation
        pass

    async def get(
        self,
        db: AsyncSession,
        entity_id: uuid.UUID,
    ) -> EntityName | None:
        """Get entity by ID.

        Args:
            db: Database session
            entity_id: Entity UUID

        Returns:
            Entity if found, None otherwise
        """
        return await db.get(EntityName, entity_id)

    async def update(
        self,
        db: AsyncSession,
        entity_id: uuid.UUID,
        data: EntityUpdate,
    ) -> EntityName:
        """Update entity.

        Args:
            db: Database session
            entity_id: Entity UUID
            data: Fields to update

        Returns:
            Updated entity

        Raises:
            ValueError: If entity not found
        """
        # Implementation
        pass

    async def delete(
        self,
        db: AsyncSession,
        entity_id: uuid.UUID,
        soft: bool = True,
    ) -> bool:
        """Delete entity.

        Args:
            db: Database session
            entity_id: Entity UUID
            soft: If True, soft delete; if False, hard delete

        Returns:
            True if deleted, False if not found
        """
        # Implementation
        pass

    async def list(
        self,
        db: AsyncSession,
        offset: int = 0,
        limit: int = 100,
        **filters,
    ) -> tuple[list[EntityName], int]:
        """List entities with pagination.

        Args:
            db: Database session
            offset: Number of records to skip
            limit: Maximum records to return
            **filters: Additional filter criteria

        Returns:
            Tuple of (entities list, total count)
        """
        # Implementation
        pass

    # ============================================================
    # Business Operations
    # ============================================================

    async def business_operation(
        self,
        db: AsyncSession,
        entity_id: uuid.UUID,
        param: str,
    ) -> EntityName:
        """Perform business operation.

        Args:
            db: Database session
            entity_id: Entity UUID
            param: Operation parameter

        Returns:
            Modified entity

        Raises:
            ValueError: If operation invalid
        """
        # Implementation
        pass
```

### 3.3 Method Naming Conventions

- CRUD: `create`, `get`, `update`, `delete`, `list`
- Lookups: `get_by_{field}` (e.g., `get_by_email`)
- Business: `{verb}_{entity}` (e.g., `freeze_account`, `activate_user`)
- Batch: `{operation}_batch` (e.g., `create_batch`, `update_batch`)

## 4. Schema Standards

### 4.1 Input Schemas (input.py)

```python
from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID

class EntityCreate(BaseModel):
    """Schema for creating entity."""
    required_field: str = Field(..., min_length=1, max_length=100)
    optional_field: Optional[str] = None

    class Config:
        # Use schema_extra for OpenAPI examples
        schema_extra = {
            "example": {
                "required_field": "value",
                "optional_field": "optional"
            }
        }

class EntityUpdate(BaseModel):
    """Schema for updating entity."""
    # All fields optional for partial updates
    field_name: Optional[str] = Field(None, max_length=100)
```

### 4.2 Output Schemas (output.py)

```python
from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime

class EntityResponse(BaseModel):
    """Full entity response."""
    id: UUID
    reference_number: str  # From pattern
    required_field: str
    optional_field: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True  # SQLAlchemy compatibility

class EntityPublicResponse(BaseModel):
    """Public entity response (limited fields)."""
    id: UUID
    display_name: str

    class Config:
        from_attributes = True
```

### 4.3 Schema Re-exports (__init__.py)

```python
"""Entity schemas organized by type."""

# Input schemas
from .input import (
    EntityCreate,
    EntityUpdate,
)

# Output schemas
from .output import (
    EntityResponse,
    EntityPublicResponse,
)

__all__ = [
    "EntityCreate",
    "EntityUpdate",
    "EntityResponse",
    "EntityPublicResponse",
]
```

## 5. Import Organization

All files MUST follow this import order:

```python
# 1. Standard library
import uuid
from datetime import datetime
from typing import Optional, List

# 2. Third-party packages
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

# 3. Pattern Stack atoms
from pattern_stack.atoms.patterns import ActorPattern
from pattern_stack.atoms.security.hashing import hash_password

# 4. Pattern Stack features
from pattern_stack.features.users.models import User

# 5. Local imports (ALWAYS use absolute imports)
from examples.finance_tracker.features.entity_name.models import EntityName
from examples.finance_tracker.features.entity_name.schemas import (
    EntityCreate,
    EntityUpdate,
)
```

**Important**: Always use absolute imports for local modules to avoid TID252 lint errors.

## 6. Error Handling Standards

### 6.1 Error Types

- `ValueError`: Business logic violations, validation errors
- `IntegrityError`: Database constraint violations (catch and convert)
- `PermissionError`: Authorization failures (rarely in service layer)

### 6.2 Error Messages

```python
# Clear, user-friendly messages
raise ValueError("Entity with this email already exists")
raise ValueError(f"Cannot perform operation: {reason}")

# Include context when helpful
raise ValueError(f"User {user_id} not found")
```

### 6.3 IntegrityError Handling

```python
try:
    await db.commit()
except IntegrityError as e:
    await db.rollback()
    # Convert to user-friendly message
    if "unique constraint" in str(e).lower():
        if "email" in str(e).lower():
            raise ValueError("Email already exists") from e
    raise  # Re-raise if can't handle
```

## 7. Documentation Standards

### 7.1 Class Docstrings

```python
class EntityService:
    """Service for entity operations.

    Handles all data operations for EntityName. This service manages
    business logic but not authentication or authorization.

    Attributes:
        model: The SQLAlchemy model class
    """
```

### 7.2 Method Docstrings

```python
async def method_name(self, param: type) -> ReturnType:
    """Brief description of method.

    Longer description if needed, explaining business rules
    or important behavior.

    Args:
        param: Description of parameter

    Returns:
        Description of return value

    Raises:
        ValueError: When and why raised

    Example:
        >>> result = await service.method_name(param)
        >>> print(result.field)
        'value'
    """
```

## 8. Testing Standards

Each feature MUST have corresponding tests:

```
__tests__/features/{feature_name}/
├── test_models.py       # Model and pattern tests
├── test_service.py      # Service logic tests
├── test_schemas.py      # Schema validation tests
└── test_integration.py  # Full integration tests
```

## 9. Type Hints

- ALWAYS use type hints for all parameters and returns
- Use `|` for unions (Python 3.10+): `str | None`
- Import from `typing` when needed: `List`, `Dict`, `Optional`
- Use `UUID` type for IDs, not `str`

## 10. Pattern-Specific Considerations

### 10.1 JSON Fields (profile_data, etc.)
- Use sparingly - only for truly dynamic, unpredictable data
- For known fields, add proper columns to the model
- Framework will support typed profiles via Pydantic schemas (BE-61)
- Avoid methods that manipulate JSON directly in services

### 10.2 Activity Tracking
- DO NOT expose `record_activity()` in service layer
- Activity tracking belongs at molecule layer for business events
- Framework will support automatic activity tracking (BE-60)

### 10.3 Business Operations in Services
- Keep services focused on CRUD operations
- Complex business logic belongs in molecule layer
- Services should be data-focused, not business-focused

## 11. Naming Conventions

### 11.1 Files
- Lowercase with underscores: `user_service.py`
- Plural for feature folders: `features/users/`

### 11.2 Classes
- PascalCase: `UserService`, `AccountCreate`
- Suffix appropriately: `Service`, `Create`, `Update`, `Response`

### 11.3 Variables
- snake_case for variables and functions: `user_id`, `get_by_email`
- UPPER_CASE for constants: `MAX_RETRIES = 3`

### 11.4 Database
- Table names: Plural, lowercase: `users`, `households`
- Column names: Snake_case: `email_verified_at`
- Foreign keys: `{table}_id`: `user_id`, `household_id`

## 12. Framework Gaps and Workarounds

### 12.1 Missing BaseService
- **Issue**: No BaseService class for standard CRUD operations
- **Current Workaround**: Implement full CRUD in each service manually
- **TODO**: Create BaseService in `pattern_stack/features/base.py`
- **Impact**: All services must implement create, get, update, delete, list

### 12.2 Patterns Not Abstract
- **Issue**: Base patterns (ActorPattern, EventPattern) have concrete tables
- **Workaround**: Add `__abstract__ = True` to base patterns
- **TODO**: Review all patterns (BE-62)
- **Impact**: Cannot directly instantiate base patterns

### 12.3 Pattern Configuration Inheritance
- **Issue**: Pattern methods don't properly read from Pattern configuration when inherited
- **Example**: `_generate_reference_number()` hardcoded "ACT" instead of reading `Pattern.reference_prefix`
- **Workaround**: Manual fixes in each pattern method
- **TODO**: Fix framework-wide (BE-63)
- **Impact**: Must verify all Pattern config values are properly inherited

### 12.4 No Field Defaults in Pattern
- **Issue**: Cannot set field defaults via Pattern configuration
- **Workaround**: Override `__init__` to force field values
- **TODO**: Implement `field_defaults` in Pattern (BE-59)
- **Desired Solution**:
  ```python
  class Pattern:
      field_defaults = {"actor_type": "organization"}
  ```

### 12.5 JSON Fields Limitations
- **Issue**: PostgreSQL doesn't support LIKE/contains on JSON; no type safety
- **Workaround**: Avoid JSON for known fields; use for truly dynamic data only
- **TODO**: Implement typed profiles with Pydantic (BE-61)
- **Impact**: Cannot query JSON fields efficiently; no validation

### 12.6 No Soft Delete Support
- **Issue**: Framework lacks built-in soft delete
- **Workaround**: Store deleted flag in profile_data JSON (not ideal)
- **TODO**: Add proper soft delete support to BasePattern
- **Impact**: Must implement custom soft delete logic

### 12.7 Testing Considerations
- **Issue**: Direct pattern instantiation causes SQLAlchemy mapper conflicts
- **Solution**: Use `TestPatternMixin` for unique table names
- **Pattern**:
  ```python
  from pattern_stack.testing.patterns import TestPatternMixin

  class ConcreteTestActor(TestPatternMixin, ActorPattern):
      __tablename__ = "test_actors"

      class Pattern:
          # Must include ALL config from parent
          track_changes = True
          change_retention = "1095d"
  ```

## Version History

- v1.0.0 (2024-12-31): Initial standards for Pattern Stack codegen
- v1.1.0 (2024-12-31): Added Framework Gaps section based on BE-50 implementation
