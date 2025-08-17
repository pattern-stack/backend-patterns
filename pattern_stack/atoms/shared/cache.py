"""Simple in-memory caching utility for Pattern Stack.

This module provides a basic TTL (Time-To-Live) cache implementation
suitable for single-instance applications. For production deployments
with multiple instances, consider using Redis or another distributed cache.

TODO: Phase 1 - Redis Backend Implementation
- Create cache/backends/redis.py with RedisCacheBackend
- Use settings.REDIS_URL to auto-select backend
- Maintain same interface for seamless migration
- See atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md for details
"""

from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from typing import Any, Generic, TypeVar

T = TypeVar("T")


class TTLCache(Generic[T]):
    """Time-To-Live cache with LRU eviction policy.

    This cache stores items with an expiration time and uses LRU
    (Least Recently Used) eviction when the cache reaches max size.
    """

    def __init__(
        self,
        max_size: int = 1000,
        default_ttl: timedelta = timedelta(minutes=5),
    ):
        """Initialize TTL cache.

        Args:
            max_size: Maximum number of items in cache
            default_ttl: Default time-to-live for cached items
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: OrderedDict[str, tuple[T, datetime]] = OrderedDict()

    def get(self, key: str) -> T | None:
        """Get item from cache if not expired.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        if key not in self._cache:
            return None

        value, expiry = self._cache[key]

        # Check if expired
        if datetime.now(UTC) > expiry:
            del self._cache[key]
            return None

        # Move to end (most recently used)
        self._cache.move_to_end(key)
        return value

    def set(
        self,
        key: str,
        value: T,
        ttl: timedelta | None = None,
    ) -> None:
        """Set item in cache with TTL.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live (uses default if None)
        """
        ttl = ttl or self.default_ttl
        expiry = datetime.now(UTC) + ttl

        # Remove oldest item if at max size
        if key not in self._cache and len(self._cache) >= self.max_size:
            # Remove least recently used item
            self._cache.popitem(last=False)

        self._cache[key] = (value, expiry)
        self._cache.move_to_end(key)

    def delete(self, key: str) -> bool:
        """Delete item from cache.

        Args:
            key: Cache key

        Returns:
            True if item was deleted, False if not found
        """
        if key in self._cache:
            del self._cache[key]
            return True
        return False

    def clear(self) -> None:
        """Clear all items from cache."""
        self._cache.clear()

    def size(self) -> int:
        """Get current cache size.

        Returns:
            Number of items in cache
        """
        return len(self._cache)

    def cleanup_expired(self) -> int:
        """Remove all expired items from cache.

        Returns:
            Number of items removed
        """
        now = datetime.now(UTC)
        # Create list from items to avoid dictionary modification during iteration
        expired_keys = [
            key for key, (_, expiry) in list(self._cache.items()) if now > expiry
        ]

        for key in expired_keys:
            del self._cache[key]

        return len(expired_keys)


class CacheManager:
    """Manager for multiple named caches."""

    def __init__(self) -> None:
        """Initialize cache manager."""
        self._caches: dict[str, TTLCache[Any]] = {}

    def get_cache(
        self,
        name: str,
        max_size: int = 1000,
        default_ttl: timedelta = timedelta(minutes=5),
    ) -> TTLCache[Any]:
        """Get or create a named cache.

        Args:
            name: Cache name
            max_size: Maximum size for new cache
            default_ttl: Default TTL for new cache

        Returns:
            TTL cache instance
        """
        if name not in self._caches:
            self._caches[name] = TTLCache(max_size=max_size, default_ttl=default_ttl)
        return self._caches[name]

    def clear_cache(self, name: str) -> None:
        """Clear a specific cache.

        Args:
            name: Cache name to clear
        """
        if name in self._caches:
            self._caches[name].clear()

    def clear_all(self) -> None:
        """Clear all caches."""
        for cache in self._caches.values():
            cache.clear()

    def cleanup_all(self) -> dict[str, int]:
        """Cleanup expired items in all caches.

        Returns:
            Dictionary of cache names and items removed
        """
        results = {}
        for name, cache in self._caches.items():
            results[name] = cache.cleanup_expired()
        return results


# Global cache manager instance
cache_manager: CacheManager = CacheManager()
