"""Tests for OpenAPI sync and RBAC extensions.

Tests that x-sync, x-rbac, x-sync-exclude, and x-owner-only extensions
are correctly generated in the OpenAPI schema.
"""

from decimal import Decimal
from typing import ClassVar

import pytest
from fastapi import FastAPI

from pattern_stack.atoms.app.factory import create_app
from pattern_stack.atoms.app.openapi import (
    _get_model_for_path,
    _get_model_for_schema,
    get_sync_openapi_schema,
)
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


@pytest.fixture(scope="module")
def test_pattern_with_sync() -> type[BasePattern]:
    """Create a test pattern with sync configuration."""

    class TestContact(BasePattern):
        __tablename__ = "test_contacts_openapi_sync"
        __table_args__ = {"extend_existing": True}  # noqa: RUF012

        class Pattern:
            entity = "contact"
            local_first = True

        first_name = Field(str, required=True)
        email = Field(str, unique=True)
        local_notes = Field(str, sync_exclude=True)

    return TestContact


@pytest.fixture(scope="module")
def test_pattern_with_rbac() -> type[BasePattern]:
    """Create a test pattern with RBAC configuration."""

    class TestAccount(BasePattern):
        __tablename__ = "test_accounts_openapi_rbac"
        __table_args__ = {"extend_existing": True}  # noqa: RUF012

        class Pattern:
            entity = "account"
            local_first = False
            field_groups: ClassVar[dict[str, list[str]]] = {
                "basic": ["name", "description"],
                "financial": ["credit_limit", "balance"],
            }
            role_permissions: ClassVar[dict[str, list[str]]] = {
                "viewer": [],
                "editor": ["basic"],
                "owner": ["basic", "financial"],
            }

        name = Field(str, required=True)
        description = Field(str)
        credit_limit = Field(Decimal, owner_only=True)
        balance = Field(Decimal, owner_only=True)

    return TestAccount


