"""Test API facade base classes."""

from typing import Any
from uuid import UUID, uuid4

import pytest
from pydantic import BaseModel, Field


# Mock domain model
class MockUser:
    """Mock user model for testing."""

    def __init__(
        self,
        id: UUID,
        username: str,
        email: str,
        is_superuser: bool = False,
    ):
        self.id = id
        self.username = username
        self.email = email
        self.is_superuser = is_superuser


# Mock Pydantic schemas
class MockUserPublic(BaseModel):
    """Public schema - minimal fields."""

    id: UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")

    class Config:
        from_attributes = True


class MockUserOwner(BaseModel):
    """Owner schema - includes email."""

    id: UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")

    class Config:
        from_attributes = True


class MockUserAgent(BaseModel):
    """Agent schema - business context without private data."""

    id: UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email for agent context")
    # No is_superuser - that's admin-only

    class Config:
        from_attributes = True


class MockUserAdmin(BaseModel):
    """Admin schema - all fields."""

    id: UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    is_superuser: bool = Field(..., description="Superuser status")

    class Config:
        from_attributes = True


# Module-level fixtures for shared use across test classes
@pytest.fixture
def mock_user_api():
    """Create a mock user API for testing (3-level, no agent schema)."""
    from pattern_stack.molecules.apis import SchemaBasedAPIBase

    class MockUserAPI(
        SchemaBasedAPIBase[
            MockUser,
            MockUserPublic,
            MockUserPublic,  # TAgent - use MockUserPublic as placeholder, agent_schema=None
            MockUserOwner,
            MockUserAdmin,
        ]
    ):
        public_schema = MockUserPublic
        # agent_schema = None  # Not set - backward compatibility test
        owner_schema = MockUserOwner
        admin_schema = MockUserAdmin

        def _is_owner(self, viewer: Any, resource: MockUser) -> bool:
            if viewer is None:
                return False
            return resource.id == viewer.id

    return MockUserAPI()


@pytest.fixture
def mock_users():
    """Create mock users for testing."""
    user_id = uuid4()
    admin_id = uuid4()

    return {
        "regular": MockUser(
            id=user_id,
            username="alice",
            email="alice@example.com",
            is_superuser=False,
        ),
        "admin": MockUser(
            id=admin_id,
            username="admin",
            email="admin@example.com",
            is_superuser=True,
        ),
    }


@pytest.mark.unit
class TestEntityAPIBase:
    """Test EntityAPIBase abstract base class."""

    def test_is_abstract_base(self):
        """EntityAPIBase is an abstract base class."""
        from abc import ABC

        from pattern_stack.molecules.apis import EntityAPIBase

        assert issubclass(EntityAPIBase, ABC)

    def test_can_be_subclassed(self):
        """EntityAPIBase can be subclassed."""
        from pattern_stack.molecules.apis import EntityAPIBase

        class ConcreteAPI(EntityAPIBase):
            pass

        # Should not raise
        api = ConcreteAPI()
        assert isinstance(api, EntityAPIBase)


