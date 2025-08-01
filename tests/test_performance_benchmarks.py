"""Performance benchmark tests for critical operations."""

import pytest
from passlib.context import CryptContext
from sqlalchemy import select

from pattern_stack.features.users.models import User
from tests.features.users.factories import UserFactory


@pytest.mark.performance
class TestPerformanceBenchmarks:
    """Performance benchmarks for monitoring regression."""

    @pytest.mark.benchmark(group="auth", min_rounds=10)
    def test_password_hashing_performance(self, benchmark):
        """Benchmark password hashing performance."""
        pwd_context = CryptContext(
            schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12
        )

        def hash_password():
            return pwd_context.hash("Test123!@#Password")

        result = benchmark(hash_password)
        assert result.startswith("$2b$")

        # Performance threshold: password hashing should complete within 500ms
        assert benchmark.stats["mean"] < 0.5, "Password hashing taking too long"

    @pytest.mark.benchmark(group="auth", min_rounds=50)
    def test_password_verification_performance(self, benchmark):
        """Benchmark password verification performance."""
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        hashed = pwd_context.hash("Test123!@#Password")

        def verify_password():
            return pwd_context.verify("Test123!@#Password", hashed)

        result = benchmark(verify_password)
        assert result is True

        # Verification should be faster than hashing
        assert benchmark.stats["mean"] < 0.5, "Password verification taking too long"

    @pytest.mark.benchmark(group="factory", min_rounds=100)
    def test_user_factory_build_performance(self, benchmark):
        """Benchmark UserFactory.build() performance."""

        def build_user():
            return UserFactory.build()

        user = benchmark(build_user)
        assert user.email is not None
        assert user.username is not None

        # Factory build should be very fast (< 50ms)
        assert benchmark.stats["mean"] < 0.05, (
            "UserFactory.build() exceeding 50ms threshold"
        )

    @pytest.mark.benchmark(group="factory", min_rounds=20)
    def test_user_factory_create_performance(self, benchmark, sync_session):
        """Benchmark UserFactory.create() performance with database."""
        # Set the session for factory_boy
        from tests.features.users.factories import UserFactory

        UserFactory._meta.sqlalchemy_session = sync_session

        def create_user():
            user = UserFactory.create()
            sync_session.commit()
            sync_session.delete(user)
            sync_session.commit()
            return user

        user = benchmark(create_user)
        assert user.id is not None

        # Database operations are slower but should still be reasonable
        assert benchmark.stats["mean"] < 0.1, (
            "UserFactory.create() exceeding 100ms threshold"
        )

    @pytest.mark.benchmark(group="database", min_rounds=50)
    def test_simple_query_performance(self, benchmark, sync_session):
        """Benchmark simple database query performance."""
        # Set the session for factory_boy
        from tests.features.users.factories import UserFactory

        UserFactory._meta.sqlalchemy_session = sync_session

        # Create test data
        users = [UserFactory.create() for _ in range(10)]
        sync_session.commit()

        def query_users():
            return sync_session.execute(select(User).limit(5)).scalars().all()

        result = benchmark(query_users)
        assert len(result) == 5

        # Cleanup
        for user in users:
            sync_session.delete(user)
        sync_session.commit()

        # Simple queries should be fast
        assert benchmark.stats["mean"] < 0.05, "Simple query exceeding 50ms threshold"

    @pytest.mark.benchmark(group="database", min_rounds=20)
    def test_complex_query_performance(self, benchmark, sync_session):
        """Benchmark complex database query performance."""
        # Set the session for factory_boy
        from tests.features.users.factories import UserFactory

        UserFactory._meta.sqlalchemy_session = sync_session

        # Create test data
        users = [UserFactory.create() for _ in range(50)]
        sync_session.commit()

        def complex_query():
            return (
                sync_session.execute(
                    select(User)
                    .where(User.is_active)
                    .order_by(User.created_at.desc())
                    .limit(10)
                )
                .scalars()
                .all()
            )

        benchmark(complex_query)

        # Cleanup
        for user in users:
            sync_session.delete(user)
        sync_session.commit()

        # Complex queries should still complete reasonably fast
        assert benchmark.stats["mean"] < 0.1, "Complex query exceeding 100ms threshold"

    @pytest.mark.benchmark(group="config", min_rounds=1000)
    def test_settings_access_performance(self, benchmark):
        """Benchmark settings access performance."""
        from pattern_stack.atoms.config import settings

        def access_settings():
            return settings.DATABASE_URL

        result = benchmark(access_settings)
        assert result is not None

        # Settings access should be instant (cached)
        assert benchmark.stats["mean"] < 0.001, "Settings access too slow"

    @pytest.mark.benchmark(group="config", min_rounds=100)
    def test_settings_initialization_performance(self, benchmark):
        """Benchmark settings initialization performance."""
        from pattern_stack.atoms.config.settings import Settings

        def create_settings():
            return Settings()

        result = benchmark(create_settings)
        assert result.ENVIRONMENT is not None

        # Settings initialization should be fast
        assert benchmark.stats["mean"] < 0.01, "Settings initialization too slow"
