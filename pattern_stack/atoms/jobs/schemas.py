"""Pydantic schemas for the job system.

This module defines the input/output schemas for job operations.
"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from pattern_stack.atoms.jobs.enums import JobStatus, JobType


class JobBase(BaseModel):
    """Base schema for job data."""

    model_config = ConfigDict(from_attributes=True)

    type: JobType
    priority: int = Field(default=5, ge=1, le=10)
    payload: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class JobCreate(JobBase):
    """Schema for creating a new job."""

    created_by_id: uuid.UUID
    max_attempts: int = Field(default=3, ge=1)
    scheduled_at: datetime | None = None

    @field_validator("created_by_id", mode="before")
    @classmethod
    def validate_uuid(cls, v: Any) -> uuid.UUID:
        """Convert string to UUID if needed."""
        if isinstance(v, str):
            return uuid.UUID(v)
        return v  # type: ignore[no-any-return]


class JobUpdate(BaseModel):
    """Schema for updating an existing job."""

    model_config = ConfigDict(from_attributes=True)

    status: JobStatus | None = None
    priority: int | None = Field(None, ge=1, le=10)
    payload: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    attempts: int | None = Field(None, ge=0)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    metadata: dict[str, Any] | None = None


class JobOutput(JobBase):
    """Schema for job output/response."""

    id: uuid.UUID
    status: JobStatus
    created_by_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    scheduled_at: datetime | None = None
    attempts: int = 0
    max_attempts: int = 3
    result: dict[str, Any] | None = None
    error: str | None = None

    # Rename job_metadata back to metadata for API responses
    @field_validator("metadata", mode="before")
    @classmethod
    def handle_job_metadata(cls, v: Any, info: Any) -> dict[str, Any]:
        """Handle the job_metadata field from the model."""
        # If we're getting data from the ORM model, it might have job_metadata
        if (
            hasattr(info, "data")
            and isinstance(info.data, dict)
            and "job_metadata" in info.data
            and "metadata" not in info.data
        ):
            return info.data["job_metadata"]  # type: ignore[no-any-return]
        return v or {}


class JobFilter(BaseModel):
    """Schema for filtering jobs."""

    status: list[JobStatus] | None = None
    type: list[JobType] | None = None
    created_by_id: uuid.UUID | None = None
    priority_min: int | None = Field(None, ge=1, le=10)
    priority_max: int | None = Field(None, ge=1, le=10)
    created_after: datetime | None = None
    created_before: datetime | None = None
    scheduled_after: datetime | None = None
    scheduled_before: datetime | None = None
    include_completed: bool = True

    @field_validator("created_by_id", mode="before")
    @classmethod
    def validate_uuid(cls, v: Any) -> uuid.UUID | None:
        """Convert string to UUID if needed."""
        if v is None:
            return None
        if isinstance(v, str):
            return uuid.UUID(v)
        return v  # type: ignore[no-any-return]
