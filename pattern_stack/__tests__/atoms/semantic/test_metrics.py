"""Tests for semantic layer metric definitions."""

import pytest

from pattern_stack.atoms.semantic.metrics import (
    Cumulative,
    Derived,
    MetricSpec,
    Ratio,
    Simple,
    extract_metrics_from_pattern,
)
from pattern_stack.atoms.semantic.types import (
    AggregationType,
    MetricType,
    TimeGranularity,
)


class TestSimpleMetric:
    """Tests for Simple metric definition."""

    def test_basic_simple_metric(self) -> None:
        """Simple metric with just a measure."""
        metric = Simple(measure="amount")
        assert metric.measure == "amount"
        assert metric.metric_type == MetricType.SIMPLE
        assert metric.agg is None
        assert metric.filter is None

    def test_simple_metric_with_agg_override(self) -> None:
        """Simple metric with aggregation override."""
        metric = Simple(measure="order_id", agg=AggregationType.COUNT_DISTINCT)
        assert metric.agg == AggregationType.COUNT_DISTINCT

    def test_simple_metric_with_filter(self) -> None:
        """Simple metric with filter."""
        metric = Simple(measure="amount", filter="status = 'completed'")
        assert metric.filter == "status = 'completed'"

    def test_simple_metric_to_dict(self) -> None:
        """Simple metric serialization."""
        metric = Simple(
            measure="amount",
            agg=AggregationType.SUM,
            filter="status = 'completed'",
            description="Completed orders",
            label="Completed Amount",
        )
        result = metric.to_dict()

        assert result["type"] == "simple"
        assert result["measure"] == "amount"
        assert result["agg"] == "sum"
        assert result["filter"] == "status = 'completed'"
        assert result["description"] == "Completed orders"
        assert result["label"] == "Completed Amount"


class TestDerivedMetric:
    """Tests for Derived metric definition."""

    def test_derived_metric(self) -> None:
        """Derived metric with expression."""
        metric = Derived(
            expr="total_revenue / order_count",
            metrics=["total_revenue", "order_count"],
        )
        assert metric.expr == "total_revenue / order_count"
        assert metric.metrics == ["total_revenue", "order_count"]
        assert metric.metric_type == MetricType.DERIVED

    def test_derived_metric_to_dict(self) -> None:
        """Derived metric serialization."""
        metric = Derived(
            expr="a / b",
            metrics=["a", "b"],
            description="Ratio of a to b",
        )
        result = metric.to_dict()

        assert result["type"] == "derived"
        assert result["expr"] == "a / b"
        assert result["metrics"] == ["a", "b"]
        assert result["description"] == "Ratio of a to b"


class TestRatioMetric:
    """Tests for Ratio metric definition."""

    def test_ratio_metric_with_simple(self) -> None:
        """Ratio metric with Simple numerator/denominator."""
        metric = Ratio(
            numerator=Simple(measure="won_deals", filter="status = 'won'"),
            denominator=Simple(measure="total_deals"),
        )
        assert metric.metric_type == MetricType.RATIO
        assert isinstance(metric.numerator, Simple)
        assert isinstance(metric.denominator, Simple)

    def test_ratio_metric_with_string_refs(self) -> None:
        """Ratio metric with string metric references."""
        metric = Ratio(
            numerator="completed_orders",
            denominator="total_orders",
        )
        assert metric.numerator == "completed_orders"
        assert metric.denominator == "total_orders"

    def test_ratio_metric_to_dict(self) -> None:
        """Ratio metric serialization."""
        metric = Ratio(
            numerator=Simple(measure="amount", filter="status = 'won'"),
            denominator=Simple(measure="amount"),
            description="Win rate by amount",
        )
        result = metric.to_dict()

        assert result["type"] == "ratio"
        assert result["numerator"]["measure"] == "amount"
        assert result["numerator"]["filter"] == "status = 'won'"
        assert result["denominator"]["measure"] == "amount"
        assert result["description"] == "Win rate by amount"


