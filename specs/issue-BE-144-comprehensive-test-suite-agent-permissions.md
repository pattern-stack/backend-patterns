# Task: Comprehensive Test Suite for Agent Permissions

## Metadata
- **Issue**: `BE-144`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-11
- **Session**: `2025-11-11_generate-spec_be-144_19fb30`
- **Parent**: BE-142: Add Agent-Level Permissions to API Facade Pattern

## Issue Context

### Problem Statement
BE-143 implements core agent-level permissions in SchemaBasedAPIBase (TAgent type parameter, agent_schema attribute, _is_agent() method, and updated get_response_schema()). This new functionality requires comprehensive test coverage to ensure correctness, maintain backward compatibility, and prevent regressions.

The framework needs ~15 unit tests covering all scenarios: schema selection with agent level, agent detection methods, backward compatibility with 3-level APIs, and edge cases.

### Solution Approach
Write a comprehensive test suite (~15 unit tests) in `pattern_stack/__tests__/molecules/apis/test_base.py` covering four test categories:

1. **Schema Selection Tests (4-5 tests)** - Verify agent_schema is selected correctly based on viewer type and schema configuration
2. **Agent Detection Tests (3-4 tests)** - Validate _is_agent() method detects agents via multiple criteria
3. **Backward Compatibility Tests (3-4 tests)** - Ensure existing 3-level APIs work unchanged
4. **Edge Cases (3-4 tests)** - Test corner cases, None values, and error conditions

### Success Criteria
- ✅ ~15 unit tests written across 4 test categories
- ✅ Test fixtures created (MockUserAgent schema, mock agent viewers)
- ✅ 100% coverage on new agent-level code
- ✅ All tests pass
- ✅ No regressions in existing tests
- ✅ Maintain >80% overall atoms/api coverage

## Codebase Analysis

