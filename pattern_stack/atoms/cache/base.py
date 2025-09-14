"""Abstract base contract for cache backends.

This contract defines the minimal async API that all cache backends must
implement. Keep the surface area small to make it easy to support multiple
backends (memory, Redis, etc.).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Self

if TYPE_CHECKING:
    from types import TracebackType

    from pattern_stack.atoms.cache.metrics import CacheMetrics


class CacheBase(ABC):
    """Abstract base class for cache implementations.

    Optionally supports metrics collection if initialized with metrics enabled.
    """

    def __init__(self) -> None:
        """Initialize base cache with optional metrics."""
        self.metrics: CacheMetrics | None = None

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

    async def health_check(self) -> bool:
        """Check if cache backend is healthy and accessible.

        Returns:
            True if cache is operational, False otherwise.
        """
        try:
            # Default implementation: try a simple set/get/delete operation
            test_key = "__health_check__"
            test_value = {"status": "ok"}
            await self.set(test_key, test_value, ttl=1, namespace="__system__")
            result = await self.get(test_key, namespace="__system__")
            await self.delete(test_key, namespace="__system__")
            return result == test_value
        except Exception:
            return False

    async def __aenter__(self) -> Self:
        """Enter async context manager.

        Returns:
            Self for use in async with statements.
        """
        return self

    async def __aexit__(  # noqa: B027
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager.

        Default implementation does nothing. Subclasses can override
        to perform cleanup (e.g., close connections, cleanup expired items).
        """

    def get_metrics(self) -> dict[str, Any] | None:
        """Get current metrics if metrics collection is enabled.

        Returns:
            Dictionary of metrics or None if metrics not enabled.
        """
        if self.metrics:
            return self.metrics.get_stats()
        return None
