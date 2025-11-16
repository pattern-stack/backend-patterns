"""Tests for event store factory auto-configuration."""

import logging
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.atoms.shared.events.backends.database import DatabaseEventStore
from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore
from pattern_stack.atoms.shared.events.factory import (
    EventStoreConfig,
    get_event_store,
    reset_event_store,
)


@pytest.fixture(autouse=True)
def reset_store():
    """Reset event store before each test."""
    reset_event_store()
    yield
    reset_event_store()


class TestEventStoreAutoConfiguration:
    """Test auto-configuration of event store based on DATABASE_URL."""

    def test_auto_config_with_database_url_present(self, caplog):
        """Test auto-configuration creates DatabaseEventStore when DATABASE_URL exists."""
        # Create mock settings with DATABASE_URL
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = None  # Use auto-detection
        mock_settings.DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/test_db"
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        with (
            patch(
                "pattern_stack.atoms.config.settings.get_settings",
                return_value=mock_settings,
            ),
            caplog.at_level(logging.INFO),
        ):
            store = get_event_store()

            # Verify correct backend was created
            assert isinstance(store, DatabaseEventStore)

            # Verify INFO logging for database configuration
            assert any(
                "database" in record.message.lower() and record.levelname == "INFO"
                for record in caplog.records
            ), "Should log INFO message about database backend"

    def test_auto_config_without_database_url_falls_back_to_memory(self, caplog):
        """Test auto-configuration falls back to MemoryEventStore when DATABASE_URL is missing."""
        # Create mock settings without DATABASE_URL attribute
        mock_settings = MagicMock(spec=[])  # Empty spec means no attributes
        # Ensure hasattr returns False
        delattr(mock_settings, "DATABASE_URL") if hasattr(
            mock_settings, "DATABASE_URL"
        ) else None

        with (
            patch(
                "pattern_stack.atoms.config.settings.get_settings",
                return_value=mock_settings,
            ),
            caplog.at_level(logging.WARNING),
        ):
            store = get_event_store()

            # Verify memory backend was created
            assert isinstance(store, MemoryEventStore)

            # Verify WARNING logging for memory fallback
            assert any(
                "memory" in record.message.lower()
                and "auto-configured" in record.message.lower()
                and record.levelname == "WARNING"
                for record in caplog.records
            ), "Should log WARNING message about memory backend auto-configuration"

    def test_auto_config_with_none_database_url_falls_back_to_memory(self, caplog):
        """Test auto-configuration falls back when DATABASE_URL is None."""
        # Create mock settings with DATABASE_URL = None
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = None  # Use auto-detection
        mock_settings.DATABASE_URL = None
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        with (
            patch(
                "pattern_stack.atoms.config.settings.get_settings",
                return_value=mock_settings,
            ),
            caplog.at_level(logging.WARNING),
        ):
            store = get_event_store()

            # Verify memory backend was created
            assert isinstance(store, MemoryEventStore)

            # Verify WARNING logging
            assert any(record.levelname == "WARNING" for record in caplog.records), (
                "Should log WARNING for fallback to memory"
            )

    def test_auto_config_with_empty_database_url_falls_back_to_memory(self, caplog):
        """Test auto-configuration falls back when DATABASE_URL is empty string."""
        # Create mock settings with empty DATABASE_URL
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = None  # Use auto-detection
        mock_settings.DATABASE_URL = ""
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        with (
            patch(
                "pattern_stack.atoms.config.settings.get_settings",
                return_value=mock_settings,
            ),
            caplog.at_level(logging.WARNING),
        ):
            store = get_event_store()

            # Verify memory backend was created
            assert isinstance(store, MemoryEventStore)

    def test_explicit_config_takes_precedence_over_auto_config(self):
        """Test that EventStoreConfig methods override auto-configuration."""
        # Create mock settings with DATABASE_URL
        mock_settings = MagicMock()
        mock_settings.DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/test_db"

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            # Explicitly configure for testing (memory backend)
            EventStoreConfig.configure_for_testing(publish_to_bus=False)

            store = get_event_store()

            # Verify explicit config takes precedence - should be memory not database
            assert isinstance(store, MemoryEventStore)

    def test_auto_config_exception_handling_falls_back_gracefully(self, caplog):
        """Test that exceptions during auto-config are handled gracefully."""
        # Create mock settings that raises exception during database initialization
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = None  # Use auto-detection
        mock_settings.DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/test_db"
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        # Mock DatabaseEventStore to raise an exception during init
        with (
            patch(
                "pattern_stack.atoms.config.settings.get_settings",
                return_value=mock_settings,
            ),
            patch(
                "pattern_stack.atoms.shared.events.backends.database.DatabaseEventStore",
                side_effect=RuntimeError("Database connection failed"),
            ),
            caplog.at_level(logging.WARNING),
        ):
            store = get_event_store()

            # Verify fallback to memory backend on exception
            assert isinstance(store, MemoryEventStore)

            # Verify WARNING logging about fallback
            assert any(
                (
                    "failed" in record.message.lower()
                    or "fallback" in record.message.lower()
                )
                and record.levelname == "WARNING"
                for record in caplog.records
            ), "Should log warning about failure and fallback"

    def test_singleton_pattern_preserved(self):
        """Test that get_event_store returns same instance on multiple calls."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = None  # Use auto-detection
        mock_settings.DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/test_db"
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store1 = get_event_store()
            store2 = get_event_store()

            # Verify singleton behavior
            assert store1 is store2

    def test_reset_event_store_clears_singleton(self):
        """Test that reset_event_store clears the singleton instance."""
        mock_settings = MagicMock()
        mock_settings.EVENT_BACKEND = None  # Use auto-detection
        mock_settings.DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/test_db"
        mock_settings.EVENT_PUBLISH_TO_BUS = True

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            store1 = get_event_store()
            reset_event_store()
            store2 = get_event_store()

            # Verify different instances after reset
            assert store1 is not store2


class TestEventStoreConfigMethods:
    """Test EventStoreConfig static methods still work correctly."""

    def test_configure_for_testing_creates_memory_backend(self):
        """Test configure_for_testing explicitly creates MemoryEventStore."""
        EventStoreConfig.configure_for_testing(publish_to_bus=True)

        store = get_event_store()
        assert isinstance(store, MemoryEventStore)

    def test_configure_for_production_creates_database_backend(self):
        """Test configure_for_production explicitly creates DatabaseEventStore."""
        database_url = "postgresql+asyncpg://user:pass@localhost/prod_db"

        EventStoreConfig.configure_for_production(
            database_url=database_url, publish_to_bus=True
        )

        store = get_event_store()
        assert isinstance(store, DatabaseEventStore)


@pytest.mark.integration
class TestEventStoreIntegration:
    """Integration tests with real Settings object."""

    def test_integration_with_real_settings(self):
        """Test auto-configuration works with actual Settings instance."""
        from pattern_stack.atoms.config.settings import get_settings

        # Clear the settings cache to get fresh instance
        get_settings.cache_clear()

        try:
            # Reset store first
            reset_event_store()

            # Get actual settings (will have DATABASE_URL by default)
            settings = get_settings()

            # Verify DATABASE_URL exists in settings
            assert hasattr(settings, "DATABASE_URL")
            assert settings.DATABASE_URL is not None

            # Get event store - should auto-configure to database
            store = get_event_store()

            # Verify correct backend
            assert isinstance(store, DatabaseEventStore)

        finally:
            # Clean up
            reset_event_store()
            get_settings.cache_clear()

    def test_integration_respects_event_memory_max_events_setting(self):
        """Test that EVENT_MEMORY_MAX_EVENTS setting is respected for memory backend."""
        mock_settings = MagicMock(spec=[])
        # Remove DATABASE_URL to trigger memory backend
        if hasattr(mock_settings, "DATABASE_URL"):
            delattr(mock_settings, "DATABASE_URL")

        mock_settings.EVENT_MEMORY_MAX_EVENTS = 5000

        with patch(
            "pattern_stack.atoms.config.settings.get_settings",
            return_value=mock_settings,
        ):
            reset_event_store()
            store = get_event_store()

            assert isinstance(store, MemoryEventStore)
            # Verify max_events was set correctly
            assert store.max_events == 5000
