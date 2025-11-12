"""Comprehensive tests for agent-level permissions in API facade pattern.

This test suite validates the 4-level permission hierarchy introduced in BE-143:
- Public (unauthenticated)
- Agent (AI agents)
- Owner (resource owners)
- Admin (administrators)

Test Categories:
1. Schema Selection Tests (5 tests): Verify correct schema selection based on viewer role
2. Agent Detection Tests (5 tests): Validate _is_agent() detection methods
3. Backward Compatibility Tests (3 tests): Ensure 3-level APIs still work
4. Edge Cases (4 tests): Handle None viewers, missing attributes, etc.

Related Issues:
- BE-142: Epic for agent-level permissions
- BE-143: Implementation of TAgent type parameter and agent_schema
- BE-144: This comprehensive test suite
"""

from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from pattern_stack.molecules.apis.base import SchemaBasedAPIBase

# ============================================================================
# Test Fixtures - Mock Schemas
# ============================================================================


class MockPublicSchema(BaseModel):
    """Public schema - minimal fields for unauthenticated viewers."""

    model_config = {"from_attributes": True}

    id: UUID
    name: str


class MockAgentSchema(BaseModel):
    """Agent schema - additional context for AI agents."""

    model_config = {"from_attributes": True}

    id: UUID
    name: str
    description: str
    status: str


class MockOwnerSchema(BaseModel):
    """Owner schema - private fields for resource owners."""

    model_config = {"from_attributes": True}

    id: UUID
    name: str
    description: str
    status: str
    private_notes: str
    strategy: str


class MockAdminSchema(BaseModel):
    """Admin schema - all fields including audit data."""

    model_config = {"from_attributes": True}

    id: UUID
    name: str
    description: str
    status: str
    private_notes: str
    strategy: str
    created_by: UUID
    audit_log: list[str]


# ============================================================================
# Test Fixtures - Mock Models
# ============================================================================


class MockModel(BaseModel):
    """Mock domain model for testing.

    Using Pydantic BaseModel to ensure compatibility with schema validation.
    """

    model_config = {"from_attributes": True}

    id: UUID = Field(default_factory=uuid4)
    name: str = "Test Resource"
    description: str = "Test description"
    status: str = "active"
    private_notes: str = "Private notes"
    strategy: str = "Test strategy"
    created_by: UUID = Field(default_factory=uuid4)
    audit_log: list[str] = Field(default_factory=lambda: ["created", "updated"])
    owner_id: UUID = Field(default_factory=uuid4)


# ============================================================================
# Test Fixtures - Mock Viewers
# ============================================================================


class MockPublicViewer:
    """Mock unauthenticated viewer (None is also used)."""


class MockAgentViewer:
    """Mock AI agent viewer with is_agent flag."""

    def __init__(self, agent_id: UUID | None = None):
        self.id = agent_id or uuid4()
        self.is_agent = True
        self.agent_scope = "read:all"


class MockAgentViewerByType:
    """Mock AI agent viewer detected by user_type."""

    def __init__(self, agent_id: UUID | None = None):
        self.id = agent_id or uuid4()
        self.user_type = "agent"


class MockAgentViewerByScope:
    """Mock AI agent viewer detected by agent_scope attribute."""

    def __init__(self, agent_id: UUID | None = None):
        self.id = agent_id or uuid4()
        self.agent_scope = "read:all"


class MockOwnerViewer:
    """Mock resource owner viewer."""

    def __init__(self, owner_id: UUID | None = None):
        self.id = owner_id or uuid4()
        self.is_superuser = False


class MockAdminViewer:
    """Mock administrator viewer."""

    def __init__(self, admin_id: UUID | None = None):
        self.id = admin_id or uuid4()
        self.is_superuser = True


# ============================================================================
# Test Fixtures - Mock API Classes
# ============================================================================


