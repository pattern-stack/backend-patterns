"""Worker for processing jobs from the queue.

Provides a Worker class that processes jobs with configurable concurrency,
graceful shutdown support, and automatic retry handling.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from pattern_stack.atoms.jobs.models import JobRecord
    from pattern_stack.atoms.jobs.protocol import JobQueue

logger = get_logger(__name__)


class Worker:
    """Processes jobs from the queue with concurrency control.

    Features:
    - Semaphore-based concurrency limiting
    - Graceful shutdown support
    - Automatic retry on failure
    - Per-job-type handler dispatch

    Usage:
        queue = InMemoryBackend()
        queue.register_handler("my.job", my_handler)

        worker = Worker(queue, max_concurrent=5)

        # Start processing (blocking)
        await worker.start()

        # Or start in background
        task = asyncio.create_task(worker.start())

        # Graceful shutdown
        await worker.stop(graceful=True)
    """

    def __init__(
        self,
        queue: JobQueue,
        max_concurrent: int = 5,
        poll_interval: float = 0.1,
    ) -> None:
        """Initialize the worker.

        Args:
            queue: The job queue to process jobs from
            max_concurrent: Maximum number of concurrent jobs to process
            poll_interval: Seconds between dequeue attempts when queue is empty
        """
        self._queue = queue
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._poll_interval = poll_interval
        self._running = False
        self._tasks: set[asyncio.Task[None]] = set()
        self._max_concurrent = max_concurrent

    @property
    def is_running(self) -> bool:
        """Check if the worker is currently running."""
        return self._running

    @property
    def active_jobs(self) -> int:
        """Get the number of jobs currently being processed."""
        return len(self._tasks)

    async def start(self) -> None:
        """Start processing jobs.

        This method blocks until stop() is called. Jobs are processed
        concurrently up to the max_concurrent limit.
        """
        if self._running:
            logger.warning("Worker is already running")
            return

        self._running = True
        logger.info(f"Worker started (max_concurrent={self._max_concurrent})")

        while self._running:
            await self._process_next()
            await asyncio.sleep(self._poll_interval)

        logger.info("Worker stopped")

    async def stop(self, graceful: bool = True) -> None:
        """Stop the worker.

        Args:
            graceful: If True, wait for all running jobs to complete.
                     If False, cancel running jobs immediately.
        """
        logger.info(f"Stopping worker (graceful={graceful})")
        self._running = False

        if self._tasks:
            if graceful:
                # Wait for all running jobs to complete
                logger.info(f"Waiting for {len(self._tasks)} jobs to complete...")
                await asyncio.gather(*self._tasks, return_exceptions=True)
            else:
                # Cancel running jobs
                logger.info(f"Cancelling {len(self._tasks)} running jobs...")
                for task in self._tasks:
                    task.cancel()
                await asyncio.gather(*self._tasks, return_exceptions=True)

        self._tasks.clear()

    async def _process_next(self) -> None:
        """Dequeue and process a job with semaphore limiting."""
        # Try to acquire semaphore (non-blocking check)
        if not self._semaphore.locked() or self._semaphore._value > 0:
            # Attempt to dequeue a job
            job = await self._queue.dequeue()
            if job:
                # Create task to process job
                task = asyncio.create_task(self._execute_job(job))
                self._tasks.add(task)
                task.add_done_callback(self._task_done)

    def _task_done(self, task: asyncio.Task[None]) -> None:
        """Callback when a job task completes."""
        self._tasks.discard(task)
        # Check for exceptions
        if not task.cancelled():
            exc = task.exception()
            if exc:
                logger.error(f"Job task raised exception: {exc}")

    async def _execute_job(self, job: JobRecord) -> None:
        """Execute job handler and update status.

        Args:
            job: The JobRecord to execute
        """
        async with self._semaphore:
            # Note: type ignores needed because SQLAlchemy Column[X] != X at static analysis
            handler = self._queue.get_handler(job.job_type)  # type: ignore[arg-type]

            if handler is None:
                logger.warning(f"No handler registered for job type: {job.job_type}")
                await self._queue.fail(
                    job.id,  # type: ignore[arg-type]
                    f"No handler registered for job type: {job.job_type}",
                )
                return

            try:
                logger.debug(f"Executing job {job.id} of type {job.job_type}")
                await handler(job)

                # Complete the job
                await self._queue.complete(job.id, None)  # type: ignore[arg-type]
                logger.debug(f"Job {job.id} completed successfully")

            except Exception as e:
                error_msg = str(e)
                logger.error(f"Job {job.id} failed: {error_msg}")
                await self._queue.fail(job.id, error_msg)  # type: ignore[arg-type]

    async def run_once(self) -> bool:
        """Process a single job and return.

        Useful for testing or manual job processing.

        Returns:
            True if a job was processed, False if queue was empty.
        """
        job = await self._queue.dequeue()
        if job is None:
            return False

        await self._execute_job(job)
        return True
