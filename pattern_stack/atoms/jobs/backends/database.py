"""PostgreSQL-backed job queue backend for production use.

This backend stores jobs in the database using the JobRecord model.
It provides:
- Persistent storage (survives restarts)
- Concurrent worker support via SELECT FOR UPDATE SKIP LOCKED
- Full audit trail of job execution
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError

from pattern_stack.atoms.jobs.models import JobRecord
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from sqlalchemy.ext.asyncio import AsyncSession

    from pattern_stack.atoms.jobs.types import Job, JobConfig

logger = get_logger(__name__)


class DatabaseBackend:
    """PostgreSQL-backed job queue for production.

    Features:
    - Persistent (survives restarts)
    - Uses existing Pattern Stack database
    - Supports multiple workers via SELECT FOR UPDATE SKIP LOCKED
    - Good for most production workloads

    The backend uses PostgreSQL's FOR UPDATE SKIP LOCKED feature to ensure
    that multiple workers can safely dequeue jobs without conflicts.

    Usage:
        async def get_session():
            async with async_session_maker() as session:
                yield session

        backend = DatabaseBackend(session_factory=get_session)

        # Enqueue a job
        job_id = await backend.enqueue("my.job.type", {"data": "value"})

        # Process jobs
        job = await backend.dequeue()
        if job:
            # Process...
            await backend.complete(job.id)
    """

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        config: JobConfig | None = None,
    ) -> None:
        """Initialize the database backend.

        Args:
            session_factory: Factory to create database sessions
            config: Optional job configuration
        """
        self._session_factory = session_factory
        self._config = config
        self._handlers: dict[str, Callable[[Job], Awaitable[None]]] = {}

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
        from pattern_stack.atoms.jobs.types import Job, JobStatus

        job_id = uuid4()
        now = datetime.now(UTC)

        record = JobRecord(
            queue_job_id=job_id,
            job_type=job_type,
            payload=payload,
            status="pending",
            priority=priority,
            attempts=0,
            max_retries=3,
            created_at=now,
        )

        async with self._session_factory() as session:
            session.add(record)
            await session.commit()
            logger.debug(f"Enqueued job {job_id} of type {job_type}")

        # Return Job dataclass
        return Job(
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

    async def dequeue(self) -> Job | None:
        """Get next available job, marking it as RUNNING.

        Uses SELECT FOR UPDATE SKIP LOCKED to safely handle concurrent workers.

        Returns:
            The next available Job or None if queue is empty
        """
        from pattern_stack.atoms.jobs.types import Job, JobStatus

        async with self._session_factory() as session:
            try:
                # Build query for pending jobs, ordered by priority (desc) and created_at (asc)
                query = (
                    select(JobRecord)
                    .where(JobRecord.status.in_(["pending", "retrying"]))
                    .order_by(JobRecord.priority.desc(), JobRecord.created_at.asc())
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )

                result = await session.execute(query)
                record = result.scalar_one_or_none()

                if not record:
                    return None

                # Update to running status
                now = datetime.now(UTC)
                # Cast to int since record.attempts is runtime-resolved by SQLAlchemy
                new_attempts: int = int(record.attempts) + 1
                await session.execute(
                    update(JobRecord)
                    .where(JobRecord.id == record.id)
                    .values(
                        status="running",
                        started_at=now,
                        attempts=new_attempts,
                        updated_at=now,
                    )
                )
                await session.commit()

                # Convert to Job dataclass
                # Note: SQLAlchemy Column values resolve to actual types at runtime
                job = Job(
                    id=record.queue_job_id,  # type: ignore[arg-type]
                    job_type=record.job_type,  # type: ignore[arg-type]
                    payload=record.payload,  # type: ignore[arg-type]
                    status=JobStatus.RUNNING,
                    priority=record.priority,  # type: ignore[arg-type]
                    attempts=new_attempts,
                    max_retries=record.max_retries,  # type: ignore[arg-type]
                    created_at=record.created_at,  # type: ignore[arg-type]
                    updated_at=now,
                    started_at=now,
                )

                logger.debug(f"Dequeued job {job.id} of type {job.job_type}")
                return job

            except SQLAlchemyError as e:
                logger.error(f"Error dequeuing job: {e}")
                await session.rollback()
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
        now = datetime.now(UTC)

        async with self._session_factory() as session:
            try:
                await session.execute(
                    update(JobRecord)
                    .where(JobRecord.queue_job_id == job_id)
                    .values(
                        status="completed",
                        completed_at=now,
                        updated_at=now,
                        result=result,
                    )
                )
                await session.commit()
                logger.debug(f"Completed job {job_id}")

            except SQLAlchemyError as e:
                logger.error(f"Error completing job {job_id}: {e}")
                await session.rollback()

    async def fail(
        self,
        job_id: UUID,
        error: str,
    ) -> None:
        """Mark job as failed.

        If attempts < max_retries, the job will transition to RETRYING and
        be picked up again. Otherwise it will be marked as DEAD.

        Args:
            job_id: The job ID that failed
            error: Error message
        """
        now = datetime.now(UTC)

        async with self._session_factory() as session:
            try:
                # Get current job state
                query_result = await session.execute(
                    select(JobRecord).where(JobRecord.queue_job_id == job_id)
                )
                record = query_result.scalar_one_or_none()

                if not record:
                    logger.warning(f"Attempted to fail unknown job {job_id}")
                    return

                if record.attempts < record.max_retries:
                    # Schedule for retry
                    new_status = "retrying"
                    completed_at = None
                    logger.debug(
                        f"Job {job_id} failed (attempt {record.attempts}/{record.max_retries}), retrying"
                    )
                else:
                    # Max retries exceeded
                    new_status = "dead"
                    completed_at = now
                    logger.warning(
                        f"Job {job_id} failed permanently after {record.attempts} attempts: {error}"
                    )

                await session.execute(
                    update(JobRecord)
                    .where(JobRecord.queue_job_id == job_id)
                    .values(
                        status=new_status,
                        error=error,
                        updated_at=now,
                        completed_at=completed_at,
                    )
                )
                await session.commit()

            except SQLAlchemyError as e:
                logger.error(f"Error failing job {job_id}: {e}")
                await session.rollback()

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
        """Get a job by ID from the database.

        Args:
            job_id: The job ID to look up

        Returns:
            The Job or None if not found
        """
        from pattern_stack.atoms.jobs.types import Job, JobStatus

        async with self._session_factory() as session:
            result = await session.execute(
                select(JobRecord).where(JobRecord.queue_job_id == job_id)
            )
            record = result.scalar_one_or_none()

            if not record:
                return None

            # Note: SQLAlchemy Column values resolve to actual types at runtime
            return Job(
                id=record.queue_job_id,  # type: ignore[arg-type]
                job_type=record.job_type,  # type: ignore[arg-type]
                payload=record.payload,  # type: ignore[arg-type]
                status=JobStatus(record.status),
                priority=record.priority,  # type: ignore[arg-type]
                attempts=record.attempts,  # type: ignore[arg-type]
                max_retries=record.max_retries,  # type: ignore[arg-type]
                created_at=record.created_at,  # type: ignore[arg-type]
                updated_at=record.updated_at or record.created_at,  # type: ignore[arg-type]
                started_at=record.started_at,  # type: ignore[arg-type]
                completed_at=record.completed_at,  # type: ignore[arg-type]
            )

    async def queue_size(self) -> int:
        """Get the number of pending jobs in the queue."""
        from sqlalchemy import func

        async with self._session_factory() as session:
            result = await session.execute(
                select(func.count())
                .select_from(JobRecord)
                .where(JobRecord.status.in_(["pending", "retrying"]))
            )
            return result.scalar() or 0

    async def cleanup_completed(
        self,
        older_than_days: int = 7,
    ) -> int:
        """Remove completed jobs older than specified days.

        Args:
            older_than_days: Delete jobs completed more than this many days ago

        Returns:
            Number of jobs deleted
        """
        from datetime import timedelta

        from sqlalchemy import delete, func

        cutoff = datetime.now(UTC) - timedelta(days=older_than_days)

        async with self._session_factory() as session:
            try:
                # Count first
                count_result = await session.execute(
                    select(func.count())
                    .select_from(JobRecord)
                    .where(JobRecord.status == "completed")
                    .where(JobRecord.completed_at < cutoff)
                )
                count = count_result.scalar() or 0

                # Delete
                await session.execute(
                    delete(JobRecord)
                    .where(JobRecord.status == "completed")
                    .where(JobRecord.completed_at < cutoff)
                )
                await session.commit()

                logger.info(
                    f"Cleaned up {count} completed jobs older than {older_than_days} days"
                )
                return count

            except SQLAlchemyError as e:
                logger.error(f"Error cleaning up completed jobs: {e}")
                await session.rollback()
                return 0
