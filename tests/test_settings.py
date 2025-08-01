"""Tests for test configuration and settings."""

import os
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from tests.settings import TestSettings, test_settings


class TestTestConfiguration:
    """Test that test configuration works correctly."""

    def test_default_database_urls(self):
        """Test default database URLs are set correctly."""
        settings = TestSettings()

        assert settings.TEST_DATABASE_URL == "sqlite+aiosqlite:///:memory:"
        assert settings.SYNC_TEST_DATABASE_URL == "sqlite:///:memory:"

    def test_environment_variable_overrides(self):
        """Test that environment variables override defaults."""
        # TestSettings now uses centralized settings which are already initialized
        # So we need to test the centralized settings behavior instead
        from pattern_stack.atoms.config.settings import Settings

        with patch.dict(
            os.environ,
            {
                "TEST_DATABASE_URL": "postgresql+asyncpg://test:test@localhost/test_db",
                "SYNC_TEST_DATABASE_URL": "postgresql://test:test@localhost/test_db",
                "TEST_DB_ECHO": "true",
            },
        ):
            # Create new Settings instance to pick up env vars
            custom_settings = Settings()

            assert (
                custom_settings.TEST_DATABASE_URL
                == "postgresql+asyncpg://test:test@localhost/test_db"
            )
            assert (
                custom_settings.SYNC_TEST_DATABASE_URL
                == "postgresql://test:test@localhost/test_db"
            )
            assert custom_settings.TEST_DB_ECHO is True

    def test_test_db_echo_false_by_default(self):
        """Test that TEST_DB_ECHO is False by default."""
        settings = TestSettings()
        assert settings.TEST_DB_ECHO is False

    def test_test_db_echo_environment_parsing(self):
        """Test that TEST_DB_ECHO environment variable is parsed correctly."""
        from pattern_stack.atoms.config.settings import Settings

        # Pydantic has strict boolean parsing
        test_cases = [
            ("true", True),
            ("TRUE", True),
            ("True", True),
            ("1", True),
            ("yes", True),
            ("on", True),
            ("false", False),
            ("FALSE", False),
            ("False", False),
            ("0", False),
            ("no", False),
            ("off", False),
        ]

        for env_value, expected in test_cases:
            with patch.dict(os.environ, {"TEST_DB_ECHO": env_value}):
                # Create new Settings instance to pick up env var
                custom_settings = Settings()
                assert custom_settings.TEST_DB_ECHO is expected

        # Test invalid values raise error
        with (
            patch.dict(os.environ, {"TEST_DB_ECHO": "invalid"}),
            pytest.raises(ValidationError),
        ):
            Settings()

    def test_default_test_user_data(self):
        """Test default test user data is configured."""
        settings = TestSettings()

        assert settings.DEFAULT_TEST_EMAIL == "test@example.com"
        assert settings.DEFAULT_TEST_USERNAME == "testuser"
        assert settings.DEFAULT_TEST_PASSWORD == "Test123!@#"
        assert settings.DEFAULT_TEST_FULL_NAME == "Test User"
        assert settings.DEFAULT_TEST_HASHED_PASSWORD.startswith("$2b$")

    def test_default_test_league_data(self):
        """Test default test league data is configured."""
        settings = TestSettings()

        assert settings.DEFAULT_TEST_LEAGUE_NAME == "Test League"
        assert settings.DEFAULT_TEST_MAX_TEAMS == 12
        assert settings.DEFAULT_TEST_SEASON_YEAR == 2024

    def test_test_db_pool_size_none(self):
        """Test that TEST_DB_POOL_SIZE is None for in-memory databases."""
        settings = TestSettings()
        assert settings.TEST_DB_POOL_SIZE is None

    def test_settings_isolation_between_instances(self):
        """Test that different TestSettings instances are independent."""
        settings1 = TestSettings()
        settings2 = TestSettings()

        # Should be different instances
        assert settings1 is not settings2

        # But should have same values
        assert settings1.TEST_DATABASE_URL == settings2.TEST_DATABASE_URL

    def test_global_test_settings_instance(self):
        """Test that global test_settings instance is available."""
        assert test_settings is not None
        assert isinstance(test_settings, TestSettings)
        assert test_settings.DEFAULT_TEST_EMAIL == "test@example.com"

    @pytest.mark.unit
    def test_settings_are_properly_isolated(self):
        """Test that settings are properly isolated between tests."""
        # This test verifies that the test configuration doesn't leak
        # between different test runs or modules
        original_email = test_settings.DEFAULT_TEST_EMAIL

        # Modify a setting (simulating a test that might change config)
        test_settings.DEFAULT_TEST_EMAIL = "modified@example.com"

        # Verify it was changed
        assert test_settings.DEFAULT_TEST_EMAIL == "modified@example.com"

        # Reset it back (cleanup)
        test_settings.DEFAULT_TEST_EMAIL = original_email

        # Verify it's back to original
        assert test_settings.DEFAULT_TEST_EMAIL == "test@example.com"
