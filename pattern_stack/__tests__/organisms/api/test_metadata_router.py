"""Tests for metadata router factory."""

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from pattern_stack.atoms.metadata.schemas import (
    ColumnMetadata,
    ColumnMetadataResponse,
    UIImportance,
    UIType,
)
from pattern_stack.organisms.api.dependencies import create_api_dependency
from pattern_stack.organisms.api.metadata_router import create_metadata_router


class MockMetadataAPI:
    """Mock API facade for testing."""

    async def get_column_metadata(self, view: str) -> ColumnMetadataResponse:
        """Return mock metadata based on view type."""
        return ColumnMetadataResponse(
            columns=[
                ColumnMetadata(
                    field="id",
                    label="ID",
                    type=UIType.TEXT,
                    importance=UIImportance.MINIMAL,
                    sortable=False,
                    filterable=False,
                    visible=True,
                    required=True,
                    computed=False,
                ),
                ColumnMetadata(
                    field="name",
                    label="Name",
                    type=UIType.TEXT,
                    importance=UIImportance.CRITICAL,
                    sortable=True,
                    filterable=True,
                    visible=True,
                    required=True,
                    computed=False,
                ),
            ],
            entity="test_entity",
            view=view,
            version="1.0",
        )


class TestCreateMetadataRouter:
    """Test create_metadata_router factory function."""

    def test_creates_router(self) -> None:
        """Test that factory creates an APIRouter."""
        get_api = create_api_dependency(MockMetadataAPI)
        router = create_metadata_router(
            entity_name="test_entity", api_dependency=get_api
        )

        assert isinstance(router, APIRouter)

    def test_router_has_correct_tags_default(self) -> None:
        """Test router tags default to entity name."""
        get_api = create_api_dependency(MockMetadataAPI)
        router = create_metadata_router(entity_name="accounts", api_dependency=get_api)

        assert router.tags == ["accounts"]

    def test_custom_tags_respected(self) -> None:
        """Test custom tags are used when provided."""
        get_api = create_api_dependency(MockMetadataAPI)
        router = create_metadata_router(
            entity_name="accounts",
            api_dependency=get_api,
            tags=["accounts", "metadata"],
        )

        assert router.tags == ["accounts", "metadata"]

    def test_empty_tags_respected(self) -> None:
        """Test empty tags list is respected."""
        get_api = create_api_dependency(MockMetadataAPI)
        router = create_metadata_router(
            entity_name="accounts", api_dependency=get_api, tags=[]
        )

        assert router.tags == []

    def test_router_has_endpoint(self) -> None:
        """Test router has the columns endpoint."""
        get_api = create_api_dependency(MockMetadataAPI)
        router = create_metadata_router(
            entity_name="test_entity", api_dependency=get_api
        )

        # Check that router has routes
        assert len(router.routes) > 0

        # Check for the specific endpoint path
        route_paths = [route.path for route in router.routes]
        assert "/test_entity/columns" in route_paths


class TestMetadataEndpoint:
    """Test metadata endpoint functionality."""

    @pytest.fixture
    def app(self) -> FastAPI:
        """Create test app with metadata router."""
        app = FastAPI()

        get_api = create_api_dependency(MockMetadataAPI)
        metadata_router = create_metadata_router(
            entity_name="test_entity",
            api_dependency=get_api,
            tags=["test"],
        )

        app.include_router(metadata_router, prefix="/api")
        return app

    def test_get_metadata_list_view(self, app: FastAPI) -> None:
        """Test GET /test_entity/columns with list view."""
        client = TestClient(app)
        response = client.get("/api/test_entity/columns?view=list")

        assert response.status_code == 200
        data = response.json()
        assert data["entity"] == "test_entity"
        assert data["view"] == "list"
        assert data["version"] == "1.0"
        assert len(data["columns"]) == 2

        # Check column structure
        assert data["columns"][0]["field"] == "id"
        assert data["columns"][1]["field"] == "name"

    def test_get_metadata_detail_view(self, app: FastAPI) -> None:
        """Test GET /test_entity/columns with detail view."""
        client = TestClient(app)
        response = client.get("/api/test_entity/columns?view=detail")

        assert response.status_code == 200
        data = response.json()
        assert data["view"] == "detail"

    def test_get_metadata_form_view(self, app: FastAPI) -> None:
        """Test GET /test_entity/columns with form view."""
        client = TestClient(app)
        response = client.get("/api/test_entity/columns?view=form")

        assert response.status_code == 200
        data = response.json()
        assert data["view"] == "form"

    def test_default_view_is_list(self, app: FastAPI) -> None:
        """Test default view parameter is 'list'."""
        client = TestClient(app)
        response = client.get("/api/test_entity/columns")

        assert response.status_code == 200
        data = response.json()
        assert data["view"] == "list"

    def test_invalid_view_rejected(self, app: FastAPI) -> None:
        """Test invalid view parameter is rejected."""
        client = TestClient(app)
        response = client.get("/api/test_entity/columns?view=invalid")

        # FastAPI should return 422 Unprocessable Entity for invalid enum value
        assert response.status_code == 422

    def test_response_structure_matches_schema(self, app: FastAPI) -> None:
        """Test response structure matches ColumnMetadataResponse schema."""
        client = TestClient(app)
        response = client.get("/api/test_entity/columns")

        assert response.status_code == 200
        data = response.json()

        # Check top-level structure
        assert "columns" in data
        assert "entity" in data
        assert "view" in data
        assert "version" in data

        # Check column structure
        for column in data["columns"]:
            assert "field" in column
            assert "label" in column
            assert "type" in column
            assert "importance" in column
            assert "sortable" in column
            assert "filterable" in column
            assert "visible" in column
            assert "required" in column
            assert "computed" in column


