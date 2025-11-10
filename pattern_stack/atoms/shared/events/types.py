"""Type definitions for the Pattern Stack events infrastructure subsystem.

This module defines the data structures and enums used throughout the
events subsystem for type safety and consistency.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import UUID


class EventCategory(str, Enum):
    """Categories of events that can be stored.

    Attributes:
        CHANGE: Field-level changes tracking old/new values
        STATE: State machine transitions between states
        BUSINESS: Domain-specific business events
        ACTIVITY: Actor activity tracking events
        LIFECYCLE: CRUD operation tracking (create/update/delete)
        UI: User interface events (ephemeral, broadcast-only)
    """

    CHANGE = "change"
    STATE = "state"
    BUSINESS = "business"
    ACTIVITY = "activity"
    LIFECYCLE = "lifecycle"
    UI = "ui"


@dataclass
class EventData:
    """Data structure for creating new events.

    This is the input format for storing events, which will be
    converted to a SystemEvent model for persistence.

    Attributes:
        event_category: Type of event (change/state/business)
        event_type: Specific event identifier (e.g., 'user.updated')
        entity_type: Type of entity (e.g., 'User')
        entity_id: ID of the entity instance
        field_name: For change events, the field that changed
        old_value: For change events, the previous value
        new_value: For change events, the new value
        state_from: For state events, the previous state
        state_to: For state events, the new state
        user_id: ID of user who triggered the event
        metadata: Additional context data
        timestamp: When the event occurred (auto-set if not provided)
        expires_at: When the event should be cleaned up
    """

    # Required fields
    event_category: EventCategory | str
    event_type: str
    entity_type: str
    entity_id: UUID

    # Change event fields
    field_name: str | None = None
    old_value: Any = None
    new_value: Any = None

    # State event fields
    state_from: str | None = None
    state_to: str | None = None

    # Common metadata
    user_id: UUID | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime | None = None
    expires_at: datetime | None = None

    def __post_init__(self) -> None:
        """Validate event data after initialization."""
        # Convert string to EventCategory if needed
        if isinstance(self.event_category, str):
            try:
                self.event_category = EventCategory(self.event_category)
            except ValueError as e:
                raise ValueError(
                    f"Invalid event_category: {self.event_category}. "
                    f"Must be one of: {[e.value for e in EventCategory]}"
                ) from e

        # Validate category-specific fields
        if self.event_category == EventCategory.CHANGE:
            if not self.field_name:
                raise ValueError("Change events must specify field_name")

        elif self.event_category == EventCategory.STATE and not (
            self.state_from or self.state_to
        ):
            raise ValueError(
                "State events must specify at least one of: state_from, state_to"
            )

        # Set timestamp if not provided
        if self.timestamp is None:
            from datetime import UTC

            self.timestamp = datetime.now(UTC)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for database storage.

        Returns:
            Dictionary with all fields, converting UUIDs to strings
        """
        return {
            "event_category": (
                self.event_category.value
                if isinstance(self.event_category, EventCategory)
                else self.event_category
            ),
            "event_type": self.event_type,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "field_name": self.field_name,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "state_from": self.state_from,
            "state_to": self.state_to,
            "user_id": self.user_id,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
            "expires_at": self.expires_at,
        }


@dataclass
class EventFilters:
    """Filters for querying events.

    All filters are optional and will be combined with AND logic.

    Attributes:
        event_category: Filter by event category
        event_type: Filter by specific event type
        event_types: Filter by multiple event types (OR)
        entity_type: Filter by entity type
        entity_id: Filter by specific entity
        user_id: Filter by user who triggered events
        field_name: Filter change events by field
        state_from: Filter state events by source state
        state_to: Filter state events by target state
        timestamp_from: Events after this time
        timestamp_to: Events before this time
        has_metadata_key: Events with specific metadata key
        limit: Maximum number of results
        offset: Number of results to skip
        order_by: Field to sort by
        order_desc: Sort in descending order
    """

    # Event filters
    event_category: EventCategory | str | None = None
    event_type: str | None = None
    event_types: list[str] | None = None

    # Entity filters
    entity_type: str | None = None
    entity_id: UUID | None = None

    # User filter
    user_id: UUID | None = None

    # Change event filters
    field_name: str | None = None

    # State event filters
    state_from: str | None = None
    state_to: str | None = None

    # Time filters
    timestamp_from: datetime | None = None
    timestamp_to: datetime | None = None

    # Metadata filter
    has_metadata_key: str | None = None

    # Pagination and sorting
    limit: int = 100
    offset: int = 0
    order_by: Literal["timestamp", "event_type", "entity_type"] = "timestamp"
    order_desc: bool = True

    def __post_init__(self) -> None:
        """Validate filter values."""
        if self.limit < 1 or self.limit > 10000:
            raise ValueError("Limit must be between 1 and 10000")

        if self.offset < 0:
            raise ValueError("Offset must be non-negative")

        # Convert string to EventCategory if needed
        if self.event_category and isinstance(self.event_category, str):
            try:
                self.event_category = EventCategory(self.event_category)
            except ValueError as e:
                raise ValueError(
                    f"Invalid event_category: {self.event_category}. "
                    f"Must be one of: {[e.value for e in EventCategory]}"
                ) from e


@dataclass
class EventStats:
    """Statistics about events.

    Attributes:
        total_count: Total number of events
        counts_by_category: Event counts grouped by category
        counts_by_type: Event counts grouped by event type
        oldest_event: Timestamp of oldest event
        newest_event: Timestamp of newest event
        storage_size_bytes: Approximate storage size
    """

    total_count: int = 0
    counts_by_category: dict[str, int] = field(default_factory=dict)
    counts_by_type: dict[str, int] = field(default_factory=dict)
    oldest_event: datetime | None = None
    newest_event: datetime | None = None
    storage_size_bytes: int | None = None
