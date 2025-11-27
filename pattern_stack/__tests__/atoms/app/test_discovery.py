"""Tests for model discovery utilities."""

from __future__ import annotations

from typing import ClassVar

import pytest


@pytest.mark.unit
class TestDiscoverExtensibleModels:
    """Test discover_extensible_models function."""

    def test_handles_base_without_registry(self) -> None:
        """Test that missing registry is handled gracefully."""
        from pattern_stack.atoms.app.discovery import discover_extensible_models

        class NoRegistryBase:
            """Fake base without registry."""

        models = discover_extensible_models(NoRegistryBase)  # type: ignore[arg-type]
        assert models == []


@pytest.mark.unit
class TestCreateFieldRoutersForModels:
    """Test create_field_routers_for_models function."""

    def test_creates_routers_for_models(self) -> None:
        """Test that routers are created for each model."""
        from pattern_stack.atoms.app.discovery import create_field_routers_for_models

        # Create a mock model class with required attributes
        class MockModel:
            class Pattern:
                entity = "mock_entity"

            __tablename__: ClassVar[str] = "mock_table"

        routers = create_field_routers_for_models(
            [MockModel],
            api_prefix="/api/v1",
        )

        assert len(routers) == 1
        # Check router has correct prefix
        assert routers[0].prefix == "/api/v1/mock_table/fields"

    def test_creates_multiple_routers(self) -> None:
        """Test that multiple routers are created for multiple models."""
        from pattern_stack.atoms.app.discovery import create_field_routers_for_models

        # Create mock model classes
        class MockModel1:
            class Pattern:
                entity = "entity_one"

            __tablename__: ClassVar[str] = "table_one"

        class MockModel2:
            class Pattern:
                entity = "entity_two"

            __tablename__: ClassVar[str] = "table_two"

        routers = create_field_routers_for_models(
            [MockModel1, MockModel2],
            api_prefix="/api/v2",
        )

        assert len(routers) == 2
        prefixes = {r.prefix for r in routers}
        assert "/api/v2/table_one/fields" in prefixes
        assert "/api/v2/table_two/fields" in prefixes

    def test_empty_models_list(self) -> None:
        """Test that empty list returns empty routers."""
        from pattern_stack.atoms.app.discovery import create_field_routers_for_models

        routers = create_field_routers_for_models([])
        assert routers == []

    def test_router_has_tags(self) -> None:
        """Test that routers have appropriate tags."""
        from pattern_stack.atoms.app.discovery import create_field_routers_for_models

        class MockModel:
            class Pattern:
                entity = "my_entity"

            __tablename__: ClassVar[str] = "my_table"

        routers = create_field_routers_for_models(
            [MockModel],
            api_prefix="/api",
        )

        assert len(routers) == 1
        # Tags should be set (based on entity name)
        assert routers[0].tags is not None


@pytest.mark.unit
class TestCreateFieldRouterWithModelClass:
    """Test create_field_router with model_class parameter."""

    def test_router_accepts_model_class_parameter(self) -> None:
        """Test that router accepts model_class parameter."""
        from pattern_stack.atoms.api.routers.fields import create_field_router

        class MockModel:
            pass

        router = create_field_router(
            "test_entity",
            prefix="/fields",
            model_class=MockModel,
        )
        assert router is not None
        assert router.prefix == "/fields"

    def test_router_works_without_model_class(self) -> None:
        """Test backward compatibility - router works without model_class."""
        from pattern_stack.atoms.api.routers.fields import create_field_router

        router = create_field_router("account", prefix="/fields")
        assert router is not None
        assert router.prefix == "/fields"

    def test_router_has_metadata_endpoint(self) -> None:
        """Test that router has /metadata endpoint."""
        from pattern_stack.atoms.api.routers.fields import create_field_router

        class MockModel:
            pass

        router = create_field_router(
            "test_entity",
            prefix="/fields",
            model_class=MockModel,
        )

        # Check for metadata route
        routes = [route.path for route in router.routes]
        assert "/metadata" in routes or "/fields/metadata" in routes
