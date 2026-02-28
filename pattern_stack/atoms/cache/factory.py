"""Factory for selecting and configuring the cache backend.

This mirrors the pattern used by atoms/shared/events/factory.py:
- Lazy, settings-driven backend selection
- Singleton instance with reset() helper for tests
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from pattern_stack.atoms.cache.base import CacheBase

logger = get_logger(__name__)

_cache_instance: CacheBase | None = None


def get_cache() -> CacheBase:
    """Get the configured cache instance (singleton)."""
    global _cache_instance

    if _cache_instance is None:
        settings = get_settings()
        backend = getattr(settings, "CACHE_BACKEND", "memory")
        enable_metrics = getattr(settings, "CACHE_METRICS_ENABLED", False)
        logger.info(
            f"Initializing cache backend: {backend} (metrics: {enable_metrics})"
        )

        if backend == "redis" and getattr(settings, "REDIS_URL", None):
            # Deferred: implemented in Phase 1
            try:
                from pattern_stack.atoms.cache.backends.redis import RedisCache
            except ImportError as exc:  # pragma: no cover - not present yet
                raise RuntimeError(
                    "Redis backend requested but not implemented."
                ) from exc
            _cache_instance = RedisCache(
                url=settings.REDIS_URL,
                enable_metrics=enable_metrics,
            )
        elif backend == "file":
            from pattern_stack.atoms.cache.backends.file import FileCache

            _cache_instance = FileCache(
                base_dir=getattr(settings, "CACHE_FILE_DIR", None),
                default_ttl=getattr(settings, "CACHE_TTL_DEFAULT", 300),
                enable_metrics=enable_metrics,
            )
        else:
            from pattern_stack.atoms.cache.backends.memory import MemoryCache

            _cache_instance = MemoryCache(
                max_size=getattr(settings, "CACHE_MAX_SIZE", 10000),
                default_ttl=getattr(settings, "CACHE_TTL_DEFAULT", 300),
                enable_metrics=enable_metrics,
            )

        logger.info("Cache backend initialized")

    return _cache_instance


def reset_cache() -> None:
    """Reset cache instance (primarily for testing)."""
    global _cache_instance
    _cache_instance = None
