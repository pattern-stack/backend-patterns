"""Redis integration tests for cache subsystem (run when Redis is available).

These tests require either:
- REDIS_URL environment variable pointing to a running Redis, or
- Testcontainers for Redis (redis:7-alpine) available locally.

Mark: redis
"""

from __future__ import annotations

import os

import pytest

from pattern_stack.atoms.cache.factory import get_cache, reset_cache

try:
    from testcontainers.redis import RedisContainer  # type: ignore

    HAS_TESTCONTAINERS = True
except Exception:
    HAS_TESTCONTAINERS = False

pytestmark = pytest.mark.redis


@pytest.fixture(scope="session")
def redis_url() -> str:
    if url := os.getenv("REDIS_URL"):
        return url
    if HAS_TESTCONTAINERS:
        with RedisContainer("redis:7-alpine") as c:
            # Build Redis URL from container host and port
            host = c.get_container_host_ip()
            port = c.get_exposed_port(6379)
            yield f"redis://{host}:{port}"
            return
    pytest.skip("No REDIS_URL and Testcontainers not available; skipping Redis tests.")


@pytest.fixture(autouse=True)
def configure_cache_for_redis(redis_url: str):
    # Save original values
    original_cache_backend = os.environ.get("CACHE_BACKEND")
    original_redis_url = os.environ.get("REDIS_URL")
    original_allow_clear = os.environ.get("CACHE_ALLOW_GLOBAL_CLEAR")

    # Prefer env-vars so settings pick them up naturally
    os.environ["CACHE_BACKEND"] = "redis"
    os.environ["REDIS_URL"] = redis_url
    # Safety: allow flush in tests only
    os.environ["CACHE_ALLOW_GLOBAL_CLEAR"] = "true"

    # Clear the settings cache so it picks up new env vars
    from pattern_stack.atoms.config.settings import get_settings

    get_settings.cache_clear()

    # Reset factory singleton before each test to ensure Redis is used
    reset_cache()

    yield

    # Restore original environment variables
    if original_cache_backend is None:
        os.environ.pop("CACHE_BACKEND", None)
    else:
        os.environ["CACHE_BACKEND"] = original_cache_backend

    if original_redis_url is None:
        os.environ.pop("REDIS_URL", None)
    else:
        os.environ["REDIS_URL"] = original_redis_url

    if original_allow_clear is None:
        os.environ.pop("CACHE_ALLOW_GLOBAL_CLEAR", None)
    else:
        os.environ["CACHE_ALLOW_GLOBAL_CLEAR"] = original_allow_clear

    # Clear settings cache again to restore original state
    get_settings.cache_clear()

    # Reset factory singleton
    reset_cache()


@pytest.mark.asyncio
async def test_set_get_delete_roundtrip() -> None:
    cache = get_cache()
    await cache.clear()  # global clear permitted by test setting

    await cache.set("k", {"a": 1}, ttl=2, namespace="ns")
    v = await cache.get("k", namespace="ns")
    assert v == {"a": 1}

    ok = await cache.delete("k", namespace="ns")
    assert ok is True
    assert await cache.get("k", namespace="ns") is None


@pytest.mark.asyncio
async def test_namespace_clear_only() -> None:
    cache = get_cache()
    await cache.clear()  # global clear

    await cache.set("k1", {"v": 1}, ttl=10, namespace="a")
    await cache.set("k2", {"v": 2}, ttl=10, namespace="b")

    await cache.clear(namespace="a")

    assert await cache.get("k1", namespace="a") is None
    assert await cache.get("k2", namespace="b") == {"v": 2}


@pytest.mark.asyncio
async def test_json_only_enforced() -> None:
    cache = get_cache()
    await cache.clear()

    class NotJSON:  # non-serializable
        pass

    with pytest.raises(TypeError):
        await cache.set("bad", NotJSON(), ttl=10)
