"""Fixtures for pattern testing."""

import pytest
from sqlalchemy.orm import DeclarativeBase, registry

# Import database fixtures for integration tests
from pattern_stack.__tests__.atoms.data.conftest import *  # noqa: F403


class TestBase(DeclarativeBase):
    """Separate base class for test models to avoid mapper conflicts."""


@pytest.fixture
def test_registry():
    """Provide a fresh SQLAlchemy registry for each test.

    This allows tests to create model classes dynamically without
    conflicts from previous test runs.
    """
    # Create a new registry for this test
    reg = registry()

    # Create a new declarative base using this registry
    class TestBase(DeclarativeBase):
        registry = reg

    yield TestBase

    # Dispose of the registry after the test
    reg.dispose()
