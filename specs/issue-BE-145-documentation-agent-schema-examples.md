# Documentation: Agent Schema Examples

## Metadata
- **Issue**: `BE-145`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-11
- **Session**: `2025-11-11_generate-spec_be-145_e029f2`
- **Parent**: BE-142: Add Agent-Level Permissions to API Facade Pattern

## Issue Context

### Problem Statement
BE-143 implemented agent-level permissions in SchemaBasedAPIBase, adding support for a 4-level permission hierarchy (admin > owner > agent > public). However, the documentation lacks comprehensive examples showing developers how to use this new functionality.

Developers need:
- Clear examples of 4-level schema hierarchies with agent schemas
- Understanding of default agent detection patterns
- Override patterns for custom agent detection
- Documentation of permission hierarchy with agent level

### Solution Approach
Update SchemaBasedAPIBase documentation with detailed docstrings and inline comments:
1. **Class docstring**: Add 4-level example showing agent schema usage
2. **_is_agent() docstring**: Document default detection logic and override patterns
3. **get_response_schema() docstring**: Update hierarchy to include agent level
4. **Inline comments**: Explain complex logic and type parameters

### Success Criteria
- ✅ SchemaBasedAPIBase class docstring updated with 4-level example
- ✅ _is_agent() docstring includes default detection + override pattern
- ✅ get_response_schema() docstring shows agent precedence
- ✅ Inline comments added for complex logic
- ✅ Examples are copy-paste ready
- ✅ Documentation builds without warnings

## Codebase Analysis

### Current Implementation

**File**: `pattern_stack/molecules/apis/base.py`

The SchemaBasedAPIBase class already has BE-143 implementation complete:
- ✅ TAgent type parameter added (line 10-12)
- ✅ Generic signature includes TAgent (line 39)
- ✅ agent_schema attribute (needs documentation)
- ✅ _is_agent() method (needs comprehensive docstring)
- ✅ get_response_schema() with agent check (needs updated docstring)

**Documentation Gaps**:
1. Class docstring (lines 40-103) - Only shows 3-level example
2. Type Parameters section - TAgent mentioned but no detailed example
3. _is_agent() method - Missing docstring entirely
4. get_response_schema() - Hierarchy doesn't mention agent level
5. No inline comments explaining agent schema defaults

### Documentation Patterns

**From `pattern_stack/atoms/api/permissions.py`**:
- Comprehensive module docstrings with "Key Components" sections
- Detailed enum docstrings with hierarchy explanations
- Helper function docstrings with usage examples
- Multi-line code examples using >>> prompt style

**From existing SchemaBasedAPIBase**:
- Type Parameters section listing all generic types
- Class Attributes section
- Multi-paragraph Usage section with complete examples
- Note sections for important details

### Architectural Constraints
- **Documentation Only**: No code changes, only docstrings and comments
- **Backward Compatibility**: Examples must show both 3-level and 4-level usage
- **Type Safety**: Examples must be type-correct
- **Testing**: No new tests required (documentation only)

## Implementation Plan

### Phase 1: Update Class Docstring

**Why**: Add comprehensive 4-level example showing agent schema usage pattern.

**Tasks**:

1. **Update Type Parameters Section**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: Lines 47-51 (Type Parameters section)
   - Action: Add TAgent parameter with detailed description
   - Pattern: Follow existing TModel, TPublic format

2. **Add 4-Level Usage Example**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: After existing 3-level usage example (~line 99)
   - Action: Add complete 4-level example with Account domain
   - Pattern: Show all 4 schemas (Public, Agent, Owner, Admin) with progressive field disclosure

3. **Add Note About Backward Compatibility**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: After usage examples
   - Action: Add note explaining agent_schema is optional
   - Pattern: Use Note: section format

### Phase 2: Add _is_agent() Method Docstring

**Why**: Document default detection logic and provide override pattern.

**Tasks**:

1. **Write Comprehensive Docstring**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: _is_agent() method (after line 152)
   - Action: Add docstring with description, default detection, override example
   - Pattern: Mirror _is_admin() docstring structure

2. **Document Detection Strategies**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: In _is_agent() docstring
   - Action: List all 3 detection methods with explanations
   - Pattern: Bullet list showing viewer.is_agent, viewer.user_type, hasattr checks

3. **Add Override Example**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: In _is_agent() docstring Example section
   - Action: Show custom detection with isinstance pattern
   - Pattern: >>> style code block

### Phase 3: Update get_response_schema() Docstring

**Why**: Clarify 4-level permission hierarchy with agent level.

**Tasks**:

