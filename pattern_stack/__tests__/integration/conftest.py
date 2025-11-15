"""Shared fixtures for integration tests.

This module provides database and event store fixtures for integration tests
that require real database instances (PostgreSQL via testcontainers).
"""


# Import fixtures from the testing module to make them available to integration tests
from pattern_stack.testing.fixtures.database import (
    async_engine,  # Function-scoped async engine (required by db fixture)
    database_url,  # Session-scoped PostgreSQL URL
    db,  # Function-scoped async database session
    postgres_container,  # Session-scoped PostgreSQL container
    reset_event_store,  # Event store reset fixture
)

# Re-export fixtures so they're available to integration tests
__all__ = [
    "async_engine",
    "database_url",
    "db",
    "postgres_container",
    "reset_event_store",
]
