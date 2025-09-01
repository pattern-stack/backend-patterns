"""Test suite for RelationalPattern implementation.

This module implements comprehensive tests for the RelationalPattern class
using Test-Driven Development (TDD) methodology. Tests are written before
implementation to drive the design.
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import Index, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.events import EventCategory

# Import the abstract RelationalPattern
from pattern_stack.atoms.patterns import RelationalPattern as BaseRelationalPattern


# Create a concrete implementation for testing
class RelationalPattern(BaseRelationalPattern):
    """Concrete implementation of RelationalPattern for testing."""

    __tablename__ = "relations"

    # Add the table constraints that were removed from the abstract pattern
    __table_args__ = (
        UniqueConstraint(
            "entity_a_type",
            "entity_a_id",
            "entity_b_type",
            "entity_b_id",
            "relationship_type",
            name="uq_relationship_tuple",
        ),
        Index("ix_entity_a", "entity_a_type", "entity_a_id"),
        Index("ix_entity_b", "entity_b_type", "entity_b_id"),
        Index("ix_relationship_type", "relationship_type"),
    )


@pytest.mark.unit
class TestRelationalPatternDefinition:
    """Test RelationalPattern class definition and inheritance."""

    def test_relational_pattern_exists(self):
        """RelationalPattern class should exist and be importable."""
        # RED: This import will fail initially
        from pattern_stack.atoms.patterns import RelationalPattern

        assert RelationalPattern is not None

    def test_inherits_from_base_pattern(self):
        """RelationalPattern should inherit from BasePattern, not EventPattern."""
        from pattern_stack.atoms.patterns import BasePattern, RelationalPattern

        # Should inherit from BasePattern
        assert issubclass(RelationalPattern, BasePattern)

        # Should NOT inherit from EventPattern (no state management needed)
        from pattern_stack.atoms.patterns import EventPattern

        assert not issubclass(RelationalPattern, EventPattern)

    def test_has_entity_fields(self):
        """RelationalPattern should have entity reference fields."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Entity A fields
        assert hasattr(RelationalPattern, "entity_a_type")
        assert hasattr(RelationalPattern, "entity_a_id")

        # Entity B fields
        assert hasattr(RelationalPattern, "entity_b_type")
        assert hasattr(RelationalPattern, "entity_b_id")

    def test_has_relationship_fields(self):
        """RelationalPattern should have relationship metadata fields."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Relationship fields
        assert hasattr(RelationalPattern, "relationship_type")
        # Check for the actual field name (relationship_metadata)
        assert hasattr(RelationalPattern, "relationship_metadata")

    def test_has_lifecycle_fields(self):
        """RelationalPattern should have lifecycle management fields."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Lifecycle fields
        assert hasattr(RelationalPattern, "is_active")
        assert hasattr(RelationalPattern, "started_at")
        assert hasattr(RelationalPattern, "ended_at")

    def test_pattern_configuration(self):
        """RelationalPattern should have correct Pattern configuration."""
        from pattern_stack.atoms.patterns import RelationalPattern

        assert hasattr(RelationalPattern, "Pattern")
        pattern_config = RelationalPattern.Pattern

        # Core configuration
        assert pattern_config.entity == "relation"
        assert pattern_config.reference_prefix == "REL"

        # Change tracking configuration
        assert pattern_config.track_changes is True
        assert pattern_config.change_retention == "730d"  # Longer retention for audit

    def test_table_name_configuration(self):
        """RelationalPattern should have correct table name."""
        from pattern_stack.atoms.patterns import RelationalPattern

        assert RelationalPattern.__tablename__ == "relations"


