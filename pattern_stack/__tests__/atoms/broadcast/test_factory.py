"""Tests for the broadcast factory."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from pattern_stack.atoms.broadcast.backends.memory import MemoryBroadcastBackend
from pattern_stack.atoms.broadcast.backends.noop import NoopBroadcastBackend
from pattern_stack.atoms.broadcast.factory import get_broadcast, reset_broadcast


@pytest.fixture(autouse=True)
def reset_singleton() -> None:
    """Reset broadcast singleton before each test."""
    reset_broadcast()
    yield
    reset_broadcast()


def test_get_broadcast_returns_singleton() -> None:
    """Test that get_broadcast returns the same instance."""
    instance1 = get_broadcast()
    instance2 = get_broadcast()
    assert instance1 is instance2


def test_default_backend_is_memory() -> None:
    """Test that default backend is MemoryBroadcastBackend."""
    backend = get_broadcast()
    assert isinstance(backend, MemoryBroadcastBackend)


def test_noop_backend_when_configured() -> None:
    """Test that noop backend is used when configured."""
    with patch(
        "pattern_stack.atoms.broadcast.factory.get_settings"
    ) as mock_settings:
        mock_settings.return_value.BROADCAST_BACKEND = "noop"
        mock_settings.return_value.REDIS_URL = None
        mock_settings.return_value.BROADCAST_CHANNEL_PREFIX = "sync"

        reset_broadcast()
        backend = get_broadcast()
        assert isinstance(backend, NoopBroadcastBackend)


def test_memory_fallback_when_redis_url_missing() -> None:
    """Test that memory backend is used when Redis requested but URL missing."""
    with patch(
        "pattern_stack.atoms.broadcast.factory.get_settings"
    ) as mock_settings:
        mock_settings.return_value.BROADCAST_BACKEND = "redis"
        mock_settings.return_value.REDIS_URL = None  # No URL
        mock_settings.return_value.BROADCAST_CHANNEL_PREFIX = "sync"

        reset_broadcast()
        backend = get_broadcast()
        assert isinstance(backend, MemoryBroadcastBackend)


def test_reset_broadcast_clears_singleton() -> None:
    """Test that reset_broadcast clears the singleton."""
    instance1 = get_broadcast()
    reset_broadcast()
    instance2 = get_broadcast()
    assert instance1 is not instance2
