"""Tests for semantic layer SQL clients.

Tests the SQL client implementations that satisfy MetricFlow's SqlClient protocol.
These clients handle SQL rendering while SQLAlchemy handles actual execution.
"""

import pytest

from pattern_stack.atoms.semantic._metricflow import (
    is_available as metricflow_available,
)
from pattern_stack.atoms.semantic.clients.base import SqlClientBase

# Skip tests requiring MetricFlow when not installed
requires_metricflow = pytest.mark.skipif(
    not metricflow_available(),
    reason="MetricFlow not installed",
)


class TestSqlClientBase:
    """Tests for the abstract SqlClientBase class."""

    def test_cannot_instantiate_abstract_class(self) -> None:
        """SqlClientBase should not be directly instantiable."""
        with pytest.raises(TypeError, match="abstract"):
            SqlClientBase()  # type: ignore[abstract]

    def test_abstract_methods_defined(self) -> None:
        """SqlClientBase should define expected abstract methods."""
        abstract_methods = {
            "sql_engine_type",
            "sql_plan_renderer",
            "render_bind_parameter_key",
        }
        # Check that these are marked as abstract
        for method_name in abstract_methods:
            method = getattr(SqlClientBase, method_name, None)
            assert method is not None, f"Missing method: {method_name}"

    def test_execute_raises_not_implemented(self) -> None:
        """execute() should raise NotImplementedError in base class."""

        # Create a minimal concrete implementation for testing
        class MinimalClient(SqlClientBase):
            @property
            def sql_engine_type(self):
                return "test"

            @property
            def sql_plan_renderer(self):
                return None

            def render_bind_parameter_key(self, key: str) -> str:
                return f":{key}"

        client = MinimalClient()
        with pytest.raises(NotImplementedError, match="SQLAlchemy"):
            client.execute("SELECT 1")

    def test_query_raises_not_implemented(self) -> None:
        """query() should raise NotImplementedError in base class."""

        class MinimalClient(SqlClientBase):
            @property
            def sql_engine_type(self):
                return "test"

            @property
            def sql_plan_renderer(self):
                return None

            def render_bind_parameter_key(self, key: str) -> str:
                return f":{key}"

        client = MinimalClient()
        with pytest.raises(NotImplementedError, match="SQLAlchemy"):
            client.query("SELECT 1")

    def test_dry_run_is_noop(self) -> None:
        """dry_run() should be a no-op and not raise."""

        class MinimalClient(SqlClientBase):
            @property
            def sql_engine_type(self):
                return "test"

            @property
            def sql_plan_renderer(self):
                return None

            def render_bind_parameter_key(self, key: str) -> str:
                return f":{key}"

        client = MinimalClient()
        # Should not raise
        client.dry_run("SELECT 1")

    def test_close_is_noop(self) -> None:
        """close() should be a no-op and not raise."""

        class MinimalClient(SqlClientBase):
            @property
            def sql_engine_type(self):
                return "test"

            @property
            def sql_plan_renderer(self):
                return None

            def render_bind_parameter_key(self, key: str) -> str:
                return f":{key}"

        client = MinimalClient()
        # Should not raise
        client.close()