class MockAPI4Level(
    SchemaBasedAPIBase[
        MockModel, MockPublicSchema, MockAgentSchema, MockOwnerSchema, MockAdminSchema
    ]
):
    """Mock API with 4-level hierarchy (including agent)."""

    public_schema = MockPublicSchema
    agent_schema = MockAgentSchema
    owner_schema = MockOwnerSchema
    admin_schema = MockAdminSchema

    def _is_owner(self, viewer: Any, resource: MockModel) -> bool:
        """Check if viewer owns the resource."""
        if viewer is None:
            return False
        return hasattr(viewer, "id") and viewer.id == resource.owner_id


class MockAPI3Level(
    SchemaBasedAPIBase[
        MockModel, MockPublicSchema, MockPublicSchema, MockOwnerSchema, MockAdminSchema
    ]
):
    """Mock API with traditional 3-level hierarchy (no agent).

    Uses MockPublicSchema as TAgent type parameter but sets agent_schema=None
    to simulate backward compatibility with 3-level APIs.
    """

    public_schema = MockPublicSchema
    agent_schema = None  # Deliberately None for backward compatibility testing
    owner_schema = MockOwnerSchema
    admin_schema = MockAdminSchema

    def _is_owner(self, viewer: Any, resource: MockModel) -> bool:
        """Check if viewer owns the resource."""
        if viewer is None:
            return False
        return hasattr(viewer, "id") and viewer.id == resource.owner_id


class MockAPICustomAgentDetection(
    SchemaBasedAPIBase[
        MockModel, MockPublicSchema, MockAgentSchema, MockOwnerSchema, MockAdminSchema
    ]
):
    """Mock API with custom _is_agent() override."""

    public_schema = MockPublicSchema
    agent_schema = MockAgentSchema
    owner_schema = MockOwnerSchema
    admin_schema = MockAdminSchema

    def _is_owner(self, viewer: Any, resource: MockModel) -> bool:
        """Check if viewer owns the resource."""
        if viewer is None:
            return False
        return hasattr(viewer, "id") and viewer.id == resource.owner_id

    def _is_agent(self, viewer: Any) -> bool:
        """Custom agent detection - only accepts specific type."""
        return isinstance(viewer, MockAgentViewer)


# ============================================================================
# Schema Selection Tests (5 tests)
# ============================================================================


