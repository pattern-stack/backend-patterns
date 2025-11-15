# Event System Quick Start

Get started with Pattern Stack's event system in under 5 minutes with zero configuration required.

## Zero-Config FastAPI Application

The simplest way to use the event system is through Pattern Stack's FastAPI application factory:

```python
from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.config.settings import get_settings

# Create app with automatic event system initialization
app = create_app(get_settings())

# That's it! The event system is ready to use
```

The event system auto-configures based on your environment:
- **Development/Testing**: Uses in-memory backend for fast iteration
- **Production**: Uses database backend for persistence
- **No configuration required**: Works out of the box

## Your First Event

Emit an event from anywhere in your application:

```python
from pattern_stack.atoms.shared.events import get_event_system, EventData, EventCategory
from datetime import datetime, UTC
from uuid import uuid4

# Get the event system (singleton)
event_system = get_event_system()

# Create and emit an event
event = EventData(
    event_category=EventCategory.BUSINESS,
    event_type="user.registered",
    entity_type="user",
    entity_id=uuid4(),
    metadata={"email": "user@example.com"},
    timestamp=datetime.now(UTC)
)

# Store and broadcast the event
await event_system.notify(event)
```

## Using Events with Patterns

Pattern Stack's patterns automatically emit events for state changes and field updates:

```python
from pattern_stack.atoms.patterns import BasePattern, Field, EventPattern

class Order(EventPattern):
    """Order with automatic state transition events."""
    __tablename__ = "orders"

    class Pattern:
        # Define state machine
        states = {
            "draft": ["confirmed", "cancelled"],
            "confirmed": ["shipped", "cancelled"],
            "shipped": ["delivered"],
            "delivered": [],
            "cancelled": []
        }
        initial_state = "draft"

        # Enable automatic event emission
        track_changes = True
        emit_state_transitions = True

    # Add domain fields
    customer_email = Field(str, required=True, max_length=320)
    total_amount = Field(float, required=True, min=0.01)

# Use the pattern
order = Order(
    customer_email="customer@example.com",
    total_amount=99.99
)
async with get_db() as db:
    db.add(order)
    await db.flush()

    # State transitions automatically emit events
    await order.transition_to("confirmed")
    # Event emitted: order.state_changed (draft → confirmed)
```

## Listening to Events

Subscribe to events using the event bus:

```python
from pattern_stack.atoms.shared.events import get_event_bus, Event

# Get the event bus
bus = get_event_bus()

# Define an event handler
async def on_order_confirmed(event: Event):
    print(f"Order confirmed: {event.metadata}")

# Subscribe to events
await bus.subscribe("order.state_changed", on_order_confirmed)

# Events are delivered in real-time when emitted
```

## Testing with Events

The event system automatically uses in-memory storage in tests:

```python
import pytest
from pattern_stack.atoms.shared.events import EventStoreConfig, get_event_system

@pytest.fixture(autouse=True)
def setup_test_events():
    """Auto-configure events for testing."""
    EventStoreConfig.configure_for_testing(publish_to_bus=True)
    yield
    # Cleanup happens automatically

async def test_event_emission():
    """Events work in tests with zero setup."""
    event_system = get_event_system()

    event = EventData(
        event_category=EventCategory.BUSINESS,
        event_type="test.event",
        entity_type="test",
        entity_id=uuid4(),
        metadata={"test": "data"}
    )

    stored = await event_system.notify(event)
    assert stored is not None
    assert stored.event_type == "test.event"
```

## What Just Happened?

With zero configuration, you now have:

1. **Automatic Backend Selection**: Database in production, memory in testing
2. **Event Storage**: All events are persisted with full audit trail
3. **Event Broadcasting**: Real-time event delivery to subscribers
4. **Pattern Integration**: Automatic events for state changes and field updates
5. **Test Isolation**: Each test gets a clean event store

## Next Steps

- [Configuration Guide](./configuration.md) - Customize event behavior
- [Troubleshooting](./troubleshooting.md) - Common issues and solutions
- [Architecture Overview](../architecture/event-system.md) - How it works
- [FastAPI Integration](../api/integrations/fastapi.md) - Advanced app setup

## Key Concepts

**Event Categories**: Events are categorized for automatic behavior:
- `STATE`: State transitions (stored + broadcast)
- `BUSINESS`: Business events (stored + broadcast)
- `CHANGE`: Field changes (stored only)
- `ACTIVITY`: Activity tracking (stored only)
- `UI`: UI events (broadcast only)

**Intent Methods**: Express your intent clearly:
- `event_system.notify(event)` - Store AND broadcast
- `event_system.audit(event)` - Store only (audit trail)
- `event_system.broadcast(event)` - Broadcast only (ephemeral)

**Hierarchical Control**: Behavior can be customized at three levels:
1. Explicit parameters override everything
2. Pattern configuration controls pattern-specific behavior
3. Global defaults based on event category

See the [Configuration Guide](./configuration.md) for details.
