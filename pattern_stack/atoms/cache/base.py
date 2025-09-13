"""Abstract base contract for cache backends.

This contract defines the minimal async API that all cache backends must
implement. Keep the surface area small to make it easy to support multiple
backends (memory, Redis, etc.).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CacheBase(ABC):
    """Abstract base class for cache implementations."""

    @abstractmethod
    async def get(self, key: str, namespace: str = "default") -> Any | None:
        """Retrieve a value from the cache."""
        raise NotImplementedError

    @abstractmethod
    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
        namespace: str = "default",
    ) -> None:
        """Store a value in the cache with optional TTL in seconds."""
        raise NotImplementedError

    @abstractmethod
    async def delete(self, key: str, namespace: str = "default") -> bool:
        """Delete a key from the cache. Returns True if deleted."""
        raise NotImplementedError

    @abstractmethod
    async def clear(self, namespace: str | None = None) -> None:
        """Clear the entire cache or a specific namespace."""
        raise NotImplementedError