class TestCumulativeMetric:
    """Tests for Cumulative metric definition."""

    def test_cumulative_with_window(self) -> None:
        """Cumulative metric with rolling window."""
        metric = Cumulative(measure="revenue", window="28 days")
        assert metric.measure == "revenue"
        assert metric.window == "28 days"
        assert metric.grain_to_date is None
        assert metric.metric_type == MetricType.CUMULATIVE

    def test_cumulative_with_grain_to_date(self) -> None:
        """Cumulative metric with grain to date."""
        metric = Cumulative(
            measure="orders",
            grain_to_date=TimeGranularity.MONTH,
        )
        assert metric.grain_to_date == TimeGranularity.MONTH
        assert metric.window is None

    def test_cumulative_cannot_have_both(self) -> None:
        """Cannot specify both window and grain_to_date."""
        with pytest.raises(ValueError, match="either window or grain_to_date"):
            Cumulative(
                measure="revenue",
                window="28 days",
                grain_to_date=TimeGranularity.MONTH,
            )

    def test_cumulative_to_dict(self) -> None:
        """Cumulative metric serialization."""
        metric = Cumulative(
            measure="revenue",
            window="7 days",
            description="Rolling 7-day revenue",
        )
        result = metric.to_dict()

        assert result["type"] == "cumulative"
        assert result["measure"] == "revenue"
        assert result["window"] == "7 days"
        assert result["description"] == "Rolling 7-day revenue"


class TestExtractMetricsFromPattern:
    """Tests for extracting metrics from Pattern configuration."""

    def test_extract_no_pattern(self) -> None:
        """No metrics when class has no Pattern."""

        class NoPatternModel:
            pass

        metrics = extract_metrics_from_pattern(NoPatternModel)
        assert metrics == []

    def test_extract_no_metrics(self) -> None:
        """No metrics when Pattern has no metrics attribute."""

        class ModelWithPattern:
            class Pattern:
                entity = "test"

        metrics = extract_metrics_from_pattern(ModelWithPattern)
        assert metrics == []

    def test_extract_simple_metrics(self) -> None:
        """Extract simple metrics from Pattern.metrics."""

        class ModelWithMetrics:
            class Pattern:
                entity = "order"
                metrics = {
                    "total_revenue": Simple(measure="amount"),
                    "order_count": Simple(measure="amount", agg=AggregationType.COUNT),
                }

        metrics = extract_metrics_from_pattern(ModelWithMetrics)

        assert len(metrics) == 2
        names = {m.name for m in metrics}
        assert names == {"total_revenue", "order_count"}

    def test_extract_all_metric_types(self) -> None:
        """Extract all metric types from Pattern.metrics."""

        class ModelWithAllMetrics:
            class Pattern:
                entity = "deal"
                metrics = {
                    "total_pipeline": Simple(measure="amount"),
                    "avg_deal_size": Derived(
                        expr="total_pipeline / deal_count",
                        metrics=["total_pipeline", "deal_count"],
                    ),
                    "win_rate": Ratio(
                        numerator=Simple(measure="amount", filter="stage = 'won'"),
                        denominator=Simple(measure="amount"),
                    ),
                    "rolling_30d": Cumulative(measure="amount", window="30 days"),
                }

        metrics = extract_metrics_from_pattern(ModelWithAllMetrics)

        assert len(metrics) == 4

        by_name = {m.name: m for m in metrics}
        assert by_name["total_pipeline"].metric_type == MetricType.SIMPLE
        assert by_name["avg_deal_size"].metric_type == MetricType.DERIVED
        assert by_name["win_rate"].metric_type == MetricType.RATIO
        assert by_name["rolling_30d"].metric_type == MetricType.CUMULATIVE

    def test_extract_invalid_metrics_raises(self) -> None:
        """Invalid metric type raises ValueError."""

        class ModelWithBadMetrics:
            class Pattern:
                entity = "test"
                metrics = {
                    "bad_metric": "not a metric",  # type: ignore
                }

        with pytest.raises(ValueError, match="must be Simple, Derived, Ratio"):
            extract_metrics_from_pattern(ModelWithBadMetrics)

    def test_extract_non_dict_metrics_raises(self) -> None:
        """Non-dict metrics raises ValueError."""

        class ModelWithBadMetricsType:
            class Pattern:
                entity = "test"
                metrics = [Simple(measure="amount")]  # type: ignore

        with pytest.raises(ValueError, match="must be a dict"):
            extract_metrics_from_pattern(ModelWithBadMetricsType)


class TestMetricSpec:
    """Tests for MetricSpec class."""

    def test_metric_spec_to_dict(self) -> None:
        """MetricSpec.to_dict includes name."""
        definition = Simple(measure="amount", description="Total amount")
        spec = MetricSpec(
            name="total_amount",
            metric_type=MetricType.SIMPLE,
            definition=definition,
            description="Total amount metric",
            label="Total Amount",
        )
        result = spec.to_dict()

        assert result["name"] == "total_amount"
        assert result["measure"] == "amount"
        assert result["type"] == "simple"
        assert result["description"] == "Total amount metric"
        assert result["label"] == "Total Amount"
