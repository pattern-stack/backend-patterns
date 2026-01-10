"""Tests for semantic manifest builder."""

from decimal import Decimal

import pytest
from sqlalchemy import Column, Date, Numeric, String
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import DeclarativeBase

from pattern_stack.atoms.semantic.manifest import (
    DimensionSpec,
    EntitySpec,
    MeasureSpec,
    SemanticModelSpec,
    build_manifest_specs,
    extract_semantic_model,
    specs_to_yaml,
)
from pattern_stack.atoms.semantic.types import (
    AggregationType,
    DimensionType,
    EntityType,
    TimeGranularity,
)


class Base(DeclarativeBase):
    """Test base class."""

    pass


class TestExtractSemanticModel:
    """Tests for extract_semantic_model function."""

    def test_extract_model_with_semantic_metadata(self) -> None:
        """Extract semantic model from a model with semantic metadata."""

        class Order(Base):
            __tablename__ = "orders"

            id = Column(
                PgUUID(as_uuid=True),
                primary_key=True,
                info={"semantic": {"entity": True, "entity_type": "primary"}},
            )
            amount = Column(
                Numeric(10, 2),
                info={"semantic": {"measure": True, "agg": "sum"}},
            )
            status = Column(
                String(50),
                info={"semantic": {"dimension": True, "dimension_type": "categorical"}},
            )

        spec = extract_semantic_model(Order)

        assert spec is not None
        assert spec.name == "orders"
        assert spec.primary_entity == "id"
        assert len(spec.measures) == 1
        assert len(spec.dimensions) == 1
        assert len(spec.entities) == 1

    def test_extract_model_without_semantic_metadata(self) -> None:
        """Model without semantic metadata returns None."""

        class PlainModel(Base):
            __tablename__ = "plain_models"

            id = Column(PgUUID(as_uuid=True), primary_key=True)
            name = Column(String(100))

        spec = extract_semantic_model(PlainModel)
        assert spec is None

    def test_extract_measure_details(self) -> None:
        """Measure spec should capture all details."""

        class Revenue(Base):
            __tablename__ = "revenue"

            id = Column(PgUUID(as_uuid=True), primary_key=True)
            amount = Column(
                Numeric(10, 2),
                comment="Revenue amount",
                info={
                    "semantic": {
                        "measure": True,
                        "agg": "sum",
                        "agg_time_dimension": "created_at",
                        "label": "Total Revenue",
                    }
                },
            )

        spec = extract_semantic_model(Revenue)
        assert spec is not None

        measure = spec.measures[0]
        assert measure.name == "amount"
        assert measure.agg == AggregationType.SUM
        assert measure.description == "Revenue amount"
        assert measure.agg_time_dimension == "created_at"
        assert measure.label == "Total Revenue"

    def test_extract_dimension_details(self) -> None:
        """Dimension spec should capture all details."""

        class TimeSeries(Base):
            __tablename__ = "time_series"

            id = Column(PgUUID(as_uuid=True), primary_key=True)
            event_date = Column(
                Date,
                comment="Event date",
                info={
                    "semantic": {
                        "dimension": True,
                        "dimension_type": "time",
                        "time_granularity": "day",
                        "is_partition": True,
                    }
                },
            )

        spec = extract_semantic_model(TimeSeries)
        assert spec is not None

        dimension = spec.dimensions[0]
        assert dimension.name == "event_date"
        assert dimension.dimension_type == DimensionType.TIME
        assert dimension.time_granularity == TimeGranularity.DAY
        assert dimension.is_partition is True

    def test_extract_entity_details(self) -> None:
        """Entity spec should capture all details."""

        class Employee(Base):
            __tablename__ = "employees"

            id = Column(
                PgUUID(as_uuid=True),
                primary_key=True,
                info={"semantic": {"entity": True, "entity_type": "primary"}},
            )
            manager_id = Column(
                PgUUID(as_uuid=True),
                info={
                    "semantic": {
                        "entity": True,
                        "entity_type": "foreign",
                        "entity_role": "manager",
                    }
                },
            )

        spec = extract_semantic_model(Employee)
        assert spec is not None

        # Check primary entity
        primary = next(e for e in spec.entities if e.name == "id")
        assert primary.entity_type == EntityType.PRIMARY

        # Check foreign entity with role
        foreign = next(e for e in spec.entities if e.name == "manager_id")
        assert foreign.entity_type == EntityType.FOREIGN
        assert foreign.role == "manager"

    def test_default_agg_time_dimension_detection(self) -> None:
        """First time dimension should become default agg_time_dimension."""

        class Events(Base):
            __tablename__ = "events"

            id = Column(PgUUID(as_uuid=True), primary_key=True)
            created_at = Column(
                Date,
                info={"semantic": {"dimension": True, "dimension_type": "time"}},
            )
            updated_at = Column(
                Date,
                info={"semantic": {"dimension": True, "dimension_type": "time"}},
            )

        spec = extract_semantic_model(Events)
        assert spec is not None
        assert spec.default_agg_time_dimension == "created_at"