### Current Test File Structure

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py` (292 lines)

**Existing Test Classes**:
- `TestEntityAPIBase` (lines 62-82) - Tests abstract base class
- `TestSchemaBasedAPIBase` (lines 86-292) - Tests 3-level permission system

**Existing Mock Objects**:
- `MockUser` - Domain model with id, username, email, is_superuser
- `MockUserPublic` - Public schema (id, username only)
- `MockUserOwner` - Owner schema (adds email)
- `MockUserAdmin` - Admin schema (all fields)

**Existing Fixtures**:
- `mock_user_api` - 3-level API (Public, Owner, Admin)
- `mock_users` - Regular and admin MockUser instances

**Test Patterns**:
- Use `@pytest.mark.unit` decorator
- Descriptive test names: `test_scenario_with_context`
- Fixtures for reusable objects
- Simple mock objects: `type('obj', (object,), {'attr': value})()`
- Comprehensive docstrings

### Implementation to Test (from BE-143)

**Changes in `pattern_stack/molecules/apis/base.py`**:

1. **TAgent TypeVar** (new line ~11):
   ```python
   TAgent = TypeVar("TAgent", bound=BaseModel | None)
   ```

2. **Updated Generic** (line 39):
   ```python
   class SchemaBasedAPIBase(EntityAPIBase, Generic[TModel, TPublic, TAgent, TOwner, TAdmin]):
   ```

3. **agent_schema Attribute** (new line ~107):
   ```python
   agent_schema: type[TAgent] | None = None
   ```

4. **_is_agent() Method** (new method ~153):
   ```python
   def _is_agent(self, viewer: Any) -> bool:
       """Check if viewer is an AI agent.

       Default implementation checks for common indicators:
       - viewer.is_agent == True
       - viewer.user_type == "agent"
       - hasattr(viewer, "agent_scope")

       Override to implement custom logic.
       """
       if getattr(viewer, "is_agent", False):
           return True
       if getattr(viewer, "user_type", None) == "agent":
           return True
       if hasattr(viewer, "agent_scope"):
           return True
       return False
   ```

5. **Updated get_response_schema()** (modified lines 110-133):
   ```python
   def get_response_schema(self, viewer: Any, resource: TModel) -> type[BaseModel]:
       """Get appropriate schema based on viewer permissions.

       Hierarchy: admin > owner > agent > public
       """
       if self._is_admin(viewer):
           return self.admin_schema
       if self._is_owner(viewer, resource):
           return self.owner_schema
       if self.agent_schema and self._is_agent(viewer):  # NEW
           return self.agent_schema
       return self.public_schema
   ```

### Testing Strategy

**Coverage Target**: 100% of new agent-level code:
- TAgent type parameter usage
- agent_schema attribute
- _is_agent() method (all branches)
- get_response_schema() agent logic (both branches)

**Testing Approach**:
- Add new MockUserAgent schema
- Create agent viewer fixtures
- Add 4-level mock_user_api_with_agent fixture
- Add TestAgentSchemaSupport class with ~15 tests
- Keep all existing tests unchanged (backward compatibility)

## Implementation Plan

### Phase 1: Create Mock Agent Schema

**Why**: Need MockUserAgent Pydantic schema for agent-level permission testing

**Tasks**:

1. **Add MockUserAgent Schema**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Location: After MockUserOwner (around line 48)
   - Action: Create Pydantic schema with agent-level fields
   - Pattern: Follow MockUserOwner/MockUserAdmin structure

### Phase 2: Create Test Fixtures

**Why**: Reusable fixtures for agent testing scenarios

**Tasks**:

1. **Create mock_agent Fixture**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Location: In TestAgentSchemaSupport class
   - Action: Create MockUser with is_agent=True
   - Pattern: Similar to mock_users fixture

2. **Create mock_user_api_with_agent Fixture**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Location: In TestAgentSchemaSupport class
   - Action: Create 4-level API with agent_schema set
   - Pattern: Based on mock_user_api fixture but with TAgent parameter

### Phase 3: Write Schema Selection Tests

**Why**: Verify agent_schema is selected correctly based on viewer and configuration

**Tasks**:

1. **Test 1: agent_schema attribute exists**
   - Verify API with agent_schema set has the attribute
   - Assert agent_schema == MockUserAgent

2. **Test 2: Agent viewer gets agent schema**
   - Agent viewer + agent_schema set → returns agent_schema
   - Use mock_agent and assert schema == MockUserAgent

3. **Test 3: Agent without agent_schema gets public**
   - Agent viewer + agent_schema=None → returns public_schema
   - Use 3-level API, assert schema == MockUserPublic

4. **Test 4: Non-agent with agent_schema gets public**
   - Regular viewer + agent_schema set → returns public_schema
   - Ensures agent_schema only applies to agents

5. **Test 5: Permission hierarchy with agent**
   - Admin > Owner > Agent > Public precedence
   - Test all 4 levels in sequence

### Phase 4: Write Agent Detection Tests

**Why**: Validate _is_agent() method correctly identifies agents via multiple criteria

**Tasks**:

1. **Test 1: Detect is_agent flag**
   - Viewer with is_agent=True → detected
   - Use simple mock: type('obj', (object,), {'is_agent': True})()

2. **Test 2: Detect user_type**
   - Viewer with user_type="agent" → detected
   - Use simple mock: type('obj', (object,), {'user_type': 'agent'})()

3. **Test 3: Detect agent_scope**
   - Viewer with agent_scope attribute → detected
   - Use simple mock: type('obj', (object,), {'agent_scope': 'read'})()

4. **Test 4: Regular user not detected**
   - MockUser without agent attributes → not detected
   - Assert _is_agent(regular_user) is False

5. **Test 5: None viewer not detected**
   - None viewer → not detected
   - Assert _is_agent(None) is False

### Phase 5: Write Backward Compatibility Tests

**Why**: Ensure existing 3-level APIs work unchanged

**Tasks**:

1. **Test 1: 3-level API works without TAgent**
   - Use existing mock_user_api (no TAgent parameter)
   - Verify agent treated as public viewer
   - Assert all existing functionality works

2. **Test 2: 4-level API with agent_schema=None**
   - Create API with TAgent but agent_schema=None
   - Agent gets public_schema (not agent)
   - Backward compatible behavior

3. **Test 3: serialize_with_permissions unchanged**
   - Existing serialization works with agent level
   - Agent viewer sees agent-level fields

4. **Test 4: serialize_list_with_permissions unchanged**
   - List serialization works with mixed permissions
   - Per-item schema selection includes agent level

### Phase 6: Write Edge Case Tests

**Why**: Test corner cases and error conditions

**Tasks**:

1. **Test 1: agent_schema set but _is_agent returns False**
   - API has agent_schema but viewer not detected as agent
   - Should return public_schema (not agent)

2. **Test 2: Multiple detection criteria match**
   - Viewer has is_agent=True AND user_type="agent"
   - Should be detected (any criterion sufficient)

3. **Test 3: Viewer missing expected attributes**
   - Viewer object without is_agent, user_type, or agent_scope
   - Should handle gracefully (return False)

4. **Test 4: Override _is_agent with custom logic**
   - Subclass with custom _is_agent() implementation
   - Custom detection logic works correctly

## Detailed Task Breakdown

### Task 1: Add MockUserAgent Schema

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Location**: After MockUserOwner (around line 48)

**Implementation**:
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

**Why**: Agent schemas sit between public and owner - more than public, less than owner

**Lines affected**: ~9 lines

**Complexity**: Low

---

### Task 2: Create TestAgentSchemaSupport Class

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Location**: After TestSchemaBasedAPIBase (around line 293)

**Implementation**:
```python
@pytest.mark.unit
class TestAgentSchemaSupport:
    """Test agent-level permission support in SchemaBasedAPIBase.

    Tests the 4-level permission hierarchy (admin/owner/agent/public)
    introduced in BE-143. Covers:
    - Schema selection with agent level
    - Agent detection via _is_agent()
    - Backward compatibility with 3-level APIs
    - Edge cases and error conditions
    """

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
            agent_schema = MockUserAgent  # Must set explicitly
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

    # Tests go here...
