"""API v1 router aggregator.

This module creates and configures the main v1 API router,
aggregating all feature-specific routers.
"""

from fastapi import APIRouter

# Domain router imports
# Note: Players router will be created in Phase 2 (HOOP-74)
# from .players import router as players_router


def create_v1_router() -> APIRouter:
    """Create and configure the v1 API router.

    Returns:
        Configured APIRouter with all v1 endpoints
    """
    router = APIRouter(prefix="/api/v1")

    # Health check endpoint for version-specific monitoring
    @router.get("/health")
    async def health_check() -> dict[str, str]:
        """Health check endpoint for API v1.

        Returns:
            Health status with version information
        """
        return {
            "status": "healthy",
            "version": "1.0.0",
            "api_version": "v1",
        }

    # Include domain routers
    from app.organisms.api.v1.players import router as players_router
    router.include_router(players_router)

    # Future domain router placeholders (maintain alphabetical order)
    # router.include_router(leagues_router, prefix="/leagues", tags=["leagues"])
    # router.include_router(teams_router, prefix="/teams", tags=["teams"])
    # router.include_router(users_router, prefix="/users", tags=["users"])

    return router


# Export the configured router
v1_router = create_v1_router()