class TestSchemaSelection:
    """Test correct schema selection based on viewer permissions."""

    def test_agent_viewer_with_agent_schema_returns_agent_schema(self) -> None:
        """Agent viewer with agent_schema set should return agent schema."""
        api = MockAPI4Level()
        agent = MockAgentViewer()
        resource = MockModel()

        schema = api.get_response_schema(viewer=agent, resource=resource)

        assert schema == MockAgentSchema, "Agent viewer should receive agent schema"

    def test_agent_viewer_with_no_agent_schema_returns_public_schema(self) -> None:
        """Agent viewer with agent_schema=None should return public schema."""
        api = MockAPI3Level()
        agent = MockAgentViewer()
        resource = MockModel()

        schema = api.get_response_schema(viewer=agent, resource=resource)

        assert schema == MockPublicSchema, (
            "Agent viewer should receive public schema when agent_schema not set"
        )

    def test_non_agent_viewer_with_agent_schema_returns_public_schema(self) -> None:
        """Non-agent viewer should return public schema even if agent_schema set."""
        api = MockAPI4Level()
        viewer = MockPublicViewer()  # Not an agent
        resource = MockModel()

        schema = api.get_response_schema(viewer=viewer, resource=resource)

        assert schema == MockPublicSchema, (
            "Non-agent viewer should receive public schema"
        )

    def test_permission_hierarchy_admin_over_owner_over_agent_over_public(
        self,
    ) -> None:
        """Test permission hierarchy: admin > owner > agent > public."""
        api = MockAPI4Level()
        resource = MockModel(owner_id=uuid4())

        # Public viewer (None)
        schema_public = api.get_response_schema(viewer=None, resource=resource)
        assert schema_public == MockPublicSchema

        # Agent viewer
        agent = MockAgentViewer()
        schema_agent = api.get_response_schema(viewer=agent, resource=resource)
        assert schema_agent == MockAgentSchema

        # Owner viewer
        owner = MockOwnerViewer(owner_id=resource.owner_id)
        schema_owner = api.get_response_schema(viewer=owner, resource=resource)
        assert schema_owner == MockOwnerSchema

        # Admin viewer
        admin = MockAdminViewer()
        schema_admin = api.get_response_schema(viewer=admin, resource=resource)
        assert schema_admin == MockAdminSchema

    def test_multiple_viewers_with_different_roles(self) -> None:
        """Test serialization with multiple viewers of different roles."""
        api = MockAPI4Level()
        resource = MockModel(owner_id=uuid4())

        # Public gets minimal fields
        public_response = api.serialize_with_permissions(resource, viewer=None)
        assert set(public_response.keys()) == {"id", "name"}

        # Agent gets additional context
        agent_response = api.serialize_with_permissions(
            resource, viewer=MockAgentViewer()
        )
        assert set(agent_response.keys()) == {"id", "name", "description", "status"}

        # Owner gets private fields
        owner_response = api.serialize_with_permissions(
            resource, viewer=MockOwnerViewer(owner_id=resource.owner_id)
        )
        assert set(owner_response.keys()) == {
            "id",
            "name",
            "description",
            "status",
            "private_notes",
            "strategy",
        }

        # Admin gets everything
        admin_response = api.serialize_with_permissions(
            resource, viewer=MockAdminViewer()
        )
        assert set(admin_response.keys()) == {
            "id",
            "name",
            "description",
            "status",
            "private_notes",
            "strategy",
            "created_by",
            "audit_log",
        }


# ============================================================================
# Agent Detection Tests (5 tests)
# ============================================================================


class TestAgentDetection:
    """Test _is_agent() detection methods."""

    def test_viewer_with_is_agent_true_detected_as_agent(self) -> None:
        """Viewer with is_agent=True should be detected as agent."""
        api = MockAPI4Level()
        agent = MockAgentViewer()

        assert api._is_agent(agent) is True

    def test_viewer_with_user_type_agent_detected_as_agent(self) -> None:
        """Viewer with user_type='agent' should be detected as agent."""
        api = MockAPI4Level()
        agent = MockAgentViewerByType()

        assert api._is_agent(agent) is True

    def test_viewer_with_agent_scope_detected_as_agent(self) -> None:
        """Viewer with agent_scope attribute should be detected as agent."""
        api = MockAPI4Level()
        agent = MockAgentViewerByScope()

        assert api._is_agent(agent) is True

    def test_viewer_with_none_of_above_not_detected_as_agent(self) -> None:
        """Viewer without agent indicators should not be detected as agent."""
        api = MockAPI4Level()
        regular_viewer = MockOwnerViewer()

        assert api._is_agent(regular_viewer) is False

    def test_custom_is_agent_override_works(self) -> None:
        """Custom _is_agent() override should work correctly."""
        api = MockAPICustomAgentDetection()

        # MockAgentViewer should be detected
        agent_viewer = MockAgentViewer()
        assert api._is_agent(agent_viewer) is True

        # Other agent types should NOT be detected (custom logic)
        agent_by_type = MockAgentViewerByType()
        assert api._is_agent(agent_by_type) is False

        agent_by_scope = MockAgentViewerByScope()
        assert api._is_agent(agent_by_scope) is False


# ============================================================================
# Backward Compatibility Tests (3 tests)
# ============================================================================


