"""Query types for the semantic layer.

These types define the query interface and are independent of MetricFlow,
allowing them to be used even without the MetricFlow dependency.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - Required at runtime for Pydantic
from typing import Any

from pydantic import BaseModel, Field


class MetricQuery(BaseModel):
    """Request to query metrics from the semantic layer.

    Example:
        query = MetricQuery(
            metrics=["total_revenue", "order_count"],
            group_by=["customer__region", "order_date__month"],
            filters=["order_date >= '2024-01-01'"],
            order_by=["-total_revenue"],
            limit=100,
        )
    """

    metrics: list[str] = Field(
        ...,
        description="Names of metrics to query",
        min_length=1,
    )
    group_by: list[str] | None = Field(
        default=None,
        description="Dimensions to group by (uses dunder syntax: entity__dimension)",
    )
    filters: list[str] | None = Field(
        default=None,
        description="SQL-style filter expressions",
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
    )
    limit: int | None = Field(
        default=None,
        description="Maximum number of rows to return",
        gt=0,
    )

    model_config = {"extra": "forbid"}


class MetricResult(BaseModel):
    """Result from a semantic layer query.

    Contains the data rows and the SQL that was generated.
    """

    data: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Query result rows",
    )
    sql: str = Field(
        default="",
        description="Generated SQL query",
    )
    columns: list[str] = Field(
        default_factory=list,
        description="Column names in result order",
    )
    row_count: int = Field(
        default=0,
        description="Number of rows returned",
    )

    model_config = {"extra": "forbid"}


class MetricDefinition(BaseModel):
    """Metadata about an available metric."""

    name: str
    description: str | None = None
    type: str  # simple, derived, ratio, cumulative, conversion
    dimensions: list[str] = Field(default_factory=list)


class DimensionDefinition(BaseModel):
    """Metadata about an available dimension."""

    name: str
    description: str | None = None
    type: str  # categorical, time
    entity_path: list[str] = Field(default_factory=list)
