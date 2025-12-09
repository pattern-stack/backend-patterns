# Event Bus Factory v1 - Implementation Plan

**Status**: Approved
**Date**: 2025-12-08
**Scope**: Pattern-Stack Core Enhancement (Single-Tenant)

## Summary

Add a Channel Factory pattern that allows developers to create named, isolated event channels within a single application. This enables domain-specific event buses without cross-talk, while remaining backward-compatible with existing singleton usage.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Multi-tenancy | Deferred to v2 | Simplifies v1, no immediate need |
| Channel naming | Simple names (`agent`, `system`) | No namespace/tenant prefixes in v1 |
| Channel-to-backend | Shared global backend | Channels are logical groupings |
| Subscription scope | All events on channel | Match existing EventBus behavior |
| Channel lifecycle | Ephemeral (factory pattern) | Simpler, no state to manage |
| BroadcastConfig | Metadata only | No `emit_broadcast()` method |
| Namespace prefix | Removed from v1 | Deferred with multi-tenancy |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      EventSystem                             │
│  (Now accepts optional bus/store via DI)                    │
│  EventSystem(bus=my_bus, store=my_store)                    │
└──────────────┬──────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────┐    ┌──────────────────────────┐
│      EventStore          │    │    Channel Factory       │
│   (Unchanged)            │    │    channel(name)         │
│                          │    │                          │
│                          │    │    ┌──────────────────┐  │
│                          │    │    │ Channel          │  │
│                          │    │    │  - name: str     │  │
│                          │    │    │  - publish()     │  │
│                          │    │    │  - subscribe()   │  │
│                          │    │    └──────────────────┘  │
└──────────────────────────┘    └──────────────────────────┘
```

## API Design

### Channel Factory

```python
# pattern_stack/atoms/broadcast/channels.py

from dataclasses import dataclass
from typing import Any, Callable, Awaitable

BroadcastHandler = Callable[[str, dict[str, Any]], Awaitable[None]]


@dataclass(frozen=True)
class Channel:
    """A named broadcast channel.

    Channels are lightweight wrappers that route events through
    the global broadcast backend using the channel name.
    """

    name: str

    async def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        """Publish an event to this channel.

        Args:
            event_type: Event identifier (e.g., "conversation.completed")
            payload: Event data
        """
        from pattern_stack.atoms.broadcast import get_broadcast
        backend = get_broadcast()
        await backend.broadcast(self.name, event_type, payload)

    async def subscribe(self, handler: BroadcastHandler) -> None:
        """Subscribe to all events on this channel.

        Args:
            handler: Async function(event_type, payload) called for each event
        """
        from pattern_stack.atoms.broadcast import get_broadcast
        backend = get_broadcast()
        await backend.subscribe(self.name, handler)


def channel(name: str) -> Channel:
    """Create a named channel.

    Channels provide isolated event namespaces within an application.
    Multiple calls with the same name create equivalent channels
    (they route to the same logical channel).

    Examples:
        # Domain-specific channels
        agent_channel = channel("agent")
        await agent_channel.publish("conversation.completed", {"id": "..."})

        # System-wide events
        system_channel = channel("system")
        await system_channel.subscribe(on_system_event)

    Args:
        name: Channel identifier (e.g., "agent", "trading", "system")

    Returns:
        Channel instance for publishing/subscribing
    """
    return Channel(name=name)
```

### BroadcastConfig (Metadata)

```python
# pattern_stack/atoms/patterns/mixins/broadcast.py

from dataclasses import dataclass, field
from typing import ClassVar


@dataclass
class BroadcastConfig:
    """Declarative configuration for pattern broadcasting.

    This is metadata that documents what events a pattern emits
    and which channel they go to. It does NOT automatically emit
    events - that remains the responsibility of the service layer.

    Attributes:
        channel: Target channel name. If None, uses lowercase pattern name.
        events: List of event types this pattern may emit.
        enabled: Kill switch for broadcasting (checked by service layer).
    """

    channel: str | None = None
    events: list[str] = field(default_factory=list)
    enabled: bool = True

    def get_channel_name(self, pattern_name: str) -> str:
        """Get channel name, defaulting to lowercase pattern name."""
        return self.channel or pattern_name.lower()


# Usage in patterns:
#
# class Conversation(EventPattern):
#     class Pattern:
#         broadcast: ClassVar[BroadcastConfig] = BroadcastConfig(
#             channel="agent",
#             events=["started", "completed", "failed"],
#         )
```

### EventSystem DI

```python
# Modification to pattern_stack/atoms/shared/events/system.py

class EventSystem:
    """Unified event facade with optional dependency injection.

    Args:
        bus: Optional EventBus instance. Defaults to global singleton.
        store: Optional EventStore instance. Defaults to global singleton.
    """

    def __init__(
        self,
        bus: EventBus | None = None,
        store: EventStore | None = None,
    ) -> None:
        self._bus = bus
        self._store = store

    @property
    def bus(self) -> EventBus:
        if self._bus is not None:
            return self._bus
        return get_event_bus()  # Global singleton

    @property
    def store(self) -> EventStore:
        if self._store is not None:
            return self._store
        return get_event_store()  # Global singleton

    # ... rest of methods use self.bus and self.store