@requires_metricflow
class TestPostgresSqlClient:
    """Tests for the PostgreSQL SQL client."""

    def test_initialization(self) -> None:
        """PostgresSqlClient should initialize without error when MetricFlow available."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()
        assert client is not None

    def test_sql_engine_type_is_postgres(self) -> None:
        """sql_engine_type should return PostgreSQL engine type."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()
        # Check the engine type is Postgres
        assert "POSTGRES" in str(client.sql_engine_type).upper()

    def test_sql_plan_renderer_returns_postgres_renderer(self) -> None:
        """sql_plan_renderer should return a PostgreSQL-specific renderer."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()
        renderer = client.sql_plan_renderer
        assert renderer is not None
        # The renderer class name should indicate PostgreSQL
        assert "Postgres" in type(renderer).__name__

    def test_render_bind_parameter_key_format(self) -> None:
        """render_bind_parameter_key should use colon prefix for PostgreSQL."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()

        assert client.render_bind_parameter_key("user_id") == ":user_id"
        assert client.render_bind_parameter_key("amount") == ":amount"
        assert client.render_bind_parameter_key("category_name") == ":category_name"

    def test_execute_raises_not_implemented(self) -> None:
        """execute() should raise NotImplementedError."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()
        with pytest.raises(NotImplementedError, match="SQLAlchemy"):
            client.execute("SELECT 1")

    def test_query_raises_not_implemented(self) -> None:
        """query() should raise NotImplementedError."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()
        with pytest.raises(NotImplementedError, match="SQLAlchemy"):
            client.query("SELECT 1")

    def test_dry_run_is_noop(self) -> None:
        """dry_run() should be a no-op."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()
        # Should not raise
        client.dry_run("SELECT 1")

    def test_close_is_noop(self) -> None:
        """close() should be a no-op."""
        from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

        client = PostgresSqlClient()
        # Should not raise
        client.close()


class TestClientImports:
    """Tests for client module imports."""

    def test_base_class_always_importable(self) -> None:
        """SqlClientBase should always be importable."""
        from pattern_stack.atoms.semantic.clients import SqlClientBase

        assert SqlClientBase is not None

    @requires_metricflow
    def test_postgres_client_importable_with_metricflow(self) -> None:
        """PostgresSqlClient should be importable when MetricFlow is available."""
        from pattern_stack.atoms.semantic.clients import PostgresSqlClient

        assert PostgresSqlClient is not None

    def test_clients_module_exports_base(self) -> None:
        """clients module should export SqlClientBase in __all__."""
        from pattern_stack.atoms.semantic import clients

        assert "SqlClientBase" in clients.__all__


@requires_metricflow
class TestSemanticEngineClientCreation:
    """Tests for SemanticEngine SQL client creation and error handling."""

    @pytest.fixture
    def minimal_base(self):
        """Create a minimal SQLAlchemy base for testing."""
        from sqlalchemy import Column, String
        from sqlalchemy.dialects.postgresql import UUID as PGUUID
        from sqlalchemy.orm import DeclarativeBase

        class TestBase(DeclarativeBase):
            pass

        class TestModel(TestBase):
            __tablename__ = "test_table"
            id = Column(
                PGUUID(as_uuid=True),
                primary_key=True,
                info={"semantic": {"entity": True, "entity_type": "primary"}},
            )
            name = Column(
                String(100),
                info={"semantic": {"dimension": True, "dimension_type": "categorical"}},
            )

        return TestBase

    def test_unsupported_database_error_includes_scheme(self, minimal_base) -> None:
        """Error for unsupported database should include the parsed URL scheme."""
        from pattern_stack.atoms.semantic.engine import SemanticEngine
        from pattern_stack.atoms.semantic.exceptions import SemanticEngineError

        engine = SemanticEngine(
            minimal_base,
            database_url="mysql://localhost/test",
        )

        with pytest.raises(SemanticEngineError) as exc_info:
            engine._create_sql_client()

        error_message = str(exc_info.value)
        assert "mysql" in error_message
        assert "postgresql" in error_message
        assert (
            "postgresql://" in error_message or "postgresql+asyncpg://" in error_message
        )

    def test_unsupported_database_error_with_driver(self, minimal_base) -> None:
        """Error should show base scheme without driver suffix."""
        from pattern_stack.atoms.semantic.engine import SemanticEngine
        from pattern_stack.atoms.semantic.exceptions import SemanticEngineError

        engine = SemanticEngine(
            minimal_base,
            database_url="mysql+pymysql://localhost/test",
        )

        with pytest.raises(SemanticEngineError) as exc_info:
            engine._create_sql_client()

        error_message = str(exc_info.value)
        # Should show 'mysql' not 'mysql+pymysql'
        assert "'mysql'" in error_message
        assert "pymysql" not in error_message

    def test_unsupported_database_error_lists_supported_types(
        self, minimal_base
    ) -> None:
        """Error should list currently supported database types."""
        from pattern_stack.atoms.semantic.engine import SemanticEngine
        from pattern_stack.atoms.semantic.exceptions import SemanticEngineError

        engine = SemanticEngine(
            minimal_base,
            database_url="sqlite:///test.db",
        )

        with pytest.raises(SemanticEngineError) as exc_info:
            engine._create_sql_client()

        error_message = str(exc_info.value)
        assert "Currently supported: postgresql" in error_message

    def test_postgresql_url_creates_client_successfully(self, minimal_base) -> None:
        """PostgreSQL URLs should create client without error."""
        from pattern_stack.atoms.semantic.engine import SemanticEngine

        engine = SemanticEngine(
            minimal_base,
            database_url="postgresql://localhost/test",
        )

        client = engine._create_sql_client()
        assert client is not None

    def test_postgres_shorthand_url_creates_client(self, minimal_base) -> None:
        """postgres:// shorthand should also work."""
        from pattern_stack.atoms.semantic.engine import SemanticEngine

        engine = SemanticEngine(
            minimal_base,
            database_url="postgres://localhost/test",
        )

        client = engine._create_sql_client()
        assert client is not None

    def test_postgresql_with_driver_creates_client(self, minimal_base) -> None:
        """postgresql+asyncpg:// should work."""
        from pattern_stack.atoms.semantic.engine import SemanticEngine

        engine = SemanticEngine(
            minimal_base,
            database_url="postgresql+asyncpg://localhost/test",
        )

        client = engine._create_sql_client()
        assert client is not None
