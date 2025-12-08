"""Event models for the Pattern Stack events infrastructure subsystem.

This module defines the SystemEvent model for unified event storage, handling:
- Lifecycle events: Entity existence (created, deleted, started, ended)
- Activity events: Actions during execution (tool calls, API requests)
- Business events: Domain-specific events (payment.authorized)
- State events: State machine transitions
- Change events: Field-level audit trail
- UI events: Ephemeral broadcast-only events (never persisted here)

See specs/event-category-semantics.md for detailed category definitions.
"""

from typing import Any

from sqlalchemy import JSON, Column, DateTime, Index, String, text
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID  # noqa: N811

from pattern_stack.atoms.data.database import Base


class SystemEvent(Base):
    """Unified event storage for all Pattern Stack events.

    Stores six categories of events (UI events are broadcast-only, never persisted):
    - Lifecycle: Entity existence events (created, deleted, started, ended)
    - Activity: Actions during execution (tool calls, API requests)
    - Business: Domain-specific events (payment.authorized, order.shipped)
    - State: State machine transitions between defined states
    - Change: Field-level changes with old/new values (audit trail)

    See specs/event-category-semantics.md for when to use each category.

    Attributes:
        id: Unique event identifier
        event_category: Type of event ('lifecycle', 'activity', 'business',
            'state', 'change'). UI events are not persisted.
        event_type: Specific event type (e.g., 'user.created', 'rental.confirmed')
        entity_type: Type of entity this event relates to (e.g., 'User', 'Rental')
        entity_id: ID of the specific entity instance
        field_name: For change events, the field that changed
        old_value: For change events, the previous value
        new_value: For change events, the new value
        state_from: For state events, the previous state
        state_to: For state events, the new state
        user_id: ID of the user who triggered this event
        metadata: Additional context data as JSON
        timestamp: When the event occurred
        expires_at: When this event should be cleaned up (for retention)
    """

    __tablename__ = "system_events"

    # Event identification
    # Note: server_default ensures UUID generation works for both ORM and direct SQL inserts.
    # This is critical for event persistence in demo apps that use Base.metadata.create_all()
    # instead of migrations. Requires PostgreSQL 13+ (gen_random_uuid is built-in).
    id = Column(
        PostgresUUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=text("gen_random_uuid()"),  # Database-side UUID generation
    )
    event_category = Column(
        String(20),
        nullable=False,
        comment="Event category: 'lifecycle', 'activity', 'business', 'state', 'change'",
    )
    event_type = Column(
        String(100),
        nullable=False,
        comment="Specific event type like 'user.updated' or 'rental.confirmed'",
    )

    # Entity reference
    entity_type = Column(
        String(50), nullable=False, comment="Type of entity like 'User' or 'Rental'"
    )
    entity_id = Column(
        PostgresUUID(as_uuid=True),
        nullable=False,
        comment="ID of the specific entity instance",
    )

    # Change tracking fields (category='change')
    field_name = Column(
        String(50), nullable=True, comment="For change events: the field that changed"
    )
    old_value = Column(
        JSON, nullable=True, comment="For change events: the previous value"
    )
    new_value = Column(JSON, nullable=True, comment="For change events: the new value")

    # State transition fields (category='state')
    state_from = Column(
        String(50), nullable=True, comment="For state events: the previous state"
    )
    state_to = Column(
        String(50), nullable=True, comment="For state events: the new state"
    )

    # Common metadata
    user_id = Column(
        PostgresUUID(as_uuid=True),
        nullable=True,
        comment="ID of the user who triggered this event",
    )
    event_metadata = Column(
        JSON, nullable=True, default=dict, comment="Additional context data"
    )
    timestamp = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="When the event occurred",
    )
    expires_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When this event should be cleaned up",
    )

    # Indexes for performance
    __table_args__ = (
        # Lookup events by entity
        Index("ix_system_events_entity_lookup", "entity_type", "entity_id"),
        # Filter by event type
        Index("ix_system_events_event_type", "event_category", "event_type"),
        # Time-based queries
        Index("ix_system_events_timestamp", "timestamp"),
        # Cleanup queries
        Index("ix_system_events_expires", "expires_at"),
        # User activity tracking
        Index("ix_system_events_user_activity", "user_id", "timestamp"),
        # Composite index for common query patterns
        Index("ix_system_events_entity_time", "entity_type", "entity_id", "timestamp"),
    )

    def __repr__(self) -> str:
        """String representation of the event."""
        return (
            f"<SystemEvent("
            f"id={self.id}, "
            f"type={self.event_type}, "
            f"entity={self.entity_type}:{self.entity_id}"
            f")>"
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert event to dictionary representation.

        Returns:
            Dictionary with all event fields
        """
        return {
            "id": str(self.id) if self.id else None,
            "event_category": self.event_category,
            "event_type": self.event_type,
            "entity_type": self.entity_type,
            "entity_id": str(self.entity_id) if self.entity_id else None,
            "field_name": self.field_name,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "state_from": self.state_from,
            "state_to": self.state_to,
            "user_id": str(self.user_id) if self.user_id else None,
            "metadata": self.event_metadata or {},
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }
