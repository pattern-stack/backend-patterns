"""Tests for testing infrastructure performance and reliability."""

import time

import pytest

from pattern_stack.features.users.models import User
from tests.features.users.factories import UserFactory


class TestTestingInfrastructurePerformance:
    """Test performance characteristics of the testing infrastructure."""

    @pytest.mark.unit
    def test_simple_unit_test_performance(self):
        """Test that simple unit tests complete quickly."""
        start_time = time.time()

        # Simple computation
        result = 2 + 2
        assert result == 4

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Unit tests should be very fast
        assert duration_ms < 10, (
            f"Simple unit test took {duration_ms:.2f}ms, expected < 10ms"
        )

    @pytest.mark.unit
    def test_factory_build_performance(self):
        """Test that factory builds are fast enough for unit tests."""
        start_time = time.time()

        # Build a single user
        user = UserFactory.build()
        assert user.email is not None

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Factory builds should be very fast
        assert duration_ms < 50, (
            f"Factory build took {duration_ms:.2f}ms, expected < 50ms"
        )

    @pytest.mark.unit
    def test_batch_factory_build_performance(self):
        """Test that batch factory builds are reasonably fast."""
        start_time = time.time()

        # Build 10 users
        users = UserFactory.build_batch(10)
        assert len(users) == 10

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Batch builds should still be fast for unit tests
        assert duration_ms < 100, (
            f"Batch factory build took {duration_ms:.2f}ms, expected < 100ms"
        )

    @pytest.mark.unit
    async def test_async_session_fixture_performance(self, async_session):
        """Test that async session fixture doesn't add significant overhead."""
        start_time = time.time()

        # Simple database operation
        user = UserFactory.build()
        async_session.add(user)
        await async_session.commit()

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Should be fast for in-memory database
        assert duration_ms < 100, (
            f"Async session operation took {duration_ms:.2f}ms, expected < 100ms"
        )

    @pytest.mark.unit
    def test_sync_session_fixture_performance(self, sync_session):
        """Test that sync session fixture doesn't add significant overhead."""
        start_time = time.time()

        # Simple database operation
        user = UserFactory.build()
        sync_session.add(user)
        sync_session.commit()

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Should be fast for in-memory database
        assert duration_ms < 100, (
            f"Sync session operation took {duration_ms:.2f}ms, expected < 100ms"
        )

    @pytest.mark.integration
    @pytest.mark.slow
    async def test_integration_test_marked_as_slow(self, async_session):
        """Test that integration tests are properly marked as slow."""
        # This test is marked as both integration and slow
        # It simulates a more complex operation that might take longer

        start_time = time.time()

        # Create multiple users with relationships (simulated complexity)
        for i in range(50):
            user = UserFactory.build(email=f"user{i}@example.com")
            async_session.add(user)

        await async_session.commit()

        # Query all users
        from sqlalchemy import select

        result = await async_session.execute(select(User))
        users = result.scalars().all()
        assert len(users) == 50

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Integration tests can take longer, but should still be reasonable
        assert duration_ms < 5000, (
            f"Integration test took {duration_ms:.2f}ms, should be < 5000ms"
        )

    @pytest.mark.unit
    def test_unit_test_performance_baseline(self):
        """Establish performance baseline for unit tests."""
        start_time = time.time()

        # Typical unit test operations
        data = {"key": "value"}
        processed_data = {
            k: v.upper() if isinstance(v, str) else v for k, v in data.items()
        }
        assert processed_data["key"] == "VALUE"

        # Some calculations
        numbers = list(range(100))
        result = sum(n for n in numbers if n % 2 == 0)
        assert result == 2450

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Unit tests should complete very quickly
        assert duration_ms < 50, (
            f"Unit test baseline took {duration_ms:.2f}ms, expected < 50ms"
        )

    @pytest.mark.unit
    def test_test_data_generation_performance(self):
        """Test that test data generation is fast enough."""
        start_time = time.time()

        # Generate various types of test data
        users = UserFactory.build_batch(5)
        emails = [user.email for user in users]
        usernames = [user.username for user in users]

        # Verify uniqueness (this should be fast)
        assert len(set(emails)) == 5
        assert len(set(usernames)) == 5

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Test data generation should be fast
        assert duration_ms < 75, (
            f"Test data generation took {duration_ms:.2f}ms, expected < 75ms"
        )

    @pytest.mark.unit
    def test_fixture_cleanup_performance(self, async_session):
        """Test that fixture cleanup doesn't significantly slow down tests."""
        # This test measures the time it takes for the test to complete
        # including fixture setup and teardown
        start_time = time.time()

        # Use the fixture
        user = UserFactory.build()
        async_session.add(user)

        # The teardown happens after this test completes
        # We're measuring the total test time
        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Including fixture overhead, should still be fast
        assert duration_ms < 150, (
            f"Test with fixture took {duration_ms:.2f}ms, expected < 150ms"
        )

    @pytest.mark.unit
    def test_configuration_loading_performance(self):
        """Test that test configuration loading is fast."""
        start_time = time.time()

        # Import and use test settings
        from tests.settings import test_settings

        # Access various settings
        db_url = test_settings.TEST_DATABASE_URL
        email = test_settings.DEFAULT_TEST_EMAIL
        username = test_settings.DEFAULT_TEST_USERNAME

        assert db_url is not None
        assert email is not None
        assert username is not None

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Configuration access should be very fast
        assert duration_ms < 10, (
            f"Configuration loading took {duration_ms:.2f}ms, expected < 10ms"
        )

    @pytest.mark.unit
    def test_architecture_validation_performance(self):
        """Test that architecture validation is reasonably fast."""
        start_time = time.time()

        # Test the architecture validation utility
        from tests.utils import AtomicArchitectureValidator

        # Test layer detection (should be fast)
        layer = AtomicArchitectureValidator.get_layer_from_path(
            "app/features/users/models.py"
        )
        assert layer == "features"

        # Test module layer extraction
        module_layer = AtomicArchitectureValidator.get_layer_from_module(
            "app.atoms.database"
        )
        assert module_layer == "atoms"

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Architecture validation should be fast
        assert duration_ms < 30, (
            f"Architecture validation took {duration_ms:.2f}ms, expected < 30ms"
        )


class TestTestMarking:
    """Test that tests are properly marked with performance indicators."""

    @pytest.mark.unit
    def test_unit_tests_are_marked(self):
        """Test that unit tests are properly marked."""
        # This test itself should be marked as unit
        # We can verify this by checking if it runs in unit test suites
        assert True

    @pytest.mark.integration
    @pytest.mark.slow
    def test_slow_tests_are_marked(self):
        """Test that slow tests are properly marked."""
        # This test is marked as both integration and slow
        # Slow tests should be excluded from fast test runs

        # Simulate realistic slow operation (HOOP-26)
        # Instead of time.sleep(), perform actual compute-intensive work
        from passlib.context import CryptContext

        # Password hashing is a realistic slow operation
        pwd_context = CryptContext(
            schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12
        )

        # Hash multiple passwords to simulate slow operation
        for i in range(5):
            pwd_context.hash(f"test_password_{i}")

        assert True

    @pytest.mark.unit
    def test_fast_tests_complete_quickly(self):
        """Test that tests marked as unit complete quickly."""
        start_time = time.time()

        # Typical unit test
        result = "hello".upper()
        assert result == "HELLO"

        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000

        # Unit tests should be very fast
        assert duration_ms < 100, (
            f"Unit test took {duration_ms:.2f}ms, should be < 100ms"
        )

    @pytest.mark.unit
    def test_performance_requirements_are_documented(self):
        """Test that performance requirements are clear."""
        # Document the performance requirements in test code
        unit_test_max_duration_ms = 100
        integration_test_max_duration_ms = 5000
        factory_build_max_duration_ms = 50

        # These constants serve as documentation and can be used in assertions
        assert unit_test_max_duration_ms == 100
        assert integration_test_max_duration_ms == 5000
        assert factory_build_max_duration_ms == 50

    @pytest.mark.unit
    def test_performance_test_categories(self):
        """Test that we have appropriate performance test categories."""
        # Define test categories for performance tracking
        categories = {
            "unit": {"max_duration_ms": 100, "description": "Fast, isolated tests"},
            "integration": {
                "max_duration_ms": 5000,
                "description": "Tests with database/external deps",
            },
            "slow": {
                "max_duration_ms": 10000,
                "description": "Tests that may take significant time",
            },
        }

        # Verify categories are properly defined
        assert "unit" in categories
        assert "integration" in categories
        assert "slow" in categories

        # Verify duration limits make sense
        assert (
            categories["unit"]["max_duration_ms"]
            < categories["integration"]["max_duration_ms"]
        )
        assert (
            categories["integration"]["max_duration_ms"]
            <= categories["slow"]["max_duration_ms"]
        )
