"""Type definitions for Pattern Stack semantic layer.

These types mirror MetricFlow's dbt-semantic-interfaces enums but are
defined locally to avoid requiring the full dependency for basic Field usage.
When the semantic engine is used, these are validated against the actual enums.
"""

from enum import Enum
from typing import TypedDict


class AggregationType(str, Enum):
    """Aggregation methods for measures.

    Maps to dbt_semantic_interfaces.type_enums.AggregationType
    """

    SUM = "sum"
    MIN = "min"
    MAX = "max"
    COUNT = "count"
    COUNT_DISTINCT = "count_distinct"
    AVERAGE = "average"
    MEDIAN = "median"
    PERCENTILE = "percentile"
    SUM_BOOLEAN = "sum_boolean"


class DimensionType(str, Enum):
    """Types of dimensions.

    Maps to dbt_semantic_interfaces.type_enums.DimensionType
    """

    CATEGORICAL = "categorical"
    TIME = "time"


class EntityType(str, Enum):
    """Types of entities (join keys and grain markers).

    Maps to dbt_semantic_interfaces.type_enums.EntityType

    - PRIMARY: Main grain of the semantic model (e.g., order_id in orders table)
    - UNIQUE: Unique but not the primary grain (e.g., email in users)
    - FOREIGN: Reference to another semantic model (enables joins)
    - NATURAL: For SCD Type II tables (time-based joins)
    """

    PRIMARY = "primary"
    UNIQUE = "unique"
    FOREIGN = "foreign"
    NATURAL = "natural"


class MetricType(str, Enum):
    """Types of metrics.

    Maps to dbt_semantic_interfaces.type_enums.MetricType
    """

    SIMPLE = "simple"
    DERIVED = "derived"
    RATIO = "ratio"
    CUMULATIVE = "cumulative"
    CONVERSION = "conversion"


class TimeGranularity(str, Enum):
    """Time granularity for time dimensions.

    Maps to dbt_semantic_interfaces.type_enums.TimeGranularity
    """

    NANOSECOND = "nanosecond"
    MICROSECOND = "microsecond"
    MILLISECOND = "millisecond"
    SECOND = "second"
    MINUTE = "minute"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"


class NonAdditiveDimensionConfig(TypedDict, total=False):
    """Configuration for non-additive dimensions on measures.

    Non-additive dimensions specify that a measure cannot be summed
    across certain dimensions. For example, inventory balances cannot
    be summed across time - you need the latest value, not the sum.

    Attributes:
        name: The dimension name that is non-additive
        window_choice: How to aggregate (min, max, etc.) - defaults to MIN
        window_groupings: Additional groupings for the window function
    """

    name: str
    window_choice: AggregationType
    window_groupings: list[str]


class SemanticFieldConfig(TypedDict, total=False):
    """Complete semantic configuration for a field.

    This is used to store all semantic metadata on a Field instance
    for later extraction by the manifest builder.
    """

    # Measure configuration
    measure: bool
    agg: AggregationType
    agg_time_dimension: str
    non_additive_dimension: NonAdditiveDimensionConfig

    # Dimension configuration
    dimension: bool
    dimension_type: DimensionType
    time_granularity: TimeGranularity
    is_partition: bool

    # Entity configuration
    entity: bool
    entity_type: EntityType
    entity_role: str

    # Common
    semantic_expr: str
    semantic_label: str
