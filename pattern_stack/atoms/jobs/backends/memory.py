"""In-memory job queue backend for development and testing.

This backend stores jobs in-process and is suitable for development,
testing, and single-instance deployments. It provides:
- Priority-based job ordering
- Concurrent job tracking
- Optional persistence to JobRecord for audit trail
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from sqlalchemy.ext.asyncio import AsyncSession

    from pattern_stack.atoms.jobs.types import Job, JobConfig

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
    job: Any = field(compare=False)  # The actual Job object


@dataclass
class _JobMetadata:
    """Extended job metadata stored separately from Job dataclass.

    Job dataclass is immutable by design, so we store mutable metadata here.
    """

    result: Any = None
    error: str | None = None


class InMemoryBackend:
    """In-memory job queue for development and testing.

    Queue Operations (in-memory, fast):
    - Pending jobs stored in asyncio.PriorityQueue
    - Running jobs tracked in dict
    - Job storage by ID for lookups
    - Lost on restart (acceptable for dev/test)

    History Persistence (optional, for audit):
    - Completed/failed jobs written to JobRecord table
    - Configurable via `persist_history` parameter
    - Default: True in dev (for debugging), False in unit tests (speed)

    Usage:
        # Dev mode - persist history for debugging
        backend = InMemoryBackend(persist_history=True)

        # Unit tests - pure in-memory for speed
        backend = InMemoryBackend(persist_history=False)
    """

    def __init__(
        self,
        config: JobConfig | None = None,
        persist_history: bool = False,
        db_session_factory: Callable[[], AsyncSession] | None = None,
    ) -> None:
        """Initialize the in-memory backend.

        Args:
            config: Optional job configuration
            persist_history: Whether to persist completed jobs to database
            db_session_factory: Factory to create database sessions (required if persist_history=True)
        """
        self._config = config
        self._queue: asyncio.PriorityQueue[_PriorityJob] = asyncio.PriorityQueue()
        self._jobs: dict[UUID, Job] = {}  # Job storage by ID
        self._job_metadata: dict[UUID, _JobMetadata] = {}  # Extended metadata
        self._handlers: dict[str, Callable[[Job], Awaitable[None]]] = {}
        self._persist_history = persist_history
        self._db_factory = db_session_factory

    async def enqueue(
        self,
        job_type: str,
        payload: dict[str, Any],
        priority: int = 0,
    ) -> Job:
        """Submit a job to the queue, return the created Job.

        Args:
            job_type: Type of job (e.g., 'integration.sync_outbound')
            payload: Job-specific data
            priority: Job priority (higher = more urgent)

        Returns:
            The created Job instance
        """
        # Import here to avoid circular dependency
        from pattern_stack.atoms.jobs.types import Job, JobStatus

        job_id = uuid4()
        now = datetime.now(UTC)

        job = Job(
            id=job_id,
            job_type=job_type,
            payload=payload,
            status=JobStatus.PENDING,
            priority=priority,
            attempts=0,
            max_retries=3,
            created_at=now,
            updated_at=now,
        )

        # Store job for lookup
        self._jobs[job_id] = job
        self._job_metadata[job_id] = _JobMetadata()

        # Add to priority queue (negate priority for min-heap to get highest first)
        priority_job = _PriorityJob(
            sort_priority=-priority,  # Negate so higher priority comes first
            sort_time=now,
            job=job,
        )
        await self._queue.put(priority_job)

        logger.debug(f"Enqueued job {job_id} of type {job_type}")
        return job

    async def dequeue(self) -> Job | None:
        """Get next available job, marking it as RUNNING.

        Returns:
            The next available Job or None if queue is empty
        """
        from pattern_stack.atoms.jobs.types import Job, JobStatus

        try:
            # Non-blocking get
            priority_job = self._queue.get_nowait()
            old_job = priority_job.job

            # Create updated job with new status
            now = datetime.now(UTC)
            updated_job = Job(
                id=old_job.id,
                job_type=old_job.job_type,
                payload=old_job.payload,
                status=JobStatus.RUNNING,
                priority=old_job.priority,
                attempts=old_job.attempts + 1,
                max_retries=old_job.max_retries,
                created_at=old_job.created_at,
                updated_at=now,
                scheduled_at=old_job.scheduled_at,
                started_at=now,
                completed_at=None,
            )

            # Update stored reference
            self._jobs[updated_job.id] = updated_job

            logger.debug(
                f"Dequeued job {updated_job.id} of type {updated_job.job_type}"
            )
            return updated_job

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
        from pattern_stack.atoms.jobs.types import Job, JobStatus

        old_job = self._jobs.get(job_id)
        if not old_job:
            logger.warning(f"Attempted to complete unknown job {job_id}")
            return

        now = datetime.now(UTC)
        updated_job = Job(
            id=old_job.id,
            job_type=old_job.job_type,
            payload=old_job.payload,
            status=JobStatus.COMPLETED,
            priority=old_job.priority,
            attempts=old_job.attempts,
            max_retries=old_job.max_retries,
            created_at=old_job.created_at,
            updated_at=now,
            scheduled_at=old_job.scheduled_at,
            started_at=old_job.started_at,
            completed_at=now,
        )

        self._jobs[job_id] = updated_job
        self._job_metadata[job_id].result = result

        logger.debug(f"Completed job {job_id}")

        # Persist to database if configured
        if self._persist_history and self._db_factory:
            await self._persist_job(updated_job, result=result)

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
        from pattern_stack.atoms.jobs.types import Job, JobStatus

        old_job = self._jobs.get(job_id)
        if not old_job:
            logger.warning(f"Attempted to fail unknown job {job_id}")
            return

        self._job_metadata[job_id].error = error
        now = datetime.now(UTC)

        if old_job.attempts < old_job.max_retries:
            # Schedule for retry
            updated_job = Job(
                id=old_job.id,
                job_type=old_job.job_type,
                payload=old_job.payload,
                status=JobStatus.RETRYING,
                priority=old_job.priority,
                attempts=old_job.attempts,
                max_retries=old_job.max_retries,
                created_at=old_job.created_at,
                updated_at=now,
                scheduled_at=old_job.scheduled_at,
                started_at=old_job.started_at,
                completed_at=None,
            )

            self._jobs[job_id] = updated_job

            logger.debug(
                f"Job {job_id} failed (attempt {old_job.attempts}/{old_job.max_retries}), retrying"
            )

            # Re-enqueue with same priority
            priority_job = _PriorityJob(
                sort_priority=-old_job.priority,
                sort_time=now,
                job=updated_job,
            )
            await self._queue.put(priority_job)
        else:
            # Max retries exceeded
            updated_job = Job(
                id=old_job.id,
                job_type=old_job.job_type,
                payload=old_job.payload,
                status=JobStatus.DEAD,
                priority=old_job.priority,
                attempts=old_job.attempts,
                max_retries=old_job.max_retries,
                created_at=old_job.created_at,
                updated_at=now,
                scheduled_at=old_job.scheduled_at,
                started_at=old_job.started_at,
                completed_at=now,
            )

            self._jobs[job_id] = updated_job

            logger.warning(
                f"Job {job_id} failed permanently after {old_job.attempts} attempts: {error}"
            )

            # Persist to database if configured
            if self._persist_history and self._db_factory:
                await self._persist_job(updated_job, error=error)

    def register_handler(
        self,
        job_type: str,
        handler: Callable[[Job], Awaitable[None]],
    ) -> None:
        """Register a handler for a job type.

        Args:
            job_type: The job type to handle
            handler: Async function that processes the job
        """
        self._handlers[job_type] = handler
        logger.debug(f"Registered handler for job type {job_type}")

    def get_handler(self, job_type: str) -> Callable[[Job], Awaitable[None]] | None:
        """Get the registered handler for a job type.

        Args:
            job_type: The job type to look up

        Returns:
            The handler function or None if not registered
        """
        return self._handlers.get(job_type)

    async def get_job(self, job_id: UUID) -> Job | None:
        """Get a job by ID.

        Args:
            job_id: The job ID to look up

        Returns:
            The Job or None if not found
        """
        return self._jobs.get(job_id)

    def queue_size(self) -> int:
        """Get the number of pending jobs in the queue."""
        return self._queue.qsize()

    def get_job_metadata(self, job_id: UUID) -> _JobMetadata | None:
        """Get extended metadata for a job.

        Args:
            job_id: The job ID to look up

        Returns:
            The job metadata or None if not found
        """
        return self._job_metadata.get(job_id)

    async def _persist_job(
        self,
        job: Job,
        result: Any = None,
        error: str | None = None,
    ) -> None:
        """Persist job to JobRecord table for audit trail.

        Args:
            job: The Job object to persist
            result: Optional result data
            error: Optional error message
        """
        if not self._db_factory:
            return

        try:
            from pattern_stack.atoms.jobs.models import JobRecord

            async with self._db_factory() as session:
                record = JobRecord(
                    queue_job_id=job.id,
                    job_type=job.job_type,
                    payload=job.payload,
                    status=job.status.value,
                    priority=job.priority,
                    attempts=job.attempts,
                    max_retries=job.max_retries,
                    started_at=job.started_at,
                    completed_at=job.completed_at,
                    result=result,
                    error=error,
                )
                session.add(record)
                await session.commit()
                logger.debug(f"Persisted job {job.id} to database")
        except Exception as e:
            logger.error(f"Failed to persist job {job.id}: {e}")
