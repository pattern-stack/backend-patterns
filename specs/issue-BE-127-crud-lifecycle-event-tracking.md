# Feature: Add CRUD lifecycle event tracking to BaseService

## Metadata
- **Issue**: `BE-127`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-09T23:04:36Z
- **Session**: `2025-11-09_generate-spec_be-127_719eeb`

## Issue Context

### Problem Statement
Pattern Stack currently tracks:
- State transitions (EventPattern models only)
- Field changes (when track_changes = True)
- Manual business events

**Gap**: No automatic tracking of CRUD operations (create/update/delete) in BaseService.

This means:
- No audit trail for "who created what and when"
- No records of deletions
- Incomplete event history for entities
- Users must manually emit lifecycle events

The current BasePattern change tracking emits events via SQLAlchemy listeners (after_insert, after_update, after_delete), but these are tied to the ORM layer. We need lifecycle events at the service layer for better control, including bulk operation handling and the ability to suppress events for performance.

### Solution Approach
Add lifecycle event tracking to BaseService CRUD operations with:
- New `EventCategory.LIFECYCLE` for CRUD operations
- Automatic event emission on `create()`, `update()`, `delete()`
- Default ON (opt-out) via `Pattern.emit_lifecycle_events = False`
- Bulk operation control (`suppress_events` parameter)
- Different event types for soft vs hard deletes
- Metadata including entity snapshots and operation details

### Success Criteria
- ✅ All CRUD operations emit lifecycle events by default
- ✅ `Pattern.emit_lifecycle_events = False` disables tracking
- ✅ Bulk operations can suppress individual events
- ✅ Events stored in system_events table via DatabaseEventStore
- ✅ Minimal performance overhead (<5% for CRUD operations)
- ✅ 90%+ test coverage
- ✅ Documentation and examples complete

### User Impact
- Enables automatic audit trails for all CRUD operations
- Improves compliance (track who did what and when)
- Better debugging and system transparency
- Simplified event-driven architectures

## Codebase Analysis

### Relevant Patterns

**1. Event Emission from Async Context**
- BaseService methods are async (unlike BasePattern SQLAlchemy listeners which are sync)
- Can directly call `await event_store.emit(event_data)` - no sync-to-async bridge needed
- Simpler than BasePattern's `_emit_event_sync()` with ThreadPoolExecutor

**2. Pattern Configuration via Inner Class**
- Use `Pattern.emit_lifecycle_events` (bool, default True)
- Check with `_get_pattern_config("emit_lifecycle_events", True)`
- Follows existing pattern for `track_changes`, `initial_state`, `states`, etc.

**3. Event Categories and Naming**
- New category: `EventCategory.LIFECYCLE`
- Event types: `{entity}.created`, `{entity}.updated`, `{entity}.soft_deleted`, `{entity}.deleted`
- Metadata: entity snapshot, fields changed (for updates), operation details

**4. Bulk Operation Control**
- Add `suppress_events: bool = False` parameter to bulk methods
- When True, skip individual event emissions (performance optimization)
- When False (default), emit one event per entity

### Similar Implementations

**BasePattern Change Tracking** (`pattern_stack/atoms/patterns/base.py:951-1098`)
- Uses SQLAlchemy `@event.listens_for()` decorators
- Emits `EventCategory.CHANGE` for field changes
- Emits `EventCategory.BUSINESS` for create/delete
- Gets user from `get_current_user_id()`
- Serializes values with `_serialize_value()`
- Calculates expiry with `_calculate_event_expiry()`

**Key Difference**: We emit from BaseService (async, service layer) not BasePattern (sync, ORM layer).

**EventService Pattern** (`pattern_stack/atoms/shared/events/service.py:187-226`)
- High-level convenience methods wrapping EventStore
- Consistent event naming: `{entity}.{action}`
- EventCategory selection based on purpose
- Metadata for additional context
- Optional expiration via `expires_in_days`

### Architectural Constraints

**1. Atoms-Only Framework Boundary**
- All changes must be in `pattern_stack/atoms/`
- No changes to examples/ or user application code
- Framework provides capability, users configure in their models

**2. Async-First Design**
- All methods are async
- Use `await event_store.emit(event_data)`
- No blocking operations

**3. Type Safety**
- Full type hints required (enforced by MyPy)
- Generic types for BaseService already in place

**4. Test Coverage**
- Minimum 80% coverage required
- Unit + integration tests
- Performance benchmarks for overhead validation

**5. Backward Compatibility**
- Default behavior: emit lifecycle events (new feature)
- Opt-out available via `Pattern.emit_lifecycle_events = False`
- No breaking changes to existing APIs

## Implementation Plan

### Phase 1: Foundation

