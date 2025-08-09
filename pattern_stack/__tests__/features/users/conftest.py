"""Shared fixtures for users feature tests."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.users.models import User
from pattern_stack.features.users.service import UserService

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


@pytest.fixture
def user_service() -> UserService:
    """Provide a UserService instance."""
    return UserService()


@pytest.fixture
def sample_user_id() -> uuid.UUID:
    """Provide a test user UUID."""
    return uuid.uuid4()


@pytest.fixture
async def sample_user_in_db(db: AsyncSession) -> User:  # noqa: F811
    """Create a sample User record in the database."""
    user = User(
        email="sample@example.com",
        username="sampleuser",
        first_name="Sample",
        last_name="User",
        display_name="Sample User",
        hashed_password="$2b$12$sample_hash",
        timezone="UTC",
        locale="en-US",
        password_changed_at=datetime.now(UTC),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user
