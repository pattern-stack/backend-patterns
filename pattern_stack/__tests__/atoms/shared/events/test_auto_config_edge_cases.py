"""Edge case tests for event store auto-configuration.

This test suite validates edge cases and error scenarios in the event
store auto-configuration, including concurrent access, invalid configurations,
connection failures, and re-configuration scenarios.
"""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.atoms.shared.events.factory import (
    get_event_store,
    reset_event_store,
)


@pytest.fixture(autouse=True)
def reset_store():
    """Reset the event store before each test."""
    reset_event_store()
    yield
    reset_event_store()


class TestConcurrentAccess:
    """Test concurrent access to auto-configuration."""

    @pytest.mark.skipif(
        os.environ.get("PYTEST_XDIST_WORKER") is not None,
        reason="Thread-safety test incompatible with parallel execution",
    )
    def test_concurrent_initialization_returns_same_instance(self, monkeypatch):
        """Test that concurrent calls to get_event_store return the same instance."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Use a thread pool to simulate concurrent access
            with ThreadPoolExecutor(max_workers=10) as executor:
                futures = [executor.submit(get_event_store) for _ in range(10)]
                stores = [future.result() for future in futures]

            # All should be the same instance
            first_store = stores[0]
            assert all(store is first_store for store in stores)

    @pytest.mark.skipif(
        os.environ.get("PYTEST_XDIST_WORKER") is not None,
        reason="Thread-safety test incompatible with parallel execution",
    )
    def test_reset_during_concurrent_access(self, monkeypatch):
        """Test reset behavior during concurrent access."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            stores = []
            reset_called = threading.Event()

            def get_store_task():
                """Task that gets a store."""
                return get_event_store()

            def reset_task():
                """Task that resets the store."""
                reset_called.wait()  # Wait for signal
                reset_event_store()

            # Start with initialization
            store1 = get_event_store()
            stores.append(store1)

            # Signal reset and run concurrent operations
            reset_called.set()
            with ThreadPoolExecutor(max_workers=5) as executor:
                # Submit reset task
                reset_future = executor.submit(reset_task)

                # Submit get tasks
                get_futures = [executor.submit(get_store_task) for _ in range(4)]

                # Wait for all to complete
                reset_future.result()
                stores.extend([f.result() for f in get_futures])

            # After reset, new instances should be created
            # Some stores might be the old instance, some the new
            # But we shouldn't crash or have inconsistent state
            assert len(stores) > 0
            assert all(store is not None for store in stores)

    def test_multiple_resets_in_sequence(self, monkeypatch):
        """Test multiple consecutive resets."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            stores = []

            # Initialize, reset, initialize pattern
            for _ in range(5):
                store = get_event_store()
                stores.append(store)
                reset_event_store()

            # Each should be a distinct instance
            assert len({id(store) for store in stores}) == 5


class TestMissingSettings:
    """Test handling of missing or incomplete settings."""

    def test_settings_without_database_url_attribute(self, monkeypatch):
        """Test handling when settings object lacks DATABASE_URL."""
        # Create settings without DATABASE_URL for configure_for_production
        mock_settings = MagicMock(spec=[])  # Empty spec - no attributes
        del mock_settings.DATABASE_URL  # Ensure no DATABASE_URL

        from pattern_stack.atoms.shared.events.factory import EventStoreConfig

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Should raise AttributeError when trying to access DATABASE_URL
            with pytest.raises(AttributeError):
                EventStoreConfig.configure_for_production()

    def test_settings_with_none_backend(self, monkeypatch):
        """Test handling when EVENT_BACKEND is None - should auto-detect."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = None
        mock_settings.DATABASE_URL = "postgresql://test:test@localhost/test"

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # None should trigger auto-detection, not an error
            store = get_event_store()
            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)

    def test_settings_with_empty_string_backend(self, monkeypatch):
        """Test handling when EVENT_BACKEND is empty string - should raise error."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = ""

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Empty string should be treated as unknown backend
            with pytest.raises(ValueError, match="Unknown event backend: "):
                get_event_store()


class TestReconfigurationScenarios:
    """Test re-configuration scenarios."""

    def test_reconfigure_from_database_to_memory(self, monkeypatch):
        """Test switching from database to memory backend."""
        # Start with database backend
        mock_settings_db = MagicMock()
        mock_settings_db.EVENT_BACKEND = "database"
        mock_settings_db.EVENT_PUBLISH_TO_BUS = True

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings_db,
        ):
            store1 = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store1, DatabaseEventStore)

        # Reset and switch to memory
        reset_event_store()

        mock_settings_mem = MagicMock()
        mock_settings_mem.EVENT_BACKEND = "memory"
        mock_settings_mem.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings_mem,
        ):
            store2 = get_event_store()

            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store2, MemoryEventStore)
            assert store1 is not store2

    def test_reconfigure_from_memory_to_database(self, monkeypatch):
        """Test switching from memory to database backend."""
        # Start with memory backend
        mock_settings_mem = MagicMock()
        mock_settings_mem.EVENT_BACKEND = "memory"
        mock_settings_mem.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings_mem,
        ):
            store1 = get_event_store()

            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store1, MemoryEventStore)

        # Reset and switch to database
        reset_event_store()

        mock_settings_db = MagicMock()
        mock_settings_db.EVENT_BACKEND = "database"
        mock_settings_db.EVENT_PUBLISH_TO_BUS = True

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings_db,
        ):
            store2 = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store2, DatabaseEventStore)
            assert store1 is not store2

    def test_reconfigure_with_different_parameters(self, monkeypatch):
        """Test reconfiguring same backend with different parameters."""
        # Start with memory backend with small max_events
        mock_settings1 = MagicMock()
        mock_settings1.EVENT_BACKEND = "memory"
        mock_settings1.EVENT_MEMORY_MAX_EVENTS = 100

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings1,
        ):
            store1 = get_event_store()
            assert store1.max_events == 100

        # Reset and reconfigure with larger max_events
        reset_event_store()

        mock_settings2 = MagicMock()
        mock_settings2.EVENT_BACKEND = "memory"
        mock_settings2.EVENT_MEMORY_MAX_EVENTS = 10000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings2,
        ):
            store2 = get_event_store()
            assert store2.max_events == 10000
            assert store1 is not store2


class TestEdgeCaseBackendValues:
    """Test edge case backend configuration values."""

    def test_backend_with_mixed_case(self, monkeypatch):
        """Test that backend names are case-sensitive."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "Memory"  # Capital M

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Should fail - case-sensitive
            with pytest.raises(ValueError, match="Unknown event backend: Memory"):
                get_event_store()

    def test_backend_with_whitespace(self, monkeypatch):
        """Test that backend names with whitespace are invalid."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = " memory "

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Should fail - whitespace not trimmed
            with pytest.raises(ValueError, match="Unknown event backend:  memory "):
                get_event_store()

    def test_backend_as_integer(self, monkeypatch):
        """Test handling when backend is set to an integer."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = 123

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Should fail with integer backend
            with pytest.raises(ValueError, match="Unknown event backend: 123"):
                get_event_store()