**Why**: Set up core infrastructure before modifying BaseService

**Tasks**:

1. Add LIFECYCLE event category to EventCategory enum
   - File: `pattern_stack/atoms/shared/events/types.py`
   - Action: Add `LIFECYCLE = "lifecycle"` to EventCategory enum
   - Pattern: Follow existing categories (CHANGE, STATE, BUSINESS, ACTIVITY, UI)
   - Lines: ~14-29

2. Create helper methods in BaseService
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: Add three helper methods
   - Methods:
     - `_should_emit_lifecycle_events(self, obj: ModelT) -> bool`
     - `_emit_lifecycle_event(self, event_data: EventData) -> None`
     - `_get_entity_snapshot(self, obj: ModelT) -> dict[str, Any]`
   - Pattern: Follow BasePattern's `_should_track_changes()` pattern
   - Location: Add after line 469 (end of class)

### Phase 2: Core Implementation

**Why**: Add event emission to primary CRUD operations

**Tasks**:

1. Emit lifecycle event in `create()` method
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: After successful commit, emit 'entity.created' event
   - Lines: 47-95 (create method)
   - Event type: `{entity}.created`
   - Category: `EventCategory.LIFECYCLE`
   - Metadata: entity snapshot

2. Emit lifecycle event in `update()` method
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: After successful commit, emit 'entity.updated' event
   - Lines: 193-234 (update method)
   - Event type: `{entity}.updated`
   - Category: `EventCategory.LIFECYCLE`
   - Metadata: fields_changed (list of field names)
   - Note: Field CHANGE events still emitted by BasePattern if track_changes=True

3. Emit lifecycle event in `delete()` method
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: After successful commit, emit soft_deleted or deleted event
   - Lines: 279-315 (delete method)
   - Event types:
     - Soft delete: `{entity}.soft_deleted`
     - Hard delete: `{entity}.deleted`
   - Category: `EventCategory.LIFECYCLE`
   - Metadata: soft_delete (bool), deleted_at timestamp for soft deletes

### Phase 3: Bulk Operation Support

**Why**: Enable event control for bulk operations (performance optimization)

**Tasks**:

1. Add suppress_events parameter to `bulk_create()`
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: Add `suppress_events: bool = False` parameter
   - Lines: 97-142 (bulk_create method)
   - Logic: If False (default), emit one event per created entity
   - Performance: suppress_events=True for high-volume imports

2. Add suppress_events parameter to `bulk_update()`
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: Add `suppress_events: bool = False` parameter
   - Lines: 236-277 (bulk_update method)
   - Logic: If False (default), emit one event per updated entity

3. Add suppress_events parameter to `bulk_delete()`
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: Add `suppress_events: bool = False` parameter
   - Lines: 317-357 (bulk_delete method)
   - Logic: If False (default), emit one event per deleted entity

### Phase 4: Pattern Configuration

**Why**: Enable users to control lifecycle event emission per-model

**Tasks**:

1. Document Pattern.emit_lifecycle_events configuration
   - File: `pattern_stack/atoms/patterns/base.py`
   - Action: Add emit_lifecycle_events to Pattern inner class type stubs
   - Location: Will be used in user Pattern classes, documented in CLAUDE.md
   - Default: True (emit lifecycle events)
   - Example usage provided in documentation

### Phase 5: Testing

**Why**: Ensure correctness, performance, and edge case handling

**Tasks**:

1. Write unit tests for lifecycle event emission
   - File: `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py` (NEW)
   - Action: Test create/update/delete event emission
   - Test cases:
     - Lifecycle events emitted on create
     - Lifecycle events emitted on update
     - Lifecycle events emitted on soft delete
     - Lifecycle events emitted on hard delete
     - Events disabled via Pattern.emit_lifecycle_events = False
     - Entity type and ID correctly set
     - User ID captured from context
     - Metadata includes entity snapshot (create)
     - Metadata includes fields_changed (update)
   - Pattern: Follow test_base_pattern_changes.py structure
   - Markers: `@pytest.mark.unit`, `@pytest.mark.asyncio`

2. Write integration tests with event store
   - File: `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py`
   - Action: Test event persistence to system_events table
   - Test cases:
     - Events queryable from DatabaseEventStore
     - Event timestamps accurate
     - Event expiry calculated correctly
     - Multiple events for same entity (history)
   - Markers: `@pytest.mark.integration`, `@pytest.mark.postgres`

3. Write tests for bulk operations
   - File: `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py`
   - Action: Test suppress_events parameter
   - Test cases:
     - bulk_create with suppress_events=False emits events
     - bulk_create with suppress_events=True skips events
     - bulk_update with suppress_events control
     - bulk_delete with suppress_events control
     - Event count matches entity count

