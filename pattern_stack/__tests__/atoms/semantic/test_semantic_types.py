"""Tests for semantic layer type definitions."""

import pytest

from pattern_stack.atoms.semantic.types import (
    AggregationType,
    DimensionType,
    EntityType,
    MetricType,
    TimeGranularity,
)


class TestAggregationType:
    """Tests for AggregationType enum."""

    def test_all_values_are_strings(self) -> None:
        """All aggregation types should be string enums."""
        for agg_type in AggregationType:
            assert isinstance(agg_type.value, str)

    def test_common_aggregations_exist(self) -> None:
        """Common aggregation types should be available."""
        assert AggregationType.SUM.value == "sum"
        assert AggregationType.COUNT.value == "count"
        assert AggregationType.COUNT_DISTINCT.value == "count_distinct"
        assert AggregationType.AVERAGE.value == "average"
        assert AggregationType.MIN.value == "min"
        assert AggregationType.MAX.value == "max"

    def test_from_string(self) -> None:
        """Should be able to create from string value."""
        assert AggregationType("sum") == AggregationType.SUM
        assert AggregationType("count_distinct") == AggregationType.COUNT_DISTINCT


class TestDimensionType:
    """Tests for DimensionType enum."""

    def test_dimension_types(self) -> None:
        """Both dimension types should be available."""
        assert DimensionType.CATEGORICAL.value == "categorical"
        assert DimensionType.TIME.value == "time"


class TestEntityType:
    """Tests for EntityType enum."""

    def test_entity_types(self) -> None:
        """All entity types should be available."""
        assert EntityType.PRIMARY.value == "primary"
        assert EntityType.UNIQUE.value == "unique"
        assert EntityType.FOREIGN.value == "foreign"
        assert EntityType.NATURAL.value == "natural"


class TestMetricType:
    """Tests for MetricType enum."""

    def test_metric_types(self) -> None:
        """All metric types should be available."""
        assert MetricType.SIMPLE.value == "simple"
        assert MetricType.DERIVED.value == "derived"
        assert MetricType.RATIO.value == "ratio"
        assert MetricType.CUMULATIVE.value == "cumulative"
        assert MetricType.CONVERSION.value == "conversion"


class TestTimeGranularity:
    """Tests for TimeGranularity enum."""

    def test_common_granularities(self) -> None:
        """Common time granularities should be available."""
        assert TimeGranularity.DAY.value == "day"
        assert TimeGranularity.WEEK.value == "week"
        assert TimeGranularity.MONTH.value == "month"
        assert TimeGranularity.QUARTER.value == "quarter"
        assert TimeGranularity.YEAR.value == "year"

    def test_fine_granularities(self) -> None:
        """Fine-grained granularities should be available."""
        assert TimeGranularity.HOUR.value == "hour"
        assert TimeGranularity.MINUTE.value == "minute"
        assert TimeGranularity.SECOND.value == "second"
