"""Contract tests for CacheBase implementations.

Parametrized over implemented backends. For now: memory.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from freezegun import freeze_time

from pattern_stack.atoms.cache.backends.memory import MemoryCache


@pytest.fixture(params=["memory"])
def cache_backend(request: pytest.FixtureRequest) -> Any:
    if request.param == "memory":
        return MemoryCache(max_size=100, default_ttl=5)
    raise ValueError(f"Unknown backend: {request.param}")


@pytest.mark.asyncio
async def test_get_set_basic(cache_backend: Any) -> None:
    await cache_backend.set("k", "v", ttl=10, namespace="ns")
    v = await cache_backend.get("k", namespace="ns")
    assert v == "v"


@pytest.mark.asyncio
async def test_delete_and_clear(cache_backend: Any) -> None:
    await cache_backend.set("k1", 1, ttl=10)
    await cache_backend.set("k2", 2, ttl=10)

    assert await cache_backend.delete("k1") is True
    assert await cache_backend.get("k1") is None

    await cache_backend.clear()
    assert await cache_backend.get("k2") is None


@pytest.mark.asyncio
async def test_ttl_expiry(cache_backend: Any) -> None:
    base = datetime.now(UTC)
    with freeze_time(base):
        await cache_backend.set("k", "v", ttl=1)
        assert await cache_backend.get("k") == "v"

    with freeze_time(base + timedelta(seconds=2)):
        assert await cache_backend.get("k") is None


@pytest.mark.asyncio
async def test_namespaces_isolated(cache_backend: Any) -> None:
    await cache_backend.set("k", "v1", ttl=10, namespace="a")
    await cache_backend.set("k", "v2", ttl=10, namespace="b")

    assert await cache_backend.get("k", namespace="a") == "v1"
    assert await cache_backend.get("k", namespace="b") == "v2"