```

## Implementation Tasks

### Phase 1: Channel Factory

1. **Create `channels.py` module**
   - Location: `pattern_stack/atoms/broadcast/channels.py`
   - Implement `Channel` dataclass
   - Implement `channel()` factory function
   - Export from `pattern_stack/atoms/broadcast/__init__.py`

2. **Add unit tests**
   - Location: `tests/atoms/broadcast/test_channels.py`
   - Test channel creation
   - Test publish routes to correct channel name
   - Test subscribe receives correct events
   - Test multiple channels are isolated

3. **Add integration tests**
   - Test with in-memory backend
   - Test with Redis backend (if available)

### Phase 2: BroadcastConfig

4. **Create broadcast config module**
   - Location: `pattern_stack/atoms/patterns/mixins/broadcast.py`
   - Implement `BroadcastConfig` dataclass
   - Document usage pattern (metadata only)

5. **Add to BasePattern (optional)**
   - Add `broadcast: ClassVar[BroadcastConfig | None] = None` to BasePattern
   - Or keep as opt-in mixin

6. **Add unit tests**
   - Test config defaults
   - Test `get_channel_name()` derivation

### Phase 3: EventSystem DI

7. **Refactor EventSystem**
   - Add optional `bus` and `store` parameters to `__init__`
   - Add properties that fall back to global singletons
   - Update all internal method calls to use properties

8. **Add unit tests**
   - Test default behavior unchanged
   - Test injected bus is used
   - Test injected store is used
   - Test mixed injection (custom bus, default store)

9. **Update documentation**
   - Add docstrings
   - Update any existing EventSystem docs

## File Changes

| File | Change |
|------|--------|
| `pattern_stack/atoms/broadcast/channels.py` | **New** - Channel factory |
| `pattern_stack/atoms/broadcast/__init__.py` | Export `channel`, `Channel` |
| `pattern_stack/atoms/patterns/mixins/broadcast.py` | **New** - BroadcastConfig |
| `pattern_stack/atoms/patterns/mixins/__init__.py` | Export BroadcastConfig |
| `pattern_stack/atoms/shared/events/system.py` | Add DI support |
| `tests/atoms/broadcast/test_channels.py` | **New** - Channel tests |
| `tests/atoms/patterns/mixins/test_broadcast.py` | **New** - Config tests |
| `tests/atoms/shared/events/test_system.py` | Add DI tests |

## Usage Examples

### Basic Channel Usage

```python
from pattern_stack.atoms.broadcast.channels import channel

# Create channels for different domains
agent_channel = channel("agent")
trading_channel = channel("trading")

# Publish events
await agent_channel.publish("conversation.completed", {
    "conversation_id": "conv_123",
    "tokens_used": 1500,
})

await trading_channel.publish("order.executed", {
    "order_id": "ord_456",
    "symbol": "AAPL",
})

# Subscribe to events
async def on_agent_event(event_type: str, payload: dict):
    if event_type == "conversation.completed":
        print(f"Conversation {payload['conversation_id']} done")

await agent_channel.subscribe(on_agent_event)
```

### Pattern with BroadcastConfig

```python
from pattern_stack.atoms.patterns import EventPattern
from pattern_stack.atoms.patterns.mixins.broadcast import BroadcastConfig

class Conversation(EventPattern):
    """Conversation pattern with broadcast metadata."""

    __tablename__ = "conversations"

    class Pattern:
        entity = "conversation"
        initial_state = "pending"
        states = {
            "pending": ["active", "cancelled"],
            "active": ["completed", "failed"],
        }

        # Broadcast metadata (not auto-emitting)
        broadcast = BroadcastConfig(
            channel="agent",
            events=["started", "completed", "failed"],
        )
```

### Service Layer Publishing

```python
from pattern_stack.atoms.broadcast.channels import channel

class ConversationService:
    """Service that handles conversation lifecycle."""

    async def complete(self, conversation: Conversation) -> None:
        conversation.state = "completed"
        await self.db.commit()

        # Explicit publishing (not automatic)
        config = Conversation.Pattern.broadcast
        if config.enabled:
            ch = channel(config.get_channel_name("Conversation"))
            await ch.publish("conversation.completed", {
                "conversation_id": str(conversation.id),
                "tokens_used": conversation.token_usage,
            })
```

### Custom EventSystem

```python
from pattern_stack.atoms.shared.events.system import EventSystem
from pattern_stack.atoms.shared.events.bus import EventBus

# Create isolated event system for a subsystem
trading_bus = EventBus()
trading_system = EventSystem(bus=trading_bus)

# This system's events don't pollute the global bus
await trading_system.emit(order_event)
```

## Success Criteria

- [ ] `channel("name")` creates working Channel instances
- [ ] Channels with different names are isolated
- [ ] Channels with same name route to same logical channel
- [ ] BroadcastConfig provides useful metadata
- [ ] EventSystem accepts optional bus/store injection
- [ ] All existing tests pass (backward compatibility)
- [ ] New tests cover all new functionality
- [ ] Code coverage remains ≥80%

## Future Considerations (v2)

Deferred items that may be added later:

- **Multi-tenancy**: `tenant_channel()`, tenant context, scoped naming
- **Pattern subscriptions**: `subscribe_pattern("agent.*", handler)`
- **Validation**: Warn when publishing events not in `BroadcastConfig.events`
- **Auto-discovery**: Register all pattern broadcast configs at startup
- **Schema generation**: Export event schemas for frontend/docs

## References

- Original PRD discussion: 2025-12-08
- Related: EventStore, EventBus, EventSystem in `pattern_stack/atoms/shared/events/`
- Related: BroadcastBackend in `pattern_stack/atoms/broadcast/`
