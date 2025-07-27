"""Enumerations for the job system.

This module defines the status and type enums used by the job system.
"""

import enum


class JobStatus(str, enum.Enum):
    """Status of a job in the system."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRY = "retry"


class JobType(str, enum.Enum):
    """Type of job that can be executed."""

    DATA_IMPORT = "data_import"
    DATA_EXPORT = "data_export"
    REPORT_GENERATION = "report_generation"
    EMAIL_NOTIFICATION = "email_notification"
    BATCH_PROCESSING = "batch_processing"
    CLEANUP = "cleanup"
    SYNC = "sync"
    CALCULATION = "calculation"

    @property
    def display_name(self) -> str:
        """Return human-readable display name for the job type."""
        return self.value.replace("_", " ").title()
