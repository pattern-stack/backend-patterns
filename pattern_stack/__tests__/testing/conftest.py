"""Test configuration for testing framework tests."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from unittest.mock import MagicMock, AsyncMock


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
