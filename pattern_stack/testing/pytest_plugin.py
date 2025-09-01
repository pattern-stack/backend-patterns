"""Pytest plugin for Pattern Stack testing framework.

This plugin provides automated architecture validation and integrates
Pattern Stack testing utilities with pytest.
"""

import importlib.util
import os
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
    # Some tests may require access to a Docker daemon explicitly
    config.addinivalue_line(
        "markers", "requires_docker: Tests that need Docker daemon access"
    )
    # Align with repository pytest.ini markers for consistency
    config.addinivalue_line("markers", "external: Tests that call external systems")

    # Enable test mode for BasePattern to avoid thread pool issues in parallel tests
    from pattern_stack.atoms.patterns.base import BasePattern

    BasePattern.set_test_mode(True)
    config.addinivalue_line("markers", "architecture: Architecture validation tests")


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
        yield ArchitectureTestItem.from_parent(
            self, name=f"architecture_compliance_{self.path.name}"
        )


class ArchitectureTestItem(pytest.Item):
    """Custom test item for architecture validation."""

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

    # Detect Docker availability for optionally skipping Docker-dependent tests
    def _docker_unavailable() -> bool:
        try:
            # Commonly mounted in CI when Docker is accessible
            docker_sock = Path("/var/run/docker.sock")
            if docker_sock.exists():
                return False
        except Exception:
            pass
        # Allow override to force-run even if socket isn't present
        return os.getenv("PS_ALLOW_DOCKER_TESTS", "0") not in {"1", "true", "TRUE"}

    skip_requires_docker = pytest.mark.skip(
        reason="Docker daemon not available in CI environment"
    )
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

        # Auto-skip tests explicitly marked as requiring Docker if daemon not present
        if (
            item.get_closest_marker("requires_docker") is not None
            and _docker_unavailable()
        ):
            item.add_marker(skip_requires_docker)


# Plugin entry point for pytest
def pytest_plugins() -> list[str]:
    """Register this module as a pytest plugin."""
    return [__name__]
