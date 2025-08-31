"""Shared fixtures for finance_users feature tests."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

# Import database fixtures to make them available in this test module
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
    db,
    postgres_container,
)


@pytest.fixture
def async_session(db: AsyncSession) -> AsyncSession:  # noqa: F811
    """Alias db fixture as async_session for BaseServiceTest compatibility."""
    return db
