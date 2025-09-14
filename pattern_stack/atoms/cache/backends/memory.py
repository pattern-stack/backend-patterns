"""Memory cache backend with TTL and LRU semantics.

This backend stores values in-process and is suitable for dev/test and
single-instance deployments. It provides per-key TTL, a global max_size
(LRU eviction), and namespace support via key prefixing.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from pattern_stack.atoms.cache.base import CacheBase
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


@dataclass
class _Entry:
    value: Any
    expires_at: datetime


class MemoryCache(CacheBase):
    """In-process cache with TTL + LRU and namespaces."""

    def __init__(self, max_size: int = 10000, default_ttl: int = 300) -> None:
        self.max_size = max_size
        self.default_ttl = default_ttl  # seconds
        self._store: OrderedDict[str, _Entry] = OrderedDict()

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

    def _cleanup_expired(self) -> None:
        now = self._now()
        expired = [k for k, e in list(self._store.items()) if e.expires_at <= now]
        for k in expired:
            self._store.pop(k, None)

    # Contract methods
    async def get(self, key: str, namespace: str = "default") -> Any | None:
        self._cleanup_expired()
        composite = self._make_key(key, namespace)
        entry = self._store.get(composite)
        if not entry:
            return None
        if entry.expires_at <= self._now():
            self._store.pop(composite, None)
            return None
        # Touch for LRU
        self._store.move_to_end(composite)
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

    async def delete(self, key: str, namespace: str = "default") -> bool:
        composite = self._make_key(key, namespace)
        return self._store.pop(composite, None) is not None

    async def clear(self, namespace: str | None = None) -> None:
        if namespace is None:
            self._store.clear()
            return
        # Remove all keys in namespace
        prefix = f"{namespace}:"
        for k in [k for k in list(self._store.keys()) if k.startswith(prefix)]:
            self._store.pop(k, None)
