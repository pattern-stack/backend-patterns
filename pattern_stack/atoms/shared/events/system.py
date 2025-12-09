"""Unified event system with hierarchical control and explicit intent methods.

This module provides the EventSystem class that unifies EventStore (persistence)
and EventBus (real-time notifications) with hierarchical behavior resolution.
"""

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any, ClassVar
from uuid import UUID

from pattern_stack.atoms.shared.events.bus import Event, EventBus, get_event_bus
from pattern_stack.atoms.shared.events.factory import get_event_store
from pattern_stack.atoms.shared.events.models import SystemEvent
from pattern_stack.atoms.shared.events.store import EventStore
from pattern_stack.atoms.shared.events.types import EventCategory, EventData
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True, kw_only=True)
class EventNotification(Event):
    """Notification sent to EventBus when an event is broadcast."""

    category: EventCategory
    type: str
    entity_id: UUID | None
    entity_type: str | None
    stored_event_id: UUID | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def event_type(self) -> str:
        """Event type for EventBus compatibility."""
        return self.type


class EventSystem:
    """Unified event facade with optional dependency injection.

    EventSystem provides a unified interface for event persistence (store)
    and real-time broadcasting (bus). By default, it uses global singletons,
    but custom instances can be injected for isolated subsystems.

    Args:
        bus: Optional EventBus instance. If None, uses global singleton.
        store: Optional EventStore instance. If None, uses global singleton.

    Examples:
        # Default usage (global singletons)
        system = EventSystem()
        await system.emit(event)

        # Isolated subsystem with custom bus
        trading_bus = EventBus()
        trading_system = EventSystem(bus=trading_bus)
        await trading_system.emit(order_event)  # Uses trading_bus

        # Fully custom system
        custom_bus = EventBus()
        custom_store = get_event_store(backend="memory")
        isolated_system = EventSystem(bus=custom_bus, store=custom_store)
    """

    # Small cache for pattern behavior lookups to avoid repeated getattr/dict ops
    # Keyed by (pattern_cls, EventCategory)
    @staticmethod
    @lru_cache(maxsize=256)
    def _cached_behavior(
        pattern_cls: type[Any], category: EventCategory
    ) -> tuple[bool | None, bool | None] | None:
        try:
            pattern_config = getattr(pattern_cls, "Pattern", None)
            if pattern_config and hasattr(pattern_config, "event_behavior"):
                behaviors = pattern_config.event_behavior.get(category)
                if behaviors:
                    # Return possibly None values if keys are absent; caller applies defaults
                    return behaviors.get("persist"), behaviors.get("broadcast")
        except Exception:
            # Defensive: on any error, treat as no config
            return None
        return None

    @staticmethod
    def clear_behavior_cache() -> None:
        """Clear the behavior resolution cache (useful for tests)."""
        EventSystem._cached_behavior.cache_clear()

    # Global defaults by event category
    # See specs/event-category-semantics.md for detailed category definitions
    GLOBAL_DEFAULTS: ClassVar[dict[EventCategory, dict[str, bool]]] = {
        EventCategory.LIFECYCLE: {"persist": True, "broadcast": True},
        EventCategory.ACTIVITY: {"persist": True, "broadcast": True},
        EventCategory.BUSINESS: {"persist": True, "broadcast": True},
        EventCategory.STATE: {"persist": True, "broadcast": True},
        EventCategory.CHANGE: {"persist": True, "broadcast": False},
        EventCategory.UI: {"persist": False, "broadcast": True},
    }

    def __init__(
        self,
        bus: EventBus | None = None,
        store: EventStore | None = None,
    ) -> None:
        """Initialize the event system with optional dependency injection.

        Args:
            bus: Optional EventBus instance. If None, uses global singleton.
            store: Optional EventStore instance. If None, uses global singleton.
        """
        self._bus = bus
        self._store = store
        self._executor = ThreadPoolExecutor(max_workers=1)

    @property
    def store(self) -> EventStore:
        """Get the event store (injected or global singleton).

        Using a property instead of caching ensures we always use
        the current store, which is important for test isolation.
        """
        if self._store is not None:
            return self._store
        return get_event_store()

    @property
    def bus(self) -> EventBus:
        """Get the event bus (injected or global singleton).

        Using a property for consistency with store property.
        """
        if self._bus is not None:
            return self._bus
        return get_event_bus()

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

        Raises:
            ValueError: If metadata exceeds size limits
        """
        # Validate metadata size to prevent DoS attacks
        if event_data.metadata:
            try:
                metadata_size = len(json.dumps(event_data.metadata))
                if metadata_size > 64 * 1024:  # 64KB limit
                    raise ValueError(
                        f"Event metadata size ({metadata_size} bytes) exceeds 64KB limit"
                    )
            except (TypeError, ValueError) as e:
                if "metadata size" in str(e):
                    raise
                # If JSON serialization fails, that's also a problem
                raise ValueError(f"Event metadata is not JSON serializable: {e}") from e

        final_persist, final_broadcast = self._resolve_behavior(
            event_data, persist, broadcast, source
        )

        stored_event = None
        if final_persist:
            try:
                stored_event = await self.store.emit(event_data)
            except Exception as e:
                # Log error but don't fail the operation
                logger.warning(
                    "Event storage failed",
                    extra={
                        "error": str(e),
                        "event_type": event_data.event_type,
                        "event_category": event_data.event_category.value
                        if isinstance(event_data.event_category, EventCategory)
                        else event_data.event_category,
                        "entity_type": event_data.entity_type,
                        "entity_id": str(event_data.entity_id)
                        if event_data.entity_id
                        else None,
                    },
                    exc_info=True,
                )
                # Continue without storing - this is fire-and-forget

        if final_broadcast:
            try:
                # Ensure category is EventCategory type
                category = event_data.event_category
                if isinstance(category, str):
                    category = EventCategory(category)

                # Convert stored event ID to UUID type for compatibility
                stored_id: UUID | None = None
                if stored_event:
                    # stored_event.id should be a UUID, but type checker sees it as Column
                    stored_id = stored_event.id  # type: ignore[assignment]

                notification = EventNotification(
                    category=category,
                    type=event_data.event_type,
                    entity_id=event_data.entity_id,
                    entity_type=event_data.entity_type,
                    stored_event_id=stored_id,
                    metadata=event_data.metadata or {},
                    timestamp=event_data.timestamp or datetime.now(UTC),
                )
                await self.bus.publish(notification)
            except Exception as e:
                # Log error but don't fail the operation
                logger.warning(
                    "Event broadcast failed",
                    extra={
                        "error": str(e),
                        "event_type": event_data.event_type,
                        "event_category": event_data.event_category.value
                        if isinstance(event_data.event_category, EventCategory)
                        else event_data.event_category,
                        "entity_type": event_data.entity_type,
                        "entity_id": str(event_data.entity_id)
                        if event_data.entity_id
                        else None,
                    },
                    exc_info=True,
                )
                # Continue without broadcasting - this is fire-and-forget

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
        if source is not None:
            # Ensure category is EventCategory type for lookup/cache key
            category_for_lookup = event_data.event_category
            if isinstance(category_for_lookup, str):
                category_for_lookup = EventCategory(category_for_lookup)

            # First, try instance-level Pattern configuration (not cached)
            try:
                pattern_config = getattr(source, "Pattern", None)
                if pattern_config and hasattr(pattern_config, "event_behavior"):
                    behaviors = pattern_config.event_behavior.get(category_for_lookup)
                    if behaviors is not None:
                        persist_cfg = behaviors.get("persist")
                        broadcast_cfg = behaviors.get("broadcast")
                        # Fall back to global defaults when keys are missing
                        defaults = self.GLOBAL_DEFAULTS.get(
                            category_for_lookup, {"persist": True, "broadcast": False}
                        )
                        final_persist = (
                            persist
                            if persist is not None
                            else (
                                persist_cfg
                                if persist_cfg is not None
                                else defaults["persist"]
                            )
                        )
                        final_broadcast = (
                            broadcast
                            if broadcast is not None
                            else (
                                broadcast_cfg
                                if broadcast_cfg is not None
                                else defaults["broadcast"]
                            )
                        )
                        return final_persist, final_broadcast
            except Exception:
                # Defensive: ignore any errors in instance-level lookup and continue
                pass

            # Next, try cached class-level Pattern configuration
            source_class = getattr(source, "__class__", None) or type(source)
            # Ensure source_class is a proper type for cache key
            if isinstance(source_class, type):
                cached = self._cached_behavior(source_class, category_for_lookup)
            else:
                cached = None
            if cached is not None:
                persist_cfg, broadcast_cfg = cached
                defaults = self.GLOBAL_DEFAULTS.get(
                    category_for_lookup, {"persist": True, "broadcast": False}
                )
                final_persist = (
                    persist
                    if persist is not None
                    else (
                        persist_cfg if persist_cfg is not None else defaults["persist"]
                    )
                )
                final_broadcast = (
                    broadcast
                    if broadcast is not None
                    else (
                        broadcast_cfg
                        if broadcast_cfg is not None
                        else defaults["broadcast"]
                    )
                )
                return final_persist, final_broadcast

        # 3. Fall back to global defaults
        # Ensure category is EventCategory type for lookup
        category = event_data.event_category
        if isinstance(category, str):
            category = EventCategory(category)
        defaults = self.GLOBAL_DEFAULTS.get(
            category, {"persist": True, "broadcast": False}
        )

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
        try:
            # Try to get the current event loop if one is running
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # No event loop running, use a new one
            # Use the default event loop for the current thread
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                # No default event loop, create and set one
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

        try:
            asyncio.run_coroutine_threadsafe(
                self.emit(event_data, persist, broadcast, source),
                loop,
            )
        except Exception as e:
            # Log error but don't fail the operation
            logger.warning(
                "Synchronous event emission failed",
                extra={
                    "error": str(e),
                    "event_type": event_data.event_type,
                    "event_category": event_data.event_category.value
                    if isinstance(event_data.event_category, EventCategory)
                    else event_data.event_category,
                    "entity_type": event_data.entity_type,
                    "entity_id": str(event_data.entity_id)
                    if event_data.entity_id
                    else None,
                },
                exc_info=True,
            )
            # Continue without emitting - this is fire-and-forget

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
        try:
            # Try to close if we're in an async context
            loop = asyncio.get_running_loop()
            task = loop.create_task(_event_system.close())
            task.add_done_callback(lambda _: None)  # Suppress warning
        except RuntimeError:
            # No event loop running, just reset without closing
            # The executor will be cleaned up by garbage collection
            pass
    _event_system = None
