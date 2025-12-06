"""In-memory backend for event storage, primarily for testing.

This module provides a thread-safe, in-memory implementation of the
EventStore interface, suitable for unit tests and development.
"""

import asyncio
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pattern_stack.atoms.shared.events import EventBus
from uuid import UUID, uuid4

from pattern_stack.atoms.shared.events.bus import Event
from pattern_stack.atoms.shared.events.models import SystemEvent
from pattern_stack.atoms.shared.events.store import EventStore
from pattern_stack.atoms.shared.events.types import (
    EventCategory,
    EventData,
    EventFilters,
    EventStats,
)
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class _BusEvent(Event):
    """Internal event for EventBus propagation from MemoryEventStore."""

    _event_type: str = ""
    event_data: dict[str, Any] = field(default_factory=dict)

    @property
    def event_type(self) -> str:  # pragma: no cover - simple property
        return self._event_type


class MemoryEventStore(EventStore):
    """In-memory event storage backend for testing.

    This backend stores events in memory with thread-safe operations,
    making it ideal for unit tests and development environments.

    Features:
    - Thread-safe operations
    - Fast performance for tests
    - No external dependencies
    - Automatic TTL/expiration handling

    Attributes:
        events: Dictionary storing events by ID
        _lock: Thread lock for safe concurrent access
        max_events: Maximum number of events to store (for memory limits)
    """

    def __init__(
        self,
        max_events: int = 10000,
        publish_to_bus: bool = True,
        max_publish_concurrency: int | None = None,
    ):
        """Initialize the memory event store.

        Args:
            max_events: Maximum number of events to keep in memory
            publish_to_bus: Whether to publish events to EventBus

        Raises:
            RuntimeError: If publish_to_bus is True but EventBus is not available
        """
        self.events: dict[UUID, SystemEvent] = {}
        self._lock = threading.Lock()
        self.max_events = max_events
        self._event_counter = 0
        self.publish_to_bus = publish_to_bus
        self._event_bus: EventBus | None = None
        self._pending_tasks: set[asyncio.Task[Any]] = set()
        self._max_publish_concurrency = (
            max_publish_concurrency
            if max_publish_concurrency and max_publish_concurrency > 0
            else None
        )
        self._publish_semaphore: asyncio.Semaphore | None = None

        # Get EventBus if publishing is enabled
        if publish_to_bus:
            try:
                from pattern_stack.atoms.shared.events import get_event_bus

                self._event_bus = get_event_bus()
                if self._event_bus is None:
                    raise RuntimeError(
                        "EventBus is not available but publish_to_bus is True. "
                        "Either set publish_to_bus=False or ensure EventBus is properly configured."
                    )
            except ImportError as e:
                raise RuntimeError(
                    f"Failed to import EventBus: {e}. "
                    "Either set publish_to_bus=False or ensure EventBus module is available."
                ) from e

    def _create_system_event(self, event_data: EventData) -> SystemEvent:
        """Convert EventData to SystemEvent model.

        Args:
            event_data: Input event data

        Returns:
            SystemEvent instance
        """
        # Create a mock SystemEvent since we can't use SQLAlchemy models directly
        event_dict = event_data.to_dict()

        # Generate ID if not present
        event_id = uuid4()

        # Create a simple object to mimic SystemEvent
        class MockSystemEvent:
            def __init__(self, **kwargs: Any) -> None:
                self.id = event_id
                # Initialize required attributes
                self.event_category: str = ""
                self.event_type: str = ""
                self.entity_type: str = ""
                self.entity_id: UUID | None = None
                self.timestamp: datetime = datetime.now(UTC)
                self.expires_at: datetime | None = None
                self.user_id: UUID | None = None
                self.event_metadata: dict[str, Any] = {}

                for key, value in kwargs.items():
                    # Map metadata to event_metadata for internal storage
                    if key == "metadata":
                        self.event_metadata = value
                    else:
                        setattr(self, key, value)

                # Ensure timestamp
                if not hasattr(self, "timestamp") or self.timestamp is None:
                    self.timestamp = datetime.now(UTC)

            @property
            def metadata(self) -> dict[str, Any]:
                """Property to access event_metadata as metadata for compatibility."""
                return getattr(self, "event_metadata", {})

            def to_dict(self) -> dict[str, Any]:
                return {
                    "id": str(self.id) if self.id else None,
                    "event_category": self.event_category,
                    "event_type": self.event_type,
                    "entity_type": self.entity_type,
                    "entity_id": str(self.entity_id) if self.entity_id else None,
                    "field_name": getattr(self, "field_name", None),
                    "old_value": getattr(self, "old_value", None),
                    "new_value": getattr(self, "new_value", None),
                    "state_from": getattr(self, "state_from", None),
                    "state_to": getattr(self, "state_to", None),
                    "user_id": str(self.user_id)
                    if hasattr(self, "user_id") and self.user_id
                    else None,
                    "metadata": getattr(self, "event_metadata", {}),
                    "timestamp": self.timestamp.isoformat() if self.timestamp else None,
                    "expires_at": self.expires_at.isoformat()
                    if hasattr(self, "expires_at") and self.expires_at
                    else None,
                }

            def __repr__(self) -> str:
                return (
                    f"<SystemEvent("
                    f"id={self.id}, "
                    f"type={self.event_type}, "
                    f"entity={self.entity_type}:{self.entity_id}"
                    f")>"
                )

        return MockSystemEvent(**event_dict)  # type: ignore[return-value]

    def _build_bus_event(self, system_event: SystemEvent) -> _BusEvent:
        """Build internal bus event from stored SystemEvent."""
        return _BusEvent(
            _event_type=str(system_event.event_type),
            event_data={
                "id": str(system_event.id),
                "category": system_event.event_category,
                "entity_type": system_event.entity_type,
                "entity_id": str(system_event.entity_id)
                if system_event.entity_id
                else None,
                "timestamp": system_event.timestamp.isoformat()
                if system_event.timestamp
                else None,
                "metadata": getattr(system_event, "event_metadata", {}),
                "state_from": getattr(system_event, "state_from", None),
                "state_to": getattr(system_event, "state_to", None),
            },
        )

    def _schedule_publish(self, bus_event: _BusEvent) -> None:
        """Schedule publish on the event bus and track the task.

        Any exceptions are logged and do not affect storage.
        """
        bus = self._event_bus
        if not bus:
            return

        async def _runner() -> Any:
            if self._max_publish_concurrency:
                if self._publish_semaphore is None:
                    # lazy create to bind to current loop
                    self._publish_semaphore = asyncio.Semaphore(
                        self._max_publish_concurrency
                    )
                async with self._publish_semaphore:
                    return await bus.publish(bus_event)
            return await bus.publish(bus_event)

        task = asyncio.create_task(_runner())
        self._pending_tasks.add(task)

        def _on_done(t: asyncio.Task[Any]) -> None:
            self._pending_tasks.discard(t)
            try:
                _ = t.result()
            except Exception as exc:
                logger.warning(
                    f"Background publish task failed for {bus_event.event_type}: {exc}",
                    exc_info=True,
                )

        task.add_done_callback(_on_done)

    async def shutdown(self) -> None:
        """Cancel any pending publish tasks (for graceful shutdown)."""
        if not self._pending_tasks:
            return
        tasks = list(self._pending_tasks)
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._pending_tasks.clear()

    def set_publish_to_bus(self, enabled: bool) -> None:
        """Enable/disable publishing to the EventBus at runtime.

        When disabling, the event bus reference is cleared.
        """
        self.publish_to_bus = enabled
        if not enabled:
            self._event_bus = None

    async def emit(self, event: EventData) -> SystemEvent:
        """Store an event in memory.

        Args:
            event: Event data to store

        Returns:
            The stored SystemEvent
        """
        with self._lock:
            # Check if we need to cleanup old events
            if len(self.events) >= self.max_events:
                await self._cleanup_oldest()

            # Create system event
            system_event = self._create_system_event(event)

            # Store the event
            self.events[system_event.id] = system_event  # type: ignore[index]
            self._event_counter += 1

            logger.debug(
                f"Emitted event to memory: {system_event.event_type} for "
                f"{system_event.entity_type}:{system_event.entity_id}"
            )

            # Publish to EventBus if enabled
            if self._event_bus and self.publish_to_bus:
                try:
                    bus_event = self._build_bus_event(system_event)
                    self._schedule_publish(bus_event)
                    logger.debug(
                        f"Published event {system_event.event_type} to EventBus"
                    )
                except Exception as e:
                    # Log the error but don't fail the event emission
                    logger.warning(
                        f"Failed to publish event {system_event.event_type} to EventBus: {e}",
                        exc_info=True,
                    )

            return system_event

    async def emit_batch(self, events: list[EventData]) -> list[SystemEvent]:
        """Store multiple events in memory.

        Args:
            events: List of events to store

        Returns:
            List of stored SystemEvents
        """
        with self._lock:
            stored_events = []

            for event in events:
                # Check if we need to cleanup
                if len(self.events) >= self.max_events:
                    await self._cleanup_oldest()

                system_event = self._create_system_event(event)
                self.events[system_event.id] = system_event  # type: ignore[index]
                stored_events.append(system_event)
                self._event_counter += 1

            logger.debug(f"Emitted batch of {len(stored_events)} events to memory")

            # Publish all events to EventBus if enabled
            if self._event_bus and self.publish_to_bus:
                try:
                    for system_event in stored_events:
                        try:
                            bus_event = self._build_bus_event(system_event)
                            self._schedule_publish(bus_event)
                        except (
                            Exception
                        ) as e:  # pragma: no cover - individual item failure logging
                            logger.warning(
                                f"Failed to publish event {system_event.event_type} to EventBus: {e}"
                            )

                    logger.debug(
                        f"Published batch of {len(stored_events)} events to EventBus"
                    )
                except Exception as e:
                    logger.warning(
                        f"Failed to publish batch of events to EventBus: {e}",
                        exc_info=True,
                    )

            return stored_events

    async def query(self, filters: EventFilters) -> list[SystemEvent]:
        """Query events with filtering.

        Args:
            filters: Filters to apply

        Returns:
            List of matching events
        """
        with self._lock:
            results = []

            for event in self.events.values():
                # Apply filters
                if filters.event_category:
                    category_value = (
                        filters.event_category.value
                        if isinstance(filters.event_category, EventCategory)
                        else filters.event_category
                    )
                    if event.event_category != category_value:
                        continue

                if filters.event_type and event.event_type != filters.event_type:
                    continue

                if filters.event_types and event.event_type not in filters.event_types:
                    continue

                if filters.entity_type and event.entity_type != filters.entity_type:
                    continue

                if filters.entity_id and event.entity_id != filters.entity_id:
                    continue

                if (
                    filters.user_id
                    and getattr(event, "user_id", None) != filters.user_id
                ):
                    continue

                if (
                    filters.field_name
                    and getattr(event, "field_name", None) != filters.field_name
                ):
                    continue

                if (
                    filters.state_from
                    and getattr(event, "state_from", None) != filters.state_from
                ):
                    continue

                if (
                    filters.state_to
                    and getattr(event, "state_to", None) != filters.state_to
                ):
                    continue

                if filters.timestamp_from and event.timestamp < filters.timestamp_from:
                    continue

                if filters.timestamp_to and event.timestamp > filters.timestamp_to:
                    continue

                if filters.has_metadata_key:
                    metadata = getattr(event, "event_metadata", {})
                    if filters.has_metadata_key not in metadata:
                        continue

                results.append(event)

            # Sort results (type ignore needed for Python 3.11 compatibility)
            if filters.order_by == "timestamp":
                results.sort(key=lambda e: e.timestamp, reverse=filters.order_desc)  # type: ignore
            elif filters.order_by == "event_type":
                results.sort(key=lambda e: e.event_type, reverse=filters.order_desc)  # type: ignore
            elif filters.order_by == "entity_type":
                results.sort(key=lambda e: e.entity_type, reverse=filters.order_desc)  # type: ignore

            # Apply pagination
            start = filters.offset
            end = start + filters.limit

            return results[start:end]

    async def get_by_id(self, event_id: UUID) -> SystemEvent | None:
        """Get a specific event by ID.

        Args:
            event_id: ID of the event

        Returns:
            The event if found
        """
        with self._lock:
            return self.events.get(event_id)

    async def get_by_ids(self, event_ids: list[UUID]) -> list[SystemEvent]:
        """Get multiple events by their IDs.

        Args:
            event_ids: List of event IDs

        Returns:
            List of found events
        """
        with self._lock:
            results = []
            for event_id in event_ids:
                if event_id in self.events:
                    results.append(self.events[event_id])
            return results

    async def count(self, filters: EventFilters | None = None) -> int:
        """Count events matching filters.

        Args:
            filters: Optional filters

        Returns:
            Number of matching events
        """
        if filters is None:
            return len(self.events)

        # Use query to get matching events then count
        matching = await self.query(filters)
        return len(matching)

    async def get_stats(self, filters: EventFilters | None = None) -> EventStats:
        """Get statistics about stored events.

        Args:
            filters: Optional filters

        Returns:
            Event statistics
        """
        with self._lock:
            # Get events to analyze
            if filters:
                events = await self.query(filters)
            else:
                events = list(self.events.values())

            if not events:
                return EventStats()

            # Calculate statistics
            counts_by_category: defaultdict[str, int] = defaultdict(int)
            counts_by_type: defaultdict[str, int] = defaultdict(int)
            oldest: datetime | None = None
            newest: datetime | None = None

            for event in events:
                counts_by_category[event.event_category] += 1  # type: ignore[index]
                counts_by_type[event.event_type] += 1  # type: ignore[index]

                if oldest is None or event.timestamp < oldest:
                    oldest = event.timestamp  # type: ignore[assignment]

                if newest is None or event.timestamp > newest:
                    newest = event.timestamp  # type: ignore[assignment]

            # Get top 10 event types
            top_types = dict(
                sorted(counts_by_type.items(), key=lambda x: x[1], reverse=True)[:10]
            )

            # Estimate storage size (rough approximation)
            storage_size = len(events) * 1024  # Assume ~1KB per event

            return EventStats(
                total_count=len(events),
                counts_by_category=dict(counts_by_category),
                counts_by_type=top_types,
                oldest_event=oldest,
                newest_event=newest,
                storage_size_bytes=storage_size,
            )

    async def cleanup(self, before: datetime | None = None) -> int:
        """Remove expired events.

        Args:
            before: Remove events with expires_at before this time

        Returns:
            Number of events removed
        """
        if before is None:
            before = datetime.now(UTC)

        with self._lock:
            to_remove = []

            for event_id, event in self.events.items():
                expires_at = getattr(event, "expires_at", None)
                if expires_at and expires_at < before:
                    to_remove.append(event_id)

            for event_id in to_remove:
                del self.events[event_id]

            if to_remove:
                logger.info(f"Cleaned up {len(to_remove)} expired events from memory")

            return len(to_remove)

    async def delete_by_entity(self, entity_type: str, entity_id: UUID) -> int:
        """Delete all events for a specific entity.

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity

        Returns:
            Number of events deleted
        """
        with self._lock:
            to_remove = []

            for event_id, event in self.events.items():
                if event.entity_type == entity_type and event.entity_id == entity_id:
                    to_remove.append(event_id)

            for event_id in to_remove:
                del self.events[event_id]

            if to_remove:
                logger.info(
                    f"Deleted {len(to_remove)} events for "
                    f"{entity_type}:{entity_id} from memory"
                )

            return len(to_remove)

    async def clear(self) -> None:
        """Clear all events from memory."""
        with self._lock:
            self.events.clear()
            self._event_counter = 0
            logger.warning("Cleared ALL events from memory")

    async def health_check(self) -> dict[str, Any]:
        """Check memory store health.

        Returns:
            Health status dictionary
        """
        with self._lock:
            return {
                "status": "healthy",
                "backend": "memory",
                "event_count": len(self.events),
                "max_events": self.max_events,
                "total_emitted": self._event_counter,
                "memory_usage_estimate": len(self.events) * 1024,  # Rough estimate
            }

    async def _cleanup_oldest(self) -> None:
        """Remove oldest events when at capacity.

        Removes 10% of oldest events to make room.
        """
        # Sort events by timestamp (type ignore needed for Python 3.11 compatibility)
        sorted_events = sorted(self.events.items(), key=lambda x: x[1].timestamp)  # type: ignore

        # Remove oldest 10%
        to_remove = max(1, len(sorted_events) // 10)

        for event_id, _ in sorted_events[:to_remove]:
            del self.events[event_id]

        logger.debug(f"Auto-cleaned {to_remove} oldest events from memory")
