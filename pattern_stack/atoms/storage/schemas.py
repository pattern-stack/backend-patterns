"""Pydantic schemas for storage subsystem.

Defines data structures for upload results and file metadata.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class UploadResult(BaseModel):
    """Result of a file upload operation."""

    bucket: str = Field(..., description="Bucket where file was stored")
    key: str = Field(..., description="Object key (path) in storage")
    url: str = Field(..., description="Public or accessible URL for the file")
    size: int = Field(..., description="File size in bytes", ge=0)
    content_type: str = Field(..., description="MIME type of the file")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Custom metadata for the file"
    )

    model_config = {"frozen": True}


class FileMetadata(BaseModel):
    """Metadata for a stored file."""

    bucket: str = Field(..., description="Bucket where file is stored")
    key: str = Field(..., description="Object key (path) in storage")
    size: int = Field(..., description="File size in bytes", ge=0)
    content_type: str = Field(..., description="MIME type of the file")
    last_modified: str = Field(
        ..., description="Last modification timestamp (ISO 8601)"
    )
    etag: str = Field(..., description="Entity tag (typically MD5 hash)")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Custom metadata for the file"
    )

    model_config = {"frozen": True}
