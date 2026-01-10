"""Semantic layer integration for Pattern Stack.

This module provides integration with MetricFlow's semantic layer, enabling
Python-native metric definitions that transform into a queryable analytics layer.

Public API:
- Type enums: AggregationType, DimensionType, EntityType, MetricType, TimeGranularity
- Manifest: extract_semantic_model, build_manifest_specs, specs_to_yaml
- Engine: SemanticEngine, MetricQuery, MetricResult
- Utilities: is_metricflow_available

Example:
    from pattern_stack.atoms.semantic import (
        AggregationType,
        SemanticEngine,
        MetricQuery,
    )
    from my_app.database import Base

    # Define semantic metadata on Fields
    amount = Field(Decimal, measure=True, agg=AggregationType.SUM)
    stage = Field(str, dimension=True)

    # Query metrics (requires metricflow package)
    # Models with semantic metadata are auto-discovered from Base.registry
    if is_metricflow_available():
        engine = SemanticEngine(Base, database_url="...")
        result = await engine.query(MetricQuery(metrics=["total_amount"]))
"""

from pattern_stack.atoms.semantic.engine import (
    MetricFlowNotAvailableError,
    SemanticEngine,
    SemanticEngineError,
    get_metricflow_import_error,
    is_metricflow_available,
)
from pattern_stack.atoms.semantic.manifest import (
    DimensionSpec,
    EntitySpec,
    MeasureSpec,
    SemanticModelSpec,
    build_manifest_specs,
    build_pydantic_manifest,
    extract_semantic_model,
    specs_to_yaml,
)
from pattern_stack.atoms.semantic.metrics import (
    Cumulative,
    Derived,
    MetricSpec,
    Ratio,
    Simple,
    extract_metrics_from_pattern,
)
from pattern_stack.atoms.semantic.query import (
    DimensionDefinition,
    MetricDefinition,
    MetricQuery,
    MetricResult,
)
from pattern_stack.atoms.semantic.types import (
    AggregationType,
    DimensionType,
    EntityType,
    MetricType,
    NonAdditiveDimensionConfig,
    SemanticFieldConfig,
    TimeGranularity,
)

__all__ = [
    # Enums
    "AggregationType",
    "DimensionType",
    "EntityType",
    "MetricType",
    "TimeGranularity",
    # Config types
    "NonAdditiveDimensionConfig",
    "SemanticFieldConfig",
    # Metric DSL
    "Simple",
    "Derived",
    "Ratio",
    "Cumulative",
    "MetricSpec",
    "extract_metrics_from_pattern",
    # Manifest building
    "SemanticModelSpec",
    "MeasureSpec",
    "DimensionSpec",
    "EntitySpec",
    "build_manifest_specs",
    "build_pydantic_manifest",
    "extract_semantic_model",
    "specs_to_yaml",
    # Query types
    "MetricQuery",
    "MetricResult",
    "MetricDefinition",
    "DimensionDefinition",
    # Engine
    "SemanticEngine",
    "SemanticEngineError",
    "MetricFlowNotAvailableError",
    "is_metricflow_available",
    "get_metricflow_import_error",
]