class TestBuildManifestSpecs:
    """Tests for build_manifest_specs function."""

    def test_build_from_multiple_models(self) -> None:
        """Build specs from multiple models."""

        class ModelA(Base):
            __tablename__ = "model_a"
            id = Column(PgUUID(as_uuid=True), primary_key=True)
            value = Column(
                Numeric, info={"semantic": {"measure": True, "agg": "sum"}}
            )

        class ModelB(Base):
            __tablename__ = "model_b"
            id = Column(PgUUID(as_uuid=True), primary_key=True)
            count = Column(
                Numeric, info={"semantic": {"measure": True, "agg": "count"}}
            )

        specs = build_manifest_specs([ModelA, ModelB])
        assert len(specs) == 2
        assert {s.name for s in specs} == {"model_a", "model_b"}

    def test_filters_models_without_semantic(self) -> None:
        """Models without semantic metadata are filtered out."""

        class SemanticModel(Base):
            __tablename__ = "semantic_model"
            id = Column(PgUUID(as_uuid=True), primary_key=True)
            value = Column(
                Numeric, info={"semantic": {"measure": True, "agg": "sum"}}
            )

        class PlainModel(Base):
            __tablename__ = "plain_model_2"
            id = Column(PgUUID(as_uuid=True), primary_key=True)
            name = Column(String(100))

        specs = build_manifest_specs([SemanticModel, PlainModel])
        assert len(specs) == 1
        assert specs[0].name == "semantic_model"


class TestSpecsToYaml:
    """Tests for specs_to_yaml function."""

    def test_yaml_output_format(self) -> None:
        """YAML output should be in dbt semantic model format."""
        spec = SemanticModelSpec(
            name="orders",
            table_name="orders",
            description="Order data",
        )
        spec.primary_entity = "id"
        spec.default_agg_time_dimension = "created_at"
        spec.entities.append(
            EntitySpec(name="id", entity_type=EntityType.PRIMARY)
        )
        spec.measures.append(
            MeasureSpec(name="amount", agg=AggregationType.SUM)
        )
        spec.dimensions.append(
            DimensionSpec(
                name="created_at",
                dimension_type=DimensionType.TIME,
                time_granularity=TimeGranularity.DAY,
            )
        )

        yaml_str = specs_to_yaml([spec])

        # Check structure
        assert "semantic_models:" in yaml_str
        assert "name: orders" in yaml_str
        assert "primary_entity: id" in yaml_str
        assert "entities:" in yaml_str
        assert "measures:" in yaml_str
        assert "dimensions:" in yaml_str

    def test_yaml_contains_model_ref(self) -> None:
        """YAML should contain model ref for dbt."""
        spec = SemanticModelSpec(name="orders", table_name="orders")
        spec.measures.append(
            MeasureSpec(name="amount", agg=AggregationType.SUM)
        )

        yaml_str = specs_to_yaml([spec])
        assert "model: ref('orders')" in yaml_str


class TestSpecToDictMethods:
    """Tests for spec to_dict methods."""

    def test_measure_spec_to_dict(self) -> None:
        """MeasureSpec.to_dict should produce correct output."""
        spec = MeasureSpec(
            name="revenue",
            agg=AggregationType.SUM,
            description="Total revenue",
            expr="COALESCE(amount, 0)",
            label="Revenue",
        )
        result = spec.to_dict()

        assert result["name"] == "revenue"
        assert result["agg"] == "sum"
        assert result["description"] == "Total revenue"
        assert result["expr"] == "COALESCE(amount, 0)"
        assert result["label"] == "Revenue"

    def test_dimension_spec_to_dict(self) -> None:
        """DimensionSpec.to_dict should produce correct output."""
        spec = DimensionSpec(
            name="event_date",
            dimension_type=DimensionType.TIME,
            time_granularity=TimeGranularity.DAY,
            is_partition=True,
        )
        result = spec.to_dict()

        assert result["name"] == "event_date"
        assert result["type"] == "time"
        assert result["time_granularity"] == "day"
        assert result["is_partition"] is True

    def test_entity_spec_to_dict(self) -> None:
        """EntitySpec.to_dict should produce correct output."""
        spec = EntitySpec(
            name="user_id",
            entity_type=EntityType.FOREIGN,
            role="owner",
        )
        result = spec.to_dict()

        assert result["name"] == "user_id"
        assert result["type"] == "foreign"
        assert result["role"] == "owner"