@pytest.mark.unit
class TestSchemaBasedAPIBase:
    """Test SchemaBasedAPIBase generic implementation."""

    def test_schema_classes_defined(self, mock_user_api):
        """API has schema classes defined."""
        assert mock_user_api.public_schema == MockUserPublic
        assert mock_user_api.owner_schema == MockUserOwner
        assert mock_user_api.admin_schema == MockUserAdmin

    def test_get_response_schema_admin(self, mock_user_api, mock_users):
        """Admin viewer gets admin schema."""
        schema = mock_user_api.get_response_schema(
            viewer=mock_users["admin"], resource=mock_users["regular"]
        )
        assert schema == MockUserAdmin

    def test_get_response_schema_owner(self, mock_user_api, mock_users):
        """Owner viewer gets owner schema."""
        user = mock_users["regular"]
        schema = mock_user_api.get_response_schema(viewer=user, resource=user)
        assert schema == MockUserOwner

    def test_get_response_schema_public(self, mock_user_api, mock_users):
        """Public viewer gets public schema."""
        schema = mock_user_api.get_response_schema(
            viewer=None, resource=mock_users["regular"]
        )
        assert schema == MockUserPublic

    def test_get_response_schema_non_owner(self, mock_user_api, mock_users):
        """Non-owner non-admin gets public schema."""
        other_user = MockUser(id=uuid4(), username="bob", email="bob@example.com")
        schema = mock_user_api.get_response_schema(
            viewer=other_user, resource=mock_users["regular"]
        )
        assert schema == MockUserPublic

    def test_is_admin_with_superuser(self, mock_user_api, mock_users):
        """_is_admin returns True for superuser."""
        assert mock_user_api._is_admin(mock_users["admin"]) is True

    def test_is_admin_without_superuser(self, mock_user_api, mock_users):
        """_is_admin returns False for non-superuser."""
        assert mock_user_api._is_admin(mock_users["regular"]) is False

    def test_is_admin_with_none_viewer(self, mock_user_api):
        """_is_admin returns False for None viewer."""
        assert mock_user_api._is_admin(None) is False

    def test_is_owner_same_user(self, mock_user_api, mock_users):
        """_is_owner returns True when viewer is resource."""
        user = mock_users["regular"]
        assert mock_user_api._is_owner(user, user) is True

    def test_is_owner_different_user(self, mock_user_api, mock_users):
        """_is_owner returns False for different user."""
        assert (
            mock_user_api._is_owner(mock_users["admin"], mock_users["regular"]) is False
        )

    def test_is_owner_none_viewer(self, mock_user_api, mock_users):
        """_is_owner returns False for None viewer."""
        assert mock_user_api._is_owner(None, mock_users["regular"]) is False

    def test_is_owner_abstract_enforcement(self):
        """SchemaBasedAPIBase enforces _is_owner implementation."""
        from pattern_stack.molecules.apis import SchemaBasedAPIBase

        class IncompleteAPI(
            SchemaBasedAPIBase[
                MockUser,
                MockUserPublic,
                MockUserPublic,  # TAgent placeholder
                MockUserOwner,
                MockUserAdmin,
            ]
        ):
            public_schema = MockUserPublic
            owner_schema = MockUserOwner
            admin_schema = MockUserAdmin
            # Missing _is_owner implementation

        # Python's ABC prevents instantiation of classes with missing abstract methods
        with pytest.raises(TypeError) as exc_info:
            IncompleteAPI()

        assert "_is_owner" in str(exc_info.value)

    def test_serialize_with_permissions_admin(self, mock_user_api, mock_users):
        """Admin sees all fields when serializing."""
        result = mock_user_api.serialize_with_permissions(
            data=mock_users["regular"], viewer=mock_users["admin"]
        )

        assert "id" in result
        assert "username" in result
        assert "email" in result
        assert "is_superuser" in result
        assert result["username"] == "alice"
        assert result["email"] == "alice@example.com"

    def test_serialize_with_permissions_owner(self, mock_user_api, mock_users):
        """Owner sees owner fields when serializing."""
        user = mock_users["regular"]
        result = mock_user_api.serialize_with_permissions(data=user, viewer=user)

        assert "id" in result
        assert "username" in result
        assert "email" in result
        assert "is_superuser" not in result  # Owner schema doesn't have this
        assert result["username"] == "alice"
        assert result["email"] == "alice@example.com"

    def test_serialize_with_permissions_public(self, mock_user_api, mock_users):
        """Public viewer sees only public fields."""
        result = mock_user_api.serialize_with_permissions(
            data=mock_users["regular"], viewer=None
        )

        assert "id" in result
        assert "username" in result
        assert "email" not in result  # Not in public schema
        assert "is_superuser" not in result  # Not in public schema
        assert result["username"] == "alice"

    def test_serialize_list_with_permissions(self, mock_user_api, mock_users):
        """List serialization works with mixed permissions."""
        users = [mock_users["regular"], mock_users["admin"]]
        results = mock_user_api.serialize_list_with_permissions(
            items=users, viewer=mock_users["admin"]
        )

        assert len(results) == 2
        assert all("id" in r for r in results)
        assert all("username" in r for r in results)
        assert all("email" in r for r in results)
        assert all("is_superuser" in r for r in results)

    def test_serialize_list_with_permissions_per_item(self, mock_user_api, mock_users):
        """List serialization respects per-item permissions."""
        user1 = mock_users["regular"]
        user2 = MockUser(uuid4(), "bob", "bob@example.com")
        users = [user1, user2]

        # user1 viewing the list should see their own email but not user2's
        results = mock_user_api.serialize_list_with_permissions(
            items=users, viewer=user1
        )

        assert len(results) == 2
        # First item (user1) - owner schema
        assert "email" in results[0]
        assert results[0]["email"] == "alice@example.com"
        # Second item (user2) - public schema (not owner)
        assert "email" not in results[1]

    def test_serialize_empty_list(self, mock_user_api, mock_users):
        """Empty list serialization returns empty list."""
        results = mock_user_api.serialize_list_with_permissions(
            items=[], viewer=mock_users["admin"]
        )
        assert results == []


