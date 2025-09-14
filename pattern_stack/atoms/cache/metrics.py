"""Lightweight metrics collection for cache operations.

This module provides simple counters for cache hit/miss rates and other
operational metrics. Designed to be minimal overhead and optional.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CacheMetrics:
    """Simple metrics collector for cache operations.

    Tracks basic counters for cache operations. Thread-safe through
    simple increment operations on integers.
    """

    hits: int = field(default=0)
    misses: int = field(default=0)
    sets: int = field(default=0)
    deletes: int = field(default=0)
    evictions: int = field(default=0)
    expirations: int = field(default=0)

    def increment_hit(self) -> None:
        """Record a cache hit."""
        self.hits += 1

    def increment_miss(self) -> None:
        """Record a cache miss."""
        self.misses += 1

    def increment_set(self) -> None:
        """Record a cache set operation."""
        self.sets += 1

    def increment_delete(self) -> None:
        """Record a cache delete operation."""
        self.deletes += 1

    def increment_eviction(self) -> None:
        """Record a cache eviction (LRU or size limit)."""
        self.evictions += 1

    def increment_expiration(self) -> None:
        """Record a cache expiration (TTL)."""
        self.expirations += 1

    def get_stats(self) -> dict[str, Any]:
        """Get current metrics as a dictionary.

        Returns:
            Dictionary with all metrics and calculated rates.
        """
        total_requests = self.hits + self.misses
        hit_rate = self.hits / total_requests if total_requests > 0 else 0.0
        miss_rate = self.misses / total_requests if total_requests > 0 else 0.0

        return {
            "hits": self.hits,
            "misses": self.misses,
            "sets": self.sets,
            "deletes": self.deletes,
            "evictions": self.evictions,
            "expirations": self.expirations,
            "total_requests": total_requests,
            "hit_rate": hit_rate,
            "miss_rate": miss_rate,
        }

    def reset(self) -> None:
        """Reset all metrics to zero."""
        self.hits = 0
        self.misses = 0
        self.sets = 0
        self.deletes = 0
        self.evictions = 0
        self.expirations = 0
