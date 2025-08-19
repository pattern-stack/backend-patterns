"""Events infrastructure subsystem for Pattern Stack.

This subsystem provides unified event storage and retrieval for:
- Change tracking: Field-level changes with old/new values
- State transitions: State machine transitions between states
- Business events: Domain-specific business events

The events subsystem follows the Infrastructure Subsystems Pattern with
swappable backends (database, memory, Redis) selected via configuration.

Example Usage:
    # Using the high-level service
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
    
    # Query entity history
    history = await service.get_entity_history("User", user_id)

Example Using EventStore Directly:
    from pattern_stack.atoms.events import get_event_store, EventData, EventCategory
    
    store = get_event_store()
    
    # Emit an event
    event = await store.emit(
        EventData(
            event_category=EventCategory.BUSINESS,
            event_type="user.registered",
            entity_type="User",
            entity_id=user_id,
            metadata={"source": "api"}
        )
    )
    
    # Query events
    from pattern_stack.atoms.events import EventFilters
    
    events = await store.query(
        EventFilters(
            entity_type="User",
            entity_id=user_id,
            limit=50
        )
    )

Configuration:
    Set these environment variables to configure the events subsystem:
    
    - EVENT_BACKEND: Backend to use ('database', 'memory', 'redis')
    - EVENT_RETENTION_DAYS: Days to retain events before cleanup
    - EVENT_PUBLISH_TO_BUS: Whether to publish to EventBus
    - EVENT_MEMORY_MAX_EVENTS: Max events for memory backend

Testing:
    For unit tests, use the memory backend:
    
    from pattern_stack.atoms.events import EventStoreConfig
    
    # In test setup
    EventStoreConfig.configure_for_testing()
"""

# Core components
# Backend implementations (usually not imported directly)
from pattern_stack.atoms.events.backends import (
    DatabaseEventStore,
    MemoryEventStore,
)
from pattern_stack.atoms.events.base import EventStore
from pattern_stack.atoms.events.factory import (
    EventStoreConfig,
    cleanup_expired_events,
    get_event_store,
    get_event_store_health,
    reset_event_store,
)
from pattern_stack.atoms.events.models import SystemEvent
from pattern_stack.atoms.events.service import (
    EventService,
    get_event_service,
    reset_event_service,
)

# Type definitions
from pattern_stack.atoms.events.types import (
    EventCategory,
    EventData,
    EventFilters,
    EventStats,
)

__all__ = [
    # Core abstractions
    "EventStore",
    "SystemEvent",
    "EventService",

    # Factory functions
    "get_event_store",
    "reset_event_store",
    "get_event_service",
    "reset_event_service",
    "cleanup_expired_events",
    "get_event_store_health",

    # Configuration
    "EventStoreConfig",

    # Type definitions
    "EventCategory",
    "EventData",
    "EventFilters",
    "EventStats",

    # Backend implementations
    "DatabaseEventStore",
    "MemoryEventStore",
]
