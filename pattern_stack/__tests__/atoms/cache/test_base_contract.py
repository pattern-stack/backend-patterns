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


@pytest.mark.asyncio
async def test_async_context_manager(cache_backend: Any) -> None:
    """Test that cache works as an async context manager."""
    async with cache_backend as cache:
        # Should be able to use cache normally within context
        await cache.set("ctx_key", "ctx_value", ttl=10)
        result = await cache.get("ctx_key")
        assert result == "ctx_value"

    # After context, cache should still be usable (not closed for memory backend)
    # But any cleanup should have been performed
    result = await cache_backend.get("ctx_key")
    assert result == "ctx_value"  # Still there since TTL not expired


@pytest.mark.asyncio
async def test_context_manager_cleanup_on_exception(cache_backend: Any) -> None:
    """Test that cleanup happens even when exception occurs in context."""
    with pytest.raises(ValueError):
        async with cache_backend as cache:
            await cache.set("error_key", "error_value", ttl=10)
            raise ValueError("Test exception")

    # Cache should still be usable after exception
    result = await cache_backend.get("error_key")
    assert result == "error_value"
