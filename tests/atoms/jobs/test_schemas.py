"""Test suite for job schemas.

Following TDD approach for HOOP-69.
"""

import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.jobs.enums import JobStatus, JobType
from pattern_stack.atoms.jobs.schemas import (
    JobCreate,
    JobFilter,
    JobOutput,
    JobUpdate,
)


class TestJobCreate:
    """Test cases for JobCreate schema."""

    def test_job_create_minimal(self):
        """Test creating JobCreate with minimal fields."""
        data = {
            "type": JobType.DATA_IMPORT,
            "created_by_id": str(uuid.uuid4()),
        }
        job = JobCreate(**data)

        assert job.type == JobType.DATA_IMPORT
        assert job.created_by_id == uuid.UUID(data["created_by_id"])
        assert job.priority == 5  # default
        assert job.max_attempts == 3  # default
        assert job.payload == {}  # default
        assert job.metadata == {}  # default
        assert job.scheduled_at is None

    def test_job_create_full(self):
        """Test creating JobCreate with all fields."""
        created_by_id = uuid.uuid4()
        scheduled_time = datetime.now(UTC)

        data = {
            "type": JobType.EMAIL_NOTIFICATION,
            "created_by_id": str(created_by_id),
            "priority": 8,
            "max_attempts": 5,
            "payload": {"to": "user@example.com", "subject": "Test"},
            "metadata": {"template": "welcome"},
            "scheduled_at": scheduled_time.isoformat(),
        }
        job = JobCreate(**data)

        assert job.type == JobType.EMAIL_NOTIFICATION
        assert job.created_by_id == created_by_id
        assert job.priority == 8
        assert job.max_attempts == 5
        assert job.payload == {"to": "user@example.com", "subject": "Test"}
        assert job.metadata == {"template": "welcome"}
        assert job.scheduled_at == scheduled_time

    def test_job_create_validation(self):
        """Test JobCreate validation."""
        # Missing required fields
        with pytest.raises(ValidationError) as exc_info:
            JobCreate()
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("type",) for e in errors)
        assert any(e["loc"] == ("created_by_id",) for e in errors)

        # Invalid priority
        with pytest.raises(ValidationError) as exc_info:
            JobCreate(
                type=JobType.SYNC,
                created_by_id=str(uuid.uuid4()),
                priority=11,  # max is 10
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("priority",) for e in errors)

        # Invalid priority (too low)
        with pytest.raises(ValidationError) as exc_info:
            JobCreate(
                type=JobType.SYNC,
                created_by_id=str(uuid.uuid4()),
                priority=0,  # min is 1
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("priority",) for e in errors)

    def test_job_create_enum_from_string(self):
        """Test JobCreate accepts enum values as strings."""
        data = {
            "type": "data_import",  # string instead of enum
            "created_by_id": str(uuid.uuid4()),
        }
        job = JobCreate(**data)
        assert job.type == JobType.DATA_IMPORT


class TestJobUpdate:
    """Test cases for JobUpdate schema."""

    def test_job_update_empty(self):
        """Test JobUpdate with no fields."""
        update = JobUpdate()
        assert update.status is None
        assert update.priority is None
        assert update.payload is None
        assert update.result is None
        assert update.error is None
        assert update.attempts is None
        assert update.started_at is None
        assert update.completed_at is None
        assert update.metadata is None

    def test_job_update_status_change(self):
        """Test JobUpdate for status change."""
        update = JobUpdate(
            status=JobStatus.RUNNING,
            started_at=datetime.now(UTC),
            attempts=1,
        )
        assert update.status == JobStatus.RUNNING
        assert update.started_at is not None
        assert update.attempts == 1

    def test_job_update_completion(self):
        """Test JobUpdate for job completion."""
        completed_time = datetime.now(UTC)
        update = JobUpdate(
            status=JobStatus.COMPLETED,
            completed_at=completed_time,
            result={"processed": 100, "failed": 0},
        )
        assert update.status == JobStatus.COMPLETED
        assert update.completed_at == completed_time
        assert update.result == {"processed": 100, "failed": 0}

    def test_job_update_failure(self):
        """Test JobUpdate for job failure."""
        update = JobUpdate(
            status=JobStatus.FAILED,
            error="Connection timeout",
            attempts=3,
        )
        assert update.status == JobStatus.FAILED
        assert update.error == "Connection timeout"
        assert update.attempts == 3

    def test_job_update_dict_exclude_unset(self):
        """Test JobUpdate dict export excludes unset fields."""
        update = JobUpdate(status=JobStatus.CANCELLED)
        update_dict = update.model_dump(exclude_unset=True)

        assert update_dict == {"status": JobStatus.CANCELLED}
        assert "priority" not in update_dict
        assert "payload" not in update_dict