class TestMemoryBackendEdgeCases:
    """Test edge cases specific to memory backend."""

    def test_memory_backend_with_zeromax_events(self, monkeypatch):
        """Test memory backend with max_events=0."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 0

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store, MemoryEventStore)
            assert store.max_events == 0

    def test_memory_backend_with_negativemax_events(self, monkeypatch):
        """Test memory backend with negative max_events."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = -100

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store, MemoryEventStore)
            # Backend should handle negative values appropriately
            assert store.max_events == -100

    def test_memory_backend_with_very_largemax_events(self, monkeypatch):
        """Test memory backend with very large max_events."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1_000_000_000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store, MemoryEventStore)
            assert store.max_events == 1_000_000_000


class TestDatabaseBackendEdgeCases:
    """Test edge cases specific to database backend."""

    def test_database_backend_with_nonepublish_to_bus(self, monkeypatch):
        """Test database backend when publish_to_bus is None."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "database"
        mock_settings.EVENT_PUBLISH_TO_BUS = None

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)
            # None should be treated as falsy
            assert store.publish_to_bus is None

    def test_database_backend_with_invalidpublish_to_bus_type(self, monkeypatch):
        """Test database backend when publish_to_bus is not a boolean."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "database"
        mock_settings.EVENT_PUBLISH_TO_BUS = "yes"  # String instead of bool

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)
            # Should accept the string value (truthy)
            assert store.publish_to_bus == "yes"


class TestDisableAndReEnable:
    """Test disabling and re-enabling event store."""

    def test_disable_by_setting_to_none(self, monkeypatch):
        """Test that store can be disabled by setting to None."""
        from pattern_stack.atoms.shared.events import factory

        # Initialize normally
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()
            assert store is not None

        # Manually set to None to disable
        factory._event_store = None

        # Re-initialize
        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            new_store = get_event_store()
            assert new_store is not None
            assert new_store is not store

    def test_multiple_resets_dont_cause_errors(self, monkeypatch):
        """Test that multiple resets without initialization don't cause errors."""
        # Reset multiple times without initializing
        for _ in range(5):
            reset_event_store()

        # Should still work normally
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()
            assert store is not None
