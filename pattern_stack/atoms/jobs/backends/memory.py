"""In-memory job queue backend for development and testing.

This backend stores jobs in-process using JobRecord instances,
suitable for development, testing, and single-instance deployments.

Mirrors the events subsystem pattern: uses the SQLAlchemy model (JobRecord)
directly without requiring a database connection.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from pattern_stack.atoms.jobs.models import JobRecord
from pattern_stack.atoms.jobs.types import JobStatus
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from pattern_stack.atoms.jobs.types import JobConfig

logger = get_logger(__name__)


@dataclass(order=True)
class _PriorityJob:
    """Wrapper for priority queue ordering.

    Jobs are ordered by:
    1. Priority (higher first, so negated for min-heap)
    2. Created time (earlier first)
    """

    sort_priority: int = field(compare=True)
    sort_time: datetime = field(compare=True)
    job_id: UUID = field(compare=False)  # Reference to job by ID


class InMemoryBackend:
    """In-memory job queue for development and testing.

    Uses JobRecord (SQLAlchemy model) directly, matching the events subsystem
    pattern. The model instances are stored in-memory without database persistence.

    Queue Operations:
    - Pending jobs stored in asyncio.PriorityQueue
    - Job storage by ID in dict
    - Lost on restart (acceptable for dev/test)

    Usage:
        backend = InMemoryBackend()
        backend.register_handler("my.job", my_handler)

        job = await backend.enqueue("my.job", {"key": "value"})
        # job.id is populated with client-generated UUID
    """

    def __init__(
        self,
        config: JobConfig | None = None,
    ) -> None:
        """Initialize the in-memory backend.

        Args:
            config: Optional job configuration
        """
        self._config = config
        self._queue: asyncio.PriorityQueue[_PriorityJob] = asyncio.PriorityQueue()
        self._jobs: dict[UUID, JobRecord] = {}
        self._handlers: dict[str, Callable[[JobRecord], Awaitable[None]]] = {}

    async def enqueue(
        self,
        job_type: str,
        payload: dict[str, Any],
        priority: int = 0,
    ) -> JobRecord:
        """Submit a job to the queue.

        Args:
            job_type: Type of job (e.g., 'integration.sync_outbound')
            payload: Job-specific data
            priority: Job priority (higher = more urgent)

        Returns:
            The created JobRecord with id populated
        """
        now = datetime.now(UTC)

        # Create JobRecord with client-generated UUID (memory backend)
        job = JobRecord(
            id=uuid4(),  # Memory backend generates ID client-side
            job_type=job_type,
            payload=payload,
            status=JobStatus.PENDING.value,
            priority=priority,
            attempts=0,
            max_retries=3,
            created_at=now,
        )

        # Store job for lookup
        self._jobs[job.id] = job  # type: ignore[index]

        # Add to priority queue (negate priority for min-heap)
        priority_job = _PriorityJob(
            sort_priority=-priority,
            sort_time=now,
            job_id=job.id,  # type: ignore[arg-type]
        )
        await self._queue.put(priority_job)

        logger.debug(f"Enqueued job {job.id} of type {job_type}")
        return job

    async def dequeue(self) -> JobRecord | None:
        """Get next available job, marking it as RUNNING.

        Returns:
            The next available JobRecord or None if queue is empty
        """
        try:
            priority_job = self._queue.get_nowait()
            job = self._jobs.get(priority_job.job_id)

            if not job:
                logger.warning(f"Job {priority_job.job_id} not found in storage")
                return None

            # Update job status (SQLAlchemy models are mutable)
            # Note: type ignores needed because Column[X] != X at static analysis time
            now = datetime.now(UTC)
            job.status = JobStatus.RUNNING.value  # type: ignore[assignment]
            job.attempts = (job.attempts or 0) + 1  # type: ignore[assignment]
            job.started_at = now  # type: ignore[assignment]
            job.updated_at = now  # type: ignore[assignment]

            logger.debug(f"Dequeued job {job.id} of type {job.job_type}")
            return job

        except asyncio.QueueEmpty:
            return None

    async def complete(
        self,
        job_id: UUID,
        result: Any = None,
    ) -> None:
        """Mark job as successfully completed.

        Args:
            job_id: The job ID to complete
            result: Optional result data
        """
        job = self._jobs.get(job_id)
        if not job:
            logger.warning(f"Attempted to complete unknown job {job_id}")
            return

        now = datetime.now(UTC)
        job.status = JobStatus.COMPLETED.value  # type: ignore[assignment]
        job.completed_at = now  # type: ignore[assignment]
        job.updated_at = now  # type: ignore[assignment]
        job.result = result

        logger.debug(f"Completed job {job_id}")

    async def fail(
        self,
        job_id: UUID,
        error: str,
    ) -> None:
        """Mark job as failed.

        If attempts < max_retries, the job will be re-queued for retry.
        Otherwise it will be marked as DEAD.

        Args:
            job_id: The job ID that failed
            error: Error message
        """
        job = self._jobs.get(job_id)
        if not job:
            logger.warning(f"Attempted to fail unknown job {job_id}")
            return

        job.error = error  # type: ignore[assignment]
        now = datetime.now(UTC)
        job.updated_at = now  # type: ignore[assignment]

        max_retries = job.max_retries or 3
        attempts = job.attempts or 0

        if attempts < max_retries:
            # Schedule for retry
            job.status = JobStatus.RETRYING.value  # type: ignore[assignment]

            logger.debug(
                f"Job {job_id} failed (attempt {attempts}/{max_retries}), retrying"
            )

            # Re-enqueue with same priority
            priority_job = _PriorityJob(
                sort_priority=-(job.priority or 0),  # type: ignore[arg-type]
                sort_time=now,
                job_id=job.id,  # type: ignore[arg-type]
            )
            await self._queue.put(priority_job)
        else:
            # Max retries exceeded
            job.status = JobStatus.DEAD.value  # type: ignore[assignment]
            job.completed_at = now  # type: ignore[assignment]

            logger.warning(
                f"Job {job_id} failed permanently after {attempts} attempts: {error}"
            )

    def register_handler(
        self,
        job_type: str,
        handler: Callable[[JobRecord], Awaitable[None]],
    ) -> None:
        """Register a handler for a job type.

        Args:
            job_type: The job type to handle
            handler: Async function that processes the job
        """
        self._handlers[job_type] = handler
        logger.debug(f"Registered handler for job type {job_type}")

    def get_handler(
        self, job_type: str
    ) -> Callable[[JobRecord], Awaitable[None]] | None:
        """Get the registered handler for a job type.

        Args:
            job_type: The job type to look up

        Returns:
            The handler function or None if not registered
        """
        return self._handlers.get(job_type)

    async def get_job(self, job_id: UUID) -> JobRecord | None:
        """Get a job by ID.

        Args:
            job_id: The job ID to look up

        Returns:
            The JobRecord or None if not found
        """
        return self._jobs.get(job_id)

    def queue_size(self) -> int:
        """Get the number of pending jobs in the queue."""
        return self._queue.qsize()
