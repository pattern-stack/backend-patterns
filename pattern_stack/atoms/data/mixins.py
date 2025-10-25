"""Advanced database mixins for Pattern Stack.

This module provides additional mixins beyond the basic ones in models.py,
offering more specialized database functionality like audit trails,
optimistic locking, and other advanced patterns.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Integer, event, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import Mapped, mapped_column


class UUIDMixin:
    """Mixin that adds a UUID primary key column.

    This mixin provides a standard UUID primary key that is automatically
    generated when creating new instances. The UUID can also be set manually
    if needed.

    Attributes:
        id: UUID primary key column
    """

    @declared_attr
    def id(cls) -> Mapped[uuid.UUID]:  # noqa: N805
        """UUID primary key column with dual-layer generation.

        Uses both Python-side (default) and database-side (server_default)
        UUID generation to ensure UUIDs work in all scenarios:
        - ORM inserts use Python's uuid.uuid4() (default)
        - Direct SQL inserts use PostgreSQL's gen_random_uuid() (server_default)
        - Tables created via Base.metadata.create_all() have database defaults

        Note: Requires PostgreSQL 13+ (gen_random_uuid is built-in).
        For PostgreSQL < 13, enable the pgcrypto extension first.
        """
        return mapped_column(
            UUID(as_uuid=True),
            primary_key=True,
            # Python-side default for ORM inserts
            default=uuid.uuid4,
            # Database-side default for direct SQL inserts and schema consistency
            server_default=text("gen_random_uuid()"),
        )

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Set up event listeners for UUID generation."""
        super().__init_subclass__(**kwargs)

        @event.listens_for(cls, "init")
        def init_uuid(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize UUID if not provided."""
            if not hasattr(target, "id") or target.id is None:
                target.id = uuid.uuid4()


class TimestampMixin:
    """Mixin that adds created_at and updated_at timestamp columns.

    This mixin provides automatic timestamp tracking for when records
    are created and last updated. All timestamps are stored in UTC.

    Attributes:
        created_at: Timestamp when the record was created
        updated_at: Timestamp when the record was last updated
    """

    @declared_attr
    def created_at(cls) -> Mapped[datetime]:  # noqa: N805
        """Timestamp when the record was created."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(UTC),
            server_default=text("CURRENT_TIMESTAMP"),
        )

    @declared_attr
    def updated_at(cls) -> Mapped[datetime]:  # noqa: N805
        """Timestamp when the record was last updated."""
        return mapped_column(
            DateTime(timezone=True),
            nullable=False,
            default=lambda: datetime.now(UTC),
            onupdate=lambda: datetime.now(UTC),
            server_default=text("CURRENT_TIMESTAMP"),
        )

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Set up event listeners for timestamp initialization."""
        super().__init_subclass__(**kwargs)

        @event.listens_for(cls, "init")
        def init_timestamps(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize timestamps if not provided."""
            current_time = datetime.now(UTC)
            if not hasattr(target, "created_at") or target.created_at is None:
                target.created_at = current_time
            if not hasattr(target, "updated_at") or target.updated_at is None:
                target.updated_at = current_time

    def touch(self) -> None:
        """Update the updated_at timestamp to the current time."""
        self.updated_at = datetime.now(UTC)


class SoftDeleteMixin:
    """Mixin that adds soft delete functionality.

    This mixin provides soft delete capabilities by adding a deleted_at
    timestamp column. Instead of physically deleting records, they are
    marked as deleted with a timestamp.

    Attributes:
        deleted_at: Timestamp when the record was soft deleted (None if active)
    """

    @declared_attr
    def deleted_at(cls) -> Mapped[datetime | None]:  # noqa: N805
        """Timestamp when the record was soft deleted."""
        return mapped_column(DateTime(timezone=True), nullable=True)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Set up event listeners for soft delete initialization."""
        super().__init_subclass__(**kwargs)

        @event.listens_for(cls, "init")
        def init_soft_delete(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize deleted_at if not provided."""
            if not hasattr(target, "deleted_at"):
                target.deleted_at = None

    @property
    def is_deleted(self) -> bool:
        """Check if the record is soft deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Mark the record as deleted by setting deleted_at timestamp."""
        self.deleted_at = datetime.now(UTC)

    def restore(self) -> None:
        """Restore a soft deleted record by clearing the deleted_at timestamp."""
        self.deleted_at = None


class AuditMixin:
    """Mixin that adds audit trail functionality.

    This mixin tracks which user created and last updated a record.
    It's useful for maintaining an audit trail of changes.

    Attributes:
        created_by: UUID of the user who created the record
        updated_by: UUID of the user who last updated the record
    """

    @declared_attr
    def created_by(cls) -> Mapped[uuid.UUID | None]:  # noqa: N805
        """UUID of the user who created the record."""
        return mapped_column(UUID(as_uuid=True), nullable=True)

    @declared_attr
    def updated_by(cls) -> Mapped[uuid.UUID | None]:  # noqa: N805
        """UUID of the user who last updated the record."""
        return mapped_column(UUID(as_uuid=True), nullable=True)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Set up event listeners for audit initialization."""
        super().__init_subclass__(**kwargs)

        @event.listens_for(cls, "init")
        def init_audit(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize audit fields if not provided."""
            if not hasattr(target, "created_by"):
                target.created_by = None
            if not hasattr(target, "updated_by"):
                target.updated_by = None

    def set_created_by(self, user_id: uuid.UUID) -> None:
        """Set the user who created this record."""
        self.created_by = user_id

    def set_updated_by(self, user_id: uuid.UUID) -> None:
        """Set the user who last updated this record."""
        self.updated_by = user_id


class OptimisticLockMixin:
    """Mixin that adds optimistic locking functionality.

    This mixin provides optimistic locking by adding a version column
    that is incremented on each update. This helps prevent lost updates
    in concurrent scenarios.

    Attributes:
        version: Version number for optimistic locking
    """

    @declared_attr
    def version(cls) -> Mapped[int]:  # noqa: N805
        """Version number for optimistic locking."""
        return mapped_column(Integer, nullable=False, default=1)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Set up event listeners for version initialization."""
        super().__init_subclass__(**kwargs)

        @event.listens_for(cls, "init")
        def init_version(target: Any, args: Any, kwargs: dict[str, Any]) -> None:
            """Initialize version if not provided."""
            if not hasattr(target, "version") or target.version is None:
                target.version = 1

    def increment_version(self) -> None:
        """Increment the version number."""
        self.version = (self.version or 0) + 1