@pytest.mark.unit
class TestAgentSchemaSupport:
    """Test agent-level permission support in SchemaBasedAPIBase."""

    @pytest.fixture
    def mock_user_api_with_agent(self):
        """Create API with 4-level permission hierarchy."""
        from pattern_stack.molecules.apis import SchemaBasedAPIBase

        class MockUserAPI(
            SchemaBasedAPIBase[
                MockUser,
                MockUserPublic,
                MockUserAgent,  # Agent level
                MockUserOwner,
                MockUserAdmin,
            ]
        ):
            public_schema = MockUserPublic
            agent_schema = MockUserAgent  # Set explicitly
            owner_schema = MockUserOwner
            admin_schema = MockUserAdmin

            def _is_owner(self, viewer: Any, resource: MockUser) -> bool:
                if viewer is None:
                    return False
                return resource.id == viewer.id

        return MockUserAPI()

    @pytest.fixture
    def mock_agent(self):
        """Create mock agent viewer."""
        agent_id = uuid4()
        agent = MockUser(
            id=agent_id,
            username="ai_agent",
            email="agent@example.com",
            is_superuser=False,
        )
        agent.is_agent = True  # Mark as agent
        return agent

    def test_agent_schema_attribute_exists(self, mock_user_api_with_agent):
        """API with agent support has agent_schema attribute."""
        assert mock_user_api_with_agent.agent_schema == MockUserAgent

    def test_agent_viewer_gets_agent_schema(
        self, mock_user_api_with_agent, mock_agent, mock_users
    ):
        """Agent viewer with agent_schema set gets agent schema."""
        schema = mock_user_api_with_agent.get_response_schema(
            viewer=mock_agent, resource=mock_users["regular"]
        )
        assert schema == MockUserAgent

    def test_agent_without_agent_schema_gets_public(
        self, mock_user_api, mock_agent, mock_users
    ):
        """Agent viewer without agent_schema set gets public schema."""
        # mock_user_api has no agent_schema (3-level API)
        schema = mock_user_api.get_response_schema(
            viewer=mock_agent, resource=mock_users["regular"]
        )
        assert schema == MockUserPublic

    def test_is_agent_detects_is_agent_flag(self, mock_user_api_with_agent):
        """_is_agent() detects viewer.is_agent=True."""
        viewer = type("obj", (object,), {"is_agent": True})()
        assert mock_user_api_with_agent._is_agent(viewer) is True

    def test_is_agent_detects_user_type(self, mock_user_api_with_agent):
        """_is_agent() detects viewer.user_type='agent'."""
        viewer = type("obj", (object,), {"user_type": "agent"})()
        assert mock_user_api_with_agent._is_agent(viewer) is True

    def test_is_agent_detects_agent_scope(self, mock_user_api_with_agent):
        """_is_agent() detects hasattr(viewer, 'agent_scope')."""
        viewer = type("obj", (object,), {"agent_scope": "read:deals"})()
        assert mock_user_api_with_agent._is_agent(viewer) is True

    def test_is_agent_returns_false_for_regular_user(
        self, mock_user_api_with_agent, mock_users
    ):
        """_is_agent() returns False for regular user."""
        assert mock_user_api_with_agent._is_agent(mock_users["regular"]) is False

    def test_is_agent_returns_false_for_none(self, mock_user_api_with_agent):
        """_is_agent() returns False for None viewer."""
        assert mock_user_api_with_agent._is_agent(None) is False

    def test_permission_hierarchy_with_agent(
        self, mock_user_api_with_agent, mock_agent, mock_users
    ):
        """Permission hierarchy: admin > owner > agent > public."""
        user = mock_users["regular"]
        admin = mock_users["admin"]

        # Admin gets admin schema
        assert (
            mock_user_api_with_agent.get_response_schema(admin, user) == MockUserAdmin
        )

        # Owner gets owner schema (even if agent)
        mock_agent.id = user.id  # Make agent the owner
        assert (
            mock_user_api_with_agent.get_response_schema(mock_agent, user)
            == MockUserOwner
        )

        # Agent (non-owner) gets agent schema
        mock_agent.id = uuid4()  # Different ID
        assert (
            mock_user_api_with_agent.get_response_schema(mock_agent, user)
            == MockUserAgent
        )

        # Public gets public schema
        assert (
            mock_user_api_with_agent.get_response_schema(None, user) == MockUserPublic
        )

    def test_backward_compatibility_three_level(
        self, mock_user_api, mock_agent, mock_users
    ):
        """3-level API without agent_schema still works."""
        # mock_user_api has no agent_schema (backward compat test)
        user = mock_users["regular"]

        # Agent treated as public viewer
        schema = mock_user_api.get_response_schema(mock_agent, user)
        assert schema == MockUserPublic

        # Admin still works
        schema = mock_user_api.get_response_schema(mock_users["admin"], user)
        assert schema == MockUserAdmin

        # Owner still works
        schema = mock_user_api.get_response_schema(user, user)
        assert schema == MockUserOwner

    def test_serialize_with_agent_permissions(
        self, mock_user_api_with_agent, mock_agent, mock_users
    ):
        """Serialization with agent permissions filters correctly."""
        user = mock_users["regular"]
        result = mock_user_api_with_agent.serialize_with_permissions(
            user, viewer=mock_agent
        )

        # Agent schema includes email but not is_superuser
        assert "id" in result
        assert "username" in result
        assert "email" in result
        assert "is_superuser" not in result
