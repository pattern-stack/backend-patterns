"""Base classes for API facades with permission-based field filtering."""

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

# Type variables for generic schema-based API
TModel = TypeVar("TModel")
TPublic = TypeVar("TPublic", bound=BaseModel)
TAgent = TypeVar("TAgent", bound=BaseModel)
TOwner = TypeVar("TOwner", bound=BaseModel)
TAdmin = TypeVar("TAdmin", bound=BaseModel)


class EntityAPIBase(ABC):  # noqa: B024
    """Abstract base class for entity API facades.

    API facades provide permission-aware interfaces to domain entities,
    handling authorization and response shaping. This base class defines
    the minimal contract that all API facades must fulfill.

    Subclasses must implement specific authorization logic and response
    serialization appropriate for their domain entities.

    Example:
        >>> class UserAPI(EntityAPIBase):
        ...     def get_response(self, user, viewer):
        ...         # Custom logic for user responses
        ...         pass

    Note:
        This is an abstract base class. Use SchemaBasedAPIBase for a
        complete implementation with automatic schema-based filtering.
    """

    # Minimal abstract base - subclasses provide implementation


class SchemaBasedAPIBase(
    EntityAPIBase, Generic[TModel, TPublic, TAgent, TOwner, TAdmin]
):
    """Enhanced API base with schema-based field filtering.

    Automatically selects appropriate Pydantic schema based on viewer
    permissions, enabling declarative field-level access control. This
    eliminates manual permission checks and ensures consistent response
    shaping across the application.

    Type Parameters:
        TModel: The domain model type (e.g., User, Product, Account)
        TPublic: Pydantic schema for public (unauthenticated) viewers
        TAgent: Pydantic schema for AI agents (optional, can be None)
        TOwner: Pydantic schema for resource owners (more fields visible)
        TAdmin: Pydantic schema for administrators (all fields visible)

    Class Attributes:
        public_schema: Schema class for public viewers
        owner_schema: Schema class for resource owners
        admin_schema: Schema class for administrators

    Usage:
        >>> from pydantic import BaseModel
        >>>
        >>> class UserPublic(BaseModel):
        ...     id: UUID
        ...     username: str
        ...
        >>> class UserOwner(BaseModel):
        ...     id: UUID
        ...     username: str
        ...     email: str  # Owner can see their own email
        ...
        >>> class UserAdmin(BaseModel):
        ...     id: UUID
        ...     username: str
        ...     email: str
        ...     is_superuser: bool  # Admin sees all fields
        ...
        >>> class UserAPI(SchemaBasedAPIBase[User, UserPublic, UserOwner, UserAdmin]):
        ...     public_schema = UserPublic
        ...     owner_schema = UserOwner
        ...     admin_schema = UserAdmin
        ...
        ...     def _is_owner(self, viewer, resource):
        ...         return resource.id == viewer.id
        ...
        >>> api = UserAPI()
        >>> user_data = User(id=uuid4(), username="alice", email="alice@example.com")
        >>>
        >>> # Public viewer sees minimal fields
        >>> public_response = api.serialize_with_permissions(user_data, viewer=None)
        >>> # {'id': '...', 'username': 'alice'}
        >>>
        >>> # Owner sees their own email
        >>> owner_response = api.serialize_with_permissions(user_data, viewer=user_data)
        >>> # {'id': '...', 'username': 'alice', 'email': 'alice@example.com'}
        >>>
        >>> # Admin sees everything
        >>> admin = User(id=uuid4(), is_superuser=True)
        >>> admin_response = api.serialize_with_permissions(user_data, viewer=admin)
        >>> # {'id': '...', 'username': 'alice', 'email': '...', 'is_superuser': False}

    4-Level Example (with agent support):
        >>> from pydantic import BaseModel
        >>> from decimal import Decimal
        >>>
        >>> class DealPublic(BaseModel):
        ...     id: UUID
        ...     name: str
        ...
        >>> class DealAgent(BaseModel):
        ...     id: UUID
        ...     name: str
        ...     value: Decimal  # Agent needs business context
        ...     stage: str
        ...     contacts: list[str]
        ...
        >>> class DealOwner(BaseModel):
        ...     # Inherits agent fields plus:
        ...     id: UUID
        ...     name: str
        ...     value: Decimal
        ...     stage: str
        ...     contacts: list[str]
        ...     private_notes: str  # Owner's private data
        ...     strategy: str
        ...
        >>> class DealAdmin(BaseModel):
        ...     # Inherits owner fields plus:
        ...     id: UUID
        ...     name: str
        ...     value: Decimal
        ...     stage: str
        ...     contacts: list[str]
        ...     private_notes: str
        ...     strategy: str
        ...     created_by: UUID
        ...     audit_log: list[dict]
        ...
        >>> class DealAPI(SchemaBasedAPIBase[
        ...     Deal,
        ...     DealPublic,
        ...     DealAgent,    # NEW: Agent level
        ...     DealOwner,
        ...     DealAdmin
        ... ]):
        ...     public_schema = DealPublic
        ...     agent_schema = DealAgent  # Must set explicitly
        ...     owner_schema = DealOwner
        ...     admin_schema = DealAdmin
        ...
        ...     def _is_owner(self, viewer, resource):
        ...         return resource.user_id == viewer.id

    Note:
        Subclasses must implement _is_owner() to define resource ownership logic.
        The default _is_admin() checks for is_superuser attribute but can be overridden.
        Agent-level schema is optional - if not set, agents receive public schema.
    """

    # Schema classes - must be set by subclasses
    public_schema: type[TPublic]
    agent_schema: type[TAgent] | None = (
        None  # Optional - defaults to None for backward compatibility
    )
    owner_schema: type[TOwner]
    admin_schema: type[TAdmin]

    def get_response_schema(self, viewer: Any, resource: TModel) -> type[BaseModel]:
        """Get appropriate schema based on viewer permissions.

        Selects the most permissive schema the viewer is authorized for:
        1. Admin schema if viewer is an administrator
        2. Owner schema if viewer owns the resource
        3. Agent schema if viewer is an agent AND agent_schema is set
        4. Public schema as fallback for all other viewers

        Args:
            viewer: The viewing user/entity (None for unauthenticated)
            resource: The resource being viewed

        Returns:
            The appropriate Pydantic schema class for this viewer

        Note:
            Agent level is optional. If agent_schema=None, agents receive
            the public_schema just like other non-owner viewers.

        Example:
            >>> # Agent gets agent schema when set
            >>> schema = api.get_response_schema(viewer=agent, resource=deal)
            >>> # Returns DealAgent schema

            >>> # Agent gets public schema when agent_schema not set
            >>> schema = api.get_response_schema(viewer=agent, resource=user)
            >>> # Returns UserPublic schema (no agent level defined)
        """
        if self._is_admin(viewer):
            return self.admin_schema
        if self._is_owner(viewer, resource):
            return self.owner_schema
        if self.agent_schema is not None and self._is_agent(viewer):
            return self.agent_schema
        return self.public_schema

    def _is_admin(self, viewer: Any) -> bool:
        """Check if viewer is an administrator.

        Default implementation checks for is_superuser attribute. Override
        this method to implement custom admin detection logic.

        Args:
            viewer: The viewing user/entity (None for unauthenticated)

        Returns:
            True if viewer has administrative privileges, False otherwise

        Example:
            >>> def _is_admin(self, viewer):
            ...     return viewer and viewer.role == "admin"
        """
        return getattr(viewer, "is_superuser", False)

    def _is_agent(self, viewer: Any) -> bool:
        """Check if viewer is an AI agent.

        Default implementation checks for common agent indicators:
        - viewer.is_agent == True (explicit agent flag)
        - viewer.user_type == "agent" (type-based detection)
        - hasattr(viewer, "agent_scope") (agent credential objects)

        Override this method to implement custom agent detection logic
        appropriate for your application's authentication system.

        Args:
            viewer: The viewing user/entity (None for unauthenticated)

        Returns:
            True if viewer is an AI agent, False otherwise

        Example:
            >>> # Default detection
            >>> agent = AgentCredential(is_agent=True)
            >>> api._is_agent(agent)
            True

            >>> # Custom detection
            >>> class MyAPI(SchemaBasedAPIBase):
            ...     def _is_agent(self, viewer):
            ...         return isinstance(viewer, AgentCredential)
        """
        if getattr(viewer, "is_agent", False):
            return True
        if getattr(viewer, "user_type", None) == "agent":
            return True
        return bool(hasattr(viewer, "agent_scope"))

    @abstractmethod
    def _is_owner(self, viewer: Any, resource: TModel) -> bool:
        """Check if viewer owns the resource.

        This method must be implemented by subclasses to define resource
        ownership logic. The implementation depends on the domain model
        and business rules.

        Args:
            viewer: The viewing user/entity (None for unauthenticated)
            resource: The resource being viewed

        Returns:
            True if viewer owns the resource, False otherwise

        Example:
            >>> def _is_owner(self, viewer, resource):
            ...     return viewer and resource.id == viewer.id
            ...
            >>> def _is_owner(self, viewer, resource):
            ...     return viewer and resource.user_id == viewer.id

        Raises:
            NotImplementedError: If subclass doesn't implement this method
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement _is_owner() method"
        )

    def serialize_with_permissions(self, data: TModel, viewer: Any) -> dict[str, Any]:
        """Serialize data with automatic field filtering based on permissions.

        Selects the appropriate schema for the viewer and uses it to serialize
        the domain model, automatically filtering out fields the viewer isn't
        authorized to see.

        Args:
            data: The domain model instance to serialize
            viewer: The viewing user/entity (None for unauthenticated)

        Returns:
            Dictionary with fields filtered based on viewer permissions

        Example:
            >>> response = api.serialize_with_permissions(user_data, viewer=owner)
            >>> # Returns dict with owner-visible fields only

        Note:
            This method uses Pydantic's model_validate and model_dump for
            serialization, ensuring proper type conversion and validation.
        """
        schema_class = self.get_response_schema(viewer, data)
        instance = schema_class.model_validate(data)
        return instance.model_dump()

    def serialize_list_with_permissions(
        self, items: list[TModel], viewer: Any
    ) -> list[dict[str, Any]]:
        """Serialize list of items with permission filtering.

        Applies serialize_with_permissions to each item in the list,
        ensuring consistent permission filtering across all items.

        Args:
            items: List of domain model instances to serialize
            viewer: The viewing user/entity (None for unauthenticated)

        Returns:
            List of dictionaries with fields filtered per viewer permissions

        Example:
            >>> users = [user1, user2, user3]
            >>> responses = api.serialize_list_with_permissions(users, viewer=admin)
            >>> # Returns list with admin-visible fields for each user

        Note:
            Each item may have different permission levels (e.g., viewer owns
            some but not all items), so schema selection happens per-item.
        """
        return [self.serialize_with_permissions(item, viewer) for item in items]