class TestJobOutput:
    """Test cases for JobOutput schema."""

    def test_job_output_minimal(self):
        """Test JobOutput with minimal fields."""
        job_id = uuid.uuid4()
        created_by_id = uuid.uuid4()
        now = datetime.now(UTC)

        data = {
            "id": str(job_id),
            "type": JobType.CALCULATION,
            "status": JobStatus.PENDING,
            "priority": 5,
            "created_by_id": str(created_by_id),
            "payload": {},
            "attempts": 0,
            "max_attempts": 3,
            "metadata": {},
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }
        output = JobOutput(**data)

        assert output.id == job_id
        assert output.type == JobType.CALCULATION
        assert output.status == JobStatus.PENDING
        assert output.created_by_id == created_by_id
        assert output.result is None
        assert output.error is None
        assert output.started_at is None
        assert output.completed_at is None

    def test_job_output_complete(self):
        """Test JobOutput with all fields."""
        job_id = uuid.uuid4()
        created_by_id = uuid.uuid4()
        created_at = datetime.now(UTC)
        started_at = created_at
        completed_at = datetime.now(UTC)

        data = {
            "id": str(job_id),
            "type": JobType.REPORT_GENERATION,
            "status": JobStatus.COMPLETED,
            "priority": 7,
            "created_by_id": str(created_by_id),
            "payload": {"report_type": "monthly"},
            "result": {"file_path": "/reports/monthly.pdf"},
            "error": None,
            "started_at": started_at.isoformat(),
            "completed_at": completed_at.isoformat(),
            "attempts": 1,
            "max_attempts": 3,
            "scheduled_at": None,
            "metadata": {"user": "admin"},
            "created_at": created_at.isoformat(),
            "updated_at": completed_at.isoformat(),
        }
        output = JobOutput(**data)

        assert output.id == job_id
        assert output.type == JobType.REPORT_GENERATION
        assert output.status == JobStatus.COMPLETED
        assert output.result == {"file_path": "/reports/monthly.pdf"}
        assert output.started_at == started_at
        assert output.completed_at == completed_at

    def test_job_output_duration_property(self):
        """Test JobOutput duration calculation."""
        started_at = datetime.now(UTC)
        # Use timedelta to add 30 seconds properly
        from datetime import timedelta

        completed_at = started_at + timedelta(seconds=30)

        data = {
            "id": str(uuid.uuid4()),
            "type": JobType.SYNC,
            "status": JobStatus.COMPLETED,
            "priority": 5,
            "created_by_id": str(uuid.uuid4()),
            "payload": {},
            "attempts": 1,
            "max_attempts": 3,
            "metadata": {},
            "started_at": started_at.isoformat(),
            "completed_at": completed_at.isoformat(),
            "created_at": started_at.isoformat(),
            "updated_at": completed_at.isoformat(),
        }
        output = JobOutput(**data)

        # Test duration property if it exists
        if hasattr(output, "duration"):
            assert output.duration == 30.0  # seconds


class TestJobFilter:
    """Test cases for JobFilter schema."""

    def test_job_filter_empty(self):
        """Test JobFilter with no filters."""
        filter_obj = JobFilter()
        assert filter_obj.status is None
        assert filter_obj.type is None
        assert filter_obj.created_by_id is None
        assert filter_obj.priority_min is None
        assert filter_obj.priority_max is None
        assert filter_obj.created_after is None
        assert filter_obj.created_before is None
        assert filter_obj.include_completed is True  # default

    def test_job_filter_by_status(self):
        """Test JobFilter by status."""
        filter_obj = JobFilter(status=[JobStatus.PENDING, JobStatus.RUNNING])
        assert filter_obj.status == [JobStatus.PENDING, JobStatus.RUNNING]

    def test_job_filter_by_type(self):
        """Test JobFilter by type."""
        filter_obj = JobFilter(type=[JobType.DATA_IMPORT, JobType.DATA_EXPORT])
        assert filter_obj.type == [JobType.DATA_IMPORT, JobType.DATA_EXPORT]

    def test_job_filter_by_user(self):
        """Test JobFilter by created_by_id."""
        user_id = uuid.uuid4()
        filter_obj = JobFilter(created_by_id=str(user_id))
        assert filter_obj.created_by_id == user_id

    def test_job_filter_by_priority_range(self):
        """Test JobFilter by priority range."""
        filter_obj = JobFilter(priority_min=7, priority_max=10)
        assert filter_obj.priority_min == 7
        assert filter_obj.priority_max == 10

    def test_job_filter_by_date_range(self):
        """Test JobFilter by date range."""
        start_date = datetime.now(UTC)
        end_date = datetime.now(UTC)

        filter_obj = JobFilter(
            created_after=start_date,
            created_before=end_date,
        )
        assert filter_obj.created_after == start_date
        assert filter_obj.created_before == end_date

    def test_job_filter_exclude_completed(self):
        """Test JobFilter excluding completed jobs."""
        filter_obj = JobFilter(include_completed=False)
        assert filter_obj.include_completed is False

    def test_job_filter_from_query_params(self):
        """Test JobFilter can be created from query parameters."""
        # This would typically be handled by FastAPI's dependency injection
        # but we can test the schema accepts the right types
        filter_obj = JobFilter(
            status=[JobStatus.PENDING, JobStatus.RUNNING],
            type=[JobType.DATA_IMPORT],
            priority_min=5,
            include_completed=False,
        )
        assert len(filter_obj.status) == 2
        assert len(filter_obj.type) == 1
        assert filter_obj.priority_min == 5
        assert filter_obj.include_completed is False