```

**Why**: New test class for agent-specific functionality, keeps tests organized

**Lines affected**: ~50 lines (fixtures + class structure)

**Complexity**: Low

---

### Task 3: Write Schema Selection Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Location**: In TestAgentSchemaSupport class

**Implementation**:
```python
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

    def test_non_agent_with_agent_schema_gets_public(
        self, mock_user_api_with_agent, mock_users
    ):
        """Non-agent viewer with agent_schema set gets public schema."""
        # Regular user (not agent) should get public schema
        other_user = MockUser(uuid4(), "bob", "bob@example.com")
        schema = mock_user_api_with_agent.get_response_schema(
            viewer=other_user, resource=mock_users["regular"]
        )
        assert schema == MockUserPublic

    def test_permission_hierarchy_with_agent(
        self, mock_user_api_with_agent, mock_agent, mock_users
    ):
        """Permission hierarchy: admin > owner > agent > public."""
        user = mock_users["regular"]
        admin = mock_users["admin"]

        # Admin gets admin schema
        assert (
            mock_user_api_with_agent.get_response_schema(admin, user)
            == MockUserAdmin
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
            mock_user_api_with_agent.get_response_schema(None, user)
            == MockUserPublic
        )
```

**Coverage**: 5 tests covering schema selection logic

**Lines affected**: ~70 lines

**Complexity**: Low-Medium

---

### Task 4: Write Agent Detection Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Location**: In TestAgentSchemaSupport class

**Implementation**:
```python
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
```

**Coverage**: 5 tests covering all detection criteria

**Lines affected**: ~25 lines

**Complexity**: Low

---

### Task 5: Write Backward Compatibility Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Location**: In TestAgentSchemaSupport class

**Implementation**:
```python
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

    def test_four_level_with_agent_schema_none(self, mock_users):
        """4-level API with agent_schema=None behaves like 3-level."""
        from pattern_stack.molecules.apis import SchemaBasedAPIBase

        class MockUserAPI(
            SchemaBasedAPIBase[
                MockUser,
                MockUserPublic,
                None,  # TAgent but no schema
                MockUserOwner,
                MockUserAdmin,
            ]
        ):
            public_schema = MockUserPublic
            agent_schema = None  # Explicitly None
            owner_schema = MockUserOwner
            admin_schema = MockUserAdmin

            def _is_owner(self, viewer: Any, resource: MockUser) -> bool:
                if viewer is None:
                    return False
                return resource.id == viewer.id

        api = MockUserAPI()
        agent = MockUser(uuid4(), "agent", "agent@example.com")
        agent.is_agent = True

        # Agent gets public schema (agent_schema is None)
        schema = api.get_response_schema(agent, mock_users["regular"])
        assert schema == MockUserPublic

    def test_serialize_with_permissions_includes_agent(
        self, mock_user_api_with_agent, mock_agent, mock_users
    ):
        """Serialization with agent permissions works correctly."""
        user = mock_users["regular"]
        result = mock_user_api_with_agent.serialize_with_permissions(
            user, viewer=mock_agent
        )

        # Agent schema includes email but not is_superuser
        assert "id" in result
        assert "username" in result
        assert "email" in result  # Agent level includes email
        assert "is_superuser" not in result  # Admin only
