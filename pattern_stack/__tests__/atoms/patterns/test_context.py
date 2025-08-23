"""Test context management and logging behavior.

This test suite validates that context management correctly tracks users
and that logging behavior respects the configured log level.
"""

import logging
import uuid

import pytest

from pattern_stack.atoms.patterns.context import (
    ContextManager,
    clear_current_user_id,
    clear_request_context,
    get_current_user_id,
    get_request_context,
    set_current_user_id,
    set_request_context,
)


@pytest.fixture(autouse=True)
def cleanup_context():
    """Ensure context is cleaned up after each test."""
    yield
    # Clean up context variables after each test
    clear_current_user_id()
    clear_request_context()


class TestContextLogging:
    """Test context logging behavior with configurable log levels."""

    def test_context_logging_uses_debug_by_default(self, caplog):
        """By default, context changes should log at DEBUG level."""
        test_user_id = uuid.uuid4()

        # Clear any previous user to ensure we start fresh
        clear_current_user_id()

        with caplog.at_level(logging.DEBUG):
            set_current_user_id(test_user_id)

        # Should have logged at DEBUG level (check for message in all records)
        debug_logs = [r for r in caplog.records if r.levelname == "DEBUG"]
        assert any(f"User context set: {test_user_id}" in r.message for r in debug_logs)

    def test_context_logging_respects_configured_level(self, monkeypatch, caplog):
        """Context logging should respect PATTERN_CONTEXT_LOG_LEVEL setting."""
        from pattern_stack.atoms.config.settings import Settings

        # Mock settings to use INFO level
        mock_settings = Settings()
        mock_settings.PATTERN_CONTEXT_LOG_LEVEL = "INFO"

        from pattern_stack.atoms.patterns import context

        monkeypatch.setattr(context, "get_settings", lambda: mock_settings)

        test_user_id = uuid.uuid4()

        # Clear any previous user
        clear_current_user_id()

        with caplog.at_level(logging.INFO):
            set_current_user_id(test_user_id)

        # Should have logged at INFO level
        info_logs = [r for r in caplog.records if r.levelname == "INFO"]
        assert any(f"User context set: {test_user_id}" in r.message for r in info_logs)

    def test_context_clear_logging(self, caplog):
        """Clearing context should log appropriately."""
        test_user_id = uuid.uuid4()

        # Set a user first
        set_current_user_id(test_user_id)

        # Clear the caplog to test only the clear operation
        caplog.clear()

        with caplog.at_level(logging.DEBUG):
            set_current_user_id(None)

        # Should log the clear
        debug_logs = [r for r in caplog.records if r.levelname == "DEBUG"]
        assert any(
            f"User context cleared (was: {test_user_id})" in r.message
            for r in debug_logs
        )

    def test_context_change_logging(self, caplog):
        """Changing context should log the transition."""
        user1 = uuid.uuid4()
        user2 = uuid.uuid4()

        # Set first user
        set_current_user_id(user1)

        # Clear the caplog to test only the change
        caplog.clear()

        with caplog.at_level(logging.DEBUG):
            set_current_user_id(user2)

        # Should log the change
        debug_logs = [r for r in caplog.records if r.levelname == "DEBUG"]
        assert any(
            f"User context changed: {user1} -> {user2}" in r.message for r in debug_logs
        )

    def test_no_logging_when_setting_same_user(self, caplog):
        """Setting the same user ID should not log."""
        test_user_id = uuid.uuid4()

        # Set user first
        set_current_user_id(test_user_id)

        # Clear the caplog
        caplog.clear()

        with caplog.at_level(logging.DEBUG):
            # Set same user again
            set_current_user_id(test_user_id)

        # Should not have logged anything
        assert len(caplog.records) == 0

    def test_context_logging_with_invalid_level(self, monkeypatch, caplog):
        """Invalid log level should fall back to DEBUG."""
        from pattern_stack.atoms.config.settings import Settings

        # Mock settings with invalid log level
        mock_settings = Settings()
        mock_settings.PATTERN_CONTEXT_LOG_LEVEL = "INVALID_LEVEL"

        from pattern_stack.atoms.patterns import context

        monkeypatch.setattr(context, "get_settings", lambda: mock_settings)

        test_user_id = uuid.uuid4()

        # Clear any previous user
        clear_current_user_id()

        with caplog.at_level(logging.DEBUG):
            set_current_user_id(test_user_id)

        # Should fall back to DEBUG level
        debug_logs = [r for r in caplog.records if r.levelname == "DEBUG"]
        assert any(f"User context set: {test_user_id}" in r.message for r in debug_logs)


class TestContextManagement:
    """Test basic context management functionality."""

    def test_set_and_get_user_context(self):
        """Setting and getting user context should work correctly."""
        test_user_id = uuid.uuid4()

        # Initially should be None
        assert get_current_user_id() is None

        # Set user ID
        set_current_user_id(test_user_id)
        assert get_current_user_id() == test_user_id

        # Clear user ID
        clear_current_user_id()
        assert get_current_user_id() is None

    def test_set_and_get_request_context(self):
        """Setting and getting request context should work correctly."""
        test_context = {
            "ip_address": "192.168.1.1",
            "user_agent": "Mozilla/5.0",
            "request_id": str(uuid.uuid4()),
        }

        # Initially should be None
        assert get_request_context() is None

        # Set request context
        set_request_context(test_context)
        assert get_request_context() == test_context

        # Clear request context
        clear_request_context()
        assert get_request_context() is None

    def test_context_manager_preserves_previous_context(self):
        """ContextManager should preserve and restore previous context."""
        original_user = uuid.uuid4()
        temp_user = uuid.uuid4()
        original_context = {"original": "context"}
        temp_context = {"temp": "context"}

        # Set original values
        set_current_user_id(original_user)
        set_request_context(original_context)

        # Use context manager with temporary values
        with ContextManager(user_id=temp_user, request_context=temp_context):
            # Inside context, should have temp values
            assert get_current_user_id() == temp_user
            assert get_request_context() == temp_context

        # After context, should restore original values
        assert get_current_user_id() == original_user
        assert get_request_context() == original_context

    def test_context_manager_with_none_values(self):
        """ContextManager should handle None values correctly."""
        original_user = uuid.uuid4()
        set_current_user_id(original_user)

        # Use context manager with None (shouldn't change anything)
        with ContextManager(user_id=None):
            # Should still have original user
            assert get_current_user_id() == original_user

        # After context, should still have original user
        assert get_current_user_id() == original_user

    def test_nested_context_managers(self):
        """Nested context managers should work correctly."""
        user1 = uuid.uuid4()
        user2 = uuid.uuid4()
        user3 = uuid.uuid4()

        # Start with user1
        set_current_user_id(user1)

        with ContextManager(user_id=user2):
            assert get_current_user_id() == user2

            with ContextManager(user_id=user3):
                assert get_current_user_id() == user3

            # Back to user2
            assert get_current_user_id() == user2

        # Back to user1
        assert get_current_user_id() == user1
