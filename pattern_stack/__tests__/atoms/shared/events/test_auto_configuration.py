"""Unit tests for event store auto-configuration.

This test suite validates the automatic configuration and initialization
of the event store based on settings, including lazy initialization,
backend selection, caching behavior, and logging.
"""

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


class TestAutoConfigurationBasics:
    """Test basic auto-configuration functionality."""

    def test_lazy_initialization(self, monkeypatch):
        """Test that event store is lazily initialized on first access."""
        # Mock settings to use memory backend
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Before calling get_event_store, no initialization should occur
            from pattern_stack.atoms.shared.events import factory

            assert factory._event_store is None

            # First call initializes
            store = get_event_store()
            assert store is not None
            assert factory._event_store is not None

    def test_singleton_pattern(self, monkeypatch):
        """Test that get_event_store returns the same instance."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store1 = get_event_store()
            store2 = get_event_store()

            # Should return the exact same instance
            assert store1 is store2

    def test_reset_clears_singleton(self, monkeypatch):
        """Test that reset_event_store clears the singleton instance."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store1 = get_event_store()

            # Reset should clear the instance
            reset_event_store()

            # Next call should create a new instance
            store2 = get_event_store()

            # Should be different instances
            assert store1 is not store2


class TestBackendSelection:
    """Test backend selection logic."""

    def test_memory_backend_selection(self, monkeypatch, caplog):
        """Test that memory backend is selected when configured."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 5000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            # Should be MemoryEventStore
            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store, MemoryEventStore)

            # Should log initialization
            assert "Initializing event store with backend: memory" in caplog.text
            assert "Event store initialized with memory backend" in caplog.text

    def test_database_backend_selection(self, monkeypatch, caplog):
        """Test that database backend is selected when configured."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "database"
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            # Should be DatabaseEventStore
            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)

            # Should log initialization
            assert "Initializing event store with backend: database" in caplog.text
            assert "Event store initialized with database backend" in caplog.text

    def test_default_backend_is_database(self, monkeypatch, caplog):
        """Test that database is the default backend if not specified."""
        mock_settings = MagicMock()
        # Don't set EVENT_BACKEND - should default to database
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Mock getattr to return default
            with patch(
                "pattern_stack.atoms.shared.events.factory.getattr"
            ) as mock_getattr:
                # Make getattr return "database" when EVENT_BACKEND is not found
                def getattr_side_effect(obj, attr, default=None):
                    if attr == "EVENT_BACKEND":
                        return default
                    if attr == "EVENT_PUBLISH_TO_BUS":
                        return True
                    return getattr(obj, attr) if hasattr(obj, attr) else default

                mock_getattr.side_effect = getattr_side_effect

                store = get_event_store()

                from pattern_stack.atoms.shared.events.backends.database import (
                    DatabaseEventStore,
                )

                assert isinstance(store, DatabaseEventStore)
                assert "Initializing event store with backend: database" in caplog.text


class TestBackendConfiguration:
    """Test backend-specific configuration."""

    def test_memory_backendmax_events(self, monkeypatch):
        """Test that memory backend respects max_events configuration."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 9999

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            # Check that max_events was passed
            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store, MemoryEventStore)
            assert store.max_events == 9999

    def test_memory_backend_defaultmax_events(self, monkeypatch):
        """Test that memory backend uses default max_events if not specified."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        # Don't set EVENT_MEMORY_MAX_EVENTS

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ), patch(
            "pattern_stack.atoms.shared.events.factory.getattr"
        ) as mock_getattr:

            def getattr_side_effect(obj, attr, default=None):
                if attr == "EVENT_BACKEND":
                    return "memory"
                if attr == "EVENT_MEMORY_MAX_EVENTS":
                    return default
                return getattr(obj, attr) if hasattr(obj, attr) else default

            mock_getattr.side_effect = getattr_side_effect

            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.memory import (
                MemoryEventStore,
            )

            assert isinstance(store, MemoryEventStore)
            assert store.max_events == 10000  # Default value

    def test_database_backendpublish_to_bus(self, monkeypatch):
        """Test that database backend respects publish_to_bus configuration."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "database"
        mock_settings.EVENT_PUBLISH_TO_BUS = False

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)
            assert store.publish_to_bus is False

    def test_database_backend_defaultpublish_to_bus(self, monkeypatch):
        """Test that database backend defaults publish_to_bus to True."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "database"
        # Don't set EVENT_PUBLISH_TO_BUS

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ), patch(
            "pattern_stack.atoms.shared.events.factory.getattr"
        ) as mock_getattr:

            def getattr_side_effect(obj, attr, default=None):
                if attr == "EVENT_BACKEND":
                    return "database"
                if attr == "EVENT_PUBLISH_TO_BUS":
                    return default
                return getattr(obj, attr) if hasattr(obj, attr) else default

            mock_getattr.side_effect = getattr_side_effect

            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)
            assert store.publish_to_bus is True


