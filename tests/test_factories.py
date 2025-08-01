"""Tests for factory patterns and data generation."""

import pytest
from faker import Faker

from pattern_stack.features.users.models import User
from tests.factories import BaseFactory, TimestampedFactory, fake
from tests.features.users.factories import UserFactory
from tests.settings import test_settings


class TestBaseFactory:
    """Test the base factory functionality."""

    @pytest.mark.unit
    def test_base_factory_configuration(self):
        """Test that BaseFactory has correct meta configuration."""
        assert BaseFactory._meta.abstract is True
        assert BaseFactory._meta.sqlalchemy_session_persistence == "commit"

    @pytest.mark.unit
    def test_build_batch_method(self):
        """Test that build_batch creates multiple objects without persisting."""
        users = UserFactory.build_batch(5)

        assert len(users) == 5
        assert all(isinstance(user, User) for user in users)
        assert all(user.id is None for user in users)  # Not persisted

    @pytest.mark.unit
    def test_build_batch_with_overrides(self):
        """Test that build_batch respects override parameters."""
        users = UserFactory.build_batch(3, is_active=False)

        assert len(users) == 3
        assert all(user.is_active is False for user in users)

    @pytest.mark.unit
    async def test_create_batch_async_method(self, async_session):
        """Test that create_batch_async creates and persists multiple objects."""
        users = await UserFactory.create_batch_async(async_session, 4)

        assert len(users) == 4
        assert all(isinstance(user, User) for user in users)

        # Verify they were persisted
        from sqlalchemy import select

        result = await async_session.execute(select(User))
        db_users = result.scalars().all()
        assert len(db_users) == 4

    @pytest.mark.unit
    async def test_create_batch_async_with_overrides(self, async_session):
        """Test that create_batch_async respects override parameters."""
        users = await UserFactory.create_batch_async(
            async_session, 3, full_name="Test Name"
        )

        assert len(users) == 3
        assert all(user.full_name == "Test Name" for user in users)


class TestTimestampedFactory:
    """Test the timestamped factory functionality."""

    @pytest.mark.unit
    def test_timestamped_factory_configuration(self):
        """Test that TimestampedFactory has correct configuration."""
        assert TimestampedFactory._meta.abstract is True
        assert hasattr(TimestampedFactory, "created_at")
        assert hasattr(TimestampedFactory, "updated_at")

    @pytest.mark.unit
    def test_timestamped_factory_generates_timestamps(self):
        """Test that TimestampedFactory generates created_at and updated_at."""
        user = UserFactory.build()

        assert user.created_at is not None
        assert user.updated_at is not None
        assert isinstance(user.created_at, type(user.updated_at))


