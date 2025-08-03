"""Pytest markers configuration for Pattern Stack applications.

This module defines the standard pytest markers used in Pattern Stack applications
and provides utilities for configuring them.
"""

from typing import Any, Optional

import pytest


def configure_pytest_markers(config: Optional[Any] = None) -> None:
    """Configure pytest markers for Pattern Stack testing.

    This function registers the standard markers used across Pattern Stack
    applications. Call this in your conftest.py or pytest configuration.

    Args:
        config: Optional pytest config object. If provided, markers will be
                registered using addinivalue_line. If not provided, markers
                are set as attributes on pytest.mark.

    Standard Markers:
    - unit: Fast unit tests (< 1s)
    - integration: Integration tests with external dependencies
    - slow: Slow tests (> 10s)
    - benchmark: Performance benchmark tests
    - critical: Critical path tests that must always pass
    - security: Security-related tests
    - migration: Database migration tests
    - architecture: Architecture validation tests

    Example:
        # In conftest.py
        from pattern_stack.testing.utils import configure_pytest_markers
        configure_pytest_markers()

        # In test files
        @pytest.mark.unit
        def test_fast_function():
            pass

        @pytest.mark.integration
        @pytest.mark.slow
        def test_database_operation():
            pass
    """
    markers = {
        "unit": "Fast unit tests (< 1s)",
        "integration": "Integration tests with external dependencies",
        "slow": "Slow tests (> 10s)",
        "benchmark": "Performance benchmark tests",
        "critical": "Critical path tests that must always pass",
        "security": "Security-related tests",
        "migration": "Database migration tests",
        "architecture": "Architecture validation tests",
    }

    if config:
        # Register markers with pytest config
        for marker, description in markers.items():
            config.addinivalue_line("markers", f"{marker}: {description}")
    else:
        # Register custom markers as attributes
        for marker in markers:
            setattr(pytest.mark, marker, getattr(pytest.mark, marker))


# Marker definitions for pytest.ini configuration
PYTEST_MARKERS = """
markers =
    unit: Fast unit tests (< 1s)
    integration: Integration tests with external dependencies
    slow: Slow tests (> 10s)
    benchmark: Performance benchmark tests
    critical: Critical path tests that must always pass
    security: Security-related tests
    migration: Database migration tests
    architecture: Architecture validation tests
"""
