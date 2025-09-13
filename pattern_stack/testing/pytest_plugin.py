"""Pytest plugin for Pattern Stack testing framework.

This plugin provides automated architecture validation and integrates
Pattern Stack testing utilities with pytest.

Notes:
- Architecture tests are collected for source files under pattern_stack/* and
  are skipped by default unless --validate-architecture is provided.
- Custom pytest.Item (ArchitectureTestItem) implements reportinfo() to provide a
  stable source location for reporting. This avoids internal errors in
  pytest-xdist/coverage when a line number is missing during report generation.
"""

import importlib.util
from collections.abc import Generator
from pathlib import Path
from typing import Any, Optional

import pytest
from _pytest._code.code import ExceptionInfo

from pattern_stack.testing.architecture import AtomicArchitectureValidator


def pytest_configure(config: Any) -> None:
    """Configure pytest with Pattern Stack markers and settings."""
    # Register custom markers
    config.addinivalue_line("markers", "unit: Fast unit tests (< 1s)")
    config.addinivalue_line(
        "markers", "integration: Integration tests with external dependencies"
    )
    config.addinivalue_line("markers", "slow: Slow tests (> 10s)")
    config.addinivalue_line("markers", "benchmark: Performance benchmark tests")
    config.addinivalue_line(
        "markers", "critical: Critical path tests that must always pass"
    )
    config.addinivalue_line("markers", "security: Security-related tests")
    config.addinivalue_line("markers", "migration: Database migration tests")

    # Enable test mode for BasePattern to avoid thread pool issues in parallel tests
    from pattern_stack.atoms.patterns.base import BasePattern

    BasePattern.set_test_mode(True)
    config.addinivalue_line("markers", "architecture: Architecture validation tests")


# Ensure BasePattern test mode is enabled at the start of every test to prevent
# cross-test contamination from modules that toggle it off.


@pytest.fixture(autouse=True)
def _ensure_basepattern_test_mode() -> None:
    from pattern_stack.atoms.patterns.base import BasePattern

    BasePattern.set_test_mode(True)
    yield


def pytest_collect_file(
    file_path: Path, parent: Any
) -> Optional["ArchitectureTestFile"]:
    """Collect architecture tests for source files."""
    # Only collect Python files in pattern_stack directory
    if (
        file_path.suffix == ".py"
        and "pattern_stack" in file_path.parts
        and "testing" not in file_path.parts
        and "__pycache__" not in file_path.parts
    ):
        return ArchitectureTestFile.from_parent(parent, path=file_path)
    return None


class ArchitectureTestFile(pytest.File):
    """Custom test file for architecture validation."""

    def collect(self) -> Generator["ArchitectureTestItem", None, None]:
        """Collect architecture test items."""
        # Build a readable display name like "architecture: pattern_stack/atoms/foo.py"
        parts = self.path.parts
        if "pattern_stack" in parts:
            idx = parts.index("pattern_stack")
            display_rel = "/".join(parts[idx:])
        else:
            display_rel = self.path.name
        yield ArchitectureTestItem.from_parent(
            self, name=f"architecture: {display_rel}"
        )


class ArchitectureTestItem(pytest.Item):
    """Custom test item for architecture validation."""

    def reportinfo(self) -> tuple[str, int, str]:
        """Provide location info so pytest can report this item correctly.

        Returning a (path, lineno, domaininfo) tuple prevents internal errors
        under xdist/coverage where a missing line number would otherwise cause
        TestReport.from_item_and_call to assert.
        """
        # Prefer the parent file path; fall back to a generic label.
        if getattr(self, "parent", None) is not None and hasattr(self.parent, "path"):
            return (str(self.parent.path), 1, self.name)
        return ("<architecture>", 1, self.name)

    def runtest(self) -> None:
        """Run architecture validation test."""
        # Handle potential None parent
        if self.parent is None:
            raise ArchitectureViolationError("No parent node available for validation")

        violations = AtomicArchitectureValidator.validate_imports(str(self.parent.path))

        if violations:
            raise ArchitectureViolationError(
                f"Architecture violations in {self.parent.path}:\n"
                + "\n".join(violations)
            )

    def repr_failure(
        self, excinfo: ExceptionInfo[BaseException], style: Any | None = None
    ) -> str | Any:
        """Represent test failure."""
        if isinstance(excinfo.value, ArchitectureViolationError):
            return str(excinfo.value)
        return super().repr_failure(excinfo, style)


class ArchitectureViolationError(Exception):
    """Exception raised when architecture violations are found."""


@pytest.fixture(scope="session")
def architecture_validator() -> AtomicArchitectureValidator:
    """Provide architecture validator instance."""
    return AtomicArchitectureValidator()


def pytest_addoption(parser: Any) -> None:
    """Add command line options for Pattern Stack testing."""
    parser.addoption(
        "--validate-architecture",
        action="store_true",
        default=False,
        help="Enable automatic architecture validation for all source files",
    )
    parser.addoption(
        "--architecture-strict",
        action="store_true",
        default=False,
        help="Treat architecture violations as test failures",
    )


def pytest_collection_modifyitems(config: Any, items: list[Any]) -> None:
    """Modify test collection based on configuration."""
    # Add architecture marker to architecture tests
    have_benchmark = importlib.util.find_spec("pytest_benchmark") is not None
    for item in items:
        if isinstance(item, ArchitectureTestItem):
            item.add_marker(pytest.mark.architecture)

        # Skip architecture tests unless explicitly requested
        if not config.getoption("--validate-architecture") and isinstance(
            item, ArchitectureTestItem
        ):
            item.add_marker(pytest.mark.skip(reason="Architecture validation disabled"))

        # If pytest-benchmark plugin is not installed, skip any tests
        # that rely on the benchmark fixture or are marked as benchmark.
        if not have_benchmark:
            has_benchmark_fixture = "benchmark" in getattr(item, "fixturenames", [])
            is_benchmark_marked = item.get_closest_marker("benchmark") is not None
            if has_benchmark_fixture or is_benchmark_marked:
                item.add_marker(
                    pytest.mark.skip(
                        reason="pytest-benchmark not installed; skipping benchmark tests"
                    )
                )