1. **Update Permission Hierarchy List**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: Lines 113-116 (hierarchy list)
   - Action: Add agent level between owner and public
   - Pattern: Numbered list with clear precedence

2. **Add Agent Level Note**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: get_response_schema() docstring Note section
   - Action: Explain agent_schema=None behavior
   - Pattern: "Agent level is optional. If agent_schema=None, agents get public_schema."

3. **Add Agent Example**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: get_response_schema() docstring Example section
   - Action: Show agent viewer getting agent schema
   - Pattern: >>> style showing both with/without agent_schema

### Phase 4: Add Inline Comments

**Why**: Explain complex logic and defaults for maintainability.

**Tasks**:

1. **Comment Type Parameter Defaults**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: Lines 8-12 (TypeVar definitions)
   - Action: Add comment explaining TAgent can be None
   - Pattern: # inline comment

2. **Comment agent_schema Default**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: Line with agent_schema attribute
   - Action: Add comment explaining None default for backward compatibility
   - Pattern: # inline comment

3. **Comment Permission Hierarchy Flow**
   - File: `pattern_stack/molecules/apis/base.py`
   - Location: get_response_schema() method implementation
   - Action: Add comments explaining each check in hierarchy
   - Pattern: # inline comments before each if statement

## Detailed Task Breakdown

### Task 1: Update Type Parameters Section

**File**: `pattern_stack/molecules/apis/base.py`

**Current** (lines 47-51):
```python
Type Parameters:
    TModel: The domain model type (e.g., User, Product, Account)
    TPublic: Pydantic schema for public (unauthenticated) viewers
    TOwner: Pydantic schema for resource owners (more fields visible)
    TAdmin: Pydantic schema for administrators (all fields visible)
```

**Updated**:
```python
Type Parameters:
    TModel: The domain model type (e.g., User, Product, Account)
    TPublic: Pydantic schema for public (unauthenticated) viewers
    TAgent: Pydantic schema for AI agents (optional, can be None)
        - Use for: Business context without private data
        - Examples: Deal value, stage, contacts for AI suggestions
        - Falls back to public if not set
    TOwner: Pydantic schema for resource owners (more fields visible)
    TAdmin: Pydantic schema for administrators (all fields visible)
```

**Lines affected**: ~7 lines

**Complexity**: Low

---

### Task 2: Add 4-Level Usage Example

**File**: `pattern_stack/molecules/apis/base.py`

**Location**: After existing usage example (~line 99)

**Add**:
```python
    4-Level Example (with AI agent support):
        >>> from pydantic import BaseModel
        >>> from decimal import Decimal
        >>> from pattern_stack.atoms.api.permissions import agent_field, owner_field, admin_field
        >>>
        >>> # Public schema - minimal info for unauthenticated viewers
        >>> class AccountPublic(BaseModel):
        ...     id: UUID
        ...     name: str
        ...     class Config:
        ...         from_attributes = True
        ...
        >>> # Agent schema - business context for AI agents
        >>> class AccountAgent(BaseModel):
        ...     id: UUID
        ...     name: str
        ...     value: Decimal = agent_field(description="Deal value for AI context")
        ...     stage: str = agent_field(description="Current stage")
        ...     contacts: list[str] = agent_field(description="Contact names")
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
        ...     created_by: UUID = admin_field(description="Created by user")
        ...     audit_log: list[dict] = admin_field(description="Change history")
        ...     class Config:
        ...         from_attributes = True
        ...
        >>> # API with 4-level permissions
        >>> class AccountAPI(SchemaBasedAPIBase[
        ...     Account,        # TModel
        ...     AccountPublic,  # TPublic
        ...     AccountAgent,   # TAgent - NEW!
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
        >>> # AI agent gets business context without private data
        >>> agent = AgentCredential(is_agent=True)
        >>> account = Account(id=uuid4(), name="ACME Corp", value=Decimal("50000"), ...)
        >>> response = api.serialize_with_permissions(account, viewer=agent)
        >>> # {'id': '...', 'name': 'ACME Corp', 'value': 50000, 'stage': 'negotiation', 'contacts': [...]}
        >>> # Agent sees value/stage/contacts but NOT internal_notes or strategy

    3-Level Example (backward compatible):
        >>> # If you don't need agent level, set TAgent to None
        >>> class UserAPI(SchemaBasedAPIBase[
        ...     User,
        ...     UserPublic,
        ...     None,        # No agent level
        ...     UserOwner,
        ...     UserAdmin
        ... ]):
        ...     public_schema = UserPublic
        ...     # agent_schema not set - agents get public_schema
        ...     owner_schema = UserOwner
        ...     admin_schema = UserAdmin
        ...
        ...     def _is_owner(self, viewer, resource):
        ...         return viewer and resource.id == viewer.id
```

