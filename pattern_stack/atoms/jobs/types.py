"""Type definitions for jobs subsystem.

Provides enums and configuration dataclasses for job queue operations.
The JobRecord model (in models.py) is the primary job representation.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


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
