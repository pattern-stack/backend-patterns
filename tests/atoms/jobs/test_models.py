"""Test suite for job models.

Following TDD approach for HOOP-69.
"""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from pattern_stack.atoms.data.mixins import TimestampMixin
from pattern_stack.atoms.jobs.enums import JobStatus, JobType
from pattern_stack.atoms.jobs.models import Job


class TestJobModel:
    """Test cases for Job model."""

    def test_job_model_attributes(self):
        """Test Job model has all required attributes."""
        # Check table name
        assert Job.__tablename__ == "jobs"

        # Check columns exist
        assert hasattr(Job, "id")
        assert hasattr(Job, "type")
        assert hasattr(Job, "status")
        assert hasattr(Job, "priority")
        assert hasattr(Job, "created_by_id")
        assert hasattr(Job, "payload")
        assert hasattr(Job, "result")
        assert hasattr(Job, "error")
        assert hasattr(Job, "started_at")
        assert hasattr(Job, "completed_at")
        assert hasattr(Job, "attempts")
        assert hasattr(Job, "max_attempts")
        assert hasattr(Job, "scheduled_at")
        assert hasattr(Job, "job_metadata")

    def test_job_inherits_from_timestamp_mixin(self):
        """Test Job model inherits from TimestampMixin."""
        assert issubclass(Job, TimestampMixin)
        assert hasattr(Job, "created_at")
        assert hasattr(Job, "updated_at")

    def test_job_column_types(self):
        """Test Job model column types."""
        # Test id is UUID (SQLite shows as CHAR(32))
        assert str(Job.id.type) in ["UUID", "CHAR(32)"]

        # Test enums
        assert hasattr(Job.type.type, "enum_class")
        assert Job.type.type.enum_class == JobType
        assert hasattr(Job.status.type, "enum_class")
        assert Job.status.type.enum_class == JobStatus

        # Test JSON columns
        assert str(Job.payload.type) == "JSON"
        assert str(Job.result.type) == "JSON"
        assert str(Job.job_metadata.type) == "JSON"

    def test_job_defaults(self):
        """Test Job model default values are configured correctly."""
        # Check column defaults are set correctly
        assert Job.status.default.arg == JobStatus.PENDING
        assert Job.priority.default.arg == 5
        assert Job.attempts.default.arg == 0
        assert Job.max_attempts.default.arg == 3
        # For callable defaults, check they're the dict constructor
        assert Job.payload.default.arg.__name__ == "dict"
        assert Job.job_metadata.default.arg.__name__ == "dict"

    def test_job_string_representation(self):
        """Test Job model string representation."""
        job_id = uuid.uuid4()
        job = Job(
            id=job_id,
            type=JobType.DATA_IMPORT,
            status=JobStatus.RUNNING,
            created_by_id=uuid.uuid4(),
        )

        expected = (
            f"<Job {job_id}: {JobType.DATA_IMPORT.value} - {JobStatus.RUNNING.value}>"
        )
        assert str(job) == expected


@pytest.mark.unit  # Using SQLite in-memory
@pytest.mark.asyncio
class TestJobModelIntegration:
    """Integration tests for Job model."""

    async def test_create_job(self, async_session):
        """Test creating a job in the database."""
        user_id = uuid.uuid4()
        job = Job(
            type=JobType.DATA_IMPORT,
            created_by_id=user_id,
            payload={"file": "data.csv"},
            priority=8,
        )

        async_session.add(job)
        await async_session.commit()
        await async_session.refresh(job)

        assert job.id is not None
        assert job.type == JobType.DATA_IMPORT
        assert job.status == JobStatus.PENDING
        assert job.created_by_id == user_id
        assert job.payload == {"file": "data.csv"}
        assert job.priority == 8
        assert job.created_at is not None
        assert job.updated_at is not None

    async def test_update_job_status(self, async_session):
        """Test updating job status."""
        job = Job(
            type=JobType.CALCULATION,
            created_by_id=uuid.uuid4(),
        )
        async_session.add(job)
        await async_session.commit()

        # Start the job
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(UTC)
        job.attempts = 1
        await async_session.commit()
        await async_session.refresh(job)

        assert job.status == JobStatus.RUNNING
        assert job.started_at is not None
        assert job.attempts == 1

        # Complete the job
        job.status = JobStatus.COMPLETED
        job.completed_at = datetime.now(UTC)
        job.result = {"calculation": 42}
        await async_session.commit()
        await async_session.refresh(job)

        assert job.status == JobStatus.COMPLETED
        assert job.completed_at is not None
        assert job.result == {"calculation": 42}

    async def test_job_with_error(self, async_session):
        """Test job with error information."""
        job = Job(
            type=JobType.EMAIL_NOTIFICATION,
            created_by_id=uuid.uuid4(),
            payload={"to": "user@example.com"},
        )
        async_session.add(job)
        await async_session.commit()

        # Fail the job
        job.status = JobStatus.FAILED
        job.error = "SMTP connection failed"
        job.attempts = 3
        await async_session.commit()
        await async_session.refresh(job)

        assert job.status == JobStatus.FAILED
        assert job.error == "SMTP connection failed"
        assert job.attempts == 3

    async def test_scheduled_job(self, async_session):
        """Test creating a scheduled job."""
        future_time = datetime.now(UTC) + timedelta(hours=1)

        job = Job(
            type=JobType.CLEANUP,
            created_by_id=uuid.uuid4(),
            scheduled_at=future_time,
            job_metadata={"target": "old_files", "days": 30},
        )
        async_session.add(job)
        await async_session.commit()
        await async_session.refresh(job)

        # Compare timestamps, allowing for timezone differences
        assert job.scheduled_at.replace(tzinfo=UTC) == future_time
        assert job.job_metadata == {"target": "old_files", "days": 30}

    async def test_query_jobs_by_status(self, async_session):
        """Test querying jobs by status."""
        user_id = uuid.uuid4()

        # Create jobs with different statuses
        pending_job = Job(
            type=JobType.SYNC, created_by_id=user_id, status=JobStatus.PENDING
        )
        running_job = Job(
            type=JobType.SYNC, created_by_id=user_id, status=JobStatus.RUNNING
        )
        completed_job = Job(
            type=JobType.SYNC, created_by_id=user_id, status=JobStatus.COMPLETED
        )

        async_session.add_all([pending_job, running_job, completed_job])
        await async_session.commit()

        # Query pending jobs
        stmt = select(Job).where(Job.status == JobStatus.PENDING)
        result = await async_session.execute(stmt)
        pending_jobs = result.scalars().all()

        assert len(pending_jobs) == 1
        assert pending_jobs[0].id == pending_job.id

    async def test_job_priority_ordering(self, async_session):
        """Test querying jobs ordered by priority."""
        user_id = uuid.uuid4()

        # Create jobs with different priorities
        low_priority = Job(
            type=JobType.REPORT_GENERATION, created_by_id=user_id, priority=1
        )
        medium_priority = Job(
            type=JobType.REPORT_GENERATION, created_by_id=user_id, priority=5
        )
        high_priority = Job(
            type=JobType.REPORT_GENERATION, created_by_id=user_id, priority=10
        )

        async_session.add_all([medium_priority, low_priority, high_priority])
        await async_session.commit()

        # Query jobs ordered by priority (highest first)
        stmt = select(Job).order_by(Job.priority.desc())
        result = await async_session.execute(stmt)
        jobs = result.scalars().all()

        assert len(jobs) == 3
        assert jobs[0].priority == 10
        assert jobs[1].priority == 5
        assert jobs[2].priority == 1