4. Write performance benchmark tests
   - File: `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_performance.py` (NEW)
   - Action: Measure overhead of lifecycle events
   - Test cases:
     - Create performance with/without events (<5% overhead)
     - Update performance with/without events (<5% overhead)
     - Bulk create performance with suppress_events
     - Event emission doesn't block CRUD operations
   - Markers: `@pytest.mark.slow`, `@pytest.mark.benchmark`

5. Write edge case tests
   - File: `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py`
   - Action: Test error conditions and edge cases
   - Test cases:
     - Event emission failure doesn't break CRUD
     - Circuit breaker handling (from BasePattern)
     - No user_id in context (system operations)
     - Model without Pattern class
     - Model with Pattern but no entity config

### Phase 6: Documentation

**Why**: Enable users to understand and use lifecycle events

**Tasks**:

1. Update CLAUDE.md with lifecycle events documentation
   - File: `CLAUDE.md`
   - Action: Add section on lifecycle event tracking
   - Location: After "Field Abstraction" section
   - Content:
     - What lifecycle events are
     - Default behavior (enabled)
     - How to disable per-model
     - Event types emitted
     - Accessing event history
     - Bulk operation control

2. Add code examples to README.md
   - File: `README.md`
   - Action: Add lifecycle events example
   - Location: Event System section
   - Content:
     - Example model with lifecycle events
     - Querying lifecycle history
     - Disabling for specific models
     - Bulk operations with suppress_events

3. Add inline documentation to BaseService
   - File: `pattern_stack/atoms/patterns/services/base.py`
   - Action: Update docstrings for create/update/delete/bulk methods
   - Content:
     - Document lifecycle event emission
     - Document suppress_events parameter
     - Document Pattern.emit_lifecycle_events config
     - Link to event types documentation

## Detailed Task Breakdown

### Task 1: Add LIFECYCLE Event Category

**File**: `pattern_stack/atoms/shared/events/types.py`

**Action**: Add LIFECYCLE value to EventCategory enum

**Implementation Guidance**:
```python
class EventCategory(str, Enum):
    """Categories of events that can be stored.

    Attributes:
        CHANGE: Field-level changes tracking old/new values
        STATE: State machine transitions between states
        BUSINESS: Domain-specific business events
        ACTIVITY: Actor activity tracking events
        LIFECYCLE: CRUD operation tracking (create/update/delete)  # NEW
        UI: User interface events (ephemeral, broadcast-only)
    """

    CHANGE = "change"
    STATE = "state"
    BUSINESS = "business"
    ACTIVITY = "activity"
    LIFECYCLE = "lifecycle"  # NEW
    UI = "ui"
```

**Reference**: EventCategory enum at types.py:14-29

**Tests**: Verify EventCategory.LIFECYCLE exists and has value "lifecycle"

---

### Task 2: Add Helper Methods to BaseService

**File**: `pattern_stack/atoms/patterns/services/base.py`

**Action**: Add three private helper methods after line 469

**Implementation Guidance**:
```python
# ============================================================================
# Lifecycle Event Tracking
# ============================================================================

def _should_emit_lifecycle_events(self, obj: ModelT) -> bool:
    """Check if lifecycle events should be emitted for this entity.

    Checks the Pattern.emit_lifecycle_events configuration.
    Defaults to True if not specified.

    Args:
        obj: The model instance

    Returns:
        True if lifecycle events should be emitted
    """
    if not hasattr(obj, "Pattern"):
        return True  # Default: enabled

    pattern_config = obj.Pattern
    return getattr(pattern_config, "emit_lifecycle_events", True)

async def _emit_lifecycle_event(
    self,
    event_data: EventData,
) -> None:
    """Emit a lifecycle event to the event store.

    Args:
        event_data: The event data to emit
    """
    from pattern_stack.atoms.shared.events import get_event_store

    event_store = get_event_store()
    try:
        await event_store.emit(event_data)
    except Exception as e:
        # Log but don't fail the CRUD operation
        from pattern_stack.atoms.shared.logging import get_logger
        logger = get_logger(__name__)
        logger.warning(f"Failed to emit lifecycle event: {e}")

def _get_entity_snapshot(self, obj: ModelT) -> dict[str, Any]:
    """Get a snapshot of entity field values for event metadata.

    Excludes system fields (id, created_at, updated_at, deleted_at).

    Args:
        obj: The model instance

    Returns:
        Dictionary of field names to values
    """
    from pattern_stack.atoms.patterns.base import BasePattern

    snapshot = {}

    # Get all columns from the model's table
    if hasattr(obj.__class__, "__table__"):
        for column in obj.__class__.__table__.columns:
            # Skip system fields
            if column.key in ("id", "created_at", "updated_at", "deleted_at"):
                continue

            value = getattr(obj, column.key, None)
            if value is not None:
                # Use BasePattern's serialization if available
                if isinstance(obj, BasePattern):
                    snapshot[column.key] = BasePattern._serialize_value(value)
                else:
                    # Simple JSON-compatible types
                    if isinstance(value, (str, int, float, bool)):
                        snapshot[column.key] = value
                    else:
                        snapshot[column.key] = str(value)

    return snapshot
```

