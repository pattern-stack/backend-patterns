"""Tests for the Pattern Stack pytest plugin."""

from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.testing.pytest_plugin import (
    pytest_collection_modifyitems,
    pytest_configure,
    pytest_runtest_call,
)


class TestPytestConfigure:
    """Test pytest configuration."""

    def test_pytest_configure_registers_markers(self):
        """Test that pytest_configure registers all custom markers."""
        # Mock pytest config
        mock_config = MagicMock()
        mock_config.addinivalue_line = MagicMock()

        # Call pytest_configure
        pytest_configure(mock_config)

        # Verify all markers were registered
        expected_markers = [
            ("unit", "Fast unit tests (< 1s)"),
            ("integration", "Integration tests with external dependencies"),
            ("slow", "Slow tests (> 10s)"),
            ("benchmark", "Performance benchmark tests"),
            ("critical", "Critical path tests that must always pass"),
            ("security", "Security-related tests"),
            ("migration", "Database migration tests"),
            ("architecture", "Architecture validation tests"),
        ]

        assert mock_config.addinivalue_line.call_count == len(expected_markers)

        # Verify each marker was registered correctly
        for i, (marker, description) in enumerate(expected_markers):
            call_args = mock_config.addinivalue_line.call_args_list[i]
            assert call_args[0][0] == "markers"
            assert f"{marker}: {description}" in call_args[0][1]


class TestPytestCollectionModifyitems:
    """Test pytest item collection modification."""

    def test_collection_modifyitems_adds_asyncio_marker(self):
        """Test that async test functions get asyncio marker added."""
        # Create mock async test item
        async def async_test():
            pass

        mock_item = MagicMock()
        mock_item.obj = async_test
        mock_item.get_closest_marker.return_value = None
        mock_item.add_marker = MagicMock()

        # Create mock sync test item
        def sync_test():
            pass

        mock_sync_item = MagicMock()
        mock_sync_item.obj = sync_test

        # Call the function
        items = [mock_item, mock_sync_item]
        pytest_collection_modifyitems(None, None, items)

        # Verify asyncio marker was added to async test
        mock_item.get_closest_marker.assert_called_once_with("asyncio")
        mock_item.add_marker.assert_called_once()
        marker_call = mock_item.add_marker.call_args[0][0]
        assert marker_call.mark.name == "asyncio"

        # Verify sync test was not modified
        mock_sync_item.add_marker.assert_not_called()

    def test_collection_modifyitems_skips_if_asyncio_marker_exists(self):
        """Test that items with existing asyncio marker are skipped."""
        async def async_test():
            pass

        mock_item = MagicMock()
        mock_item.obj = async_test
        mock_item.get_closest_marker.return_value = MagicMock()  # Marker exists
        mock_item.add_marker = MagicMock()

        items = [mock_item]
        pytest_collection_modifyitems(None, None, items)

        # Verify marker was not added again
        mock_item.add_marker.assert_not_called()


class TestPytestRuntestCall:
    """Test pytest test execution hooks."""

    @patch("pattern_stack.testing.pytest_plugin.Path")
    @patch("pattern_stack.testing.pytest_plugin.AtomicArchitectureValidator")
    def test_runtest_call_validates_architecture_for_marked_tests(
        self, mock_validator, mock_path
    ):
        """Test that architecture validation runs for marked tests."""
        # Mock test item with architecture marker
        mock_item = MagicMock()
        mock_item.get_closest_marker.return_value = MagicMock()  # Has marker
        mock_item.fspath = "/path/to/test_file.py"

        # Mock Path.resolve
        mock_path.return_value.resolve.return_value = "/resolved/path/to/test_file.py"

        # Mock validator
        mock_validator.validate_imports.return_value = []  # No violations

        # Call the hook
        pytest_runtest_call(mock_item)

        # Verify validation was called
        mock_validator.validate_imports.assert_called_once_with(
            "/resolved/path/to/test_file.py"
        )

    @patch("pattern_stack.testing.pytest_plugin.Path")
    @patch("pattern_stack.testing.pytest_plugin.AtomicArchitectureValidator")
    def test_runtest_call_skips_tests_without_architecture_marker(
        self, mock_validator, mock_path
    ):
        """Test that validation is skipped for tests without marker."""
        # Mock test item without architecture marker
        mock_item = MagicMock()
        mock_item.get_closest_marker.return_value = None  # No marker

        # Call the hook
        pytest_runtest_call(mock_item)

        # Verify validation was not called
        mock_validator.validate_imports.assert_not_called()

    @patch("pattern_stack.testing.pytest_plugin.Path")
    @patch("pattern_stack.testing.pytest_plugin.AtomicArchitectureValidator")
    def test_runtest_call_raises_on_architecture_violations(
        self, mock_validator, mock_path
    ):
        """Test that validation failures raise pytest.fail."""
        # Mock test item with architecture marker
        mock_item = MagicMock()
        mock_item.get_closest_marker.return_value = MagicMock()
        mock_item.fspath = "/path/to/test_file.py"

        # Mock Path.resolve
        mock_path.return_value.resolve.return_value = "/resolved/path/to/test_file.py"

        # Mock validator with violations
        violations = [
            "Layer 'atoms' cannot import from 'features'",
            "Cross-feature import detected",
        ]
        mock_validator.validate_imports.return_value = violations

        # Call the hook and expect pytest.fail
        with pytest.raises(pytest.fail.Exception) as exc_info:
            pytest_runtest_call(mock_item)

        # Verify error message
        assert "Architecture violations found" in str(exc_info.value)
        assert violations[0] in str(exc_info.value)
        assert violations[1] in str(exc_info.value)