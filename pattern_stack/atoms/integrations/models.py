"""Models for the Pattern Stack integrations subsystem.

This module defines:
- Connection: A configured connection to an external provider (BasePattern)
- SyncRecord: Tracks entity-to-external-system mappings (Base)

Connection uses BasePattern because it's a domain entity with:
- Audit trail (who created/modified)
- Soft delete (connections can be disabled/archived)
- Change tracking

SyncRecord uses raw Base (NOT BasePattern) as this is infrastructure:
- Sync records are managed by the framework, not user business logic
- No soft delete needed - records are explicitly cleared when unlinking
- Change tracking would be recursive and nonsensical

See atoms/jobs/models.py for the same infrastructure table pattern.
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID  # noqa: N811

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.patterns import BasePattern, Field


class Connection(BasePattern):
    """A configured connection to an external provider.

    Represents a single link between this system and an external system.
    One company can have multiple connections to the same provider type
    (e.g., Engineering Linear, Design Linear, Sales Linear).

    This is a domain entity (BasePattern) because:
    - Connections have audit trails (who created/modified)
    - Connections can be soft-deleted/archived
    - Changes should be tracked for compliance

    Attributes:
        provider: The provider type (e.g., "linear", "jira")
        name: Human-readable name (e.g., "Engineering Linear")
        webhook_path: Unique slug for webhook URL (auto-generated or custom)
            Used in endpoint: /webhooks/connections/{webhook_path}
            Must be URL-safe: letters, numbers, hyphens, underscores only
        config_encrypted: Encrypted adapter configuration (API keys, etc.)
            Use encrypt_config/decrypt_config from encryption module
        enabled: Whether this connection is active (admin toggle)
        team_id: Optional team/tenant UUID for multi-tenant apps (no FK - apps
            define their own tenant tables)
        status: Lifecycle status (pending, active, inactive, error)
        last_sync_at: When connection last synced successfully
        last_error: Last error message if status is error
        webhook_secret: Secret for validating incoming webhooks

    Note:
        Provider-specific configuration (workspace IDs, project keys, org IDs)
        belongs in config_encrypted alongside credentials, not as separate fields.
        The adapter knows what configuration it needs.

    Example:
        >>> from pattern_stack.atoms.integrations.models import Connection
        >>> from pattern_stack.atoms.integrations.encryption import encrypt_config
        >>>
        >>> # Create a connection with encrypted config
        >>> connection = Connection(
        ...     provider="linear",
        ...     name="Engineering Linear",
        ...     webhook_path="eng_linear_abc123",
        ...     config_encrypted=encrypt_config(
        ...         {"api_key": "lin_api_xxx"}, key
        ...     ),
        ...     enabled=True,
        ... )
    """

    __tablename__ = "connections"

    # Provider identification
    provider = Field(str, required=True, index=True, max_length=50)

    # Human-readable name
    name = Field(str, required=True, max_length=255)

    # Webhook endpoint slug - unique across all connections
    # URL-safe: letters, numbers, hyphens, underscores
    webhook_path = Field(str, unique=True, required=True, max_length=100)

    # Encrypted adapter configuration (API keys, secrets, etc.)
    # Use encrypt_config/decrypt_config helpers
    config_encrypted = Field(bytes, required=True)

    # Connection state
    enabled = Field(bool, default=True, index=True)

    # Multi-tenant ownership (optional - apps FK to their tenant/team table)
    # No FK constraint here - apps define their own team tables
    team_id = Field(UUID, nullable=True, index=True)

    # Connection lifecycle status
    # pending: awaiting setup/auth, active: working, inactive: paused, error: broken
    status = Field(str, default="pending", max_length=20, index=True)

    # Webhook validation
    webhook_secret = Field(str, nullable=True, max_length=200)

    # Sync tracking
    last_sync_at = Field(datetime, nullable=True)
    last_error = Field(str, nullable=True, max_length=2000)

    # Audit fields (no FK constraint - apps define their own user tables)
    created_by = Field(UUID, nullable=True)
    updated_by = Field(UUID, nullable=True)

    __table_args__ = (
        # Webhook path must be URL-safe: start with alphanumeric,
        # then alphanumerics, underscores, or hyphens
        CheckConstraint(
            "webhook_path ~ '^[a-zA-Z0-9][a-zA-Z0-9_-]*$'",
            name="ck_connection_webhook_path_valid",
        ),
        # Limit encrypted config size to 64KB (generous for any reasonable config)
        CheckConstraint(
            "LENGTH(config_encrypted) <= 65536",
            name="ck_connection_config_size",
        ),
    )


class SyncRecord(Base):
    """Persistent record of entity-to-external-system mapping.

    Tracks the relationship between a local entity and its representation
    in an external system (e.g., Jira, Salesforce). Each entity can have
    at most one sync record per connection.

    Attributes:
        id: Record identifier (UUID, server-generated)
        entity_type: The model class name (e.g., 'Contact', 'Deal')
        entity_id: The local entity's primary key
        connection_id: Foreign key to Connection - identifies which connection
            this sync is through (replaces the old provider string field)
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

    # Connection reference - which connection this sync uses
    # FK to connections table (Connection model)
    connection_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("connections.id"),
        nullable=False,
        index=True,
        comment="Connection this sync is through",
    )

    # External system ID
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
        # Each entity can only have one sync record per connection
        UniqueConstraint(
            "entity_type",
            "entity_id",
            "connection_id",
            name="uq_sync_record_entity_connection",
        ),
        # Reverse lookup: find entity by connection and external ID
        Index(
            "ix_sync_records_external",
            "connection_id",
            "external_id",
        ),
        # Find all synced entities for a connection by status
        Index(
            "ix_sync_records_connection_status",
            "connection_id",
            "status",
        ),
        # Find entities by type
        Index(
            "ix_sync_records_entity_type",
            "entity_type",
        ),
        # Time-based queries: find recent syncs for a connection
        # Optimizes: WHERE connection_id = ? AND status = ? ORDER BY synced_at
        Index(
            "ix_sync_records_connection_status_time",
            "connection_id",
            "status",
            "synced_at",
        ),
    )

    def __repr__(self) -> str:
        """String representation of the sync record."""
        return (
            f"<SyncRecord("
            f"entity={self.entity_type}:{self.entity_id}, "
            f"connection_id={self.connection_id}, "
            f"external_id={self.external_id}, "
            f"status={self.status}"
            f")>"
        )


