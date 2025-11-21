"""Factory for selecting and configuring the storage backend.

Follows the infrastructure subsystem pattern:
- Lazy, settings-driven backend selection
- Singleton instance with reset() helper for tests
- Thread-safe initialization with double-check locking
- Bucket routing configuration
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from pattern_stack.atoms.storage.base import StorageBase

logger = get_logger(__name__)

_storage_instance: StorageBase | None = None
_storage_lock = threading.Lock()


def get_storage() -> StorageBase:
    """Get the configured storage instance (singleton).

    Uses double-check locking pattern for thread-safe initialization.
    """
    global _storage_instance

    # First check without lock (fast path)
    if _storage_instance is None:
        with _storage_lock:
            # Double-check inside lock to prevent race conditions
            if _storage_instance is None:
                settings = get_settings()
                backend = getattr(settings, "STORAGE_BACKEND", "s3")
                logger.info(f"Initializing storage backend: {backend}")

                if backend == "s3":
                    from pattern_stack.atoms.storage.backends.s3 import S3Storage

                    # Get S3 configuration from settings (using new STORAGE_* settings)
                    endpoint_url = getattr(settings, "STORAGE_ENDPOINT", None)
                    access_key = getattr(settings, "STORAGE_ACCESS_KEY", None)
                    secret_key = getattr(settings, "STORAGE_SECRET_KEY", None)
                    bucket_mappings = getattr(settings, "STORAGE_BUCKET_MAPPINGS", None)

                    _storage_instance = S3Storage(
                        endpoint_url=endpoint_url,
                        access_key=access_key,
                        secret_key=secret_key,
                        bucket_mappings=bucket_mappings,
                    )
                else:
                    raise ValueError(
                        f"Unsupported storage backend: {backend}. Supported: s3"
                    )

                logger.info("Storage backend initialized")

    return _storage_instance


def reset_storage() -> None:
    """Reset storage instance (primarily for testing).

    Thread-safe reset using the same lock as initialization.
    """
    global _storage_instance
    with _storage_lock:
        _storage_instance = None
