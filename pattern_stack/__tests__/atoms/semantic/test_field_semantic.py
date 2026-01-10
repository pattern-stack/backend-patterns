"""Tests for Field semantic layer parameters."""

from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest

from pattern_stack.atoms.patterns import Field
from pattern_stack.atoms.semantic.types import (
    AggregationType,
    DimensionType,
    EntityType,
    TimeGranularity,
)


class TestFieldMeasure:
    """Tests for measure field configuration."""

    def test_measure_requires_agg(self) -> None:
        """Measure field must specify aggregation type."""
        with pytest.raises(ValueError, match="must specify an aggregation type"):
            Field(Decimal, measure=True)

    def test_measure_with_enum_agg(self) -> None:
        """Measure field with enum aggregation type."""
        field = Field(Decimal, measure=True, agg=AggregationType.SUM)
        assert field.measure is True
        assert field.agg == AggregationType.SUM

    def test_measure_with_string_agg(self) -> None:
        """Measure field with string aggregation type (auto-converted)."""
        field = Field(Decimal, measure=True, agg="sum")
        assert field.measure is True
        assert field.agg == AggregationType.SUM

    def test_measure_with_agg_time_dimension(self) -> None:
        """Measure with explicit aggregation time dimension."""
        field = Field(
            Decimal,
            measure=True,
            agg=AggregationType.SUM,
            agg_time_dimension="created_at",
        )
        assert field.agg_time_dimension == "created_at"

    def test_measure_non_additive_dimension_string(self) -> None:
        """Non-additive dimension specified as string."""
        field = Field(
            Decimal,
            measure=True,
            agg=AggregationType.SUM,
            non_additive_dimension="date",
        )
        assert field.non_additive_dimension == {"name": "date"}

    def test_measure_non_additive_dimension_dict(self) -> None:
        """Non-additive dimension specified as dict."""
        config = {"name": "date", "window_choice": AggregationType.MAX}
        field = Field(
            Decimal,
            measure=True,
            agg=AggregationType.SUM,
            non_additive_dimension=config,
        )
        assert field.non_additive_dimension == config

    def test_measure_column_info(self) -> None:
        """Measure metadata should be in Column.info."""
        field = Field(Decimal, measure=True, agg=AggregationType.SUM)
        column = field.to_column("amount")

        semantic = column.info.get("semantic", {})
        assert semantic["measure"] is True
        assert semantic["agg"] == "sum"


class TestFieldDimension:
    """Tests for dimension field configuration."""

    def test_dimension_categorical_explicit(self) -> None:
        """Explicit categorical dimension."""
        field = Field(str, dimension=True, dimension_type=DimensionType.CATEGORICAL)
        assert field.dimension is True
        assert field.dimension_type == DimensionType.CATEGORICAL

    def test_dimension_time_explicit(self) -> None:
        """Explicit time dimension."""
        field = Field(
            date, dimension=True, dimension_type=DimensionType.TIME
        )
        assert field.dimension is True
        assert field.dimension_type == DimensionType.TIME

    def test_dimension_auto_detect_categorical(self) -> None:
        """Auto-detect categorical for string type."""
        field = Field(str, dimension=True)
        assert field.dimension_type == DimensionType.CATEGORICAL

    def test_dimension_auto_detect_time_date(self) -> None:
        """Auto-detect time dimension for date type."""
        field = Field(date, dimension=True)
        assert field.dimension_type == DimensionType.TIME

    def test_dimension_with_time_granularity(self) -> None:
        """Time dimension with granularity."""
        field = Field(
            date,
            dimension=True,
            time_granularity=TimeGranularity.DAY,
        )
        assert field.time_granularity == TimeGranularity.DAY

    def test_dimension_string_granularity(self) -> None:
        """Time granularity from string."""
        field = Field(
            date,
            dimension=True,
            time_granularity="week",
        )
        assert field.time_granularity == TimeGranularity.WEEK

    def test_dimension_is_partition(self) -> None:
        """Partition dimension flag."""
        field = Field(date, dimension=True, is_partition=True)
        assert field.is_partition is True

    def test_dimension_column_info(self) -> None:
        """Dimension metadata should be in Column.info."""
        field = Field(
            date,
            dimension=True,
            time_granularity=TimeGranularity.DAY,
        )
        column = field.to_column("created_at")

        semantic = column.info.get("semantic", {})
        assert semantic["dimension"] is True
        assert semantic["dimension_type"] == "time"
        assert semantic["time_granularity"] == "day"


class TestFieldEntity:
    """Tests for entity field configuration."""

    def test_entity_primary(self) -> None:
        """Primary entity configuration."""
        field = Field(UUID, entity=True, entity_type=EntityType.PRIMARY)
        assert field.entity is True
        assert field.entity_type == EntityType.PRIMARY

    def test_entity_foreign(self) -> None:
        """Foreign entity configuration."""
        field = Field(UUID, entity=True, entity_type=EntityType.FOREIGN)
        assert field.entity is True
        assert field.entity_type == EntityType.FOREIGN

    def test_entity_auto_detect_foreign_key(self) -> None:
        """Auto-detect FOREIGN type when foreign_key is set."""
        field = Field(UUID, foreign_key="accounts.id", entity=True)
        assert field.entity_type == EntityType.FOREIGN

    def test_entity_with_role(self) -> None:
        """Entity with role qualifier."""
        field = Field(
            UUID,
            foreign_key="users.id",
            entity=True,
            entity_role="manager",
        )
        assert field.entity_role == "manager"

    def test_entity_string_type(self) -> None:
        """Entity type from string."""
        field = Field(UUID, entity=True, entity_type="primary")
        assert field.entity_type == EntityType.PRIMARY

    def test_entity_column_info(self) -> None:
        """Entity metadata should be in Column.info."""
        field = Field(UUID, entity=True, entity_type=EntityType.PRIMARY)
        column = field.to_column("id")

        semantic = column.info.get("semantic", {})
        assert semantic["entity"] is True
        assert semantic["entity_type"] == "primary"


class TestFieldSemanticCommon:
    """Tests for common semantic field options."""

    def test_semantic_expr(self) -> None:
        """Custom SQL expression for semantic layer."""
        field = Field(
            Decimal,
            measure=True,
            agg=AggregationType.SUM,
            semantic_expr="COALESCE(amount, 0)",
        )
        assert field.semantic_expr == "COALESCE(amount, 0)"

        column = field.to_column("amount")
        assert column.info["semantic"]["expr"] == "COALESCE(amount, 0)"

    def test_semantic_label(self) -> None:
        """Human-readable label for semantic layer."""
        field = Field(
            Decimal,
            measure=True,
            agg=AggregationType.SUM,
            semantic_label="Total Revenue",
        )
        assert field.semantic_label == "Total Revenue"

        column = field.to_column("amount")
        assert column.info["semantic"]["label"] == "Total Revenue"

    def test_no_semantic_metadata_when_not_configured(self) -> None:
        """Regular fields should not have semantic metadata."""
        field = Field(str, required=True)
        column = field.to_column("name")

        assert "semantic" not in column.info
