"""PostgreSQL-backed job queue backend for production use.

This backend stores jobs in the database using the JobRecord model.
It provides:
- Persistent storage (survives restarts)
- Concurrent worker support via SELECT FOR UPDATE SKIP LOCKED
- Full audit trail of job execution

Transaction handling uses explicit commit/rollback rather than context managers
for cleaner control over transaction boundaries in async code with SQLAlchemy 2.0.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError

from pattern_stack.atoms.jobs.models import JobRecord
from pattern_stack.atoms.jobs.types import JobStatus
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from pattern_stack.atoms.jobs.types import JobConfig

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

    Returns JobRecord instances directly (no conversion needed).

    Usage:
        async def get_session():
            async with async_session_maker() as session:
                yield session

        backend = DatabaseBackend(session_factory=get_session)

        # Enqueue a job
        job = await backend.enqueue("my.job.type", {"data": "value"})
        # job.id is populated via RETURNING from INSERT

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
            The created JobRecord with id populated via RETURNING
        """
        now = datetime.now(UTC)

        # Create record - server generates id via server_default
        record = JobRecord(
            job_type=job_type,
            payload=payload,
            status=JobStatus.PENDING.value,
            priority=priority,
            attempts=0,
            max_retries=3,
            created_at=now,
        )

        async with self._session_factory() as session:
            session.add(record)
            await session.flush()  # Get server-generated id via RETURNING
            await session.commit()
            # Refresh to ensure we have all server-generated values
            await session.refresh(record)
            logger.debug(f"Enqueued job {record.id} of type {job_type}")

        return record

    async def dequeue(self) -> JobRecord | None:
        """Get next available job, marking it as RUNNING.

        Uses SELECT FOR UPDATE SKIP LOCKED to safely handle concurrent workers.

        Returns:
            The next available JobRecord or None if queue is empty
        """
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
                new_attempts = (record.attempts or 0) + 1

                await session.execute(
                    update(JobRecord)
                    .where(JobRecord.id == record.id)
                    .values(
                        status=JobStatus.RUNNING.value,
                        started_at=now,
                        attempts=new_attempts,
                        updated_at=now,
                    )
                )
                await session.commit()

                # Update local record object to reflect changes
                # Note: type ignores needed because Column[X] != X at static analysis time
                record.status = JobStatus.RUNNING.value  # type: ignore[assignment]
                record.started_at = now  # type: ignore[assignment]
                record.attempts = new_attempts  # type: ignore[assignment]
                record.updated_at = now  # type: ignore[assignment]

                logger.debug(f"Dequeued job {record.id} of type {record.job_type}")
                return record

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
                    .where(JobRecord.id == job_id)
                    .values(
                        status=JobStatus.COMPLETED.value,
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
                    select(JobRecord).where(JobRecord.id == job_id)
                )
                record = query_result.scalar_one_or_none()

                if not record:
                    logger.warning(f"Attempted to fail unknown job {job_id}")
                    return

                max_retries = record.max_retries or 3
                attempts = record.attempts or 0

                if attempts < max_retries:
                    # Schedule for retry
                    new_status = JobStatus.RETRYING.value
                    completed_at = None
                    logger.debug(
                        f"Job {job_id} failed (attempt {attempts}/{max_retries}), retrying"
                    )
                else:
                    # Max retries exceeded
                    new_status = JobStatus.DEAD.value
                    completed_at = now
                    logger.warning(
                        f"Job {job_id} failed permanently after {attempts} attempts: {error}"
                    )

                await session.execute(
                    update(JobRecord)
                    .where(JobRecord.id == job_id)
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
        """Get a job by ID from the database.

        Args:
            job_id: The job ID to look up

        Returns:
            The JobRecord or None if not found
        """
        async with self._session_factory() as session:
            result = await session.execute(
                select(JobRecord).where(JobRecord.id == job_id)
            )
            return result.scalar_one_or_none()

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
