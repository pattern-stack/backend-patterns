# Events Infrastructure Subsystem

The events subsystem provides unified event storage and retrieval for Pattern Stack applications, supporting change tracking, state transitions, and business events with swappable storage backends.

## Overview

The events subsystem follows the **Infrastructure Subsystems Pattern** to provide:
- **Change Events**: Field-level changes with old/new values
- **State Events**: State machine transitions between states
- **Business Events**: Domain-specific business events

## Architecture

```
atoms/events/
├── __init__.py          # Public API exports
├── base.py              # Abstract EventStore protocol
├── models.py            # SystemEvent SQLAlchemy model
├── types.py             # EventData, EventFilters types
├── factory.py           # Backend selection factory
├── service.py           # High-level EventService API
└── backends/
    ├── database.py      # SQLAlchemy backend (production)
    └── memory.py        # In-memory backend (testing)
```

## Quick Start

### Basic Usage

```python
from pattern_stack.atoms.events import EventService, get_event_service

service = get_event_service()

# Track a field change
await service.track_change(
    entity_type="User",
    entity_id=user_id,
    field_name="email",
    old_value="old@example.com",
    new_value="new@example.com",
    user_id=current_user_id
)

# Track a state transition
await service.track_state_transition(
    entity_type="Order",
    entity_id=order_id,
    state_from="pending",
    state_to="confirmed"
)

# Track a business event
await service.track_business_event(
    event_type="user.registered",
    entity_type="User",
    entity_id=user_id,
    metadata={"source": "api", "referral": "friend"}
)

# Query entity history
history = await service.get_entity_history("User", user_id)
```

### Advanced Usage

```python
from pattern_stack.atoms.events import (
    get_event_store,
    EventData,
    EventCategory,
    EventFilters
)

store = get_event_store()

# Emit custom event
event = await store.emit(
    EventData(
        event_category=EventCategory.BUSINESS,
        event_type="custom.event",
        entity_type="CustomEntity",
        entity_id=entity_id,
        metadata={"custom": "data"},
        expires_at=datetime.now(UTC) + timedelta(days=30)
    )
)

# Query with filters
events = await store.query(
    EventFilters(
        entity_type="User",
        event_category=EventCategory.CHANGE,
        timestamp_from=datetime.now(UTC) - timedelta(days=7),
        limit=100
    )
)

# Get statistics
stats = await store.get_stats()
print(f"Total events: {stats.total_count}")
print(f"By category: {stats.counts_by_category}")
```

## Event Categories

### Change Events
Track field-level changes with before/after values:

```python
await service.track_change(
    entity_type="Product",
    entity_id=product_id,
    field_name="price",
    old_value=99.99,
    new_value=79.99,
    user_id=admin_id,
    metadata={"reason": "sale"}
)

# Track multiple changes at once
await service.track_changes(
    entity_type="Product",
    entity_id=product_id,
    changes={
        "price": (99.99, 79.99),
        "stock": (100, 75),
        "status": ("active", "sale")
    }
)
```

### State Events
Track state machine transitions:

```python
await service.track_state_transition(
    entity_type="Rental",
    entity_id=rental_id,
    state_from="reserved",
    state_to="active",
    metadata={"checkout_time": "2024-01-19T10:00:00Z"}
)
```

### Business Events
Track domain-specific events:

```python
await service.track_business_event(
    event_type="payment.processed",
    entity_type="Order",
    entity_id=order_id,
    metadata={
        "amount": 199.99,
        "currency": "USD",
        "payment_method": "stripe"
    }
)
```

## Configuration

Configure via environment variables or settings:

```python
# .env
EVENT_BACKEND=database           # 'database', 'memory', or 'redis'
EVENT_RETENTION_DAYS=90          # Days before cleanup
EVENT_CLEANUP_BATCH_SIZE=1000    # Batch size for cleanup
EVENT_PUBLISH_TO_BUS=true        # Publish to EventBus
EVENT_MEMORY_MAX_EVENTS=10000    # Max events in memory backend
```

## Storage Backends

### Database Backend (Default)
- Production-ready SQLAlchemy storage
- Full ACID compliance
- Optimized indexes for common queries
- Automatic EventBus integration

### Memory Backend (Testing)
- Thread-safe in-memory storage
- Fast performance for tests
- No external dependencies
- Automatic size management

### Redis Backend (Future)
- Planned for horizontal scaling
- Pub/Sub for real-time distribution
- Event streaming support

## Querying Events

### Entity History
```python
# Get complete history
history = await service.get_entity_history(
    entity_type="User",
    entity_id=user_id,
    limit=50
)

# Get only changes
changes = await service.get_entity_changes(
    entity_type="User",
    entity_id=user_id,
    field_name="email"  # Optional: specific field
)

# Get state transitions
states = await service.get_entity_state_history(
    entity_type="Order",
    entity_id=order_id
)
```

