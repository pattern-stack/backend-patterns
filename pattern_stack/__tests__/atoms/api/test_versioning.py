"""Tests for API versioning utilities."""

from typing import Any
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException

from pattern_stack.atoms.api.versioning import (
    APIVersion,
    DefaultVersionProvider,
    HeaderVersionProvider,
    QueryVersionProvider,
    URLVersionProvider,
    VersionCompatibility,
    VersionedRoute,
    VersionManager,
    create_versioned_router,
    deprecated_version_warning,
    get_api_version,
    version_middleware,
)


class TestAPIVersion:
    """Test API version model."""

    def test_api_version_creation(self) -> None:
        """Test API version creation."""
        version = APIVersion(major=1, minor=2, patch=3)

        assert version.major == 1
        assert version.minor == 2
        assert version.patch == 3

    def test_api_version_string_representation(self) -> None:
        """Test API version string representation."""
        version = APIVersion(major=2, minor=1, patch=0)

        assert str(version) == "2.1.0"
        assert version.version_string == "2.1.0"

    def test_api_version_from_string(self) -> None:
        """Test API version creation from string."""
        version = APIVersion.from_string("1.2.3")

        assert version.major == 1
        assert version.minor == 2
        assert version.patch == 3

    def test_api_version_from_string_invalid(self) -> None:
        """Test API version creation from invalid string."""
        with pytest.raises(ValueError, match="Invalid version format"):
            APIVersion.from_string("invalid")

    def test_api_version_comparison(self) -> None:
        """Test API version comparison operations."""
        v1_0_0 = APIVersion(major=1, minor=0, patch=0)
        v1_1_0 = APIVersion(major=1, minor=1, patch=0)
        v1_1_1 = APIVersion(major=1, minor=1, patch=1)
        v2_0_0 = APIVersion(major=2, minor=0, patch=0)

        # Test equality
        assert v1_0_0 == APIVersion(major=1, minor=0, patch=0)
        assert v1_0_0 != v1_1_0

        # Test less than
        assert v1_0_0 < v1_1_0
        assert v1_1_0 < v1_1_1
        assert v1_1_1 < v2_0_0

        # Test greater than
        assert v2_0_0 > v1_1_1
        assert v1_1_1 > v1_1_0
        assert v1_1_0 > v1_0_0

        # Test less than or equal
        assert v1_0_0 <= v1_0_0
        assert v1_0_0 <= v1_1_0

        # Test greater than or equal
        assert v1_1_0 >= v1_0_0
        assert v1_1_0 >= v1_1_0

    def test_api_version_hash(self) -> None:
        """Test API version hashing for use in sets/dicts."""
        v1 = APIVersion(major=1, minor=2, patch=3)
        v2 = APIVersion(major=1, minor=2, patch=3)
        v3 = APIVersion(major=1, minor=2, patch=4)

        # Same versions should have same hash
        assert hash(v1) == hash(v2)
        assert hash(v1) != hash(v3)

        # Should work in sets
        version_set = {v1, v2, v3}
        assert len(version_set) == 2  # v1 and v2 are duplicates


class TestVersionedRoute:
    """Test versioned route model."""

    def test_versioned_route_creation(self) -> None:
        """Test versioned route creation."""
        version = APIVersion(major=1, minor=0, patch=0)
        route = VersionedRoute(
            version=version, path="/users", method="GET", deprecated=False
        )

        assert route.version == version
        assert route.path == "/users"
        assert route.method == "GET"
        assert route.deprecated is False

    def test_versioned_route_deprecated(self) -> None:
        """Test deprecated versioned route."""
        version = APIVersion(major=1, minor=0, patch=0)
        route = VersionedRoute(
            version=version,
            path="/legacy-users",
            method="GET",
            deprecated=True,
            deprecation_message="Use /users instead",
        )

        assert route.deprecated is True
        assert route.deprecation_message == "Use /users instead"

    def test_versioned_route_compatibility(self) -> None:
        """Test versioned route with compatibility info."""
        version = APIVersion(major=2, minor=0, patch=0)
        compatibility = VersionCompatibility(
            min_version=APIVersion(major=1, minor=5, patch=0),
            max_version=APIVersion(major=2, minor=1, patch=0),
        )

        route = VersionedRoute(
            version=version, path="/items", method="POST", compatibility=compatibility
        )

        assert route.compatibility == compatibility


