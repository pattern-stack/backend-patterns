"""Pytest markers configuration for Pattern Stack applications.

This module defines the standard pytest markers used in Pattern Stack applications
and provides utilities for configuring them.
"""

import pytest


def configure_pytest_markers():
    """Configure pytest markers for Pattern Stack testing.
    
    This function registers the standard markers used across Pattern Stack
    applications. Call this in your conftest.py or pytest configuration.
    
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
    # Register custom markers
    pytest.mark.unit = pytest.mark.unit
    pytest.mark.integration = pytest.mark.integration
    pytest.mark.slow = pytest.mark.slow
    pytest.mark.benchmark = pytest.mark.benchmark
    pytest.mark.critical = pytest.mark.critical
    pytest.mark.security = pytest.mark.security
    pytest.mark.migration = pytest.mark.migration
    pytest.mark.architecture = pytest.mark.architecture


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