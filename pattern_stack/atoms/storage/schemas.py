"""Pydantic schemas for storage subsystem.

Defines structured data models for storage operations.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003
from typing import Any

from pydantic import BaseModel, Field, field_validator


class UploadResult(BaseModel):
    """Result of a successful file upload operation.

    Attributes:
        bucket: The bucket where the file was stored
        key: The object key (path) in the bucket
        url: Public or presigned URL to access the file
        size: Size of the uploaded file in bytes
        content_type: MIME type of the uploaded file
        metadata: Additional metadata attached to the upload
    """

    bucket: str = Field(description="Bucket name where file is stored")
    key: str = Field(description="Object key (path) in the bucket")
    url: str = Field(description="URL to access the uploaded file")
    size: int = Field(ge=0, description="File size in bytes")
    content_type: str = Field(description="MIME type of the file")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @field_validator("bucket", "key")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        """Validate that bucket and key are not empty."""
        if not v or not v.strip():
            raise ValueError("Value cannot be empty")
        return v.strip()

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate URL format."""
        if not v.startswith(("http://", "https://", "s3://")):
            raise ValueError("URL must start with http://, https://, or s3://")
        return v

    model_config = {"validate_assignment": True}


class FileMetadata(BaseModel):
    """Metadata for a stored file.

    Attributes:
        bucket: The bucket where the file is stored
        key: The object key (path) in the bucket
        size: Size of the file in bytes
        content_type: MIME type of the file
        last_modified: Timestamp when file was last modified
        etag: Entity tag (hash) of the file
    """

    bucket: str = Field(description="Bucket name")
    key: str = Field(description="Object key")
    size: int = Field(ge=0, description="File size in bytes")
    content_type: str = Field(description="MIME type")
    last_modified: datetime = Field(description="Last modification timestamp")
    etag: str | None = Field(default=None, description="Entity tag (hash)")

    @field_validator("bucket", "key")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        """Validate that bucket and key are not empty."""
        if not v or not v.strip():
            raise ValueError("Value cannot be empty")
        return v.strip()

    model_config = {"validate_assignment": True}


class BucketConfig(BaseModel):
    """Configuration for a storage bucket.

    Attributes:
        name: The bucket name
        category_prefixes: Mapping of categories to key prefixes
        region: AWS region for the bucket
        storage_class: Storage class (STANDARD, GLACIER, etc.)
    """

    name: str = Field(description="Bucket name")
    category_prefixes: dict[str, str] = Field(
        default_factory=dict, description="Category to prefix mapping"
    )
    region: str = Field(default="us-east-1", description="AWS region")
    storage_class: str = Field(
        default="STANDARD", description="Storage class (STANDARD, GLACIER, etc.)"
    )

    @field_validator("name")
    @classmethod
    def validate_bucket_name(cls, v: str) -> str:
        """Validate bucket name follows AWS S3 naming rules."""
        if not v:
            raise ValueError("Bucket name cannot be empty")
        if len(v) < 3 or len(v) > 63:
            raise ValueError("Bucket name must be between 3 and 63 characters")
        if not v[0].isalnum() or not v[-1].isalnum():
            raise ValueError("Bucket name must start and end with alphanumeric")
        return v.lower()

    @field_validator("storage_class")
    @classmethod
    def validate_storage_class(cls, v: str) -> str:
        """Validate storage class is a known value."""
        valid_classes = [
            "STANDARD",
            "REDUCED_REDUNDANCY",
            "STANDARD_IA",
            "ONEZONE_IA",
            "INTELLIGENT_TIERING",
            "GLACIER",
            "DEEP_ARCHIVE",
            "GLACIER_IR",
        ]
        if v.upper() not in valid_classes:
            raise ValueError(
                f"Storage class must be one of: {', '.join(valid_classes)}"
            )
        return v.upper()

    model_config = {"validate_assignment": True}