class TestVersionProviders:
    """Test version provider implementations."""

    def test_header_version_provider(self) -> None:
        """Test header-based version provider."""
        provider = HeaderVersionProvider(header_name="API-Version")

        # Mock request with version header
        mock_request = Mock()
        mock_request.headers = {"API-Version": "2.1.0"}

        version = provider.get_version(mock_request)

        assert version == APIVersion(major=2, minor=1, patch=0)

    def test_header_version_provider_missing_header(self) -> None:
        """Test header version provider with missing header."""
        provider = HeaderVersionProvider()

        mock_request = Mock()
        mock_request.headers = {}

        version = provider.get_version(mock_request)

        assert version is None

    def test_url_version_provider(self) -> None:
        """Test URL-based version provider."""
        provider = URLVersionProvider()

        mock_request = Mock()
        mock_request.url.path = "/api/v2/users"

        version = provider.get_version(mock_request)

        assert version == APIVersion(major=2, minor=0, patch=0)

    def test_url_version_provider_no_version(self) -> None:
        """Test URL version provider without version in path."""
        provider = URLVersionProvider()

        mock_request = Mock()
        mock_request.url.path = "/api/users"

        version = provider.get_version(mock_request)

        assert version is None

    def test_query_version_provider(self) -> None:
        """Test query parameter version provider."""
        provider = QueryVersionProvider(param_name="version")

        mock_request = Mock()
        mock_request.query_params = {"version": "1.5.2"}

        version = provider.get_version(mock_request)

        assert version == APIVersion(major=1, minor=5, patch=2)

    def test_query_version_provider_missing_param(self) -> None:
        """Test query version provider with missing parameter."""
        provider = QueryVersionProvider()

        mock_request = Mock()
        mock_request.query_params = {}

        version = provider.get_version(mock_request)

        assert version is None

    def test_default_version_provider(self) -> None:
        """Test default version provider."""
        default_version = APIVersion(major=1, minor=0, patch=0)
        provider = DefaultVersionProvider(default_version)

        mock_request = Mock()

        version = provider.get_version(mock_request)

        assert version == default_version


class TestVersionManager:
    """Test version manager functionality."""

    def test_version_manager_initialization(self) -> None:
        """Test version manager initialization."""
        supported_versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=1, minor=1, patch=0),
            APIVersion(major=2, minor=0, patch=0),
        ]

        manager = VersionManager(
            supported_versions=supported_versions,
            default_version=APIVersion(major=2, minor=0, patch=0),
        )

        assert len(manager.supported_versions) == 3
        assert manager.default_version == APIVersion(major=2, minor=0, patch=0)

    def test_version_manager_add_provider(self) -> None:
        """Test adding version providers to manager."""
        manager = VersionManager([APIVersion(major=1, minor=0, patch=0)])

        header_provider = HeaderVersionProvider()
        url_provider = URLVersionProvider()

        manager.add_provider(header_provider)
        manager.add_provider(url_provider)

        assert len(manager.providers) == 2

    def test_version_manager_resolve_version(self) -> None:
        """Test version resolution from request."""
        supported_versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=2, minor=0, patch=0),
        ]
        manager = VersionManager(
            supported_versions=supported_versions,
            default_version=APIVersion(major=1, minor=0, patch=0),
        )

        # Add header provider
        manager.add_provider(HeaderVersionProvider())

        # Mock request with version header
        mock_request = Mock()
        mock_request.headers = {"X-API-Version": "2.0.0"}

        version = manager.resolve_version(mock_request)

        assert version == APIVersion(major=2, minor=0, patch=0)

    def test_version_manager_resolve_version_unsupported(self) -> None:
        """Test version resolution with unsupported version."""
        supported_versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=2, minor=0, patch=0),
        ]
        manager = VersionManager(
            supported_versions=supported_versions,
            default_version=APIVersion(major=1, minor=0, patch=0),
        )

        manager.add_provider(HeaderVersionProvider())

        mock_request = Mock()
        mock_request.headers = {"X-API-Version": "3.0.0"}

        with pytest.raises(HTTPException) as exc_info:
            manager.resolve_version(mock_request)

        assert exc_info.value.status_code == 400
        assert "not supported" in exc_info.value.detail.lower()

    def test_version_manager_resolve_version_fallback(self) -> None:
        """Test version resolution fallback to default."""
        supported_versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=2, minor=0, patch=0),
        ]
        manager = VersionManager(
            supported_versions=supported_versions,
            default_version=APIVersion(major=2, minor=0, patch=0),
        )

        # No providers, should use default
        mock_request = Mock()

        version = manager.resolve_version(mock_request)

        assert version == APIVersion(major=2, minor=0, patch=0)

    def test_version_manager_is_version_supported(self) -> None:
        """Test version support checking."""
        supported_versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=2, minor=0, patch=0),
        ]
        manager = VersionManager(supported_versions)

        assert (
            manager.is_version_supported(APIVersion(major=1, minor=0, patch=0)) is True
        )
        assert (
            manager.is_version_supported(APIVersion(major=2, minor=0, patch=0)) is True
        )
        assert (
            manager.is_version_supported(APIVersion(major=3, minor=0, patch=0)) is False
        )

    def test_version_manager_get_latest_version(self) -> None:
        """Test getting latest supported version."""
        supported_versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=2, minor=1, patch=0),
            APIVersion(major=2, minor=0, patch=0),
            APIVersion(major=1, minor=2, patch=0),
        ]
        manager = VersionManager(supported_versions)

        latest = manager.get_latest_version()

        assert latest == APIVersion(major=2, minor=1, patch=0)


