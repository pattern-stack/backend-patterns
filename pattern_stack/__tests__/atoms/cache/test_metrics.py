"""Tests for cache metrics collection."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.cache.backends.memory import MemoryCache
from pattern_stack.atoms.cache.metrics import CacheMetrics


def test_metrics_initialization() -> None:
    """Test that metrics are properly initialized."""
    metrics = CacheMetrics()
    assert metrics.hits == 0
    assert metrics.misses == 0
    assert metrics.sets == 0
    assert metrics.deletes == 0
    assert metrics.evictions == 0
    assert metrics.expirations == 0


def test_metrics_increment() -> None:
    """Test that metrics increment correctly."""
    metrics = CacheMetrics()

    metrics.increment_hit()
    assert metrics.hits == 1

    metrics.increment_miss()
    metrics.increment_miss()
    assert metrics.misses == 2

    metrics.increment_set()
    assert metrics.sets == 1

    metrics.increment_delete()
    assert metrics.deletes == 1

    metrics.increment_eviction()
    assert metrics.evictions == 1

    metrics.increment_expiration()
    assert metrics.expirations == 1


def test_metrics_stats() -> None:
    """Test metrics statistics calculation."""
    metrics = CacheMetrics()

    # Set up some metrics
    for _ in range(7):
        metrics.increment_hit()
    for _ in range(3):
        metrics.increment_miss()
    for _ in range(5):
        metrics.increment_set()

    stats = metrics.get_stats()

    assert stats["hits"] == 7
    assert stats["misses"] == 3
    assert stats["sets"] == 5
    assert stats["total_requests"] == 10
    assert stats["hit_rate"] == 0.7
    assert stats["miss_rate"] == 0.3


def test_metrics_reset() -> None:
    """Test that metrics can be reset."""
    metrics = CacheMetrics()

    # Set some values
    metrics.increment_hit()
    metrics.increment_miss()
    metrics.increment_set()

    # Reset
    metrics.reset()

    # All should be zero
    assert metrics.hits == 0
    assert metrics.misses == 0
    assert metrics.sets == 0


def test_metrics_stats_empty() -> None:
    """Test metrics stats when no requests."""
    metrics = CacheMetrics()
    stats = metrics.get_stats()

    assert stats["total_requests"] == 0
    assert stats["hit_rate"] == 0.0
    assert stats["miss_rate"] == 0.0


@pytest.mark.asyncio
async def test_cache_with_metrics_enabled() -> None:
    """Test that cache properly tracks metrics when enabled."""
    cache = MemoryCache(max_size=10, default_ttl=60, enable_metrics=True)

    # Verify metrics object exists
    assert cache.metrics is not None
    assert isinstance(cache.metrics, CacheMetrics)

    # Perform operations
    await cache.set("key1", "value1")
    await cache.set("key2", "value2")

    # Get hits and misses
    result = await cache.get("key1")
    assert result == "value1"

    result = await cache.get("key_missing")
    assert result is None

    # Delete
    deleted = await cache.delete("key2")
    assert deleted is True

    # Check metrics
    stats = cache.get_metrics()
    assert stats is not None
    assert stats["sets"] == 2
    assert stats["hits"] == 1
    assert stats["misses"] == 1
    assert stats["deletes"] == 1


@pytest.mark.asyncio
async def test_cache_with_metrics_disabled() -> None:
    """Test that cache works without metrics when disabled."""
    cache = MemoryCache(max_size=10, default_ttl=60, enable_metrics=False)

    # Verify no metrics object
    assert cache.metrics is None

    # Operations should still work
    await cache.set("key1", "value1")
    result = await cache.get("key1")
    assert result == "value1"

    # get_metrics should return None
    stats = cache.get_metrics()
    assert stats is None


@pytest.mark.asyncio
async def test_lru_eviction_metrics() -> None:
    """Test that LRU evictions are tracked in metrics."""
    cache = MemoryCache(max_size=2, default_ttl=60, enable_metrics=True)

    # Fill cache
    await cache.set("a", 1)
    await cache.set("b", 2)

    # Touch 'a' to make 'b' LRU
    await cache.get("a")

    # This should evict 'b'
    await cache.set("c", 3)

    stats = cache.get_metrics()
    assert stats["evictions"] == 1
    assert stats["sets"] == 3
