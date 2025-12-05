"""Tests for OpenAPI schema extensions.

This module tests the OpenAPI schema extension utilities for Pattern Stack,
particularly the x-sync extension for sync-patterns integration.
"""

import pytest

from pattern_stack.atoms.api.openapi import (
    add_sync_extensions_to_schema,
    customize_openapi_schema,
    get_sync_metadata,
)
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


@pytest.mark.unit
class TestGetSyncMetadata:
    """Tests for get_sync_metadata() function."""

    def test_get_sync_metadata_with_local_first(self) -> None:
        """Test extracting sync metadata from model with local_first=True."""

        class SyncTestContact(BasePattern):
            """Contact model with optimistic sync."""

            __tablename__ = "test_sync_api_contacts"

            class Pattern:
                """Pattern configuration."""

                entity = "sync_test_contact"
                local_first = True

            name = Field(str, required=True)

        metadata = get_sync_metadata(SyncTestContact)
        assert metadata is not None
        assert metadata["local_first"] is True
        assert metadata["sync_exclude"] is False

    def test_get_sync_metadata_with_sync_exclude(self) -> None:
        """Test extracting sync metadata from server-only model."""

        class ApiKey(BasePattern):
            """API Key model - server only."""

            __tablename__ = "test_api_keys"

            class Pattern:
                """Pattern configuration."""

                entity = "api_key"
                sync_exclude = True

            key = Field(str, required=True)

        metadata = get_sync_metadata(ApiKey)
        assert metadata is not None
        assert metadata["local_first"] is False
        assert metadata["sync_exclude"] is True

    def test_get_sync_metadata_with_both_flags(self) -> None:
        """Test extracting sync metadata with both flags set."""

        class TestModel(BasePattern):
            """Model with both sync flags."""

            __tablename__ = "test_both_flags"

            class Pattern:
                """Pattern configuration."""

                entity = "test_model"
                local_first = True
                sync_exclude = True

            name = Field(str, required=True)

        metadata = get_sync_metadata(TestModel)
        assert metadata is not None
        assert metadata["local_first"] is True
        assert metadata["sync_exclude"] is True

    def test_get_sync_metadata_with_defaults_returns_none(self) -> None:
        """Test that models with default sync config return None."""

        class DefaultModel(BasePattern):
            """Model with default sync configuration."""

            __tablename__ = "test_defaults"

            class Pattern:
                """Pattern configuration."""

                entity = "default_model"
                # No sync metadata - uses defaults (local_first=False, sync_exclude=False)

            name = Field(str, required=True)

        metadata = get_sync_metadata(DefaultModel)
        assert metadata is None  # Defaults don't generate metadata

    def test_get_sync_metadata_explicit_false_returns_none(self) -> None:
        """Test that explicit False values (defaults) return None."""

        class ExplicitDefaultsModel(BasePattern):
            """Model with explicit default values."""

            __tablename__ = "test_explicit_defaults"

            class Pattern:
                """Pattern configuration."""

                entity = "explicit_defaults_model"
                local_first = False
                sync_exclude = False

            name = Field(str, required=True)

        metadata = get_sync_metadata(ExplicitDefaultsModel)
        assert metadata is None  # All defaults, so None

    def test_get_sync_metadata_no_pattern_class(self) -> None:
        """Test that models without Pattern class return None."""

        class NoPatternModel:
            """Model without Pattern configuration."""


        metadata = get_sync_metadata(NoPatternModel)
        assert metadata is None


@pytest.mark.unit
class TestAddSyncExtensionsToSchema:
    """Tests for add_sync_extensions_to_schema() function."""

    def test_add_sync_extensions_returns_schema(self) -> None:
        """Test that function returns the schema (for chaining)."""
        from unittest.mock import MagicMock

        schema = {"paths": {"/test": {}}}
        app = MagicMock()

        result = add_sync_extensions_to_schema(schema, app)
        assert result is schema  # Should return same object

    def test_add_sync_extensions_preserves_existing_schema(self) -> None:
        """Test that function doesn't modify schema (placeholder implementation)."""
        from unittest.mock import MagicMock

        original_schema = {
            "paths": {
                "/contacts": {
                    "get": {"summary": "List contacts"},
                    "post": {"summary": "Create contact"},
                }
            },
            "components": {"schemas": {}},
        }

        app = MagicMock()

        result = add_sync_extensions_to_schema(original_schema, app)

        # Should preserve existing structure (placeholder doesn't modify)
        assert result["paths"]["/contacts"]["get"]["summary"] == "List contacts"
        assert "components" in result


