"""Base SQL client interface for semantic layer queries.

This module defines the abstract base class for SQL clients that satisfy
MetricFlow's SqlClient protocol. Implementations provide database-specific
SQL rendering while delegating actual execution to SQLAlchemy.

The client is used for:
1. SQL dialect selection (Postgres, DuckDB, Snowflake, etc.)
2. SQL plan rendering (converting MetricFlow's query plan to SQL)
3. Bind parameter formatting

Actual query execution is NOT performed by these clients - that's handled
by SQLAlchemy in the ReportingEntity class.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from metricflow.data_table.mf_table import MetricFlowDataTable
    from metricflow_semantics.sql.sql_bind_parameters import SqlBindParameterSet


class SqlClientBase(ABC):
    """Abstract base for MetricFlow-compatible SQL clients.

    Implementations must satisfy MetricFlow's SqlClient protocol by providing:
    - sql_engine_type: Database dialect identifier
    - sql_plan_renderer: SQL generation from query plans
    - Bind parameter key rendering

    Execution methods (execute, query) raise NotImplementedError as we use
    SQLAlchemy for actual query execution.

    Example:
        class MySqlClient(SqlClientBase):
            @property
            def sql_engine_type(self) -> SqlEngine:
                return SqlEngine.POSTGRES

            @property
            def sql_plan_renderer(self) -> PostgresSQLSqlPlanRenderer:
                return PostgresSQLSqlPlanRenderer()

            def render_bind_parameter_key(self, key: str) -> str:
                return f":{key}"
    """

    @property
    @abstractmethod
    def sql_engine_type(self) -> Any:
        """Return the SQL engine type enum value.

        Returns:
            SqlEngine enum value (e.g., SqlEngine.POSTGRES)
        """
        ...

    @property
    @abstractmethod
    def sql_plan_renderer(self) -> Any:
        """Return the SQL plan renderer for this database.

        Returns:
            Database-specific SqlPlanRenderer instance
        """
        ...

    @abstractmethod
    def render_bind_parameter_key(self, bind_parameter_key: str) -> str:
        """Render a bind parameter key for this database's syntax.

        Args:
            bind_parameter_key: The parameter name

        Returns:
            Formatted parameter placeholder (e.g., ":name" for Postgres)
        """
        ...

    def execute(
        self,
        stmt: str,
        sql_bind_parameter_set: SqlBindParameterSet | None = None,
    ) -> None:
        """Execute a SQL statement without returning results.

        This is not implemented - use SQLAlchemy for execution.

        Raises:
            NotImplementedError: Always, as we use SQLAlchemy for execution.
        """
        raise NotImplementedError(
            "SQL execution is handled by SQLAlchemy, not the MetricFlow client. "
            "Use ReportingEntity.query() for metric queries."
        )

    def dry_run(
        self,
        stmt: str,
        sql_bind_parameter_set: SqlBindParameterSet | None = None,
    ) -> None:
        """Perform a dry run of a SQL statement.

        For validation purposes - no actual execution.
        Default implementation is a no-op. Subclasses may override
        for database-specific validation.
        """
        # No-op for dry run validation - intentionally empty
        _ = stmt, sql_bind_parameter_set

    def query(
        self,
        stmt: str,
        sql_bind_parameter_set: SqlBindParameterSet | None = None,
    ) -> MetricFlowDataTable:
        """Execute a query and return results.

        This is not implemented - use SQLAlchemy for execution.

        Raises:
            NotImplementedError: Always, as we use SQLAlchemy for execution.
        """
        raise NotImplementedError(
            "SQL execution is handled by SQLAlchemy, not the MetricFlow client. "
            "Use ReportingEntity.query() for metric queries."
        )

    def close(self) -> None:
        """Close any open connections.

        No-op for this implementation as SQLAlchemy manages connections.
        Subclasses may override if cleanup is needed.
        """
        # Intentionally empty - SQLAlchemy manages connections
        return