class TestBackwardCompatibility:
    """Test backward compatibility with existing 3-level APIs."""

    def test_3_level_api_without_agent_works_unchanged(self) -> None:
        """3-level API (no TAgent parameter) should work as before."""
        api = MockAPI3Level()
        resource = MockModel(owner_id=uuid4())

        # Admin viewer
        admin_schema = api.get_response_schema(
            viewer=MockAdminViewer(), resource=resource
        )
        assert admin_schema == MockAdminSchema

        # Owner viewer
        owner_schema = api.get_response_schema(
            viewer=MockOwnerViewer(owner_id=resource.owner_id), resource=resource
        )
        assert owner_schema == MockOwnerSchema

        # Public viewer
        public_schema = api.get_response_schema(viewer=None, resource=resource)
        assert public_schema == MockPublicSchema

    def test_3_level_api_agent_schema_none_works(self) -> None:
        """3-level API with agent_schema explicitly None should work."""
        api = MockAPI3Level()

        # Verify agent_schema is None
        assert api.agent_schema is None

        # Agent viewer should get public schema
        agent = MockAgentViewer()
        resource = MockModel()
        schema = api.get_response_schema(viewer=agent, resource=resource)
        assert schema == MockPublicSchema

    def test_old_code_pattern_still_valid(self) -> None:
        """Old code pattern without agent_schema should still be valid."""
        # This tests that existing code doesn't break
        api = MockAPI3Level()
        resource = MockModel(owner_id=uuid4())

        # Serialize as before
        response = api.serialize_with_permissions(resource, viewer=None)
        assert "id" in response
        assert "name" in response

        # Owner still gets owner schema
        owner_response = api.serialize_with_permissions(
            resource, viewer=MockOwnerViewer(owner_id=resource.owner_id)
        )
        assert "private_notes" in owner_response


# ============================================================================
# Edge Cases Tests (4 tests)
# ============================================================================


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_none_viewer_returns_public_schema(self) -> None:
        """None viewer should always return public schema."""
        api = MockAPI4Level()
        resource = MockModel()

        schema = api.get_response_schema(viewer=None, resource=resource)

        assert schema == MockPublicSchema

    def test_viewer_missing_expected_attributes(self) -> None:
        """Viewer missing expected attributes should not crash."""
        api = MockAPI4Level()

        # Create viewer with minimal attributes
        class MinimalViewer:
            pass

        viewer = MinimalViewer()
        resource = MockModel()

        # Should not crash, should return public schema
        schema = api.get_response_schema(viewer=viewer, resource=resource)
        assert schema == MockPublicSchema

    def test_agent_schema_set_but_is_agent_returns_false(self) -> None:
        """Agent schema set but _is_agent() returns False should use public schema."""
        api = MockAPI4Level()
        non_agent = MockOwnerViewer()  # Not an agent
        resource = MockModel()

        # Verify it's not detected as agent
        assert api._is_agent(non_agent) is False

        # Should get public schema even though agent_schema is set
        schema = api.get_response_schema(viewer=non_agent, resource=resource)
        assert schema == MockPublicSchema

    def test_multiple_detection_criteria_match(self) -> None:
        """Viewer matching multiple agent detection criteria should be detected."""

        # Create viewer with ALL agent indicators
        class SuperAgent:
            def __init__(self) -> None:
                self.is_agent = True
                self.user_type = "agent"
                self.agent_scope = "read:all"

        api = MockAPI4Level()
        super_agent = SuperAgent()

        # Should be detected as agent
        assert api._is_agent(super_agent) is True

        # Should receive agent schema
        resource = MockModel()
        schema = api.get_response_schema(viewer=super_agent, resource=resource)
        assert schema == MockAgentSchema


# ============================================================================
# Integration Tests
# ============================================================================


