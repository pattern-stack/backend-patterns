"""Storage subsystem configuration.

Defines settings for storage backends loaded from environment variables.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class StorageSettings(BaseSettings):
    """Storage configuration with environment variable support.

    All settings can be overridden via environment variables with STORAGE_ prefix.
    """

    # Backend selection
    STORAGE_BACKEND: Literal["s3", "local"] = Field(
        default="s3", description="Storage backend type (s3, local)"
    )

    # S3/MinIO connection settings
    STORAGE_ENDPOINT: str | None = Field(
        default=None,
        description="S3-compatible endpoint URL (for MinIO, LocalStack, etc.)",
    )
    STORAGE_ACCESS_KEY: str = Field(
        default="", description="Storage access key (AWS_ACCESS_KEY_ID equivalent)"
    )
    STORAGE_SECRET_KEY: str = Field(
        default="", description="Storage secret key (AWS_SECRET_ACCESS_KEY equivalent)"
    )
    STORAGE_REGION: str = Field(
        default="us-east-1", description="Storage region (AWS region)"
    )
    STORAGE_USE_SSL: bool = Field(
        default=True, description="Use SSL/TLS for storage connections"
    )

    # Bucket mappings (category -> bucket name)
    STORAGE_BUCKET_MAPPINGS: dict[str, str] = Field(
        default_factory=lambda: {
            "attachments": "uploads",
            "templates": "sales-patterns",
            "exports": "sales-patterns",
            "system": "sales-patterns",
            "test": "test-data",
        },
        description="Mapping of logical categories to bucket names",
    )

    @field_validator("STORAGE_BACKEND")
    @classmethod
    def validate_backend(cls, v: str) -> str:
        """Validate storage backend is supported."""
        valid_backends = ["s3", "local"]
        if v not in valid_backends:
            raise ValueError(
                f"STORAGE_BACKEND must be one of: {', '.join(valid_backends)}"
            )
        return v

    @field_validator("STORAGE_REGION")
    @classmethod
    def validate_region(cls, v: str) -> str:
        """Validate region format."""
        if not v:
            raise ValueError("STORAGE_REGION cannot be empty")
        return v

    @field_validator("STORAGE_BUCKET_MAPPINGS")
    @classmethod
    def validate_bucket_mappings(cls, v: dict[str, str]) -> dict[str, str]:
        """Validate bucket mappings are not empty."""
        if not v:
            raise ValueError("STORAGE_BUCKET_MAPPINGS cannot be empty")
        for category, bucket in v.items():
            if not category or not bucket:
                raise ValueError(
                    f"Invalid mapping: category='{category}', bucket='{bucket}'"
                )
        return v

    def get_bucket_for_category(self, category: str) -> str:
        """Get the bucket name for a given category.

        Args:
            category: Logical category (e.g., 'attachments', 'templates')

        Returns:
            Bucket name for the category

        Raises:
            ValueError: If category is not mapped
        """
        if category not in self.STORAGE_BUCKET_MAPPINGS:
            raise ValueError(
                f"No bucket mapping for category '{category}'. "
                f"Available: {list(self.STORAGE_BUCKET_MAPPINGS.keys())}"
            )
        return self.STORAGE_BUCKET_MAPPINGS[category]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "validate_assignment": True,
        "extra": "allow",
    }


@lru_cache
def get_storage_settings() -> StorageSettings:
    """Get cached storage settings instance."""
    return StorageSettings()