class WebhookEvent(Base):
    """Track processed webhooks for deduplication.

    Uses raw Base (not BasePattern) - infrastructure table like JobRecord.
    Prevents duplicate processing when providers retry webhook delivery.

    Retention: DEFAULTS.WEBHOOK_EVENT_TTL_DAYS (7 days) - cleanup job removes old entries.

    Attributes:
        id: Event identifier (UUID, server-generated)
        connection_id: Which connection received this webhook
        webhook_id: Unique ID from adapter.extract_webhook_id()
        event_type: Provider event type (e.g., "issue.updated", "task.created")
        payload_hash: SHA256 of payload for debugging
        received_at: When webhook was received
        status: Processing status (received, queued, processing, completed, failed)
        job_id: Reference to queued job (if any)
        error_message: Error details if failed
    """

    __tablename__ = "webhook_events"

    id = Column(
        PostgresUUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=text("gen_random_uuid()"),
        comment="Webhook event identifier",
    )

    # Connection reference
    connection_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("connections.id"),
        nullable=False,
        index=True,
        comment="Connection that received this webhook",
    )

    # Idempotency key - from adapter.extract_webhook_id()
    webhook_id = Column(
        String(200),
        nullable=False,
        comment="Unique webhook ID from provider (for deduplication)",
    )

    # Event metadata
    event_type = Column(
        String(100),
        nullable=False,
        comment="Provider event type (e.g., 'issue.updated')",
    )
    payload_hash = Column(
        String(64),
        nullable=True,
        comment="SHA256 of payload (for debugging)",
    )

    # Timestamps
    received_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="When webhook was received",
    )

    # Processing state
    status = Column(
        String(20),
        nullable=False,
        default="received",
        comment="Status: received, queued, processing, completed, failed",
    )
    job_id = Column(
        PostgresUUID(as_uuid=True),
        nullable=True,
        comment="Reference to queued job (no FK for independence)",
    )
    error_message = Column(
        Text,
        nullable=True,
        comment="Error details if processing failed",
    )

    __table_args__ = (
        # Idempotency: one entry per connection + webhook_id
        UniqueConstraint(
            "connection_id",
            "webhook_id",
            name="uq_webhook_event_idempotency",
        ),
        # Cleanup: find old events by received_at
        Index("ix_webhook_events_received_at", "received_at"),
        # Status queries
        Index("ix_webhook_events_status", "status"),
    )