**Reference**: BasePattern._should_track_changes() at base.py:739-750

**Tests**: Test helper methods independently before integration

---

### Task 3: Emit Lifecycle Event in create() Method

**File**: `pattern_stack/atoms/patterns/services/base.py`

**Action**: Add event emission after successful commit in create() method

**Implementation Guidance**:
```python
async def create(
    self,
    db: AsyncSession,
    data: CreateSchemaT,
) -> ModelT:
    """Create a new entity.

    Emits a lifecycle event ({entity}.created) after successful creation
    if Pattern.emit_lifecycle_events is True (default).

    Args:
        db: Database session
        data: Creation data validated by Pydantic schema

    Returns:
        Created entity instance

    Raises:
        IntegrityError: If database constraints are violated
        ValueError: If reference number generation fails
    """
    # ... existing create logic ...

    try:
        await db.commit()
        await db.refresh(obj)
    except IntegrityError as e:
        # ... existing error handling ...
        raise

    # ========== NEW: Emit lifecycle event ==========
    if self._should_emit_lifecycle_events(obj):
        from pattern_stack.atoms.patterns.context import get_current_user_id
        from pattern_stack.atoms.shared.events import EventCategory, EventData
        from datetime import UTC, datetime

        # Get entity name for event type
        entity = getattr(
            obj.Pattern, "entity", self.model.__name__.lower()
        ) if hasattr(obj, "Pattern") else self.model.__name__.lower()

        event_data = EventData(
            event_category=EventCategory.LIFECYCLE,
            event_type=f"{entity}.created",
            entity_type=self.model.__name__,
            entity_id=obj.id,
            user_id=get_current_user_id(),
            metadata={"snapshot": self._get_entity_snapshot(obj)},
            timestamp=datetime.now(UTC),
        )

        await self._emit_lifecycle_event(event_data)
    # ================================================

    return obj
```

**Reference**: BasePattern after_insert listener at base.py:1028-1066

**Tests**: Verify entity.created event emitted with correct metadata

---

### Task 4: Emit Lifecycle Event in update() Method

**File**: `pattern_stack/atoms/patterns/services/base.py`

**Action**: Add event emission after successful commit, tracking changed fields

**Implementation Guidance**:
```python
async def update(
    self,
    db: AsyncSession,
    id: UUID,
    data: UpdateSchemaT,
) -> ModelT:
    """Update entity.

    Emits a lifecycle event ({entity}.updated) after successful update
    if Pattern.emit_lifecycle_events is True (default).

    Args:
        db: Database session
        id: Entity UUID
        data: Fields to update

    Returns:
        Updated entity

    Raises:
        ValueError: If entity not found
        IntegrityError: If update violates constraints
    """
    obj = await self.get(db, id)
    if not obj:
        raise ValueError(f"{self.model.__name__} not found")

    # ========== NEW: Track which fields are changing ==========
    fields_changed = []
    # ==========================================================

    # Update fields from schema
    update_dict = data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        if hasattr(obj, field):
            # ========== NEW: Track if field value changed ==========
            old_value = getattr(obj, field, None)
            if old_value != value:
                fields_changed.append(field)
            # =======================================================
            setattr(obj, field, value)

    # Update timestamp if model has it
    if hasattr(obj, "updated_at"):
        obj.updated_at = func.now()

    try:
        await db.commit()
        await db.refresh(obj)
    except IntegrityError as e:
        await db.rollback()
        raise ValueError(f"Update failed: {e!s}") from e

    # ========== NEW: Emit lifecycle event ==========
    if self._should_emit_lifecycle_events(obj) and fields_changed:
        from pattern_stack.atoms.patterns.context import get_current_user_id
        from pattern_stack.atoms.shared.events import EventCategory, EventData
        from datetime import UTC, datetime

        entity = getattr(
            obj.Pattern, "entity", self.model.__name__.lower()
        ) if hasattr(obj, "Pattern") else self.model.__name__.lower()

        event_data = EventData(
            event_category=EventCategory.LIFECYCLE,
            event_type=f"{entity}.updated",
            entity_type=self.model.__name__,
            entity_id=obj.id,
            user_id=get_current_user_id(),
            metadata={"fields_changed": fields_changed},
            timestamp=datetime.now(UTC),
        )

        await self._emit_lifecycle_event(event_data)
    # ================================================

    return obj
```

