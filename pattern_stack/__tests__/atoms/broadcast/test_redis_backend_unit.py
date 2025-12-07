"""Unit tests for the Redis broadcast backend that don't require Redis.

These tests cover initialization, channel name handling, and properties
without needing a live Redis connection.
"""

from __future__ import annotations

import pytest

from pattern_stack.atoms.broadcast.backends.redis import RedisBroadcastBackend


class TestRedisBroadcastBackendUnit:
    """Unit tests that don't require Redis."""

    def test_initialization(self) -> None:
        """Test backend initializes with correct settings."""
        backend = RedisBroadcastBackend(
            redis_url="redis://localhost:6379/0",
            channel_prefix="test",
        )

        assert backend._redis_url == "redis://localhost:6379/0"
        assert backend._channel_prefix == "test"
        assert backend._redis is None
        assert backend._pubsub is None
        assert backend._subscriptions == {}
        assert backend._listener_task is None

    def test_default_channel_prefix(self) -> None:
        """Test default channel prefix is 'sync'."""
        backend = RedisBroadcastBackend(redis_url="redis://localhost:6379/0")

        assert backend._channel_prefix == "sync"

    def test_make_channel_name(self) -> None:
        """Test channel name generation with prefix."""
        backend = RedisBroadcastBackend(
            redis_url="redis://localhost:6379/0",
            channel_prefix="myprefix",
        )

        assert backend._make_channel_name("orders") == "myprefix:orders"
        assert backend._make_channel_name("products") == "myprefix:products"
        assert backend._make_channel_name("") == "myprefix:"

    def test_extract_channel(self) -> None:
        """Test channel extraction from prefixed name."""
        backend = RedisBroadcastBackend(
            redis_url="redis://localhost:6379/0",
            channel_prefix="myprefix",
        )

        # Valid prefix
        assert backend._extract_channel("myprefix:orders") == "orders"
        assert backend._extract_channel("myprefix:products") == "products"
        assert backend._extract_channel("myprefix:") == ""

        # Wrong prefix
        assert backend._extract_channel("other:orders") is None
        assert backend._extract_channel("orders") is None

    def test_supports_push(self) -> None:
        """Test that Redis backend reports push support."""
        backend = RedisBroadcastBackend(redis_url="redis://localhost:6379/0")

        assert backend.supports_push is True

    @pytest.mark.asyncio
    async def test_close_when_not_connected(self) -> None:
        """Test close() works even when never connected."""
        backend = RedisBroadcastBackend(redis_url="redis://localhost:6379/0")

        # Should not raise when closing without ever connecting
        await backend.close()

        assert backend._redis is None
        assert backend._pubsub is None
        assert backend._listener_task is None

    @pytest.mark.asyncio
    async def test_health_check_when_not_connected(self) -> None:
        """Test health check fails gracefully when Redis unavailable."""
        backend = RedisBroadcastBackend(redis_url="redis://nonexistent-host:6379/0")

        # Should return False, not raise
        result = await backend.health_check()
        assert result is False

    @pytest.mark.asyncio
    async def test_context_manager_when_not_connected(self) -> None:
        """Test async context manager works without connection."""
        async with RedisBroadcastBackend(
            redis_url="redis://localhost:6379/0"
        ) as backend:
            assert backend._redis is None

        # After exit, should be cleaned up
        assert backend._redis is None
