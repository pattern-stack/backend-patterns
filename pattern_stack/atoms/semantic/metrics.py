"""Metric definitions for the semantic layer.

This module provides classes for defining metrics that compose measures
into queryable analytics. Metrics are defined on Pattern models and
extracted by the manifest builder.

Example:
    class Order(BasePattern):
        __tablename__ = "orders"

        amount = Field(Decimal, measure=True, agg=AggregationType.SUM)
        status = Field(str, dimension=True)
        created_at = Field(datetime, dimension=True, time_granularity=TimeGranularity.DAY)

        class Pattern:
            entity = "order"
            metrics = {
                "total_revenue": Simple(measure="amount"),
                "order_count": Simple(measure="amount", agg=AggregationType.COUNT),
                "average_order_value": Derived(
                    expr="total_revenue / order_count",
                    metrics=["total_revenue", "order_count"],
                ),
                "revenue_per_customer": Ratio(
                    numerator=Simple(measure="amount"),
                    denominator=Simple(measure="customer_id", agg=AggregationType.COUNT_DISTINCT),
                ),
                "rolling_revenue_28d": Cumulative(
                    measure="amount",
                    window="28 days",
                ),
            }

Metric types:
- Simple: Single measure with optional filter
- Derived: Expression combining other metrics
- Ratio: Numerator / denominator calculation
- Cumulative: Time-series accumulation with window or grain_to_date
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from pattern_stack.atoms.semantic.types import AggregationType, MetricType, TimeGranularity

if TYPE_CHECKING:
    pass


@dataclass(frozen=True)
class MetricFilter:
    """A where filter for metrics or measures.

    Attributes:
        sql: SQL expression for the filter (e.g., "status = 'completed'")
    """

    sql: str

    def __str__(self) -> str:
        return self.sql


@dataclass(frozen=True)
class Simple:
    """A simple metric based on a single measure.

    Simple metrics directly aggregate a measure, optionally with a filter.

    Attributes:
        measure: Name of the measure to aggregate
        agg: Override aggregation type (uses measure's default if not specified)
        filter: Optional SQL filter expression
        description: Human-readable description
        label: Display label for the metric

    Example:
        # Basic - uses measure's aggregation
        Simple(measure="amount")

        # With filter
        Simple(measure="amount", filter="status = 'completed'")

        # Override aggregation
        Simple(measure="order_id", agg=AggregationType.COUNT_DISTINCT)
    """

    measure: str
    agg: AggregationType | None = None
    filter: str | MetricFilter | None = None
    description: str | None = None
    label: str | None = None

    @property
    def metric_type(self) -> MetricType:
        return MetricType.SIMPLE

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result: dict[str, Any] = {
            "type": self.metric_type.value,
            "measure": self.measure,
        }
        if self.agg:
            result["agg"] = self.agg.value
        if self.filter:
            result["filter"] = str(self.filter)
        if self.description:
            result["description"] = self.description
        if self.label:
            result["label"] = self.label
        return result


@dataclass(frozen=True)
class Derived:
    """A derived metric computed from an expression over other metrics.

    Derived metrics combine other metrics using arithmetic expressions.

    Attributes:
        expr: SQL-like expression using metric names (e.g., "revenue / orders")
        metrics: List of metric names referenced in the expression
        description: Human-readable description
        label: Display label for the metric

    Example:
        Derived(
            expr="total_revenue / order_count",
            metrics=["total_revenue", "order_count"],
        )
    """

    expr: str
    metrics: list[str] = field(default_factory=list)
    description: str | None = None
    label: str | None = None

    @property
    def metric_type(self) -> MetricType:
        return MetricType.DERIVED

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result: dict[str, Any] = {
            "type": self.metric_type.value,
            "expr": self.expr,
            "metrics": self.metrics,
        }
        if self.description:
            result["description"] = self.description
        if self.label:
            result["label"] = self.label
        return result


@dataclass(frozen=True)
class Ratio:
    """A ratio metric computing numerator / denominator.

    Ratio metrics divide one metric by another, handling nulls gracefully.

    Attributes:
        numerator: Metric definition for the numerator
        denominator: Metric definition for the denominator
        filter: Optional SQL filter applied to both
        description: Human-readable description
        label: Display label for the metric

    Example:
        # Win rate
        Ratio(
            numerator=Simple(measure="deals", filter="status = 'won'"),
            denominator=Simple(measure="deals"),
            description="Percentage of deals won",
        )
    """

    numerator: Simple | str
    denominator: Simple | str
    filter: str | MetricFilter | None = None
    description: str | None = None
    label: str | None = None

    @property
    def metric_type(self) -> MetricType:
        return MetricType.RATIO

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result: dict[str, Any] = {
            "type": self.metric_type.value,
            "numerator": (
                self.numerator.to_dict()
                if isinstance(self.numerator, Simple)
                else self.numerator
            ),
            "denominator": (
                self.denominator.to_dict()
                if isinstance(self.denominator, Simple)
                else self.denominator
            ),
        }
        if self.filter:
            result["filter"] = str(self.filter)
        if self.description:
            result["description"] = self.description
        if self.label:
            result["label"] = self.label
        return result


@dataclass(frozen=True)
class Cumulative:
    """A cumulative metric for time-series accumulation.

    Cumulative metrics aggregate over a rolling window or from the start
    of a time grain (e.g., month-to-date).

    Attributes:
        measure: Name of the measure to accumulate
        window: Rolling window size (e.g., "7 days", "28 days")
        grain_to_date: Accumulate from start of grain (e.g., "month", "year")
        description: Human-readable description
        label: Display label for the metric

    Note: Specify either window OR grain_to_date, not both.

    Example:
        # Rolling 28-day revenue
        Cumulative(measure="revenue", window="28 days")

        # Month-to-date orders
        Cumulative(measure="order_count", grain_to_date=TimeGranularity.MONTH)
    """

    measure: str
    window: str | None = None
    grain_to_date: TimeGranularity | None = None
    description: str | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        if self.window and self.grain_to_date:
            raise ValueError("Specify either window or grain_to_date, not both")

    @property
    def metric_type(self) -> MetricType:
        return MetricType.CUMULATIVE

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result: dict[str, Any] = {
            "type": self.metric_type.value,
            "measure": self.measure,
        }
        if self.window:
            result["window"] = self.window
        if self.grain_to_date:
            result["grain_to_date"] = self.grain_to_date.value
        if self.description:
            result["description"] = self.description
        if self.label:
            result["label"] = self.label
        return result


# Type alias for any metric definition
MetricDefinition = Simple | Derived | Ratio | Cumulative


@dataclass
class MetricSpec:
    """Specification for a metric extracted from Pattern configuration.

    This is the intermediate representation used by the manifest builder.
    """

    name: str
    metric_type: MetricType
    definition: MetricDefinition
    description: str | None = None
    label: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result = self.definition.to_dict()
        result["name"] = self.name
        if self.description:
            result["description"] = self.description
        if self.label:
            result["label"] = self.label
        return result


def extract_metrics_from_pattern(model: type) -> list[MetricSpec]:
    """Extract metric definitions from a Pattern model's configuration.

    Args:
        model: A Pattern model class with optional Pattern.metrics configuration

    Returns:
        List of MetricSpec for defined metrics
    """
    if not hasattr(model, "Pattern"):
        return []

    metrics_config = getattr(model.Pattern, "metrics", None)
    if not metrics_config:
        return []

    if not isinstance(metrics_config, dict):
        raise ValueError(
            f"Pattern.metrics must be a dict, got {type(metrics_config).__name__}"
        )

    specs: list[MetricSpec] = []
    for name, definition in metrics_config.items():
        if not isinstance(definition, (Simple, Derived, Ratio, Cumulative)):
            raise ValueError(
                f"Metric '{name}' must be Simple, Derived, Ratio, or Cumulative, "
                f"got {type(definition).__name__}"
            )

        specs.append(
            MetricSpec(
                name=name,
                metric_type=definition.metric_type,
                definition=definition,
                description=definition.description,
                label=definition.label,
            )
        )

    return specs
