"""Semantic layer router factory for metric queries.

This module provides a factory function for creating standardized semantic
layer endpoints (metrics, dimensions, query, explain) that can be included
in any FastAPI application.

Example:
    >>> from pattern_stack.organisms.api.semantic_router import create_semantic_router
    >>> from pattern_stack.atoms.semantic import SemanticEngine
    >>> from my_app.database import Base, get_db
    >>>
    >>> # Create semantic engine
    >>> engine = SemanticEngine(Base, database_url="postgresql://...")
    >>>
    >>> # Create router
    >>> semantic_router = create_semantic_router(
    ...     get_session=get_db,
    ...     semantic_engine=engine,
    ...     prefix="/semantic",
    ... )
    >>>
    >>> # Include in app
    >>> app.include_router(semantic_router)
    >>>
    >>> # Endpoints created:
    >>> # GET  /semantic/metrics     - List available metrics
    >>> # GET  /semantic/dimensions  - List available dimensions
    >>> # POST /semantic/query       - Execute metric query
    >>> # POST /semantic/explain     - Get SQL without executing

Security Notes:
    Rate limiting is recommended for query endpoints to prevent abuse.
    Filter expressions accept SQL-like syntax - ensure proper input
    validation at the application level to prevent injection attacks.
"""

from collections.abc import AsyncGenerator, Callable, Sequence
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.semantic import (
    DimensionDefinition,
    MetricDefinition,
    MetricFlowNotAvailableError,
    MetricQuery,
    MetricResult,
    SemanticEngine,
    is_metricflow_available,
)
from pattern_stack.atoms.semantic.entity import ReportingEntity


class QueryRequest(BaseModel):
    """Request body for metric queries.

    Attributes:
        metrics: Metric names to query (required, at least one)
        group_by: Dimensions to group by using dunder syntax
        filters: SQL-style filter expressions
        time_start: Start of time range constraint
        time_end: End of time range constraint
        order_by: Columns to order by (prefix with - for desc)
        limit: Maximum rows to return
    """

    metrics: list[str] = Field(
        ...,
        min_length=1,
        description="Metric names to query",
        json_schema_extra={"example": ["total_revenue", "order_count"]},
    )
    group_by: list[str] | None = Field(
        default=None,
        description="Dimensions to group by (dunder syntax: entity__dimension)",
        json_schema_extra={"example": ["customer__region", "order_date__month"]},
    )
    filters: list[str] | None = Field(
        default=None,
        description="SQL-style filter expressions",
        json_schema_extra={"example": ["order_status = 'completed'", "amount > 100"]},
    )
    time_start: datetime | None = Field(
        default=None,
        description="Start of time range constraint",
    )
    time_end: datetime | None = Field(
        default=None,
        description="End of time range constraint",
    )
    order_by: list[str] | None = Field(
        default=None,
        description="Columns to order by (prefix with - for descending)",
        json_schema_extra={"example": ["-total_revenue", "customer__region"]},
    )
    limit: int | None = Field(
        default=None,
        gt=0,
        le=10000,
        description="Maximum number of rows to return",
    )

    model_config = {"extra": "forbid"}


class ExplainResponse(BaseModel):
    """Response from the explain endpoint.

    Attributes:
        sql: Generated SQL query
        metrics: Metrics that will be queried
        dimensions: Dimensions used for grouping
    """

    sql: str = Field(..., description="Generated SQL query")
    metrics: list[str] = Field(..., description="Metrics in the query")
    dimensions: list[str] = Field(
        default_factory=list,
        description="Dimensions used for grouping",
    )

    model_config = {"extra": "forbid"}


