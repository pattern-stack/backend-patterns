"""Abstract base class for event storage backends.

This module defines the EventStore protocol that all event storage
backends must implement, following the Infrastructure Subsystems Pattern.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any
from uuid import UUID

from pattern_stack.atoms.events.models import SystemEvent
from pattern_stack.atoms.events.types import EventData, EventFilters, EventStats


class EventStore(ABC):
    """Abstract base class for event storage backends.
    
    All event storage implementations must inherit from this class
    and implement all abstract methods. This ensures consistent
    behavior across different backends (database, memory, Redis, etc.).
    
    The EventStore provides:
    - Event emission (storage)
    - Event querying with filters
    - Event retrieval by ID
    - Event cleanup for retention
    - Event counting and statistics
    """

    @abstractmethod
    async def emit(self, event: EventData) -> SystemEvent:
        """Store an event.
        
        Args:
            event: Event data to store
            
        Returns:
            The stored SystemEvent with generated ID
            
        Raises:
            Exception: If event storage fails
        """

    @abstractmethod
    async def emit_batch(self, events: list[EventData]) -> list[SystemEvent]:
        """Store multiple events in a batch.
        
        This method should be optimized for bulk operations when possible.
        
        Args:
            events: List of events to store
            
        Returns:
            List of stored SystemEvents with generated IDs
            
        Raises:
            Exception: If any event storage fails
        """

    @abstractmethod
    async def query(self, filters: EventFilters) -> list[SystemEvent]:
        """Query events with filtering.
        
        Args:
            filters: Filters to apply to the query
            
        Returns:
            List of events matching the filters
            
        Raises:
            ValueError: If filters are invalid
        """

    @abstractmethod
    async def get_by_id(self, event_id: UUID) -> SystemEvent | None:
        """Get a specific event by ID.
        
        Args:
            event_id: ID of the event to retrieve
            
        Returns:
            The event if found, None otherwise
        """

    @abstractmethod
    async def get_by_ids(self, event_ids: list[UUID]) -> list[SystemEvent]:
        """Get multiple events by their IDs.
        
        Args:
            event_ids: List of event IDs to retrieve
            
        Returns:
            List of found events (may be shorter than input if some not found)
        """

    @abstractmethod
    async def count(self, filters: EventFilters | None = None) -> int:
        """Count events matching filters.
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            Number of events matching the filters
        """

    @abstractmethod
    async def get_stats(self, filters: EventFilters | None = None) -> EventStats:
        """Get statistics about stored events.
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            Statistics about the events
        """

    @abstractmethod
    async def cleanup(self, before: datetime | None = None) -> int:
        """Remove expired events per retention policy.
        
        This method removes events that have passed their expiration time
        or are older than the specified cutoff.
        
        Args:
            before: Remove events with expires_at before this time.
                   If None, uses current time.
            
        Returns:
            Number of events removed
        """

    @abstractmethod
    async def delete_by_entity(
        self,
        entity_type: str,
        entity_id: UUID
    ) -> int:
        """Delete all events for a specific entity.
        
        This is useful for GDPR compliance or entity cleanup.
        
        Args:
            entity_type: Type of entity
            entity_id: ID of the entity
            
        Returns:
            Number of events deleted
        """

    @abstractmethod
    async def clear(self) -> None:
        """Clear all events from storage.
        
        WARNING: This removes ALL events and should only be used
        in testing or with extreme caution in production.
        """

    @abstractmethod
    async def health_check(self) -> dict[str, Any]:
        """Check the health of the event store.
        
        Returns:
            Dictionary with health status information
        """

    # Optional hook methods that backends can override

    async def initialize(self) -> None:
        """Initialize the event store.
        
        Called when the store is first created. Backends can override
        this to perform setup tasks like creating tables or connections.
        """

    async def close(self) -> None:
        """Close the event store and cleanup resources.
        
        Backends should override this to close connections, flush buffers, etc.
        """

    async def __aenter__(self) -> "EventStore":
        """Async context manager entry."""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        await self.close()