@pytest.mark.unit
class TestRelationalFieldValidation:
    """Test field constraints and validation for RelationalPattern."""

    def test_entity_fields_required(self):
        """Entity fields should be required."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Missing entity_a_type
        with pytest.raises(ValueError, match="entity_a_type is required"):
            RelationalPattern(
                entity_a_id=uuid4(),
                entity_b_type="Project",
                entity_b_id=uuid4(),
                relationship_type="member",
            )

        # Missing entity_a_id
        with pytest.raises(ValueError, match="entity_a_id is required"):
            RelationalPattern(
                entity_a_type="User",
                entity_b_type="Project",
                entity_b_id=uuid4(),
                relationship_type="member",
            )

        # Missing entity_b_type
        with pytest.raises(ValueError, match="entity_b_type is required"):
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=uuid4(),
                entity_b_id=uuid4(),
                relationship_type="member",
            )

        # Missing entity_b_id
        with pytest.raises(ValueError, match="entity_b_id is required"):
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=uuid4(),
                entity_b_type="Project",
                relationship_type="member",
            )

    def test_prevent_self_relationship(self):
        """Should prevent entity relating to itself."""
        from pattern_stack.atoms.patterns import RelationalPattern

        entity_id = uuid4()

        # Same entity type and ID should fail
        with pytest.raises(ValueError, match="Cannot create self-relationship"):
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=entity_id,
                entity_b_type="User",
                entity_b_id=entity_id,  # Same ID
                relationship_type="follows",
            )

    def test_relationship_type_max_length(self):
        """Relationship type should enforce max length."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Valid length
        valid_type = "a" * 100
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type=valid_type,
        )
        assert rel.relationship_type == valid_type

        # Invalid length
        invalid_type = "a" * 101
        with pytest.raises(ValueError, match="exceeds maximum length"):
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=uuid4(),
                entity_b_type="Project",
                entity_b_id=uuid4(),
                relationship_type=invalid_type,
            )

    def test_metadata_default_value(self):
        """Metadata should default to empty dict."""
        from pattern_stack.atoms.patterns import RelationalPattern

        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        # Note: we use metadata in the API but it's stored as relationship_metadata
        assert rel.relationship_metadata == {}

    def test_is_active_default_value(self):
        """Is_active should default to True."""
        from pattern_stack.atoms.patterns import RelationalPattern

        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        assert rel.is_active is True

    def test_started_at_default_value(self):
        """Started_at should default to current time."""
        from pattern_stack.atoms.patterns import RelationalPattern

        before = datetime.now(UTC)
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        after = datetime.now(UTC)

        assert before <= rel.started_at <= after

    def test_lifecycle_validation(self):
        """Started_at must be before ended_at."""
        from pattern_stack.atoms.patterns import RelationalPattern

        now = datetime.now(UTC)
        yesterday = now - timedelta(days=1)
        tomorrow = now + timedelta(days=1)

        # Valid: started before ended
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            started_at=yesterday,
            ended_at=tomorrow,
        )
        assert rel.started_at < rel.ended_at

        # Invalid: ended before started
        with pytest.raises(ValueError, match="ended_at must be after started_at"):
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=uuid4(),
                entity_b_type="Project",
                entity_b_id=uuid4(),
                relationship_type="member",
                started_at=tomorrow,
                ended_at=yesterday,
            )

    @pytest.mark.asyncio
    async def test_composite_unique_constraint(self, db):
        """Should enforce unique relationship tuple."""
        from pattern_stack.atoms.patterns import RelationalPattern

        user_id = uuid4()
        project_id = uuid4()

        # First relationship
        rel1 = RelationalPattern(
            entity_a_type="User",
            entity_a_id=user_id,
            entity_b_type="Project",
            entity_b_id=project_id,
            relationship_type="member",
        )
        db.add(rel1)
        await db.commit()

        # Duplicate relationship (same tuple)
        rel2 = RelationalPattern(
            entity_a_type="User",
            entity_a_id=user_id,
            entity_b_type="Project",
            entity_b_id=project_id,
            relationship_type="member",
        )
        db.add(rel2)

        # Should raise IntegrityError
        with pytest.raises(IntegrityError):
            await db.commit()

    @pytest.mark.asyncio
    async def test_different_relationship_types_allowed(self, db):
        """Same entities can have different relationship types."""
        from pattern_stack.atoms.patterns import RelationalPattern

        user_id = uuid4()
        project_id = uuid4()

        # First relationship type
        rel1 = RelationalPattern(
            entity_a_type="User",
            entity_a_id=user_id,
            entity_b_type="Project",
            entity_b_id=project_id,
            relationship_type="member",
        )
        db.add(rel1)
        await db.commit()

        # Different relationship type for same entities
        rel2 = RelationalPattern(
            entity_a_type="User",
            entity_a_id=user_id,
            entity_b_type="Project",
            entity_b_id=project_id,
            relationship_type="owner",  # Different type
        )
        db.add(rel2)
        await db.commit()  # Should succeed

        # Verify both exist
        result = await db.execute(
            select(RelationalPattern).where(
                RelationalPattern.entity_a_id == user_id,
                RelationalPattern.entity_b_id == project_id,
            )
        )
        relationships = result.scalars().all()
        assert len(relationships) == 2
        types = {r.relationship_type for r in relationships}
        assert types == {"member", "owner"}


