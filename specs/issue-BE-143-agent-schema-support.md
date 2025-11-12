# Task: Core Implementation - Agent Schema Support

## Metadata
- **Issue**: `BE-143`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-11
- **Session**: `2025-11-11_generate-spec_be-143_3e210c`
- **Parent**: BE-142: Add Agent-Level Permissions to API Facade Pattern

## Issue Context

### Problem Statement
Pattern Stack's SchemaBasedAPIBase currently supports only a 3-level permission hierarchy (admin/owner/public). AI agents need access to business context (deal values, contacts, stage history) for generating good suggestions, but should NOT see private owner data (internal notes, strategy, personal discussions).

The framework already provides `agent_field()` helper for marking Pydantic schema fields with AGENT visibility, but SchemaBasedAPIBase has no mechanism to use agent-level schemas. Applications must choose between:
1. **AccountOwner schema** → Privacy violation (agents see private notes/strategy)
2. **AccountPublic schema** → Unusable (agents lack business context)

### Solution Approach
Add an optional 4th type parameter (TAgent) to SchemaBasedAPIBase's Generic signature and implement agent-level schema selection in get_response_schema(). The implementation must maintain 100% backward compatibility with existing 3-level APIs.

**Permission Hierarchy**: admin > owner > agent > public

### Success Criteria
- ✅ TAgent type parameter added to Generic with None default
- ✅ agent_schema class attribute (defaults to None)
- ✅ _is_agent() method with default detection logic
- ✅ get_response_schema() checks agent level correctly
- ✅ Existing 3-level APIs work unchanged (backward compat)
- ✅ Smoke tests validate all scenarios
- ✅ mypy --strict passes

## Codebase Analysis

### Current Implementation

**File**: `pattern_stack/molecules/apis/base.py:39-233`

**Current Generic Signature**:
```python
SchemaBasedAPIBase(EntityAPIBase, Generic[TModel, TPublic, TOwner, TAdmin])
```

**Type Parameters** (lines 8-12):
```python
TModel = TypeVar("TModel")
TPublic = TypeVar("TPublic", bound=BaseModel)
TOwner = TypeVar("TOwner", bound=BaseModel)
TAdmin = TypeVar("TAdmin", bound=BaseModel)
```

**Permission Hierarchy** (lines 129-133):
```python
def get_response_schema(self, viewer: Any, resource: TModel) -> type[BaseModel]:
    if self._is_admin(viewer):
        return self.admin_schema
    if self._is_owner(viewer, resource):
        return self.owner_schema
    return self.public_schema  # fallback
```

**Existing Permission Methods**:
- `_is_admin(viewer)`: Checks `getattr(viewer, "is_superuser", False)`
- `_is_owner(viewer, resource)`: Abstract, must be implemented by subclasses

### Related Components

**agent_field() Helper** (`pattern_stack/atoms/api/permissions.py:140-163`):
- Already exists for marking schema fields
- Uses FieldVisibility.AGENT enum value
- Example: `value: Decimal = agent_field(description="Deal value")`

**Key Insight**: Framework has agent_field() but NO way to use agent schemas in API facades!

### Architectural Constraints

1. **Backward Compatibility**: Existing 3-level APIs MUST work unchanged
2. **Type Safety**: Must pass mypy --strict with complete type annotations
3. **Molecules Layer**: Can only import from atoms, never from features/organisms
4. **Testing**: 80% coverage requirement
5. **Documentation**: Comprehensive docstrings with examples

## Implementation Plan

### Phase 1: Add TAgent Type Parameter

**Why**: Extend Generic signature to support optional agent-level schemas while maintaining backward compatibility.

**Tasks**:

1. **Add TAgent TypeVar**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: After TPublic TypeVar (around line 10)
   - Action: Add `TAgent = TypeVar("TAgent", bound=BaseModel | None)`
   - Pattern: Follow existing TypeVar pattern but allow None

2. **Update Generic Signature**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: Line 39 (class SchemaBasedAPIBase)
   - Action: Change to `Generic[TModel, TPublic, TAgent, TOwner, TAdmin]`
   - Pattern: Insert TAgent between TPublic and TOwner

3. **Update Class Docstring**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: Lines 40-103
   - Action: Add TAgent to Type Parameters section and include 4-level example
   - Pattern: Follow existing docstring structure

### Phase 2: Add agent_schema Attribute and _is_agent() Method

**Why**: Provide the class attribute for agent schemas and detection method following existing patterns.

**Tasks**:

