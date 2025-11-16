"""Factory for selecting and configuring the storage backend.

This mirrors the pattern used by atoms/cache/factory.py:
- Lazy, settings-driven backend selection
- Singleton instance with reset() helper for tests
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
        backend = getattr(settings, "STORAGE_BACKEND", "memory")
        logger.info(f"Initializing storage backend: {backend}")

        if backend == "s3":
            # S3 backend implementation would go here
            # For now, fall back to memory
            logger.warning(
                "S3 backend requested but not implemented, falling back to memory"
            )
            from pattern_stack.atoms.storage.backends.memory import MemoryStorage

            _storage_instance = MemoryStorage()
        else:
            # Default to memory backend
            from pattern_stack.atoms.storage.backends.memory import MemoryStorage

            _storage_instance = MemoryStorage()

        logger.info("Storage backend initialized")

    return _storage_instance


def reset_storage() -> None:
    """Reset storage instance (primarily for testing)."""
    global _storage_instance
    _storage_instance = None
