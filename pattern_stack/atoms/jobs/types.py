"""Type definitions for jobs subsystem.

Provides dataclasses and enums for job queue operations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from uuid import UUID


class JobStatus(str, Enum):
    """Status of a job in the queue.

    Jobs transition through these states:
    - PENDING -> RUNNING -> COMPLETED (success path)
    - PENDING -> RUNNING -> FAILED -> RETRYING -> RUNNING (retry path)
    - PENDING -> RUNNING -> FAILED -> DEAD (max retries exceeded)
    """

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    DEAD = "dead"


@dataclass
class Job:
    """A job in the queue.

    Represents a unit of work to be processed asynchronously.
    Jobs are identified by UUID and carry a payload specific to their type.
    """

    id: UUID
    job_type: str
    payload: dict[str, Any]
    status: JobStatus = JobStatus.PENDING
    priority: int = 0
    attempts: int = 0
    max_retries: int = 3
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    scheduled_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


@dataclass
class JobConfig:
    """Configuration for the jobs subsystem.

    Controls backend selection and worker behavior.
    """

    backend: str = "memory"
    max_concurrent: int = 5
    poll_interval: float = 1.0


@dataclass
class JobResult:
    """Result of a job execution.

    Returned by job handlers to indicate success or failure.
    """

    success: bool
    result: Any | None = None
    error: str | None = None