**Reference**: BasePattern after_update listener at base.py:987-1025

**Tests**: Verify entity.updated event with fields_changed metadata

---

### Task 5: Emit Lifecycle Event in delete() Method

**File**: `pattern_stack/atoms/patterns/services/base.py`

**Action**: Emit different events for soft vs hard deletes

**Implementation Guidance**:
```python
async def delete(
    self,
    db: AsyncSession,
    id: UUID,
    soft: bool = True,
) -> bool:
    """Delete entity.

    Emits a lifecycle event ({entity}.soft_deleted or {entity}.deleted)
    after successful deletion if Pattern.emit_lifecycle_events is True (default).

    Args:
        db: Database session
        id: Entity UUID
        soft: If True, perform soft delete; otherwise hard delete

    Returns:
        True if deleted, False if not found
    """
    obj = await self.get(db, id)
    if not obj:
        return False

    if soft:
        if hasattr(obj, "deleted_at"):
            # Perform soft delete
            obj.deleted_at = func.now()
        else:
            # ... existing error handling ...
            raise ValueError(...)
    else:
        # Hard delete
        await db.delete(obj)

    await db.commit()

    # ========== NEW: Emit lifecycle event ==========
    if self._should_emit_lifecycle_events(obj):
        from pattern_stack.atoms.patterns.context import get_current_user_id
        from pattern_stack.atoms.shared.events import EventCategory, EventData
        from datetime import UTC, datetime

        entity = getattr(
            obj.Pattern, "entity", self.model.__name__.lower()
        ) if hasattr(obj, "Pattern") else self.model.__name__.lower()

        # Different event types for soft vs hard delete
        if soft:
            event_type = f"{entity}.soft_deleted"
            metadata = {
                "soft_delete": True,
                "deleted_at": getattr(obj, "deleted_at", None),
            }
        else:
            event_type = f"{entity}.deleted"
            metadata = {
                "soft_delete": False,
                "permanent": True,
            }

        event_data = EventData(
            event_category=EventCategory.LIFECYCLE,
            event_type=event_type,
            entity_type=self.model.__name__,
            entity_id=id,  # Use ID since object may be deleted
            user_id=get_current_user_id(),
            metadata=metadata,
            timestamp=datetime.now(UTC),
        )

        await self._emit_lifecycle_event(event_data)
    # ================================================

    return True
```

**Reference**: BasePattern after_delete listener at base.py:1068-1097

**Tests**: Verify different event types for soft vs hard delete

---

### Task 6: Add suppress_events to Bulk Operations

**File**: `pattern_stack/atoms/patterns/services/base.py`

**Action**: Add suppress_events parameter to bulk_create, bulk_update, bulk_delete

**Implementation Guidance for bulk_create**:
```python
async def bulk_create(
    self,
    db: AsyncSession,
    items: list[CreateSchemaT],
    suppress_events: bool = False,  # NEW
) -> list[ModelT]:
    """Create multiple entities in a single transaction.

    Args:
        db: Database session
        items: List of creation schemas
        suppress_events: If True, skip lifecycle event emission (performance optimization)

    Returns:
        List of created entities

    Raises:
        ValueError: If database constraints are violated
    """
    if not items:
        return []

    # ... existing bulk create logic ...

    try:
        await db.commit()
        for obj in objects:
            await db.refresh(obj)
    except IntegrityError as e:
        # ... existing error handling ...
        raise

    # ========== NEW: Emit lifecycle events unless suppressed ==========
    if not suppress_events:
        from pattern_stack.atoms.patterns.context import get_current_user_id
        from pattern_stack.atoms.shared.events import EventCategory, EventData
        from datetime import UTC, datetime

        for obj in objects:
            if self._should_emit_lifecycle_events(obj):
                entity = getattr(
                    obj.Pattern, "entity", self.model.__name__.lower()
                ) if hasattr(obj, "Pattern") else self.model.__name__.lower()

                event_data = EventData(
                    event_category=EventCategory.LIFECYCLE,
                    event_type=f"{entity}.created",
                    entity_type=self.model.__name__,
                    entity_id=obj.id,
                    user_id=get_current_user_id(),
                    metadata={"snapshot": self._get_entity_snapshot(obj)},
                    timestamp=datetime.now(UTC),
                )

                await self._emit_lifecycle_event(event_data)
    # ==================================================================

    return objects
```

**Similar changes for bulk_update and bulk_delete** following the same pattern.

**Reference**: bulk_create method at base.py:97-142

**Tests**: Verify suppress_events controls event emission

---

## File Changes

