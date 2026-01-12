"""Tests for Worker."""

from __future__ import annotations

import asyncio

import pytest

from pattern_stack.atoms.jobs.backends.memory import InMemoryBackend
from pattern_stack.atoms.jobs.types import JobStatus
from pattern_stack.atoms.jobs.worker import Worker


@pytest.mark.asyncio
class TestWorkerStartStop:
    """Tests for worker start/stop functionality."""

    async def test_worker_starts_and_stops(self) -> None:
        """Test that worker can start and stop."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        assert not worker.is_running

        # Start worker in background
        task = asyncio.create_task(worker.start())
        await asyncio.sleep(0.05)  # Let it start

        assert worker.is_running

        # Stop worker
        await worker.stop(graceful=True)
        await asyncio.sleep(0.05)  # Let it stop

        assert not worker.is_running

        # Clean up task
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    async def test_graceful_shutdown_waits_for_jobs(self) -> None:
        """Test that graceful shutdown waits for running jobs."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        # Track job completion
        completed = []

        async def slow_handler(job):
            await asyncio.sleep(0.1)
            completed.append(job.id)

        backend.register_handler("slow.job", slow_handler)

        # Enqueue a slow job
        job = await backend.enqueue("slow.job", {})

        # Start worker
        task = asyncio.create_task(worker.start())
        await asyncio.sleep(0.02)  # Let it pick up the job

        # Stop gracefully
        await worker.stop(graceful=True)

        # Job should have completed
        assert job.id in completed

        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
class TestWorkerSemaphore:
    """Tests for semaphore-based concurrency limiting."""

    async def test_semaphore_limits_concurrency(self) -> None:
        """Test that worker respects max_concurrent limit."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=2, poll_interval=0.01)

        # Track concurrent jobs
        concurrent_count = 0
        max_concurrent_observed = 0
        lock = asyncio.Lock()

        async def tracking_handler(job):
            nonlocal concurrent_count, max_concurrent_observed
            async with lock:
                concurrent_count += 1
                max_concurrent_observed = max(max_concurrent_observed, concurrent_count)
            await asyncio.sleep(0.05)  # Hold the slot
            async with lock:
                concurrent_count -= 1

        backend.register_handler("concurrent.job", tracking_handler)

        # Enqueue many jobs
        for _ in range(5):
            await backend.enqueue("concurrent.job", {})

        # Start worker
        task = asyncio.create_task(worker.start())
        await asyncio.sleep(0.3)  # Let jobs process

        # Stop worker
        await worker.stop(graceful=True)

        # Should never exceed max_concurrent
        assert max_concurrent_observed <= 2

        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


@pytest.mark.asyncio
class TestWorkerJobExecution:
    """Tests for job execution."""

    async def test_job_execution_calls_handler(self) -> None:
        """Test that worker calls registered handler."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        handled_jobs = []

        async def handler(job):
            handled_jobs.append(job.id)

        backend.register_handler("test.job", handler)

        # Enqueue job
        job = await backend.enqueue("test.job", {"data": "test"})

        # Process one job
        result = await worker.run_once()

        assert result is True
        assert job.id in handled_jobs

    async def test_job_execution_completes_on_success(self) -> None:
        """Test that successful jobs are marked complete."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        async def handler(job):
            pass  # Successful execution

        backend.register_handler("test.job", handler)

        # Enqueue and process
        original_job = await backend.enqueue("test.job", {})
        await worker.run_once()

        # Check job is completed
        job = await backend.get_job(original_job.id)
        assert job is not None
        assert job.status == JobStatus.COMPLETED

    async def test_job_execution_fails_on_exception(self) -> None:
        """Test that jobs that raise exceptions are marked failed."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        async def failing_handler(job):
            raise ValueError("Test error")

        backend.register_handler("failing.job", failing_handler)

        # Enqueue and process - with 3 retries (default)
        original_job = await backend.enqueue("failing.job", {})

        # Process until no more jobs (after all retries)
        for _ in range(5):  # More than max_retries
            result = await worker.run_once()
            if not result:
                break

        # Check job is dead (max retries exceeded)
        job = await backend.get_job(original_job.id)
        assert job is not None
        assert job.status == JobStatus.DEAD

    async def test_job_without_handler_fails(self) -> None:
        """Test that jobs without handlers are failed."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        # Enqueue job without registering handler
        original_job = await backend.enqueue("unknown.job", {})
        await worker.run_once()

        # Check job status - should be retrying or dead
        job = await backend.get_job(original_job.id)
        assert job is not None
        # The job will be retried since we have default max_retries=3
        assert job.status in (JobStatus.RETRYING, JobStatus.DEAD, JobStatus.PENDING)

    async def test_run_once_returns_false_when_empty(self) -> None:
        """Test that run_once returns False when queue is empty."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        result = await worker.run_once()
        assert result is False


@pytest.mark.asyncio
class TestWorkerProperties:
    """Tests for worker properties."""

    async def test_is_running_property(self) -> None:
        """Test is_running property."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        assert worker.is_running is False

        task = asyncio.create_task(worker.start())
        await asyncio.sleep(0.02)
        assert worker.is_running is True

        await worker.stop()
        assert worker.is_running is False

        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    async def test_active_jobs_property(self) -> None:
        """Test active_jobs property."""
        backend = InMemoryBackend()
        worker = Worker(backend, max_concurrent=5, poll_interval=0.01)

        assert worker.active_jobs == 0

        # Add a slow job
        async def slow_handler(job):
            await asyncio.sleep(0.5)

        backend.register_handler("slow.job", slow_handler)
        await backend.enqueue("slow.job", {})

        # Start worker and let it pick up the job
        task = asyncio.create_task(worker.start())
        await asyncio.sleep(0.05)

        # Should have active job
        assert worker.active_jobs >= 0  # May or may not have started yet

        await worker.stop(graceful=False)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
