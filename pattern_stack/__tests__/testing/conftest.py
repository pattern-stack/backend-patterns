"""Test configuration for testing framework tests."""

from typing import Dict
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def db_session() -> AsyncMock:
    """Provide a mock database session for testing BaseServiceTest."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def api_headers() -> Dict[str, str]:
    """Provide API headers for testing BaseAPITest."""
    return {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


@pytest.fixture
def auth_headers(api_headers: Dict[str, str]) -> Dict[str, str]:
    """Provide auth headers for testing BaseAPITest."""
    return {
        **api_headers,
        "Authorization": "Bearer test-token",
    }
