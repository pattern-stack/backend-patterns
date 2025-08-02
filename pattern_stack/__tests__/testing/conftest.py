"""Test configuration for testing framework tests."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import MagicMock, AsyncMock

# Configure pytest-asyncio to use module scope for event loops
# This allows module-scoped async fixtures to work properly
pytest_plugins = ["pytest_asyncio"]


@pytest.fixture
def db_session():
    """Provide a mock database session for testing BaseServiceTest."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def api_headers():
    """Provide API headers for testing BaseAPITest."""
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


@pytest.fixture
def auth_headers(api_headers):
    """Provide auth headers for testing BaseAPITest."""
    return {
        **api_headers,
        "Authorization": "Bearer test-token",
    }


# Import fixtures from the testing framework for the fixture tests
# This allows test_fixtures.py to test the actual fixtures
pytest_plugins = ["pattern_stack.testing.fixtures.database", "pattern_stack.testing.fixtures.postgres"]