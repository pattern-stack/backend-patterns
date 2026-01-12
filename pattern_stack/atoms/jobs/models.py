"""Job persistence models for the Pattern Stack jobs infrastructure subsystem.

This module defines the JobRecord model for persistent job storage and audit trail.
Uses raw Base (NOT BasePattern) following the SystemEvent precedent since:
- Completed jobs are immutable history (no soft delete needed)
- Change tracking would be recursive and nonsensical
- Jobs transition once: pending -> running -> completed/failed

See atoms/shared/events/models.py for the same pattern.
"""

from sqlalchemy import Column, DateTime, Index, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID  # noqa: N811

from pattern_stack.atoms.data.database import Base


class JobRecord(Base):
    """Persistent record of job execution for audit and history.

    This model stores job execution records. The DatabaseBackend uses this
    as the primary storage, while InMemoryBackend optionally persists to
    this table after job completion for audit purposes.

    Attributes:
        id: Database row ID (auto-generated UUID)
        queue_job_id: The logical job ID from the queue (unique across all jobs)
        job_type: Job type identifier (e.g., 'integration.sync_outbound')
        payload: Job-specific data as JSON
        status: Current job status (pending, running, completed, failed, retrying, dead)
        priority: Job priority (higher = more urgent, default 0)
        attempts: Number of execution attempts
        max_retries: Maximum retry attempts before marking as dead
        created_at: When the job was created/enqueued
        updated_at: When the job was last modified
        started_at: When job execution started
        completed_at: When job execution finished
        result: Job result data if successful
        error: Error message if failed
    """

    __tablename__ = "job_records"

    # Primary key - follows SystemEvent pattern with server-side UUID generation
    id = Column(
        PostgresUUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=text("gen_random_uuid()"),
        comment="Database row ID",
    )

    # Job identity
    queue_job_id = Column(
        PostgresUUID(as_uuid=True),
        nullable=False,
        unique=True,
        index=True,
        comment="Logical job ID from the queue system",
    )
    job_type = Column(
        String(100),
        nullable=False,
        index=True,
        comment="Job type like 'integration.sync_outbound'",
    )

    # Payload
    payload = Column(
        JSON,
        nullable=False,
        default=dict,
        comment="Job-specific data",
    )

    # Execution status
    status = Column(
        String(20),
        nullable=False,
        default="pending",
        comment="Job status: pending, running, completed, failed, retrying, dead",
    )
    priority = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Job priority (higher = more urgent)",
    )
    attempts = Column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of execution attempts",
    )
    max_retries = Column(
        Integer,
        nullable=False,
        default=3,
        comment="Maximum retry attempts before marking as dead",
    )

    # Timing
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="When the job was created/enqueued",
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=text("CURRENT_TIMESTAMP"),
        comment="When the job was last modified",
    )
    started_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When job execution started",
    )
    completed_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When job execution finished",
    )

    # Result/Error
    result = Column(
        JSON,
        nullable=True,
        comment="Job result data if successful",
    )
    error = Column(
        Text,
        nullable=True,
        comment="Error message if failed",
    )

    # Indexes for efficient queries
    __table_args__ = (
        # Efficient dequeue: find pending jobs ordered by priority and creation time
        Index(
            "ix_job_records_dequeue",
            "status",
            "priority",
            "created_at",
        ),
        # Lookup by job type and status
        Index(
            "ix_job_records_type_status",
            "job_type",
            "status",
        ),
        # Time-based queries for cleanup and monitoring
        Index(
            "ix_job_records_created_at",
            "created_at",
        ),
        Index(
            "ix_job_records_completed_at",
            "completed_at",
        ),
    )

    def __repr__(self) -> str:
        """String representation of the job record."""
        return (
            f"<JobRecord("
            f"id={self.id}, "
            f"type={self.job_type}, "
            f"status={self.status}, "
            f"attempts={self.attempts}"
            f")>"
        )
