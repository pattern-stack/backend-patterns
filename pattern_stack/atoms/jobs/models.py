"""Database models for the job system.

This module defines the Job model used to track asynchronous tasks.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.base import Base
from pattern_stack.atoms.data.mixins import TimestampMixin
from pattern_stack.atoms.jobs.enums import JobStatus, JobType


class Job(Base, TimestampMixin):
    """Model for tracking asynchronous jobs.

    This model stores information about background tasks including their
    status, payload, results, and execution history.

    Note: This model intentionally has no foreign keys to the features layer
    to maintain architectural boundaries. The created_by_id is stored as a
    UUID reference without a database constraint.
    """

    __tablename__ = "jobs"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4, nullable=False
    )

    # Job type and status
    type: Mapped[JobType] = mapped_column(Enum(JobType), nullable=False, index=True)
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus), nullable=False, default=JobStatus.PENDING, index=True
    )

    # Priority for job scheduling (higher = more important)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=5)

    # User who created the job (no FK to maintain boundaries)
    created_by_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)

    # Job data
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(String, nullable=True)

    # Execution timestamps
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    # Retry handling
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)

    # Additional metadata (renamed to avoid conflict with SQLAlchemy metadata)
    job_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",  # Use 'metadata' as the column name in the database
        JSON,
        nullable=False,
        default=dict,
    )

    def __repr__(self) -> str:
        """String representation of the job."""
        return f"<Job {self.id}: {self.type.value} - {self.status.value}>"