### Files to Modify

#### `pattern_stack/atoms/shared/events/types.py`
**Why**: Add LIFECYCLE event category

**Changes**:
- Add `LIFECYCLE = "lifecycle"` to EventCategory enum
- Update enum docstring

**Lines affected**: ~5 lines

**Complexity**: Low

---

#### `pattern_stack/atoms/patterns/services/base.py`
**Why**: Core implementation - emit lifecycle events from CRUD methods

**Changes**:
- Add 3 helper methods (_should_emit_lifecycle_events, _emit_lifecycle_event, _get_entity_snapshot) - ~80 lines
- Modify create() to emit event - ~25 lines
- Modify update() to emit event with fields_changed - ~30 lines
- Modify delete() to emit event (soft vs hard) - ~30 lines
- Add suppress_events parameter to bulk_create() - ~30 lines
- Add suppress_events parameter to bulk_update() - ~30 lines
- Add suppress_events parameter to bulk_delete() - ~30 lines
- Update docstrings - ~20 lines

**Lines affected**: ~275 lines total

**Complexity**: Medium

---

### Files to Create

#### `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py`
**Why**: Comprehensive test coverage for lifecycle events

**Structure**:
```python
"""Tests for BaseService lifecycle event tracking."""

import pytest
from datetime import UTC, datetime
from uuid import uuid4

from pattern_stack.atoms.shared.events import EventCategory, EventFilters, get_event_store
# ... other imports

class TestLifecycleEventEmission:
    """Test lifecycle events are emitted correctly."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_create_emits_lifecycle_event(self, ...):
        """Test that create() emits entity.created event."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_update_emits_lifecycle_event(self, ...):
        """Test that update() emits entity.updated event."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_soft_delete_emits_lifecycle_event(self, ...):
        """Test that delete(soft=True) emits entity.soft_deleted event."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_hard_delete_emits_lifecycle_event(self, ...):
        """Test that delete(soft=False) emits entity.deleted event."""

class TestLifecycleEventConfiguration:
    """Test Pattern.emit_lifecycle_events configuration."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_emit_lifecycle_events_defaults_true(self, ...):
        """Test lifecycle events enabled by default."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_emit_lifecycle_events_can_be_disabled(self, ...):
        """Test Pattern.emit_lifecycle_events = False disables events."""

class TestBulkOperationsEventControl:
    """Test suppress_events parameter in bulk operations."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_default_emits_events(self, ...):
        """Test bulk_create emits events by default."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_bulk_create_suppress_events(self, ...):
        """Test bulk_create with suppress_events=True skips events."""

    # Similar for bulk_update, bulk_delete

class TestLifecycleEventMetadata:
    """Test event metadata content."""

    @pytest.mark.integration
    @pytest.mark.postgres
    @pytest.mark.asyncio
    async def test_create_event_includes_snapshot(self, ...):
        """Test create event metadata includes entity snapshot."""

    @pytest.mark.integration
    @pytest.mark.postgres
    @pytest.mark.asyncio
    async def test_update_event_includes_fields_changed(self, ...):
        """Test update event metadata includes fields_changed list."""

class TestEdgeCases:
    """Test edge cases and error handling."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_event_emission_failure_doesnt_break_crud(self, ...):
        """Test CRUD succeeds even if event emission fails."""

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_no_user_in_context(self, ...):
        """Test event emission when no user_id available."""
```

**Pattern**: Based on test_base_pattern_changes.py

**Lines**: ~800-1000 lines

---

#### `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_performance.py`
**Why**: Validate <5% performance overhead requirement

**Structure**:
```python
"""Performance tests for lifecycle event tracking."""

import pytest
import time

class TestLifecycleEventPerformance:
    """Test performance impact of lifecycle events."""

    @pytest.mark.slow
    @pytest.mark.benchmark
    @pytest.mark.asyncio
    async def test_create_performance_overhead(self, ...):
        """Measure performance overhead of lifecycle events on create."""
        # Create 1000 entities with events
        # Create 1000 entities without events (suppress)
        # Compare performance (<5% overhead)

    @pytest.mark.slow
    @pytest.mark.benchmark
    @pytest.mark.asyncio
    async def test_bulk_create_with_suppress_events(self, ...):
        """Measure bulk create performance with suppress_events."""
        # Compare bulk_create with/without suppress_events
```

**Pattern**: Based on test_base_pattern_performance.py

**Lines**: ~300-400 lines

