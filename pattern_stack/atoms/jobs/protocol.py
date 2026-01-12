"""Protocol definitions for jobs subsystem.

Defines the JobQueue protocol that all backends must implement.
Uses typing.Protocol for structural subtyping.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable
    from uuid import UUID

    from pattern_stack.atoms.jobs.models import JobRecord


@runtime_checkable
class JobQueue(Protocol):
    """Pattern Stack's opinion on job queues.

    Defines the contract that all backends must implement.
    IntegrationService and other services depend on this protocol,
    not specific implementations.

    This protocol uses structural subtyping - any class that implements
    these methods is considered a valid JobQueue, regardless of inheritance.

    The @runtime_checkable decorator allows isinstance() checks for protocol
    compliance, useful for testing and validation.
    """

    async def enqueue(
        self,
        job_type: str,
        payload: dict[str, Any],
        priority: int = 0,
    ) -> JobRecord:
        """Submit a job to the queue.

        Args:
            job_type: Type identifier for the job (e.g., "integration.sync_outbound")
            payload: Job-specific data to be processed
            priority: Higher priority jobs are processed first (default: 0)

        Returns:
            The created JobRecord instance with id populated.
        """
        ...

    async def dequeue(self) -> JobRecord | None:
        """Get the next available job from the queue.

        Returns the highest priority pending job, or None if the queue is empty.
        The returned job should have its status set to RUNNING.

        Returns:
            The next JobRecord to process, or None if queue is empty.
        """
        ...

    async def complete(
        self, job_id: UUID, result: dict[str, Any] | None = None
    ) -> None:
        """Mark a job as successfully completed.

        Args:
            job_id: ID of the job to complete
            result: Optional result data from job execution
        """
        ...

    async def fail(self, job_id: UUID, error: str) -> None:
        """Mark a job as failed.

        The job will be transitioned to FAILED, RETRYING, or DEAD status
        depending on the retry count and max_retries configuration.

        Args:
            job_id: ID of the job that failed
            error: Error message describing the failure
        """
        ...

    def register_handler(
        self,
        job_type: str,
        handler: Callable[[JobRecord], Awaitable[None]],
    ) -> None:
        """Register a handler for a job type.

        Handlers are async callables that process jobs of a specific type.
        When a job is dequeued, the appropriate handler is invoked.

        Args:
            job_type: Type identifier to match against JobRecord.job_type
            handler: Async callable that processes jobs of this type
        """
        ...

    def get_handler(
        self,
        job_type: str,
    ) -> Callable[[JobRecord], Awaitable[None]] | None:
        """Get the registered handler for a job type.

        Args:
            job_type: Type of job

        Returns:
            Handler function or None if not registered
        """
        ...

    async def get_job(self, job_id: UUID) -> JobRecord | None:
        """Get a job by its ID.

        Args:
            job_id: ID of the job to retrieve

        Returns:
            The JobRecord if found, None otherwise.
        """
        ...
