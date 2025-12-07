"""Tests for the Redis broadcast backend.

These tests require a running Redis instance and are marked with @pytest.mark.redis.
Run with: pytest -m redis
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

import pytest

# Mark all tests in this module as requiring Redis
pytestmark = [pytest.mark.redis, pytest.mark.integration]


def redis_available() -> bool:
    """Check if Redis is available for testing."""
    try:
        import redis

        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        client = redis.from_url(redis_url)
        client.ping()
        client.close()
        return True
    except Exception:
        return False


# Skip all tests in this module if Redis is not available
pytestmark.append(
    pytest.mark.skipif(
        not redis_available(),
        reason="Redis not available (set REDIS_URL or start Redis locally)",
    )
)


@pytest.fixture
async def redis_backend():
    """Create a Redis broadcast backend for testing.

    Requires REDIS_URL environment variable or defaults to localhost.
    """
    from pattern_stack.atoms.broadcast.backends.redis import RedisBroadcastBackend

    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    backend = RedisBroadcastBackend(
        redis_url=redis_url,
        channel_prefix="test_sync",  # Use test prefix to avoid conflicts
    )

    yield backend

    await backend.close()


@pytest.mark.asyncio
async def test_redis_health_check(redis_backend) -> None:
    """Test Redis health check."""
    result = await redis_backend.health_check()
    assert result is True


@pytest.mark.asyncio
async def test_redis_broadcast_and_subscribe(redis_backend) -> None:
    """Test basic broadcast and subscribe flow."""
    received: list[tuple[str, dict[str, Any]]] = []
    receive_event = asyncio.Event()

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        received.append((event_type, payload))
        receive_event.set()

    await redis_backend.subscribe("orders", handler)

    # Give subscriber time to connect
    await asyncio.sleep(0.1)

    await redis_backend.broadcast("orders", "order.created", {"id": "123"})

    # Wait for message or timeout
    try:
        await asyncio.wait_for(receive_event.wait(), timeout=2.0)
    except asyncio.TimeoutError:
        pytest.fail("Did not receive message within timeout")

    assert len(received) == 1
    assert received[0] == ("order.created", {"id": "123"})


@pytest.mark.asyncio
async def test_redis_unsubscribe(redis_backend) -> None:
    """Test unsubscribe stops receiving messages."""
    received: list[str] = []

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        received.append(event_type)

    await redis_backend.subscribe("orders", handler)
    await asyncio.sleep(0.1)

    await redis_backend.unsubscribe("orders")
    await asyncio.sleep(0.1)

    await redis_backend.broadcast("orders", "order.created", {})
    await asyncio.sleep(0.2)

    # Should not have received the message
    assert len(received) == 0


@pytest.mark.asyncio
async def test_redis_supports_push(redis_backend) -> None:
    """Test that Redis backend reports push support."""
    assert redis_backend.supports_push is True


@pytest.mark.asyncio
async def test_redis_channel_prefix(redis_backend) -> None:
    """Test that channel prefix is applied correctly."""
    # The backend uses "test_sync" prefix
    channel_name = redis_backend._make_channel_name("orders")
    assert channel_name == "test_sync:orders"

    # Test extraction
    extracted = redis_backend._extract_channel("test_sync:orders")
    assert extracted == "orders"

    # Test extraction with wrong prefix
    extracted = redis_backend._extract_channel("wrong:orders")
    assert extracted is None


@pytest.mark.asyncio
async def test_redis_close_cleanup(redis_backend) -> None:
    """Test that close properly cleans up resources."""

    async def handler(event_type: str, payload: dict[str, Any]) -> None:
        pass

    await redis_backend.subscribe("test", handler)
    await asyncio.sleep(0.1)

    await redis_backend.close()

    # After close, connections should be None
    assert redis_backend._redis is None
    assert redis_backend._pubsub is None
    assert redis_backend._listener_task is None
