"""Jobs subsystem - provides asynchronous job queue with swappable backends.

Public API:
- JobRecord: Job model (from models.py, used by both backends)
- JobStatus, JobConfig, JobResult: Supporting types
- JobQueue: Protocol for job queue backends
- Worker: Job processing worker
- InMemoryBackend, DatabaseBackend: Backend implementations
- configure_jobs(): Configure the jobs subsystem
- get_job_queue(): Get the configured job queue
- reset_jobs(): Reset for testing
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pattern_stack.atoms.jobs.backends.database import DatabaseBackend
from pattern_stack.atoms.jobs.backends.memory import InMemoryBackend
from pattern_stack.atoms.jobs.models import JobRecord
from pattern_stack.atoms.jobs.protocol import JobQueue
from pattern_stack.atoms.jobs.types import JobConfig, JobResult, JobStatus
from pattern_stack.atoms.jobs.worker import Worker

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.ext.asyncio import AsyncSession

__all__ = [
    "DatabaseBackend",
    "InMemoryBackend",
    "JobConfig",
    "JobQueue",
    "JobRecord",
    "JobResult",
    "JobStatus",
    "Worker",
    "configure_jobs",
    "get_job_queue",
    "reset_jobs",
]

# Module-level singleton state
# Use union type instead of Protocol for mypy compatibility with actual implementations
_queue: InMemoryBackend | DatabaseBackend | None = None
_config: JobConfig | None = None


def configure_jobs(
    config: JobConfig | None = None,
    session_factory: Callable[[], AsyncSession] | None = None,
) -> None:
    """Configure the jobs subsystem.

    Call this at application startup to initialize the job queue backend.

    Args:
        config: Job configuration (defaults to memory backend if not specified)
        session_factory: Database session factory (required for database backend)

    Raises:
        ValueError: If database backend is requested but no session factory provided

    Example:
        # Memory backend (default)
        configure_jobs()

        # Memory backend with explicit config
        configure_jobs(JobConfig(backend="memory", max_concurrent=10))

        # Database backend
        configure_jobs(
            JobConfig(backend="database"),
            session_factory=get_async_session,
        )
    """
    global _queue, _config

    _config = config or JobConfig()

    if _config.backend == "memory":
        _queue = InMemoryBackend(config=_config)

    elif _config.backend == "database":
        if session_factory is None:
            raise ValueError("Database backend requires session_factory parameter")

        _queue = DatabaseBackend(
            session_factory=session_factory,
            config=_config,
        )

    else:
        raise ValueError(f"Unknown backend: {_config.backend}")


def get_job_queue() -> InMemoryBackend | DatabaseBackend:
    """Get the configured job queue.

    Returns the singleton job queue instance. If not configured,
    automatically configures with default settings (memory backend).

    Returns:
        The configured job queue backend

    Example:
        queue = get_job_queue()
        job = await queue.enqueue("my.job", {"data": "value"})
    """
    global _queue

    if _queue is None:
        configure_jobs()

    # Type assertion for mypy - we know _queue is set after configure_jobs()
    assert _queue is not None
    return _queue


def reset_jobs() -> None:
    """Reset the jobs subsystem for testing.

    Clears the singleton instance so configure_jobs() can be called again.
    This should only be used in tests.
    """
    global _queue, _config
    _queue = None
    _config = None
