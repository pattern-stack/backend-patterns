"""Database backend for event storage using SQLAlchemy.

This module provides the primary production backend for event storage,
using the application's main database with full transaction support.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, delete, func, select
from sqlalchemy.exc import (
    DBAPIError,
    IntegrityError,
    OperationalError,
    SQLAlchemyError,
)
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.shared.events.bus import get_event_bus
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


class DatabaseEventStore(EventStore):
    """SQLAlchemy-based event storage backend.

    This is the primary backend for production use, storing events
    in the application's main database with full ACID compliance.

    Features:
    - Transaction support
    - Efficient batch operations
    - Index-optimized queries
    - Integration with EventBus for real-time notifications

    Attributes:
        session_factory: Async session factory for database connections
        publish_to_bus: Whether to publish events to the EventBus
    """

    def __init__(
        self, session_factory: Callable[[], AsyncSession], publish_to_bus: bool = True
    ):
        """Initialize the database event store.

        Args:
            session_factory: Factory function that returns AsyncSession
            publish_to_bus: Whether to publish events to EventBus
        """
        self.session_factory = session_factory
        self.publish_to_bus = publish_to_bus
        self._event_bus = get_event_bus() if publish_to_bus else None

    async def emit(self, event: EventData) -> SystemEvent:
        """Store an event in the database.

        Args:
            event: Event data to store

        Returns:
            The stored SystemEvent with generated ID

        Raises:
            RuntimeError: If database connection or operation fails
        """
        try:
            async with self.session_factory() as session:
                # Convert EventData to SystemEvent model
                db_event = SystemEvent(**event.to_dict())

                session.add(db_event)
                await session.commit()
                await session.refresh(db_event)

                # Publish to EventBus for real-time subscribers
                if self._event_bus and self.publish_to_bus:
                    try:
                        # Create a simple event for the bus
                        from dataclasses import dataclass, field

                        from pattern_stack.atoms.shared.events import Event

                        @dataclass(frozen=True)
                        class EventEmitted(Event):
                            event_data: dict[str, Any] = field(default_factory=dict)

                            @property
                            def event_type(self) -> str:
                                # Publish with the domain event type directly for consistency
                                # with MemoryEventStore (e.g., "rental.state_changed").
                                return str(self.event_data.get("event_type", "unknown"))

                        bus_event = EventEmitted(event_data=db_event.to_dict())
                        await self._event_bus.publish(bus_event)
                    except Exception as e:
                        # Log but don't fail the emission
                        logger.warning(f"Failed to publish event to bus: {e}")

                logger.info(
                    f"Event persisted: {db_event.event_type}",
                    extra={
                        "event_id": str(db_event.id),
                        "event_type": db_event.event_type,
                        "entity_type": db_event.entity_type,
                        "entity_id": str(db_event.entity_id)
                        if db_event.entity_id
                        else None,
                    },
                )

                return db_event

        except OperationalError as e:
            error_msg = (
                f"Database connection error while emitting event '{event.event_type}': {e}. "
                f"Troubleshooting: Check DATABASE_URL setting, verify database is running, "
                f"and ensure network connectivity."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except IntegrityError as e:
            error_msg = (
                f"Database constraint violation while emitting event '{event.event_type}': {e}. "
                f"Troubleshooting: Check for duplicate event IDs, foreign key violations, "
                f"or missing referenced entities."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except DBAPIError as e:
            error_msg = (
                f"Database API error while emitting event '{event.event_type}': {e}. "
                f"Troubleshooting: Check event data types, ensure schema matches models, "
                f"and verify database permissions."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except SQLAlchemyError as e:
            error_msg = (
                f"Database error while emitting event '{event.event_type}': {e}. "
                f"Troubleshooting: Check database logs, verify session configuration, "
                f"and ensure transaction support is enabled."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except Exception as e:
            error_msg = (
                f"Unexpected error while emitting event '{event.event_type}': {e}. "
                f"Troubleshooting: Check application logs for stack trace, "
                f"verify event data is valid, and ensure all dependencies are available."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

    async def emit_batch(self, events: list[EventData]) -> list[SystemEvent]:
        """Store multiple events in a batch.

        Args:
            events: List of events to store

        Returns:
            List of stored SystemEvents

        Raises:
            RuntimeError: If database connection or batch operation fails
        """
        if not events:
            return []

        try:
            async with self.session_factory() as session:
                db_events = []

                for event in events:
                    db_event = SystemEvent(**event.to_dict())
                    session.add(db_event)
                    db_events.append(db_event)

                await session.commit()

                # Refresh all events to get generated IDs
                for db_event in db_events:
                    await session.refresh(db_event)

                # Publish all to EventBus
                if self._event_bus and self.publish_to_bus:
                    for db_event in db_events:
                        try:
                            from dataclasses import dataclass, field

                            from pattern_stack.atoms.shared.events import Event

                            @dataclass(frozen=True)
                            class EventEmitted(Event):
                                event_data: dict[str, Any] = field(default_factory=dict)

                                @property
                                def event_type(self) -> str:
                                    return str(
                                        self.event_data.get("event_type", "unknown")
                                    )

                            bus_event = EventEmitted(event_data=db_event.to_dict())
                            await self._event_bus.publish(bus_event)
                        except Exception as e:
                            logger.warning(f"Failed to publish batch event to bus: {e}")

                logger.info(
                    f"Batch of {len(db_events)} events persisted successfully",
                    extra={"event_count": len(db_events)},
                )

                return db_events

        except OperationalError as e:
            error_msg = (
                f"Database connection error while emitting batch of {len(events)} events: {e}. "
                f"Troubleshooting: Check DATABASE_URL setting, verify database is running, "
                f"and ensure network connectivity. Consider reducing batch size if timeouts occur."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except IntegrityError as e:
            error_msg = (
                f"Database constraint violation while emitting batch of {len(events)} events: {e}. "
                f"Troubleshooting: Check for duplicate event IDs in batch, foreign key violations, "
                f"or missing referenced entities. Review event data before retry."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except DBAPIError as e:
            error_msg = (
                f"Database API error while emitting batch of {len(events)} events: {e}. "
                f"Troubleshooting: Check event data types in batch, ensure schema matches models, "
                f"verify database permissions, and consider reducing batch size."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except SQLAlchemyError as e:
            error_msg = (
                f"Database error while emitting batch of {len(events)} events: {e}. "
                f"Troubleshooting: Check database logs, verify session configuration, "
                f"ensure transaction support is enabled, and consider processing events individually."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

        except Exception as e:
            error_msg = (
                f"Unexpected error while emitting batch of {len(events)} events: {e}. "
                f"Troubleshooting: Check application logs for stack trace, "
                f"verify all event data is valid, and ensure all dependencies are available."
            )
            logger.error(error_msg, exc_info=True)
            raise RuntimeError(error_msg) from e

    async def query(self, filters: EventFilters) -> list[SystemEvent]:
        """Query events with filtering.

        Args:
            filters: Filters to apply

        Returns:
            List of matching events
        """
        async with self.session_factory() as session:
            query = select(SystemEvent)

            # Apply filters
            conditions = []

            if filters.event_category:
                category_value = (
                    filters.event_category.value
                    if isinstance(filters.event_category, EventCategory)
                    else filters.event_category
                )
                conditions.append(SystemEvent.event_category == category_value)

            if filters.event_type:
                conditions.append(SystemEvent.event_type == filters.event_type)

            if filters.event_types:
                conditions.append(SystemEvent.event_type.in_(filters.event_types))

            if filters.entity_type:
                conditions.append(SystemEvent.entity_type == filters.entity_type)

            if filters.entity_id:
                conditions.append(SystemEvent.entity_id == filters.entity_id)

            if filters.user_id:
                conditions.append(SystemEvent.user_id == filters.user_id)

            if filters.field_name:
                conditions.append(SystemEvent.field_name == filters.field_name)

            if filters.state_from:
                conditions.append(SystemEvent.state_from == filters.state_from)

            if filters.state_to:
                conditions.append(SystemEvent.state_to == filters.state_to)

            if filters.timestamp_from:
                conditions.append(SystemEvent.timestamp >= filters.timestamp_from)

            if filters.timestamp_to:
                conditions.append(SystemEvent.timestamp <= filters.timestamp_to)

            if filters.has_metadata_key:
                # PostgreSQL JSONB containment operator
                conditions.append(
                    SystemEvent.event_metadata.op("?")(filters.has_metadata_key)
                )

            if conditions:
                query = query.where(and_(*conditions))

            # Apply ordering
            order_column: Any = SystemEvent.timestamp  # Default
            if filters.order_by == "timestamp":
                order_column = SystemEvent.timestamp
            elif filters.order_by == "event_type":
                order_column = SystemEvent.event_type
            elif filters.order_by == "entity_type":
                order_column = SystemEvent.entity_type

            if filters.order_desc:
                query = query.order_by(order_column.desc())
            else:
                query = query.order_by(order_column)

            # Apply pagination
            query = query.limit(filters.limit).offset(filters.offset)

            result = await session.execute(query)
            return list(result.scalars().all())

    async def get_by_id(self, event_id: UUID) -> SystemEvent | None:
        """Get a specific event by ID.

        Args:
            event_id: ID of the event

        Returns:
            The event if found
        """
        async with self.session_factory() as session:
            result = await session.execute(
                select(SystemEvent).where(SystemEvent.id == event_id)
            )
            return result.scalar_one_or_none()

    async def get_by_ids(self, event_ids: list[UUID]) -> list[SystemEvent]:
        """Get multiple events by their IDs.

        Args:
            event_ids: List of event IDs

        Returns:
            List of found events
        """
        if not event_ids:
            return []

        async with self.session_factory() as session:
            result = await session.execute(
                select(SystemEvent).where(SystemEvent.id.in_(event_ids))
            )
            return list(result.scalars().all())

    async def count(self, filters: EventFilters | None = None) -> int:
        """Count events matching filters.

        Args:
            filters: Optional filters

        Returns:
            Number of matching events
        """
        async with self.session_factory() as session:
            query = select(func.count(SystemEvent.id))

            if filters:
                conditions = []

                if filters.event_category:
                    category_value = (
                        filters.event_category.value
                        if isinstance(filters.event_category, EventCategory)
                        else filters.event_category
                    )
                    conditions.append(SystemEvent.event_category == category_value)

                if filters.event_type:
                    conditions.append(SystemEvent.event_type == filters.event_type)

                if filters.entity_type:
                    conditions.append(SystemEvent.entity_type == filters.entity_type)

                if filters.entity_id:
                    conditions.append(SystemEvent.entity_id == filters.entity_id)

                if filters.user_id:
                    conditions.append(SystemEvent.user_id == filters.user_id)

                if filters.timestamp_from:
                    conditions.append(SystemEvent.timestamp >= filters.timestamp_from)

                if filters.timestamp_to:
                    conditions.append(SystemEvent.timestamp <= filters.timestamp_to)

                if conditions:
                    query = query.where(and_(*conditions))

            result = await session.execute(query)
            return result.scalar_one()

    async def get_stats(self, filters: EventFilters | None = None) -> EventStats:
        """Get statistics about stored events.

        Args:
            filters: Optional filters

        Returns:
            Event statistics
        """
        async with self.session_factory() as session:
            # Base query for filtering
            base_conditions = []

            if filters:
                if filters.event_category:
                    category_value = (
                        filters.event_category.value
                        if isinstance(filters.event_category, EventCategory)
                        else filters.event_category
                    )
                    base_conditions.append(SystemEvent.event_category == category_value)

                if filters.entity_type:
                    base_conditions.append(
                        SystemEvent.entity_type == filters.entity_type
                    )

                if filters.entity_id:
                    base_conditions.append(SystemEvent.entity_id == filters.entity_id)

                if filters.timestamp_from:
                    base_conditions.append(
                        SystemEvent.timestamp >= filters.timestamp_from
                    )

                if filters.timestamp_to:
                    base_conditions.append(
                        SystemEvent.timestamp <= filters.timestamp_to
                    )

            # Get total count
            count_query = select(func.count(SystemEvent.id))
            if base_conditions:
                count_query = count_query.where(and_(*base_conditions))

            total_result = await session.execute(count_query)
            total_count = total_result.scalar_one()

            # Get counts by category
            category_query = select(
                SystemEvent.event_category, func.count(SystemEvent.id)
            ).group_by(SystemEvent.event_category)
            if base_conditions:
                category_query = category_query.where(and_(*base_conditions))

            category_result = await session.execute(category_query)
            counts_by_category: dict[str, int] = dict(category_result.all())  # type: ignore[arg-type]

            # Get counts by type (top 10)
            type_query = (
                select(SystemEvent.event_type, func.count(SystemEvent.id))
                .group_by(SystemEvent.event_type)
                .order_by(func.count(SystemEvent.id).desc())
                .limit(10)
            )
            if base_conditions:
                type_query = type_query.where(and_(*base_conditions))

            type_result = await session.execute(type_query)
            counts_by_type: dict[str, int] = dict(type_result.all())  # type: ignore[arg-type]

            # Get time range
            time_query = select(
                func.min(SystemEvent.timestamp), func.max(SystemEvent.timestamp)
            )
            if base_conditions:
                time_query = time_query.where(and_(*base_conditions))

            time_result = await session.execute(time_query)
            oldest, newest = time_result.one()

            return EventStats(
                total_count=total_count,
                counts_by_category=counts_by_category,
                counts_by_type=counts_by_type,
                oldest_event=oldest,
                newest_event=newest,
                storage_size_bytes=None,  # Would require DB-specific query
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

        async with self.session_factory() as session:
            # Delete events that have expired
            result = await session.execute(
                delete(SystemEvent).where(
                    and_(
                        SystemEvent.expires_at.is_not(None),
                        SystemEvent.expires_at < before,
                    )
                )
            )

            await session.commit()

            deleted_count = result.rowcount

            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} expired events")

            return deleted_count

    async def delete_by_entity(self, entity_type: str, entity_id: UUID) -> int:
        """Delete all events for a specific entity.

        Args:
            entity_type: Type of entity
            entity_id: ID of the entity

        Returns:
            Number of events deleted
        """
        async with self.session_factory() as session:
            result = await session.execute(
                delete(SystemEvent).where(
                    and_(
                        SystemEvent.entity_type == entity_type,
                        SystemEvent.entity_id == entity_id,
                    )
                )
            )

            await session.commit()

            deleted_count = result.rowcount

            if deleted_count > 0:
                logger.info(
                    f"Deleted {deleted_count} events for {entity_type}:{entity_id}"
                )

            return deleted_count

    async def clear(self) -> None:
        """Clear all events from the database.

        WARNING: This removes ALL events!
        """
        async with self.session_factory() as session:
            await session.execute(delete(SystemEvent))
            await session.commit()

            logger.warning("Cleared ALL events from database")

    async def health_check(self) -> dict[str, Any]:
        """Check database connection health.

        Returns:
            Health status dictionary
        """
        try:
            async with self.session_factory() as session:
                # Try a simple query
                result = await session.execute(select(func.count(SystemEvent.id)))
                count = result.scalar_one()

                return {
                    "status": "healthy",
                    "backend": "database",
                    "event_count": count,
                    "connected": True,
                }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy",
                "backend": "database",
                "error": str(e),
                "connected": False,
            }