class TestSerializationIntegration:
    """Test complete serialization workflow with permissions."""

    def test_serialize_list_with_mixed_ownership(self) -> None:
        """Test serializing list where viewer owns some but not all items."""
        api = MockAPI4Level()
        owner = MockOwnerViewer()

        # Create resources - owner owns first one
        resource_owned = MockModel(owner_id=owner.id)
        resource_not_owned = MockModel(owner_id=uuid4())

        items = [resource_owned, resource_not_owned]
        responses = api.serialize_list_with_permissions(items, viewer=owner)

        # First item should have owner fields
        assert "private_notes" in responses[0]

        # Second item should have only public fields
        assert "private_notes" not in responses[1]

    def test_agent_serialization_workflow(self) -> None:
        """Test complete agent workflow from detection to serialization."""
        api = MockAPI4Level()
        agent = MockAgentViewer()
        resource = MockModel()

        # Step 1: Detect agent
        assert api._is_agent(agent) is True

        # Step 2: Get schema
        schema = api.get_response_schema(viewer=agent, resource=resource)
        assert schema == MockAgentSchema

        # Step 3: Serialize
        response = api.serialize_with_permissions(resource, viewer=agent)

        # Step 4: Verify fields
        assert "description" in response  # Agent field
        assert "status" in response  # Agent field
        assert "private_notes" not in response  # Owner field not included

    def test_admin_always_gets_admin_schema_regardless_of_ownership(self) -> None:
        """Admin should get admin schema even if they don't own the resource."""
        api = MockAPI4Level()
        admin = MockAdminViewer()
        resource = MockModel(owner_id=uuid4())  # Different owner

        # Admin should get admin schema
        schema = api.get_response_schema(viewer=admin, resource=resource)
        assert schema == MockAdminSchema

        # Serialization should include all fields
        response = api.serialize_with_permissions(resource, viewer=admin)
        assert "audit_log" in response
        assert "created_by" in response


class TestPerformance:
    """Performance tests for permission filtering with large datasets."""

    def test_serialize_large_list_performance(self) -> None:
        """Ensure permission filtering scales well with large lists (import use case).

        This test validates that the permission system can handle bulk operations
        efficiently, which is critical for data imports where hundreds or thousands
        of items need to be serialized with proper permission filtering.
        """
        api = MockAPI4Level()
        agent = MockAgentViewer()
        owner_id = uuid4()
        owner = MockOwnerViewer()
        owner.id = owner_id  # Set owner ID to match owned resources

        # Create a large list simulating bulk import scenario
        large_list = [
            MockModel(
                id=uuid4(),
                name=f"Resource {i}",
                description=f"Description {i}",
                status=f"status_{i % 5}",  # Varying statuses
                owner_id=owner_id if i % 10 == 0 else uuid4(),  # Owner owns 10%
            )
            for i in range(1000)
        ]

        # Test 1: Agent serialization of large list
        agent_results = api.serialize_list_with_permissions(large_list, viewer=agent)
        assert len(agent_results) == 1000
        # Verify agent gets correct fields (sampling)
        assert "status" in agent_results[0]  # Agent field
        assert "private_notes" not in agent_results[0]  # Owner field filtered

        # Test 2: Owner serialization of large list (mixed ownership)
        owner_results = api.serialize_list_with_permissions(large_list, viewer=owner)
        assert len(owner_results) == 1000

        # Verify mixed permissions: owner sees private data for owned items
        # Owner sees private_notes for items they own
        owned_count = sum(1 for item in large_list if item.owner_id == owner_id)
        items_with_private = [
            r for r in owner_results if r.get("private_notes") is not None
        ]
        assert len(items_with_private) == owned_count  # Should match ownership count

        # Test 3: Performance characteristics - should complete quickly
        # If this test becomes slow (>1s), it indicates performance regression
        import time

        start = time.time()
        _ = api.serialize_list_with_permissions(large_list, viewer=agent)
        elapsed = time.time() - start

        # Generous threshold: 1000 items should serialize in under 1 second
        # On modern hardware this typically takes <100ms
        assert elapsed < 1.0, (
            f"Large list serialization took {elapsed:.2f}s (threshold: 1.0s)"
        )