class TestInvalidBackend:
    """Test handling of invalid backend configuration."""

    def test_unknown_backend_raises_error(self, monkeypatch):
        """Test that unknown backend raises ValueError."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "invalid_backend"

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ), pytest.raises(
            ValueError, match="Unknown event backend: invalid_backend"
        ):
            get_event_store()

    def test_redis_backend_raises_not_implemented(self, monkeypatch):
        """Test that redis backend raises NotImplementedError."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "redis"

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ), pytest.raises(
            NotImplementedError, match="Redis backend is not yet implemented"
        ):
            get_event_store()


class TestLogging:
    """Test logging behavior during auto-configuration."""

    def test_initialization_logging(self, monkeypatch, caplog):
        """Test that initialization is properly logged."""
        import logging

        caplog.set_level(logging.INFO)

        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            get_event_store()

            # Should log both initialization start and completion
            assert "Initializing event store with backend: memory" in caplog.text
            assert "Event store initialized with memory backend" in caplog.text

    def test_reset_logging(self, monkeypatch, caplog):
        """Test that reset is properly logged."""
        import logging

        caplog.set_level(logging.DEBUG)

        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 1000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Initialize
            get_event_store()

            # Clear logs
            caplog.clear()

            # Reset
            reset_event_store()

            # Should log reset
            assert "Resetting event store instance" in caplog.text

    def test_no_reset_logging_when_not_initialized(self, caplog):
        """Test that reset doesn't log when store not initialized."""
        import logging

        caplog.set_level(logging.DEBUG)

        # Reset without initializing
        reset_event_store()

        # Should not log anything since store is None
        assert "Resetting event store instance" not in caplog.text


class TestExplicitConfiguration:
    """Test EventStoreConfig explicit configuration methods."""

    def test_configure_for_testing(self, caplog):
        """Test configure_for_testing creates memory backend."""
        from pattern_stack.atoms.shared.events.factory import EventStoreConfig

        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

        assert isinstance(store, MemoryEventStore)
        assert store.max_events == 1000  # Testing default
        assert store.publish_to_bus is False

        # Should log configuration
        assert "Event store configured for testing with memory backend" in caplog.text

    def test_configure_for_testing_default_publish(self):
        """Test configure_for_testing defaults to publish_to_bus=True."""
        from pattern_stack.atoms.shared.events.factory import EventStoreConfig

        EventStoreConfig.configure_for_testing()

        store = get_event_store()

        from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

        assert isinstance(store, MemoryEventStore)
        assert store.publish_to_bus is True

    def test_configure_for_production(self, monkeypatch, caplog):
        """Test configure_for_production creates database backend."""
        from pattern_stack.atoms.shared.events.factory import EventStoreConfig

        # Mock get_session_manager
        mock_session_manager = MagicMock()
        mock_session_manager.get_session = MagicMock()

        with patch(
            "pattern_stack.atoms.data.session.get_session_manager",
            return_value=mock_session_manager,
        ):
            EventStoreConfig.configure_for_production(
                database_url="postgresql+asyncpg://test:test@localhost/test",
                publish_to_bus=False,
            )

            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)
            assert store.publish_to_bus is False

            # Should log configuration
            assert (
                "Event store configured for production with database backend"
                in caplog.text
            )

    def test_configure_for_production_uses_settings_database_url(
        self, monkeypatch, caplog
    ):
        """Test configure_for_production falls back to settings DATABASE_URL."""
        from pattern_stack.atoms.shared.events.factory import EventStoreConfig

        # Mock settings
        mock_settings = MagicMock()
        mock_settings.DATABASE_URL = (
            "postgresql+asyncpg://settings:settings@localhost/settings"
        )

        # Mock get_session_manager
        mock_session_manager = MagicMock()
        mock_session_manager.get_session = MagicMock()

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ), patch(
            "pattern_stack.atoms.data.session.get_session_manager",
            return_value=mock_session_manager,
        ) as mock_get_sm:
            # Call without database_url
            EventStoreConfig.configure_for_production(publish_to_bus=True)

            # Should have called get_session_manager with settings DATABASE_URL
            mock_get_sm.assert_called_once_with(mock_settings.DATABASE_URL)

            store = get_event_store()

            from pattern_stack.atoms.shared.events.backends.database import (
                DatabaseEventStore,
            )

            assert isinstance(store, DatabaseEventStore)

    def test_explicit_config_resets_existing_store(self, monkeypatch):
        """Test that explicit configuration resets existing store."""
        from pattern_stack.atoms.shared.events.factory import EventStoreConfig

        # Initialize with auto-config
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = "memory"
        mock_settings.EVENT_MEMORY_MAX_EVENTS = 9999

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store1 = get_event_store()
            assert store1.max_events == 9999

        # Reconfigure for testing
        EventStoreConfig.configure_for_testing()
        store2 = get_event_store()

        # Should be different instance with different config
        assert store1 is not store2
        assert store2.max_events == 1000
