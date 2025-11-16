"""Tests for storage configuration."""

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.storage.config import StorageSettings, get_storage_settings


class TestStorageSettings:
    """Test StorageSettings configuration."""

    def test_default_values(self):
        """Test default configuration values."""
        settings = StorageSettings(
            STORAGE_ACCESS_KEY="test-key", STORAGE_SECRET_KEY="test-secret"
        )

        assert settings.STORAGE_BACKEND == "s3"
        assert settings.STORAGE_ENDPOINT is None
        assert settings.STORAGE_REGION == "us-east-1"
        assert settings.STORAGE_USE_SSL is True
        assert settings.STORAGE_BUCKET_MAPPINGS == {
            "attachments": "uploads",
            "templates": "sales-patterns",
            "exports": "sales-patterns",
            "system": "sales-patterns",
            "test": "test-data",
        }

    def test_custom_values(self):
        """Test custom configuration values."""
        settings = StorageSettings(
            STORAGE_BACKEND="local",
            STORAGE_ENDPOINT="http://localhost:9000",
            STORAGE_ACCESS_KEY="minioadmin",
            STORAGE_SECRET_KEY="minioadmin",
            STORAGE_REGION="us-west-2",
            STORAGE_USE_SSL=False,
            STORAGE_BUCKET_MAPPINGS={"uploads": "my-uploads"},
        )

        assert settings.STORAGE_BACKEND == "local"
        assert settings.STORAGE_ENDPOINT == "http://localhost:9000"
        assert settings.STORAGE_ACCESS_KEY == "minioadmin"
        assert settings.STORAGE_SECRET_KEY == "minioadmin"
        assert settings.STORAGE_REGION == "us-west-2"
        assert settings.STORAGE_USE_SSL is False
        assert settings.STORAGE_BUCKET_MAPPINGS == {"uploads": "my-uploads"}

    def test_invalid_backend(self):
        """Test invalid backend raises validation error."""
        with pytest.raises(ValidationError, match="Input should be"):
            StorageSettings(
                STORAGE_BACKEND="gcs",
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
            )

    def test_empty_region(self):
        """Test empty region raises validation error."""
        with pytest.raises(ValidationError, match="STORAGE_REGION cannot be empty"):
            StorageSettings(
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
                STORAGE_REGION="",
            )

    def test_empty_bucket_mappings(self):
        """Test empty bucket mappings raises validation error."""
        with pytest.raises(
            ValidationError, match="STORAGE_BUCKET_MAPPINGS cannot be empty"
        ):
            StorageSettings(
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
                STORAGE_BUCKET_MAPPINGS={},
            )

    def test_invalid_bucket_mapping(self):
        """Test invalid bucket mapping raises validation error."""
        with pytest.raises(ValidationError, match="Invalid mapping"):
            StorageSettings(
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
                STORAGE_BUCKET_MAPPINGS={"": "bucket"},
            )

    def test_get_bucket_for_category(self):
        """Test getting bucket for a category."""
        settings = StorageSettings(
            STORAGE_ACCESS_KEY="key", STORAGE_SECRET_KEY="secret"
        )

        assert settings.get_bucket_for_category("attachments") == "uploads"
        assert settings.get_bucket_for_category("templates") == "sales-patterns"

    def test_get_bucket_for_invalid_category(self):
        """Test getting bucket for invalid category raises error."""
        settings = StorageSettings(
            STORAGE_ACCESS_KEY="key", STORAGE_SECRET_KEY="secret"
        )

        with pytest.raises(ValueError, match="No bucket mapping for category"):
            settings.get_bucket_for_category("invalid")

    def test_get_storage_settings_cached(self):
        """Test that get_storage_settings returns cached instance."""
        # Note: This test may interfere with other tests due to lru_cache
        # In production, you'd want to clear the cache or use a test-specific getter
        settings1 = get_storage_settings()
        settings2 = get_storage_settings()

        assert settings1 is settings2


class TestStorageSettingsEnvironment:
    """Test StorageSettings with environment variables."""

    def test_loads_from_env(self, monkeypatch):
        """Test loading settings from environment variables."""
        monkeypatch.setenv("STORAGE_BACKEND", "local")
        monkeypatch.setenv("STORAGE_ENDPOINT", "http://localhost:9000")
        monkeypatch.setenv("STORAGE_ACCESS_KEY", "test-key")
        monkeypatch.setenv("STORAGE_SECRET_KEY", "test-secret")
        monkeypatch.setenv("STORAGE_REGION", "eu-west-1")

        # Clear lru_cache
        get_storage_settings.cache_clear()

        settings = StorageSettings()

        assert settings.STORAGE_BACKEND == "local"
        assert settings.STORAGE_ENDPOINT == "http://localhost:9000"
        assert settings.STORAGE_ACCESS_KEY == "test-key"
        assert settings.STORAGE_SECRET_KEY == "test-secret"
        assert settings.STORAGE_REGION == "eu-west-1"