1. **Add agent_schema Class Attribute**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: After public_schema (around line 106)
   - Action: Add `agent_schema: type[TAgent] | None = None`
   - Pattern: Same as other schema attributes but with None default

2. **Implement _is_agent() Method**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: After _is_admin() method (around line 152)
   - Action: Add method with default detection logic
   - Pattern: Mirror _is_admin() structure and docstring style
   - Implementation:
     ```python
     def _is_agent(self, viewer: Any) -> bool:
         """Check if viewer is an AI agent.

         Default implementation checks for common agent indicators:
         - viewer.is_agent == True
         - viewer.user_type == "agent"
         - hasattr(viewer, "agent_scope")

         Override this method to implement custom agent detection logic.

         Args:
             viewer: The viewing user/entity (None for unauthenticated)

         Returns:
             True if viewer is an AI agent, False otherwise

         Example:
             >>> def _is_agent(self, viewer):
             ...     return isinstance(viewer, AgentCredential)
         """
         if getattr(viewer, "is_agent", False):
             return True
         if getattr(viewer, "user_type", None) == "agent":
             return True
         if hasattr(viewer, "agent_scope"):
             return True
         return False
     ```

### Phase 3: Update get_response_schema()

**Why**: Implement 4-level permission hierarchy with agent level between owner and public.

**Tasks**:

1. **Add Agent Check**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: In get_response_schema() method (line 110-133)
   - Action: Add agent check after owner, before public fallback
   - Pattern: Check both agent_schema existence AND _is_agent() result
   - Implementation:
     ```python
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
             Agent level is optional. If agent_schema=None, agents get public_schema.

         Example:
             >>> schema = api.get_response_schema(viewer=agent, resource=deal)
             >>> # Returns agent_schema if set, otherwise public_schema
         """
         if self._is_admin(viewer):
             return self.admin_schema
         if self._is_owner(viewer, resource):
             return self.owner_schema
         if self.agent_schema and self._is_agent(viewer):
             return self.agent_schema
         return self.public_schema
     ```

2. **Update Method Docstring**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: get_response_schema() docstring
   - Action: Add agent level to permission hierarchy documentation
   - Pattern: Follow existing docstring format

### Phase 4: Smoke Tests

**Why**: Validate new functionality and ensure backward compatibility.

**Tasks**:

1. **Create Mock Agent Schema**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Location: After MockUserOwner (around line 47)
   - Action: Add MockUserAgent schema with agent-level fields
   - Implementation:
     ```python
     class MockUserAgent(BaseModel):
         """Agent schema - business context without private data."""

         id: UUID = Field(..., description="User ID")
         username: str = Field(..., description="Username")
         email: str = Field(..., description="Email for agent context")
         # No is_superuser - that's admin-only

         class Config:
             from_attributes = True
     ```

2. **Create 4-Level Mock API**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Location: New fixture or test class
   - Action: Create API with agent_schema set
   - Pattern: Follow existing mock_user_api fixture pattern

3. **Test Agent Schema Selection**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Tests:
     - Agent viewer with agent_schema set → returns agent_schema
     - Agent viewer with agent_schema=None → returns public_schema
     - Non-agent viewer with agent_schema set → returns public_schema
   - Pattern: Follow existing test_get_response_schema_* tests

4. **Test Agent Detection**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Tests:
     - Viewer with is_agent=True → detected
     - Viewer with user_type="agent" → detected
     - Viewer with agent_scope attribute → detected
     - Viewer with none of above → not detected
   - Pattern: Use simple mock objects with attributes

5. **Test Backward Compatibility**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Tests:
     - Existing 3-level API (no TAgent) works unchanged
     - 3-level API with agent_schema=None works
     - Existing tests continue to pass
   - Pattern: Keep all existing tests intact, add new ones

6. **Test Type Checking**
   - Action: Run `mypy --strict` on implementation and tests
   - Verify: No type errors with new TAgent parameter

## Detailed Task Breakdown

### Task 1: Add TAgent TypeVar and Update Generic

**File**: `pattern_stack/molecules/apis/base.py`

**Changes**:

1. Add after line 10:
```python
TAgent = TypeVar("TAgent", bound=BaseModel | None)
```

2. Update line 39:
```python
class SchemaBasedAPIBase(EntityAPIBase, Generic[TModel, TPublic, TAgent, TOwner, TAdmin]):
```

3. Update docstring Type Parameters section (around line 47):
```python
    Type Parameters:
        TModel: The domain model type (e.g., User, Product, Account)
        TPublic: Pydantic schema for public (unauthenticated) viewers
        TAgent: Pydantic schema for AI agents (optional, can be None)
        TOwner: Pydantic schema for resource owners (more fields visible)
        TAdmin: Pydantic schema for administrators (all fields visible)
```