```

**Coverage**: 3 tests ensuring backward compatibility

**Lines affected**: ~60 lines

**Complexity**: Medium

---

### Task 6: Write Edge Case Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Location**: In TestAgentSchemaSupport class

**Implementation**:
```python
    def test_agent_schema_set_but_viewer_not_agent(
        self, mock_user_api_with_agent, mock_users
    ):
        """agent_schema set but viewer not detected as agent gets public."""
        # Regular user without agent attributes
        regular_user = mock_users["regular"]
        schema = mock_user_api_with_agent.get_response_schema(
            viewer=regular_user, resource=mock_users["regular"]
        )
        # Should get public schema (not owner, not agent)
        assert schema == MockUserPublic

    def test_multiple_agent_detection_criteria(self, mock_user_api_with_agent):
        """Viewer with multiple agent indicators is detected."""
        # Viewer has BOTH is_agent and user_type
        viewer = type('obj', (object,), {
            'is_agent': True,
            'user_type': 'agent',
            'agent_scope': 'read:all'
        })()
        assert mock_user_api_with_agent._is_agent(viewer) is True

    def test_viewer_missing_attributes_safe(self, mock_user_api_with_agent):
        """Viewer without expected attributes handled gracefully."""
        # Minimal object with no agent attributes
        viewer = type('obj', (object,), {})()
        # Should not raise, should return False
        assert mock_user_api_with_agent._is_agent(viewer) is False

    def test_custom_is_agent_override(self, mock_users):
        """Custom _is_agent() implementation works correctly."""
        from pattern_stack.molecules.apis import SchemaBasedAPIBase

        class CustomAgentAPI(
            SchemaBasedAPIBase[
                MockUser,
                MockUserPublic,
                MockUserAgent,
                MockUserOwner,
                MockUserAdmin,
            ]
        ):
            public_schema = MockUserPublic
            agent_schema = MockUserAgent
            owner_schema = MockUserOwner
            admin_schema = MockUserAdmin

            def _is_owner(self, viewer: Any, resource: MockUser) -> bool:
                if viewer is None:
                    return False
                return resource.id == viewer.id

            def _is_agent(self, viewer: Any) -> bool:
                """Custom: only username starting with 'bot_' is agent."""
                return getattr(viewer, "username", "").startswith("bot_")

        api = CustomAgentAPI()

        # User with bot_ username is agent
        bot_user = MockUser(uuid4(), "bot_assistant", "bot@example.com")
        assert api._is_agent(bot_user) is True

        # Regular user is not agent
        assert api._is_agent(mock_users["regular"]) is False
```

**Coverage**: 4 tests for edge cases

**Lines affected**: ~60 lines

**Complexity**: Medium

---

## File Changes

### Files to Modify

#### `pattern_stack/__tests__/molecules/apis/test_base.py`
**Why**: Add comprehensive test suite for agent-level permissions

**Changes**:
- Add MockUserAgent schema (~9 lines)
- Add TestAgentSchemaSupport class (~215 lines):
  - 2 fixtures (mock_user_api_with_agent, mock_agent)
  - 5 schema selection tests
  - 5 agent detection tests
  - 3 backward compatibility tests
  - 4 edge case tests

**Total lines added**: ~224 lines

**Complexity**: Medium (comprehensive test suite)

**Test Distribution**:
- Schema Selection: 5 tests
- Agent Detection: 5 tests
- Backward Compatibility: 3 tests
- Edge Cases: 4 tests
- **Total**: 17 tests (exceeds target of ~15)

### No New Files Required

All tests added to existing test file.

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**New Test Class**: `TestAgentSchemaSupport`

**Test Categories**:

1. **Schema Selection (5 tests)**:
   - agent_schema attribute exists
   - Agent gets agent_schema
   - Agent without agent_schema gets public
   - Non-agent with agent_schema gets public
   - Full permission hierarchy (admin > owner > agent > public)

2. **Agent Detection (5 tests)**:
   - Detect is_agent flag
   - Detect user_type="agent"
   - Detect agent_scope attribute
   - Regular user not detected
   - None viewer not detected

3. **Backward Compatibility (3 tests)**:
   - 3-level API works unchanged
   - 4-level with agent_schema=None
   - Serialization includes agent level

4. **Edge Cases (4 tests)**:
   - agent_schema set but viewer not agent
   - Multiple detection criteria
   - Missing attributes handled gracefully
   - Custom _is_agent() override

**Total**: 17 unit tests (target: ~15)

### Coverage Goals

- **New agent code**: 100% coverage
  - agent_schema attribute usage
  - _is_agent() method (all branches)
  - get_response_schema() agent logic

- **Overall**: Maintain >80% coverage

### Test Execution

```bash
# Run all molecule tests
pytest pattern_stack/__tests__/molecules/apis/test_base.py -v

