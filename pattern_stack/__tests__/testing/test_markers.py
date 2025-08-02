"""Tests for pytest markers configuration."""

import pytest

from pattern_stack.testing.utils import configure_pytest_markers
from unittest.mock import MagicMock


class TestMarkerConfiguration:
    """Test marker configuration utilities."""

    def test_configure_pytest_markers_imports_correctly(self):
        """Test that the marker configuration can be imported."""
        # This is mainly to ensure the module loads without errors
        assert configure_pytest_markers is not None
        assert callable(configure_pytest_markers)

    def test_marker_definitions_exist(self):
        """Test that marker definitions are properly defined."""
        from pattern_stack.testing.utils.markers import PYTEST_MARKERS
        
        assert isinstance(PYTEST_MARKERS, str)
        assert len(PYTEST_MARKERS) > 0
        
        # Check some expected markers
        expected_markers = ["unit:", "integration:", "slow:", "benchmark:"]
        for marker in expected_markers:
            assert marker in PYTEST_MARKERS

    def test_configure_pytest_markers_runs_without_error(self):
        """Test that configure_pytest_markers runs without error."""
        # Create a mock config to test the function
        mock_config = MagicMock()
        mock_config.addinivalue_line = MagicMock()
        
        # This function doesn't take parameters and just sets attributes
        # We're mainly testing that it doesn't raise an error
        try:
            configure_pytest_markers(mock_config)
        except Exception as e:
            pytest.fail(f"configure_pytest_markers raised an exception: {e}")
        
        # Verify that markers were registered with config
        assert mock_config.addinivalue_line.call_count == 8  # We have 8 markers

    def test_configure_pytest_markers_with_config(self):
        """Test that configure_pytest_markers works with a config object."""
        mock_config = MagicMock()
        mock_config.addinivalue_line = MagicMock()
        
        # Call the function with config
        configure_pytest_markers(mock_config)
        
        # Verify markers were added
        assert mock_config.addinivalue_line.call_count == 8  # We have 8 markers
        
        # Verify the format of calls
        for call in mock_config.addinivalue_line.call_args_list:
            assert call[0][0] == "markers"
            assert ": " in call[0][1]  # Format should be "marker: description"