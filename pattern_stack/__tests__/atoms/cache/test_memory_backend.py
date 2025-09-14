"""Specific tests for MemoryCache behavior (LRU, namespace clearing)."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.cache.backends.memory import MemoryCache


@pytest.mark.asyncio
async def test_lru_eviction() -> None:
    cache = MemoryCache(max_size=2, default_ttl=60)

    # Insert two keys
    await cache.set("a", 1)
    await cache.set("b", 2)

    # Touch 'a' so that 'b' becomes least recently used
    _ = await cache.get("a")

    # Insert third key -> should evict 'b'
    await cache.set("c", 3)

    assert await cache.get("a") == 1
    assert await cache.get("b") is None  # evicted
    assert await cache.get("c") == 3


@pytest.mark.asyncio
async def test_clear_namespace_only() -> None:
    cache = MemoryCache(max_size=10, default_ttl=60)

    await cache.set("k1", "v1", namespace="ns1")
    await cache.set("k2", "v2", namespace="ns2")

    await cache.clear(namespace="ns1")

    assert await cache.get("k1", namespace="ns1") is None
    assert await cache.get("k2", namespace="ns2") == "v2"