class TestGetModelHelpers:
    """Test model lookup helper functions."""

    def test_get_model_for_path_finds_registered_pattern(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """_get_model_for_path should find registered patterns by entity name."""
        # Pattern is registered in BasePattern._registry during class creation
        model = _get_model_for_path("/api/contacts")
        assert model == test_pattern_with_sync

    def test_get_model_for_path_handles_path_params(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """_get_model_for_path should work with path parameters."""
        model = _get_model_for_path("/api/contacts/{id}")
        assert model == test_pattern_with_sync

    def test_get_model_for_path_returns_none_for_unknown(self) -> None:
        """_get_model_for_path should return None for unknown paths."""
        model = _get_model_for_path("/api/unknown_resource")
        assert model is None

    def test_get_model_for_schema_finds_by_name(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """_get_model_for_schema should find patterns by class name."""
        model = _get_model_for_schema("TestContact")
        assert model == test_pattern_with_sync

    def test_get_model_for_schema_case_insensitive(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """_get_model_for_schema should be case-insensitive."""
        model = _get_model_for_schema("testcontact")
        assert model == test_pattern_with_sync

    def test_get_model_for_schema_returns_none_for_unknown(self) -> None:
        """_get_model_for_schema should return None for unknown schemas."""
        model = _get_model_for_schema("UnknownModel")
        assert model is None


class TestOpenAPISchemaGeneration:
    """Test OpenAPI schema generation with extensions."""

    def test_openapi_schema_cached(self) -> None:
        """OpenAPI schema should be cached after first generation."""
        app = FastAPI()
        schema1 = get_sync_openapi_schema(app)
        schema2 = get_sync_openapi_schema(app)
        assert schema1 is schema2

    def test_openapi_includes_base_fields(self) -> None:
        """Generated schema should include standard OpenAPI fields."""
        app = FastAPI(title="Test API", version="1.0.0", description="Test")
        schema = get_sync_openapi_schema(app)

        assert schema["openapi"].startswith("3.")
        assert schema["info"]["title"] == "Test API"
        assert schema["info"]["version"] == "1.0.0"
        assert "paths" in schema
        # components may not exist if there are no routes/schemas


class TestPathLevelExtensions:
    """Test x-sync and x-rbac extensions on path items."""

    def test_x_sync_mode_extension_added_for_local_first_true(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """Path should have x-sync-mode: local_first (backward compat)."""
        # Manually inject path for testing (normally done by router registration)
        from pattern_stack.atoms.app.openapi import _inject_path_extensions

        schema = {"paths": {"/api/contacts": {}}}
        _inject_path_extensions(schema)

        path_item = schema["paths"]["/api/contacts"]
        assert "x-sync-mode" in path_item
        # local_first=True maps to "local_first"
        assert path_item["x-sync-mode"] == "local_first"

    def test_x_sync_mode_extension_added_for_local_first_false(
        self, test_pattern_with_rbac: type[BasePattern]
    ) -> None:
        """Path should have x-sync-mode: api (default)."""
        from pattern_stack.atoms.app.openapi import _inject_path_extensions

        schema = {"paths": {"/api/accounts": {}}}
        _inject_path_extensions(schema)

        path_item = schema["paths"]["/api/accounts"]
        assert "x-sync-mode" in path_item
        # local_first=False maps to "api"
        assert path_item["x-sync-mode"] == "api"

    def test_x_sync_mode_extension_with_explicit_sync_mode(self) -> None:
        """Path should have x-sync-mode with explicit sync_mode value."""

        class TestOfflineEntity(BasePattern):
            __tablename__ = "test_offline_entity"
            __table_args__ = {"extend_existing": True}  # noqa: RUF012

            class Pattern:
                entity = "offline_entity"
                sync_mode = "offline"

            name = Field(str, required=True)

        from pattern_stack.atoms.app.openapi import _inject_path_extensions

        schema = {"paths": {"/api/offline_entitys": {}}}
        _inject_path_extensions(schema)

        path_item = schema["paths"]["/api/offline_entitys"]
        assert "x-sync-mode" in path_item
        assert path_item["x-sync-mode"] == "offline"

    def test_x_rbac_extension_added_when_configured(
        self, test_pattern_with_rbac: type[BasePattern]
    ) -> None:
        """Path should have x-rbac when field_groups/role_permissions configured."""
        from pattern_stack.atoms.app.openapi import _inject_path_extensions

        schema = {"paths": {"/api/accounts": {}}}
        _inject_path_extensions(schema)

        path_item = schema["paths"]["/api/accounts"]
        assert "x-rbac" in path_item
        assert "field_groups" in path_item["x-rbac"]
        assert "role_permissions" in path_item["x-rbac"]

        # Verify field_groups structure
        field_groups = path_item["x-rbac"]["field_groups"]
        assert "basic" in field_groups
        assert "financial" in field_groups
        assert "name" in field_groups["basic"]

        # Verify role_permissions structure
        role_perms = path_item["x-rbac"]["role_permissions"]
        assert role_perms["viewer"] == []
        assert "basic" in role_perms["editor"]
        assert "basic" in role_perms["owner"]
        assert "financial" in role_perms["owner"]

    def test_no_x_rbac_when_not_configured(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """Path should not have x-rbac when not configured."""
        from pattern_stack.atoms.app.openapi import _inject_path_extensions

        schema = {"paths": {"/api/contacts": {}}}
        _inject_path_extensions(schema)

        path_item = schema["paths"]["/api/contacts"]
        assert "x-rbac" not in path_item


class TestSchemaLevelExtensions:
    """Test x-sync-exclude and x-owner-only extensions on schema properties."""

    def test_x_sync_exclude_added_to_property(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """Property with sync_exclude should have x-sync-exclude: true."""
        from pattern_stack.atoms.app.openapi import _inject_schema_extensions

        schema = {
            "components": {
                "schemas": {
                    "TestContact": {
                        "properties": {
                            "first_name": {"type": "string"},
                            "email": {"type": "string"},
                            "local_notes": {"type": "string"},
                        }
                    }
                }
            }
        }

        _inject_schema_extensions(schema)

        properties = schema["components"]["schemas"]["TestContact"]["properties"]
        assert properties["local_notes"]["x-sync-exclude"] is True
        assert "x-sync-exclude" not in properties["first_name"]
        assert "x-sync-exclude" not in properties["email"]

    def test_x_owner_only_added_to_property(
        self, test_pattern_with_rbac: type[BasePattern]
    ) -> None:
        """Property with owner_only should have x-owner-only: true."""
        from pattern_stack.atoms.app.openapi import _inject_schema_extensions

        schema = {
            "components": {
                "schemas": {
                    "TestAccount": {
                        "properties": {
                            "name": {"type": "string"},
                            "credit_limit": {"type": "number"},
                            "balance": {"type": "number"},
                        }
                    }
                }
            }
        }

        _inject_schema_extensions(schema)

        properties = schema["components"]["schemas"]["TestAccount"]["properties"]
        assert properties["credit_limit"]["x-owner-only"] is True
        assert properties["balance"]["x-owner-only"] is True
        assert "x-owner-only" not in properties["name"]

    def test_both_extensions_on_same_property(self) -> None:
        """Property can have both x-sync-exclude and x-owner-only."""

        class Combined(BasePattern):
            __tablename__ = "test_combined_extensions"

            class Pattern:
                entity = "combined"

            secret = Field(str, sync_exclude=True, owner_only=True)

        from pattern_stack.atoms.app.openapi import _inject_schema_extensions

        schema = {
            "components": {
                "schemas": {
                    "Combined": {
                        "properties": {
                            "secret": {"type": "string"},
                        }
                    }
                }
            }
        }

        _inject_schema_extensions(schema)

        secret_prop = schema["components"]["schemas"]["Combined"]["properties"][
            "secret"
        ]
        assert secret_prop["x-sync-exclude"] is True
        assert secret_prop["x-owner-only"] is True


class TestIntegrationWithAppFactory:
    """Test that OpenAPI extensions work with create_app()."""

    def test_create_app_uses_custom_openapi(self) -> None:
        """create_app should set up custom OpenAPI generation."""
        app = create_app()

        # Trigger OpenAPI generation
        schema = app.openapi()

        # Verify it's our custom schema generator
        assert schema is not None
        assert "openapi" in schema
        assert "paths" in schema

    def test_full_integration_with_registered_pattern(
        self, test_pattern_with_sync: type[BasePattern]
    ) -> None:
        """Full integration: Pattern -> OpenAPI with extensions."""
        _app = create_app()

        # In a real app, routers would be registered here
        # For testing, we'll manually verify the pattern is in registry
        assert test_pattern_with_sync.__name__ in BasePattern._registry

        # The pattern's config should be accessible
        assert test_pattern_with_sync.Pattern.local_first is True