@pytest.mark.unit
class TestRelationalBusinessLogic:
    """Test RelationalPattern business logic and methods."""

    def test_reference_number_generation(self):
        """Reference number should be generated with REL prefix."""
        from pattern_stack.atoms.patterns import RelationalPattern

        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        assert rel.reference_number.startswith("REL-")

    def test_validate_method_exists(self):
        """RelationalPattern should have a validate method."""
        from pattern_stack.atoms.patterns import RelationalPattern

        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        assert hasattr(rel, "validate")
        assert callable(rel.validate)

    def test_metadata_json_storage(self):
        """Metadata should support JSON storage."""
        from pattern_stack.atoms.patterns import RelationalPattern

        metadata = {
            "role": "admin",
            "permissions": ["read", "write", "delete"],
            "joined_date": "2024-01-01",
            "score": 95.5,
        }

        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            metadata=metadata,  # Can pass as metadata
        )

        # But it's stored as relationship_metadata
        assert rel.relationship_metadata == metadata
        assert rel.relationship_metadata["role"] == "admin"
        assert len(rel.relationship_metadata["permissions"]) == 3

    @pytest.mark.asyncio
    async def test_bidirectional_query_support(self, db):
        """Should support querying relationships from both directions."""
        from pattern_stack.atoms.patterns import RelationalPattern

        user_id = uuid4()
        project1_id = uuid4()
        project2_id = uuid4()
        project3_id = uuid4()

        # Create multiple relationships
        relationships = [
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=user_id,
                entity_b_type="Project",
                entity_b_id=project1_id,
                relationship_type="member",
            ),
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=user_id,
                entity_b_type="Project",
                entity_b_id=project2_id,
                relationship_type="owner",
            ),
            RelationalPattern(
                entity_a_type="User",
                entity_a_id=user_id,
                entity_b_type="Project",
                entity_b_id=project3_id,
                relationship_type="member",
            ),
        ]

        for rel in relationships:
            db.add(rel)
        await db.commit()

        # Query from entity A perspective (user's projects)
        result = await db.execute(
            select(RelationalPattern).where(
                RelationalPattern.entity_a_type == "User",
                RelationalPattern.entity_a_id == user_id,
            )
        )
        user_projects = result.scalars().all()
        assert len(user_projects) == 3

        # Query from entity B perspective (project's users)
        result = await db.execute(
            select(RelationalPattern).where(
                RelationalPattern.entity_b_type == "Project",
                RelationalPattern.entity_b_id == project1_id,
            )
        )
        project_users = result.scalars().all()
        assert len(project_users) == 1
        assert project_users[0].entity_a_id == user_id


@pytest.mark.unit
class TestRelationalQueryMethods:
    """Test query methods for RelationalPattern."""

    @pytest.mark.asyncio
    async def test_get_relations_for_entity_method(self, db):
        """Should retrieve all relations for a given entity."""
        from pattern_stack.atoms.patterns import RelationalPattern

        entity_id = uuid4()

        # Create relationships where entity is in position A
        rel1 = RelationalPattern(
            entity_a_type="User",
            entity_a_id=entity_id,
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )

        # Create relationships where entity is in position B
        rel2 = RelationalPattern(
            entity_a_type="Team",
            entity_a_id=uuid4(),
            entity_b_type="User",
            entity_b_id=entity_id,
            relationship_type="member",
        )

        db.add_all([rel1, rel2])
        await db.commit()

        # Get all relations for the entity
        relations = await RelationalPattern.get_relations_for_entity(
            db, entity_id, "User"
        )

        assert len(relations) == 2
        relation_ids = {r.id for r in relations}
        assert rel1.id in relation_ids
        assert rel2.id in relation_ids

    @pytest.mark.asyncio
    async def test_get_active_relations_method(self, db):
        """Should retrieve only active relationships."""
        from pattern_stack.atoms.patterns import RelationalPattern

        entity_id = uuid4()

        # Create active and inactive relationships
        active_rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=entity_id,
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            is_active=True,
        )

        inactive_rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=entity_id,
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            is_active=False,
        )

        db.add_all([active_rel, inactive_rel])
        await db.commit()

        # Get only active relations
        active_relations = await RelationalPattern.get_active_relations(
            db, entity_id, "User"
        )

        assert len(active_relations) == 1
        assert active_relations[0].id == active_rel.id


