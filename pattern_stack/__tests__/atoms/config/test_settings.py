"""Tests for core settings configuration."""

import os
import tempfile
from pathlib import Path
from typing import ClassVar
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.config.settings import Settings, get_settings


class TestSettings:
    """Test core settings configuration."""

    def test_default_values(self):
        """Test that default values are set correctly."""
        settings = Settings()

        assert settings.APP_NAME == "Pattern Stack Application"
        assert settings.APP_VERSION == "1.0.0"
        assert settings.ENVIRONMENT == "development"
        assert settings.DEBUG is False
        assert settings.LOG_LEVEL == "INFO"

        # API defaults
        assert settings.API_V1_PREFIX == "/api/v1"
        assert settings.API_HOST == "0.0.0.0"
        assert settings.API_PORT == 8000
        assert settings.API_WORKERS == 1

        # Database defaults
        assert settings.DATABASE_URL.startswith("postgresql+asyncpg://")
        assert settings.DATABASE_ECHO is False
        assert settings.DATABASE_POOL_SIZE == 10

        # Test database defaults
        assert settings.TEST_DATABASE_URL == "sqlite+aiosqlite:///:memory:"
        assert settings.SYNC_TEST_DATABASE_URL == "sqlite:///:memory:"

        # JWT defaults
        assert settings.JWT_ALGORITHM == "HS256"
        assert settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES == 30
        assert settings.JWT_REFRESH_TOKEN_EXPIRE_MINUTES == 60 * 24 * 7

        # Password defaults
        assert settings.PASSWORD_MIN_LENGTH == 8
        assert settings.PASSWORD_REQUIRE_UPPERCASE is True
        assert settings.PASSWORD_BCRYPT_ROUNDS == 12

    def test_environment_variable_overrides(self):
        """Test that environment variables override defaults."""
        with patch.dict(
            os.environ,
            {
                "APP_NAME": "Test App",
                "ENVIRONMENT": "testing",
                "DEBUG": "true",
                "API_PORT": "9000",
                "DATABASE_ECHO": "true",
                "JWT_ACCESS_TOKEN_EXPIRE_MINUTES": "60",
            },
        ):
            settings = Settings()

            assert settings.APP_NAME == "Test App"
            assert settings.ENVIRONMENT == "testing"
            assert settings.DEBUG is True
            assert settings.API_PORT == 9000
            assert settings.DATABASE_ECHO is True
            assert settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES == 60

    def test_log_level_validation(self):
        """Test log level validation."""
        # Valid log levels
        for level in ["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG", "NOTSET"]:
            with patch.dict(os.environ, {"LOG_LEVEL": level}):
                settings = Settings()
                assert level == settings.LOG_LEVEL

        # Case insensitive
        with patch.dict(os.environ, {"LOG_LEVEL": "debug"}):
            settings = Settings()
            assert settings.LOG_LEVEL == "DEBUG"

        # Invalid log level
        with (
            patch.dict(os.environ, {"LOG_LEVEL": "INVALID"}),
            pytest.raises(ValidationError, match="LOG_LEVEL must be one of"),
        ):
            Settings()

    def test_database_url_validation(self):
        """Test database URL validation."""
        # Valid URLs
        valid_urls = [
            "postgresql://user:pass@localhost/db",
            "postgresql+asyncpg://user:pass@localhost/db",
            "sqlite:///path/to/db.sqlite",
            "sqlite+aiosqlite:///path/to/db.sqlite",
            "mysql://user:pass@localhost/db",
        ]

        for url in valid_urls:
            with patch.dict(os.environ, {"DATABASE_URL": url}):
                settings = Settings()
                assert url == settings.DATABASE_URL

        # Invalid URLs
        invalid_urls = [
            "",
            "invalid://user:pass@localhost/db",
            "http://example.com",
        ]

        for url in invalid_urls:
            with (
                patch.dict(os.environ, {"DATABASE_URL": url}),
                pytest.raises(ValidationError),
            ):
                Settings()

    def test_cors_origins_parsing(self):
        """Test CORS origins parsing from string."""
        # String input
        with patch.dict(
            os.environ,
            {"CORS_ALLOW_ORIGINS": "http://localhost:3000,http://localhost:3001"},
        ):
            settings = Settings()
            assert settings.get_cors_allow_origins() == [
                "http://localhost:3000",
                "http://localhost:3001",
            ]

        # String with spaces
        with patch.dict(
            os.environ,
            {"CORS_ALLOW_ORIGINS": "http://localhost:3000, http://localhost:3001 "},
        ):
            settings = Settings()
            assert settings.get_cors_allow_origins() == [
                "http://localhost:3000",
                "http://localhost:3001",
            ]

    def test_bcrypt_rounds_validation(self):
        """Test BCrypt rounds validation."""
        # Valid rounds
        for rounds in [4, 10, 12, 15, 20]:
            with patch.dict(os.environ, {"PASSWORD_BCRYPT_ROUNDS": str(rounds)}):
                settings = Settings()
                assert rounds == settings.PASSWORD_BCRYPT_ROUNDS

        # Invalid rounds
        for rounds in [3, 21, 0, 100]:
            with (
                patch.dict(os.environ, {"PASSWORD_BCRYPT_ROUNDS": str(rounds)}),
                pytest.raises(ValidationError, match="must be between 4 and 20"),
            ):
                Settings()

    def test_get_database_url_method(self):
        """Test get_database_url method behavior."""
        settings = Settings()

        # Default behavior
        assert settings.get_database_url(async_db=True) == settings.DATABASE_URL
        assert settings.get_database_url(async_db=False) == settings.DATABASE_URL

        # Testing environment
        with patch.dict(os.environ, {"ENVIRONMENT": "testing"}):
            test_settings = Settings()
            assert (
                test_settings.get_database_url(async_db=True)
                == test_settings.TEST_DATABASE_URL
            )
            assert (
                test_settings.get_database_url(async_db=False)
                == test_settings.SYNC_TEST_DATABASE_URL
            )

    def test_environment_check_methods(self):
        """Test environment checking methods."""
        # Development
        with patch.dict(os.environ, {"ENVIRONMENT": "development"}):
            settings = Settings()
            assert settings.is_development() is True
            assert settings.is_testing() is False
            assert settings.is_production() is False

        # Testing
        with patch.dict(os.environ, {"ENVIRONMENT": "testing"}):
            settings = Settings()
            assert settings.is_development() is False
            assert settings.is_testing() is True
            assert settings.is_production() is False

        # Production
        with patch.dict(os.environ, {"ENVIRONMENT": "production"}):
            settings = Settings()
            assert settings.is_development() is False
            assert settings.is_testing() is False
            assert settings.is_production() is True

    def test_get_log_config_method(self):
        """Test get_log_config method."""
        settings = Settings()
        log_config = settings.get_log_config()

        assert log_config["version"] == 1
        assert log_config["disable_existing_loggers"] is False
        assert "formatters" in log_config
        assert "handlers" in log_config
        assert "root" in log_config

        # Test debug mode formatting
        with patch.dict(os.environ, {"DEBUG": "true"}):
            debug_settings = Settings()
            debug_log_config = debug_settings.get_log_config()
            assert debug_log_config["handlers"]["console"]["formatter"] == "detailed"

    def test_secret_key_generation(self):
        """Test that secret keys are generated if not provided."""
        settings = Settings()

        # Should have generated values
        assert len(settings.SECRET_KEY) > 20
        assert len(settings.JWT_SECRET_KEY) > 20

        # Should be different
        assert settings.SECRET_KEY != settings.JWT_SECRET_KEY

    def test_path_fields(self):
        """Test Path field handling."""
        settings = Settings()

        assert isinstance(settings.STORAGE_LOCAL_PATH, Path)
        assert isinstance(settings.TESTING_FIXTURES_PATH, Path)

        # Test with custom paths
        with patch.dict(
            os.environ,
            {
                "STORAGE_LOCAL_PATH": "/custom/storage",
                "TESTING_FIXTURES_PATH": "/custom/fixtures",
            },
        ):
            custom_settings = Settings()
            assert Path("/custom/storage") == custom_settings.STORAGE_LOCAL_PATH
            assert Path("/custom/fixtures") == custom_settings.TESTING_FIXTURES_PATH

    def test_optional_fields(self):
        """Test optional configuration fields."""
        settings = Settings()

        # Should be None by default
        assert settings.REDIS_URL is None
        assert settings.AWS_ACCESS_KEY_ID is None
        assert settings.SENTRY_DSN is None
        assert settings.CELERY_BROKER_URL is None

        # Should be set when provided
        with patch.dict(
            os.environ,
            {
                "REDIS_URL": "redis://localhost:6379/0",
                "AWS_ACCESS_KEY_ID": "test_key",
                "SENTRY_DSN": "https://test@sentry.io/123",
            },
        ):
            env_settings = Settings()
            assert env_settings.REDIS_URL == "redis://localhost:6379/0"
            assert env_settings.AWS_ACCESS_KEY_ID == "test_key"
            assert env_settings.SENTRY_DSN == "https://test@sentry.io/123"

    def test_config_class_settings(self):
        """Test pydantic Config class settings."""
        settings = Settings()

        # In Pydantic v2, model config is accessed via model_config
        config = settings.model_config
        assert config.get("env_file") == ".env"
        assert config.get("env_file_encoding") == "utf-8"
        assert config.get("case_sensitive") is True
        assert config.get("validate_assignment") is True

    def test_get_settings_caching(self):
        """Test that get_settings returns cached instance."""
        settings1 = get_settings()
        settings2 = get_settings()

        # Should be the same instance due to lru_cache
        assert settings1 is settings2

    def test_with_env_file(self):
        """Test loading from .env file."""
        # Create temporary .env file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".env", delete=False) as f:
            f.write("APP_NAME=Test From File\n")
            f.write("API_PORT=5000\n")
            f.write("DEBUG=true\n")
            env_file = f.name

        try:
            # Test with custom env file
            class TestSettings(Settings):
                model_config: ClassVar = {
                    "env_file": env_file,
                    "env_file_encoding": "utf-8",
                    "case_sensitive": True,
                    "validate_assignment": True,
                }

            settings = TestSettings()
            assert settings.APP_NAME == "Test From File"
            assert settings.API_PORT == 5000
            assert settings.DEBUG is True
        finally:
            # Cleanup
            os.unlink(env_file)
