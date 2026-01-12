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
"""

from __future__ import annotations

import logging
import re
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
    2. Uses SemanticEngine to generate optimized SQL
    3. Executes the SQL via SQLAlchemy
    4. Returns structured results with type conversion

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

    Note:
        Filters use SQL-style expressions. Be careful with user input -
        validate and sanitize before passing to avoid SQL injection.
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
    ) -> MetricResult:
        """Execute a metric query.

        Generates SQL via MetricFlow and executes via SQLAlchemy.

        Args:
            metrics: List of metric names to query (e.g., ["amount", "count"])
            group_by: List of dimensions to group by using dunder syntax
                (e.g., ["transaction_date__month", "customer__region"])
            filters: SQL-style filter expressions
                (e.g., ["category_id = 'abc'", "amount > 100"])
            order_by: Columns to order by, prefix with - for descending
                (e.g., ["amount", "-transaction_date"])
            limit: Maximum number of rows to return

        Returns:
            MetricResult containing:
            - data: List of row dictionaries
            - sql: Generated SQL query
            - columns: Column names in result order
            - row_count: Number of rows returned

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

        # Generate SQL via SemanticEngine
        sql = self._engine.explain(mf_query)

        # Apply additional filters if MetricFlow didn't handle them
        # (MetricFlow's filter syntax can be complex)
        if filters and not self._filters_in_sql(sql, filters):
            sql = self._apply_filters(sql, filters)

        # Apply custom ordering if needed
        if order_by and not self._ordering_in_sql(sql, order_by):
            sql = self._apply_ordering(sql, order_by)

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

        Returns:
            Generated SQL query string
        """
        mf_query = MetricQuery(
            metrics=metrics,
            group_by=group_by,
            filters=filters,
            order_by=order_by,
            limit=limit,
        )

        sql = self._engine.explain(mf_query)

        # Apply post-processing for filters/ordering
        if filters:
            sql = self._apply_filters(sql, filters)
        if order_by:
            sql = self._apply_ordering(sql, order_by)

        return sql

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

    @staticmethod
    def _filters_in_sql(sql: str, filters: list[str]) -> bool:
        """Check if filters are already present in the SQL.

        Args:
            sql: Generated SQL query
            filters: Filter expressions

        Returns:
            True if all filters appear to be in the SQL
        """
        sql_upper = sql.upper()
        return "WHERE" in sql_upper and all(
            any(part.upper() in sql_upper for part in f.split())
            for f in filters
        )

    @staticmethod
    def _ordering_in_sql(sql: str, order_by: list[str]) -> bool:
        """Check if ordering is already present in the SQL.

        Args:
            sql: Generated SQL query
            order_by: Ordering columns

        Returns:
            True if ORDER BY clause exists
        """
        return "ORDER BY" in sql.upper()

    @staticmethod
    def _apply_filters(sql: str, filters: list[str]) -> str:
        """Apply filters to generated SQL.

        Wraps the SQL in a subquery and applies WHERE clause.
        This is a workaround for complex MetricFlow filter syntax.

        Args:
            sql: Original SQL query
            filters: Filter expressions to apply

        Returns:
            SQL with filters applied
        """
        if not filters:
            return sql

        where_clause = " AND ".join(filters)
        return f"SELECT * FROM ({sql}) AS subq WHERE {where_clause}"

    @staticmethod
    def _apply_ordering(sql: str, order_by: list[str]) -> str:
        """Apply ordering to generated SQL.

        Handles both ascending (column) and descending (-column) syntax.

        Args:
            sql: Original SQL query
            order_by: Ordering columns (prefix with - for desc)

        Returns:
            SQL with ORDER BY applied
        """
        if not order_by:
            return sql

        order_clauses = []
        for col in order_by:
            if col.startswith("-"):
                order_clauses.append(f"{col[1:]} DESC")
            else:
                order_clauses.append(f"{col} ASC")

        order_clause = ", ".join(order_clauses)

        # Check if SQL already has ORDER BY
        if "ORDER BY" in sql.upper():
            # Replace existing ORDER BY
            sql = re.sub(
                r"ORDER BY[^)]+",
                f"ORDER BY {order_clause}",
                sql,
                flags=re.IGNORECASE,
            )
        else:
            sql = f"{sql} ORDER BY {order_clause}"

        return sql


__all__ = ["ReportingEntity"]
