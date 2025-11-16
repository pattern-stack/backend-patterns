"""Factory for selecting and configuring the storage backend.

Follows the infrastructure subsystem pattern:
- Lazy, settings-driven backend selection
- Singleton instance with reset() helper for tests
- Bucket routing configuration
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from pattern_stack.atoms.storage.base import StorageBase

logger = get_logger(__name__)

_storage_instance: StorageBase | None = None


def get_storage() -> StorageBase:
    """Get the configured storage instance (singleton)."""
    global _storage_instance

    if _storage_instance is None:
        settings = get_settings()
        backend = getattr(settings, "STORAGE_BACKEND", "s3")
        logger.info(f"Initializing storage backend: {backend}")

        if backend == "s3":
            from pattern_stack.atoms.storage.backends.s3 import S3Storage

            # Get S3 configuration from settings
            endpoint_url = getattr(settings, "S3_ENDPOINT_URL", None)
            access_key = getattr(settings, "AWS_ACCESS_KEY_ID", None)
            secret_key = getattr(settings, "AWS_SECRET_ACCESS_KEY", None)
            bucket_mappings = getattr(settings, "STORAGE_BUCKET_MAPPINGS", None)

            _storage_instance = S3Storage(
                endpoint_url=endpoint_url,
                access_key=access_key,
                secret_key=secret_key,
                bucket_mappings=bucket_mappings,
            )
        else:
            raise ValueError(f"Unsupported storage backend: {backend}. Supported: s3")

        logger.info("Storage backend initialized")

    return _storage_instance


def reset_storage() -> None:
    """Reset storage instance (primarily for testing)."""
    global _storage_instance
    _storage_instance = None
