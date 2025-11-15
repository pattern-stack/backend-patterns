# Event System Configuration

Complete guide to configuring Pattern Stack's event system for different environments and use cases.

## Table of Contents

- [Auto-Configuration](#auto-configuration)
- [Environment Settings](#environment-settings)
- [Backend Selection](#backend-selection)
- [Testing Configuration](#testing-configuration)
- [Production Configuration](#production-configuration)
- [Pattern-Level Configuration](#pattern-level-configuration)
- [Event Behavior Control](#event-behavior-control)

## Auto-Configuration

The event system uses lazy initialization and auto-configuration:

```python
from pattern_stack.atoms.shared.events import get_event_store

# First call initializes based on settings
store = get_event_store()
# Subsequent calls return the same instance (singleton)
```

### How Auto-Configuration Works

1. **Reads Settings**: Checks `EVENT_BACKEND` in your settings
2. **Selects Backend**: Chooses appropriate implementation (database/memory/redis)
3. **Creates Instance**: Initializes the backend with configuration
4. **Returns Singleton**: Caches and reuses the instance

### Backend Selection Logic

```python
# From pattern_stack/atoms/shared/events/factory.py

def get_event_store() -> EventStore:
    """Auto-configure event store based on settings."""
    settings = get_settings()
    backend = getattr(settings, "EVENT_BACKEND", "database")

    if backend == "database":
        # Production: PostgreSQL persistence
        return DatabaseEventStore(session_factory=session_factory)
    elif backend == "memory":
        # Development/Testing: In-memory storage
        return MemoryEventStore(max_events=10000)
    elif backend == "redis":
        # Future: Redis backend (not yet implemented)
        raise NotImplementedError("Redis backend coming soon")
```

## Environment Settings

Configure event behavior via settings:

```python
# config/settings.py or .env file

# Backend selection (default: "database")
EVENT_BACKEND = "database"  # Options: "database", "memory"

# Event bus integration (default: True)
EVENT_PUBLISH_TO_BUS = True  # Publish events to EventBus for subscriptions

# Memory backend settings (only used if EVENT_BACKEND="memory")
EVENT_MEMORY_MAX_EVENTS = 10000  # Max events in memory (LRU eviction)
```

### Setting Descriptions

**EVENT_BACKEND**
- **Type**: `str`
- **Default**: `"database"`
- **Options**: `"database"`, `"memory"`
- **Purpose**: Selects the storage backend for events
- **When to use**:
  - `"database"`: Production (persistent, survives restarts)
  - `"memory"`: Development/testing (fast, isolated, no cleanup)

**EVENT_PUBLISH_TO_BUS**
- **Type**: `bool`
- **Default**: `True`
- **Purpose**: Control whether events are published to EventBus
- **When to use**:
  - `True`: Enable real-time event subscriptions
  - `False`: Storage only, no broadcasting (audit mode)

**EVENT_MEMORY_MAX_EVENTS**
- **Type**: `int`
- **Default**: `10000`
- **Purpose**: Maximum events in memory before LRU eviction
- **When to use**: Adjust based on testing workload

## Backend Selection

### Database Backend (Production)

```python
# settings.py
EVENT_BACKEND = "database"
EVENT_PUBLISH_TO_BUS = True
DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/dbname"
```

**Features**:
- Persistent event storage in PostgreSQL
- Survives application restarts
- Full audit trail with queryable history
- Automatic table creation via migrations
- Concurrent access support

**When to use**:
- Production deployments
- Compliance/audit requirements
- Long-term event history needed
- Multiple application instances

### Memory Backend (Development/Testing)

```python
# settings.py or test configuration
EVENT_BACKEND = "memory"
EVENT_PUBLISH_TO_BUS = True
EVENT_MEMORY_MAX_EVENTS = 1000
```

**Features**:
- Fast in-memory storage (no database needed)
- Automatic test isolation (clean slate per test)
- LRU eviction when max events reached
- Synchronous operations (no async overhead)

**When to use**:
- Unit/integration tests
- Local development without database
- CI/CD environments
- Temporary/ephemeral workloads

### Redis Backend (Coming Soon)

```python
# Future implementation
EVENT_BACKEND = "redis"
REDIS_URL = "redis://localhost:6379/0"
```

**Planned features**:
- Distributed event storage
- TTL-based expiration
- Pub/sub integration
- Multi-instance support

## Testing Configuration

### Quick Test Setup

Use `EventStoreConfig` for easy test configuration:

```python
import pytest
from pattern_stack.atoms.shared.events import EventStoreConfig, reset_event_store

@pytest.fixture(autouse=True)
def setup_test_events():
    """Configure events for all tests."""
    EventStoreConfig.configure_for_testing(publish_to_bus=True)
    yield
    reset_event_store()  # Cleanup after each test
```

### Manual Test Configuration

```python
from pattern_stack.atoms.shared.events import MemoryEventStore, reset_event_store

@pytest.fixture
def event_store():
    """Create isolated event store for test."""
    reset_event_store()  # Clear any existing store

    # Force memory backend for this test
    from pattern_stack.atoms.shared.events.factory import _event_store
    store = MemoryEventStore(max_events=100, publish_to_bus=False)

    # Inject into factory
    import pattern_stack.atoms.shared.events.factory as factory
    factory._event_store = store

    yield store

    reset_event_store()  # Cleanup
```

### Test Isolation Patterns

**Per-test isolation**:
```python
@pytest.fixture(autouse=True)
def isolate_events():
    """Each test gets clean event store."""
    reset_event_store()
    EventStoreConfig.configure_for_testing()
    yield
    reset_event_store()
```

**Per-module isolation**:
```python
@pytest.fixture(scope="module", autouse=True)
def module_events():
    """Shared event store for entire module."""
    EventStoreConfig.configure_for_testing()
    yield
    reset_event_store()
```

**Disable event bus for faster tests**:
```python
EventStoreConfig.configure_for_testing(publish_to_bus=False)
```

## Production Configuration

### Standard Production Setup

```python
from pattern_stack.atoms.shared.events import EventStoreConfig

# At application startup (e.g., in lifespan or startup event)
EventStoreConfig.configure_for_production(
    database_url="postgresql+asyncpg://user:pass@db.example.com/prod",
    publish_to_bus=True
)
```

### Environment-Based Configuration

```python
# settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Event system configuration
    EVENT_BACKEND: str = "database"
    EVENT_PUBLISH_TO_BUS: bool = True

    # Database configuration
    DATABASE_URL: str

    class Config:
        env_file = ".env"

# .env file
EVENT_BACKEND=database
EVENT_PUBLISH_TO_BUS=true
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/dbname
```

### Multi-Environment Setup

```python
# config/environments.py
from enum import Enum

class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"

def configure_events(env: Environment):
    if env == Environment.PRODUCTION:
        EventStoreConfig.configure_for_production(
            publish_to_bus=True
        )
    elif env == Environment.STAGING:
        EventStoreConfig.configure_for_production(
            publish_to_bus=True
        )
    else:  # development
        EventStoreConfig.configure_for_testing(
            publish_to_bus=True
        )
```

## Pattern-Level Configuration

Control event behavior per pattern using `Pattern.event_behavior`:

```python
from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.atoms.shared.events.types import EventCategory

class SecureDocument(BasePattern):
    """Document with custom event configuration."""
    __tablename__ = "secure_documents"

    class Pattern:
        # Customize event behavior by category
        event_behavior = {
            # Audit all changes, but don't broadcast (security)
            EventCategory.CHANGE: {
                "persist": True,
                "broadcast": False
            },
            # Broadcast state changes for workflow notifications
            EventCategory.STATE: {
                "persist": True,
                "broadcast": True
            },
            # Never persist UI events
            EventCategory.UI: {
                "persist": False,
                "broadcast": True
            }
        }

    content = Field(str, required=True)
    security_level = Field(int, default=1, min=1, max=5)
```

### Available Event Categories

```python
from pattern_stack.atoms.shared.events.types import EventCategory

EventCategory.STATE       # State transitions (default: store + broadcast)
EventCategory.BUSINESS    # Business events (default: store + broadcast)
EventCategory.CHANGE      # Field changes (default: store only)
EventCategory.ACTIVITY    # Activity tracking (default: store only)
EventCategory.UI          # UI events (default: broadcast only)
```

### Pattern Configuration Examples

**Audit-only pattern** (no broadcasting):
```python
class AuditedEntity(BasePattern):
    class Pattern:
        event_behavior = {
            EventCategory.CHANGE: {"persist": True, "broadcast": False},
            EventCategory.STATE: {"persist": True, "broadcast": False},
            EventCategory.BUSINESS: {"persist": True, "broadcast": False}
        }
```

**Real-time pattern** (broadcast everything):
```python
class RealtimeEntity(BasePattern):
    class Pattern:
        event_behavior = {
            EventCategory.CHANGE: {"persist": True, "broadcast": True},
            EventCategory.STATE: {"persist": True, "broadcast": True},
            EventCategory.ACTIVITY: {"persist": True, "broadcast": True}
        }
```

**Ephemeral pattern** (minimal persistence):
```python
class EphemeralEntity(BasePattern):
    class Pattern:
        event_behavior = {
            EventCategory.CHANGE: {"persist": False, "broadcast": False},
            EventCategory.STATE: {"persist": True, "broadcast": True},  # Only states
            EventCategory.UI: {"persist": False, "broadcast": True}
        }
```

## Event Behavior Control

### Hierarchical Resolution

Event behavior is resolved in this order (highest priority first):

1. **Explicit Parameters**: Override everything
2. **Pattern Configuration**: Pattern-specific behavior
3. **Global Defaults**: Category-based defaults

```python
event_system = get_event_system()

# 1. Explicit parameters (highest priority)
await event_system.emit(
    event,
    persist=True,      # Forces persistence
    broadcast=False    # Forces no broadcast
)

# 2. Pattern configuration (middle priority)
class MyPattern(BasePattern):
    class Pattern:
        event_behavior = {
            EventCategory.CHANGE: {"persist": True, "broadcast": True}
        }

await event_system.emit(event, source=my_pattern_instance)

# 3. Global defaults (lowest priority)
await event_system.emit(event)  # Uses category defaults
```

### Intent Methods

Use intent methods for clear, semantic event emission:

```python
event_system = get_event_system()

# Store AND broadcast (notifications, state changes)
await event_system.notify(event)
# Equivalent to: emit(event, persist=True, broadcast=True)

# Store only (audit trail, compliance)
await event_system.audit(event)
# Equivalent to: emit(event, persist=True, broadcast=False)

# Broadcast only (ephemeral notifications)
await event_system.broadcast(event)
# Equivalent to: emit(event, persist=False, broadcast=True)
```

### Global Defaults

Default behavior by category:

| Category | Persist | Broadcast | Use Case |
|----------|---------|-----------|----------|
| STATE | ✓ | ✓ | State transitions, workflow events |
| BUSINESS | ✓ | ✓ | Important business events |
| CHANGE | ✓ | ✗ | Field changes, audit trail |
| ACTIVITY | ✓ | ✗ | Activity tracking, analytics |
| UI | ✗ | ✓ | UI notifications, alerts |

### Overriding Defaults

**Per-event override**:
```python
# Force broadcast for a CHANGE event (normally store-only)
change_event = EventData(
    event_category=EventCategory.CHANGE,
    event_type="field.updated",
    entity_type="user",
    entity_id=user_id,
    metadata={"field": "email", "old": "old@example.com", "new": "new@example.com"}
)

# Override default behavior
await event_system.notify(change_event)  # Store AND broadcast
```

**Pattern-level override**:
```python
class ChatMessage(BasePattern):
    """Messages that broadcast changes in real-time."""

    class Pattern:
        # Override default CHANGE behavior (normally store-only)
        event_behavior = {
            EventCategory.CHANGE: {
                "persist": True,
                "broadcast": True  # Enable broadcasting
            }
        }
```

## Advanced Configuration

### Custom Event Store

Create a custom event store with specific behavior:

```python
from pattern_stack.atoms.shared.events.backends import MemoryEventStore

# Custom memory store with specific limits
custom_store = MemoryEventStore(
    max_events=5000,
    publish_to_bus=True
)

# Inject into factory
import pattern_stack.atoms.shared.events.factory as factory
factory._event_store = custom_store
```

### Metadata Size Limits

Events validate metadata size to prevent DoS attacks:

```python
# Default limit: 64KB
event = EventData(
    event_category=EventCategory.BUSINESS,
    event_type="large.event",
    entity_type="document",
    entity_id=doc_id,
    metadata={"content": "x" * 100000}  # Raises ValueError if > 64KB
)

await event_system.emit(event)
# ValueError: Event metadata size (100000 bytes) exceeds 64KB limit
```

### Event Store Health Checks

Monitor event store health:

```python
from pattern_stack.atoms.shared.events import get_event_store_health

# Get health status
health = await get_event_store_health()
# Returns: {"status": "healthy", "backend": "database", ...}
```

### Event Cleanup

Clean up expired events:

```python
from pattern_stack.atoms.shared.events import cleanup_expired_events

# Run cleanup (e.g., in a cron job)
deleted_count = await cleanup_expired_events()
print(f"Cleaned up {deleted_count} expired events")
```

## Best Practices

1. **Use Intent Methods**: Prefer `notify()`, `audit()`, `broadcast()` over `emit()` with parameters
2. **Configure Per-Pattern**: Use `Pattern.event_behavior` for pattern-specific needs
3. **Test with Memory Backend**: Always use `EventStoreConfig.configure_for_testing()` in tests
4. **Monitor Metadata Size**: Keep event metadata small and focused
5. **Clean Up Regularly**: Run `cleanup_expired_events()` periodically in production
6. **Isolate Tests**: Use `reset_event_store()` in test fixtures
7. **Use Categories Correctly**: Choose the right category for automatic behavior

## See Also

- [Quick Start Guide](./quickstart.md) - Get started quickly
- [Troubleshooting](./troubleshooting.md) - Common issues and solutions
- [Architecture Overview](../architecture/event-system.md) - How it works
- [FastAPI Integration](../api/integrations/fastapi.md) - App setup