@pytest.mark.integration
class TestRelationalChangeTracking:
    """Test change tracking integration for RelationalPattern."""

    @pytest.mark.asyncio
    async def test_relationship_changes_are_tracked(self, db, mock_event_store: Mock):
        """Changes to relationship fields should emit change events."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Create relationship
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        db.add(rel)
        await db.commit()

        # Clear any creation events
        mock_event_store.emit.reset_mock()

        # Modify relationship type
        rel.relationship_type = "owner"
        await db.commit()

        # Verify change event was emitted
        mock_event_store.emit.assert_called()

        # Find the CHANGE event
        change_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if hasattr(call[0][0], "event_category")
            and call[0][0].event_category == EventCategory.CHANGE
        ]

        assert len(change_events) > 0
        event_data = change_events[0]
        assert event_data.field_name == "relationship_type"
        assert event_data.old_value == "member"
        assert event_data.new_value == "owner"

    @pytest.mark.asyncio
    async def test_metadata_changes_are_tracked(self, db, mock_event_store: Mock):
        """Changes to metadata should be tracked."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Create relationship with metadata
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            metadata={"role": "developer"},
        )
        db.add(rel)
        await db.commit()

        # Clear any creation events
        mock_event_store.emit.reset_mock()

        # Modify metadata (using the actual field name)
        rel.relationship_metadata = {"role": "admin", "level": 5}
        await db.commit()

        # Verify change event was emitted for relationship_metadata (the actual field)
        change_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if hasattr(call[0][0], "field_name")
            and call[0][0].field_name == "relationship_metadata"
        ]

        assert len(change_events) > 0

    @pytest.mark.asyncio
    async def test_lifecycle_changes_are_tracked(self, db, mock_event_store: Mock):
        """Lifecycle changes (is_active, ended_at) should be tracked."""
        from pattern_stack.atoms.patterns import RelationalPattern

        # Create active relationship
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            is_active=True,
        )
        db.add(rel)
        await db.commit()

        # Clear any creation events
        mock_event_store.emit.reset_mock()

        # Deactivate relationship
        rel.is_active = False
        rel.ended_at = datetime.now(UTC)
        await db.commit()

        # Check for is_active change event
        is_active_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if hasattr(call[0][0], "field_name")
            and call[0][0].field_name == "is_active"
        ]
        assert len(is_active_events) > 0
        assert is_active_events[0].old_value is True
        assert is_active_events[0].new_value is False

        # Check for ended_at change event
        ended_at_events = [
            call[0][0]
            for call in mock_event_store.emit.call_args_list
            if hasattr(call[0][0], "field_name") and call[0][0].field_name == "ended_at"
        ]
        assert len(ended_at_events) > 0
        assert ended_at_events[0].old_value is None
        assert ended_at_events[0].new_value is not None


@pytest.mark.performance
class TestRelationalPerformance:
    """Performance benchmarks for RelationalPattern operations."""

    @pytest.mark.asyncio
    async def test_large_relationship_set_query_performance(self, db):
        """Relationship queries should be performant with many relationships."""
        from pattern_stack.atoms.patterns import RelationalPattern
        from pattern_stack.testing.performance import (
            assert_performance,
            measure_performance,
        )

        # Create a user with many project relationships
        user_id = uuid4()
        relationships = []

        for i in range(100):
            rel = RelationalPattern(
                entity_a_type="User",
                entity_a_id=user_id,
                entity_b_type="Project",
                entity_b_id=uuid4(),
                relationship_type="member" if i % 2 == 0 else "owner",
                metadata={"index": i},
            )
            relationships.append(rel)

        db.add_all(relationships)
        await db.commit()

        # Measure query time for user's relationships
        with measure_performance("large relationship set query") as perf:
            result = await db.execute(
                select(RelationalPattern).where(
                    RelationalPattern.entity_a_type == "User",
                    RelationalPattern.entity_a_id == user_id,
                )
            )
            user_relations = result.scalars().all()

        # Verify correctness
        assert len(user_relations) == 100

        # Performance assertion with adaptive threshold
        assert_performance(
            perf.elapsed_time,
            base_threshold=0.05,  # 50ms base threshold
            operation="Large relationship query (100 relations)",
            warn_only=True,  # Warn instead of fail in CI
        )

    @pytest.mark.asyncio
    async def test_relationship_type_filtering_performance(self, db):
        """Filtering by relationship type should be efficient."""
        from pattern_stack.atoms.patterns import RelationalPattern
        from pattern_stack.testing.performance import (
            assert_performance,
            measure_performance,
        )

        # Create many relationships with different types
        relationships = []
        for i in range(200):
            rel = RelationalPattern(
                entity_a_type="User",
                entity_a_id=uuid4(),
                entity_b_type="Project",
                entity_b_id=uuid4(),
                relationship_type=f"type_{i % 10}",  # 10 different types
            )
            relationships.append(rel)

        db.add_all(relationships)
        await db.commit()

        # Measure query time for specific relationship type
        with measure_performance("relationship type filtering") as perf:
            result = await db.execute(
                select(RelationalPattern).where(
                    RelationalPattern.relationship_type == "type_5"
                )
            )
            filtered_relations = result.scalars().all()

        # Verify correctness
        assert len(filtered_relations) == 20  # 200 / 10 types

        # Performance assertion with adaptive threshold
        assert_performance(
            perf.elapsed_time,
            base_threshold=0.03,  # 30ms base threshold
            operation="Relationship type filter (200 records)",
            warn_only=True,  # Warn instead of fail in CI
        )
