# Event System Documentation

Welcome to the Pattern Stack Event System documentation. The event system provides zero-configuration event handling with automatic backend selection, real-time event bus, and persistent audit trails.

## Quick Navigation

### Getting Started

- **[Quick Start Guide](./quickstart.md)** - Get started in under 5 minutes with zero configuration
  - Zero-config FastAPI application setup
  - Your first event emission
  - Using events with patterns
  - Listening to events
  - Testing with events

### Configuration

- **[Configuration Guide](./configuration.md)** - Complete configuration reference
  - Auto-configuration behavior
  - Environment settings
  - Backend selection (database/memory/redis)
  - Testing configuration
  - Production configuration
  - Pattern-level configuration
  - Event behavior control

### Help & Support

- **[Troubleshooting Guide](./troubleshooting.md)** - Common issues and solutions
  - Backend configuration issues
  - Event storage problems
  - Event broadcasting issues
  - Test isolation problems
  - Performance issues
  - Integration issues

### API Reference

- **[FastAPI Integration](../api/integrations/fastapi.md)** - FastAPI application factory
  - `create_app()` function reference
  - Lifecycle management
  - Auto-configuration flow
  - Health endpoints
  - Event system integration
  - Middleware and exception handling

### Architecture

- **[Event System Architecture](../architecture/event-system.md)** - How it works
  - System overview
  - Auto-configuration design
  - Backend implementations
  - Event flow
  - Performance characteristics

## Key Features

### Zero Configuration

```python
from pattern_stack.atoms.app import create_app

# One line to get a fully configured app with events
app = create_app()
```

- Auto-selects database backend in production
- Auto-selects memory backend in testing
- Works out of the box with sensible defaults

### Event Categories

Events are automatically categorized for appropriate handling.
See `specs/event-category-semantics.md` for detailed definitions.

| Category | Default Behavior | Use Case |
|----------|-----------------|----------|
| **LIFECYCLE** | Store + Broadcast | Entity existence (created, deleted, started, ended) |
| **ACTIVITY** | Store + Broadcast | Actions during execution (tool calls, API requests) |
| **BUSINESS** | Store + Broadcast | Domain-specific events (payment.authorized) |
| **STATE** | Store + Broadcast | State machine transitions |
| **CHANGE** | Store Only | Field changes, audit trail |
| **UI** | Broadcast Only | Ephemeral UI notifications (never persisted) |

### Intent Methods

Express your intent clearly with semantic methods:

```python
event_system = get_event_system()

# Store AND broadcast (notifications, state changes)
await event_system.notify(event)

# Store only (audit trail, compliance)
await event_system.audit(event)

# Broadcast only (ephemeral notifications)
await event_system.broadcast(event)
```

### Pattern Integration

Patterns automatically emit events for state changes and field updates:

```python
from pattern_stack.atoms.patterns import EventPattern

class Order(EventPattern):
    class Pattern:
        states = {
            "draft": ["confirmed"],
            "confirmed": ["shipped"],
            "shipped": ["delivered"]
        }
        track_changes = True
        emit_state_transitions = True

# State transitions automatically emit events
await order.transition_to("confirmed")
# → Event emitted: order.state_changed (draft → confirmed)
```

## Common Use Cases

### Audit Trail

```python
# All field changes are automatically tracked
user.email = "new@example.com"
await db.flush()
# → Event emitted: user.field_changed (email: old → new)
```

### Real-Time Notifications

```python
# Subscribe to events
bus = get_event_bus()
await bus.subscribe("order.confirmed", send_confirmation_email)

# Events broadcast to all subscribers
await event_system.notify(order_confirmed_event)
```

### Analytics & Metrics

```python
# Track activity
await event_system.audit(EventData(
    event_category=EventCategory.ACTIVITY,
    event_type="page.viewed",
    entity_type="page",
    entity_id=page_id,
    metadata={"user_id": str(user_id), "duration": 45}
))
```

### State Machine Workflows

```python
# State transitions with automatic events
class Document(EventPattern):
    class Pattern:
        states = {
            "draft": ["review", "archived"],
            "review": ["approved", "rejected", "draft"],
            "approved": ["published", "archived"],
            "rejected": ["draft", "archived"],
            "published": ["archived"],
            "archived": []
        }

# Each transition emits an event
await doc.transition_to("review")
# → Event: document.state_changed (draft → review)
```

## Testing

The event system automatically configures for testing:

```python
import pytest
from pattern_stack.atoms.shared.events import EventStoreConfig

@pytest.fixture(autouse=True)
def setup_events():
    # Auto-configure for testing (memory backend)
    EventStoreConfig.configure_for_testing()
    yield

# Events work in tests with zero additional setup
async def test_event_emission():
    event_system = get_event_system()
    stored = await event_system.notify(event)
    assert stored is not None
```

## Production Deployment

Default configuration works for production:

```python
# .env or settings.py
EVENT_BACKEND=database
EVENT_PUBLISH_TO_BUS=true
DATABASE_URL=postgresql+asyncpg://user:pass@db.prod.example.com/dbname

# App auto-configures from settings
app = create_app(get_settings())
```

## Advanced Topics

- **Custom Backends**: Implement `EventStore` interface for custom storage
- **Event Cleanup**: Periodic cleanup with `cleanup_expired_events()`
- **Health Monitoring**: Use `get_event_store_health()` for health checks
- **Metadata Validation**: Events validate metadata size (64KB limit)
- **Hierarchical Control**: Override behavior at global, pattern, or event level

## Learn More

- [Main README](../../README.md) - Pattern Stack overview
- [CLAUDE.md](../../CLAUDE.md) - Development guide
- [Architecture Documentation](../architecture/) - System architecture
- [API Documentation](../api/) - API reference

## Need Help?

1. Start with [Quick Start Guide](./quickstart.md)
2. Check [Troubleshooting Guide](./troubleshooting.md)
3. Review [Configuration Guide](./configuration.md)
4. See [FastAPI Integration](../api/integrations/fastapi.md)

## Version

This documentation covers Pattern Stack Event System v1.0 (auto-configuration release).

**Key Changes**:
- Zero-configuration setup with automatic backend selection
- Lazy initialization with singleton pattern
- `EventStoreConfig` helper for testing and production
- Intent methods (`notify`, `audit`, `broadcast`)
- Hierarchical event behavior control