@pytest.mark.unit
class TestCustomizeOpenApiSchema:
    """Tests for customize_openapi_schema() function."""

    def test_customize_openapi_schema_returns_dict(self) -> None:
        """Test that function returns OpenAPI schema dictionary."""
        from unittest.mock import MagicMock

        # Create a mock app with necessary attributes
        app = MagicMock()
        app.title = "Test API"
        app.version = "1.0.0"
        app.openapi_version = "3.1.0"
        app.description = "Test Description"
        app.routes = []
        app.servers = []
        app.openapi_schema = None

        result = customize_openapi_schema(app)

        assert isinstance(result, dict)
        assert "openapi" in result
        assert "info" in result
        assert "paths" in result

    def test_customize_openapi_schema_caches_result(self) -> None:
        """Test that function caches the schema in app.openapi_schema."""
        from unittest.mock import MagicMock

        app = MagicMock()
        app.title = "Test API"
        app.version = "1.0.0"
        app.openapi_version = "3.1.0"
        app.description = "Test Description"
        app.routes = []
        app.servers = []
        app.openapi_schema = None

        result1 = customize_openapi_schema(app)
        result2 = customize_openapi_schema(app)

        # Should return cached version on second call
        assert result1 is result2
        assert app.openapi_schema is result1

    def test_customize_openapi_schema_returns_cached_if_exists(self) -> None:
        """Test that function returns cached schema if it exists."""
        from unittest.mock import MagicMock

        app = MagicMock()
        cached_schema = {"cached": True}
        app.openapi_schema = cached_schema

        result = customize_openapi_schema(app)

        assert result is cached_schema
        assert result["cached"] is True


@pytest.mark.unit
class TestSyncMetadataIntegration:
    """Integration tests for sync metadata in OpenAPI schema."""

    def test_sync_metadata_workflow(self) -> None:
        """Test complete workflow of sync metadata extraction and schema generation."""

        # 1. Define a model with sync metadata
        class SyncableContact(BasePattern):
            """Contact model with sync configuration."""

            __tablename__ = "test_syncable_contacts"

            class Pattern:
                """Pattern configuration."""

                entity = "syncable_contact"
                local_first = True
                sync_exclude = False

            name = Field(str, required=True)
            email = Field(str, required=True)

        # 2. Extract metadata using get_sync_metadata
        metadata = get_sync_metadata(SyncableContact)
        assert metadata is not None
        assert metadata == {"local_first": True, "sync_exclude": False}

        # 3. Verify the metadata structure is correct for x-sync extension
        # This is what sync-patterns will consume from the OpenAPI spec
        x_sync_extension = {
            "x-sync": {
                "local_first": metadata["local_first"],
                "sync_exclude": metadata["sync_exclude"],
            }
        }

        assert x_sync_extension["x-sync"]["local_first"] is True
        assert x_sync_extension["x-sync"]["sync_exclude"] is False

    def test_multiple_models_with_different_sync_configs(self) -> None:
        """Test that different models can have different sync configurations."""

        class OptimisticModel(BasePattern):
            """Model with optimistic sync."""

            __tablename__ = "test_optimistic"

            class Pattern:
                """Pattern configuration."""

                entity = "optimistic"
                local_first = True

            name = Field(str, required=True)

        class ServerOnlyModel(BasePattern):
            """Model that never syncs."""

            __tablename__ = "test_server_only"

            class Pattern:
                """Pattern configuration."""

                entity = "server_only"
                sync_exclude = True

            secret = Field(str, required=True)

        class NoSyncModel(BasePattern):
            """Model without sync config."""

            __tablename__ = "test_no_sync"

            class Pattern:
                """Pattern configuration."""

                entity = "no_sync"

            name = Field(str, required=True)

        # Each model should have its own metadata
        optimistic_meta = get_sync_metadata(OptimisticModel)
        server_only_meta = get_sync_metadata(ServerOnlyModel)
        no_sync_meta = get_sync_metadata(NoSyncModel)

        assert optimistic_meta == {"local_first": True, "sync_exclude": False}
        assert server_only_meta == {"local_first": False, "sync_exclude": True}
        assert no_sync_meta is None  # No sync config
