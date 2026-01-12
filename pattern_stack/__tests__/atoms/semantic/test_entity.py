"""Tests for ReportingEntity semantic layer interface.

Tests the ReportingEntity class which provides a clean interface for
querying metrics via MetricFlow with SQLAlchemy execution.
"""

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.semantic.entity import ReportingEntity
from pattern_stack.atoms.semantic.query import MetricResult


class TestReportingEntityInit:
    """Tests for ReportingEntity initialization."""

    def test_init_stores_db_session(self) -> None:
        """ReportingEntity should store the database session."""
        mock_db = MagicMock()
        mock_engine = MagicMock()

        entity = ReportingEntity(mock_db, mock_engine)

        assert entity.db is mock_db

    def test_init_stores_engine(self) -> None:
        """ReportingEntity should store the semantic engine."""
        mock_db = MagicMock()
        mock_engine = MagicMock()

        entity = ReportingEntity(mock_db, mock_engine)

        assert entity._engine is mock_engine


class TestReportingEntityQuery:
    """Tests for ReportingEntity.query() method."""

    @pytest.fixture
    def mock_db(self) -> AsyncMock:
        """Create a mock async database session."""
        mock = AsyncMock()
        # Mock execute result
        mock_result = MagicMock()
        mock_result.fetchall.return_value = [
            (100.50, "category_a"),
            (200.75, "category_b"),
        ]
        mock_result.keys.return_value = ["amount", "category"]
        mock.execute.return_value = mock_result
        return mock

    @pytest.fixture
    def mock_engine(self) -> MagicMock:
        """Create a mock semantic engine."""
        mock = MagicMock()
        mock.explain.return_value = (
            "SELECT amount, category FROM metrics GROUP BY category"
        )
        return mock

    @pytest.mark.asyncio
    async def test_query_returns_metric_result(
        self, mock_db: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """query() should return a MetricResult."""
        entity = ReportingEntity(mock_db, mock_engine)

        result = await entity.query(metrics=["amount"])

        assert isinstance(result, MetricResult)

    @pytest.mark.asyncio
    async def test_query_calls_engine_explain(
        self, mock_db: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """query() should use engine.explain() to generate SQL."""
        entity = ReportingEntity(mock_db, mock_engine)

        await entity.query(
            metrics=["amount"],
            group_by=["category"],
        )

        mock_engine.explain.assert_called_once()

    @pytest.mark.asyncio
    async def test_query_executes_sql_via_session(
        self, mock_db: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """query() should execute generated SQL via database session."""
        entity = ReportingEntity(mock_db, mock_engine)

        await entity.query(metrics=["amount"])

        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_query_result_contains_data(
        self, mock_db: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """query() result should contain data rows as dicts."""
        entity = ReportingEntity(mock_db, mock_engine)

        result = await entity.query(metrics=["amount"])

        assert len(result.data) == 2
        assert result.data[0]["amount"] == 100.50
        assert result.data[0]["category"] == "category_a"

    @pytest.mark.asyncio
    async def test_query_result_contains_sql(
        self, mock_db: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """query() result should include the generated SQL."""
        entity = ReportingEntity(mock_db, mock_engine)

        result = await entity.query(metrics=["amount"])

        assert "SELECT" in result.sql

    @pytest.mark.asyncio
    async def test_query_result_contains_columns(
        self, mock_db: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """query() result should include column names."""
        entity = ReportingEntity(mock_db, mock_engine)

        result = await entity.query(metrics=["amount"])

        assert result.columns == ["amount", "category"]

    @pytest.mark.asyncio
    async def test_query_result_contains_row_count(
        self, mock_db: AsyncMock, mock_engine: MagicMock
    ) -> None:
        """query() result should include accurate row count."""
        entity = ReportingEntity(mock_db, mock_engine)

        result = await entity.query(metrics=["amount"])

        assert result.row_count == 2


class TestReportingEntityExplain:
    """Tests for ReportingEntity.explain() method."""

    @pytest.fixture
    def mock_engine(self) -> MagicMock:
        """Create a mock semantic engine."""
        mock = MagicMock()
        mock.explain.return_value = "SELECT sum(amount) FROM transactions"
        return mock

    @pytest.mark.asyncio
    async def test_explain_returns_sql_string(self, mock_engine: MagicMock) -> None:
        """explain() should return the generated SQL string."""
        mock_db = AsyncMock()
        entity = ReportingEntity(mock_db, mock_engine)

        sql = await entity.explain(metrics=["amount"])

        assert isinstance(sql, str)
        assert "SELECT" in sql

    @pytest.mark.asyncio
    async def test_explain_does_not_execute(self, mock_engine: MagicMock) -> None:
        """explain() should not execute any database queries."""
        mock_db = AsyncMock()
        entity = ReportingEntity(mock_db, mock_engine)

        await entity.explain(metrics=["amount"])

        mock_db.execute.assert_not_called()


class TestReportingEntityRowConversion:
    """Tests for _rows_to_dicts conversion logic."""

    def test_converts_rows_to_dicts(self) -> None:
        """_rows_to_dicts should convert tuples to dictionaries."""
        rows = [(1, "a"), (2, "b")]
        columns = ["id", "name"]

        result = ReportingEntity._rows_to_dicts(rows, columns)

        assert result == [
            {"id": 1, "name": "a"},
            {"id": 2, "name": "b"},
        ]

    def test_converts_decimal_to_float(self) -> None:
        """_rows_to_dicts should convert Decimal values to float."""
        rows = [(Decimal("123.45"), "product")]
        columns = ["price", "name"]

        result = ReportingEntity._rows_to_dicts(rows, columns)

        assert result[0]["price"] == 123.45
        assert isinstance(result[0]["price"], float)

    def test_preserves_other_types(self) -> None:
        """_rows_to_dicts should preserve non-Decimal types."""
        from datetime import date

        test_date = date(2024, 1, 15)  # Fixed date for deterministic tests
        rows = [(100, "test", test_date, None)]
        columns = ["id", "name", "created", "deleted"]

        result = ReportingEntity._rows_to_dicts(rows, columns)

        assert result[0]["id"] == 100
        assert result[0]["name"] == "test"
        assert result[0]["created"] == test_date
        assert result[0]["deleted"] is None

    def test_empty_rows_returns_empty_list(self) -> None:
        """_rows_to_dicts should return empty list for empty input."""
        result = ReportingEntity._rows_to_dicts([], ["a", "b"])

        assert result == []


class TestReportingEntityFilters:
    """Tests for filter application logic."""

    def test_apply_filters_wraps_in_subquery(self) -> None:
        """_apply_filters should wrap SQL in a subquery with WHERE."""
        sql = "SELECT * FROM metrics"
        filters = ["category_id = 'abc'"]

        result = ReportingEntity._apply_filters(sql, filters)

        assert "subq" in result
        assert "WHERE" in result
        assert "category_id = 'abc'" in result

    def test_apply_filters_joins_multiple_with_and(self) -> None:
        """_apply_filters should join multiple filters with AND."""
        sql = "SELECT * FROM metrics"
        filters = ["amount > 100", "status = 'active'"]

        result = ReportingEntity._apply_filters(sql, filters)

        assert "amount > 100" in result
        assert "status = 'active'" in result
        assert "AND" in result

    def test_apply_filters_empty_returns_original(self) -> None:
        """_apply_filters should return original SQL for empty filters."""
        sql = "SELECT * FROM metrics"

        result = ReportingEntity._apply_filters(sql, [])

        assert result == sql


class TestReportingEntityOrdering:
    """Tests for ordering application logic."""

    def test_apply_ordering_adds_order_by(self) -> None:
        """_apply_ordering should add ORDER BY clause."""
        sql = "SELECT * FROM metrics"
        order_by = ["amount"]

        result = ReportingEntity._apply_ordering(sql, order_by)

        assert "ORDER BY" in result
        assert "amount ASC" in result

    def test_apply_ordering_handles_descending(self) -> None:
        """_apply_ordering should handle - prefix for descending."""
        sql = "SELECT * FROM metrics"
        order_by = ["-amount"]

        result = ReportingEntity._apply_ordering(sql, order_by)

        assert "amount DESC" in result

    def test_apply_ordering_multiple_columns(self) -> None:
        """_apply_ordering should handle multiple columns."""
        sql = "SELECT * FROM metrics"
        order_by = ["-amount", "category"]

        result = ReportingEntity._apply_ordering(sql, order_by)

        assert "amount DESC" in result
        assert "category ASC" in result

    def test_apply_ordering_empty_returns_original(self) -> None:
        """_apply_ordering should return original SQL for empty ordering."""
        sql = "SELECT * FROM metrics"

        result = ReportingEntity._apply_ordering(sql, [])

        assert result == sql


class TestReportingEntityExports:
    """Tests for module exports."""

    def test_reporting_entity_in_semantic_exports(self) -> None:
        """ReportingEntity should be exported from semantic module."""
        from pattern_stack.atoms.semantic import ReportingEntity

        assert ReportingEntity is not None

    def test_reporting_entity_in_all(self) -> None:
        """ReportingEntity should be in __all__."""
        from pattern_stack.atoms import semantic

        assert "ReportingEntity" in semantic.__all__
