"""API versioning utilities and configuration.

This module provides utilities for API versioning, allowing the application
to support multiple API versions simultaneously.
"""

from typing import Any, ClassVar

from fastapi import APIRouter, FastAPI


class APIVersion:
    """API version configuration."""

    V1 = "v1"

    # Future versions can be added here
    # V2 = "v2"

    CURRENT = V1
    SUPPORTED: ClassVar[list[str]] = [V1]


def create_versioned_app(
    app: FastAPI, routers: dict[str, list[APIRouter]], prefix: str = "/api"
) -> None:
    """Add versioned API routes to the FastAPI app.

    Args:
        app: FastAPI application instance
        routers: Dictionary mapping version strings to lists of routers
        prefix: API prefix (default: "/api")

    Example:
        routers = {
            "v1": [users_router_v1, players_router_v1],
            "v2": [users_router_v2, players_router_v2],
        }
        create_versioned_app(app, routers)
    """
    for version, version_routers in routers.items():
        if version not in APIVersion.SUPPORTED:
            raise ValueError(f"Unsupported API version: {version}")

        # Create a parent router for this version
        version_router = APIRouter(prefix=f"{prefix}/{version}")

        # Include all routers for this version
        for router in version_routers:
            version_router.include_router(router)

        # Add to the main app
        app.include_router(version_router)


def get_api_version_from_path(path: str) -> str | None:
    """Extract API version from request path.

    Args:
        path: Request path (e.g., "/api/v1/users")

    Returns:
        API version string or None if not found
    """
    parts = path.strip("/").split("/")
    if len(parts) >= 2 and parts[0] == "api":
        version = parts[1]
        if version in APIVersion.SUPPORTED:
            return version
    return None


class VersionedAPIRouter(APIRouter):
    """Router that automatically adds version prefix to all routes.

    This is a convenience class for creating routers that are
    automatically prefixed with a version.
    """

    def __init__(self, version: str = APIVersion.CURRENT, **kwargs: Any) -> None:
        """Initialize versioned router.

        Args:
            version: API version (default: current version)
            **kwargs: Additional arguments passed to APIRouter
        """
        if version not in APIVersion.SUPPORTED:
            raise ValueError(f"Unsupported API version: {version}")

        # Don't add prefix here - it will be added by create_versioned_app
        super().__init__(**kwargs)
        self.version = version
