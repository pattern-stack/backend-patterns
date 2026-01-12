"""Tests for InMemoryBackend."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.jobs.backends.memory import InMemoryBackend
from pattern_stack.atoms.jobs.types import JobStatus


@pytest.mark.asyncio
class TestInMemoryBackendEnqueue:
    """Tests for enqueue functionality."""

    async def test_enqueue_creates_job(self) -> None:
        """Test that enqueue creates a job and returns Job object."""
        backend = InMemoryBackend()

        job = await backend.enqueue(
            job_type="test.job",
            payload={"key": "value"},
        )

        assert job is not None
        assert job.id is not None
        stored_job = await backend.get_job(job.id)
        assert stored_job is not None
        assert stored_job.job_type == "test.job"
        assert stored_job.payload == {"key": "value"}
        assert stored_job.status == JobStatus.PENDING

    async def test_enqueue_with_priority(self) -> None:
        """Test that enqueue respects priority."""
        backend = InMemoryBackend()

        job = await backend.enqueue(
            job_type="test.job",
            payload={},
            priority=10,
        )

        stored_job = await backend.get_job(job.id)
        assert stored_job is not None
        assert stored_job.priority == 10

    async def test_enqueue_default_max_retries(self) -> None:
        """Test that enqueue uses default max_retries."""
        backend = InMemoryBackend()

        job = await backend.enqueue(
            job_type="test.job",
            payload={},
        )

        stored_job = await backend.get_job(job.id)
        assert stored_job is not None
        assert stored_job.max_retries == 3  # Default value


@pytest.mark.asyncio
class TestInMemoryBackendDequeue:
    """Tests for dequeue functionality."""

    async def test_dequeue_returns_highest_priority(self) -> None:
        """Test that dequeue returns highest priority job first."""
        backend = InMemoryBackend()

        # Enqueue low priority job first
        await backend.enqueue("low", {}, priority=1)
        # Enqueue high priority job second
        high_job = await backend.enqueue("high", {}, priority=10)

        # Should get high priority job first
        job = await backend.dequeue()
        assert job is not None
        assert job.id == high_job.id
        assert job.job_type == "high"

    async def test_dequeue_returns_none_when_empty(self) -> None:
        """Test that dequeue returns None when queue is empty."""
        backend = InMemoryBackend()

        job = await backend.dequeue()
        assert job is None

    async def test_dequeue_marks_job_running(self) -> None:
        """Test that dequeue marks job as RUNNING."""
        backend = InMemoryBackend()

        await backend.enqueue("test", {})
        job = await backend.dequeue()

        assert job is not None
        assert job.status == JobStatus.RUNNING
        assert job.started_at is not None
        assert job.attempts == 1

    async def test_dequeue_increments_attempts(self) -> None:
        """Test that dequeue increments attempts counter on retry."""
        backend = InMemoryBackend()

        await backend.enqueue("test", {})

        # First dequeue
        job = await backend.dequeue()
        assert job is not None
        assert job.attempts == 1

        # Fail and retry
        await backend.fail(job.id, "error")

        # Second dequeue
        job = await backend.dequeue()
        assert job is not None
        assert job.attempts == 2


@pytest.mark.asyncio
class TestInMemoryBackendComplete:
    """Tests for complete functionality."""

    async def test_complete_updates_status(self) -> None:
        """Test that complete updates job status."""
        backend = InMemoryBackend()

        await backend.enqueue("test", {})
        job = await backend.dequeue()
        assert job is not None

        await backend.complete(job.id, {"result": "success"})

        completed_job = await backend.get_job(job.id)
        assert completed_job is not None
        assert completed_job.status == JobStatus.COMPLETED
        assert completed_job.completed_at is not None

    async def test_complete_unknown_job(self) -> None:
        """Test that completing unknown job doesn't raise."""
        from uuid import uuid4

        backend = InMemoryBackend()
        # Should not raise
        await backend.complete(uuid4(), None)


@pytest.mark.asyncio
class TestInMemoryBackendFail:
    """Tests for fail functionality."""

    async def test_fail_schedules_retry_when_under_max_retries(self) -> None:
        """Test that fail schedules retry when under max_retries."""
        backend = InMemoryBackend()

        await backend.enqueue("test", {})
        job = await backend.dequeue()
        assert job is not None
        assert job.attempts == 1

        # Fail with retry
        await backend.fail(job.id, "error")

        # Job should be re-queued
        retry_job = await backend.dequeue()
        assert retry_job is not None
        assert retry_job.id == job.id
        assert retry_job.attempts == 2

    async def test_fail_marks_dead_after_max_retries(self) -> None:
        """Test that fail marks job as DEAD after max_retries."""
        backend = InMemoryBackend()

        # Create job with max_retries=1
        # Note: The backend has default max_retries=3, we need to work with that
        original_job = await backend.enqueue("test", {})

        # First attempt
        job = await backend.dequeue()
        assert job is not None
        assert job.attempts == 1
        await backend.fail(job.id, "error 1")

        # Second attempt
        job = await backend.dequeue()
        assert job is not None
        assert job.attempts == 2
        await backend.fail(job.id, "error 2")

        # Third attempt
        job = await backend.dequeue()
        assert job is not None
        assert job.attempts == 3
        await backend.fail(job.id, "error 3")

        # Now it should be DEAD (attempts >= max_retries of 3)
        dead_job = await backend.get_job(original_job.id)
        assert dead_job is not None
        assert dead_job.status == JobStatus.DEAD


@pytest.mark.asyncio
class TestInMemoryBackendHandlers:
    """Tests for handler registration."""

    async def test_register_handler(self) -> None:
        """Test that handlers can be registered."""
        backend = InMemoryBackend()

        async def handler(job):
            pass

        backend.register_handler("test.job", handler)

        retrieved = backend.get_handler("test.job")
        assert retrieved is handler

    async def test_get_handler_returns_none_for_unknown(self) -> None:
        """Test that get_handler returns None for unknown job types."""
        backend = InMemoryBackend()

        handler = backend.get_handler("unknown.job")
        assert handler is None


@pytest.mark.asyncio
class TestInMemoryBackendQueueSize:
    """Tests for queue size tracking."""

    async def test_queue_size(self) -> None:
        """Test that queue_size returns correct count."""
        backend = InMemoryBackend()

        assert backend.queue_size() == 0

        await backend.enqueue("test", {})
        assert backend.queue_size() == 1

        await backend.enqueue("test", {})
        assert backend.queue_size() == 2

        await backend.dequeue()
        assert backend.queue_size() == 1
