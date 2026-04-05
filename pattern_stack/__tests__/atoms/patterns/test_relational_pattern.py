"""Test suite for RelationalPattern implementation.

This module implements comprehensive tests for the RelationalPattern class
using Test-Driven Development (TDD) methodology. Tests are written before
implementation to drive the design.
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.patterns import RelationalPattern as BaseRelationalPattern
from pattern_stack.atoms.shared.events import EventCategory

# Use the shared concrete test implementation
from pattern_stack.testing.patterns_fixtures import (
    TestAliasedRelationalPattern as AliasedRelational,
)
from pattern_stack.testing.patterns_fixtures import (
    TestRelationalPattern as RelationalPattern,
)


@pytest.mark.unit
class TestRelationalPatternDefinition:
    """Test RelationalPattern class definition and inheritance."""

    def test_relational_pattern_exists(self):
        """RelationalPattern class should exist and be importable."""
        # RED: This import will fail initially
        # Use our concrete test implementation

        assert RelationalPattern is not None

    def test_inherits_from_base_pattern(self):
        """RelationalPattern should inherit from BasePattern, not EventPattern."""
        # Use our concrete test implementation
        from pattern_stack.atoms.patterns import BasePattern

        # Should inherit from BasePattern
        assert issubclass(RelationalPattern, BasePattern)

        # Should NOT inherit from EventPattern (no state management needed)
        from pattern_stack.atoms.patterns import EventPattern

        assert not issubclass(RelationalPattern, EventPattern)

    def test_has_entity_fields(self):
        """RelationalPattern should have entity reference fields."""
        # Use our concrete test implementation

        # Entity A fields
        assert hasattr(RelationalPattern, "entity_a_type")
        assert hasattr(RelationalPattern, "entity_a_id")

        # Entity B fields
        assert hasattr(RelationalPattern, "entity_b_type")
        assert hasattr(RelationalPattern, "entity_b_id")

    def test_has_relationship_fields(self):
        """RelationalPattern should have relationship metadata fields."""
        # Use our concrete test implementation

        # Relationship fields
        assert hasattr(RelationalPattern, "relationship_type")
        # Check for the actual field name (relationship_metadata)
        assert hasattr(RelationalPattern, "relationship_metadata")

    def test_has_lifecycle_fields(self):
        """RelationalPattern should have lifecycle management fields."""
        # Use our concrete test implementation

        # Lifecycle fields
        assert hasattr(RelationalPattern, "is_active")
        assert hasattr(RelationalPattern, "started_at")
        assert hasattr(RelationalPattern, "ended_at")

    def test_pattern_configuration(self):
        """RelationalPattern should have correct Pattern configuration."""
        # Use our concrete test implementation

        assert hasattr(RelationalPattern, "Pattern")
        pattern_config = RelationalPattern.Pattern

        # Core configuration
        assert pattern_config.entity == "relation"
        assert pattern_config.reference_prefix == "REL"

        # Change tracking configuration
        assert pattern_config.track_changes is True
        assert pattern_config.change_retention == "730d"  # Longer retention for audit

    def test_table_name_configuration(self):
        """Concrete RelationalPattern implementation should have correct table name."""
        # Test our concrete implementation, not the abstract base
        assert RelationalPattern.__tablename__ == "test_relations"


@pytest.mark.unit
class TestRelationalFieldValidation:
    """Test field constraints and validation for RelationalPattern."""

    def test_entity_fields_required(self):
        """Entity fields should be required."""
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        await rel1.ensure_reference_number(db)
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
        await rel2.ensure_reference_number(db)
        db.add(rel2)

        # Should raise IntegrityError
        with pytest.raises(IntegrityError):
            await db.commit()

    @pytest.mark.asyncio
    async def test_different_relationship_types_allowed(self, db):
        """Same entities can have different relationship types."""
        # Use our concrete test implementation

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
        await rel1.ensure_reference_number(db)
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
        await rel2.ensure_reference_number(db)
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

    @pytest.mark.asyncio
    async def test_reference_number_generation(self, db):
        """Reference number should be generated with REL prefix via DB sequence."""
        # Use our concrete test implementation

        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        await rel.ensure_reference_number(db)
        assert rel.reference_number.startswith("REL-")

    def test_validate_method_exists(self):
        """RelationalPattern should have a validate method."""
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
        # Use our concrete test implementation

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
            await rel.ensure_reference_number(db)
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
        # Use our concrete test implementation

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

        await rel1.ensure_reference_number(db)
        await rel2.ensure_reference_number(db)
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
        # Use our concrete test implementation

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

        await active_rel.ensure_reference_number(db)
        await inactive_rel.ensure_reference_number(db)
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
        # Use our concrete test implementation

        # Create relationship
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
        )
        await rel.ensure_reference_number(db)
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
        # Use our concrete test implementation

        # Create relationship with metadata
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            metadata={"role": "developer"},
        )
        await rel.ensure_reference_number(db)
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
        # Use our concrete test implementation

        # Create active relationship
        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=uuid4(),
            entity_b_type="Project",
            entity_b_id=uuid4(),
            relationship_type="member",
            is_active=True,
        )
        await rel.ensure_reference_number(db)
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
        # Use our concrete test implementation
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

        for rel in relationships:
            await rel.ensure_reference_number(db)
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
        # Use our concrete test implementation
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

        for rel in relationships:
            await rel.ensure_reference_number(db)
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


@pytest.mark.unit
class TestRelationalEntityAliases:
    """Test entity alias support for RelationalPattern."""

    def test_alias_properties_generated(self):
        """Alias properties should be auto-generated from Pattern config."""
        assert hasattr(AliasedRelational, "user_id")
        assert hasattr(AliasedRelational, "user_type")
        assert hasattr(AliasedRelational, "project_id")
        assert hasattr(AliasedRelational, "project_type")

    def test_alias_properties_return_correct_values(self):
        """Alias properties should map to underlying entity fields."""
        user_id = uuid4()
        project_id = uuid4()

        rel = AliasedRelational(user_id=user_id, project_id=project_id)

        assert rel.user_id == user_id
        assert rel.user_id == rel.entity_a_id
        assert rel.user_type == "user"
        assert rel.user_type == rel.entity_a_type

        assert rel.project_id == project_id
        assert rel.project_id == rel.entity_b_id
        assert rel.project_type == "project"
        assert rel.project_type == rel.entity_b_type

    def test_init_kwarg_translation(self):
        """Alias kwargs in __init__ should be translated to entity fields."""
        user_id = uuid4()
        project_id = uuid4()

        rel = AliasedRelational(user_id=user_id, project_id=project_id)

        assert rel.entity_a_id == user_id
        assert rel.entity_b_id == project_id

    def test_default_entity_types_applied(self):
        """Default entity types from Pattern should be applied automatically."""
        rel = AliasedRelational(user_id=uuid4(), project_id=uuid4())

        assert rel.entity_a_type == "user"
        assert rel.entity_b_type == "project"

    def test_default_relationship_type_applied(self):
        """Default relationship type from Pattern should be applied."""
        rel = AliasedRelational(user_id=uuid4(), project_id=uuid4())

        assert rel.relationship_type == "member"

    def test_explicit_types_override_defaults(self):
        """Explicitly passed types should override Pattern defaults."""
        rel = AliasedRelational(
            user_id=uuid4(),
            user_type="admin_user",
            project_id=uuid4(),
            project_type="workspace",
            relationship_type="owner",
        )

        assert rel.entity_a_type == "admin_user"
        assert rel.entity_b_type == "workspace"
        assert rel.relationship_type == "owner"

    def test_raw_entity_kwargs_still_work(self):
        """Direct entity_a/b kwargs should still work (backward compat)."""
        user_id = uuid4()
        project_id = uuid4()

        rel = AliasedRelational(
            entity_a_type="custom_user",
            entity_a_id=user_id,
            entity_b_type="custom_project",
            entity_b_id=project_id,
            relationship_type="contributor",
        )

        assert rel.entity_a_id == user_id
        assert rel.entity_b_id == project_id
        assert rel.entity_a_type == "custom_user"
        assert rel.relationship_type == "contributor"
        # Alias properties still read the underlying fields
        assert rel.user_id == user_id
        assert rel.project_type == "custom_project"

    def test_no_aliases_backward_compatible(self):
        """Pattern without aliases should work exactly as before."""
        user_id = uuid4()
        project_id = uuid4()

        rel = RelationalPattern(
            entity_a_type="User",
            entity_a_id=user_id,
            entity_b_type="Project",
            entity_b_id=project_id,
            relationship_type="member",
        )

        assert rel.entity_a_id == user_id
        assert not hasattr(rel.__class__.__dict__, "user_id")

    def test_explicit_property_not_overridden(self):
        """Manually defined properties should not be replaced by aliases."""

        class CustomRelational(BaseRelationalPattern):
            __tablename__ = "test_custom_aliased"

            class Pattern:
                entity = "custom_rel"
                reference_prefix = "CR"
                entity_a_alias = "user"
                entity_b_alias = "project"
                entity_a_default_type = "user"
                entity_b_default_type = "project"
                default_relationship_type = "member"

            @property
            def user_id(self) -> UUID:
                """Custom property that should be preserved."""
                return self.entity_a_id

        rel = CustomRelational(user_id=uuid4(), project_id=uuid4())

        # The custom property should still be in the class dict
        assert "user_id" in CustomRelational.__dict__
        # Auto-generated project_id should exist
        assert "project_id" in CustomRelational.__dict__
        assert isinstance(rel.user_id, UUID)
        assert isinstance(rel.project_id, UUID)

    def test_alias_map_stored_on_class(self):
        """_entity_alias_map should be set on the class for introspection."""
        alias_map = AliasedRelational._entity_alias_map

        assert alias_map["user_id"] == "entity_a_id"
        assert alias_map["user_type"] == "entity_a_type"
        assert alias_map["project_id"] == "entity_b_id"
        assert alias_map["project_type"] == "entity_b_type"

    def test_no_alias_map_without_config(self):
        """Classes without aliases should not have _entity_alias_map."""
        assert not hasattr(RelationalPattern, "_entity_alias_map")

    def test_self_relationship_prevented_with_aliases(self):
        """Self-relationship validation should work through aliases."""
        entity_id = uuid4()

        with pytest.raises(ValueError, match="Cannot create self-relationship"):
            AliasedRelational(
                user_id=entity_id,
                user_type="user",
                project_id=entity_id,
                project_type="user",
            )

    def test_validation_works_with_aliases(self):
        """Standard validation (lifecycle, metadata) should work with aliases."""
        now = datetime.now(UTC)
        tomorrow = now + timedelta(days=1)

        with pytest.raises(ValueError, match="ended_at must be after started_at"):
            AliasedRelational(
                user_id=uuid4(),
                project_id=uuid4(),
                started_at=tomorrow,
                ended_at=now,
            )
