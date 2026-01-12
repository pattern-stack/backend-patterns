"""Build SemanticManifest from Pattern Stack models.

This module walks registered Pattern models, extracts semantic metadata
from Field definitions, and constructs a SemanticManifest that can be
used by MetricFlow for query execution.

The module provides:
- Spec classes (SemanticModelSpec, MeasureSpec, etc.) for intermediate representation
- extract_semantic_model() to extract specs from SQLAlchemy models
- build_manifest_specs() to batch-process multiple models
- build_pydantic_manifest() to convert specs to MetricFlow's manifest format
- specs_to_yaml() to export specs in dbt-compatible YAML format
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from sqlalchemy import inspect

from pattern_stack.atoms.semantic.types import (
    AggregationType,
    DimensionType,
    EntityType,
    TimeGranularity,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy import Column
    from sqlalchemy.orm import DeclarativeBase, Mapper

    from pattern_stack.atoms.semantic.metrics import MetricSpec

logger = logging.getLogger(__name__)


class SemanticModelSpec:
    """Specification for a semantic model extracted from a Pattern model.

    This is an intermediate representation before converting to MetricFlow's
    PydanticSemanticModel format.
    """

    def __init__(
        self,
        name: str,
        table_name: str,
        schema: str | None = None,
        description: str | None = None,
    ) -> None:
        self.name = name
        self.table_name = table_name
        self.schema = schema
        self.description = description
        self.measures: list[MeasureSpec] = []
        self.dimensions: list[DimensionSpec] = []
        self.entities: list[EntitySpec] = []
        self.metrics: list[MetricSpec] = []
        self.primary_entity: str | None = None
        self.default_agg_time_dimension: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "name": self.name,
            "table_name": self.table_name,
            "schema": self.schema,
            "description": self.description,
            "measures": [m.to_dict() for m in self.measures],
            "dimensions": [d.to_dict() for d in self.dimensions],
            "entities": [e.to_dict() for e in self.entities],
            "metrics": [m.to_dict() for m in self.metrics],
            "primary_entity": self.primary_entity,
            "default_agg_time_dimension": self.default_agg_time_dimension,
        }


class MeasureSpec:
    """Specification for a measure."""

    def __init__(
        self,
        name: str,
        agg: AggregationType,
        description: str | None = None,
        expr: str | None = None,
        agg_time_dimension: str | None = None,
        non_additive_dimension: dict[str, Any] | None = None,
        label: str | None = None,
        create_metric: bool = True,
    ) -> None:
        self.name = name
        self.agg = agg
        self.description = description
        self.expr = expr
        self.agg_time_dimension = agg_time_dimension
        self.non_additive_dimension = non_additive_dimension
        self.label = label
        self.create_metric = create_metric

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result: dict[str, Any] = {
            "name": self.name,
            "agg": self.agg.value
            if isinstance(self.agg, AggregationType)
            else self.agg,
        }
        if self.description:
            result["description"] = self.description
        if self.expr:
            result["expr"] = self.expr
        if self.agg_time_dimension:
            result["agg_time_dimension"] = self.agg_time_dimension
        if self.non_additive_dimension:
            result["non_additive_dimension"] = self.non_additive_dimension
        if self.label:
            result["label"] = self.label
        # Only include create_metric if False (True is the default)
        if not self.create_metric:
            result["create_metric"] = False
        return result


class DimensionSpec:
    """Specification for a dimension."""

    def __init__(
        self,
        name: str,
        dimension_type: DimensionType,
        description: str | None = None,
        expr: str | None = None,
        time_granularity: TimeGranularity | None = None,
        is_partition: bool = False,
        label: str | None = None,
    ) -> None:
        self.name = name
        self.dimension_type = dimension_type
        self.description = description
        self.expr = expr
        self.time_granularity = time_granularity
        self.is_partition = is_partition
        self.label = label

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result: dict[str, Any] = {
            "name": self.name,
            "type": (
                self.dimension_type.value
                if isinstance(self.dimension_type, DimensionType)
                else self.dimension_type
            ),
        }
        if self.description:
            result["description"] = self.description
        if self.expr:
            result["expr"] = self.expr
        if self.time_granularity:
            result["time_granularity"] = (
                self.time_granularity.value
                if isinstance(self.time_granularity, TimeGranularity)
                else self.time_granularity
            )
        if self.is_partition:
            result["is_partition"] = True
        if self.label:
            result["label"] = self.label
        return result


class EntitySpec:
    """Specification for an entity."""

    def __init__(
        self,
        name: str,
        entity_type: EntityType,
        description: str | None = None,
        expr: str | None = None,
        role: str | None = None,
        label: str | None = None,
    ) -> None:
        self.name = name
        self.entity_type = entity_type
        self.description = description
        self.expr = expr
        self.role = role
        self.label = label

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        result: dict[str, Any] = {
            "name": self.name,
            "type": (
                self.entity_type.value
                if isinstance(self.entity_type, EntityType)
                else self.entity_type
            ),
        }
        if self.description:
            result["description"] = self.description
        if self.expr:
            result["expr"] = self.expr
        if self.role:
            result["role"] = self.role
        if self.label:
            result["label"] = self.label
        return result


def extract_semantic_model(model: type[DeclarativeBase]) -> SemanticModelSpec | None:
    """Extract semantic model specification from a Pattern model.

    Args:
        model: A SQLAlchemy declarative model class

    Returns:
        SemanticModelSpec if the model has semantic metadata, None otherwise
    """
    # Get table info
    try:
        mapper: Mapper[Any] = inspect(model)
    except Exception:
        return None

    table = mapper.persist_selectable
    # Table.name is typed as FromClause but is actually a Table with name attr
    table_name = str(getattr(table, "name", "unknown"))
    schema = getattr(table, "schema", None)

    # Get model description from docstring
    description = model.__doc__.strip() if model.__doc__ else None

    # Create spec
    spec = SemanticModelSpec(
        name=table_name,
        table_name=table_name,
        schema=schema,
        description=description,
    )

    # Walk columns and extract semantic metadata
    has_semantic_fields = False

    for column in mapper.columns:
        col: Column[Any] = column
        semantic_info = col.info.get("semantic", {})

        if not semantic_info:
            continue

        has_semantic_fields = True
        col_name = col.name
        col_description = col.comment

        # Extract measure
        if semantic_info.get("measure"):
            agg_str = semantic_info.get("agg", "sum")
            agg = AggregationType(agg_str) if isinstance(agg_str, str) else agg_str

            measure = MeasureSpec(
                name=col_name,
                agg=agg,
                description=col_description,
                expr=semantic_info.get("expr"),
                agg_time_dimension=semantic_info.get("agg_time_dimension"),
                non_additive_dimension=semantic_info.get("non_additive_dimension"),
                label=semantic_info.get("label"),
                create_metric=semantic_info.get("create_metric", True),
            )
            spec.measures.append(measure)

        # Extract dimension
        if semantic_info.get("dimension"):
            dim_type_str = semantic_info.get("dimension_type", "categorical")
            dim_type = (
                DimensionType(dim_type_str)
                if isinstance(dim_type_str, str)
                else dim_type_str
            )

            time_gran = None
            if semantic_info.get("time_granularity"):
                time_gran_str = semantic_info["time_granularity"]
                time_gran = (
                    TimeGranularity(time_gran_str)
                    if isinstance(time_gran_str, str)
                    else time_gran_str
                )

            dimension = DimensionSpec(
                name=col_name,
                dimension_type=dim_type,
                description=col_description,
                expr=semantic_info.get("expr"),
                time_granularity=time_gran,
                is_partition=semantic_info.get("is_partition", False),
                label=semantic_info.get("label"),
            )
            spec.dimensions.append(dimension)

            # Track potential default agg_time_dimension
            if (
                dim_type == DimensionType.TIME
                and spec.default_agg_time_dimension is None
            ):
                spec.default_agg_time_dimension = col_name

        # Extract entity
        if semantic_info.get("entity"):
            ent_type_str = semantic_info.get("entity_type", "foreign")
            ent_type = (
                EntityType(ent_type_str)
                if isinstance(ent_type_str, str)
                else ent_type_str
            )

            entity = EntitySpec(
                name=col_name,
                entity_type=ent_type,
                description=col_description,
                expr=semantic_info.get("expr"),
                role=semantic_info.get("entity_role"),
                label=semantic_info.get("label"),
            )
            spec.entities.append(entity)

            # Track primary entity
            if ent_type == EntityType.PRIMARY:
                spec.primary_entity = col_name

    # Extract metrics from Pattern.metrics configuration
    from pattern_stack.atoms.semantic.metrics import extract_metrics_from_pattern

    metric_specs = extract_metrics_from_pattern(model)
    if metric_specs:
        spec.metrics.extend(metric_specs)
        has_semantic_fields = True

    # Only return if we found semantic metadata
    return spec if has_semantic_fields else None


def build_manifest_specs(
    models: Sequence[type[DeclarativeBase]],
) -> list[SemanticModelSpec]:
    """Build semantic model specifications from a list of Pattern models.

    Args:
        models: List of SQLAlchemy declarative model classes

    Returns:
        List of SemanticModelSpec for models with semantic metadata
    """
    specs = []
    for model in models:
        spec = extract_semantic_model(model)
        if spec:
            specs.append(spec)
    return specs


def specs_to_yaml(specs: list[SemanticModelSpec]) -> str:
    """Convert semantic model specs to YAML format compatible with dbt.

    Args:
        specs: List of SemanticModelSpec

    Returns:
        YAML string in dbt semantic model format
    """
    import yaml

    semantic_models = []
    for spec in specs:
        model_def: dict[str, Any] = {
            "name": spec.name,
            "model": f"ref('{spec.table_name}')",
        }

        if spec.description:
            model_def["description"] = spec.description

        if spec.default_agg_time_dimension:
            model_def["defaults"] = {
                "agg_time_dimension": spec.default_agg_time_dimension
            }

        if spec.primary_entity:
            model_def["primary_entity"] = spec.primary_entity

        if spec.entities:
            model_def["entities"] = [e.to_dict() for e in spec.entities]

        if spec.measures:
            model_def["measures"] = [m.to_dict() for m in spec.measures]

        if spec.dimensions:
            model_def["dimensions"] = [d.to_dict() for d in spec.dimensions]

        semantic_models.append(model_def)

    return yaml.dump(
        {"semantic_models": semantic_models},
        default_flow_style=False,
        sort_keys=False,
        allow_unicode=True,
    )


def build_pydantic_manifest(
    specs: list[SemanticModelSpec],
    *,
    default_schema: str | None = None,
) -> Any:
    """Convert specs to MetricFlow's PydanticSemanticManifest.

    This function requires MetricFlow and dbt-semantic-interfaces to be installed.
    Use the _metricflow module's is_available() to check before calling.

    Args:
        specs: List of SemanticModelSpec to convert
        default_schema: Default schema name for tables without explicit schema

    Returns:
        PydanticSemanticManifest instance ready for MetricFlow engine

    Raises:
        MetricFlowNotAvailableError: If MetricFlow is not installed
    """
    from pattern_stack.atoms.semantic._metricflow import get_components

    mf = get_components()

    semantic_models = [
        _spec_to_pydantic_model(spec, mf, default_schema) for spec in specs
    ]

    # Collect all metrics from all specs
    all_metrics = []
    for spec in specs:
        for metric_spec in spec.metrics:
            pydantic_metric = _convert_metric(metric_spec, mf)
            if pydantic_metric:
                all_metrics.append(pydantic_metric)

    # Get dbt-semantic-interfaces version
    try:
        from importlib.metadata import version as get_version

        dsi_version = get_version("dbt-semantic-interfaces")
    except Exception:
        dsi_version = "0.9.0"  # Fallback version

    return mf.PydanticSemanticManifest(
        semantic_models=semantic_models,
        metrics=all_metrics,
        project_configuration=mf.PydanticProjectConfiguration(
            time_spine_table_configurations=[],
            dsi_package_version=dsi_version,
        ),
        saved_queries=[],
    )


def _spec_to_pydantic_model(
    spec: SemanticModelSpec,
    mf: Any,
    default_schema: str | None,
) -> Any:
    """Convert a single SemanticModelSpec to PydanticSemanticModel.

    Args:
        spec: The spec to convert
        mf: MetricFlow components container
        default_schema: Default schema if spec doesn't have one

    Returns:
        PydanticSemanticModel instance
    """
    measures = [_convert_measure(m, mf) for m in spec.measures]
    dimensions = [_convert_dimension(d, mf) for d in spec.dimensions]
    entities = [_convert_entity(e, mf) for e in spec.entities]

    # Build defaults if we have an agg_time_dimension
    defaults = None
    if spec.default_agg_time_dimension:
        defaults = mf.PydanticSemanticModelDefaults(
            agg_time_dimension=spec.default_agg_time_dimension
        )

    return mf.PydanticSemanticModel(
        name=spec.name,
        node_relation=mf.PydanticNodeRelation(
            schema_name=spec.schema or default_schema or "public",
            alias=spec.table_name,
        ),
        defaults=defaults,
        description=spec.description,
        primary_entity=spec.primary_entity,
        entities=entities,
        measures=measures,
        dimensions=dimensions,
        label=None,
        metadata=None,
        config=None,
    )


def _convert_measure(measure: MeasureSpec, mf: Any) -> Any:
    """Convert MeasureSpec to PydanticMeasure."""
    return mf.PydanticMeasure(
        name=measure.name,
        agg=mf.AggregationType(measure.agg.value),
        description=measure.description,
        expr=measure.expr,
        agg_time_dimension=measure.agg_time_dimension,
        label=measure.label,
        agg_params=None,
        non_additive_dimension=None,  # TODO: implement conversion
        metadata=None,
        create_metric=measure.create_metric,
        config=None,
    )


def _convert_dimension(dimension: DimensionSpec, mf: Any) -> Any:
    """Convert DimensionSpec to PydanticDimension."""
    type_params = None
    if dimension.time_granularity:
        type_params = mf.PydanticDimensionTypeParams(
            time_granularity=mf.TimeGranularity(dimension.time_granularity.value)
        )

    return mf.PydanticDimension(
        name=dimension.name,
        type=mf.DimensionType(dimension.dimension_type.value),
        description=dimension.description,
        expr=dimension.expr,
        is_partition=dimension.is_partition,
        type_params=type_params,
        label=dimension.label,
        metadata=None,
        config=None,
    )


def _convert_entity(entity: EntitySpec, mf: Any) -> Any:
    """Convert EntitySpec to PydanticEntity."""
    return mf.PydanticEntity(
        name=entity.name,
        type=mf.EntityType(entity.entity_type.value),
        description=entity.description,
        expr=entity.expr,
        role=entity.role,
        label=entity.label,
        metadata=None,
        config=None,
    )


def _convert_metric(metric_spec: MetricSpec, mf: Any) -> Any:
    """Convert MetricSpec to PydanticMetric.

    Args:
        metric_spec: The metric specification to convert
        mf: MetricFlow components container

    Returns:
        PydanticMetric instance or None if conversion fails
    """
    from pattern_stack.atoms.semantic.metrics import (
        Cumulative,
        Derived,
        Ratio,
        Simple,
    )
    from pattern_stack.atoms.semantic.types import MetricType

    definition = metric_spec.definition
    metric_type = metric_spec.metric_type

    # Build type_params based on metric type
    type_params: Any = None

    if metric_type == MetricType.SIMPLE:
        if not isinstance(definition, Simple):
            return None
        # Simple metric references a measure
        type_params = mf.PydanticMetricTypeParams(
            measure=mf.PydanticMetricInputMeasure(
                name=definition.measure,
                filter=(
                    mf.PydanticWhereFilterIntersection(
                        where_filters=[
                            mf.PydanticWhereFilter(
                                where_sql_template=str(definition.filter)
                            )
                        ]
                    )
                    if definition.filter
                    else None
                ),
            ),
        )

    elif metric_type == MetricType.DERIVED:
        if not isinstance(definition, Derived):
            return None
        # Derived metric has expression and input metrics
        type_params = mf.PydanticMetricTypeParams(
            expr=definition.expr,
            metrics=[mf.PydanticMetricInput(name=m) for m in definition.metrics],
        )

    elif metric_type == MetricType.RATIO:
        if not isinstance(definition, Ratio):
            return None
        # Ratio metric has numerator and denominator
        numerator = mf.PydanticMetricInput(
            name=definition.numerator.measure
            if isinstance(definition.numerator, Simple)
            else definition.numerator,
            filter=(
                mf.PydanticWhereFilterIntersection(
                    where_filters=[
                        mf.PydanticWhereFilter(
                            where_sql_template=str(definition.numerator.filter)
                        )
                    ]
                )
                if isinstance(definition.numerator, Simple)
                and definition.numerator.filter
                else None
            ),
        )
        denominator = mf.PydanticMetricInput(
            name=definition.denominator.measure
            if isinstance(definition.denominator, Simple)
            else definition.denominator,
            filter=(
                mf.PydanticWhereFilterIntersection(
                    where_filters=[
                        mf.PydanticWhereFilter(
                            where_sql_template=str(definition.denominator.filter)
                        )
                    ]
                )
                if isinstance(definition.denominator, Simple)
                and definition.denominator.filter
                else None
            ),
        )
        type_params = mf.PydanticMetricTypeParams(
            numerator=numerator,
            denominator=denominator,
        )

    elif metric_type == MetricType.CUMULATIVE:
        if not isinstance(definition, Cumulative):
            return None
        # Cumulative metric has measure and window/grain_to_date
        window = None
        if definition.window:
            # Parse window string like "28 days" into count and granularity
            parts = definition.window.split()
            if len(parts) == 2:
                window = mf.PydanticMetricTimeWindow(
                    count=int(parts[0]),
                    granularity=parts[1].rstrip("s"),  # "days" -> "day"
                )

        type_params = mf.PydanticMetricTypeParams(
            measure=mf.PydanticMetricInputMeasure(name=definition.measure),
            window=window,
            grain_to_date=(
                mf.TimeGranularity(definition.grain_to_date.value)
                if definition.grain_to_date
                else None
            ),
        )

    else:
        # Unsupported metric type
        logger.warning("Unsupported metric type: %s", metric_type)
        return None

    # Build the metric
    return mf.PydanticMetric(
        name=metric_spec.name,
        type=mf.MetricType(metric_type.value),
        type_params=type_params,
        description=metric_spec.description,
        label=metric_spec.label,
        filter=None,
        metadata=None,
        config=None,
    )