def create_semantic_router(
    get_session: Callable[..., AsyncGenerator[AsyncSession, None]],
    semantic_engine: SemanticEngine,
    prefix: str = "/semantic",
    tags: Sequence[str] | None = None,
) -> APIRouter:
    """Create semantic layer router with metric query endpoints.

    Creates an APIRouter with endpoints for querying metrics, listing
    available metrics/dimensions, and explaining queries. The router
    uses the provided SemanticEngine for SQL generation and the session
    for query execution.

    Warning:
        Query endpoints should be rate-limited to prevent abuse.
        Filter expressions use SQL-like syntax - validate input
        at the application level.

    Args:
        get_session: FastAPI dependency function that yields AsyncSession
        semantic_engine: Configured SemanticEngine instance
        prefix: URL prefix for semantic endpoints (default: "/semantic")
        tags: OpenAPI tags for the router (default: ["semantic"])

    Returns:
        Configured APIRouter with semantic layer endpoints

    Endpoints:
        GET  /metrics           - List available metrics
        GET  /dimensions        - List available dimensions
        POST /query             - Execute metric query
        POST /explain           - Get SQL without executing

    Example:
        >>> from pattern_stack.atoms.semantic import SemanticEngine
        >>> from my_app.database import Base, get_db
        >>>
        >>> engine = SemanticEngine(Base, database_url="postgresql://...")
        >>> router = create_semantic_router(
        ...     get_session=get_db,
        ...     semantic_engine=engine,
        ...     prefix="/api/v1/semantic",
        ...     tags=["analytics"],
        ... )
        >>> app.include_router(router)
    """
    tag_list: list[Any] = list(tags) if tags else ["semantic"]
    router = APIRouter(prefix=prefix, tags=tag_list)

    @router.get(
        "/metrics",
        response_model=list[MetricDefinition],
        summary="List available metrics",
        description="Get all metrics discovered from semantic model definitions.",
        responses={
            200: {"description": "List of available metrics"},
            503: {"description": "MetricFlow not available"},
        },
    )
    async def list_metrics() -> list[MetricDefinition]:
        """List all available metrics from semantic models."""
        if not is_metricflow_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MetricFlow is not installed. Install with: pip install 'pattern-stack[semantic]'",
            )

        try:
            return semantic_engine.list_metrics()
        except MetricFlowNotAvailableError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(e),
            ) from e

    @router.get(
        "/dimensions",
        response_model=list[DimensionDefinition],
        summary="List available dimensions",
        description="Get all dimensions, optionally filtered by metrics.",
        responses={
            200: {"description": "List of available dimensions"},
            503: {"description": "MetricFlow not available"},
        },
    )
    async def list_dimensions(
        metrics: Annotated[
            list[str] | None,
            Query(description="Filter dimensions by these metrics"),
        ] = None,
    ) -> list[DimensionDefinition]:
        """List dimensions, optionally filtered by metrics."""
        if not is_metricflow_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MetricFlow is not installed. Install with: pip install 'pattern-stack[semantic]'",
            )

        try:
            return semantic_engine.list_dimensions(metrics)
        except MetricFlowNotAvailableError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(e),
            ) from e

    @router.post(
        "/query",
        response_model=MetricResult,
        summary="Execute metric query",
        description="Execute a semantic layer query and return results.",
        responses={
            200: {"description": "Query results"},
            400: {"description": "Invalid query"},
            503: {"description": "MetricFlow not available"},
        },
    )
    async def query_metrics(
        request: QueryRequest,
        db: Annotated[AsyncSession, Depends(get_session)],
    ) -> MetricResult:
        """Execute a metric query."""
        if not is_metricflow_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MetricFlow is not installed. Install with: pip install 'pattern-stack[semantic]'",
            )

        try:
            entity = ReportingEntity(db, semantic_engine)
            return await entity.query(
                metrics=request.metrics,
                group_by=request.group_by,
                filters=request.filters,
                order_by=request.order_by,
                limit=request.limit,
            )
        except MetricFlowNotAvailableError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(e),
            ) from e
        except Exception as e:
            # Log the error for debugging
            import logging

            logging.getLogger(__name__).exception("Semantic query failed")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Query failed: {e!s}",
            ) from e

    @router.post(
        "/explain",
        response_model=ExplainResponse,
        summary="Explain query",
        description="Get the SQL that would be executed without running the query.",
        responses={
            200: {"description": "Query explanation with SQL"},
            400: {"description": "Invalid query"},
            503: {"description": "MetricFlow not available"},
        },
    )
    async def explain_query(request: QueryRequest) -> ExplainResponse:
        """Get the SQL that would be executed without running it."""
        if not is_metricflow_available():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MetricFlow is not installed. Install with: pip install 'pattern-stack[semantic]'",
            )

        try:
            query = MetricQuery(
                metrics=request.metrics,
                group_by=request.group_by,
                filters=request.filters,
                order_by=request.order_by,
                limit=request.limit,
            )
            sql = semantic_engine.explain(query)

            return ExplainResponse(
                sql=sql,
                metrics=request.metrics,
                dimensions=request.group_by or [],
            )
        except MetricFlowNotAvailableError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(e),
            ) from e
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Explain failed: {e!s}",
            ) from e

    return router


__all__ = ["ExplainResponse", "QueryRequest", "create_semantic_router"]
