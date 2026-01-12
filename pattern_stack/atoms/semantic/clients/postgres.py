"""PostgreSQL SQL client for MetricFlow semantic layer.

This module provides a PostgreSQL-compatible SQL client that satisfies
MetricFlow's SqlClient protocol. It handles PostgreSQL-specific SQL rendering
while delegating actual query execution to SQLAlchemy.

Usage:
    from pattern_stack.atoms.semantic.clients import PostgresSqlClient

    # Create client (used internally by SemanticEngine)
    client = PostgresSqlClient()

    # Access SQL engine type
    client.sql_engine_type  # SqlEngine.POSTGRES

    # Render bind parameters
    client.render_bind_parameter_key("user_id")  # ":user_id"
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pattern_stack.atoms.semantic._metricflow import require_metricflow
from pattern_stack.atoms.semantic.clients.base import SqlClientBase

if TYPE_CHECKING:
    from metricflow.data_table.mf_table import MetricFlowDataTable
    from metricflow_semantics.sql.sql_bind_parameters import SqlBindParameterSet


class PostgresSqlClient(SqlClientBase):
    """PostgreSQL client satisfying MetricFlow's SqlClient protocol.

    This client is used for SQL generation and rendering only. Actual query
    execution is performed via SQLAlchemy in the ReportingEntity class.

    The client provides:
    - PostgreSQL dialect identification
    - SQL plan rendering with PostgreSQL syntax
    - Named bind parameter formatting (:param style)

    Example:
        from pattern_stack.atoms.semantic.clients import PostgresSqlClient
        from pattern_stack.atoms.semantic import SemanticEngine

        # Client is created internally by SemanticEngine
        engine = SemanticEngine(Base, database_url="postgresql://...")

        # For advanced use cases, create directly
        client = PostgresSqlClient()
        sql_engine = client.sql_engine_type  # SqlEngine.POSTGRES

    Note:
        Requires MetricFlow to be installed. Import will fail gracefully
        if MetricFlow is not available.
    """

    def __init__(self) -> None:
        """Initialize the PostgreSQL SQL client.

        Raises:
            MetricFlowNotAvailableError: If MetricFlow is not installed.
        """
        require_metricflow()

        # Import Postgres-specific components
        # Handle different MetricFlow versions where import paths may vary
        self._sql_engine = self._get_sql_engine()
        self._renderer = self._get_renderer()

    @staticmethod
    def _get_sql_engine() -> Any:
        """Get the SQL engine type, handling different MetricFlow versions."""
        import importlib.util

        # Try multiple import paths for SqlEngine (varies by version)
        # Use importlib to avoid mypy static analysis issues
        if importlib.util.find_spec("metricflow.sql.render.sql_plan_renderer"):
            try:
                import metricflow.sql.render.sql_plan_renderer as renderer_module

                if hasattr(renderer_module, "SqlEngine"):
                    return renderer_module.SqlEngine.POSTGRES  # type: ignore[attr-defined]
            except (ImportError, AttributeError):
                pass

        if importlib.util.find_spec("metricflow.sql.sql_exprs"):
            try:
                import metricflow.sql.sql_exprs as exprs_module

                if hasattr(exprs_module, "SqlDialect"):
                    return exprs_module.SqlDialect.POSTGRESQL  # type: ignore[attr-defined]
            except (ImportError, AttributeError):
                pass

        # Fallback: return string identifier for compatibility
        return "postgres"

    @staticmethod
    def _get_renderer() -> Any:
        """Get the SQL plan renderer, handling different MetricFlow versions."""
        import importlib.util

        if importlib.util.find_spec("metricflow.sql.render.postgres"):
            try:
                import metricflow.sql.render.postgres as pg_module

                if hasattr(pg_module, "PostgresSQLSqlPlanRenderer"):
                    return pg_module.PostgresSQLSqlPlanRenderer()  # type: ignore[attr-defined]
            except (ImportError, AttributeError):
                pass

        # Return None if renderer not available
        return None

    @property
    def sql_engine_type(self) -> Any:
        """Return the PostgreSQL SQL engine type.

        Returns:
            SqlEngine.POSTGRES
        """
        return self._sql_engine

    @property
    def sql_plan_renderer(self) -> Any:
        """Return the PostgreSQL SQL plan renderer.

        Returns:
            PostgresSQLSqlPlanRenderer instance for rendering SQL.
        """
        return self._renderer

    def render_bind_parameter_key(self, bind_parameter_key: str) -> str:
        """Render a bind parameter key for PostgreSQL syntax.

        PostgreSQL uses named parameters with colon prefix.

        Args:
            bind_parameter_key: The parameter name

        Returns:
            Parameter formatted as ":name"

        Example:
            >>> client.render_bind_parameter_key("user_id")
            ":user_id"
        """
        return f":{bind_parameter_key}"

    def execute(
        self,
        stmt: str,
        sql_bind_parameter_set: SqlBindParameterSet | None = None,
    ) -> None:
        """Execute a SQL statement without returning results.

        Not implemented - use SQLAlchemy for execution.

        Raises:
            NotImplementedError: Always.
        """
        raise NotImplementedError(
            "Use SQLAlchemy for query execution. "
            "This client is for SQL generation only."
        )

    def dry_run(
        self,
        stmt: str,
        sql_bind_parameter_set: SqlBindParameterSet | None = None,
    ) -> None:
        """Perform a dry run of a SQL statement.

        No-op for validation purposes.
        """

    def query(
        self,
        stmt: str,
        sql_bind_parameter_set: SqlBindParameterSet | None = None,
    ) -> MetricFlowDataTable:
        """Execute a query and return results.

        Not implemented - use SQLAlchemy for execution.

        Raises:
            NotImplementedError: Always.
        """
        raise NotImplementedError(
            "Use SQLAlchemy for query execution. "
            "This client is for SQL generation only."
        )

    def close(self) -> None:
        """Close any open connections.

        No-op as SQLAlchemy manages connections.
        """
