"""Tests for UserService operations.

This module contains comprehensive tests for the UserService including:
- Unit tests for CRUD operations
- Performance benchmarks for metrics collection
- Concurrent operation tests (skipped by default)

Performance Testing Approach:
-----------------------------
Current: Collect metrics only, no hard thresholds
Future (BE-1): Environment-specific baselines with statistical regression detection

The performance tests in this module focus on collecting data rather than
enforcing specific thresholds. This approach accommodates varying CI environments
and allows for future establishment of environment-specific baselines.

Concurrent Testing:
------------------
Concurrent tests are marked with @pytest.mark.skip by default as they require
proper database connection pool configuration. They can be enabled when the
infrastructure supports multiple concurrent database sessions.

See Linear ticket BE-1 for upcoming test infrastructure migration that will
include testing templates and baseline configuration.
"""

import asyncio
import uuid
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import (
    UserCreate,
    UserUpdate,
)
from pattern_stack.features.users.service import UserService
from pattern_stack.testing.base import BaseServiceTest


@pytest.mark.integration
class TestUserService(BaseServiceTest):
    """Test UserService operations."""

    @pytest.fixture
    def user_service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.fixture
    def sample_user(self) -> User:
        """Create a sample user for testing."""
        return User(
            id=uuid.uuid4(),
            email="test@example.com",
            username="testuser",
            first_name="Test",
            last_name="User",
            display_name="Test User",
            hashed_password="$2b$12$hashed",
            is_active=True,
            is_superuser=False,
            timezone="UTC",
            locale="en-US",
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

    async def test_create_user(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test creating a new user."""
        user_data = UserCreate(
            email="new@example.com",
            password="SecurePass123!",
            first_name="New",
            last_name="User",
            username="newuser",
        )

        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$new_hashed_password"

            user = await user_service.create_user(db_session, user_data)

        assert user.email == "new@example.com"
        assert user.username == "newuser"
        assert user.first_name == "New"
        assert user.last_name == "User"
        assert user.hashed_password == "$2b$12$new_hashed_password"
        assert user.is_active is True
        assert user.password_changed_at is not None
        mock_hash.assert_called_once_with("SecurePass123!")

    async def test_create_user_with_display_name(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test creating user with custom display name."""
        user_data = UserCreate(
            email="display@example.com",
            password="SecurePass123!",
            first_name="First",
            last_name="Last",
            display_name="Custom Display",
        )

        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$hashed"
            user = await user_service.create_user(db_session, user_data)

        assert user.display_name == "Custom Display"

    async def test_create_user_auto_display_name(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test creating user with auto-generated display name."""
        user_data = UserCreate(
            email="auto@example.com",
            password="SecurePass123!",
            first_name="Auto",
            last_name="Generated",
        )

        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$hashed"
            user = await user_service.create_user(db_session, user_data)

        assert user.display_name == "Auto Generated"

    async def test_create_user_duplicate_email(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test creating user with duplicate email raises error."""
        user_data = UserCreate(
            email="duplicate@example.com",
            password="SecurePass123!",
            first_name="First",
            last_name="User",
        )

        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$hashed"
            await user_service.create_user(db_session, user_data)

            # Try to create another user with same email
            with pytest.raises(ValueError, match="email already exists"):
                await user_service.create_user(db_session, user_data)

    async def test_get_user(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test getting a user by ID."""
        db_session.add(sample_user)
        await db_session.commit()

        user = await user_service.get_user(db_session, sample_user.id)

        assert user is not None
        assert user.id == sample_user.id
        assert user.email == sample_user.email

    async def test_get_user_not_found(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test getting non-existent user returns None."""
        random_id = uuid.uuid4()
        user = await user_service.get_user(db_session, random_id)
        assert user is None

    async def test_get_by_email(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test getting user by email."""
        db_session.add(sample_user)
        await db_session.commit()

        user = await user_service.get_by_email(db_session, "test@example.com")

        assert user is not None
        assert user.email == "test@example.com"
        assert user.id == sample_user.id

    async def test_get_by_email_case_insensitive(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test getting user by email is case-insensitive."""
        db_session.add(sample_user)
        await db_session.commit()

        user = await user_service.get_by_email(db_session, "TEST@EXAMPLE.COM")

        assert user is not None
        assert user.email == "test@example.com"

    async def test_get_by_username(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test getting user by username."""
        db_session.add(sample_user)
        await db_session.commit()

        user = await user_service.get_by_username(db_session, "testuser")

        assert user is not None
        assert user.username == "testuser"
        assert user.id == sample_user.id

    async def test_get_by_username_not_found(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test getting user by non-existent username returns None."""
        user = await user_service.get_by_username(db_session, "nonexistent")
        assert user is None

    async def test_update_user(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test updating user information."""
        db_session.add(sample_user)
        await db_session.commit()

        update_data = UserUpdate(
            first_name="Updated",
            display_name="Updated Display",
            timezone="America/New_York",
        )

        updated_user = await user_service.update_user(
            db_session, sample_user.id, update_data
        )

        assert updated_user.first_name == "Updated"
        assert updated_user.display_name == "Updated Display"
        assert updated_user.timezone == "America/New_York"
        assert updated_user.last_name == "User"  # Unchanged

    async def test_update_user_not_found(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test updating non-existent user raises error."""
        update_data = UserUpdate(first_name="Updated")

        with pytest.raises(ValueError, match="User not found"):
            await user_service.update_user(db_session, uuid.uuid4(), update_data)

    async def test_delete_user_soft(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test soft deleting a user."""
        db_session.add(sample_user)
        await db_session.commit()

        result = await user_service.delete_user(db_session, sample_user.id, soft=True)

        assert result is True

        # User should still exist but be marked as deleted
        user = await user_service.get_user(db_session, sample_user.id)
        assert user is not None
        assert user.deleted_at is not None

    async def test_delete_user_hard(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test hard deleting a user."""
        db_session.add(sample_user)
        await db_session.commit()

        result = await user_service.delete_user(db_session, sample_user.id, soft=False)

        assert result is True

        # User should not exist anymore
        user = await user_service.get_user(db_session, sample_user.id)
        assert user is None

    async def test_change_password(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test changing user password."""
        db_session.add(sample_user)
        await db_session.commit()

        with (
            patch(
                "pattern_stack.features.users.service.verify_password"
            ) as mock_verify,
            patch(
                "pattern_stack.features.users.service.get_password_hash"
            ) as mock_hash,
        ):
            mock_verify.return_value = True
            mock_hash.return_value = "$2b$12$new_password_hash"

            result = await user_service.change_password(
                db_session, sample_user.id, "OldPass123!", "NewPass456!"
            )

        assert result is True

        # Check password was updated
        user = await user_service.get_user(db_session, sample_user.id)
        assert user is not None, "User should exist after password change"
        assert user.hashed_password == "$2b$12$new_password_hash"
        assert user.password_changed_at is not None

    async def test_change_password_wrong_current(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test changing password with wrong current password."""
        db_session.add(sample_user)
        await db_session.commit()

        with patch(
            "pattern_stack.features.users.service.verify_password"
        ) as mock_verify:
            mock_verify.return_value = False

            with pytest.raises(ValueError, match="Current password is incorrect"):
                await user_service.change_password(
                    db_session, sample_user.id, "WrongPass!", "NewPass456!"
                )

    async def test_verify_email(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test verifying user email."""
        sample_user.email_verified_at = None
        db_session.add(sample_user)
        await db_session.commit()

        user = await user_service.verify_email(db_session, sample_user.id)

        assert user.email_verified_at is not None
        assert isinstance(user.email_verified_at, datetime)

    async def test_verify_email_already_verified(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test verifying already verified email."""
        sample_user.email_verified_at = datetime.now(UTC)
        db_session.add(sample_user)
        await db_session.commit()

        original_time = sample_user.email_verified_at
        user = await user_service.verify_email(db_session, sample_user.id)

        # Should not change the verification time
        assert user.email_verified_at == original_time

    async def test_lock_account(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test locking a user account."""
        db_session.add(sample_user)
        await db_session.commit()

        user = await user_service.lock_account(
            db_session, sample_user.id, "Suspicious activity"
        )

        assert user.locked_at is not None
        assert user.is_active is False

    async def test_unlock_account(
        self, user_service: UserService, db_session: AsyncSession, sample_user: User
    ) -> None:
        """Test unlocking a user account."""
        sample_user.locked_at = datetime.now(UTC)
        sample_user.is_active = False
        db_session.add(sample_user)
        await db_session.commit()

        user = await user_service.unlock_account(db_session, sample_user.id)

        assert user.locked_at is None
        assert user.is_active is True

    async def test_list_users_basic(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test basic user listing functionality."""
        # Create test users
        users_data = [
            UserCreate(
                email=f"list_test_{i}@example.com",
                password="SecurePass123!",
                first_name=f"User{i}",
                last_name="List",
                username=f"listuser{i}",
            )
            for i in range(5)
        ]

        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$hashed"
            created_users = []
            for user_data in users_data:
                user = await user_service.create_user(db_session, user_data)
                created_users.append(user)

        # Test basic listing
        users, total_count = await user_service.list_users(db_session)

        assert len(users) >= 5  # At least our test users
        assert total_count >= 5
        assert isinstance(users, list)
        assert isinstance(total_count, int)

    async def test_list_users_pagination(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test user listing with pagination."""
        # Create test users
        users_data = [
            UserCreate(
                email=f"page_test_{i}@example.com",
                password="SecurePass123!",
                first_name=f"Page{i}",
                last_name="Test",
            )
            for i in range(10)
        ]

        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$hashed"
            for user_data in users_data:
                await user_service.create_user(db_session, user_data)

        # Test first page
        users_page1, total_count = await user_service.list_users(
            db_session, offset=0, limit=5
        )
        assert len(users_page1) == 5
        assert total_count >= 10

        # Test second page
        users_page2, total_count2 = await user_service.list_users(
            db_session, offset=5, limit=5
        )
        assert len(users_page2) >= 5
        assert total_count2 == total_count

        # Ensure different users in different pages
        page1_ids = {user.id for user in users_page1}
        page2_ids = {user.id for user in users_page2}
        assert page1_ids.isdisjoint(page2_ids)

    async def test_list_users_filtering(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test user listing with filtering."""
        # Create active and inactive users
        active_user = User(
            email="active@example.com",
            first_name="Active",
            last_name="User",
            hashed_password="$2b$12$hashed",
            is_active=True,
            is_superuser=False,
        )
        inactive_user = User(
            email="inactive@example.com",
            first_name="Inactive",
            last_name="User",
            hashed_password="$2b$12$hashed",
            is_active=False,
            is_superuser=False,
        )
        superuser = User(
            email="super@example.com",
            first_name="Super",
            last_name="User",
            hashed_password="$2b$12$hashed",
            is_active=True,
            is_superuser=True,
        )

        db_session.add_all([active_user, inactive_user, superuser])
        await db_session.commit()

        # Test filtering by active status
        active_users, _active_count = await user_service.list_users(
            db_session, is_active=True
        )
        inactive_users, _inactive_count = await user_service.list_users(
            db_session, is_active=False
        )

        assert all(user.is_active for user in active_users)
        assert all(not user.is_active for user in inactive_users)

        # Test filtering by superuser status
        superusers, _super_count = await user_service.list_users(
            db_session, is_superuser=True
        )
        regular_users, _regular_count = await user_service.list_users(
            db_session, is_superuser=False
        )

        assert all(user.is_superuser for user in superusers)
        assert all(not user.is_superuser for user in regular_users)

    async def test_list_users_ordering(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test user listing with different ordering."""
        # Create users with different creation times and emails
        import time

        users_data = [
            ("zzz@example.com", "ZUser"),
            ("aaa@example.com", "AUser"),
            ("mmm@example.com", "MUser"),
        ]

        created_users = []
        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$hashed"
            for email, name in users_data:
                user_data = UserCreate(
                    email=email,
                    password="SecurePass123!",
                    first_name=name,
                    last_name="Order",
                )
                user = await user_service.create_user(db_session, user_data)
                created_users.append(user)
                time.sleep(0.01)  # Small delay to ensure different creation times

        # Test ordering by email ascending
        users_email_asc, _ = await user_service.list_users(
            db_session, order_by="email", order_desc=False, limit=3
        )
        emails_asc = [
            user.email
            for user in users_email_asc
            if user.email in [u[0] for u in users_data]
        ]
        assert emails_asc == sorted(emails_asc)

        # Test ordering by email descending
        users_email_desc, _ = await user_service.list_users(
            db_session, order_by="email", order_desc=True, limit=3
        )
        emails_desc = [
            user.email
            for user in users_email_desc
            if user.email in [u[0] for u in users_data]
        ]
        assert emails_desc == sorted(emails_desc, reverse=True)

        # Test ordering by created_at (default is descending)
        users_created_desc, _ = await user_service.list_users(
            db_session, order_by="created_at", order_desc=True, limit=10
        )
        created_times = [user.created_at for user in users_created_desc]
        # Should be ordered from newest to oldest
        for i in range(len(created_times) - 1):
            assert created_times[i] >= created_times[i + 1]


@pytest.mark.benchmark
class TestUserServicePerformance(BaseServiceTest):
    """Performance benchmarks for UserService."""

    @pytest.fixture
    def user_service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    async def test_create_user_performance(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test user creation performance - collect metrics for baseline."""
        import time

        user_data = UserCreate(
            email=f"perf{uuid.uuid4()}@example.com",
            password="SecurePass123!",
            first_name="Perf",
            last_name="Test",
        )

        with patch(
            "pattern_stack.features.users.service.get_password_hash"
        ) as mock_hash:
            mock_hash.return_value = "$2b$12$hashed"

            start = time.perf_counter()
            await user_service.create_user(db_session, user_data)
            duration = (time.perf_counter() - start) * 1000

        # Collect metrics for future baseline establishment
        print(f"User creation: {duration:.4f}ms")
        # No hard assertion - just ensure operation completed
        assert duration > 0, "Operation should have taken measurable time"

    async def test_get_user_performance(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test user lookup performance - collect metrics for baseline."""
        import time

        # Create a user first
        user = User(
            email=f"lookup{uuid.uuid4()}@example.com",
            first_name="Lookup",
            last_name="Test",
            hashed_password="$2b$12$hashed",
        )
        db_session.add(user)
        await db_session.commit()

        start = time.perf_counter()
        await user_service.get_user(db_session, user.id)
        duration = (time.perf_counter() - start) * 1000

        # Collect metrics for future baseline establishment
        print(f"User lookup: {duration:.4f}ms")
        # No hard assertion - just ensure operation completed
        assert duration > 0, "Operation should have taken measurable time"


@pytest.mark.slow
@pytest.mark.skip(reason="Concurrent DB operations need connection pool configuration")
class TestUserServiceConcurrency(BaseServiceTest):
    """Test concurrent user operations.

    Note: These tests are skipped by default as they require proper connection
    pool configuration. They can be enabled when the database layer supports
    concurrent operations with multiple sessions.
    """

    @pytest.fixture
    def user_service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.mark.asyncio
    async def test_concurrent_user_creation(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test that multiple concurrent user creations work correctly.

        Simulates 10 concurrent registration attempts.
        """
        import time

        async def create_user(index: int) -> User | Exception:
            """Create a single user."""
            try:
                user_data = UserCreate(
                    email=f"concurrent{index}_{uuid.uuid4()}@example.com",
                    password="SecurePass123!",
                    first_name=f"User{index}",
                    last_name="Concurrent",
                )

                with patch(
                    "pattern_stack.features.users.service.get_password_hash"
                ) as mock:
                    mock.return_value = f"$2b$12$hashed_{index}"
                    return await user_service.create_user(db_session, user_data)
            except Exception as e:
                return e

        # Create 10 users concurrently
        start_time = time.time()
        tasks = [create_user(i) for i in range(10)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        elapsed = time.time() - start_time

        # Count successful creations
        successful = sum(1 for r in results if not isinstance(r, Exception))

        print(f"Concurrent user creation: {successful}/10 succeeded in {elapsed:.3f}s")
        assert successful >= 8, f"Only {successful}/10 user creations succeeded"

    @pytest.mark.asyncio
    async def test_concurrent_duplicate_email_handling(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test race condition handling for duplicate emails.

        Multiple concurrent attempts to create users with the same email.
        """

        duplicate_email = f"duplicate_{uuid.uuid4()}@example.com"

        async def create_duplicate_user(index: int) -> User | Exception:
            """Attempt to create user with duplicate email."""
            try:
                user_data = UserCreate(
                    email=duplicate_email,
                    password="SecurePass123!",
                    first_name=f"Duplicate{index}",
                    last_name="User",
                )

                with patch(
                    "pattern_stack.features.users.service.get_password_hash"
                ) as mock:
                    mock.return_value = "$2b$12$hashed"
                    return await user_service.create_user(db_session, user_data)
            except ValueError as e:
                return e

        # Try to create 5 users with the same email concurrently
        tasks = [create_duplicate_user(i) for i in range(5)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Exactly one should succeed, others should fail
        successful = sum(1 for r in results if not isinstance(r, Exception))
        failed = sum(
            1
            for r in results
            if isinstance(r, ValueError) and "already exists" in str(r)
        )

        print(
            f"Duplicate email handling: {successful} succeeded, {failed} properly rejected"
        )
        assert successful == 1, f"Expected exactly 1 success, got {successful}"
        assert failed == 4, f"Expected 4 failures, got {failed}"

    @pytest.mark.asyncio
    async def test_concurrent_user_lookups(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Test multiple simultaneous user queries.

        Creates users then performs concurrent lookups.
        """
        import time

        # Create test users first
        users = []
        for i in range(5):
            user = User(
                email=f"lookup{i}_{uuid.uuid4()}@example.com",
                first_name=f"Lookup{i}",
                last_name="Test",
                hashed_password="$2b$12$hashed",
            )
            db_session.add(user)
            users.append(user)
        await db_session.commit()

        # Perform concurrent lookups
        async def lookup_user(user_id: uuid.UUID) -> User | None:
            """Lookup a single user."""
            return await user_service.get_user(db_session, user_id)

        start_time = time.time()
        # Each user looked up 5 times = 25 total lookups
        tasks = []
        for user in users:
            for _ in range(5):
                tasks.append(lookup_user(user.id))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        elapsed = time.time() - start_time

        # Count successful lookups
        successful = sum(
            1 for r in results if r is not None and not isinstance(r, Exception)
        )

        print(f"Concurrent lookups: {successful}/25 succeeded in {elapsed:.3f}s")
        assert successful >= 23, f"Only {successful}/25 lookups succeeded"


@pytest.mark.benchmark
class TestUserServicePerformanceMetrics(BaseServiceTest):
    """Collect comprehensive performance metrics for future baseline establishment.

    This class focuses on data collection rather than enforcement of specific
    performance thresholds. The collected metrics will be used to establish
    environment-specific baselines in the future.

    Future Enhancement (BE-1):
    - Configurable performance baselines per environment
    - Statistical regression detection
    - Integration with CI performance tracking
    """

    @pytest.fixture
    def user_service(self) -> UserService:
        """Create a UserService instance."""
        return UserService()

    @pytest.mark.asyncio
    async def test_comprehensive_performance_metrics(
        self, user_service: UserService, db_session: AsyncSession
    ) -> None:
        """Collect detailed performance metrics for all critical operations.

        Runs multiple iterations of each operation and calculates statistics.
        Output format is designed for CI collection and future baseline establishment.
        """
        import statistics
        import time

        iterations = 10  # Number of times to run each operation

        # Metrics storage
        create_times: list[float] = []
        lookup_times: list[float] = []
        update_times: list[float] = []
        delete_times: list[float] = []

        print("\n=== User Service Performance Metrics Collection ===")
        print(f"Iterations per operation: {iterations}")
        print("All times in milliseconds")
        print("")

        # Test 1: User Creation Performance
        for i in range(iterations):
            user_data = UserCreate(
                email=f"metrics_create_{i}_{uuid.uuid4()}@example.com",
                password="SecurePass123!",
                first_name=f"Metrics{i}",
                last_name="Test",
            )

            with patch(
                "pattern_stack.features.users.service.get_password_hash"
            ) as mock:
                mock.return_value = "$2b$12$hashed"

                start = time.perf_counter()
                user = await user_service.create_user(db_session, user_data)
                duration = (time.perf_counter() - start) * 1000
                create_times.append(duration)

        # Test 2: User Lookup Performance
        # Create users for lookup testing
        lookup_users = []
        for i in range(iterations):
            user = User(
                email=f"metrics_lookup_{i}_{uuid.uuid4()}@example.com",
                first_name=f"Lookup{i}",
                last_name="Test",
                hashed_password="$2b$12$hashed",
            )
            db_session.add(user)
            lookup_users.append(user)
        await db_session.commit()

        for user in lookup_users:
            start = time.perf_counter()
            await user_service.get_user(db_session, user.id)
            duration = (time.perf_counter() - start) * 1000
            lookup_times.append(duration)

        # Test 3: User Update Performance
        for user in lookup_users[:iterations]:
            update_data = UserUpdate(
                first_name=f"Updated{uuid.uuid4()}",
            )

            start = time.perf_counter()
            await user_service.update_user(db_session, user.id, update_data)
            duration = (time.perf_counter() - start) * 1000
            update_times.append(duration)

        # Test 4: User Delete Performance (soft delete)
        for user in lookup_users[:iterations]:
            start = time.perf_counter()
            await user_service.delete_user(db_session, user.id, soft=True)
            duration = (time.perf_counter() - start) * 1000
            delete_times.append(duration)

        # Calculate and display statistics
        def print_stats(operation: str, times: list[float]) -> None:
            """Print statistics for an operation."""
            if not times:
                return

            sorted_times = sorted(times)
            p50 = sorted_times[len(sorted_times) // 2]
            p95_idx = int(len(sorted_times) * 0.95)
            p95 = sorted_times[min(p95_idx, len(sorted_times) - 1)]

            print(f"{operation}:")
            print(f"  Min:    {min(times):.4f}ms")
            print(f"  Max:    {max(times):.4f}ms")
            print(f"  Mean:   {statistics.mean(times):.4f}ms")
            print(f"  Median: {statistics.median(times):.4f}ms")
            print(
                f"  StdDev: {statistics.stdev(times):.4f}ms"
                if len(times) > 1
                else "  StdDev: N/A"
            )
            print(f"  P50:    {p50:.4f}ms")
            print(f"  P95:    {p95:.4f}ms")
            print("")

        print_stats("User Creation", create_times)
        print_stats("User Lookup", lookup_times)
        print_stats("User Update", update_times)
        print_stats("User Delete (soft)", delete_times)

        print("=== End Performance Metrics ===\n")

        # Basic sanity checks - operations completed successfully
        assert len(create_times) == iterations, "All create operations should complete"
        assert len(lookup_times) == iterations, "All lookup operations should complete"
        assert len(update_times) == iterations, "All update operations should complete"
        assert len(delete_times) == iterations, "All delete operations should complete"

        # Ensure all operations took measurable time
        assert all(t > 0 for t in create_times), (
            "All operations should take measurable time"
        )
        assert all(t > 0 for t in lookup_times), (
            "All operations should take measurable time"
        )
        assert all(t > 0 for t in update_times), (
            "All operations should take measurable time"
        )
        assert all(t > 0 for t in delete_times), (
            "All operations should take measurable time"
        )
