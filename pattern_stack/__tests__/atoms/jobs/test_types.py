"""Tests for jobs subsystem types."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.jobs.types import JobConfig, JobResult, JobStatus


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
        assert JobStatus.PENDING.value == "pending"

    def test_status_comparison(self) -> None:
        """Test that JobStatus can be compared to strings."""
        assert JobStatus.PENDING == "pending"
        assert JobStatus.RUNNING == "running"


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


class TestJobRecord:
    """Tests for JobRecord model."""

    def test_job_record_creation(self) -> None:
        """Test creating a JobRecord with minimal arguments."""
        from uuid import uuid4

        from pattern_stack.atoms.jobs.models import JobRecord

        job_id = uuid4()
        job = JobRecord(
            id=job_id,
            job_type="test.job",
            payload={"key": "value"},
            status="pending",
        )

        assert job.id == job_id
        assert job.job_type == "test.job"
        assert job.payload == {"key": "value"}
        assert job.status == "pending"

    def test_job_record_defaults(self) -> None:
        """Test that JobRecord has sensible column defaults."""
        from uuid import uuid4

        from pattern_stack.atoms.jobs.models import JobRecord

        # When created without all values, some have defaults
        job = JobRecord(
            id=uuid4(),
            job_type="test.job",
            payload={},
        )

        # These should have Python-side defaults or be None
        assert job.priority is None or job.priority == 0
        assert job.attempts is None or job.attempts == 0
        assert job.max_retries is None or job.max_retries == 3

    def test_job_record_repr(self) -> None:
        """Test JobRecord string representation."""
        from uuid import uuid4

        from pattern_stack.atoms.jobs.models import JobRecord

        job = JobRecord(
            id=uuid4(),
            job_type="test.job",
            payload={},
            status="pending",
            attempts=1,
        )

        repr_str = repr(job)
        assert "JobRecord" in repr_str
        assert "test.job" in repr_str
        assert "pending" in repr_str
