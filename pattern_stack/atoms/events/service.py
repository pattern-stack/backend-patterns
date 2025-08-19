"""High-level service layer for event operations.

This module provides a convenient API for common event operations,
abstracting away the complexity of working directly with the EventStore.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from pattern_stack.atoms.events.base import EventStore
from pattern_stack.atoms.events.factory import get_event_store
from pattern_stack.atoms.events.models import SystemEvent
from pattern_stack.atoms.events.types import (
    EventCategory,
    EventData,
    EventFilters,
    EventStats,
)
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


@dataclass
class EventWrapper:
    """Wrapper for SystemEvent to provide clean API access.

    This wrapper provides a `metadata` property that works around
    SQLAlchemy's reservation of the 'metadata' attribute name.
    """

    _event: SystemEvent | Any  # Can be SystemEvent or MockSystemEvent

    def __getattr__(self, name: str) -> Any:
        """Delegate attribute access to the wrapped event."""
        # Special case for metadata
        if name == "metadata":
            # Try different ways to get metadata
            if hasattr(self._event, "metadata"):
                # MockSystemEvent has metadata property
                return self._event.metadata
            if hasattr(self._event, "event_metadata"):
                # Real SystemEvent has event_metadata field
                return self._event.event_metadata or {}
            if hasattr(self._event, "get_metadata"):
                # SystemEvent has get_metadata method
                return self._event.get_metadata()
            return {}

        # Delegate everything else to the wrapped event
        return getattr(self._event, name)

    def __repr__(self) -> str:
        """String representation."""
        return repr(self._event)


class EventService:
    """High-level service for event operations.

    This service provides convenient methods for common event patterns,
    including change tracking, state transitions, and business events.

    Attributes:
        store: The underlying EventStore backend
    """

    def __init__(self, store: EventStore | None = None):
        """Initialize the event service.

        Args:
            store: Optional EventStore instance. If not provided,
                  uses the default from factory.
        """
        self.store = store or get_event_store()

    # Change Event Methods

    async def track_change(
        self,
        entity_type: str,
        entity_id: UUID,
        field_name: str,
        old_value: Any,
        new_value: Any,
        user_id: UUID | None = None,
        metadata: dict[str, Any] | None = None,
        expires_in_days: int | None = None,
    ) -> EventWrapper:
        """Track a field-level change.

        Args:
            entity_type: Type of entity (e.g., 'User')
            entity_id: ID of the entity
            field_name: Name of the field that changed
            old_value: Previous value
            new_value: New value
            user_id: Optional user who made the change
            metadata: Optional additional context
            expires_in_days: Optional days until event expires

        Returns:
            The created event
        """
        expires_at = None
        if expires_in_days:
            from datetime import UTC

            expires_at = datetime.now(UTC) + timedelta(days=expires_in_days)

        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type=f"{entity_type.lower()}.{field_name}.changed",
            entity_type=entity_type,
            entity_id=entity_id,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value,
            user_id=user_id,
            metadata=metadata or {},
            expires_at=expires_at,
        )

        event = await self.store.emit(event_data)
        return EventWrapper(event)

    async def track_changes(
        self,
        entity_type: str,
        entity_id: UUID,
        changes: dict[str, tuple[Any, Any]],
        user_id: UUID | None = None,
        metadata: dict[str, Any] | None = None,
        expires_in_days: int | None = None,
    ) -> list[EventWrapper]:
        """Track multiple field changes at once.

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity
            changes: Dictionary of field_name -> (old_value, new_value)
            user_id: Optional user who made the changes
            metadata: Optional additional context
            expires_in_days: Optional days until events expire

        Returns:
            List of created events
        """
        expires_at = None
        if expires_in_days:
            from datetime import UTC

            expires_at = datetime.now(UTC) + timedelta(days=expires_in_days)

        events = []
        for field_name, (old_value, new_value) in changes.items():
            event_data = EventData(
                event_category=EventCategory.CHANGE,
                event_type=f"{entity_type.lower()}.{field_name}.changed",
                entity_type=entity_type,
                entity_id=entity_id,
                field_name=field_name,
                old_value=old_value,
                new_value=new_value,
                user_id=user_id,
                metadata=metadata or {},
                expires_at=expires_at,
            )
            events.append(event_data)

        raw_events = await self.store.emit_batch(events)
        return [EventWrapper(e) for e in raw_events]

    # State Event Methods

    async def track_state_transition(
        self,
        entity_type: str,
        entity_id: UUID,
        state_from: str | None,
        state_to: str,
        user_id: UUID | None = None,
        metadata: dict[str, Any] | None = None,
        expires_in_days: int | None = None,
    ) -> EventWrapper:
        """Track a state machine transition.

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity
            state_from: Previous state (None for initial state)
            state_to: New state
            user_id: Optional user who triggered the transition
            metadata: Optional additional context
            expires_in_days: Optional days until event expires

        Returns:
            The created event
        """
        expires_at = None
        if expires_in_days:
            from datetime import UTC

            expires_at = datetime.now(UTC) + timedelta(days=expires_in_days)

        event_data = EventData(
            event_category=EventCategory.STATE,
            event_type=f"{entity_type.lower()}.state.{state_to}",
            entity_type=entity_type,
            entity_id=entity_id,
            state_from=state_from,
            state_to=state_to,
            user_id=user_id,
            metadata=metadata or {},
            expires_at=expires_at,
        )

        event = await self.store.emit(event_data)
        return EventWrapper(event)

    # Business Event Methods

    async def track_business_event(
        self,
        event_type: str,
        entity_type: str,
        entity_id: UUID,
        user_id: UUID | None = None,
        metadata: dict[str, Any] | None = None,
        expires_in_days: int | None = None,
    ) -> EventWrapper:
        """Track a business domain event.

        Args:
            event_type: Type of business event (e.g., 'order.placed')
            entity_type: Type of entity
            entity_id: ID of the entity
            user_id: Optional user who triggered the event
            metadata: Optional event data
            expires_in_days: Optional days until event expires

        Returns:
            The created event
        """
        expires_at = None
        if expires_in_days:
            from datetime import UTC

            expires_at = datetime.now(UTC) + timedelta(days=expires_in_days)

        event_data = EventData(
            event_category=EventCategory.BUSINESS,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
            metadata=metadata or {},
            expires_at=expires_at,
        )

        event = await self.store.emit(event_data)
        return EventWrapper(event)

    # Query Methods

    async def get_entity_history(
        self,
        entity_type: str,
        entity_id: UUID,
        limit: int = 100,
        include_changes: bool = True,
        include_states: bool = True,
        include_business: bool = True,
    ) -> list[EventWrapper]:
        """Get complete history for an entity.

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity
            limit: Maximum number of events to return
            include_changes: Include change events
            include_states: Include state events
            include_business: Include business events

        Returns:
            List of events in reverse chronological order
        """
        # Build category filter
        categories = []
        if include_changes:
            categories.append(EventCategory.CHANGE.value)
        if include_states:
            categories.append(EventCategory.STATE.value)
        if include_business:
            categories.append(EventCategory.BUSINESS.value)

        if not categories:
            return []

        # Query for each category and combine
        all_events = []
        for category in categories:
            filters = EventFilters(
                event_category=category,
                entity_type=entity_type,
                entity_id=entity_id,
                limit=limit,
                order_desc=True,
            )
            events = await self.store.query(filters)
            all_events.extend(events)

        # Sort combined results by timestamp
        all_events.sort(key=lambda e: e.timestamp, reverse=True)  # type: ignore[arg-type, return-value]

        # Return up to limit events
        # Wrap events before returning
        return [EventWrapper(e) for e in all_events[:limit]]

    async def get_entity_changes(
        self,
        entity_type: str,
        entity_id: UUID,
        field_name: str | None = None,
        limit: int = 100,
    ) -> list[EventWrapper]:
        """Get change history for an entity.

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity
            field_name: Optional specific field to filter
            limit: Maximum number of events

        Returns:
            List of change events
        """
        filters = EventFilters(
            event_category=EventCategory.CHANGE,
            entity_type=entity_type,
            entity_id=entity_id,
            field_name=field_name,
            limit=limit,
            order_desc=True,
        )

        events = await self.store.query(filters)
        return [EventWrapper(e) for e in events]

    async def get_entity_state_history(
        self, entity_type: str, entity_id: UUID, limit: int = 100
    ) -> list[EventWrapper]:
        """Get state transition history for an entity.

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity
            limit: Maximum number of events

        Returns:
            List of state transition events
        """
        filters = EventFilters(
            event_category=EventCategory.STATE,
            entity_type=entity_type,
            entity_id=entity_id,
            limit=limit,
            order_desc=True,
        )

        events = await self.store.query(filters)
        return [EventWrapper(e) for e in events]

    async def get_user_activity(
        self,
        user_id: UUID,
        timestamp_from: datetime | None = None,
        timestamp_to: datetime | None = None,
        limit: int = 100,
    ) -> list[EventWrapper]:
        """Get activity history for a user.

        Args:
            user_id: ID of the user
            timestamp_from: Optional start time
            timestamp_to: Optional end time
            limit: Maximum number of events

        Returns:
            List of events triggered by the user
        """
        filters = EventFilters(
            user_id=user_id,
            timestamp_from=timestamp_from,
            timestamp_to=timestamp_to,
            limit=limit,
            order_desc=True,
        )

        events = await self.store.query(filters)
        return [EventWrapper(e) for e in events]

    async def get_recent_events(
        self,
        event_type: str | None = None,
        entity_type: str | None = None,
        hours: int = 24,
        limit: int = 100,
    ) -> list[EventWrapper]:
        """Get recent events within a time window.

        Args:
            event_type: Optional specific event type
            entity_type: Optional entity type filter
            hours: Number of hours to look back
            limit: Maximum number of events

        Returns:
            List of recent events
        """
        from datetime import UTC

        timestamp_from = datetime.now(UTC) - timedelta(hours=hours)

        filters = EventFilters(
            event_type=event_type,
            entity_type=entity_type,
            timestamp_from=timestamp_from,
            limit=limit,
            order_desc=True,
        )

        events = await self.store.query(filters)
        return [EventWrapper(e) for e in events]

    # Aggregation Methods

    async def get_statistics(
        self,
        entity_type: str | None = None,
        timestamp_from: datetime | None = None,
        timestamp_to: datetime | None = None,
    ) -> EventStats:
        """Get event statistics.

        Args:
            entity_type: Optional entity type filter
            timestamp_from: Optional start time
            timestamp_to: Optional end time

        Returns:
            Event statistics
        """
        filters = None
        if entity_type or timestamp_from or timestamp_to:
            filters = EventFilters(
                entity_type=entity_type,
                timestamp_from=timestamp_from,
                timestamp_to=timestamp_to,
            )

        return await self.store.get_stats(filters)

    async def count_events(
        self,
        event_category: EventCategory | str | None = None,
        entity_type: str | None = None,
        timestamp_from: datetime | None = None,
        timestamp_to: datetime | None = None,
    ) -> int:
        """Count events matching criteria.

        Args:
            event_category: Optional category filter
            entity_type: Optional entity type filter
            timestamp_from: Optional start time
            timestamp_to: Optional end time

        Returns:
            Number of matching events
        """
        filters = EventFilters(
            event_category=event_category,
            entity_type=entity_type,
            timestamp_from=timestamp_from,
            timestamp_to=timestamp_to,
        )

        return await self.store.count(filters)

    # Maintenance Methods

    async def cleanup_expired(self) -> int:
        """Cleanup expired events.

        Returns:
            Number of events cleaned up
        """
        count = await self.store.cleanup()

        if count > 0:
            logger.info(f"Cleaned up {count} expired events")

        return count

    async def delete_entity_events(self, entity_type: str, entity_id: UUID) -> int:
        """Delete all events for an entity (GDPR compliance).

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity

        Returns:
            Number of events deleted
        """
        count = await self.store.delete_by_entity(entity_type, entity_id)

        if count > 0:
            logger.info(f"Deleted {count} events for {entity_type}:{entity_id}")

        return count

    async def health_check(self) -> dict[str, Any]:
        """Check event service health.

        Returns:
            Health status information
        """
        return await self.store.health_check()


# Global service instance for convenience
_event_service: EventService | None = None


def get_event_service() -> EventService:
    """Get the global event service instance.

    Returns:
        The EventService instance
    """
    global _event_service

    if _event_service is None:
        _event_service = EventService()

    return _event_service


def reset_event_service() -> None:
    """Reset the global event service instance."""
    global _event_service
    _event_service = None
