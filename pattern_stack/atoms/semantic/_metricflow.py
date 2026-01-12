"""MetricFlow integration module with centralized imports.

This module handles all MetricFlow-specific imports in one place,
providing clean availability checking and type-safe access to
MetricFlow components when available.

Usage:
    from pattern_stack.atoms.semantic._metricflow import (
        metricflow,
        is_available,
        get_import_error,
        require_metricflow,
    )

    # Check availability
    if is_available():
        manifest = metricflow.PydanticSemanticManifest(...)

    # Or raise if not available
    require_metricflow()  # Raises MetricFlowNotAvailableError if missing
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


class MetricFlowNotAvailableError(Exception):
    """Raised when MetricFlow is not installed."""

    def __init__(self) -> None:
        super().__init__(
            "MetricFlow is not installed. Install with: "
            "pip install 'pattern-stack[semantic]' or "
            "pip install metricflow dbt-semantic-interfaces"
        )


@dataclass
class MetricFlowComponents:
    """Container for MetricFlow components when available.

    This provides a clean namespace for accessing MetricFlow classes
    without scattered imports throughout the codebase.

    Attributes:
        PydanticSemanticManifest: The manifest class
        PydanticSemanticModel: Individual model class
        PydanticMeasure: Measure definition class
        PydanticDimension: Dimension definition class
        PydanticDimensionTypeParams: Time dimension parameters
        PydanticEntity: Entity definition class
        PydanticNodeRelation: Table/schema reference
        PydanticProjectConfiguration: Project settings
        PydanticSemanticModelDefaults: Default model settings
        AggregationType: Aggregation enum
        DimensionType: Dimension type enum
        EntityType: Entity type enum
        TimeGranularity: Time granularity enum
        MetricFlowEngine: Query engine class
        MetricFlowQueryRequest: Query request builder
        SemanticManifestLookup: Manifest lookup helper
    """

    # Manifest classes
    PydanticSemanticManifest: type[Any]
    PydanticSemanticModel: type[Any]
    PydanticSemanticModelDefaults: type[Any]

    # Element classes
    PydanticMeasure: type[Any]
    PydanticDimension: type[Any]
    PydanticDimensionTypeParams: type[Any]
    PydanticEntity: type[Any]

    # Metric classes
    PydanticMetric: type[Any]
    PydanticMetricTypeParams: type[Any]
    PydanticMetricInput: type[Any]
    PydanticMetricInputMeasure: type[Any]
    PydanticCumulativeTypeParams: type[Any]
    PydanticWhereFilter: type[Any]
    PydanticWhereFilterIntersection: type[Any]

    # Infrastructure classes
    PydanticNodeRelation: type[Any]
    PydanticProjectConfiguration: type[Any]

    # Enums from dbt-semantic-interfaces
    AggregationType: type[Any]
    DimensionType: type[Any]
    EntityType: type[Any]
    TimeGranularity: type[Any]
    MetricType: type[Any]

    # Engine classes
    MetricFlowEngine: type[Any]
    MetricFlowQueryRequest: type[Any]
    SemanticManifestLookup: type[Any]


# Module-level state
_metricflow_available: bool = False
_import_error: str | None = None
_components: MetricFlowComponents | None = None


def _try_import() -> tuple[bool, str | None, MetricFlowComponents | None]:
    """Attempt to import all MetricFlow components.

    Returns:
        Tuple of (available, error_message, components)
    """
    try:
        # Core manifest classes
        # Element classes
        from dbt_semantic_interfaces.implementations.elements.dimension import (
            PydanticDimension,
            PydanticDimensionTypeParams,
        )
        from dbt_semantic_interfaces.implementations.elements.entity import (
            PydanticEntity,
        )
        from dbt_semantic_interfaces.implementations.elements.measure import (
            PydanticMeasure,
        )

        # Metric classes
        from dbt_semantic_interfaces.implementations.filters.where_filter import (
            PydanticWhereFilter,
        )
        from dbt_semantic_interfaces.implementations.metric import (  # type: ignore[attr-defined]
            PydanticCumulativeTypeParams,
            PydanticMetric,
            PydanticMetricInput,
            PydanticMetricInputMeasure,
            PydanticMetricTypeParams,
            PydanticWhereFilterIntersection,
        )

        # Infrastructure
        from dbt_semantic_interfaces.implementations.node_relation import (
            PydanticNodeRelation,
        )
        from dbt_semantic_interfaces.implementations.project_configuration import (
            PydanticProjectConfiguration,
        )
        from dbt_semantic_interfaces.implementations.semantic_manifest import (
            PydanticSemanticManifest,
        )
        from dbt_semantic_interfaces.implementations.semantic_model import (
            PydanticSemanticModel,
            PydanticSemanticModelDefaults,
        )

        # Enums
        from dbt_semantic_interfaces.type_enums import (  # type: ignore[attr-defined]
            AggregationType,
            DimensionType,
            EntityType,
            MetricType,
            TimeGranularity,
        )

        # Engine classes
        from metricflow.engine.metricflow_engine import (
            MetricFlowEngine,
            MetricFlowQueryRequest,
        )
        from metricflow_semantics.model.semantic_manifest_lookup import (
            SemanticManifestLookup,
        )

        components = MetricFlowComponents(
            PydanticSemanticManifest=PydanticSemanticManifest,
            PydanticSemanticModel=PydanticSemanticModel,
            PydanticSemanticModelDefaults=PydanticSemanticModelDefaults,
            PydanticMeasure=PydanticMeasure,
            PydanticDimension=PydanticDimension,
            PydanticDimensionTypeParams=PydanticDimensionTypeParams,
            PydanticEntity=PydanticEntity,
            PydanticMetric=PydanticMetric,
            PydanticMetricTypeParams=PydanticMetricTypeParams,
            PydanticMetricInput=PydanticMetricInput,
            PydanticMetricInputMeasure=PydanticMetricInputMeasure,
            PydanticCumulativeTypeParams=PydanticCumulativeTypeParams,
            PydanticWhereFilter=PydanticWhereFilter,
            PydanticWhereFilterIntersection=PydanticWhereFilterIntersection,
            PydanticNodeRelation=PydanticNodeRelation,
            PydanticProjectConfiguration=PydanticProjectConfiguration,
            AggregationType=AggregationType,
            DimensionType=DimensionType,
            EntityType=EntityType,
            TimeGranularity=TimeGranularity,
            MetricType=MetricType,
            MetricFlowEngine=MetricFlowEngine,
            MetricFlowQueryRequest=MetricFlowQueryRequest,
            SemanticManifestLookup=SemanticManifestLookup,
        )

        logger.debug("MetricFlow components loaded successfully")
        return True, None, components

    except ImportError as e:
        error_msg = str(e)
        logger.debug("MetricFlow not available: %s", error_msg)
        return False, error_msg, None


# Initialize on module load
_metricflow_available, _import_error, _components = _try_import()


def is_available() -> bool:
    """Check if MetricFlow is available for use.

    Returns:
        True if MetricFlow and dbt-semantic-interfaces are installed.
    """
    return _metricflow_available


def get_import_error() -> str | None:
    """Get the import error message if MetricFlow is not available.

    Returns:
        Error message string, or None if MetricFlow is available.
    """
    return _import_error


def require_metricflow() -> None:
    """Ensure MetricFlow is available, raising if not.

    Raises:
        MetricFlowNotAvailableError: If MetricFlow is not installed.
    """
    if not _metricflow_available:
        raise MetricFlowNotAvailableError


def get_components() -> MetricFlowComponents:
    """Get the MetricFlow components container.

    Returns:
        MetricFlowComponents with all loaded classes.

    Raises:
        MetricFlowNotAvailableError: If MetricFlow is not installed.
    """
    require_metricflow()
    assert _components is not None  # Safe after require_metricflow
    return _components


# Convenience alias for the components
metricflow: MetricFlowComponents | None = _components
