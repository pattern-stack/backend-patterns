"""Memory cache backend with TTL and LRU semantics.

This backend stores values in-process and is suitable for dev/test and
single-instance deployments. It provides per-key TTL, a global max_size
(LRU eviction), and namespace support via key prefixing.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from types import TracebackType

from pattern_stack.atoms.cache.base import CacheBase
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


@dataclass
class _Entry:
    value: Any
    expires_at: datetime


class MemoryCache(CacheBase):
    """In-process cache with TTL + LRU and namespaces."""

    def __init__(
        self,
        max_size: int = 10000,
        default_ttl: int = 300,
        enable_metrics: bool = False,
    ) -> None:
        super().__init__()
        self.max_size = max_size
        self.default_ttl = default_ttl  # seconds
        self._store: OrderedDict[str, _Entry] = OrderedDict()

        # Initialize metrics if enabled
        if enable_metrics:
            from pattern_stack.atoms.cache.metrics import CacheMetrics

            self.metrics = CacheMetrics()

    # Internal helpers
    def _now(self) -> datetime:
        return datetime.now(UTC)

    def _make_key(self, key: str, namespace: str) -> str:
        return f"{namespace}:{key}"

    def _evict_if_needed(self) -> None:
        while len(self._store) > self.max_size:
            # Evict least recently used
            evicted_key, _ = self._store.popitem(last=False)
            logger.debug(f"Evicted LRU key: {evicted_key}")
            if self.metrics:
                self.metrics.increment_eviction()

    def _cleanup_expired(self) -> None:
        now = self._now()
        expired = [k for k, e in list(self._store.items()) if e.expires_at <= now]
        for k in expired:
            self._store.pop(k, None)
            if self.metrics:
                self.metrics.increment_expiration()

    # Contract methods
    async def get(self, key: str, namespace: str = "default") -> Any | None:
        self._cleanup_expired()
        composite = self._make_key(key, namespace)
        entry = self._store.get(composite)
        if not entry:
            if self.metrics:
                self.metrics.increment_miss()
            return None
        if entry.expires_at <= self._now():
            self._store.pop(composite, None)
            if self.metrics:
                self.metrics.increment_expiration()
                self.metrics.increment_miss()
            return None
        # Touch for LRU
        self._store.move_to_end(composite)
        if self.metrics:
            self.metrics.increment_hit()
        return entry.value

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
        namespace: str = "default",
    ) -> None:
        ttl_seconds = ttl if ttl is not None else self.default_ttl
        expires_at = self._now() + timedelta(seconds=ttl_seconds)
        composite = self._make_key(key, namespace)
        self._store[composite] = _Entry(value=value, expires_at=expires_at)
        self._store.move_to_end(composite)
        self._evict_if_needed()
        if self.metrics:
            self.metrics.increment_set()

    async def delete(self, key: str, namespace: str = "default") -> bool:
        composite = self._make_key(key, namespace)
        result = self._store.pop(composite, None) is not None
        if result and self.metrics:
            self.metrics.increment_delete()
        return result

    async def clear(self, namespace: str | None = None) -> None:
        if namespace is None:
            self._store.clear()
            return
        # Remove all keys in namespace
        prefix = f"{namespace}:"
        for k in [k for k in list(self._store.keys()) if k.startswith(prefix)]:
            self._store.pop(k, None)

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager, performing cleanup of expired entries."""
        self._cleanup_expired()
        logger.debug("MemoryCache: Cleaned up expired entries on context exit")