**Lines affected**: ~80 lines

**Complexity**: Medium - detailed example with all 4 schemas

---

### Task 3: Add _is_agent() Method Docstring

**File**: `pattern_stack/molecules/apis/base.py`

**Location**: _is_agent() method (currently has no docstring)

**Add**:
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
        Default detection:
            >>> agent = AgentCredential(is_agent=True)
            >>> api._is_agent(agent)
            True
            >>>
            >>> user = User(user_type="agent")
            >>> api._is_agent(user)
            True

        Custom detection:
            >>> class MyAPI(SchemaBasedAPIBase):
            ...     def _is_agent(self, viewer):
            ...         # Use isinstance for type-safe detection
            ...         return isinstance(viewer, AgentCredential)
            ...
            >>> api = MyAPI()
            >>> api._is_agent(AgentCredential(...))
            True

    Note:
        Agent detection runs AFTER admin and owner checks in the
        permission hierarchy. Admins and owners get their respective
        schemas even if they're also marked as agents.
    """
```

**Lines affected**: ~40 lines

**Complexity**: Low - follows _is_admin() pattern

---

### Task 4: Update get_response_schema() Docstring

**File**: `pattern_stack/molecules/apis/base.py`

**Current** (lines 110-128):
```python
def get_response_schema(self, viewer: Any, resource: TModel) -> type[BaseModel]:
    """Get appropriate schema based on viewer permissions.

    Selects the most permissive schema the viewer is authorized for:
    1. Admin schema if viewer is an administrator
    2. Owner schema if viewer owns the resource
    3. Public schema as fallback for all other viewers

    Args:
        viewer: The viewing user/entity (None for unauthenticated)
        resource: The resource being viewed

    Returns:
        The appropriate Pydantic schema class for this viewer

    Example:
        >>> schema = api.get_response_schema(viewer=admin_user, resource=user_data)
        >>> # Returns admin_schema for admin viewers
    """
```

**Updated**:
```python
def get_response_schema(self, viewer: Any, resource: TModel) -> type[BaseModel]:
    """Get appropriate schema based on viewer permissions.

    Selects the most permissive schema the viewer is authorized for:
    1. Admin schema if viewer is an administrator
    2. Owner schema if viewer owns the resource
    3. Agent schema if viewer is an agent AND agent_schema is set
    4. Public schema as fallback for all other viewers

    The permission hierarchy ensures that admins and owners always get
    their full access even if they're also detected as agents.

    Args:
        viewer: The viewing user/entity (None for unauthenticated)
        resource: The resource being viewed

    Returns:
        The appropriate Pydantic schema class for this viewer

    Note:
        Agent level is optional. If agent_schema=None, agents receive
        the public_schema just like other non-owner viewers.

    Example:
        With agent support:
            >>> agent = AgentCredential(is_agent=True)
            >>> schema = api.get_response_schema(viewer=agent, resource=account)
            >>> # Returns agent_schema (business context for AI)

        Without agent support:
            >>> # API with agent_schema=None (3-level)
            >>> schema = api.get_response_schema(viewer=agent, resource=user)
            >>> # Returns public_schema (no agent level defined)

        Permission hierarchy:
            >>> # Admin beats owner beats agent beats public
            >>> api.get_response_schema(admin, resource)  # admin_schema
            >>> api.get_response_schema(owner, resource)  # owner_schema
            >>> api.get_response_schema(agent, resource)  # agent_schema
            >>> api.get_response_schema(None, resource)   # public_schema
    """
```

**Lines affected**: ~30 lines (replacing existing ~18 lines)

**Complexity**: Low - enhanced docstring with examples

---

### Task 5: Add Inline Comments

**File**: `pattern_stack/molecules/apis/base.py`

**Location 1**: Type parameters (lines 8-12)

**Add comment**:
```python
# Type variables for generic schema-based API
TModel = TypeVar("TModel")
TPublic = TypeVar("TPublic", bound=BaseModel)
TAgent = TypeVar("TAgent", bound=BaseModel | None)  # Optional: can be None for 3-level APIs
TOwner = TypeVar("TOwner", bound=BaseModel)
TAdmin = TypeVar("TAdmin", bound=BaseModel)
```

**Location 2**: agent_schema attribute (after line 106)

**Add comment**:
```python
public_schema: type[TPublic]
agent_schema: type[TAgent] | None = None  # None default enables backward compatibility
owner_schema: type[TOwner]
admin_schema: type[TAdmin]
```

**Location 3**: get_response_schema() implementation (lines 129-133)

**Add comments**:
```python
def get_response_schema(self, viewer: Any, resource: TModel) -> type[BaseModel]:
    """..."""
    # Check highest permission first - admin access
    if self._is_admin(viewer):
        return self.admin_schema

    # Check resource ownership - owner beats agent
    if self._is_owner(viewer, resource):
        return self.owner_schema

    # Check agent status - only if agent_schema configured
    if self.agent_schema and self._is_agent(viewer):
        return self.agent_schema

    # Default to public schema for all other viewers
    return self.public_schema
```

**Lines affected**: ~10 lines

**Complexity**: Low - inline clarifications

---

## File Changes

### Files to Modify

#### `pattern_stack/molecules/apis/base.py`
**Why**: Update documentation for agent-level permissions

**Changes**:
1. Update Type Parameters section - add TAgent description (~7 lines)
2. Add 4-level usage example - complete Account example (~80 lines)
3. Add 3-level backward compatibility example (~20 lines)
4. Add _is_agent() method docstring (~40 lines)
5. Update get_response_schema() docstring (~30 lines)
6. Add inline comments for type parameters, attributes, and logic (~10 lines)

**Lines affected**: ~187 lines total (mostly new documentation)

**Complexity**: Low-Medium - documentation additions, no code changes

### No New Files Required

All changes are documentation additions to existing file.

## Testing Strategy

### No New Tests Required

This is a documentation-only issue. The implementation (BE-143) already has comprehensive tests.

### Documentation Validation

**Validation Steps**:
1. **Docstring Syntax**: Ensure all docstrings are valid Python docstrings
2. **Example Correctness**: Verify all code examples are syntactically correct
3. **Type Correctness**: Ensure examples match actual type signatures
4. **Consistency**: Check examples align with implementation

**Validation Commands**:
```bash
# Check Python syntax
python -m py_compile pattern_stack/molecules/apis/base.py

# Run type checking
make typecheck

# Run linting (docstring style)
make lint

# Build documentation (if using sphinx/mkdocs)
# make docs
```

### Edge Cases

None - documentation only changes.

## Dependencies

### Existing Dependencies Used
- None - documentation uses standard Python docstring format

### No New Dependencies Required

## Validation Commands

Execute these commands to validate implementation:

```bash
# Check Python syntax
python -m py_compile pattern_stack/molecules/apis/base.py

# Run type checking (ensure examples are type-correct)
make typecheck

# Run linting (check docstring formatting)
make lint

# Run formatting (ensure consistent style)
make format

# Run all quality gates
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **Docstring Format**: Use >>> prompt style for examples (standard Python doctest format)
2. **Import Statements**: Examples should show imports when needed for clarity
3. **Type Correctness**: All examples must match actual type signatures
4. **Backward Compatibility**: Examples must show both 3-level and 4-level usage
5. **Agent Field Usage**: Examples should use agent_field() helper from permissions module

### Documentation Best Practices

1. **Progressive Examples**: Start simple (3-level), then show advanced (4-level)
2. **Real-World Domain**: Use Account/Deal domain (more realistic than User)
3. **Complete Examples**: Show all 4 schemas with realistic fields
4. **Copy-Paste Ready**: Examples should work without modification
5. **Explain Defaults**: Document what happens when agent_schema=None

### Documentation Philosophy

**Per project conventions**:
- Comprehensive docstrings with examples
- Type hints throughout (shown in examples)
- Copy-paste ready code
- Explain both default and custom behavior
- Note sections for important details

## References

### Code References
- `pattern_stack/molecules/apis/base.py:39-233` - Current SchemaBasedAPIBase
- `pattern_stack/molecules/apis/base.py:135-151` - _is_admin() docstring pattern
- `pattern_stack/atoms/api/permissions.py:1-22` - Module docstring pattern
- `pattern_stack/atoms/api/permissions.py:140-163` - agent_field() documentation

### Documentation
- `specs/issue-BE-143-agent-schema-support.md` - Implementation spec
- `CLAUDE.md` - Project documentation guidelines
- Python docstring conventions (PEP 257)

### Related Issues
- BE-142: Parent epic (Add Agent-Level Permissions)
- BE-143: Core implementation (already complete)
- BE-144: Comprehensive test suite (separate issue)

## Estimated Effort
**1-2 hours** (from issue)

Breakdown:
- Write comprehensive examples: 45 min
- Update docstrings: 30 min
- Add inline comments: 15 min
- Validation: 15 min

## Ready for Implementation
This spec is complete and ready for `/implement` workflow.

**Next Step**:
```bash
/implement BE-145
```
