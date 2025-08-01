"""Test application factory with Testcontainers PostgreSQL."""

import os
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Set environment before importing any app modules
os.environ["ENVIRONMENT"] = "testing"

from pattern_stack.atoms.api.exception_handlers import register_exception_handlers
from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.organisms.api import api_router


def create_test_app(**kwargs: Any) -> FastAPI:
    """Create a FastAPI app configured for testing.

    This factory ensures proper test environment setup before
    any application modules are imported.

    Args:
        **kwargs: Additional settings overrides

    Returns:
        FastAPI app configured for testing
    """
    settings = get_settings()

    # Override any settings from kwargs
    for key, value in kwargs.items():
        if hasattr(settings, key):
            setattr(settings, key, value)

    # Create app with test configuration
    app = FastAPI(
        title=f"{settings.APP_NAME} - Test",
        version=settings.APP_VERSION,
        description="Test instance with Testcontainers PostgreSQL",
    )

    # Configure CORS (same as main app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register exception handlers
    register_exception_handlers(app)

    # Include API router
    app.include_router(api_router)

    # Add test endpoints
    @app.get("/")
    async def root() -> dict[str, str]:
        """Root endpoint."""
        return {
            "message": f"Welcome to {settings.APP_NAME}",
            "version": settings.APP_VERSION,
            "environment": "testing",
            "docs": "/docs",
            "api": "/api/v1",
        }

    @app.get("/health")
    async def health_check() -> dict[str, str]:
        """Health check endpoint."""
        return {"status": "healthy"}

    return app
