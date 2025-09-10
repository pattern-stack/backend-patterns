"""Unified event system with hierarchical control and explicit intent methods.

This module provides the EventSystem class that unifies EventStore (persistence)
and EventBus (real-time notifications) with hierarchical behavior resolution.
"""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, ClassVar
from uuid import UUID

from pattern_stack.atoms.shared.events.bus import EventBus, get_event_bus
from pattern_stack.atoms.shared.events.factory import get_event_store
from pattern_stack.atoms.shared.events.models import SystemEvent
from pattern_stack.atoms.shared.events.types import EventCategory, EventData


@dataclass(frozen=True)
class EventNotification:
    """Notification sent to EventBus when an event is broadcast."""

    category: EventCategory
    type: str
    entity_id: UUID | None
    entity_type: str | None
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    stored_event_id: UUID | None = None

    @property
    def event_type(self) -> str:
        """Event type for EventBus compatibility."""
        return self.type


class EventSystem:
    """Unified event system with hierarchical control.

    Provides both explicit intent methods and flexible emission with
    hierarchical configuration resolution.
    """

    # Global defaults by event category
    GLOBAL_DEFAULTS: ClassVar[dict[EventCategory, dict[str, bool]]] = {
        EventCategory.STATE: {"persist": True, "broadcast": True},
        EventCategory.BUSINESS: {"persist": True, "broadcast": True},
        EventCategory.CHANGE: {"persist": True, "broadcast": False},
        EventCategory.ACTIVITY: {"persist": True, "broadcast": False},
        EventCategory.UI: {"persist": False, "broadcast": True},
    }

    def __init__(self):
        """Initialize the event system with store and bus."""
        self.store = get_event_store()
        self.bus: EventBus = get_event_bus()
        self._executor = ThreadPoolExecutor(max_workers=1)

    # ===== EXPLICIT INTENT METHODS =====

    async def audit(
        self, event_data: EventData, source: Any | None = None
    ) -> SystemEvent | None:
        """Store for audit trail. NEVER broadcasts.

        Use for: Field changes, audit logs, compliance tracking

        Args:
            event_data: The event to emit
            source: Optional pattern instance for configuration

        Returns:
            The stored event or None
        """
        return await self.emit(event_data, persist=True, broadcast=False, source=source)

    async def notify(
        self, event_data: EventData, source: Any | None = None
    ) -> SystemEvent | None:
        """Store AND broadcast for real-time updates.

        Use for: State changes, important business events

        Args:
            event_data: The event to emit
            source: Optional pattern instance for configuration

        Returns:
            The stored event or None
        """
        return await self.emit(event_data, persist=True, broadcast=True, source=source)

    async def broadcast(self, event_data: EventData, source: Any | None = None) -> None:
        """Broadcast only. Ephemeral, no storage.

        Use for: UI notifications, temporary alerts

        Args:
            event_data: The event to emit
            source: Optional pattern instance for configuration
        """
        await self.emit(event_data, persist=False, broadcast=True, source=source)
        return

    # ===== FLEXIBLE PARAMETRIC METHOD =====

    async def emit(
        self,
        event_data: EventData,
        persist: bool | None = None,
        broadcast: bool | None = None,
        source: Any | None = None,
    ) -> SystemEvent | None:
        """Emit with hierarchical control.

        Resolution hierarchy (highest priority first):
        1. Explicit parameters (persist/broadcast if provided)
        2. Pattern.event_behavior configuration (if source provided)
        3. Global defaults based on event category

        Args:
            event_data: The event to emit
            persist: Explicitly control storage (overrides all)
            broadcast: Explicitly control broadcasting (overrides all)
            source: Pattern instance for configuration lookup

        Returns:
            The stored event if persisted, None otherwise
        """
        final_persist, final_broadcast = self._resolve_behavior(
            event_data, persist, broadcast, source
        )

        stored_event = None
        if final_persist:
            stored_event = await self.store.emit(event_data)

        if final_broadcast:
            notification = EventNotification(
                category=event_data.event_category,
                type=event_data.event_type,
                entity_id=event_data.entity_id,
                entity_type=event_data.entity_type,
                metadata=event_data.metadata or {},
                timestamp=event_data.timestamp or datetime.now(UTC),
                stored_event_id=stored_event.id if stored_event else None,
            )
            await self.bus.publish(notification)

        return stored_event

    def _resolve_behavior(
        self,
        event_data: EventData,
        persist: bool | None,
        broadcast: bool | None,
        source: Any | None,
    ) -> tuple[bool, bool]:
        """Resolve using hierarchy: explicit > pattern > global.

        Args:
            event_data: The event being emitted
            persist: Explicit persist parameter
            broadcast: Explicit broadcast parameter
            source: Pattern instance for configuration

        Returns:
            Tuple of (should_persist, should_broadcast)
        """
        # 1. Explicit parameters win
        if persist is not None and broadcast is not None:
            return persist, broadcast

        # 2. Check pattern-level configuration
        if source and hasattr(source, "Pattern"):
            pattern_config = source.Pattern
            if hasattr(pattern_config, "event_behavior"):
                behaviors = pattern_config.event_behavior.get(event_data.event_category)
                if behaviors:
                    final_persist = (
                        persist
                        if persist is not None
                        else behaviors.get("persist", True)
                    )
                    final_broadcast = (
                        broadcast
                        if broadcast is not None
                        else behaviors.get("broadcast", False)
                    )
                    return final_persist, final_broadcast

        # 3. Fall back to global defaults
        defaults = self.GLOBAL_DEFAULTS.get(event_data.event_category)

        # Ultimate fallback if no defaults found
        if defaults is None:
            defaults = {"persist": True, "broadcast": False}

        final_persist = persist if persist is not None else defaults["persist"]
        final_broadcast = broadcast if broadcast is not None else defaults["broadcast"]

        return final_persist, final_broadcast

    # ===== SYNCHRONOUS EMISSION =====

    def emit_sync(
        self,
        event_data: EventData,
        persist: bool | None = None,
        broadcast: bool | None = None,
        source: Any | None = None,
    ) -> None:
        """Synchronous emission using thread pool executor.

        This method allows synchronous code (like state transitions) to emit
        events without blocking on async operations.

        Args:
            event_data: The event to emit
            persist: Explicitly control storage
            broadcast: Explicitly control broadcasting
            source: Pattern instance for configuration
        """
        # Schedule the async emit in the background
        asyncio.run_coroutine_threadsafe(
            self.emit(event_data, persist, broadcast, source),
            asyncio.get_event_loop()
            if asyncio._get_running_loop()
            else asyncio.new_event_loop(),
        )

        # Don't wait for completion - fire and forget
        # This matches the BasePattern._emit_event_sync pattern

    async def close(self) -> None:
        """Clean up resources."""
        self._executor.shutdown(wait=False)


# Singleton instance
_event_system: EventSystem | None = None


def get_event_system() -> EventSystem:
    """Get the global event system instance.

    Returns:
        The singleton EventSystem instance
    """
    global _event_system
    if _event_system is None:
        _event_system = EventSystem()
    return _event_system


def reset_event_system() -> None:
    """Reset the global event system instance.

    This is primarily for testing purposes.
    """
    global _event_system
    if _event_system:
        task = asyncio.create_task(_event_system.close())
        task.add_done_callback(lambda _: None)  # Suppress warning
    _event_system = None
