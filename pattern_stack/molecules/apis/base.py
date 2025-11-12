"""Base classes for API facades with permission-based field filtering."""

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

# Type variables for generic schema-based API with 4-level permission hierarchy
TModel = TypeVar("TModel")  # Domain model type (e.g., User, Account, Deal)
TPublic = TypeVar(
    "TPublic", bound=BaseModel
)  # Schema for public/unauthenticated viewers
TAgent = TypeVar(
    "TAgent", bound=BaseModel
)  # Schema for AI agents (optional, can be None)
TOwner = TypeVar("TOwner", bound=BaseModel)  # Schema for resource owners
TAdmin = TypeVar("TAdmin", bound=BaseModel)  # Schema for administrators (full access)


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
            - Provides business context without exposing private data
            - Use for: Deal values, stages, contacts for AI assistance
            - Falls back to public schema if not set (backward compatible)
        TOwner: Pydantic schema for resource owners (more fields visible)
        TAdmin: Pydantic schema for administrators (all fields visible)

    Class Attributes:
        public_schema: Schema class for public viewers
        agent_schema: Schema class for AI agents (optional, None for 3-level APIs)
        owner_schema: Schema class for resource owners
        admin_schema: Schema class for administrators

    Permission Hierarchy:
        The system checks permissions in this order:
        1. Admin - Full access to all fields (highest privilege)
        2. Owner - Access to resource-specific private fields
        3. Agent - Access to business context without private data
        4. Public - Minimal access for unauthenticated viewers (lowest privilege)

        Higher levels always take precedence. An admin who owns a resource will
        see the admin schema, not the owner schema.

    Usage:
        3-Level Example (backward compatible, no agent support):
            >>> from pydantic import BaseModel
            >>> from uuid import UUID
            >>>
            >>> class UserPublic(BaseModel):
            ...     id: UUID
            ...     username: str
            ...     class Config:
            ...         from_attributes = True
            ...
            >>> class UserOwner(BaseModel):
            ...     id: UUID
            ...     username: str
            ...     email: str  # Owner can see their own email
            ...     class Config:
            ...         from_attributes = True
            ...
            >>> class UserAdmin(BaseModel):
            ...     id: UUID
            ...     username: str
            ...     email: str
            ...     is_superuser: bool  # Admin sees all fields
            ...     class Config:
            ...         from_attributes = True
            ...
            >>> # No agent level - set TAgent to None
            >>> class UserAPI(SchemaBasedAPIBase[User, UserPublic, None, UserOwner, UserAdmin]):
            ...     public_schema = UserPublic
            ...     # agent_schema not set - agents get public_schema
            ...     owner_schema = UserOwner
            ...     admin_schema = UserAdmin
            ...
            ...     def _is_owner(self, viewer, resource):
            ...         return viewer and resource.id == viewer.id
            ...
            >>> api = UserAPI()
            >>> user = User(id=uuid4(), username="alice", email="alice@example.com")
            >>>
            >>> # Public viewer sees minimal fields
            >>> api.serialize_with_permissions(user, viewer=None)
            >>> # {'id': '...', 'username': 'alice'}
            >>>
            >>> # Owner sees their own email
            >>> api.serialize_with_permissions(user, viewer=user)
            >>> # {'id': '...', 'username': 'alice', 'email': 'alice@example.com'}

        4-Level Example (with AI agent support):
            >>> from pydantic import BaseModel
            >>> from decimal import Decimal
            >>> from uuid import UUID
            >>> # Field helpers: agent_field(), owner_field(), admin_field()
            >>> # These are documentation helpers that mark fields by permission level
            >>> # They're optional but improve code clarity and enable tooling
            >>> from pattern_stack.atoms.api.permissions import agent_field, owner_field, admin_field
            >>>
            >>> # Public schema - minimal info for unauthenticated viewers
            >>> class AccountPublic(BaseModel):
            ...     id: UUID
            ...     name: str
            ...     class Config:
            ...         from_attributes = True
            ...
            >>> # Agent schema - business context for AI without private data
            >>> class AccountAgent(BaseModel):
            ...     id: UUID
            ...     name: str
            ...     value: Decimal = agent_field(description="Deal value for AI suggestions")
            ...     stage: str = agent_field(description="Current pipeline stage")
            ...     contacts: list[str] = agent_field(description="Contact names for context")
            ...     class Config:
            ...         from_attributes = True
            ...
            >>> # Owner schema - private data for resource owner
            >>> class AccountOwner(BaseModel):
            ...     id: UUID
            ...     name: str
            ...     value: Decimal
            ...     stage: str
            ...     contacts: list[str]
            ...     internal_notes: str = owner_field(description="Owner's private notes")
            ...     strategy: str = owner_field(description="Sales strategy")
            ...     class Config:
            ...         from_attributes = True
            ...
            >>> # Admin schema - all fields including audit data
            >>> class AccountAdmin(BaseModel):
            ...     id: UUID
            ...     name: str
            ...     value: Decimal
            ...     stage: str
            ...     contacts: list[str]
            ...     internal_notes: str
            ...     strategy: str
            ...     created_by: UUID = admin_field(description="Creator for audit")
            ...     audit_log: list[dict] = admin_field(description="Full change history")
            ...     class Config:
            ...         from_attributes = True
            ...
            >>> # API with 4-level permission hierarchy
            >>> class AccountAPI(SchemaBasedAPIBase[
            ...     Account,        # TModel
            ...     AccountPublic,  # TPublic
            ...     AccountAgent,   # TAgent - NEW! Agent-level support
            ...     AccountOwner,   # TOwner
            ...     AccountAdmin    # TAdmin
            ... ]):
            ...     public_schema = AccountPublic
            ...     agent_schema = AccountAgent  # Must set explicitly for agent support
            ...     owner_schema = AccountOwner
            ...     admin_schema = AccountAdmin
            ...
            ...     def _is_owner(self, viewer, resource):
            ...         return viewer and resource.user_id == viewer.id
            ...
            >>> api = AccountAPI()
            >>> account = Account(
            ...     id=uuid4(),
            ...     name="ACME Corp",
            ...     value=Decimal("50000"),
            ...     stage="negotiation",
            ...     contacts=["John Doe", "Jane Smith"],
            ...     internal_notes="High priority client",
            ...     strategy="Focus on Q4 close",
            ...     user_id=uuid4()
            ... )
            >>>
            >>> # AI agent gets business context without private data
            >>> # Note: AgentCredential is application-defined - create your own
            >>> # credential class that implements agent detection (is_agent, user_type, etc.)
            >>> agent = AgentCredential(is_agent=True)
            >>> api.serialize_with_permissions(account, viewer=agent)
            >>> # {'id': '...', 'name': 'ACME Corp', 'value': 50000,
            >>> #  'stage': 'negotiation', 'contacts': ['John Doe', 'Jane Smith']}
            >>> # Agent sees value/stage/contacts but NOT internal_notes or strategy
            >>>
            >>> # Owner sees private data
            >>> owner = User(id=account.user_id)
            >>> api.serialize_with_permissions(account, viewer=owner)
            >>> # Includes internal_notes and strategy
            >>>
            >>> # Admin sees everything
            >>> admin = User(id=uuid4(), is_superuser=True)
            >>> api.serialize_with_permissions(account, viewer=admin)
            >>> # Includes all fields including created_by and audit_log

    Security Note:
        When defining agent schemas, be careful not to expose sensitive data that could
        be leaked to external AI systems. Agent schemas should provide business context
        (deal values, stages, contact names) but NEVER include:
        - Private notes or internal strategy discussions
        - Personally identifiable information (PII) beyond what's necessary
        - Authentication credentials or tokens
        - Internal system details or vulnerabilities

    Note:
        - Subclasses MUST implement _is_owner() to define resource ownership logic
        - Default _is_admin() checks for is_superuser attribute but can be overridden
        - Default _is_agent() checks for is_agent, user_type=="agent", or agent_scope
        - Agent-level schema is optional - if agent_schema=None, agents get public schema
        - Permission hierarchy is strict: admin > owner > agent > public

    Migration from 3-level to 4-level:
        To add agent support to existing 3-level APIs:
        1. Change Generic signature: Add TAgent between TPublic and TOwner
        2. Create agent schema class with business context fields
        3. Set agent_schema = YourAgentSchema on the API class
        4. Test that agents see intended fields and not private data
    """

    # Schema classes - must be set by subclasses
    public_schema: type[TPublic]  # Required: Schema for unauthenticated viewers
    agent_schema: type[TAgent] | None = (
        None  # Optional: Set explicitly for agent support, None for 3-level APIs (backward compatible)
    )
    owner_schema: type[TOwner]  # Required: Schema for resource owners
    admin_schema: type[TAdmin]  # Required: Schema for administrators

    def get_response_schema(self, viewer: Any, resource: TModel) -> type[BaseModel]:
        """Get appropriate schema based on viewer permissions.

        Implements a 4-level permission hierarchy by selecting the most
        permissive schema the viewer is authorized for:

        1. **Admin schema** - If viewer is an administrator (highest privilege)
           - Checks: _is_admin(viewer)
           - Returns: admin_schema
           - Use for: System administrators, superusers

        2. **Owner schema** - If viewer owns the resource
           - Checks: _is_owner(viewer, resource)
           - Returns: owner_schema
           - Use for: Resource owners, account holders

        3. **Agent schema** - If viewer is an agent AND agent_schema is set
           - Checks: agent_schema is not None and _is_agent(viewer)
           - Returns: agent_schema
           - Use for: AI agents, automation systems

        4. **Public schema** - Fallback for all other viewers (lowest privilege)
           - Checks: None (default fallback)
           - Returns: public_schema
           - Use for: Unauthenticated users, public API access

        The permission hierarchy is strictly enforced: higher levels always
        take precedence. An admin who owns a resource will see the admin
        schema, not the owner schema.

        Args:
            viewer: The viewing user/entity (None for unauthenticated)
            resource: The resource being viewed

        Returns:
            The appropriate Pydantic schema class for this viewer

        Note:
            Agent level is optional. If agent_schema=None (3-level API),
            agents receive the public_schema just like other non-owner viewers.
            This maintains backward compatibility with existing 3-level APIs.

        Example:
            4-Level hierarchy with agent support:
                >>> # Admin beats all other levels
                >>> admin = User(is_superuser=True)
                >>> api.get_response_schema(viewer=admin, resource=account)
                >>> # Returns AccountAdmin schema
                >>>
                >>> # Owner beats agent and public
                >>> owner = User(id=account.user_id)
                >>> api.get_response_schema(viewer=owner, resource=account)
                >>> # Returns AccountOwner schema
                >>>
                >>> # Agent beats public (if agent_schema set)
                >>> agent = AgentCredential(is_agent=True)
                >>> api.get_response_schema(viewer=agent, resource=account)
                >>> # Returns AccountAgent schema
                >>>
                >>> # Public is the fallback
                >>> api.get_response_schema(viewer=None, resource=account)
                >>> # Returns AccountPublic schema

            3-Level backward compatibility (no agent support):
                >>> # API with agent_schema=None
                >>> class UserAPI(SchemaBasedAPIBase[User, UserPublic, None, UserOwner, UserAdmin]):
                ...     public_schema = UserPublic
                ...     # agent_schema not set (defaults to None)
                ...     owner_schema = UserOwner
                ...     admin_schema = UserAdmin
                ...
                >>> # Agent gets public schema when agent_schema is None
                >>> agent = AgentCredential(is_agent=True)
                >>> api.get_response_schema(viewer=agent, resource=user)
                >>> # Returns UserPublic schema (no agent level defined)

            Permission hierarchy examples:
                >>> # Even if a user is both owner and agent, owner wins
                >>> owner_agent = User(id=account.user_id, user_type="agent")
                >>> api.get_response_schema(viewer=owner_agent, resource=account)
                >>> # Returns AccountOwner schema (owner > agent)
                >>>
                >>> # Even if a user is admin and owner, admin wins
                >>> admin_owner = User(id=account.user_id, is_superuser=True)
                >>> api.get_response_schema(viewer=admin_owner, resource=account)
                >>> # Returns AccountAdmin schema (admin > owner)
        """
        # Check highest permission first - admin access
        if self._is_admin(viewer):
            return self.admin_schema

        # Check resource ownership - owner beats agent
        if self._is_owner(viewer, resource):
            return self.owner_schema

        # Check agent status - only if agent_schema configured
        if self.agent_schema is not None and self._is_agent(viewer):
            return self.agent_schema

        # Default to public schema for all other viewers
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

        Default implementation checks for common agent indicators using
        three detection strategies, applied in order:

        1. **Explicit flag**: viewer.is_agent == True
           - Use for: Credential objects with explicit agent marking
           - Example: AgentCredential(is_agent=True)

        2. **Type-based**: viewer.user_type == "agent"
           - Use for: Systems with user_type enumeration
           - Example: User(user_type="agent")

        3. **Attribute-based**: hasattr(viewer, "agent_scope")
           - Use for: Agent-specific credential objects
           - Example: AgentCredential with agent_scope attribute

        Override this method to implement custom agent detection logic
        appropriate for your application's authentication system. This is
        especially useful when integrating with existing auth systems or
        using framework-specific credential types.

        Args:
            viewer: The viewing user/entity (None for unauthenticated)

        Returns:
            True if viewer is an AI agent, False otherwise

        Example:
            Default detection (tries all three strategies):
                >>> # Strategy 1: Explicit flag
                >>> agent1 = AgentCredential(is_agent=True)
                >>> api._is_agent(agent1)
                True
                >>>
                >>> # Strategy 2: Type-based
                >>> agent2 = User(user_type="agent")
                >>> api._is_agent(agent2)
                True
                >>>
                >>> # Strategy 3: Attribute-based
                >>> agent3 = AgentCredential(agent_scope=["deals:read"])
                >>> api._is_agent(agent3)
                True

            Custom detection (type-safe approach):
                >>> class AccountAPI(SchemaBasedAPIBase):
                ...     def _is_agent(self, viewer):
                ...         # Use isinstance for type-safe detection
                ...         return isinstance(viewer, AgentCredential)
                ...
                >>> api = AccountAPI()
                >>> api._is_agent(AgentCredential(...))
                True
                >>> api._is_agent(User(...))
                False

            Integration with auth systems:
                >>> class DealAPI(SchemaBasedAPIBase):
                ...     def _is_agent(self, viewer):
                ...         # Custom logic for OAuth2/JWT tokens
                ...         if hasattr(viewer, "scopes"):
                ...             return "agent:access" in viewer.scopes
                ...         return False

        Note:
            Agent detection runs AFTER admin and owner checks in the
            permission hierarchy. Admins and owners get their respective
            schemas even if they're also marked as agents.

            Performance: This method is NOT called at all when agent_schema is None,
            avoiding unnecessary detection overhead for 3-level APIs. The check
            `self.agent_schema is not None` short-circuits before calling _is_agent().
        """
        # Strategy 1: Check explicit agent flag
        if getattr(viewer, "is_agent", False):
            return True
        # Strategy 2: Check user type enumeration
        if getattr(viewer, "user_type", None) == "agent":
            return True
        # Strategy 3: Check for agent-specific attributes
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
