"""ReportingEntity - Framework-level semantic query interface.

This module provides a domain aggregate for semantic layer reporting,
offering a clean interface for querying metrics via MetricFlow with
SQLAlchemy execution.

Usage:
    from pattern_stack.atoms.semantic import SemanticEngine, ReportingEntity

    # In your application
    engine = SemanticEngine(Base, database_url="postgresql://...")

    # In your entity/service
    class BudgetEntity:
        def __init__(self, db: AsyncSession):
            self.reporting = ReportingEntity(db, engine)

        async def get_spending_by_category(self, budget_id: UUID):
            return await self.reporting.query(
                metrics=["total_spending"],
                group_by=["category__name"],
                filters=[f"budget_id = '{budget_id}'"],
            )

Security:
    Filters are validated against known dimensions before being passed
    to MetricFlow. The SemanticEngine converts string filters to structured
    PydanticWhereFilter objects, letting MetricFlow handle safe SQL generation.
    This prevents SQL injection attacks.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from pattern_stack.atoms.semantic.query import MetricQuery, MetricResult

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from pattern_stack.atoms.semantic.engine import SemanticEngine

logger = logging.getLogger(__name__)


class ReportingEntity:
    """Domain aggregate for semantic layer reporting.

    Provides a clean interface for querying metrics using MetricFlow for
    SQL generation and SQLAlchemy for execution. This is the "auto-generated
    layer" that other entities (like BudgetEntity) use to implement
    domain-specific convenience methods.

    The entity:
    1. Accepts metric queries with dimensions and filters
    2. Uses SemanticEngine to generate optimized SQL (with filter validation)
    3. Executes the SQL via SQLAlchemy
    4. Returns structured results with type conversion

    Security:
        Filter expressions are validated by SemanticEngine to ensure they
        only reference known dimensions. Filters are converted to MetricFlow's
        structured PydanticWhereFilter objects, which safely generate SQL.
        This prevents SQL injection attacks.

    Args:
        db: SQLAlchemy async session for query execution
        engine: Configured SemanticEngine instance

    Example:
        # Basic usage
        reporting = ReportingEntity(db_session, semantic_engine)

        result = await reporting.query(
            metrics=["amount", "transaction_count"],
            group_by=["transaction_date__month", "category_id"],
            filters=["budget_owner_type = 'shared'"],
            order_by=["-amount"],
            limit=10,
        )

        for row in result.data:
            print(f"{row['category_id']}: {row['amount']}")

        # Explain query without executing
        sql = await reporting.explain(
            metrics=["amount"],
            group_by=["category_id"],
        )
        print(sql)
    """

    def __init__(
        self,
        db: AsyncSession,
        engine: SemanticEngine,
    ) -> None:
        """Initialize the ReportingEntity.

        Args:
            db: SQLAlchemy async session for query execution
            engine: Configured SemanticEngine instance
        """
        self.db = db
        self._engine = engine

    async def query(
        self,
        metrics: list[str],
        group_by: list[str] | None = None,
        filters: list[str] | None = None,
        order_by: list[str] | None = None,
        limit: int | None = None,
        *,
        validate_filters: bool = True,
    ) -> MetricResult:
        """Execute a metric query.

        Generates SQL via MetricFlow and executes via SQLAlchemy.
        Filters are validated and converted to safe structured objects.

        Args:
            metrics: List of metric names to query (e.g., ["amount", "count"])
            group_by: List of dimensions to group by using dunder syntax
                (e.g., ["transaction_date__month", "customer__region"])
            filters: SQL-style filter expressions
                (e.g., ["category_id = 'abc'", "amount > 100"])
            order_by: Columns to order by, prefix with - for descending
                (e.g., ["amount", "-transaction_date"])
            limit: Maximum number of rows to return
            validate_filters: If True (default), validate filter references
                against known dimensions before executing

        Returns:
            MetricResult containing:
            - data: List of row dictionaries
            - sql: Generated SQL query
            - columns: Column names in result order
            - row_count: Number of rows returned

        Raises:
            FilterValidationError: If validate_filters=True and filters
                reference unknown dimensions

        Example:
            result = await reporting.query(
                metrics=["total_revenue"],
                group_by=["customer__region", "order_date__quarter"],
                filters=["order_status = 'completed'"],
                order_by=["-total_revenue"],
                limit=100,
            )
        """
        from sqlalchemy import text

        # Build MetricFlow query
        mf_query = MetricQuery(
            metrics=metrics,
            group_by=group_by,
            filters=filters,
            order_by=order_by,
            limit=limit,
        )

        # Generate SQL via SemanticEngine (handles filter validation & conversion)
        sql = self._engine.explain(mf_query, validate_filters=validate_filters)

        logger.debug("Executing semantic query: %s", sql)

        # Execute via SQLAlchemy
        result = await self.db.execute(text(sql))
        rows = result.fetchall()
        columns = list(result.keys())

        # Convert to list of dicts with type handling
        data = self._rows_to_dicts(rows, columns)

        return MetricResult(
            data=data,
            sql=sql,
            columns=columns,
            row_count=len(data),
        )

    async def explain(
        self,
        metrics: list[str],
        group_by: list[str] | None = None,
        filters: list[str] | None = None,
        order_by: list[str] | None = None,
        limit: int | None = None,
        *,
        validate_filters: bool = True,
    ) -> str:
        """Generate SQL without executing.

        Useful for debugging, query optimization, and understanding
        what queries will be run.

        Args:
            metrics: Metric names to query
            group_by: Dimensions to group by
            filters: Filter expressions
            order_by: Ordering columns
            limit: Row limit
            validate_filters: If True (default), validate filter references

        Returns:
            Generated SQL query string

        Raises:
            FilterValidationError: If validate_filters=True and filters
                reference unknown dimensions
        """
        mf_query = MetricQuery(
            metrics=metrics,
            group_by=group_by,
            filters=filters,
            order_by=order_by,
            limit=limit,
        )

        return self._engine.explain(mf_query, validate_filters=validate_filters)

    @staticmethod
    def _rows_to_dicts(
        rows: Sequence[Any],
        columns: list[str],
    ) -> list[dict[str, Any]]:
        """Convert database rows to dictionaries with type handling.

        Handles special types like Decimal for JSON serialization.

        Args:
            rows: Database result rows
            columns: Column names

        Returns:
            List of row dictionaries
        """
        data = []
        for row in rows:
            row_dict: dict[str, Any] = {}
            for col, val in zip(columns, row, strict=True):
                if isinstance(val, Decimal):
                    # Convert Decimal to float for JSON serialization
                    row_dict[col] = float(val)
                else:
                    row_dict[col] = val
            data.append(row_dict)
        return data


__all__ = ["ReportingEntity"]
