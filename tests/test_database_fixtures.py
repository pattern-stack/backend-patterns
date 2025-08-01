"""Tests for database fixtures and isolation."""

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from pattern_stack.features.users.models import User
from tests.features.users.factories import UserFactory


class TestDatabaseFixtures:
    """Test database fixture functionality and isolation."""

    @pytest.mark.unit
    async def test_async_session_fixture_available(self, async_session):
        """Test that async_session fixture is properly available."""
        assert async_session is not None
        assert hasattr(async_session, "add")
        assert hasattr(async_session, "commit")
        assert hasattr(async_session, "rollback")

    @pytest.mark.unit
    def test_sync_session_fixture_available(self, sync_session):
        """Test that sync_session fixture is properly available."""
        assert sync_session is not None
        assert hasattr(sync_session, "add")
        assert hasattr(sync_session, "commit")
        assert hasattr(sync_session, "rollback")

    @pytest.mark.unit
    async def test_async_session_isolation_between_tests_part1(self, async_session):
        """Test data isolation - Part 1: Create data in this test."""
        # Create a user
        user = UserFactory.build(email="isolation_test1@example.com")
        async_session.add(user)
        await async_session.commit()

        # Verify it exists
        result = await async_session.execute(
            select(User).filter_by(email="isolation_test1@example.com")
        )
        found_user = result.scalar_one_or_none()
        assert found_user is not None
        assert found_user.email == "isolation_test1@example.com"

    @pytest.mark.unit
    async def test_async_session_isolation_between_tests_part2(self, async_session):
        """Test data isolation - Part 2: Verify data from part1 doesn't exist."""
        # Check that user from previous test doesn't exist
        result = await async_session.execute(
            select(User).filter_by(email="isolation_test1@example.com")
        )
        found_user = result.scalar_one_or_none()
        assert found_user is None, "Data leaked between async tests!"

    @pytest.mark.unit
    def test_sync_session_isolation_between_tests_part1(self, sync_session):
        """Test sync session isolation - Part 1: Create data."""
        # Create a user using sync session
        user = UserFactory.build(email="sync_isolation_test1@example.com")
        sync_session.add(user)
        sync_session.commit()

        # Verify it exists
        found_user = (
            sync_session.query(User)
            .filter_by(email="sync_isolation_test1@example.com")
            .first()
        )
        assert found_user is not None
        assert found_user.email == "sync_isolation_test1@example.com"

    @pytest.mark.unit
    def test_sync_session_isolation_between_tests_part2(self, sync_session):
        """Test sync session isolation - Part 2: Verify data doesn't leak."""
        # Check that user from previous test doesn't exist
        found_user = (
            sync_session.query(User)
            .filter_by(email="sync_isolation_test1@example.com")
            .first()
        )
        assert found_user is None, "Data leaked between sync tests!"

    @pytest.mark.unit
    async def test_async_session_rollback_on_fixture_cleanup(self, async_session):
        """Test that async session automatically rolls back after test."""
        # Create multiple users
        for i in range(3):
            user = UserFactory.build(email=f"rollback_test_{i}@example.com")
            async_session.add(user)

        await async_session.commit()

        # Verify they exist during the test
        result = await async_session.execute(select(User))
        users = result.scalars().all()
        assert len(users) == 3

        # The fixture should automatically rollback after this test completes

    @pytest.mark.unit
    async def test_async_rollback_verification(self, async_session):
        """Verify that previous test's data was rolled back."""
        # Check that no users from the previous test exist
        result = await async_session.execute(select(User))
        users = result.scalars().all()
        assert len(users) == 0, "Rollback did not work - data persisted!"

    @pytest.mark.unit
    def test_sync_session_rollback_on_fixture_cleanup(self, sync_session):
        """Test that sync session automatically rolls back after test."""
        # Create multiple users
        for i in range(3):
            user = UserFactory.build(email=f"sync_rollback_test_{i}@example.com")
            sync_session.add(user)

        sync_session.commit()

        # Verify they exist during the test
        users = sync_session.query(User).all()
        assert len(users) == 3

    @pytest.mark.unit
    def test_sync_rollback_verification(self, sync_session):
        """Verify that previous sync test's data was rolled back."""
        # Check that no users from the previous test exist
        users = sync_session.query(User).all()
        assert len(users) == 0, "Sync rollback did not work - data persisted!"

    @pytest.mark.unit
    async def test_async_and_sync_fixtures_work_independently(
        self, async_engine, async_session, sync_engine, sync_session
    ):
        """Test that async and sync fixtures work independently in the same test."""
        # Create a user in async session
        async_user = UserFactory.build(email="async_user@example.com")
        async_session.add(async_user)
        await async_session.commit()

        # Create a user in sync session
        sync_user = UserFactory.build(email="sync_user@example.com")
        sync_session.add(sync_user)
        sync_session.commit()

        # Verify async user exists in async session
        async_result = await async_session.execute(
            select(User).filter_by(email="async_user@example.com")
        )
        found_async_user = async_result.scalar_one_or_none()
        assert found_async_user is not None

        # Verify sync user exists in sync session
        found_sync_user = (
            sync_session.query(User).filter_by(email="sync_user@example.com").first()
        )
        assert found_sync_user is not None

        # Since they use different database connections/engines,
        # they should be isolated from each other

    @pytest.mark.unit
    async def test_async_session_engine_configuration(self, async_engine):
        """Test that async engine is properly configured."""
        assert async_engine is not None

        # Test that we can connect and run a simple query
        async with async_engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            assert result.scalar() == 1

    @pytest.mark.unit
    def test_sync_session_engine_configuration(self, sync_engine):
        """Test that sync engine is properly configured."""
        assert sync_engine is not None

        # Test that we can connect and run a simple query
        with sync_engine.begin() as conn:
            result = conn.execute(text("SELECT 1"))
            assert result.scalar() == 1

    @pytest.mark.unit
    async def test_transaction_rollback_on_error(self, async_session):
        """Test that transactions rollback properly on errors."""
        # Create a user first
        user1 = UserFactory.build(email="unique@example.com")
        async_session.add(user1)
        await async_session.commit()

        # Try to create another user with the same email (should fail)
        user2 = UserFactory.build(email="unique@example.com")  # Duplicate email
        async_session.add(user2)

        with pytest.raises(IntegrityError):
            await async_session.commit()

        # Session should still be usable after rollback
        await async_session.rollback()

        # Verify we can still use the session
        result = await async_session.execute(select(User))
        users = result.scalars().all()
        assert len(users) == 1  # Only the first user should exist

    @pytest.mark.unit
    def test_sync_transaction_rollback_on_error(self, sync_session):
        """Test that sync transactions rollback properly on errors."""
        # Create a user first
        user1 = UserFactory.build(email="sync_unique@example.com")
        sync_session.add(user1)
        sync_session.commit()

        # Try to create another user with the same email (should fail)
        user2 = UserFactory.build(email="sync_unique@example.com")  # Duplicate email
        sync_session.add(user2)

        with pytest.raises(IntegrityError):
            sync_session.commit()

        # Session should still be usable after rollback
        sync_session.rollback()

        # Verify we can still use the session
        users = sync_session.query(User).all()
        assert len(users) == 1  # Only the first user should exist

    @pytest.mark.unit
    async def test_database_schema_exists(self, async_session):
        """Test that database schema/tables are properly created."""
        # Test that we can query the User table (schema must exist)
        result = await async_session.execute(select(User))
        users = result.scalars().all()
        assert isinstance(users, list)  # Should be able to query even if empty

    @pytest.mark.unit
    async def test_session_expiry_settings(self, async_session):
        """Test that session expire_on_commit is properly configured."""
        # Create and commit a user
        user = UserFactory.build(email="expiry_test@example.com")
        async_session.add(user)
        await async_session.commit()

        # With expire_on_commit=False, we should still be able to access attributes
        assert user.email == "expiry_test@example.com"
        assert user.username is not None
