"""Cache subsystem - provides caching with swappable backends.

Public API:
- CacheBase: abstract contract for cache backends
- get_cache(): obtain the configured cache instance (singleton)
- reset_cache(): reset the singleton (primarily for tests)
- cache_get/cache_set/cache_delete/cache_clear: convenience async helpers
"""

from __future__ import annotations

from typing import Any

from pattern_stack.atoms.cache.base import CacheBase
from pattern_stack.atoms.cache.factory import get_cache, reset_cache


async def cache_get(key: str, namespace: str | None = None) -> Any | None:
    """Convenience function to get a value from the cache.

    Args:
        key: Cache key
        namespace: Optional namespace (defaults to settings.CACHE_NAMESPACE_DEFAULT)
    """
    cache = get_cache()
    ns = namespace or _get_namespace_default()
    return await cache.get(key, namespace=ns)


async def cache_set(
    key: str,
    value: Any,
    ttl: int | None = None,
    namespace: str | None = None,
) -> None:
    """Convenience function to set a value in the cache.

    Args:
        key: Cache key
        value: Value to store
        ttl: Time-to-live in seconds (None => use default)
        namespace: Optional namespace (defaults to settings.CACHE_NAMESPACE_DEFAULT)
    """
    cache = get_cache()
    ns = namespace or _get_namespace_default()
    await cache.set(key, value, ttl=ttl, namespace=ns)


async def cache_delete(key: str, namespace: str | None = None) -> bool:
    """Convenience function to delete a value from the cache."""
    cache = get_cache()
    ns = namespace or _get_namespace_default()
    return await cache.delete(key, namespace=ns)


async def cache_clear(namespace: str | None = None) -> None:
    """Convenience function to clear cache entries.

    If namespace is None, clears the entire cache; otherwise clears the
    specified namespace only (backend permitting).
    """
    cache = get_cache()
    await cache.clear(namespace=namespace)


def _get_namespace_default() -> str:
    from pattern_stack.atoms.config.settings import get_settings

    return getattr(get_settings(), "CACHE_NAMESPACE_DEFAULT", "default")


__all__ = [
    "CacheBase",
    "cache_clear",
    "cache_delete",
    "cache_get",
    "cache_set",
    "get_cache",
    "reset_cache",
]