4. Add 4-level usage example to docstring (around line 76):
```python
    4-Level Example (with agent support):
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
        ...     private_notes: str  # Owner's private data
        ...     strategy: str
        ...
        >>> class DealAdmin(BaseModel):
        ...     # Inherits owner fields plus:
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
```

**Reference**: Current docstring at lines 40-103

**Complexity**: Low - straightforward type parameter addition

---

### Task 2: Add agent_schema Attribute

**File**: `pattern_stack/molecules/apis/base.py`

**Changes**:

Add after line 106 (after public_schema):
```python
    agent_schema: type[TAgent] | None = None
```

**Documentation**: Add comment explaining the None default enables backward compatibility

**Complexity**: Low - single line addition

---

### Task 3: Implement _is_agent() Method

**File**: `pattern_stack/molecules/apis/base.py`

**Location**: Insert after _is_admin() method (around line 152)

**Implementation**:
```python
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
        if hasattr(viewer, "agent_scope"):
            return True
        return False
```

**Pattern**: Mirrors _is_admin() structure with multiple detection strategies

**Reference**: _is_admin() at lines 135-151

**Complexity**: Low - follows established pattern

---

### Task 4: Update get_response_schema()

**File**: `pattern_stack/molecules/apis/base.py`

**Location**: Lines 110-133

**Changes**:

1. Update method implementation:
```python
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
        if self.agent_schema and self._is_agent(viewer):
            return self.agent_schema
        return self.public_schema
```

**Key Change**: Insert agent check between owner and public with None guard

**Complexity**: Low - single conditional insertion

---

### Task 5: Create Comprehensive Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**New Test Class**:
```python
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

    def test_agent_without_agent_schema_gets_public(self, mock_user_api, mock_agent, mock_users):
        """Agent viewer without agent_schema set gets public schema."""
        # mock_user_api has no agent_schema (3-level API)
        schema = mock_user_api.get_response_schema(
            viewer=mock_agent, resource=mock_users["regular"]
        )
        assert schema == MockUserPublic

    def test_is_agent_detects_is_agent_flag(self, mock_user_api_with_agent):
        """_is_agent() detects viewer.is_agent=True."""
        viewer = type('obj', (object,), {'is_agent': True})()
        assert mock_user_api_with_agent._is_agent(viewer) is True

    def test_is_agent_detects_user_type(self, mock_user_api_with_agent):
        """_is_agent() detects viewer.user_type='agent'."""
        viewer = type('obj', (object,), {'user_type': 'agent'})()
        assert mock_user_api_with_agent._is_agent(viewer) is True

    def test_is_agent_detects_agent_scope(self, mock_user_api_with_agent):
        """_is_agent() detects hasattr(viewer, 'agent_scope')."""
        viewer = type('obj', (object,), {'agent_scope': 'read:deals'})()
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
        assert mock_user_api_with_agent.get_response_schema(admin, user) == MockUserAdmin

        # Owner gets owner schema (even if agent)
        mock_agent.id = user.id  # Make agent the owner
        assert mock_user_api_with_agent.get_response_schema(mock_agent, user) == MockUserOwner

        # Agent (non-owner) gets agent schema
        mock_agent.id = uuid4()  # Different ID
        assert mock_user_api_with_agent.get_response_schema(mock_agent, user) == MockUserAgent

        # Public gets public schema
        assert mock_user_api_with_agent.get_response_schema(None, user) == MockUserPublic

    def test_backward_compatibility_three_level(self, mock_user_api, mock_agent, mock_users):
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
        result = mock_user_api_with_agent.serialize_with_permissions(user, viewer=mock_agent)

        # Agent schema includes email but not is_superuser
        assert "id" in result
        assert "username" in result
        assert "email" in result
        assert "is_superuser" not in result
```

**Test Coverage**:
- Agent schema attribute exists
- Agent viewer gets agent schema
- Agent without agent_schema gets public
- _is_agent() detection (3 methods)
- Permission hierarchy with agent level
- Backward compatibility (3-level APIs)
- Serialization with agent permissions

**Complexity**: Medium - comprehensive test suite

---

## File Changes

### Files to Modify

#### `pattern_stack/molecules/apis/base.py`
**Why**: Core implementation of agent-level permissions