class TestOpenAPIDocumentation:
    """Test OpenAPI documentation generation."""

    @pytest.fixture
    def app(self) -> FastAPI:
        """Create test app."""
        app = FastAPI()
        get_api = create_api_dependency(MockMetadataAPI)
        metadata_router = create_metadata_router(
            entity_name="accounts",
            api_dependency=get_api,
        )
        app.include_router(metadata_router)
        return app

    def test_openapi_schema_generated(self, app: FastAPI) -> None:
        """Test that OpenAPI schema is generated correctly."""
        client = TestClient(app)
        response = client.get("/openapi.json")

        assert response.status_code == 200
        schema = response.json()

        # Check that the metadata endpoint is in the schema
        assert "/accounts/columns" in schema["paths"]

    def test_endpoint_documented(self, app: FastAPI) -> None:
        """Test endpoint has proper documentation."""
        client = TestClient(app)
        response = client.get("/openapi.json")

        assert response.status_code == 200
        schema = response.json()

        endpoint = schema["paths"]["/accounts/columns"]["get"]

        # Check for documentation fields
        assert "summary" in endpoint
        assert "description" in endpoint
        assert "accounts" in endpoint["summary"].lower()

        # Check for query parameters
        assert "parameters" in endpoint
        view_param = next(
            (p for p in endpoint["parameters"] if p["name"] == "view"), None
        )
        assert view_param is not None
        assert view_param["in"] == "query"

    def test_response_model_documented(self, app: FastAPI) -> None:
        """Test response model is documented."""
        client = TestClient(app)
        response = client.get("/openapi.json")

        assert response.status_code == 200
        schema = response.json()

        endpoint = schema["paths"]["/accounts/columns"]["get"]

        # Check for response documentation
        assert "responses" in endpoint
        assert "200" in endpoint["responses"]

        # Check for response schema reference
        response_200 = endpoint["responses"]["200"]
        assert "content" in response_200
        assert "application/json" in response_200["content"]

    def test_view_parameter_enum_documented(self, app: FastAPI) -> None:
        """Test view parameter enum values are documented."""
        client = TestClient(app)
        response = client.get("/openapi.json")

        assert response.status_code == 200
        schema = response.json()

        endpoint = schema["paths"]["/accounts/columns"]["get"]
        view_param = next(
            (p for p in endpoint["parameters"] if p["name"] == "view"), None
        )

        assert view_param is not None
        # Check that enum values are documented
        assert "schema" in view_param
        assert "enum" in view_param["schema"]
        assert set(view_param["schema"]["enum"]) == {"list", "detail", "form"}


class TestMultipleEntities:
    """Test router factory with multiple entities."""

    def test_multiple_routers_different_entities(self) -> None:
        """Test creating routers for different entities."""
        get_api = create_api_dependency(MockMetadataAPI)

        accounts_router = create_metadata_router(
            entity_name="accounts", api_dependency=get_api
        )
        activities_router = create_metadata_router(
            entity_name="activities", api_dependency=get_api
        )

        # Both should be valid routers
        assert isinstance(accounts_router, APIRouter)
        assert isinstance(activities_router, APIRouter)

        # Each should have their own routes
        assert len(accounts_router.routes) > 0
        assert len(activities_router.routes) > 0

        # Routes should have different paths
        accounts_paths = [route.path for route in accounts_router.routes]
        activities_paths = [route.path for route in activities_router.routes]

        assert "/accounts/columns" in accounts_paths
        assert "/activities/columns" in activities_paths

    def test_routers_isolated(self) -> None:
        """Test that routers don't interfere with each other."""
        app = FastAPI()

        get_api = create_api_dependency(MockMetadataAPI)

        accounts_router = create_metadata_router(
            entity_name="accounts", api_dependency=get_api, tags=["accounts"]
        )
        activities_router = create_metadata_router(
            entity_name="activities", api_dependency=get_api, tags=["activities"]
        )

        app.include_router(accounts_router, prefix="/api")
        app.include_router(activities_router, prefix="/api")

        client = TestClient(app)

        # Both endpoints should work independently
        accounts_response = client.get("/api/accounts/columns")
        activities_response = client.get("/api/activities/columns")

        assert accounts_response.status_code == 200
        assert activities_response.status_code == 200

        # Responses should be for the correct entity
        assert accounts_response.json()["entity"] == "test_entity"
        assert activities_response.json()["entity"] == "test_entity"

    def test_entity_name_with_hyphens(self) -> None:
        """Test entity name with hyphens works correctly."""
        app = FastAPI()

        get_api = create_api_dependency(MockMetadataAPI)
        router = create_metadata_router(
            entity_name="user-accounts", api_dependency=get_api
        )

        app.include_router(router, prefix="/api")
        client = TestClient(app)

        response = client.get("/api/user-accounts/columns")
        assert response.status_code == 200
