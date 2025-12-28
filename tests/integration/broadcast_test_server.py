"""Minimal FastAPI test server for SYNC-012 integration testing.

This module provides a test server with WebSocket broadcast capabilities for
integration testing sync-patterns against a real backend. Supports both
standalone (uvicorn) and TestClient usage.

Standalone usage:
    # Memory backend (default)
    python -m tests.integration.broadcast_test_server

    # Redis backend
    BROADCAST_BACKEND=redis REDIS_URL=redis://localhost:6379/0 \
        python -m tests.integration.broadcast_test_server

    # Custom port
    PORT=8001 python -m tests.integration.broadcast_test_server

TestClient usage:
    from tests.integration.broadcast_test_server import create_test_app
    from starlette.testclient import TestClient

    app, backend = create_test_app()
    client = TestClient(app)
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from pattern_stack.atoms.broadcast.base import BroadcastBackend


class BroadcastRequest(BaseModel):
    """Request model for programmatic broadcast triggering."""

    channel: str
    event_type: str
    payload: dict[str, Any]


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""

    status: str
    backend_type: str
    backend_healthy: bool


class BroadcastResponse(BaseModel):
    """Response model for broadcast endpoint."""

    success: bool
    channel: str
    event_type: str
    subscriber_count: int


def create_broadcast_backend(
    backend_type: str | None = None,
    redis_url: str | None = None,
    channel_prefix: str = "sync",
) -> BroadcastBackend:
    """Create a broadcast backend based on configuration.

    Args:
        backend_type: Type of backend ("memory", "redis", "websocket").
                     Defaults to env var BROADCAST_BACKEND or "websocket".
        redis_url: Redis URL for redis backend.
                  Defaults to env var REDIS_URL.
        channel_prefix: Prefix for channel names. Defaults to "sync".

    Returns:
        Configured broadcast backend instance.
    """
    backend_type = backend_type or os.environ.get("BROADCAST_BACKEND", "websocket")
    redis_url = redis_url or os.environ.get("REDIS_URL")

    if backend_type == "redis" and redis_url:
        from pattern_stack.atoms.broadcast.backends.redis import RedisBroadcastBackend

        return RedisBroadcastBackend(
            redis_url=redis_url,
            channel_prefix=channel_prefix,
        )
    # Default to WebSocket backend for sync integration testing
    from pattern_stack.atoms.broadcast.backends.websocket import (
        WebSocketBroadcastBackend,
    )

    return WebSocketBroadcastBackend()


def create_test_app(
    backend: BroadcastBackend | None = None,
    backend_type: str | None = None,
    redis_url: str | None = None,
    cors_origins: list[str] | None = None,
) -> tuple[FastAPI, BroadcastBackend]:
    """Create a FastAPI test app with broadcast backend.

    This function creates a minimal FastAPI application with:
    - WebSocket broadcast endpoint at /ws/broadcast
    - POST /test/broadcast for programmatic broadcast triggering
    - GET /health for health checks

    Args:
        backend: Pre-configured broadcast backend. If None, creates one.
        backend_type: Type of backend to create if backend is None.
        redis_url: Redis URL for redis backend.
        cors_origins: List of allowed CORS origins. Defaults to ["*"].

    Returns:
        Tuple of (FastAPI app, broadcast backend instance).
    """
    # Create or use provided backend
    if backend is None:
        backend = create_broadcast_backend(
            backend_type=backend_type,
            redis_url=redis_url,
        )

    # Store backend reference for lifespan management
    app_backend = backend

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Manage application lifespan."""
        yield
        # Clean up backend on shutdown
        await app_backend.close()

    # Create FastAPI app
    app = FastAPI(
        title="SYNC-012 Broadcast Test Server",
        description="Minimal test server for sync-patterns integration testing",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Add CORS middleware for frontend testing
    cors_origins = cors_origins or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include WebSocket router from backend (if it supports it)
    if hasattr(backend, "get_router"):
        app.include_router(backend.get_router())

    # Health check endpoint
    @app.get("/health", response_model=HealthResponse, tags=["health"])
    async def health_check() -> HealthResponse:
        """Check server and backend health.

        Returns:
            Health status including backend type and health check result.
        """
        backend_healthy = await app_backend.health_check()
        backend_type_name = type(app_backend).__name__

        return HealthResponse(
            status="healthy" if backend_healthy else "degraded",
            backend_type=backend_type_name,
            backend_healthy=backend_healthy,
        )

    # Programmatic broadcast endpoint for testing
    @app.post("/test/broadcast", response_model=BroadcastResponse, tags=["test"])
    async def trigger_broadcast(request: BroadcastRequest) -> BroadcastResponse:
        """Trigger a broadcast programmatically for testing.

        This endpoint allows integration tests to trigger broadcasts
        without needing to set up the full service layer.

        Args:
            request: Broadcast request with channel, event_type, and payload.

        Returns:
            Broadcast result including subscriber count.
        """
        await app_backend.broadcast(
            channel=request.channel,
            event_type=request.event_type,
            payload=request.payload,
        )

        # Get subscriber count if backend supports it
        subscriber_count = 0
        if hasattr(app_backend, "get_subscriber_count"):
            subscriber_count = app_backend.get_subscriber_count(request.channel)

        return BroadcastResponse(
            success=True,
            channel=request.channel,
            event_type=request.event_type,
            subscriber_count=subscriber_count,
        )

    # Store backend on app for test access
    app.state.broadcast_backend = app_backend

    return app, backend


# Module-level app for uvicorn: `uvicorn server:app`
app, _backend = create_test_app()


def main() -> None:
    """Run the test server standalone with uvicorn."""
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0")

    app, backend = create_test_app()

    print("Starting SYNC-012 Broadcast Test Server")
    print(f"  Backend: {type(backend).__name__}")
    print(f"  WebSocket: ws://{host}:{port}/ws/broadcast")
    print(f"  Health:    http://{host}:{port}/health")
    print(f"  Broadcast: POST http://{host}:{port}/test/broadcast")
    print()

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
