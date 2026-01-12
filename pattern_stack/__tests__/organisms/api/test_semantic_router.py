"""Tests for the semantic layer REST router factory.

Tests the create_semantic_router factory function and its endpoints
for querying metrics and dimensions via the semantic layer.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pattern_stack.atoms.semantic._metricflow import (
    is_available as metricflow_available,
)
from pattern_stack.atoms.semantic.query import (
    DimensionDefinition,
    MetricDefinition,
)
from pattern_stack.organisms.api.semantic_router import (
    ExplainResponse,
    QueryRequest,
    create_semantic_router,
)

# Skip tests requiring MetricFlow when not installed
requires_metricflow = pytest.mark.skipif(
    not metricflow_available(),
    reason="MetricFlow not installed",
)


class TestQueryRequest:
    """Tests for the QueryRequest schema."""

    def test_valid_request_with_metrics_only(self) -> None:
        """QueryRequest should accept metrics only."""
        request = QueryRequest(metrics=["revenue"])
        assert request.metrics == ["revenue"]
        assert request.group_by is None

    def test_valid_request_with_all_fields(self) -> None:
        """QueryRequest should accept all optional fields."""
        request = QueryRequest(
            metrics=["revenue", "count"],
            group_by=["region", "date__month"],
            filters=["status = 'active'"],
            order_by=["-revenue"],
            limit=100,
        )
        assert request.metrics == ["revenue", "count"]
        assert request.group_by == ["region", "date__month"]
        assert request.filters == ["status = 'active'"]
        assert request.order_by == ["-revenue"]
        assert request.limit == 100

    def test_metrics_required(self) -> None:
        """QueryRequest should require at least one metric."""
        with pytest.raises(ValueError):
            QueryRequest(metrics=[])

    def test_limit_must_be_positive(self) -> None:
        """QueryRequest limit must be greater than 0."""
        with pytest.raises(ValueError):
            QueryRequest(metrics=["revenue"], limit=0)

    def test_limit_has_maximum(self) -> None:
        """QueryRequest limit has a maximum value."""
        with pytest.raises(ValueError):
            QueryRequest(metrics=["revenue"], limit=100001)


class TestExplainResponse:
    """Tests for the ExplainResponse schema."""

    def test_valid_response(self) -> None:
        """ExplainResponse should accept valid data."""
        response = ExplainResponse(
            sql="SELECT sum(amount) FROM orders",
            metrics=["revenue"],
            dimensions=["region"],
        )
        assert "SELECT" in response.sql
        assert response.metrics == ["revenue"]

    def test_dimensions_default_empty(self) -> None:
        """ExplainResponse dimensions should default to empty list."""
        response = ExplainResponse(
            sql="SELECT 1",
            metrics=["revenue"],
        )
        assert response.dimensions == []


class TestCreateSemanticRouter:
    """Tests for the create_semantic_router factory function."""

    @pytest.fixture
    def mock_session_factory(self) -> AsyncMock:
        """Create a mock session factory."""

        async def get_db():
            mock_session = AsyncMock()
            yield mock_session

        return get_db

    @pytest.fixture
    def mock_engine(self) -> MagicMock:
        """Create a mock semantic engine."""
        engine = MagicMock()
        engine.list_metrics.return_value = [
            MetricDefinition(
                name="revenue",
                description="Total revenue",
                type="simple",
                dimensions=["region", "date"],
            ),
        ]
        engine.list_dimensions.return_value = [
            DimensionDefinition(
                name="region",
                description="Geographic region",
                type="categorical",
                entity_path=[],
            ),
        ]
        engine.explain.return_value = "SELECT sum(amount) FROM orders"
        return engine

    def test_creates_router(
        self, mock_session_factory: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """create_semantic_router should return an APIRouter."""
        router = create_semantic_router(
            get_session=mock_session_factory,
            semantic_engine=mock_engine,
        )
        assert router is not None

    def test_router_has_expected_routes(
        self, mock_session_factory: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """Router should have metrics, dimensions, query, and explain routes."""
        router = create_semantic_router(
            get_session=mock_session_factory,
            semantic_engine=mock_engine,
        )

        route_paths = {route.path for route in router.routes}
        # Routes include the prefix
        assert "/semantic/metrics" in route_paths
        assert "/semantic/dimensions" in route_paths
        assert "/semantic/query" in route_paths
        assert "/semantic/explain" in route_paths

    def test_custom_prefix(
        self, mock_session_factory: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """Router should use custom prefix."""
        router = create_semantic_router(
            get_session=mock_session_factory,
            semantic_engine=mock_engine,
            prefix="/analytics",
        )
        assert router.prefix == "/analytics"

    def test_custom_tags(
        self, mock_session_factory: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """Router should use custom tags."""
        router = create_semantic_router(
            get_session=mock_session_factory,
            semantic_engine=mock_engine,
            tags=["analytics", "metrics"],
        )
        assert router.tags == ["analytics", "metrics"]


@requires_metricflow
class TestSemanticRouterEndpoints:
    """Integration tests for semantic router endpoints."""

    @pytest.fixture
    def mock_engine(self) -> MagicMock:
        """Create a mock semantic engine."""
        engine = MagicMock()
        engine.list_metrics.return_value = [
            MetricDefinition(
                name="revenue",
                description="Total revenue",
                type="simple",
                dimensions=["region"],
            ),
        ]
        engine.list_dimensions.return_value = [
            DimensionDefinition(
                name="region",
                type="categorical",
                entity_path=[],
            ),
        ]
        engine.explain.return_value = "SELECT sum(amount) FROM orders"
        return engine

    @pytest.fixture
    def app(self, mock_engine: MagicMock) -> FastAPI:
        """Create a test FastAPI app with semantic router."""
        app = FastAPI()

        async def get_session():
            mock = AsyncMock()
            mock_result = MagicMock()
            mock_result.fetchall.return_value = [(100.0, "north")]
            mock_result.keys.return_value = ["revenue", "region"]
            mock.execute.return_value = mock_result
            yield mock

        router = create_semantic_router(
            get_session=get_session,
            semantic_engine=mock_engine,
        )
        app.include_router(router)
        return app

    @pytest.fixture
    def client(self, app: FastAPI) -> TestClient:
        """Create a test client."""
        return TestClient(app)

    def test_get_metrics(self, client: TestClient) -> None:
        """GET /metrics should return list of metrics."""
        response = client.get("/semantic/metrics")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "revenue"

    def test_get_dimensions(self, client: TestClient) -> None:
        """GET /dimensions should return list of dimensions."""
        response = client.get("/semantic/dimensions")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "region"

    def test_post_query(self, client: TestClient) -> None:
        """POST /query should execute query and return results."""
        response = client.post(
            "/semantic/query",
            json={"metrics": ["revenue"], "group_by": ["region"]},
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "sql" in data
        assert "row_count" in data

    def test_post_explain(self, client: TestClient, mock_engine: MagicMock) -> None:
        """POST /explain should return SQL without executing."""
        response = client.post(
            "/semantic/explain",
            json={"metrics": ["revenue"]},
        )

        assert response.status_code == 200
        data = response.json()
        assert "sql" in data
        assert "SELECT" in data["sql"]


class TestSemanticRouterWithoutMetricFlow:
    """Tests for router behavior when MetricFlow is not available."""

    @pytest.fixture
    def mock_engine(self) -> MagicMock:
        """Create a mock semantic engine."""
        return MagicMock()

    @pytest.fixture
    def app(self, mock_engine: MagicMock) -> FastAPI:
        """Create a test FastAPI app with semantic router."""
        app = FastAPI()

        async def get_session():
            yield AsyncMock()

        router = create_semantic_router(
            get_session=get_session,
            semantic_engine=mock_engine,
        )
        app.include_router(router)
        return app

    @pytest.fixture
    def client(self, app: FastAPI) -> TestClient:
        """Create a test client."""
        return TestClient(app)

    @patch("pattern_stack.organisms.api.semantic_router.is_metricflow_available")
    def test_metrics_returns_503_without_metricflow(
        self, mock_available: MagicMock, client: TestClient
    ) -> None:
        """GET /metrics should return 503 when MetricFlow unavailable."""
        mock_available.return_value = False

        response = client.get("/semantic/metrics")

        assert response.status_code == 503
        assert "MetricFlow" in response.json()["detail"]

    @patch("pattern_stack.organisms.api.semantic_router.is_metricflow_available")
    def test_query_returns_503_without_metricflow(
        self, mock_available: MagicMock, client: TestClient
    ) -> None:
        """POST /query should return 503 when MetricFlow unavailable."""
        mock_available.return_value = False

        response = client.post(
            "/semantic/query",
            json={"metrics": ["revenue"]},
        )

        assert response.status_code == 503


class TestSemanticRouterExports:
    """Tests for module exports."""

    def test_router_factory_exported_from_organisms_api(self) -> None:
        """create_semantic_router should be exported from organisms.api."""
        from pattern_stack.organisms.api import create_semantic_router

        assert create_semantic_router is not None

    def test_request_types_exported(self) -> None:
        """Request/Response types should be exported."""
        from pattern_stack.organisms.api.semantic_router import (
            ExplainResponse,
            QueryRequest,
        )

        assert QueryRequest is not None
        assert ExplainResponse is not None