---

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py`

**Test Cases**:

1. **Lifecycle event emission on create**
   - Setup: Create entity via service
   - Action: Check event store for entity.created event
   - Assert: Event exists with correct category, type, entity_id, metadata (snapshot)

2. **Lifecycle event emission on update**
   - Setup: Create entity, then update via service
   - Action: Check event store for entity.updated event
   - Assert: Event exists with fields_changed metadata

3. **Lifecycle event emission on soft delete**
   - Setup: Create entity, then soft delete
   - Action: Check event store for entity.soft_deleted event
   - Assert: Event exists with soft_delete=True metadata

4. **Lifecycle event emission on hard delete**
   - Setup: Create entity, then hard delete
   - Action: Check event store for entity.deleted event
   - Assert: Event exists with permanent=True metadata

5. **Pattern.emit_lifecycle_events = False disables events**
   - Setup: Model with emit_lifecycle_events = False
   - Action: Perform CRUD operations
   - Assert: No lifecycle events emitted

6. **bulk_create with suppress_events=False emits events**
   - Setup: Bulk create 10 entities
   - Action: Query event store
   - Assert: 10 entity.created events exist

7. **bulk_create with suppress_events=True skips events**
   - Setup: Bulk create 10 entities with suppress_events=True
   - Action: Query event store
   - Assert: 0 lifecycle events emitted

8. **Event metadata includes entity snapshot on create**
   - Setup: Create entity with multiple fields
   - Action: Retrieve entity.created event
   - Assert: metadata.snapshot contains field values

9. **Event metadata includes fields_changed on update**
   - Setup: Update 2 of 5 fields
   - Action: Retrieve entity.updated event
   - Assert: metadata.fields_changed == ["field1", "field2"]

### Integration Tests

**File**: `pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py`

**Test Cases**:

1. **Events queryable from DatabaseEventStore**
   - Setup: Perform CRUD operations
   - Action: Query events via EventFilters
   - Assert: Events retrieved correctly from system_events table

2. **Event timestamps accurate**
   - Setup: Create entity
   - Action: Retrieve event and compare timestamp
   - Assert: Event timestamp within 1 second of operation time

3. **Multiple events for same entity (history)**
   - Setup: Create, update, update, delete same entity
   - Action: Query all lifecycle events for entity_id
   - Assert: 4 events in chronological order

### Edge Cases

1. **Event emission failure doesn't break CRUD**
   - Scenario: Event store is unavailable
   - Expected: CRUD operation succeeds, event logged as failed
   - Test: Mock event store to raise exception

2. **No user_id in context (system operations)**
   - Scenario: CRUD performed without user context
   - Expected: Event emitted with user_id=None
   - Test: Lifecycle event has user_id=None

3. **Model without Pattern class**
   - Scenario: Model doesn't have Pattern inner class
   - Expected: Lifecycle events still emitted (default behavior)
   - Test: Create plain model, verify events emitted

## Dependencies

### Existing Dependencies Used

- `pattern_stack.atoms.shared.events.EventCategory` - Event categorization enum
- `pattern_stack.atoms.shared.events.EventData` - Event data structure
- `pattern_stack.atoms.shared.events.get_event_store()` - Event store factory
- `pattern_stack.atoms.patterns.context.get_current_user_id()` - User context
- `datetime.datetime.now(UTC)` - UTC timestamps
- `pattern_stack.atoms.patterns.base.BasePattern._serialize_value()` - Value serialization

### New Dependencies Needed

None - all dependencies already exist in the framework.

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run lifecycle event tests
uv run pytest pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_events.py -v

# Run performance benchmarks
uv run pytest pattern_stack/__tests__/atoms/patterns/services/test_base_service_lifecycle_performance.py -v --benchmark

# Run all service tests
uv run pytest pattern_stack/__tests__/atoms/patterns/services/ -v

# Run type checking
make typecheck

# Run linting
make lint

# Run full test suite with coverage
make test

# Run integration tests with PostgreSQL
make test-integration
```

All commands must pass with zero errors and coverage >= 80%.

## Implementation Notes

### Important Gotchas

1. **Event Emission is Async in BaseService**
   - Unlike BasePattern (sync SQLAlchemy listeners), BaseService methods are async
   - Can directly `await event_store.emit(event_data)`
   - No need for ThreadPoolExecutor or sync-to-async bridge
   - Simpler implementation than BasePattern change tracking

2. **Relationship with BasePattern Change Tracking**
   - BasePattern still emits CHANGE events for field-level changes (if track_changes=True)
   - BaseService emits LIFECYCLE events for CRUD operations
   - These are complementary:
     - CHANGE events: Fine-grained field-level audit trail
     - LIFECYCLE events: High-level operation audit trail
   - Users can have both enabled (default) or disable either independently

3. **User Context May Be None**
   - `get_current_user_id()` may return None for system operations
   - Don't fail if user_id is None - just set event.user_id = None
   - Common for background jobs, migrations, system maintenance

