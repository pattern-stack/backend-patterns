"""Factory for selecting and configuring the storage backend.

Follows the infrastructure subsystem pattern:
- Lazy, settings-driven backend selection
- Singleton instance with reset() helper for tests
- Mirrors pattern_stack.atoms.cache.factory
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
    """Get the configured storage instance (singleton).

    Returns:
        StorageBase: Configured storage backend instance

    Raises:
        RuntimeError: If requested backend is not implemented
    """
    global _storage_instance

    if _storage_instance is None:
        settings = get_settings()
        backend = getattr(settings, "STORAGE_BACKEND", "s3")
        logger.info(f"Initializing storage backend: {backend}")

        if backend == "s3":
            from pattern_stack.atoms.storage.backends.s3 import S3Storage

            _storage_instance = S3Storage(settings)
        else:
            raise RuntimeError(
                f"Unknown storage backend: {backend}. Currently supported: 's3'"
            )

        logger.info("Storage backend initialized")

    return _storage_instance


def reset_storage() -> None:
    """Reset storage instance (primarily for testing).

    Clears the singleton instance, forcing re-initialization
    on next get_storage() call.
    """
    global _storage_instance
    _storage_instance = None