class TestVersionMiddleware:
    """Test version middleware functionality."""

    @pytest.mark.asyncio
    async def test_version_middleware_basic(self) -> None:
        """Test basic version middleware functionality."""

        # Mock call_next function
        async def mock_call_next(request: Any) -> Any:
            mock_response = Mock()
            mock_response.headers = {}
            return mock_response

        # Mock request
        mock_request = Mock()
        mock_request.headers = {"X-API-Version": "1.0.0"}
        mock_request.state = Mock()

        # Create version manager
        manager = VersionManager([APIVersion(major=1, minor=0, patch=0)])
        manager.add_provider(HeaderVersionProvider())

        # Apply middleware
        await version_middleware(mock_request, mock_call_next, manager)

        # Should set version in request state
        assert hasattr(mock_request.state, "api_version")
        assert mock_request.state.api_version == APIVersion(major=1, minor=0, patch=0)

    @pytest.mark.asyncio
    async def test_version_middleware_deprecated_warning(self) -> None:
        """Test version middleware with deprecated version warning."""

        async def mock_call_next(request: Any) -> Any:
            mock_response = Mock()
            mock_response.headers = {}
            return mock_response

        mock_request = Mock()
        mock_request.headers = {"X-API-Version": "1.0.0"}
        mock_request.state = Mock()

        # Create manager with deprecated version
        deprecated_version = APIVersion(major=1, minor=0, patch=0)
        manager = VersionManager(
            [deprecated_version, APIVersion(major=2, minor=0, patch=0)]
        )
        manager.add_provider(HeaderVersionProvider())

        # Mark version as deprecated
        manager.deprecated_versions = {deprecated_version: "Please upgrade to v2.0.0"}

        response = await version_middleware(mock_request, mock_call_next, manager)

        # Should add deprecation warning header
        assert "X-API-Deprecation-Warning" in response.headers


class TestGetAPIVersion:
    """Test get_api_version utility function."""

    def test_get_api_version_from_request(self) -> None:
        """Test getting API version from request state."""
        mock_request = Mock()
        mock_request.state.api_version = APIVersion(major=2, minor=1, patch=0)

        version = get_api_version(mock_request)

        assert version == APIVersion(major=2, minor=1, patch=0)

    def test_get_api_version_no_version_in_state(self) -> None:
        """Test getting API version when not set in request state."""
        mock_request = Mock()
        mock_request.state = Mock(spec=[])  # No api_version attribute

        version = get_api_version(mock_request)

        assert version is None


class TestDeprecatedVersionWarning:
    """Test deprecated version warning functionality."""

    def test_deprecated_version_warning_creation(self) -> None:
        """Test deprecated version warning creation."""
        version = APIVersion(major=1, minor=0, patch=0)
        message = "This version is deprecated. Please upgrade to v2.0.0"

        warning = deprecated_version_warning(version, message)

        assert "deprecated" in warning.lower()
        assert "1.0.0" in warning
        assert "2.0.0" in warning

    def test_deprecated_version_warning_default_message(self) -> None:
        """Test deprecated version warning with default message."""
        version = APIVersion(major=1, minor=5, patch=0)

        warning = deprecated_version_warning(version)

        assert "deprecated" in warning.lower()
        assert "1.5.0" in warning


