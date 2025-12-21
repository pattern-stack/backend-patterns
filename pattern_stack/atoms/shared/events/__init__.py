"""Unified events subsystem for Pattern Stack.

This subsystem combines:
- EventStore: Persistent event storage with multiple backends
- EventBus: Real-time event broadcasting
- EventSystem: Unified system with hierarchical behavior control
"""

# Core event system
# Backend implementations
from pattern_stack.atoms.shared.events.backends import (
    DatabaseEventStore,
    MemoryEventStore,
)

# Event bus (real-time)
from pattern_stack.atoms.shared.events.bus import (
    Event,
    EventBus,
    EventHandler,
    get_event_bus,
    set_event_bus,
)
from pattern_stack.atoms.shared.events.bus import (
    SystemEvent as BusSystemEvent,
)
from pattern_stack.atoms.shared.events.factory import (
    EventStoreConfig,
    cleanup_expired_events,
    get_event_store,
    get_event_store_health,
    reset_event_store,
)

# Gated event bus (priority-ordered interception)
from pattern_stack.atoms.shared.events.gated import (
    Gate,
    GateBlocked,
    GatedEventBus,
    GateResult,
)

# Models and types
from pattern_stack.atoms.shared.events.models import SystemEvent

# Service layer
from pattern_stack.atoms.shared.events.service import (
    EventService,
    get_event_service,
    reset_event_service,
)

# Event store (persistence)
from pattern_stack.atoms.shared.events.store import EventStore
from pattern_stack.atoms.shared.events.system import (
    EventNotification,
    EventSystem,
    get_event_system,
    reset_event_system,
)
from pattern_stack.atoms.shared.events.types import (
    EventCategory,
    EventData,
    EventFilters,
    EventStats,
)

__all__ = [
    "BusSystemEvent",
    "DatabaseEventStore",
    "Event",
    "EventBus",
    "EventCategory",
    "EventData",
    "EventFilters",
    "EventHandler",
    "EventNotification",
    "EventService",
    "EventStats",
    "EventStore",
    "EventStoreConfig",
    "EventSystem",
    "Gate",
    "GateBlocked",
    "GateResult",
    "GatedEventBus",
    "MemoryEventStore",
    "SystemEvent",
    "cleanup_expired_events",
    "get_event_bus",
    "get_event_service",
    "get_event_store",
    "get_event_store_health",
    "get_event_system",
    "reset_event_service",
    "reset_event_store",
    "reset_event_system",
    "set_event_bus",
]
