"""Reusable model mixins for common patterns."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import UUID as SQLUUID
from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class UUIDMixin:
    """Mixin that provides a UUID primary key.

    Uses PostgreSQL's native gen_random_uuid() function for server-side
    generation, with Python uuid4() as a fallback for client-side.
    """

    id: Mapped[UUID] = mapped_column(
        SQLUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=func.gen_random_uuid(),
        nullable=False,
    )


class TimestampMixin:
    """Mixin that provides created_at and updated_at timestamps.

    - created_at: Set once when the record is created
    - updated_at: Updated automatically whenever the record changes

    All timestamps use UTC timezone.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    """Mixin that provides soft delete functionality.

    Instead of actually deleting records, sets a deleted_at timestamp.
    Queries should filter out soft-deleted records by checking:
    - deleted_at IS NULL (not deleted)
    - deleted_at IS NOT NULL (deleted)

    The is_deleted property provides a convenient boolean check.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
        nullable=True,
        index=True,  # Index for efficient filtering
    )

    @property
    def is_deleted(self) -> bool:
        """Check if the record is soft deleted."""
        return self.deleted_at is not None
