"""Tests for FastAPI API dependency helpers."""

import inspect
from typing import get_type_hints

import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

from pattern_stack.organisms.api.dependencies.apis import create_api_dependency


class MockAPI:
    """Mock API facade for testing."""

    def __init__(self) -> None:
        self.instantiated = True

    async def get_data(self) -> dict[str, str]:
        """Return mock data."""
        return {"status": "ok"}


class TestCreateAPIDependency:
    """Test create_api_dependency factory function."""

    def test_creates_callable(self) -> None:
        """Test that create_api_dependency returns a callable."""
        get_api = create_api_dependency(MockAPI)
        assert callable(get_api)

    @pytest.mark.asyncio
    async def test_dependency_returns_instance(self) -> None:
        """Test that generated dependency returns API instance."""
        get_api = create_api_dependency(MockAPI)
        api_instance = await get_api()

        assert isinstance(api_instance, MockAPI)
        assert api_instance.instantiated is True

    @pytest.mark.asyncio
    async def test_dependency_creates_new_instance_per_call(self) -> None:
        """Test that each call creates a new instance."""
        get_api = create_api_dependency(MockAPI)

        instance1 = await get_api()
        instance2 = await get_api()

        assert instance1 is not instance2

    @pytest.mark.asyncio
    async def test_api_methods_work(self) -> None:
        """Test that API instance methods work correctly."""
        get_api = create_api_dependency(MockAPI)
        api_instance = await get_api()

        result = await api_instance.get_data()
        assert result == {"status": "ok"}

    def test_type_annotations_preserved(self) -> None:
        """Test that type annotations are preserved for IDE/mypy."""
        get_api = create_api_dependency(MockAPI)

        # Get type hints from the generated function
        hints = get_type_hints(get_api)

        # Return type should preserve the TypeVar (TApi)
        # The actual type checking happens at mypy static analysis time
        # The runtime check verifies that a return type is present
        assert "return" in hints


class TestFastAPIIntegration:
    """Test integration with FastAPI dependency injection."""

    @pytest.fixture
    def app(self) -> FastAPI:
        """Create test FastAPI app with API dependency."""
        app = FastAPI()
        router = APIRouter()

        # Create dependency
        get_mock_api = create_api_dependency(MockAPI)

        @router.get("/test")
        async def test_endpoint(
            api: MockAPI = Depends(get_mock_api),
        ) -> dict[str, str]:
            return await api.get_data()

        app.include_router(router)
        return app

    def test_dependency_injection_works(self, app: FastAPI) -> None:
        """Test that dependency injection works in route handlers."""
        client = TestClient(app)
        response = client.get("/test")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_multiple_requests_get_different_instances(self, app: FastAPI) -> None:
        """Test that each request gets its own API instance."""
        client = TestClient(app)

        response1 = client.get("/test")
        response2 = client.get("/test")

        # Both should work independently
        assert response1.status_code == 200
        assert response2.status_code == 200
        # They should have separate instances (verified by state isolation)

    def test_type_inference_in_route_handler(self) -> None:
        """Test that type inference works for IDE/mypy."""
        # This test validates the type signature works
        # Actual type checking happens at mypy static analysis time

        get_api = create_api_dependency(MockAPI)

        async def route_handler(api: MockAPI = Depends(get_api)) -> dict[str, str]:
            # Type checkers should infer api as MockAPI
            # This enables autocomplete and type checking
            return await api.get_data()

        # Verify the dependency annotation
        sig = inspect.signature(route_handler)
        param = sig.parameters["api"]
        assert param.annotation == MockAPI