4. **Event Emission Failures Should Not Break CRUD**
   - Wrap event emission in try/except
   - Log warning if emission fails
   - Return successfully created/updated/deleted entity
   - Event system is for audit/observability, not critical path

5. **Bulk Operations Performance**
   - Default behavior (suppress_events=False): Emit one event per entity
   - Can be slow for large bulk operations (1000+ entities)
   - Provide suppress_events=True for high-volume imports
   - Document performance tradeoff in docstrings

6. **Soft Delete vs Hard Delete Event Types**
   - Soft delete: entity.soft_deleted (entity still in DB, deleted_at set)
   - Hard delete: entity.deleted (entity removed from DB permanently)
   - Different event types help distinguish in audit logs
   - Metadata includes soft_delete boolean for clarity

### Performance Considerations

1. **Target: <5% Overhead**
   - Lifecycle events should add minimal latency
   - Event emission is async/non-blocking
   - Use async batching in event store backend
   - Circuit breaker prevents cascading failures

2. **Bulk Operation Optimization**
   - suppress_events=True bypasses all event emission
   - Use for imports, migrations, test data generation
   - Default (suppress_events=False) emits all events
   - Users choose performance vs audit completeness

3. **Event Store Backend**
   - DatabaseEventStore uses async SQLAlchemy
   - Batch emissions possible via emit_batch()
   - Consider using Memory backend for tests (faster)
   - Redis backend planned for distributed systems

### Security Considerations

1. **User Attribution**
   - All events capture user_id from request context
   - Enables "who did what" audit trails
   - Critical for compliance (SOX, GDPR, HIPAA)
   - System operations have user_id=None (distinguishable)

2. **Event Immutability**
   - Events in system_events table should never be updated
   - Only inserts (create event) and deletes (cleanup/GDPR)
   - Preserve audit trail integrity

3. **Sensitive Data in Metadata**
   - Entity snapshots may contain sensitive fields
   - BasePattern._serialize_value() handles size limits
   - Consider excluding sensitive fields from snapshots
   - Users can implement custom _get_entity_snapshot() if needed

### Future Enhancements

1. **Batch Event Emission**
   - Use emit_batch() for bulk operations
   - Single DB round-trip for multiple events
   - Further reduce overhead

2. **Event Aggregation**
   - Aggregate multiple updates into single event
   - "User updated 50 entities" vs 50 individual events
   - Configurable aggregation window (e.g., 5 seconds)

3. **Selective Field Tracking**
   - Pattern.lifecycle_track_fields = ["important_field"]
   - Only include specified fields in snapshot
   - Reduce event payload size

4. **Event Filtering by Role**
   - Pattern.lifecycle_event_roles = ["admin", "auditor"]
   - Only emit events if user has specific role
   - Privacy-preserving event tracking

## References

### Code References

- `pattern_stack/atoms/shared/events/types.py:14-29` - EventCategory enum
- `pattern_stack/atoms/patterns/services/base.py:47-95` - create() method
- `pattern_stack/atoms/patterns/services/base.py:193-234` - update() method
- `pattern_stack/atoms/patterns/services/base.py:279-315` - delete() method
- `pattern_stack/atoms/patterns/services/base.py:97-142` - bulk_create() method
- `pattern_stack/atoms/patterns/base.py:739-750` - _should_track_changes() pattern
- `pattern_stack/atoms/patterns/base.py:951-1098` - BasePattern change tracking
- `pattern_stack/atoms/shared/events/service.py:187-226` - track_business_event() pattern

### Documentation

- `CLAUDE.md` - Architecture overview and Field abstraction
- `README.md` - Pattern system and event system sections
- `docs/FIELD_ABSTRACTION.md` - Field abstraction guide (pattern reference)

## Estimated Effort

**Medium-Large** (16-24 hours)

Breakdown:
- EventCategory enum addition: 15 minutes
- BaseService helper methods: 2 hours
- CRUD event emission (create/update/delete): 3 hours
- Bulk operation support: 2 hours
- Unit tests: 4-6 hours
- Integration tests: 2-3 hours
- Performance benchmarks: 2-3 hours
- Edge case tests: 2 hours
- Documentation: 2-3 hours

The bulk of the work is in comprehensive testing and ensuring <5% performance overhead.

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

The implementation follows existing patterns in the codebase, has clear file-by-file guidance, comprehensive test plans, and addresses all success criteria from the issue.

Key implementation order:
1. Add EventCategory.LIFECYCLE (trivial)
2. Add helper methods to BaseService (foundation)
3. Add event emission to create/update/delete (core)
4. Add suppress_events to bulk operations (optimization)
5. Write comprehensive tests (quality assurance)
6. Update documentation (user enablement)