class TestUserFactory:
    """Test the User factory functionality."""

    @pytest.mark.unit
    def test_user_factory_inherits_from_timestamped(self):
        """Test that UserFactory properly inherits from TimestampedFactory."""
        assert issubclass(UserFactory, TimestampedFactory)
        assert UserFactory._meta.model is User

    @pytest.mark.unit
    def test_user_factory_generates_unique_data(self):
        """Test that UserFactory generates unique data for each instance."""
        users = UserFactory.build_batch(10)

        # Test email uniqueness
        emails = [user.email for user in users]
        assert len(set(emails)) == 10, "Emails should be unique"

        # Test username uniqueness
        usernames = [user.username for user in users]
        assert len(set(usernames)) == 10, "Usernames should be unique"

    @pytest.mark.unit
    def test_user_factory_email_format(self):
        """Test that generated emails are valid format."""
        user = UserFactory.build()

        assert "@" in user.email
        assert "." in user.email
        assert len(user.email) > 5

    @pytest.mark.unit
    def test_user_factory_username_format(self):
        """Test that generated usernames are valid."""
        user = UserFactory.build()

        assert len(user.username) > 2
        assert user.username.isalnum() or "_" in user.username

    @pytest.mark.unit
    def test_user_factory_overrides_work(self):
        """Test that factory overrides work correctly."""
        custom_email = "custom@example.com"
        custom_username = "customuser"
        custom_name = "Custom User"

        user = UserFactory.build(
            email=custom_email, username=custom_username, full_name=custom_name
        )

        assert user.email == custom_email
        assert user.username == custom_username
        assert user.full_name == custom_name

    @pytest.mark.unit
    def test_user_factory_default_values(self):
        """Test that UserFactory sets appropriate default values."""
        user = UserFactory.build()

        assert user.hashed_password == test_settings.DEFAULT_TEST_HASHED_PASSWORD
        assert user.is_active is True
        assert user.full_name is not None
        assert len(user.full_name) > 0

    @pytest.mark.unit
    def test_user_factory_with_async_session(self, async_session):
        """Test that UserFactory works with async sessions."""
        user = UserFactory.build()
        async_session.add(user)

        # Should not raise any errors
        assert user.email is not None

    @pytest.mark.unit
    def test_faker_instance_configuration(self):
        """Test that the global faker instance is properly configured."""
        assert isinstance(fake, Faker)

        # Test that it generates data
        assert fake.email() != fake.email()  # Should be different
        assert fake.user_name() != fake.user_name()  # Should be different

    @pytest.mark.unit
    def test_factory_preserves_unique_constraints(self):
        """Test that factory respects unique constraints through unique providers."""
        # Generate many users and ensure no duplicates
        users = UserFactory.build_batch(50)

        emails = [user.email for user in users]
        usernames = [user.username for user in users]

        # All emails should be unique
        assert len(emails) == len(set(emails)), "Duplicate emails generated"

        # All usernames should be unique
        assert len(usernames) == len(set(usernames)), "Duplicate usernames generated"

    @pytest.mark.unit
    def test_factory_build_vs_create_difference(self):
        """Test the difference between build and create methods."""
        # Build doesn't persist
        built_user = UserFactory.build()
        assert built_user.id is None

        # Note: We don't test create() directly since it requires sync session
        # and our fixtures are async. The async equivalent is tested separately.

    @pytest.mark.unit
    def test_factory_lazy_attributes(self):
        """Test that lazy attributes work correctly."""
        # Create multiple users to ensure lazy evaluation works
        users = UserFactory.build_batch(5)

        # Each user should have different values due to lazy evaluation
        emails = [user.email for user in users]
        usernames = [user.username for user in users]
        names = [user.full_name for user in users]

        # Check that lazy functions were called for each instance
        assert len(set(emails)) == 5
        assert len(set(usernames)) == 5
        assert len(set(names)) == 5

    @pytest.mark.unit
    def test_factory_inheritance_chain(self):
        """Test that the factory inheritance chain is correct."""
        # UserFactory -> TimestampedFactory -> BaseFactory -> SQLAlchemyModelFactory
        mro = UserFactory.__mro__

        assert TimestampedFactory in mro
        assert BaseFactory in mro

        # Should have timestamp fields from TimestampedFactory
        user = UserFactory.build()
        assert hasattr(user, "created_at")
        assert hasattr(user, "updated_at")

    @pytest.mark.unit
    async def test_factory_works_with_database_constraints(self, async_session):
        """Test that factory-generated data works with actual database constraints."""
        # Create multiple users and commit them
        users = []
        for _ in range(5):
            user = UserFactory.build()
            async_session.add(user)
            users.append(user)

        # This should not raise any constraint violations
        await async_session.commit()

        # Verify all were created
        from sqlalchemy import select

        result = await async_session.execute(select(User))
        db_users = result.scalars().all()
        assert len(db_users) == 5

    @pytest.mark.unit
    def test_factory_generates_realistic_test_data(self):
        """Test that factory generates realistic-looking test data."""
        user = UserFactory.build()

        # Email should look like a real email
        assert "@" in user.email
        email_parts = user.email.split("@")
        assert len(email_parts) == 2
        assert len(email_parts[0]) > 0  # Local part
        assert "." in email_parts[1]  # Domain with TLD

        # Full name should look like a real name
        assert " " in user.full_name or len(user.full_name.split()) >= 1

        # Username should be reasonable length
        assert 3 <= len(user.username) <= 30
