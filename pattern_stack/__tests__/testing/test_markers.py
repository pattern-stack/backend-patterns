"""Tests for pytest markers configuration."""

import pytest

from pattern_stack.testing.utils import configure_pytest_markers


class TestMarkerConfiguration:
    """Test marker configuration utilities."""

    def test_configure_pytest_markers_imports_correctly(self):
        """Test that the marker configuration can be imported."""
        # This is mainly to ensure the module loads without errors
        assert configure_pytest_markers is not None
        assert callable(configure_pytest_markers)

    def test_marker_definitions_exist(self):
        """Test that marker definitions are properly defined."""
        from pattern_stack.testing.utils.markers import PATTERN_STACK_MARKERS
        
        assert isinstance(PATTERN_STACK_MARKERS, dict)
        assert len(PATTERN_STACK_MARKERS) > 0
        
        # Check some expected markers
        expected_markers = ["unit", "integration", "slow", "benchmark"]
        for marker in expected_markers:
            assert marker in PATTERN_STACK_MARKERS
            assert isinstance(PATTERN_STACK_MARKERS[marker], str)
            assert len(PATTERN_STACK_MARKERS[marker]) > 0

    def test_configure_pytest_markers_with_mock_config(self):
        """Test that configure_pytest_markers works with a mock config."""
        from unittest.mock import MagicMock
        
        mock_config = MagicMock()
        mock_config.addinivalue_line = MagicMock()
        
        # Call the function
        from pattern_stack.testing.utils.markers import configure_pytest_markers
        configure_pytest_markers(mock_config)
        
        # Verify markers were added
        assert mock_config.addinivalue_line.call_count == 8  # We have 8 markers
        
        # Verify the format of calls
        for call in mock_config.addinivalue_line.call_args_list:
            assert call[0][0] == "markers"
            assert ": " in call[0][1]  # Format should be "marker: description"