**Changes**:
- Add TAgent TypeVar (1 line)
- Update Generic signature (1 line)
- Update class docstring with TAgent docs and 4-level example (~30 lines)
- Add agent_schema attribute (1 line)
- Add _is_agent() method (~30 lines)
- Update get_response_schema() implementation and docstring (~15 lines)

**Lines affected**: ~80 lines (mostly documentation)

**Complexity**: Low-Medium (straightforward additions following existing patterns)

#### `pattern_stack/__tests__/molecules/apis/test_base.py`
**Why**: Comprehensive test coverage for new functionality

**Changes**:
- Add MockUserAgent schema (~10 lines)
- Add TestAgentSchemaSupport class (~150 lines)
- Add mock_agent fixture (~10 lines)
- Add mock_user_api_with_agent fixture (~20 lines)

**Lines affected**: ~190 lines

**Complexity**: Medium (comprehensive test suite)

### No New Files Required

All changes are additions/modifications to existing files.

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Test Suites**:

1. **TestAgentSchemaSupport** - New test class
   - Test agent schema attribute
   - Test agent viewer schema selection
   - Test _is_agent() detection methods
   - Test permission hierarchy with agent level
   - Test backward compatibility
   - Test serialization with agent permissions

2. **Existing Tests** - Must continue passing
   - TestEntityAPIBase - No changes needed
   - TestSchemaBasedAPIBase - Should pass unchanged

### Test Coverage Goals

- **New code**: 100% coverage (all new methods/branches)
- **Overall atoms/api**: Maintain 80%+ coverage
- **Type checking**: mypy --strict must pass with no errors

### Edge Cases

1. **agent_schema=None** - Agents get public schema
2. **Agent is also owner** - Owner schema takes precedence
3. **Agent is also admin** - Admin schema takes precedence
4. **None viewer** - Public schema (not agent)
5. **Viewer missing all agent indicators** - Not detected as agent

## Dependencies

### Existing Dependencies Used
- `pydantic`: BaseModel for schema types
- `typing`: Generic, TypeVar, Any for type annotations
- `abc`: ABC, abstractmethod for abstract base class

### No New Dependencies Required

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run tests
make test-unit

# Run type checking
make typecheck

# Run linting
make lint

# Run formatting
make format

# Run all quality gates
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **Type Parameter Order**: TAgent must be inserted BETWEEN TPublic and TOwner, not at the end
2. **None Default**: agent_schema must default to None for backward compatibility
3. **Guard Check**: Must check `self.agent_schema and self._is_agent(viewer)` to avoid NoneType issues
4. **Permission Order**: Agent check must come AFTER owner check (owner > agent in hierarchy)
5. **TypeVar Bound**: TAgent TypeVar needs `bound=BaseModel | None` to allow None

### Backward Compatibility Requirements

**Critical**: Existing 3-level APIs must work with ZERO changes:
- APIs without TAgent type parameter → continue working
- APIs with TAgent but agent_schema=None → agents get public schema
- All existing tests must pass unchanged

### Type Safety Considerations

- TAgent bound to `BaseModel | None` for Optional support
- agent_schema attribute typed as `type[TAgent] | None`
- get_response_schema() return type remains `type[BaseModel]`
- All methods maintain existing type signatures

### Testing Philosophy

**Smoke Tests Only**: Per issue requirements, implement basic unit tests for:
- Each new method/attribute
- Backward compatibility verification
- Basic permission hierarchy validation

Comprehensive test suite (BE-144) will add ~15 additional tests later.

## References

### Code References
- `pattern_stack/molecules/apis/base.py:39-233` - Current SchemaBasedAPIBase
- `pattern_stack/molecules/apis/base.py:135-151` - _is_admin() pattern to follow
- `pattern_stack/atoms/api/permissions.py:140-163` - agent_field() helper
- `pattern_stack/__tests__/molecules/apis/test_base.py:61-233` - Test patterns to follow

### Documentation
- `specs/issue-BE-131-create-base-api-facade-classes.md` - Original API facade spec
- `pattern_stack/atoms/api/permissions.py:1-22` - Permission utilities docs

### Related Issues
- BE-142: Parent epic (Add Agent-Level Permissions)
- BE-144: Comprehensive test suite (follow-up)
- BE-145: Documentation updates (follow-up)

## Estimated Effort
**3-4 hours** (from issue)

Breakdown:
- Implementation: 1-2 hours (straightforward additions)
- Smoke tests: 1-1.5 hours (basic test suite)
- Validation: 0.5 hours (run quality gates, fix any issues)

## Ready for Implementation
This spec is complete and ready for `/implement` workflow.

**Next Step**:
```bash
/implement BE-143
```
