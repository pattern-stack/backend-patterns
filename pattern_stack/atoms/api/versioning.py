"""API versioning utilities."""

import re
from abc import ABC, abstractmethod
from collections.abc import Callable
from functools import total_ordering
from typing import Any, cast

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field


class VersionedAPIRouter(APIRouter):  # type: ignore[misc,unused-ignore]
    """Extended APIRouter with version management support.

    Note: APIRouter from FastAPI doesn't have complete type annotations,
    so we extend it while maintaining runtime compatibility. The type: ignore
    is required because FastAPI's APIRouter is typed as Any in the stubs.
    """

    version_manager: "VersionManager"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize versioned router."""
        super().__init__(*args, **kwargs)
        # version_manager will be set after initialization


@total_ordering
class APIVersion(BaseModel):
    """API version model with semantic versioning support."""

    major: int = Field(ge=0, description="Major version number")
    minor: int = Field(ge=0, description="Minor version number")
    patch: int = Field(ge=0, description="Patch version number")

    @classmethod
    def from_string(cls, version_string: str) -> "APIVersion":
        """Create APIVersion from string representation.

        Args:
            version_string: Version string in format "major.minor.patch"

        Returns:
            APIVersion instance

        Raises:
            ValueError: If version string format is invalid
        """
        pattern = r"^(\d+)\.(\d+)\.(\d+)$"
        match = re.match(pattern, version_string)

        if not match:
            raise ValueError(f"Invalid version format: {version_string}")

        major, minor, patch = map(int, match.groups())
        return cls(major=major, minor=minor, patch=patch)

    @property
    def version_string(self) -> str:
        """Get string representation of version."""
        return f"{self.major}.{self.minor}.{self.patch}"

    def __str__(self) -> str:
        """String representation of version."""
        return self.version_string

    def __lt__(self, other: object) -> bool:
        """Less than comparison for versions."""
        if not isinstance(other, APIVersion):
            return NotImplemented

        return (self.major, self.minor, self.patch) < (
            other.major,
            other.minor,
            other.patch,
        )

    def __eq__(self, other: object) -> bool:
        """Equality comparison for versions."""
        if not isinstance(other, APIVersion):
            return False

        return (self.major, self.minor, self.patch) == (
            other.major,
            other.minor,
            other.patch,
        )

    def __hash__(self) -> int:
        """Hash implementation for use in sets/dicts."""
        return hash((self.major, self.minor, self.patch))


class VersionCompatibility(BaseModel):
    """Version compatibility information."""

    min_version: APIVersion = Field(description="Minimum supported version")
    max_version: APIVersion = Field(description="Maximum supported version")

    def is_compatible(self, version: APIVersion) -> bool:
        """Check if version is compatible.

        Args:
            version: Version to check

        Returns:
            True if version is within compatibility range
        """
        return self.min_version <= version <= self.max_version


class VersionedRoute(BaseModel):
    """Versioned route information."""

    version: APIVersion = Field(description="Route version")
    path: str = Field(description="Route path")
    method: str = Field(description="HTTP method")
    deprecated: bool = Field(default=False, description="Whether route is deprecated")
    deprecation_message: str | None = Field(
        default=None, description="Deprecation message"
    )
    compatibility: VersionCompatibility | None = Field(
        default=None, description="Version compatibility"
    )


class VersionProvider(ABC):
    """Abstract base class for version providers."""

    @abstractmethod
    def get_version(self, request: Request) -> APIVersion | None:
        """Extract version from request.

        Args:
            request: FastAPI request object

        Returns:
            APIVersion if found, None otherwise
        """


class HeaderVersionProvider(VersionProvider):
    """Version provider that extracts version from HTTP headers."""

    def __init__(self, header_name: str = "X-API-Version"):
        """Initialize header version provider.

        Args:
            header_name: Name of the header containing version
        """
        self.header_name = header_name

    def get_version(self, request: Request) -> APIVersion | None:
        """Extract version from request headers.

        Args:
            request: FastAPI request object

        Returns:
            APIVersion if found in headers, None otherwise
        """
        version_header = request.headers.get(self.header_name)
        if not version_header:
            return None

        try:
            return APIVersion.from_string(version_header)
        except ValueError:
            return None


class URLVersionProvider(VersionProvider):
    """Version provider that extracts version from URL path."""

    def __init__(self, path_pattern: str = r"/v(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:/|$)"):
        """Initialize URL version provider.

        Args:
            path_pattern: Regex pattern to match version in URL
                         Default pattern matches /v1, /v1.2, /v1.2.3 in URL paths
        """
        self.path_pattern = path_pattern

    def get_version(self, request: Request) -> APIVersion | None:
        """Extract version from URL path.

        Args:
            request: FastAPI request object

        Returns:
            APIVersion if found in URL, None otherwise
        """
        path = request.url.path
        match = re.search(self.path_pattern, path)

        if not match:
            return None

        groups = match.groups()
        major = int(groups[0]) if groups[0] else 1
        minor = int(groups[1]) if groups[1] else 0
        patch = int(groups[2]) if groups[2] else 0

        return APIVersion(major=major, minor=minor, patch=patch)


class QueryVersionProvider(VersionProvider):
    """Version provider that extracts version from query parameters."""

    def __init__(self, param_name: str = "v"):
        """Initialize query version provider.

        Args:
            param_name: Name of the query parameter containing version
        """
        self.param_name = param_name

    def get_version(self, request: Request) -> APIVersion | None:
        """Extract version from query parameters.

        Args:
            request: FastAPI request object

        Returns:
            APIVersion if found in query params, None otherwise
        """
        version_param = request.query_params.get(self.param_name)
        if not version_param:
            return None

        try:
            return APIVersion.from_string(version_param)
        except ValueError:
            return None


class DefaultVersionProvider(VersionProvider):
    """Version provider that returns a default version."""

    def __init__(self, default_version: APIVersion):
        """Initialize default version provider.

        Args:
            default_version: Default version to return
        """
        self.default_version = default_version

    def get_version(self, request: Request) -> APIVersion | None:
        """Return the default version.

        Args:
            request: FastAPI request object (ignored)

        Returns:
            Default APIVersion
        """
        return self.default_version


class VersionManager:
    """Manager for API version resolution and validation."""

    def __init__(
        self,
        supported_versions: list[APIVersion],
        default_version: APIVersion | None = None,
    ):
        """Initialize version manager.

        Args:
            supported_versions: List of supported API versions
            default_version: Default version to use when none specified
        """
        self.supported_versions = sorted(supported_versions)
        self.default_version = default_version or (
            self.supported_versions[-1] if supported_versions else None
        )
        self.providers: list[VersionProvider] = []
        self.deprecated_versions: dict[APIVersion, str] = {}

    def add_provider(self, provider: VersionProvider) -> None:
        """Add a version provider.

        Args:
            provider: Version provider to add
        """
        self.providers.append(provider)

    def resolve_version(self, request: Request) -> APIVersion:
        """Resolve API version from request.

        Args:
            request: FastAPI request object

        Returns:
            Resolved APIVersion

        Raises:
            HTTPException: If version is unsupported
        """
        # Try each provider in order
        for provider in self.providers:
            version = provider.get_version(request)
            if version is not None:
                if self.is_version_supported(version):
                    return version
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"API version {version} is not supported. Supported versions: {[str(v) for v in self.supported_versions]}",
                )

        # Fall back to default version
        if self.default_version:
            return self.default_version

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No API version specified and no default version configured",
        )

    def is_version_supported(self, version: APIVersion) -> bool:
        """Check if version is supported.

        Args:
            version: Version to check

        Returns:
            True if version is supported
        """
        return version in self.supported_versions

    def get_latest_version(self) -> APIVersion | None:
        """Get the latest supported version.

        Returns:
            Latest APIVersion or None if no versions supported
        """
        return self.supported_versions[-1] if self.supported_versions else None

    def mark_version_deprecated(self, version: APIVersion, message: str) -> None:
        """Mark a version as deprecated.

        Args:
            version: Version to deprecate
            message: Deprecation message
        """
        self.deprecated_versions[version] = message

    def is_version_deprecated(self, version: APIVersion) -> bool:
        """Check if version is deprecated.

        Args:
            version: Version to check

        Returns:
            True if version is deprecated
        """
        return version in self.deprecated_versions

    def get_deprecation_message(self, version: APIVersion) -> str | None:
        """Get deprecation message for version.

        Args:
            version: Version to get message for

        Returns:
            Deprecation message or None
        """
        return self.deprecated_versions.get(version)


async def version_middleware(
    request: Request, call_next: Any, version_manager: VersionManager
) -> Any:
    """Middleware for API version resolution.

    Args:
        request: FastAPI request object
        call_next: Next middleware/route handler
        version_manager: Version manager instance

    Returns:
        Response with version information
    """
    # Resolve API version
    api_version = version_manager.resolve_version(request)

    # Store version in request state
    request.state.api_version = api_version

    # Process request
    response = await call_next(request)

    # Add version header to response
    response.headers["X-API-Version"] = str(api_version)

    # Add deprecation warning if applicable
    if version_manager.is_version_deprecated(api_version):
        deprecation_message = version_manager.get_deprecation_message(api_version)
        response.headers["X-API-Deprecation-Warning"] = (
            deprecation_message or "This API version is deprecated"
        )

    return response


def get_api_version(request: Request) -> APIVersion | None:
    """Get API version from request state.

    Args:
        request: FastAPI request object

    Returns:
        APIVersion if available, None otherwise
    """
    return getattr(request.state, "api_version", None)


def deprecated_version_warning(version: APIVersion, message: str | None = None) -> str:
    """Generate deprecated version warning message.

    Args:
        version: Deprecated version
        message: Custom message

    Returns:
        Warning message string
    """
    if message:
        return f"API version {version} is deprecated. {message}"

    return f"API version {version} is deprecated. Please upgrade to a newer version."


def create_versioned_router(
    prefix: str,
    versions: list[APIVersion],
    default_version: APIVersion | None = None,
    providers: list[VersionProvider] | None = None,
) -> APIRouter:
    """Create a versioned API router.

    Args:
        prefix: Router prefix
        versions: Supported versions
        default_version: Default version
        providers: Version providers

    Returns:
        Configured APIRouter with version management
    """
    router = cast("VersionedAPIRouter", APIRouter(prefix=prefix))

    # Create version manager
    version_manager = VersionManager(versions, default_version)

    # Add default providers if none specified
    if providers is None:
        providers = [
            HeaderVersionProvider(),
            URLVersionProvider(),
            QueryVersionProvider(),
        ]
        if default_version:
            providers.append(DefaultVersionProvider(default_version))

    # Add providers to version manager
    for provider in providers:
        version_manager.add_provider(provider)

    # Store version manager in router for access
    router.version_manager = version_manager

    return router


class VersionedEndpoint:
    """Decorator for versioned endpoints."""

    def __init__(
        self,
        min_version: APIVersion | None = None,
        max_version: APIVersion | None = None,
        deprecated: bool = False,
        deprecation_message: str | None = None,
    ):
        """Initialize versioned endpoint decorator.

        Args:
            min_version: Minimum supported version
            max_version: Maximum supported version
            deprecated: Whether endpoint is deprecated
            deprecation_message: Deprecation message
        """
        self.min_version = min_version
        self.max_version = max_version
        self.deprecated = deprecated
        self.deprecation_message = deprecation_message

    def __call__(self, func: Callable[..., Any]) -> Callable[..., Any]:
        """Apply version constraints to endpoint.

        Args:
            func: Endpoint function

        Returns:
            Wrapped endpoint function
        """

        async def wrapper(request: Request, *args: Any, **kwargs: Any) -> Any:
            api_version = get_api_version(request)

            if api_version:
                # Check version constraints
                if self.min_version and api_version < self.min_version:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Endpoint requires minimum version {self.min_version}",
                    )

                if self.max_version and api_version > self.max_version:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Endpoint supports maximum version {self.max_version}",
                    )

            return await func(request, *args, **kwargs)

        return wrapper
