"""Storage subsystem schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class UploadResult(BaseModel):
    """Result of successful file upload."""

    bucket: str = Field(..., description="Bucket name where file was uploaded")
    key: str = Field(..., description="Object key (path) in the bucket")
    url: str = Field(..., description="Full URL to access the uploaded file")
    size: int = Field(..., description="Size of uploaded file in bytes", ge=0)
    content_type: str = Field(..., description="MIME type of the file")
    metadata: dict[str, str] = Field(
        default_factory=dict, description="Custom metadata attached to the file"
    )


class FileMetadata(BaseModel):
    """Metadata for a stored file."""

    key: str = Field(..., description="Object key (path) in the bucket")
    size: int = Field(..., description="Size of file in bytes", ge=0)
    content_type: str = Field(..., description="MIME type of the file")
    last_modified: str | None = Field(None, description="Last modification timestamp")
    etag: str | None = Field(None, description="ETag of the file")
