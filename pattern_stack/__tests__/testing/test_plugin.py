"""Tests for the Pattern Stack pytest plugin."""

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.testing.pytest_plugin import (
    ArchitectureTestFile,
    ArchitectureTestItem,
    ArchitectureViolationError,
    pytest_addoption,
    pytest_collect_file,
    pytest_collection_modifyitems,
    pytest_configure,
)


class TestPytestConfigure:
    """Test pytest configuration."""

    def test_pytest_configure_registers_markers(self) -> None:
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


class TestPytestCollectFile:
    """Test file collection hook."""

    def test_collect_file_for_pattern_stack_python_files(self) -> None:
        """Test that Python files in pattern_stack are collected."""
        # Mock file path in pattern_stack
        mock_path = Path("/project/pattern_stack/atoms/data/database.py")
        mock_parent = MagicMock()

        with patch(
            "pattern_stack.testing.pytest_plugin.ArchitectureTestFile"
        ) as mock_test_file:
            mock_test_file.from_parent.return_value = MagicMock()

            result = pytest_collect_file(mock_path, mock_parent)

            assert result is not None
            mock_test_file.from_parent.assert_called_once_with(
                mock_parent, path=mock_path
            )

    def test_collect_file_skips_testing_directory(self) -> None:
        """Test that files in testing directory are skipped."""
        mock_path = Path("/project/pattern_stack/testing/base.py")
        mock_parent = MagicMock()

        result = pytest_collect_file(mock_path, mock_parent)
        assert result is None

    def test_collect_file_skips_non_python_files(self) -> None:
        """Test that non-Python files are skipped."""
        mock_path = Path("/project/pattern_stack/atoms/README.md")
        mock_parent = MagicMock()

        result = pytest_collect_file(mock_path, mock_parent)
        assert result is None

    def test_collect_file_skips_pycache(self) -> None:
        """Test that __pycache__ directories are skipped."""
        mock_path = Path("/project/pattern_stack/__pycache__/database.py")
        mock_parent = MagicMock()

        result = pytest_collect_file(mock_path, mock_parent)
        assert result is None


class TestPytestAddOption:
    """Test command line option addition."""

    def test_addoption_adds_architecture_options(self) -> None:
        """Test that architecture validation options are added."""
        mock_parser = MagicMock()

        pytest_addoption(mock_parser)

        # Verify both options were added
        assert mock_parser.addoption.call_count == 2

        # Check first option
        first_call = mock_parser.addoption.call_args_list[0]
        assert first_call[0][0] == "--validate-architecture"
        assert first_call[1]["action"] == "store_true"
        assert first_call[1]["default"] is False

        # Check second option
        second_call = mock_parser.addoption.call_args_list[1]
        assert second_call[0][0] == "--architecture-strict"
        assert second_call[1]["action"] == "store_true"
        assert second_call[1]["default"] is False


class TestPytestCollectionModifyitems:
    """Test collection modification hook."""

    def test_modifyitems_adds_architecture_marker(self) -> None:
        """Test that architecture marker is added to ArchitectureTestItem."""
        mock_config = MagicMock()
        mock_config.getoption.return_value = True  # --validate-architecture enabled

        mock_item = MagicMock(spec=ArchitectureTestItem)
        mock_item.add_marker = MagicMock()

        items = [mock_item]
        pytest_collection_modifyitems(mock_config, items)

        # Verify architecture marker was added
        assert mock_item.add_marker.call_count >= 1
        marker_call = [
            call
            for call in mock_item.add_marker.call_args_list
            if hasattr(call[0][0], "mark") and call[0][0].mark.name == "architecture"
        ]
        assert len(marker_call) > 0

    def test_modifyitems_skips_when_validation_disabled(self) -> None:
        """Test that architecture tests are skipped when validation is disabled."""
        mock_config = MagicMock()
        mock_config.getoption.return_value = False  # --validate-architecture disabled

        mock_item = MagicMock(spec=ArchitectureTestItem)
        mock_item.add_marker = MagicMock()

        items = [mock_item]
        pytest_collection_modifyitems(mock_config, items)

        # Verify skip marker was added
        skip_calls = [
            call
            for call in mock_item.add_marker.call_args_list
            if hasattr(call[0][0], "mark") and call[0][0].mark.name == "skip"
        ]
        assert len(skip_calls) > 0


class TestArchitectureTestFile:
    """Test ArchitectureTestFile class."""

    def test_collect_yields_architecture_test_item(self) -> None:
        """Test that collect yields an ArchitectureTestItem."""
        mock_parent = MagicMock()
        mock_path = Path("/project/pattern_stack/atoms/database.py")

        test_file = ArchitectureTestFile.from_parent(mock_parent, path=mock_path)
        test_file.path = mock_path

        items = list(test_file.collect())

        assert len(items) == 1
        assert isinstance(items[0], ArchitectureTestItem)
        assert items[0].name == "architecture: pattern_stack/atoms/database.py"


class TestArchitectureTestItem:
    """Test ArchitectureTestItem class."""

    def test_reportinfo_returns_parent_path_and_name(self) -> None:
        """Reportinfo should include parent path and a reasonable line number."""
        mock_parent = MagicMock()
        mock_parent.path = Path("/project/pattern_stack/atoms/database.py")

        item = ArchitectureTestItem.from_parent(
            mock_parent, name="architecture: pattern_stack/atoms/database.py"
        )
        item.parent = mock_parent

        path, lineno, name = item.reportinfo()
        assert path == "/project/pattern_stack/atoms/database.py"
        assert lineno == 1
        assert name == "architecture: pattern_stack/atoms/database.py"

    @patch("pattern_stack.testing.pytest_plugin.AtomicArchitectureValidator")
    def test_runtest_passes_with_no_violations(self, mock_validator: Any) -> None:
        """Test that runtest passes when no violations are found."""
        mock_validator.validate_imports.return_value = []

        mock_parent = MagicMock()
        mock_parent.path = Path("/project/pattern_stack/atoms/database.py")

        item = ArchitectureTestItem.from_parent(mock_parent, name="test")
        item.parent = mock_parent

        # Should not raise
        item.runtest()

        mock_validator.validate_imports.assert_called_once_with(
            "/project/pattern_stack/atoms/database.py"
        )

    @patch("pattern_stack.testing.pytest_plugin.AtomicArchitectureValidator")
    def test_runtest_raises_with_violations(self, mock_validator: Any) -> None:
        """Test that runtest raises ArchitectureViolationError when violations are found."""
        violations = ["Layer 'atoms' cannot import from 'features'"]
        mock_validator.validate_imports.return_value = violations

        mock_parent = MagicMock()
        mock_parent.path = Path("/project/pattern_stack/atoms/database.py")

        item = ArchitectureTestItem.from_parent(mock_parent, name="test")
        item.parent = mock_parent

        with pytest.raises(ArchitectureViolationError) as exc_info:
            item.runtest()

        assert "Architecture violations" in str(exc_info.value)
        assert violations[0] in str(exc_info.value)

    def test_repr_failure_for_architecture_violations(self) -> None:
        """Test that repr_failure handles ArchitectureViolationError."""
        mock_parent = MagicMock()
        item = ArchitectureTestItem.from_parent(mock_parent, name="test")

        error = ArchitectureViolationError("Test violation")
        mock_excinfo = MagicMock()
        mock_excinfo.value = error

        result = item.repr_failure(mock_excinfo)
        assert result == "Test violation"
