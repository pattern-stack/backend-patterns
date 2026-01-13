"""Sync record model for the Pattern Stack integrations subsystem.

This module defines the SyncRecord model for tracking entity-to-external-system
mappings. Uses raw Base (NOT BasePattern) as this is infrastructure:
- Sync records are managed by the framework, not user business logic
- No soft delete needed - records are explicitly cleared when unlinking
- Change tracking would be recursive and nonsensical

See atoms/jobs/models.py for the same infrastructure table pattern.
"""

from uuid import uuid4

from sqlalchemy import (
    Column,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID  # noqa: N811

from pattern_stack.atoms.data.database import Base


class SyncRecord(Base):
    """Persistent record of entity-to-external-system mapping.

    Tracks the relationship between a local entity and its representation
    in an external system (e.g., Jira, Salesforce). Each entity can have
    at most one sync record (one external representation).

    Attributes:
        id: Record identifier (UUID, server-generated)
        entity_type: The model class name (e.g., 'Contact', 'Deal')
        entity_id: The local entity's primary key
        provider: External provider name (e.g., 'jira', 'salesforce')
            Note: Will be replaced by connection_id in future phase
        external_id: The ID in the external system
        last_job_id: Reference to the job that last synced this entity
        synced_at: When the entity was last successfully synced
        status: Current sync status (pending, synced, error)
        last_error: Error message from last failed sync attempt
        error_count: Number of consecutive sync failures
        created_at: When the sync record was created
        updated_at: When the sync record was last modified
    """

    __tablename__ = "sync_records"

    # Primary key - client-side UUID generation for SQLite compatibility
    id = Column(
        PostgresUUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        default=uuid4,
        comment="Sync record identifier",
    )

    # Entity reference (polymorphic - no FK constraint)
    entity_type = Column(
        String(100),
        nullable=False,
        comment="Model class name (e.g., 'Contact', 'Deal')",
    )
    entity_id = Column(
        PostgresUUID(as_uuid=True),
        nullable=False,
        comment="Local entity's primary key",
    )

    # External system reference
    provider = Column(
        String(50),
        nullable=False,
        comment="Provider name (e.g., 'jira') - future: connection_id",
    )
    external_id = Column(
        String(255),
        nullable=False,
        comment="ID in the external system",
    )

    # Job traceability - stores job ID without FK for independence
    last_job_id = Column(
        PostgresUUID(as_uuid=True),
        nullable=True,
        comment="Job that last synced this entity (no FK for table independence)",
    )

    # Sync state
    synced_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When entity was last successfully synced",
    )
    status = Column(
        String(20),
        nullable=False,
        default="pending",
        comment="Sync status: pending, synced, error",
    )
    last_error = Column(
        Text,
        nullable=True,
        comment="Error message from last failed sync",
    )
    error_count = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Consecutive sync failure count",
    )

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="When the sync record was created",
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=text("CURRENT_TIMESTAMP"),
        comment="When the sync record was last modified",
    )

    __table_args__ = (
        # Each entity can only have one sync record
        UniqueConstraint(
            "entity_type",
            "entity_id",
            name="uq_sync_record_entity",
        ),
        # Reverse lookup: find entity by external ID
        Index(
            "ix_sync_records_external",
            "provider",
            "external_id",
        ),
        # Find all synced entities for a provider
        Index(
            "ix_sync_records_provider_status",
            "provider",
            "status",
        ),
        # Find entities by type
        Index(
            "ix_sync_records_entity_type",
            "entity_type",
        ),
    )

    def __repr__(self) -> str:
        """String representation of the sync record."""
        return (
            f"<SyncRecord("
            f"entity={self.entity_type}:{self.entity_id}, "
            f"provider={self.provider}, "
            f"external_id={self.external_id}, "
            f"status={self.status}"
            f")>"
        )
