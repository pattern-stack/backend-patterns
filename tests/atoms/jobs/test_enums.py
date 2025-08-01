"""Test suite for job enums.

Following TDD approach for HOOP-69.
"""

import pytest

from pattern_stack.atoms.jobs.enums import JobStatus, JobType


class TestJobStatus:
    """Test cases for JobStatus enum."""

    def test_job_status_values(self):
        """Test JobStatus has all required values."""
        assert JobStatus.PENDING.value == "pending"
        assert JobStatus.RUNNING.value == "running"
        assert JobStatus.COMPLETED.value == "completed"
        assert JobStatus.FAILED.value == "failed"
        assert JobStatus.CANCELLED.value == "cancelled"
        assert JobStatus.RETRY.value == "retry"

    def test_job_status_members(self):
        """Test JobStatus has all required members."""
        expected_members = {
            "PENDING",
            "RUNNING",
            "COMPLETED",
            "FAILED",
            "CANCELLED",
            "RETRY",
        }
        actual_members = {member.name for member in JobStatus}
        assert actual_members == expected_members

    def test_job_status_from_string(self):
        """Test creating JobStatus from string value."""
        assert JobStatus("pending") == JobStatus.PENDING
        assert JobStatus("running") == JobStatus.RUNNING
        assert JobStatus("completed") == JobStatus.COMPLETED
        assert JobStatus("failed") == JobStatus.FAILED
        assert JobStatus("cancelled") == JobStatus.CANCELLED
        assert JobStatus("retry") == JobStatus.RETRY

    def test_job_status_invalid_value(self):
        """Test that invalid status raises ValueError."""
        with pytest.raises(ValueError):
            JobStatus("invalid_status")


class TestJobType:
    """Test cases for JobType enum."""

    def test_job_type_values(self):
        """Test JobType has all required values."""
        assert JobType.DATA_IMPORT.value == "data_import"
        assert JobType.DATA_EXPORT.value == "data_export"
        assert JobType.REPORT_GENERATION.value == "report_generation"
        assert JobType.EMAIL_NOTIFICATION.value == "email_notification"
        assert JobType.BATCH_PROCESSING.value == "batch_processing"
        assert JobType.CLEANUP.value == "cleanup"
        assert JobType.SYNC.value == "sync"
        assert JobType.CALCULATION.value == "calculation"

    def test_job_type_members(self):
        """Test JobType has all required members."""
        expected_members = {
            "DATA_IMPORT",
            "DATA_EXPORT",
            "REPORT_GENERATION",
            "EMAIL_NOTIFICATION",
            "BATCH_PROCESSING",
            "CLEANUP",
            "SYNC",
            "CALCULATION",
        }
        actual_members = {member.name for member in JobType}
        assert actual_members == expected_members

    def test_job_type_from_string(self):
        """Test creating JobType from string value."""
        assert JobType("data_import") == JobType.DATA_IMPORT
        assert JobType("data_export") == JobType.DATA_EXPORT
        assert JobType("report_generation") == JobType.REPORT_GENERATION
        assert JobType("email_notification") == JobType.EMAIL_NOTIFICATION
        assert JobType("batch_processing") == JobType.BATCH_PROCESSING
        assert JobType("cleanup") == JobType.CLEANUP
        assert JobType("sync") == JobType.SYNC
        assert JobType("calculation") == JobType.CALCULATION

    def test_job_type_invalid_value(self):
        """Test that invalid type raises ValueError."""
        with pytest.raises(ValueError):
            JobType("invalid_type")

    def test_job_type_display_names(self):
        """Test that job types have human-readable display names."""
        # This tests a potential display_name property
        assert hasattr(JobType.DATA_IMPORT, "display_name")
        assert JobType.DATA_IMPORT.display_name == "Data Import"
        assert JobType.EMAIL_NOTIFICATION.display_name == "Email Notification"
