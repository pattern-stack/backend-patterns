"""Tests for the BroadcastBackend base contract.

These tests verify that all broadcast backend implementations
satisfy the abstract interface requirements.
"""

from __future__ import annotations

from typing import Any

import pytest

from pattern_stack.atoms.broadcast.backends.memory import MemoryBroadcastBackend
from pattern_stack.atoms.broadcast.backends.noop import NoopBroadcastBackend


@pytest.fixture
def memory_backend() -> MemoryBroadcastBackend:
    """Create a memory broadcast backend for testing."""
    return MemoryBroadcastBackend()


@pytest.fixture
def noop_backend() -> NoopBroadcastBackend:
    """Create a noop broadcast backend for testing."""
    return NoopBroadcastBackend()


class TestBroadcastBackendContract:
    """Test that backends implement the contract correctly."""

    @pytest.mark.asyncio
    async def test_memory_backend_implements_broadcast(
        self, memory_backend: MemoryBroadcastBackend
    ) -> None:
        """Test that memory backend has broadcast method."""
        # Should not raise
        await memory_backend.broadcast("test", "test.event", {"key": "value"})

    @pytest.mark.asyncio
    async def test_memory_backend_implements_subscribe(
        self, memory_backend: MemoryBroadcastBackend
    ) -> None:
        """Test that memory backend has subscribe method."""
        received: list[tuple[str, dict[str, Any]]] = []

        async def handler(event_type: str, payload: dict[str, Any]) -> None:
            received.append((event_type, payload))

        await memory_backend.subscribe("test", handler)
        assert memory_backend.get_subscriber_count("test") == 1

    @pytest.mark.asyncio
    async def test_memory_backend_implements_unsubscribe(
        self, memory_backend: MemoryBroadcastBackend
    ) -> None:
        """Test that memory backend has unsubscribe method."""

        async def handler(event_type: str, payload: dict[str, Any]) -> None:
            pass

        await memory_backend.subscribe("test", handler)
        await memory_backend.unsubscribe("test")
        assert memory_backend.get_subscriber_count("test") == 0

    @pytest.mark.asyncio
    async def test_memory_backend_implements_health_check(
        self, memory_backend: MemoryBroadcastBackend
    ) -> None:
        """Test that memory backend has health_check method."""
        assert await memory_backend.health_check() is True

    @pytest.mark.asyncio
    async def test_memory_backend_implements_close(
        self, memory_backend: MemoryBroadcastBackend
    ) -> None:
        """Test that memory backend has close method."""
        await memory_backend.close()  # Should not raise

    def test_memory_backend_supports_push(
        self, memory_backend: MemoryBroadcastBackend
    ) -> None:
        """Test that memory backend reports push support."""
        assert memory_backend.supports_push is True

    @pytest.mark.asyncio
    async def test_noop_backend_implements_broadcast(
        self, noop_backend: NoopBroadcastBackend
    ) -> None:
        """Test that noop backend has broadcast method."""
        await noop_backend.broadcast("test", "test.event", {"key": "value"})

    @pytest.mark.asyncio
    async def test_noop_backend_implements_health_check(
        self, noop_backend: NoopBroadcastBackend
    ) -> None:
        """Test that noop backend has health_check method."""
        assert await noop_backend.health_check() is True

    def test_noop_backend_does_not_support_push(
        self, noop_backend: NoopBroadcastBackend
    ) -> None:
        """Test that noop backend reports no push support."""
        assert noop_backend.supports_push is False

    @pytest.mark.asyncio
    async def test_context_manager_protocol(
        self, memory_backend: MemoryBroadcastBackend
    ) -> None:
        """Test that backends support async context manager protocol."""
        async with memory_backend as backend:
            await backend.broadcast("test", "test.event", {})
        # After exit, subscriptions should be cleared
        assert memory_backend.get_all_channels() == []