class TestCreateVersionedRouter:
    """Test versioned router creation."""

    def test_create_versioned_router_basic(self) -> None:
        """Test basic versioned router creation."""
        versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=2, minor=0, patch=0),
        ]

        router = create_versioned_router(
            prefix="/api",
            versions=versions,
            default_version=APIVersion(major=2, minor=0, patch=0),
        )

        # Should create a router with version management
        assert hasattr(router, "version_manager")
        assert router.version_manager.default_version == APIVersion(
            major=2, minor=0, patch=0
        )

    def test_create_versioned_router_with_providers(self) -> None:
        """Test versioned router creation with custom providers."""
        versions = [APIVersion(major=1, minor=0, patch=0)]
        providers = [HeaderVersionProvider(), URLVersionProvider()]

        router = create_versioned_router(
            prefix="/api", versions=versions, providers=providers
        )

        assert hasattr(router, "version_manager")
        assert len(router.version_manager.providers) == 2


class TestVersionCompatibility:
    """Test version compatibility utilities."""

    def test_version_compatibility_creation(self) -> None:
        """Test version compatibility creation."""
        compatibility = VersionCompatibility(
            min_version=APIVersion(major=1, minor=0, patch=0),
            max_version=APIVersion(major=2, minor=0, patch=0),
        )

        assert compatibility.min_version == APIVersion(major=1, minor=0, patch=0)
        assert compatibility.max_version == APIVersion(major=2, minor=0, patch=0)

    def test_version_compatibility_check(self) -> None:
        """Test version compatibility checking."""
        compatibility = VersionCompatibility(
            min_version=APIVersion(major=1, minor=5, patch=0),
            max_version=APIVersion(major=2, minor=1, patch=0),
        )

        # Version within range
        assert (
            compatibility.is_compatible(APIVersion(major=2, minor=0, patch=0)) is True
        )

        # Version below minimum
        assert (
            compatibility.is_compatible(APIVersion(major=1, minor=0, patch=0)) is False
        )

        # Version above maximum
        assert (
            compatibility.is_compatible(APIVersion(major=3, minor=0, patch=0)) is False
        )

        # Edge cases
        assert (
            compatibility.is_compatible(APIVersion(major=1, minor=5, patch=0)) is True
        )
        assert (
            compatibility.is_compatible(APIVersion(major=2, minor=1, patch=0)) is True
        )


class TestVersioningIntegration:
    """Test versioning integration scenarios."""

    def test_versioning_with_fastapi_app(self) -> None:
        """Test versioning integration with FastAPI application."""
        app = FastAPI()

        # Create versioned router
        versions = [
            APIVersion(major=1, minor=0, patch=0),
            APIVersion(major=2, minor=0, patch=0),
        ]
        router = create_versioned_router(
            prefix="/api",
            versions=versions,
            default_version=APIVersion(major=2, minor=0, patch=0),
        )

        app.include_router(router)

        # Should be able to include router in app
        assert len(app.router.routes) > 0

    def test_multiple_version_providers_priority(self) -> None:
        """Test priority of multiple version providers."""
        manager = VersionManager(
            [
                APIVersion(major=1, minor=0, patch=0),
                APIVersion(major=2, minor=0, patch=0),
            ]
        )

        # Add providers in order of priority
        manager.add_provider(HeaderVersionProvider())  # Higher priority
        manager.add_provider(QueryVersionProvider())  # Lower priority

        # Mock request with both header and query version
        mock_request = Mock()
        mock_request.headers = {"X-API-Version": "2.0.0"}
        mock_request.query_params = {"v": "1.0.0"}

        version = manager.resolve_version(mock_request)

        # Should use header version (higher priority)
        assert version == APIVersion(major=2, minor=0, patch=0)

    def test_version_migration_support(self) -> None:
        """Test support for version migration scenarios."""
        # Simulate gradual version migration
        old_version = APIVersion(major=1, minor=0, patch=0)
        new_version = APIVersion(major=2, minor=0, patch=0)

        manager = VersionManager([old_version, new_version])

        # Both versions should be supported during migration
        assert manager.is_version_supported(old_version) is True
        assert manager.is_version_supported(new_version) is True

        # Should be able to mark old version as deprecated
        manager.deprecated_versions = {old_version: "Migrate to v2.0.0"}

        assert old_version in manager.deprecated_versions