# Run only agent tests
pytest pattern_stack/__tests__/molecules/apis/test_base.py::TestAgentSchemaSupport -v

# Run with coverage
pytest pattern_stack/__tests__/molecules/apis/test_base.py --cov=pattern_stack.molecules.apis --cov-report=term-missing
```

### Edge Cases Covered

1. **agent_schema=None** - Agents get public schema (backward compat)
2. **Agent is also owner** - Owner schema takes precedence
3. **Agent is also admin** - Admin schema takes precedence
4. **None viewer** - Public schema, not agent
5. **Viewer missing attributes** - Graceful handling with getattr defaults
6. **Multiple detection criteria** - Any criterion sufficient
7. **Custom _is_agent()** - Override works correctly

## Dependencies

### Existing Dependencies Used
- `pytest` - Test framework
- `pytest.mark.unit` - Unit test marker
- `pydantic` - BaseModel for schemas
- `typing` - Type annotations (Any, UUID)
- `uuid` - uuid4 for test data

### No New Dependencies Required

All testing dependencies already available.

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all tests
make test

# Run only unit tests
make test-unit

# Run specific test file
pytest pattern_stack/__tests__/molecules/apis/test_base.py -v

# Run specific test class
pytest pattern_stack/__tests__/molecules/apis/test_base.py::TestAgentSchemaSupport -v

# Run with coverage
pytest pattern_stack/__tests__/molecules/apis/test_base.py --cov=pattern_stack.molecules.apis --cov-report=term-missing

# Check coverage meets 100% on new code
pytest --cov=pattern_stack.molecules.apis --cov-report=term-missing --cov-fail-under=100

# Type checking
make typecheck

# Linting
make lint

# All quality gates
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotcas

1. **Test Order Matters**: BE-143 must be implemented BEFORE these tests will pass
2. **Mock Agent Creation**: Use `agent.is_agent = True` after MockUser construction
3. **Fixture Reuse**: Use existing mock_user_api for 3-level backward compat tests
4. **Simple Mocks**: Use `type('obj', (object,), {attrs})()` for minimal test objects
5. **None Guards**: Tests verify getattr defaults work (no AttributeError)

### Test Dependencies

**Required Fixtures** (new):
- `mock_user_api_with_agent` - 4-level API with agent support
- `mock_agent` - Agent viewer for testing

**Reused Fixtures** (existing):
- `mock_user_api` - 3-level API for backward compat tests
- `mock_users` - Regular and admin users

### Testing Philosophy

**Comprehensive Coverage**: Write tests for:
- Happy path (agent gets agent schema)
- Backward compatibility (3-level APIs unchanged)
- Edge cases (None, missing attributes, custom logic)
- Permission hierarchy (admin > owner > agent > public)
- All detection methods (is_agent, user_type, agent_scope)

**Test Isolation**: Each test should:
- Have a clear, single purpose
- Be independent of other tests
- Have descriptive docstring
- Use appropriate fixtures

### Performance Considerations

These are fast unit tests (no database):
- Simple mock objects
- In-memory operations only
- Should run in <100ms total

## References

### Code References
- `pattern_stack/molecules/apis/base.py:39-233` - SchemaBasedAPIBase to test
- `pattern_stack/__tests__/molecules/apis/test_base.py:86-292` - Existing test patterns
- `specs/issue-BE-143-agent-schema-support.md` - Implementation spec

### Documentation
- `pattern_stack/molecules/apis/base.py:40-103` - Class docstring
- `pattern_stack/atoms/api/permissions.py:1-22` - Permission utilities

### Related Issues
- BE-142: Parent epic (Add Agent-Level Permissions)
- BE-143: Core implementation (must be done FIRST)
- BE-145: Documentation updates (follow-up)

## Estimated Effort
**2-3 hours** (from issue)

Breakdown:
- Mock schema creation: 15 minutes
- Test fixtures: 30 minutes
- Schema selection tests: 45 minutes
- Agent detection tests: 30 minutes
- Backward compatibility tests: 30 minutes
- Edge case tests: 45 minutes
- Validation and cleanup: 15 minutes

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Prerequisites**:
- ✅ BE-143 must be implemented first (core agent support)
- ✅ All existing tests must be passing

**Next Steps**:
```bash
# First, implement BE-143
/implement BE-143

# Then implement these tests
/implement BE-144
```

**Test Execution**:
```bash
# After implementation
pytest pattern_stack/__tests__/molecules/apis/test_base.py::TestAgentSchemaSupport -v
```

All 17 tests should pass with 100% coverage on agent-level code.
