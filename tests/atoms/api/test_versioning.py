"""Tests for API versioning utilities."""

import pytest
from fastapi import APIRouter, FastAPI

from pattern_stack.atoms.api.versioning import (
    APIVersion,
    VersionedAPIRouter,
    create_versioned_app,
    get_api_version_from_path,
)

pytestmark = pytest.mark.unit


class TestAPIVersion:
    """Test APIVersion class."""

    def test_api_version_constants(self):
        """Test API version constants."""
        assert APIVersion.V1 == "v1"
        assert APIVersion.CURRENT == "v1"
        assert APIVersion.SUPPORTED == ["v1"]

    def test_api_version_current_is_supported(self):
        """Test that current version is in supported versions."""
        assert APIVersion.CURRENT in APIVersion.SUPPORTED


class TestCreateVersionedApp:
    """Test create_versioned_app function."""

    def test_create_versioned_app_single_version(self):
        """Test creating versioned app with single version."""
        app = FastAPI()
        router = APIRouter()
        router.add_api_route("/users", lambda: {"users": []})

        routers = {"v1": [router]}
        create_versioned_app(app, routers)

        # Check that routes were added
        routes = [route.path for route in app.routes]
        assert "/api/v1/users" in routes

    def test_create_versioned_app_multiple_routers(self):
        """Test creating versioned app with multiple routers."""
        app = FastAPI()

        users_router = APIRouter(prefix="/users")
        users_router.add_api_route("/", lambda: {"users": []})

        players_router = APIRouter(prefix="/players")
        players_router.add_api_route("/", lambda: {"players": []})

        routers = {"v1": [users_router, players_router]}
        create_versioned_app(app, routers)

        # Check that all routes were added
        routes = [route.path for route in app.routes]
        assert "/api/v1/users/" in routes
        assert "/api/v1/players/" in routes

    def test_create_versioned_app_custom_prefix(self):
        """Test creating versioned app with custom prefix."""
        app = FastAPI()
        router = APIRouter()
        router.add_api_route("/test", lambda: {"test": True})

        routers = {"v1": [router]}
        create_versioned_app(app, routers, prefix="/custom-api")

        # Check that custom prefix was used
        routes = [route.path for route in app.routes]
        assert "/custom-api/v1/test" in routes

    def test_create_versioned_app_unsupported_version(self):
        """Test creating versioned app with unsupported version."""
        app = FastAPI()
        router = APIRouter()

        routers = {"v99": [router]}

        with pytest.raises(ValueError, match="Unsupported API version: v99"):
            create_versioned_app(app, routers)

    def test_create_versioned_app_empty_routers(self):
        """Test creating versioned app with empty routers list."""
        app = FastAPI()
        routers = {"v1": []}

        # Should not raise an error
        create_versioned_app(app, routers)

        # But no routes should be added
        routes = [route.path for route in app.routes if route.path.startswith("/api")]
        assert len(routes) == 0

    def test_create_versioned_app_multiple_versions_future(self):
        """Test creating versioned app with multiple versions (simulating future)."""
        # Temporarily add v2 to supported versions
        original_supported = APIVersion.SUPPORTED.copy()
        APIVersion.SUPPORTED.append("v2")

        try:
            app = FastAPI()

            v1_router = APIRouter()
            v1_router.add_api_route("/users", lambda: {"version": "v1"})

            v2_router = APIRouter()
            v2_router.add_api_route("/users", lambda: {"version": "v2"})

            routers = {"v1": [v1_router], "v2": [v2_router]}
            create_versioned_app(app, routers)

            # Check that both versions were added
            routes = [route.path for route in app.routes]
            assert "/api/v1/users" in routes
            assert "/api/v2/users" in routes
        finally:
            # Restore original supported versions
            APIVersion.SUPPORTED = original_supported


class TestGetAPIVersionFromPath:
    """Test get_api_version_from_path function."""

    def test_get_version_from_valid_path(self):
        """Test extracting version from valid API path."""
        assert get_api_version_from_path("/api/v1/users") == "v1"
        assert get_api_version_from_path("/api/v1/players/123") == "v1"
        assert get_api_version_from_path("/api/v1/") == "v1"

    def test_get_version_with_leading_trailing_slashes(self):
        """Test extracting version with various slash combinations."""
        assert get_api_version_from_path("api/v1/users") == "v1"
        assert get_api_version_from_path("/api/v1/users/") == "v1"
        assert get_api_version_from_path("//api/v1//users//") == "v1"

    def test_get_version_unsupported_version(self):
        """Test extracting unsupported version returns None."""
        assert get_api_version_from_path("/api/v99/users") is None
        assert get_api_version_from_path("/api/v2/users") is None

    def test_get_version_invalid_paths(self):
        """Test extracting version from invalid paths returns None."""
        assert get_api_version_from_path("/users") is None
        assert get_api_version_from_path("/v1/users") is None
        assert get_api_version_from_path("/api/users") is None
        assert get_api_version_from_path("/api/") is None
        assert get_api_version_from_path("/") is None
        assert get_api_version_from_path("") is None

    def test_get_version_non_api_paths(self):
        """Test extracting version from non-API paths returns None."""
        assert get_api_version_from_path("/docs") is None
        assert get_api_version_from_path("/health") is None
        assert get_api_version_from_path("/static/file.js") is None

    def test_get_version_future_versions(self):
        """Test extracting future versions when supported."""
        # Temporarily add v2 to supported versions
        original_supported = APIVersion.SUPPORTED.copy()
        APIVersion.SUPPORTED.append("v2")

        try:
            assert get_api_version_from_path("/api/v2/users") == "v2"
        finally:
            APIVersion.SUPPORTED = original_supported


class TestVersionedAPIRouter:
    """Test VersionedAPIRouter class."""

    def test_versioned_router_default_version(self):
        """Test creating versioned router with default version."""
        router = VersionedAPIRouter()
        assert router.version == APIVersion.CURRENT

    def test_versioned_router_specific_version(self):
        """Test creating versioned router with specific version."""
        router = VersionedAPIRouter(version="v1")
        assert router.version == "v1"

    def test_versioned_router_unsupported_version(self):
        """Test creating versioned router with unsupported version."""
        with pytest.raises(ValueError, match="Unsupported API version: v99"):
            VersionedAPIRouter(version="v99")

    def test_versioned_router_with_prefix(self):
        """Test creating versioned router with prefix."""
        router = VersionedAPIRouter(prefix="/users")
        assert router.prefix == "/users"
        assert router.version == APIVersion.CURRENT

    def test_versioned_router_with_tags(self):
        """Test creating versioned router with tags."""
        router = VersionedAPIRouter(tags=["users", "v1"])
        assert "users" in router.tags
        assert "v1" in router.tags

    def test_versioned_router_add_routes(self):
        """Test adding routes to versioned router."""
        router = VersionedAPIRouter()

        @router.get("/test")
        def test_endpoint():
            return {"test": True}

        # Check that route was added
        assert len(router.routes) == 1
        assert router.routes[0].path == "/test"

    def test_versioned_router_inheritance(self):
        """Test that VersionedAPIRouter inherits from APIRouter."""
        router = VersionedAPIRouter()
        assert isinstance(router, APIRouter)

    def test_versioned_router_all_kwargs_passed(self):
        """Test that all kwargs are passed to parent APIRouter."""
        router = VersionedAPIRouter(
            prefix="/test",
            tags=["test"],
            dependencies=[],
            default_response_class=None,
            deprecated=True,
        )

        assert router.prefix == "/test"
        assert router.tags == ["test"]
        assert router.deprecated is True
