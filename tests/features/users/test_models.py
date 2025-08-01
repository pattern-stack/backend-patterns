import pytest

from pattern_stack.features.users.models import User
from tests.base import BaseServiceTest
from tests.features.users.factories import UserFactory


class TestUserModel(BaseServiceTest):
    """Test User model functionality."""

    @pytest.mark.unit
    async def test_create_user(self, async_session):
        """Test creating a user with factory."""
        # For async tests, we need to use build and add manually
        user = UserFactory.build(email="john@example.com", username="johndoe")

        async_session.add(user)
        await async_session.commit()

        # Verify user was created
        db_user = await self.assert_db_object_exists(
            async_session, User, email="john@example.com"
        )

        assert db_user.username == "johndoe"
        assert db_user.is_active

    @pytest.mark.unit
    async def test_create_batch_users(self, async_session):
        """Test creating multiple users."""
        # For async tests, we need to use build_batch and add manually
        users = UserFactory.build_batch(5)

        for user in users:
            async_session.add(user)

        await async_session.commit()

        # Verify all users were created
        from sqlalchemy import select

        result = await async_session.execute(select(User))
        db_users = result.scalars().all()

        assert len(db_users) == 5
