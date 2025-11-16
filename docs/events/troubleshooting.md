# Event System Troubleshooting

Common issues and solutions for Pattern Stack's event system.

## Table of Contents

- [Backend Configuration Issues](#backend-configuration-issues)
- [Event Storage Problems](#event-storage-problems)
- [Event Broadcasting Issues](#event-broadcasting-issues)
- [Test Isolation Problems](#test-isolation-problems)
- [Performance Issues](#performance-issues)
- [Integration Issues](#integration-issues)

## Backend Configuration Issues

### Problem: Unknown Backend Error

**Symptom**:
```
ValueError: Unknown event backend: redis. Valid options are: 'database', 'memory'
```

**Diagnosis**:
- Settings specifies an unsupported backend
- Typo in `EVENT_BACKEND` setting

**Solution**:
```python
# Check your settings.py or .env file
EVENT_BACKEND = "database"  # Use "database" or "memory" only

# Redis backend not yet implemented
# EVENT_BACKEND = "redis"  # ❌ Not supported yet
```

**Verification**:
```python
from pattern_stack.atoms.config.settings import get_settings
settings = get_settings()
print(f"Backend: {settings.EVENT_BACKEND}")  # Should be "database" or "memory"
```

---

### Problem: Database Backend Fails to Initialize

**Symptom**:
```
RuntimeError: Backend initialization failed
ERROR: could not connect to database
```

**Diagnosis**:
- Database not running or unreachable
- Invalid `DATABASE_URL` configuration
- Missing database tables

**Solution**:

1. **Check database connection**:
```bash
# Verify PostgreSQL is running
make db-up

# Or manually
docker ps | grep postgres
```

2. **Verify DATABASE_URL**:
```python
# settings.py or .env
DATABASE_URL = "postgresql+asyncpg://user:pass@localhost:5432/dbname"
#              ^^^^^^^^^^^^^^^^ Must use asyncpg driver
#                               ^^^^ Correct host/port
#                                    ^^^^^^ Database exists
```

3. **Run migrations**:
```bash
# Create event store tables
make migrate

# Or manually
alembic upgrade head
```

**Verification**:
```python
from pattern_stack.atoms.shared.events import get_event_store_health

health = await get_event_store_health()
print(health)  # Should show {"status": "healthy", "backend": "database"}
```

---

### Problem: Settings Not Loading

**Symptom**:
```
AttributeError: 'Settings' object has no attribute 'EVENT_BACKEND'
```

**Diagnosis**:
- Event settings missing from Settings class
- Using custom settings without event fields

**Solution**:

```python
# settings.py - Add event configuration
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Add event settings
    EVENT_BACKEND: str = "database"
    EVENT_PUBLISH_TO_BUS: bool = True
    EVENT_MEMORY_MAX_EVENTS: int = 10000

    # Existing settings
    APP_NAME: str = "My App"
    DATABASE_URL: str

    class Config:
        env_file = ".env"
```

**Verification**:
```python
from pattern_stack.atoms.config.settings import get_settings
settings = get_settings()
assert hasattr(settings, "EVENT_BACKEND")
```

---

## Event Storage Problems

### Problem: Events Not Persisting

**Symptom**:
- Events emitted but not found in storage
- `get_event_store().query()` returns empty results

**Diagnosis**:
- Using memory backend (events not persistent across restarts)
- Events emitted with `persist=False`
- Wrong event category (UI events don't persist by default)

**Solution**:

1. **Check backend**:
```python
from pattern_stack.atoms.shared.events import get_event_store

store = get_event_store()
print(type(store).__name__)  # Should be "DatabaseEventStore" for persistence
```

2. **Verify persist flag**:
```python
# Ensure events are being persisted
await event_system.audit(event)  # ✓ Always persists

# Or explicitly
await event_system.emit(event, persist=True)

# Check category defaults
from pattern_stack.atoms.shared.events import EventSystem
defaults = EventSystem.GLOBAL_DEFAULTS[EventCategory.UI]
print(defaults)  # {"persist": False, "broadcast": True} - UI events don't persist!
```

3. **Use correct category**:
```python
# UI events don't persist by default
event = EventData(
    event_category=EventCategory.UI,  # ❌ Won't persist
    event_type="notification.shown",
    ...
)

# Use BUSINESS or STATE for persistence
event = EventData(
    event_category=EventCategory.BUSINESS,  # ✓ Will persist
    event_type="notification.shown",
    ...
)
```

**Verification**:
```python
# Emit and verify
stored = await event_system.notify(event)
assert stored is not None, "Event should be stored"
assert stored.id is not None
```

---

### Problem: Metadata Too Large Error

**Symptom**:
```
ValueError: Event metadata size (70000 bytes) exceeds 64KB limit
```

**Diagnosis**:
- Event metadata exceeds 64KB limit (DoS protection)
- Large data included in metadata

**Solution**:

```python
# ❌ Don't store large data in metadata
event = EventData(
    event_category=EventCategory.BUSINESS,
    event_type="document.uploaded",
    metadata={
        "content": large_file_content  # Too big!
    }
)

# ✓ Store reference, not content
event = EventData(
    event_category=EventCategory.BUSINESS,
    event_type="document.uploaded",
    metadata={
        "document_id": str(doc_id),
        "file_name": "document.pdf",
        "file_size": 1024000,
        "storage_url": "s3://bucket/key"  # Reference only
    }
)
```

**Best Practices**:
- Keep metadata focused and small
- Store references (IDs, URLs) not content
- Use separate storage for large data
- Limit metadata to < 10KB for best performance

---

### Problem: Duplicate Events

**Symptom**:
- Same event stored multiple times
- Event count higher than expected

**Diagnosis**:
- Event emitted multiple times in code
- Retry logic without idempotency
- Multiple event handlers triggering emissions

**Solution**:

1. **Add idempotency**:
```python
# Use unique event IDs
event = EventData(
    event_category=EventCategory.BUSINESS,
    event_type="order.confirmed",
    entity_id=order_id,
    metadata={
        "idempotency_key": f"order-{order_id}-confirmed"  # Unique key
    }
)

# Check for duplicates before emitting
existing = await event_store.query(
    event_type="order.confirmed",
    entity_id=order_id,
    limit=1
)
if not existing:
    await event_system.notify(event)
```

2. **Review event handlers**:
```python
# Make sure handlers don't re-emit the same event
async def on_order_confirmed(event: Event):
    # ❌ Don't emit same event again
    # await event_system.notify(event)

    # ✓ Emit new, related event
    await event_system.notify(EventData(
        event_category=EventCategory.BUSINESS,
        event_type="notification.sent",  # Different event
        ...
    ))
```

---

## Event Broadcasting Issues

### Problem: Event Handlers Not Called

**Symptom**:
- Events emitted but subscribers not notified
- `EventBus.subscribe()` called but handler never executes

**Diagnosis**:
- Event not broadcast (only stored)
- Wrong event type in subscription
- Handler registered after event emitted
- `EVENT_PUBLISH_TO_BUS` disabled

**Solution**:

1. **Verify broadcasting enabled**:
```python
from pattern_stack.atoms.config.settings import get_settings
settings = get_settings()
print(settings.EVENT_PUBLISH_TO_BUS)  # Should be True
```

2. **Use correct intent method**:
```python
# ❌ Only stores, doesn't broadcast
await event_system.audit(event)

# ✓ Stores AND broadcasts
await event_system.notify(event)

# ✓ Broadcasts only
await event_system.broadcast(event)
```

3. **Subscribe before emitting**:
```python
bus = get_event_bus()

# ✓ Subscribe first
await bus.subscribe("order.confirmed", handler)

# Then emit
await event_system.notify(event)

# ❌ Too late - event already emitted
await bus.subscribe("order.confirmed", handler)
```

4. **Match event type exactly**:
```python
# Event type must match subscription
event = EventData(
    event_category=EventCategory.BUSINESS,
    event_type="order.confirmed",  # Must match subscription
    ...
)

# ❌ Wrong type
await bus.subscribe("order.created", handler)

# ✓ Correct type
await bus.subscribe("order.confirmed", handler)
```

**Verification**:
```python
# Test subscription
received_events = []

async def test_handler(event: Event):
    received_events.append(event)

await bus.subscribe("test.event", test_handler)
await event_system.notify(EventData(
    event_category=EventCategory.BUSINESS,
    event_type="test.event",
    entity_type="test",
    entity_id=uuid4()
))

# Wait a moment for async delivery
await asyncio.sleep(0.1)
assert len(received_events) == 1, "Handler should receive event"
```

---

### Problem: Events Broadcasting but Not Storing

**Symptom**:
- Event handlers called
- No events in storage

**Diagnosis**:
- Using `broadcast()` instead of `notify()`
- Category defaults to broadcast-only (UI events)

**Solution**:

```python
# ❌ Broadcast only
await event_system.broadcast(event)

# ✓ Store AND broadcast
await event_system.notify(event)

# Or check category
event = EventData(
    event_category=EventCategory.UI,  # ❌ Broadcast-only by default
    ...
)

event = EventData(
    event_category=EventCategory.BUSINESS,  # ✓ Store + broadcast by default
    ...
)
```

---

## Test Isolation Problems

### Problem: Tests Interfering with Each Other

**Symptom**:
- Test passes in isolation, fails when run together
- Events from previous test appear in current test
- Non-deterministic test failures

**Diagnosis**:
- Event store not reset between tests
- Singleton state leaking between tests

**Solution**:

```python
import pytest
from pattern_stack.atoms.shared.events import (
    EventStoreConfig,
    reset_event_store,
    reset_event_system,
    reset_event_service
)

@pytest.fixture(autouse=True)
def isolate_events():
    """Reset event system before each test."""
    # Reset all singletons
    reset_event_store()
    reset_event_system()
    reset_event_service()

    # Configure for testing
    EventStoreConfig.configure_for_testing()

    yield

    # Cleanup after test
    reset_event_store()
    reset_event_system()
    reset_event_service()
```

**Verification**:
```python
async def test_isolation_1():
    """First test."""
    event_system = get_event_system()
    await event_system.notify(EventData(...))
    # Verify event stored
    store = get_event_store()
    events = await store.query()
    assert len(events) == 1

async def test_isolation_2():
    """Second test should start clean."""
    store = get_event_store()
    events = await store.query()
    assert len(events) == 0, "Should start with empty store"
```

---

### Problem: Tests Running Slow

**Symptom**:
- Tests with events take several seconds each
- Database warnings in test output

**Diagnosis**:
- Using database backend in tests
- Not using `EventStoreConfig.configure_for_testing()`

**Solution**:

```python
# ✓ Use memory backend for fast tests
@pytest.fixture(autouse=True, scope="module")
def fast_events():
    EventStoreConfig.configure_for_testing(
        publish_to_bus=False  # Disable bus for even faster tests
    )
    yield
    reset_event_store()

# ❌ Slow - using database
EVENT_BACKEND = "database"  # Don't use in tests!

# ✓ Fast - using memory
EventStoreConfig.configure_for_testing()  # Uses memory automatically
```

**Performance Tips**:
- Disable event bus if not testing subscriptions: `publish_to_bus=False`
- Use module-scope fixtures for shared setup
- Only test event integration where needed
- Mock event system for unit tests

---

## Performance Issues

### Problem: High Memory Usage

**Symptom**:
- Memory grows over time
- OOM errors in long-running processes
- Memory backend shows high memory usage

**Diagnosis**:
- Using memory backend with high `max_events`
- Not cleaning up expired events
- Large metadata in events

**Solution**:

1. **Adjust memory limits**:
```python
# Reduce max events for memory backend
EVENT_MEMORY_MAX_EVENTS = 1000  # Down from 10000

# Or use database backend for production
EVENT_BACKEND = "database"
```

2. **Clean up regularly**:
```python
from pattern_stack.atoms.shared.events import cleanup_expired_events

# Run cleanup periodically (e.g., cron job)
deleted = await cleanup_expired_events()
logger.info(f"Cleaned up {deleted} events")
```

3. **Reduce metadata size**:
```python
# Keep metadata minimal
event = EventData(
    event_category=EventCategory.BUSINESS,
    event_type="order.confirmed",
    metadata={
        "order_id": str(order_id),  # ID only, not full order
        "total": float(total)
    }
)
```

---

### Problem: Slow Event Queries

**Symptom**:
- `event_store.query()` takes seconds
- High database load from event queries

**Diagnosis**:
- Missing database indexes
- Querying too many events
- Complex filters without indexes

**Solution**:

1. **Use indexes**:
```sql
-- Event store indexes (should be in migrations)
CREATE INDEX idx_events_entity ON system_events(entity_type, entity_id);
CREATE INDEX idx_events_type ON system_events(event_type);
CREATE INDEX idx_events_timestamp ON system_events(timestamp);
```

2. **Limit query results**:
```python
# ❌ Don't fetch all events
events = await store.query()  # Could be millions!

# ✓ Use pagination
events = await store.query(limit=100, offset=0)

# ✓ Filter by entity
events = await store.query(entity_id=order_id, limit=50)
```

3. **Use specific filters**:
```python
# ✓ Specific query with indexes
events = await store.query(
    event_type="order.confirmed",
    entity_id=order_id,
    limit=10
)

# ❌ Slow - metadata queries not indexed
events = await store.query(
    metadata_filter={"customer_email": "user@example.com"}
)
```

---

## Integration Issues

### Problem: FastAPI App Doesn't Initialize Events

**Symptom**:
- Events not working in FastAPI application
- `get_event_store()` returns unconfigured instance

**Diagnosis**:
- Event system not initialized in lifespan
- Settings not passed to `create_app()`

**Solution**:

```python
from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.config.settings import get_settings

# ✓ Pass settings to create_app()
app = create_app(get_settings())

# Settings are stored in app.state.settings
# Event system auto-configures from settings

# Optional: Force specific configuration
from pattern_stack.atoms.shared.events import EventStoreConfig

@app.on_event("startup")
async def configure_events():
    EventStoreConfig.configure_for_production()
```

---

### Problem: Events Not Working in Background Tasks

**Symptom**:
```
RuntimeError: no running event loop
```

**Diagnosis**:
- Trying to emit events from sync code
- Background task without event loop

**Solution**:

```python
from pattern_stack.atoms.shared.events import get_event_system

# ✓ Use async background task
from fastapi import BackgroundTasks

@app.post("/orders")
async def create_order(background_tasks: BackgroundTasks):
    # Emit in background
    async def emit_event():
        event_system = get_event_system()
        await event_system.notify(event)

    background_tasks.add_task(emit_event)

# Or use sync emission
event_system = get_event_system()
event_system.emit_sync(event)  # Fire-and-forget
```

---

## Getting Help

If you're still experiencing issues:

1. **Check logs**: Look for event system warnings/errors
2. **Verify configuration**: Run health check with `get_event_store_health()`
3. **Test isolation**: Create minimal reproduction in isolated test
4. **Review documentation**:
   - [Quick Start](./quickstart.md)
   - [Configuration Guide](./configuration.md)
   - [Architecture Overview](../architecture/event-system.md)

5. **Common debug commands**:

```python
# Check backend
from pattern_stack.atoms.shared.events import get_event_store
store = get_event_store()
print(f"Backend: {type(store).__name__}")

# Check health
from pattern_stack.atoms.shared.events import get_event_store_health
health = await get_event_store_health()
print(health)

# Check settings
from pattern_stack.atoms.config.settings import get_settings
settings = get_settings()
print(f"EVENT_BACKEND: {settings.EVENT_BACKEND}")
print(f"EVENT_PUBLISH_TO_BUS: {settings.EVENT_PUBLISH_TO_BUS}")

# Test basic emission
from pattern_stack.atoms.shared.events import get_event_system, EventData, EventCategory
from uuid import uuid4

event_system = get_event_system()
stored = await event_system.notify(EventData(
    event_category=EventCategory.BUSINESS,
    event_type="test.event",
    entity_type="test",
    entity_id=uuid4()
))
print(f"Stored: {stored}")
```