### User Activity
```python
# Get all events triggered by a user
activity = await service.get_user_activity(
    user_id=user_id,
    timestamp_from=datetime.now(UTC) - timedelta(days=7)
)
```

### Recent Events
```python
# Get recent events
recent = await service.get_recent_events(
    event_type="user.login",
    hours=24,
    limit=100
)
```

## Event Retention

Events can have automatic expiration:

```python
# Set expiration when creating
await service.track_change(
    entity_type="TempData",
    entity_id=entity_id,
    field_name="value",
    old_value="old",
    new_value="new",
    expires_in_days=7  # Auto-cleanup after 7 days
)

# Manual cleanup
deleted = await service.cleanup_expired()
print(f"Cleaned up {deleted} expired events")
```

## GDPR Compliance

Delete all events for an entity:

```python
# Remove all events for a user (right to be forgotten)
deleted = await service.delete_entity_events(
    entity_type="User",
    entity_id=user_id
)
```

## Testing

Configure for testing with in-memory backend:

```python
from pattern_stack.atoms.events import EventStoreConfig

# In test setup
@pytest.fixture(autouse=True)
def configure_events():
    EventStoreConfig.configure_for_testing()
    yield
    reset_event_store()
```

## Integration with EventBus

Events are automatically published to the EventBus for real-time subscribers:

```python
from pattern_stack.atoms.shared.events import get_event_bus

bus = get_event_bus()

# Subscribe to specific event types
@bus.subscribe("user.email.changed")
async def on_email_change(event):
    # Send notification email
    pass

# Events stored via EventStore are automatically published
await service.track_change(...)  # This publishes to subscribers
```

### Controlling EventBus Publishing

The in-memory backend supports toggling EventBus publishing for tests and local runs:

```python
from pattern_stack.atoms.events.backends import MemoryEventStore

# Disable EventBus publishing
store = MemoryEventStore(publish_to_bus=False)

# Enable with bounded concurrency for backpressure
store = MemoryEventStore(publish_to_bus=True, max_publish_concurrency=8)

# Later, enable/disable dynamically
store.set_publish_to_bus(True)

# On shutdown, cancel any in-flight publish tasks
await store.shutdown()
```

Notes:
- Disabling publishing avoids async overhead during high-throughput tests.
- Set `max_publish_concurrency` to bound concurrent handler execution and reduce contention.
- Publishing is fire-and-forget but tracked; background errors are logged without affecting storage.

## Performance Considerations

### Indexes
The SystemEvent model includes optimized indexes for:
- Entity lookups (`entity_type`, `entity_id`)
- Event type filtering
- Time-based queries
- User activity tracking
- Cleanup operations

### Batch Operations
For bulk operations, use batch methods:

```python
# Batch emit
events = [EventData(...) for _ in range(100)]
await store.emit_batch(events)

# Batch changes
await service.track_changes(
    entity_type="Product",
    entity_id=product_id,
    changes={"field1": (old1, new1), "field2": (old2, new2)}
)
```

### Cleanup Strategy
- Set appropriate `EVENT_RETENTION_DAYS`
- Run periodic cleanup jobs
- Use `expires_at` for temporary events

## Migration from Direct EventBus

If migrating from direct EventBus usage:

1. **Before**: Publishing ephemeral events
```python
await event_bus.publish(UserUpdatedEvent(...))
```

2. **After**: Storing persistent events
```python
await service.track_change(
    entity_type="User",
    entity_id=user_id,
    field_name="status",
    old_value="inactive",
    new_value="active"
)
```

Benefits:
- Events are persisted for audit trails
- Can query historical events
- Automatic EventBus integration maintained
- GDPR compliance with deletion

## Future Enhancements

- **Redis Backend**: For horizontal scaling
- **Kafka Integration**: Event streaming
- **S3 Archive**: Long-term storage
- **Event Replay**: Rebuild state from events
- **Event Sourcing**: Full event sourcing support

## API Reference

### EventService Methods
- `track_change()`: Track field changes
- `track_changes()`: Track multiple changes
- `track_state_transition()`: Track state changes
- `track_business_event()`: Track business events
- `get_entity_history()`: Get all events for entity
- `get_entity_changes()`: Get change events
- `get_entity_state_history()`: Get state events
- `get_user_activity()`: Get user's events
- `get_recent_events()`: Get recent events
- `get_statistics()`: Get event statistics
- `cleanup_expired()`: Remove expired events
- `delete_entity_events()`: Delete entity's events

### EventStore Methods
- `emit()`: Store single event
- `emit_batch()`: Store multiple events
- `query()`: Query with filters
- `get_by_id()`: Get specific event
- `count()`: Count events
- `get_stats()`: Get statistics
- `cleanup()`: Remove expired
- `delete_by_entity()`: Delete by entity
- `clear()`: Clear all events

## Dependencies

- `atoms/data`: Database models and sessions
- `atoms/shared/events`: EventBus integration
- `atoms/config`: Settings management
- SQLAlchemy 2.0+: Database ORM
- PostgreSQL/SQLite: Database backends
