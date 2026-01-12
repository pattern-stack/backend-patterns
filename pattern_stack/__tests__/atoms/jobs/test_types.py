"""Tests for jobs subsystem types."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from pattern_stack.atoms.jobs.types import Job, JobConfig, JobResult, JobStatus


class TestJobStatus:
    """Tests for JobStatus enum."""

    def test_status_values(self) -> None:
        """Test that all expected status values exist."""
        assert JobStatus.PENDING == "pending"
        assert JobStatus.RUNNING == "running"
        assert JobStatus.COMPLETED == "completed"
        assert JobStatus.FAILED == "failed"
        assert JobStatus.RETRYING == "retrying"
        assert JobStatus.DEAD == "dead"

    def test_status_is_string_enum(self) -> None:
        """Test that JobStatus is a string enum."""
        assert isinstance(JobStatus.PENDING.value, str)
        # str(JobStatus.PENDING) returns the enum member name/value when inheriting from str
        assert JobStatus.PENDING.value == "pending"


class TestJob:
    """Tests for Job dataclass."""

    def test_job_creation_minimal(self) -> None:
        """Test creating a job with minimal arguments."""
        from uuid import uuid4

        job_id = uuid4()
        job = Job(
            id=job_id,
            job_type="test.job",
            payload={"key": "value"},
        )

        assert job.id == job_id
        assert job.job_type == "test.job"
        assert job.payload == {"key": "value"}
        assert job.status == JobStatus.PENDING
        assert job.priority == 0
        assert job.attempts == 0
        assert job.max_retries == 3

    def test_job_creation_full(self) -> None:
        """Test creating a job with all arguments."""
        from uuid import uuid4

        job_id = uuid4()
        now = datetime.now(UTC)
        job = Job(
            id=job_id,
            job_type="test.job",
            payload={"data": 123},
            status=JobStatus.RUNNING,
            priority=5,
            attempts=2,
            max_retries=5,
            created_at=now,
            started_at=now,
        )

        assert job.id == job_id
        assert job.job_type == "test.job"
        assert job.payload == {"data": 123}
        assert job.status == JobStatus.RUNNING
        assert job.priority == 5
        assert job.attempts == 2
        assert job.max_retries == 5
        assert job.created_at == now
        assert job.started_at == now

    def test_job_defaults(self) -> None:
        """Test that Job has sensible defaults."""
        from uuid import uuid4

        job = Job(id=uuid4(), job_type="test", payload={})

        assert job.status == JobStatus.PENDING
        assert job.priority == 0
        assert job.attempts == 0
        assert job.max_retries == 3
        assert job.scheduled_at is None
        assert job.started_at is None
        assert job.completed_at is None


class TestJobConfig:
    """Tests for JobConfig dataclass."""

    def test_config_defaults(self) -> None:
        """Test that JobConfig has sensible defaults."""
        config = JobConfig()

        assert config.backend == "memory"
        assert config.max_concurrent == 5
        assert config.poll_interval == 1.0

    def test_config_custom_values(self) -> None:
        """Test creating config with custom values."""
        config = JobConfig(
            backend="database",
            max_concurrent=20,
            poll_interval=0.5,
        )

        assert config.backend == "database"
        assert config.max_concurrent == 20
        assert config.poll_interval == 0.5


class TestJobResult:
    """Tests for JobResult dataclass."""

    def test_result_success(self) -> None:
        """Test creating a successful result."""
        result = JobResult(
            success=True,
            result={"output": "data"},
        )

        assert result.success is True
        assert result.result == {"output": "data"}
        assert result.error is None

    def test_result_failure(self) -> None:
        """Test creating a failure result."""
        result = JobResult(
            success=False,
            error="Something went wrong",
        )

        assert result.success is False
        assert result.result is None
        assert result.error == "Something went wrong"

    def test_result_defaults(self) -> None:
        """Test that JobResult has sensible defaults."""
        result = JobResult(success=True)

        assert result.success is True
        assert result.result is None
        assert result.error is None
