"""Fixtures for jobs subsystem tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from pattern_stack.atoms.jobs import reset_jobs
from pattern_stack.atoms.jobs.backends.memory import InMemoryBackend
from pattern_stack.atoms.jobs.types import JobConfig

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


@pytest.fixture
def job_config() -> JobConfig:
    """Default job configuration for tests."""
    return JobConfig(
        backend="memory",
        max_concurrent=5,
        poll_interval=0.01,
    )


@pytest.fixture
def memory_backend(job_config: JobConfig) -> InMemoryBackend:
    """Create a fresh in-memory backend for each test."""
    return InMemoryBackend(config=job_config)


@pytest.fixture(autouse=True)
def reset_jobs_singleton() -> AsyncGenerator[None, None]:
    """Reset the jobs singleton before and after each test."""
    reset_jobs()
    yield
    reset_jobs()


@pytest.fixture
async def sample_handler():
    """A sample job handler for testing."""
    results: list[dict] = []

    async def handler(job):
        results.append({"job_id": str(job.id), "payload": job.payload})
        return None

    handler.results = results  # type: ignore
    return handler


@pytest.fixture
async def failing_handler():
    """A handler that always fails."""

    async def handler(job):
        raise ValueError("Intentional test failure")

    return handler
