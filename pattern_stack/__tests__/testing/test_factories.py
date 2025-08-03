"""Tests for Pattern Stack factory classes."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import factory
import pytest
from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import declarative_base

from pattern_stack.testing.factories import (
    AsyncFactory,
    BaseFactory,
    TimestampedFactory,
)

# Create test base for this module
TestBase = declarative_base()


# Test models for factory testing
class TestUser(TestBase):
    """Test model for factory testing."""

    __tablename__ = "test_users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(255), nullable=False)


class TestPost(TestBase):
    """Test model with timestamps for factory testing."""

    __tablename__ = "test_posts"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    content = Column(String(1000), nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


# Test factories
class TestUserFactory(BaseFactory):
    """Test factory for TestUser model."""

    class Meta:
        model = TestUser
        sqlalchemy_session_persistence = "commit"

    email = factory.Faker("email")  # type: ignore[attr-defined,no-untyped-call]
    name = factory.Faker("name")  # type: ignore[attr-defined,no-untyped-call]


class TestAsyncUserFactory(AsyncFactory):
    """Test async factory for TestUser model."""

    class Meta:
        model = TestUser

    email = factory.Faker("email")  # type: ignore[attr-defined,no-untyped-call]
    name = factory.Faker("name")  # type: ignore[attr-defined,no-untyped-call]


class TestTimestampedPostFactory(TimestampedFactory):
    """Test timestamped factory for TestPost model."""

    class Meta:
        model = TestPost

    title = factory.Faker("sentence")  # type: ignore[attr-defined,no-untyped-call]
    content = factory.Faker("text")  # type: ignore[attr-defined,no-untyped-call]


class TestBaseFactory:
    """Test suite for BaseFactory class."""

    def test_base_factory_is_abstract(self) -> None:
        """Test that BaseFactory is properly configured as abstract."""
        assert BaseFactory._meta.abstract is True
        assert BaseFactory._meta.sqlalchemy_session_persistence == "commit"  # type: ignore[attr-defined]

    def test_build_batch_creates_multiple_objects(self) -> None:
        """Test build_batch creates correct number of objects without persisting."""
        objects = TestUserFactory.build_batch(3)

        assert len(objects) == 3
        for obj in objects:
            assert isinstance(obj, TestUser)
            assert obj.email is not None
            assert obj.name is not None
            # Objects should not have IDs since they weren't persisted
            assert obj.id is None

    def test_build_batch_with_kwargs(self) -> None:
        """Test build_batch with additional keyword arguments."""
        name_override = "Test User"
        objects = TestUserFactory.build_batch(2, name=name_override)

        assert len(objects) == 2
        for obj in objects:
            assert obj.name == name_override
            assert obj.email is not None  # Should still be generated

    @pytest.mark.asyncio
    async def test_create_batch_async_with_mock_session(self) -> None:
        """Test create_batch_async with mock session."""
        mock_session = AsyncMock(spec=AsyncSession)

        # Mock the built objects
        with patch.object(TestUserFactory, "build") as mock_build:
            mock_user1 = TestUser(email="test1@example.com", name="User 1")
            mock_user2 = TestUser(email="test2@example.com", name="User 2")
            mock_build.side_effect = [mock_user1, mock_user2]

            objects = await TestUserFactory.create_batch_async(mock_session, 2)

            # Verify session operations
            assert mock_session.add.call_count == 2
            mock_session.commit.assert_called_once()

            # Verify returned objects
            assert len(objects) == 2
            assert objects == [mock_user1, mock_user2]

    @pytest.mark.asyncio
    async def test_create_batch_async_with_kwargs(self) -> None:
        """Test create_batch_async with additional keyword arguments."""
        mock_session = AsyncMock(spec=AsyncSession)
        name_override = "Batch User"

        with patch.object(TestUserFactory, "build") as mock_build:
            mock_user = TestUser(email="test@example.com", name=name_override)
            mock_build.return_value = mock_user

            objects = await TestUserFactory.create_batch_async(
                mock_session, 1, name=name_override
            )

            # Verify build was called with kwargs
            mock_build.assert_called_once_with(name=name_override)
            assert len(objects) == 1


class TestAsyncFactory:
    """Test suite for AsyncFactory class."""

    def test_async_factory_is_abstract(self) -> None:
        """Test that AsyncFactory is properly configured as abstract."""
        assert AsyncFactory._meta.abstract is True

    @pytest.mark.asyncio
    async def test_create_async_single_object(self) -> None:
        """Test create_async creates and refreshes single object."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch.object(TestAsyncUserFactory, "build") as mock_build:
            mock_user = TestUser(email="test@example.com", name="Test User")
            mock_build.return_value = mock_user

            result = await TestAsyncUserFactory.create_async(mock_session)

            # Verify session operations
            mock_session.add.assert_called_once_with(mock_user)
            mock_session.commit.assert_called_once()
            mock_session.refresh.assert_called_once_with(mock_user)

            # Verify returned object
            assert result is mock_user

    @pytest.mark.asyncio
    async def test_create_async_with_kwargs(self) -> None:
        """Test create_async with keyword arguments."""
        mock_session = AsyncMock(spec=AsyncSession)
        email_override = "custom@example.com"

        with patch.object(TestAsyncUserFactory, "build") as mock_build:
            mock_user = TestUser(email=email_override, name="Test User")
            mock_build.return_value = mock_user

            result = await TestAsyncUserFactory.create_async(
                mock_session, email=email_override
            )

            # Verify build was called with kwargs
            mock_build.assert_called_once_with(email=email_override)
            assert result is mock_user

    @pytest.mark.asyncio
    async def test_create_batch_async_with_refresh(self) -> None:
        """Test create_batch_async refreshes all objects."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch.object(TestAsyncUserFactory, "build") as mock_build:
            mock_user1 = TestUser(email="test1@example.com", name="User 1")
            mock_user2 = TestUser(email="test2@example.com", name="User 2")
            mock_build.side_effect = [mock_user1, mock_user2]

            objects = await TestAsyncUserFactory.create_batch_async(mock_session, 2)

            # Verify session operations
            assert mock_session.add.call_count == 2
            mock_session.commit.assert_called_once()

            # Verify refresh was called for each object
            assert mock_session.refresh.call_count == 2
            mock_session.refresh.assert_any_call(mock_user1)
            mock_session.refresh.assert_any_call(mock_user2)

            # Verify returned objects
            assert len(objects) == 2
            assert objects == [mock_user1, mock_user2]

    def test_async_factory_inherits_from_base_factory(self) -> None:
        """Test that AsyncFactory inherits from BaseFactory."""
        assert issubclass(AsyncFactory, BaseFactory)

    def test_async_factory_build_batch_inherited(self) -> None:
        """Test that AsyncFactory inherits build_batch from BaseFactory."""
        objects = TestAsyncUserFactory.build_batch(2)

        assert len(objects) == 2
        for obj in objects:
            assert isinstance(obj, TestUser)
            assert obj.email is not None
            assert obj.name is not None


class TestTimestampedFactory:
    """Test suite for TimestampedFactory class."""

    def test_timestamped_factory_is_abstract(self) -> None:
        """Test that TimestampedFactory is properly configured as abstract."""
        assert TimestampedFactory._meta.abstract is True

    def test_timestamped_factory_creates_timestamps(self) -> None:
        """Test that TimestampedFactory automatically creates timestamps."""
        post = TestTimestampedPostFactory.build()

        assert isinstance(post, TestPost)
        assert post.title is not None
        assert post.content is not None
        assert isinstance(post.created_at, datetime)
        assert isinstance(post.updated_at, datetime)

    def test_timestamped_factory_timestamps_are_recent(self) -> None:
        """Test that generated timestamps are recent."""
        before = datetime.now(UTC)
        post = TestTimestampedPostFactory.build()
        after = datetime.now(UTC)

        # Make timestamps timezone-aware for comparison
        created_aware = (
            post.created_at.replace(tzinfo=UTC)
            if post.created_at.tzinfo is None
            else post.created_at
        )
        updated_aware = (
            post.updated_at.replace(tzinfo=UTC)
            if post.updated_at.tzinfo is None
            else post.updated_at
        )

        assert before <= created_aware <= after
        assert before <= updated_aware <= after

    def test_timestamped_factory_inherits_from_base(self) -> None:
        """Test that TimestampedFactory inherits from BaseFactory."""
        assert issubclass(TimestampedFactory, BaseFactory)

    def test_timestamped_factory_build_batch(self) -> None:
        """Test that TimestampedFactory can use build_batch from BaseFactory."""
        posts = TestTimestampedPostFactory.build_batch(3)

        assert len(posts) == 3
        for post in posts:
            assert isinstance(post, TestPost)
            assert isinstance(post.created_at, datetime)
            assert isinstance(post.updated_at, datetime)

    def test_timestamped_factory_with_custom_attributes(self) -> None:
        """Test TimestampedFactory with custom attribute overrides."""
        custom_title = "Custom Post Title"
        post = TestTimestampedPostFactory.build(title=custom_title)

        assert post.title == custom_title
        assert post.content is not None
        assert isinstance(post.created_at, datetime)
        assert isinstance(post.updated_at, datetime)

    @pytest.mark.asyncio
    async def test_timestamped_factory_create_batch_async(self) -> None:
        """Test TimestampedFactory with async batch creation."""
        mock_session = AsyncMock(spec=AsyncSession)

        with patch.object(TestTimestampedPostFactory, "build") as mock_build:
            mock_post1 = TestPost(
                title="Post 1",
                content="Content 1",
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
            mock_post2 = TestPost(
                title="Post 2",
                content="Content 2",
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
            mock_build.side_effect = [mock_post1, mock_post2]

            posts = await TestTimestampedPostFactory.create_batch_async(mock_session, 2)

            # Verify session operations
            assert mock_session.add.call_count == 2
            mock_session.commit.assert_called_once()

            # Verify returned objects
            assert len(posts) == 2
            assert posts == [mock_post1, mock_post2]
