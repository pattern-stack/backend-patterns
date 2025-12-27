"""Pytest fixtures for SYNC-012 broadcast integration testing.

Provides fixtures for:
- app_with_broadcast: FastAPI app with broadcast backend configured
- test_client: TestClient for HTTP endpoint testing
- broadcast_backend: Direct access to backend for verification

Usage:
    def test_broadcast_received(
        test_client: TestClient,
        broadcast_backend: WebSocketBroadcastBackend,
    ) -> None:
        with test_client.websocket_connect("/ws/broadcast") as ws:
            ws.send_json({"subscribe": ["order"]})
            # ... test broadcast delivery
"""

from __future__ import annotations

import asyncio
import os
from typing import TYPE_CHECKING

import pytest

from tests.integration.broadcast_test_server import (
    create_broadcast_backend,
    create_test_app,
)

if TYPE_CHECKING:
    from collections.abc import Generator

    from fastapi import FastAPI
    from starlette.testclient import TestClient

    from pattern_stack.atoms.broadcast.backends.websocket import (
        WebSocketBroadcastBackend,
    )
    from pattern_stack.atoms.broadcast.base import BroadcastBackend


def _cleanup_backend(backend: BroadcastBackend) -> None:
    """Clean up a broadcast backend, handling event loop correctly.

    Args:
        backend: The broadcast backend to close.
    """
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Cannot await in sync cleanup, schedule and continue
            # In pytest context, this is typically fine as the event loop continues
            _ = asyncio.ensure_future(backend.close())  # noqa: RUF006
        else:
            loop.run_until_complete(backend.close())
    except RuntimeError:
        # No event loop, create one for cleanup
        asyncio.run(backend.close())


@pytest.fixture
def broadcast_backend() -> Generator[BroadcastBackend, None, None]:
    """Create a WebSocket broadcast backend for testing.

    Yields:
        WebSocketBroadcastBackend instance.

    Note:
        For Redis backend testing, use broadcast_backend_redis fixture instead.
    """
    backend = create_broadcast_backend(backend_type="websocket")
    yield backend
    # Cleanup is handled by the test app lifespan, but ensure close for direct use
    _cleanup_backend(backend)


@pytest.fixture
def app_with_broadcast(
    broadcast_backend: BroadcastBackend,
) -> FastAPI:
    """Create a FastAPI app with the broadcast backend attached.

    Args:
        broadcast_backend: The broadcast backend fixture.

    Returns:
        FastAPI application with broadcast router and test endpoints.
    """
    from fastapi import FastAPI

    app, _ = create_test_app(backend=broadcast_backend)
    assert isinstance(app, FastAPI)
    return app


@pytest.fixture
def test_client(app_with_broadcast: FastAPI) -> Generator[TestClient, None, None]:
    """Create a TestClient for HTTP and WebSocket testing.

    Args:
        app_with_broadcast: FastAPI app fixture.

    Yields:
        Starlette TestClient instance.
    """
    from starlette.testclient import TestClient

    with TestClient(app_with_broadcast) as client:
        yield client


# Optional Redis backend fixture for multi-instance testing


@pytest.fixture
def broadcast_backend_redis() -> Generator[BroadcastBackend, None, None]:
    """Create a Redis broadcast backend for multi-instance testing.

    Requires REDIS_URL environment variable to be set.
    Skips test if Redis is not available.

    Yields:
        RedisBroadcastBackend instance or skips test.
    """
    redis_url = os.environ.get("REDIS_URL")
    if not redis_url:
        pytest.skip("REDIS_URL not set, skipping Redis backend test")

    backend = create_broadcast_backend(
        backend_type="redis",
        redis_url=redis_url,
    )

    yield backend

    _cleanup_backend(backend)


@pytest.fixture
def app_with_redis_broadcast(
    broadcast_backend_redis: BroadcastBackend,
) -> FastAPI:
    """Create a FastAPI app with Redis broadcast backend.

    Args:
        broadcast_backend_redis: The Redis broadcast backend fixture.

    Returns:
        FastAPI application with Redis broadcast support.
    """
    from fastapi import FastAPI

    app, _ = create_test_app(backend=broadcast_backend_redis)
    assert isinstance(app, FastAPI)
    return app


@pytest.fixture
def test_client_redis(
    app_with_redis_broadcast: FastAPI,
) -> Generator[TestClient, None, None]:
    """Create a TestClient for Redis backend testing.

    Args:
        app_with_redis_broadcast: FastAPI app with Redis backend.

    Yields:
        Starlette TestClient instance.
    """
    from starlette.testclient import TestClient

    with TestClient(app_with_redis_broadcast) as client:
        yield client


# Typed helper fixture for WebSocket backend access


@pytest.fixture
def websocket_backend(
    broadcast_backend: BroadcastBackend,
) -> WebSocketBroadcastBackend:
    """Get the broadcast backend typed as WebSocketBroadcastBackend.

    This fixture provides type-safe access to WebSocket-specific methods
    like get_subscriber_count() and get_total_connections().

    Args:
        broadcast_backend: The broadcast backend fixture.

    Returns:
        The backend typed as WebSocketBroadcastBackend.
    """
    from pattern_stack.atoms.broadcast.backends.websocket import (
        WebSocketBroadcastBackend,
    )

    assert isinstance(broadcast_backend, WebSocketBroadcastBackend)
    return broadcast_backend
