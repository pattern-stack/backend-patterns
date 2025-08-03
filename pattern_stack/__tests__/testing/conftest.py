"""Test configuration for testing framework tests."""

from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def db_session() -> AsyncMock:
    """Provide a mock database session for testing BaseServiceTest."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def api_headers() -> dict[str, str]:
    """Provide API headers for testing BaseAPITest."""
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


@pytest.fixture
def auth_headers(api_headers: dict[str, str]) -> dict[str, str]:
    """Provide auth headers for testing BaseAPITest."""
    return {
        **api_headers,
        "Authorization": "Bearer test-token",
    }
