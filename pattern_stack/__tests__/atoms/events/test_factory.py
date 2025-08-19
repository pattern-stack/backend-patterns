"""Tests for event store factory."""

import pytest

from pattern_stack.atoms.events import (
    EventStoreConfig,
    get_event_store,
    reset_event_store,
)


class TestEventStoreFactory:
    """Test the event store factory functionality."""

    def teardown_method(self):
        """Reset event store after each test."""
        reset_event_store()

    def test_get_event_store_singleton(self):
        """Test that get_event_store returns singleton."""
        store1 = get_event_store()
        store2 = get_event_store()

        assert store1 is store2

    def test_reset_event_store(self):
        """Test resetting the event store."""
        store1 = get_event_store()
        reset_event_store()
        store2 = get_event_store()

        assert store1 is not store2

    def test_configure_for_testing(self):
        """Test configuring for testing environment."""
        EventStoreConfig.configure_for_testing()

        store = get_event_store()

        # Should be MemoryEventStore
        from pattern_stack.atoms.events import MemoryEventStore

        assert isinstance(store, MemoryEventStore)

    @pytest.mark.asyncio
    async def test_event_store_health(self):
        """Test getting event store health."""
        from pattern_stack.atoms.events import get_event_store_health

        EventStoreConfig.configure_for_testing()

        health = await get_event_store_health()

        assert "status" in health
        assert health["status"] == "healthy"
        assert health["backend"] == "memory"

    @pytest.mark.asyncio
    async def test_cleanup_expired_events(self):
        """Test cleanup expired events helper."""
        from pattern_stack.atoms.events import cleanup_expired_events

        EventStoreConfig.configure_for_testing()

        # Should not fail even with no expired events
        count = await cleanup_expired_events()
        assert count >= 0
