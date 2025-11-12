# Feature: Create Field Visibility Abstraction

## Metadata
- **Issue**: `BE-129`
- **Parent**: `BE-128: Epic: Enhanced API Facade Pattern with Permission Filtering`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-11T04:25:00Z
- **Session**: `2025-11-11_generate-spec_be-129_adb5e1`

## Issue Context

### Problem Statement
Pattern Stack needs a declarative way to mark Pydantic schema fields with visibility levels for permission-based filtering in API responses. Currently, there's no standard mechanism to indicate which fields should be visible to different user roles (PUBLIC/OWNER/ADMIN/INTERNAL), making it difficult to implement consistent permission filtering across the API facade pattern.

This is a foundational piece for BE-128 (Enhanced API Facade Pattern), which will use this metadata to automatically filter response fields based on user context.

### Solution Approach
Implement a domain-agnostic abstraction in `pattern_stack/atoms/api/permissions.py` that provides:
1. A `FieldVisibility` enum with four standard visibility levels
2. A `visible_to()` helper function that attaches visibility metadata to Pydantic fields
3. Convenience wrapper functions for common visibility levels (public_field, owner_field, admin_field)

This follows Pattern Stack's atoms-layer philosophy: domain-agnostic, reusable utilities with zero business logic dependencies.

### Success Criteria
- ✅ FieldVisibility enum with 5 levels (PUBLIC/AGENT/OWNER/ADMIN/INTERNAL)
- ✅ visible_to() function properly attaches metadata to Pydantic Field
- ✅ Convenience helpers (public_field, agent_field, owner_field, admin_field, internal_field)
- ✅ Exported from atoms/api/__init__.py
- ✅ Unit tests with 90%+ coverage
- ✅ Type checking passes (mypy --strict)
- ✅ Comprehensive docstrings with usage examples
- ✅ Agent visibility positioned between PUBLIC and OWNER for AI agent context

## Codebase Analysis

### Relevant Patterns

**Enum Pattern**:
The codebase consistently uses `str, Enum` for string-based enums to ensure JSON serialization compatibility:
```python
# From pattern_stack/atoms/shared/events/types.py
class EventCategory(str, Enum):
    """Categories of events that can be stored."""
    CHANGE = "change"
    STATE = "state"
    BUSINESS = "business"
```

**Pydantic Field with Metadata**:
The codebase uses `pydantic.Field` with `json_schema_extra` for attaching metadata:
```python
# From pattern_stack/atoms/api/pagination.py
page: int = Field(default=1, ge=1, description="Page number (1-based)")
size: int = Field(default=20, ge=1, description="Items per page")
```

**Atoms/API Module Structure**:
- All API utilities live in `pattern_stack/atoms/api/`
- Each module is exported through `__init__.py` with `__all__`
- Consistent use of type hints and docstrings
- No dependencies on other layers (only atoms/shared)

### Similar Implementations

**Security Audit Enums** (`pattern_stack/atoms/security/audit.py`):
- Uses standard Enum (not str, Enum) for internal event types
- Has comprehensive docstrings
- Provides categorized enum values

**Event Category Enum** (`pattern_stack/atoms/shared/events/types.py`):
- Uses `str, Enum` pattern for JSON compatibility
- Well-documented with attribute docstrings
- Clean, concise enum values

**API Response Utilities** (`pattern_stack/atoms/api/responses.py`):
- Demonstrates how to create helper functions that wrap Pydantic Field
- Shows pattern of creating both generic and specific helpers
- Comprehensive type hints with `Any` for flexible metadata

### Architectural Constraints

**Atoms Layer Requirements**:
1. **Domain-agnostic**: Must work for any domain (finance, CRM, inventory, etc.)
2. **Zero business logic**: Pure utility functions only
3. **Import restrictions**: Can only import from other atoms (preferably shared/)
4. **Type safety**: Full type hints, must pass mypy --strict
5. **Framework conventions**: Follow existing patterns in atoms/api/

**Testing Standards**:
- Unit tests in `pattern_stack/__tests__/atoms/api/`
- Minimum 90% coverage (framework uses 80% as baseline, atoms should exceed)
- Test all enum values, helper functions, metadata attachment
- Test edge cases and invalid inputs
- Use pytest markers: `@pytest.mark.unit`

## Implementation Plan

### Phase 1: Foundation (New File Creation)

**Why**: Establish the core abstraction file with enum and type definitions

**Tasks**:
1. **Create permissions.py module**
   - File: `pattern_stack/atoms/api/permissions.py`
   - Action: Create new file with module docstring
   - Pattern: Follow atoms/api module structure (see responses.py, exceptions.py)
   - Include standard imports: `from enum import Enum`, `from typing import Any`
   - Add module-level docstring explaining purpose

2. **Define FieldVisibility enum**
   - File: `pattern_stack/atoms/api/permissions.py`
   - Action: Create FieldVisibility(str, Enum) class
   - Pattern: Use `str, Enum` pattern like EventCategory (events/types.py)
   - Values: PUBLIC, AGENT, OWNER, ADMIN, INTERNAL with lowercase string values
   - Hierarchy: PUBLIC (lowest) → AGENT (AI context) → OWNER (human owner) → ADMIN → INTERNAL (never exposed)
   - Add comprehensive class and attribute docstrings with use cases for each level

### Phase 2: Core Implementation (Helper Functions)

**Why**: Implement the primary API functions that users will consume

**Tasks**:
1. **Implement visible_to() function**
   - File: `pattern_stack/atoms/api/permissions.py`
   - Action: Create function that wraps pydantic.Field with visibility metadata
   - Pattern: Use `json_schema_extra` for metadata attachment
   - Signature: `visible_to(level: FieldVisibility, **kwargs) -> Any`
   - Implementation:
     ```python
     def visible_to(level: FieldVisibility, **kwargs: Any) -> Any:
         """Pydantic Field helper that attaches visibility metadata.

         Args:
             level: The visibility level for this field
             **kwargs: Additional Field parameters (default, description, etc.)

         Returns:
             Pydantic Field with visibility metadata

         Example:
             ```python
             from pydantic import BaseModel
             from pattern_stack.atoms.api import visible_to, FieldVisibility

             class UserResponse(BaseModel):
                 id: UUID = visible_to(FieldVisibility.PUBLIC)
                 email: str = visible_to(FieldVisibility.OWNER, description="User email")
                 password_hash: str = visible_to(FieldVisibility.INTERNAL)
             ```
         """
         from pydantic import Field

         # Merge visibility into json_schema_extra
         existing_extra = kwargs.pop("json_schema_extra", {})
         if not isinstance(existing_extra, dict):
             existing_extra = {}

         existing_extra["visibility"] = level.value

         return Field(json_schema_extra=existing_extra, **kwargs)
     ```

2. **Implement convenience helper functions**
   - File: `pattern_stack/atoms/api/permissions.py`
   - Action: Create public_field(), agent_field(), owner_field(), admin_field(), internal_field()
   - Pattern: Simple wrappers that call visible_to() with specific levels
   - Implementation:
     ```python
     def public_field(**kwargs: Any) -> Any:
         """Shorthand for public visibility field."""
         return visible_to(FieldVisibility.PUBLIC, **kwargs)

     def agent_field(**kwargs: Any) -> Any:
         """Shorthand for AI agent visibility field.

         Use for fields that AI agents need for context but shouldn't
         be visible to all users:
         - Deal context (value, stage, close_date)
         - Contact info (for AI email generation)
         - Conversation history (for AI suggestions)
         - Activity timeline (for next action suggestions)
         """
         return visible_to(FieldVisibility.AGENT, **kwargs)

     def owner_field(**kwargs: Any) -> Any:
         """Shorthand for owner visibility field."""
         return visible_to(FieldVisibility.OWNER, **kwargs)

     def admin_field(**kwargs: Any) -> Any:
         """Shorthand for admin visibility field."""
         return visible_to(FieldVisibility.ADMIN, **kwargs)

     def internal_field(**kwargs: Any) -> Any:
         """Shorthand for internal visibility field."""
         return visible_to(FieldVisibility.INTERNAL, **kwargs)
     ```

### Phase 3: Integration (Module Exports)

**Why**: Make the abstraction accessible through the public API

**Tasks**:
1. **Update atoms/api/__init__.py**
   - File: `pattern_stack/atoms/api/__init__.py`
   - Action: Add imports and exports for new permissions module
   - Pattern: Follow existing import structure in __init__.py
   - Changes:
     - Add import statement for permissions module
     - Add FieldVisibility, visible_to, and helpers to __all__
   - Lines affected: ~10 lines added
   - Complexity: Low

### Phase 4: Testing (Comprehensive Test Suite)

**Why**: Ensure correctness, type safety, and maintain 90%+ coverage

**Tasks**:
1. **Create test_permissions.py**
   - File: `pattern_stack/__tests__/atoms/api/test_permissions.py`
   - Action: Create comprehensive test suite
   - Pattern: Follow test_responses.py structure with class-based test organization
   - Structure:
     - `TestFieldVisibilityEnum` - Test enum values and string coercion
     - `TestVisibleToFunction` - Test visible_to() metadata attachment
     - `TestConvenienceHelpers` - Test public_field(), owner_field(), etc.
     - `TestPydanticIntegration` - Test with actual Pydantic models
     - `TestEdgeCases` - Test error conditions and edge cases

2. **Implement enum tests**
   - Test all four enum values exist
   - Test string values are correct (lowercase)
   - Test enum is JSON serializable
   - Test enum comparison and equality

3. **Implement visible_to() tests**
   - Test visibility metadata is attached correctly
   - Test kwargs are passed through to Field
   - Test merging with existing json_schema_extra
   - Test with various Field parameters (default, description, etc.)

4. **Implement convenience helper tests**
   - Test each helper creates correct visibility level
   - Test kwargs pass-through works correctly
   - Test helpers produce same result as visible_to()

5. **Implement Pydantic integration tests**
   - Test with actual BaseModel schemas
   - Test Field.model_json_schema() includes visibility
   - Test multiple fields with different visibility levels
   - Test visibility metadata is accessible programmatically

## Detailed Task Breakdown

### Task 1: Create permissions.py Module

**File**: `pattern_stack/atoms/api/permissions.py`

**Action**: Create new module with imports and docstring

**Implementation Guidance**:
```python
"""Permission and visibility utilities for API responses.

This module provides declarative visibility metadata for Pydantic schema fields,
enabling permission-based filtering in API facades.

Key Components:
- FieldVisibility enum: Standard visibility levels (PUBLIC/AGENT/OWNER/ADMIN/INTERNAL)
- visible_to(): Attach visibility metadata to Pydantic fields
- Convenience helpers: public_field(), agent_field(), owner_field(), admin_field(), internal_field()

Example:
    ```python
    from pydantic import BaseModel
    from pattern_stack.atoms.api.permissions import public_field, agent_field, owner_field, internal_field

    class UserResponse(BaseModel):
        id: UUID = public_field(description="Unique identifier")
        name: str = agent_field(description="For AI context")
        email: str = owner_field(description="User email address")
        password_hash: str = internal_field(description="Hashed password")
    ```
"""

from enum import Enum
from typing import Any

from pydantic import Field


class FieldVisibility(str, Enum):
    # ... implementation
```

**Reference**: `pattern_stack/atoms/api/responses.py` for module structure

**Tests**:
- Test module imports correctly
- Test all exports are available

### Task 2: Implement FieldVisibility Enum

**File**: `pattern_stack/atoms/api/permissions.py`

**Action**: Define enum with five visibility levels

**Implementation Guidance**:
```python
class FieldVisibility(str, Enum):
    """Field visibility levels for response filtering.

    This enum defines standard visibility levels used to control which fields
    are exposed in API responses based on user context and permissions.

    Visibility Hierarchy (for schema inheritance):
    - PUBLIC (lowest) → Basic info for any authenticated user
    - AGENT → AI agent context (between public and owner)
    - OWNER → Human resource owner's private data
    - ADMIN → Administrative access
    - INTERNAL (never exposed) → System-only fields

    Attributes:
        PUBLIC: Visible to all authenticated users
            - Use for: Basic identifying information, public metadata
            - Examples: id, name, created_at, status

        AGENT: Visible to AI agents (more than public, less than owner)
            - Use for: Business context needed for AI suggestions
            - Examples: Deal value, stage, contact info, activity timeline
            - AI agents can read but cannot modify
            - Excludes: Owner's private notes and personal strategy

        OWNER: Visible only to the resource owner
            - Use for: Private data specific to the owner
            - Examples: Private notes, personal reminders, ownership flags
            - Includes everything AGENT sees plus owner-specific fields

        ADMIN: Visible only to administrators
            - Use for: Administrative and audit information
            - Examples: Audit trails, system flags, created_by data
            - Includes everything OWNER sees plus admin fields

        INTERNAL: Never exposed via API (internal use only)
            - Use for: System-only data that should never be serialized
            - Examples: Deleted_at, internal_flags, encryption keys
            - Not visible even to admins via API

    Note:
        Inherits from str for JSON serialization compatibility.

    Example:
        ```python
        from pydantic import BaseModel
        from pattern_stack.atoms.api import agent_field, owner_field

        class AccountResponse(BaseModel):
            id: UUID = public_field()  # Everyone
            value: Decimal = agent_field()  # AI context
            private_notes: str = owner_field()  # Owner only
        ```
    """

    PUBLIC = "public"
    AGENT = "agent"
    OWNER = "owner"
    ADMIN = "admin"
    INTERNAL = "internal"
```

**Reference**: `pattern_stack/atoms/shared/events/types.py` - EventCategory enum

**Tests**:
- Test all five enum values exist (PUBLIC, AGENT, OWNER, ADMIN, INTERNAL)
- Test string values match expected (lowercase)
- Test enum is JSON serializable
- Test enum comparison works
- Test AGENT is positioned between PUBLIC and OWNER in hierarchy

### Task 3: Implement visible_to() Function

**File**: `pattern_stack/atoms/api/permissions.py`

**Action**: Create primary helper function with visibility metadata

**Implementation Guidance**:
See Phase 2, Task 1 above for complete implementation

**Reference**: `pattern_stack/atoms/api/responses.py` - Field usage patterns

**Tests**:
- Test visibility is attached to json_schema_extra
- Test kwargs pass through correctly
- Test merging with existing json_schema_extra
- Test with various Field parameters

### Task 4: Implement Convenience Helpers

**File**: `pattern_stack/atoms/api/permissions.py`

**Action**: Create public_field(), owner_field(), admin_field(), internal_field()

**Implementation Guidance**:
See Phase 2, Task 2 above for complete implementation

**Reference**: Pattern of wrapper functions in API utilities

**Tests**:
- Test each helper creates correct visibility
- Test kwargs work correctly
- Test equivalence to visible_to() with explicit level

### Task 5: Update atoms/api/__init__.py

**File**: `pattern_stack/atoms/api/__init__.py`

**Action**: Add exports for permissions module

**Implementation Guidance**:
```python
# Add to imports section
from pattern_stack.atoms.api.permissions import (
    FieldVisibility,
    admin_field,
    internal_field,
    owner_field,
    public_field,
    visible_to,
)

# Add to __all__ list
__all__ = [
    # ... existing exports ...
    "FieldVisibility",
    "admin_field",
    "internal_field",
    "owner_field",
    "public_field",
    "visible_to",
]
```

**Reference**: Existing import structure in `__init__.py`

**Tests**:
- Test imports work from pattern_stack.atoms.api
- Test __all__ includes new exports

### Task 6: Create Comprehensive Test Suite

**File**: `pattern_stack/__tests__/atoms/api/test_permissions.py`

**Action**: Implement all test classes and test cases

**Implementation Guidance**:
```python
"""Tests for API permissions and visibility utilities."""

from typing import Any
from uuid import UUID

import pytest
from pydantic import BaseModel

from pattern_stack.atoms.api.permissions import (
    FieldVisibility,
    admin_field,
    internal_field,
    owner_field,
    public_field,
    visible_to,
)


@pytest.mark.unit
class TestFieldVisibilityEnum:
    """Test FieldVisibility enum."""

    def test_enum_values_exist(self) -> None:
        """Test all visibility levels exist."""
        assert FieldVisibility.PUBLIC
        assert FieldVisibility.OWNER
        assert FieldVisibility.ADMIN
        assert FieldVisibility.INTERNAL

    def test_enum_string_values(self) -> None:
        """Test enum string values are lowercase."""
        assert FieldVisibility.PUBLIC.value == "public"
        assert FieldVisibility.OWNER.value == "owner"
        assert FieldVisibility.ADMIN.value == "admin"
        assert FieldVisibility.INTERNAL.value == "internal"

    def test_enum_json_serializable(self) -> None:
        """Test enum is JSON serializable."""
        import json

        # str, Enum pattern ensures JSON serializability
        assert json.dumps(FieldVisibility.PUBLIC.value) == '"public"'

    def test_enum_equality(self) -> None:
        """Test enum comparison and equality."""
        assert FieldVisibility.PUBLIC == FieldVisibility.PUBLIC
        assert FieldVisibility.PUBLIC != FieldVisibility.OWNER


@pytest.mark.unit
class TestVisibleToFunction:
    """Test visible_to() helper function."""

    def test_visible_to_basic(self) -> None:
        """Test basic visibility attachment."""
        field = visible_to(FieldVisibility.PUBLIC)

        # Check metadata was attached
        assert hasattr(field, "json_schema_extra")
        assert field.json_schema_extra["visibility"] == "public"

    def test_visible_to_with_kwargs(self) -> None:
        """Test visible_to() with additional Field parameters."""
        field = visible_to(
            FieldVisibility.OWNER,
            default="test",
            description="Test field",
        )

        assert field.json_schema_extra["visibility"] == "owner"
        assert field.default == "test"
        assert field.description == "Test field"

    def test_visible_to_merges_json_schema_extra(self) -> None:
        """Test visibility merges with existing json_schema_extra."""
        field = visible_to(
            FieldVisibility.ADMIN,
            json_schema_extra={"custom": "value"},
        )

        assert field.json_schema_extra["visibility"] == "admin"
        assert field.json_schema_extra["custom"] == "value"

    def test_visible_to_all_visibility_levels(self) -> None:
        """Test visible_to() works with all visibility levels."""
        public = visible_to(FieldVisibility.PUBLIC)
        owner = visible_to(FieldVisibility.OWNER)
        admin = visible_to(FieldVisibility.ADMIN)
        internal = visible_to(FieldVisibility.INTERNAL)

        assert public.json_schema_extra["visibility"] == "public"
        assert owner.json_schema_extra["visibility"] == "owner"
        assert admin.json_schema_extra["visibility"] == "admin"
        assert internal.json_schema_extra["visibility"] == "internal"


@pytest.mark.unit
class TestConvenienceHelpers:
    """Test convenience helper functions."""

    def test_public_field(self) -> None:
        """Test public_field() helper."""
        field = public_field(description="Public field")

        assert field.json_schema_extra["visibility"] == "public"
        assert field.description == "Public field"

    def test_owner_field(self) -> None:
        """Test owner_field() helper."""
        field = owner_field(description="Owner field")

        assert field.json_schema_extra["visibility"] == "owner"
        assert field.description == "Owner field"

    def test_admin_field(self) -> None:
        """Test admin_field() helper."""
        field = admin_field(description="Admin field")

        assert field.json_schema_extra["visibility"] == "admin"
        assert field.description == "Admin field"

    def test_internal_field(self) -> None:
        """Test internal_field() helper."""
        field = internal_field(description="Internal field")

        assert field.json_schema_extra["visibility"] == "internal"
        assert field.description == "Internal field"

    def test_helpers_equivalent_to_visible_to(self) -> None:
        """Test helpers produce same result as visible_to()."""
        assert (
            public_field().json_schema_extra["visibility"]
            == visible_to(FieldVisibility.PUBLIC).json_schema_extra["visibility"]
        )
        assert (
            owner_field().json_schema_extra["visibility"]
            == visible_to(FieldVisibility.OWNER).json_schema_extra["visibility"]
        )


@pytest.mark.unit
class TestPydanticIntegration:
    """Test integration with Pydantic models."""

    def test_visibility_in_pydantic_model(self) -> None:
        """Test visibility metadata works in Pydantic models."""

        class TestModel(BaseModel):
            public_id: str = public_field(description="Public identifier")
            owner_email: str = owner_field(description="Owner email")
            admin_role: str = admin_field(description="Admin role")
            internal_hash: str = internal_field(description="Internal hash")

        # Create instance
        instance = TestModel(
            public_id="123",
            owner_email="test@example.com",
            admin_role="superadmin",
            internal_hash="abc123",
        )

        # Check fields work correctly
        assert instance.public_id == "123"
        assert instance.owner_email == "test@example.com"

    def test_visibility_in_model_schema(self) -> None:
        """Test visibility appears in model JSON schema."""

        class TestModel(BaseModel):
            public_field_name: str = public_field()
            owner_field_name: str = owner_field()

        schema = TestModel.model_json_schema()

        # Check schema includes visibility metadata
        assert "public_field_name" in schema["properties"]
        assert "owner_field_name" in schema["properties"]

        # Note: json_schema_extra appears in Field metadata,
        # accessible through model_fields
        public_meta = TestModel.model_fields["public_field_name"].json_schema_extra
        owner_meta = TestModel.model_fields["owner_field_name"].json_schema_extra

        assert public_meta["visibility"] == "public"
        assert owner_meta["visibility"] == "owner"

    def test_visibility_metadata_programmatic_access(self) -> None:
        """Test visibility metadata is programmatically accessible."""

        class UserResponse(BaseModel):
            id: str = public_field()
            email: str = owner_field()
            password_hash: str = internal_field()

        # Access field metadata
        fields_meta = {
            name: field.json_schema_extra.get("visibility")
            for name, field in UserResponse.model_fields.items()
        }

        assert fields_meta["id"] == "public"
        assert fields_meta["email"] == "owner"
        assert fields_meta["password_hash"] == "internal"


@pytest.mark.unit
class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_visible_to_with_empty_kwargs(self) -> None:
        """Test visible_to() with no additional parameters."""
        field = visible_to(FieldVisibility.PUBLIC)

        assert field.json_schema_extra["visibility"] == "public"
        assert field.default is None or hasattr(field, "default")

    def test_helper_with_all_field_parameters(self) -> None:
        """Test helper with comprehensive Field parameters."""
        field = public_field(
            default="test",
            description="Test description",
            title="Test Title",
            ge=0,
            le=100,
        )

        assert field.json_schema_extra["visibility"] == "public"
        assert field.default == "test"
        assert field.description == "Test description"

    def test_visibility_override_in_json_schema_extra(self) -> None:
        """Test behavior when visibility is manually set in json_schema_extra."""
        # This tests that our function doesn't double-wrap
        field = visible_to(
            FieldVisibility.PUBLIC,
            json_schema_extra={"visibility": "should_be_overridden"},
        )

        # Our visibility should take precedence
        assert field.json_schema_extra["visibility"] == "public"
```

**Reference**: `pattern_stack/__tests__/atoms/api/test_responses.py` for test structure

**Tests**: Self-contained, tests the tests!

## File Changes

### Files to Create

#### `pattern_stack/atoms/api/permissions.py`
**Why**: New core module for visibility abstraction

**Structure**:
- Module docstring (comprehensive, with examples)
- Imports (enum, typing, pydantic)
- FieldVisibility enum class (~25 lines)
- visible_to() function (~30 lines with docstring)
- Convenience helpers (~40 lines, 4 functions with docstrings)

**Total lines**: ~120 lines

**Complexity**: Low (pure utility functions, no business logic)

#### `pattern_stack/__tests__/atoms/api/test_permissions.py`
**Why**: Comprehensive test coverage for new module

**Structure**:
- 5 test classes (Enum, VisibleTo, Helpers, Integration, EdgeCases)
- ~20 test methods total
- Complete coverage of all code paths

**Total lines**: ~250 lines

**Complexity**: Low (straightforward unit tests)

### Files to Modify

#### `pattern_stack/atoms/api/__init__.py`
**Why**: Export new permissions module through public API

**Changes**:
- Add import statement for permissions module (~7 lines)
- Add 6 exports to __all__ list

**Lines affected**: ~10 lines added

**Complexity**: Low (simple additions to existing structure)

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/api/test_permissions.py`

**Test Coverage Goals**: 95%+ (exceeds framework 80% minimum)

**Test Cases**:

1. **TestFieldVisibilityEnum**
   - ✅ All enum values exist
   - ✅ String values are correct (lowercase)
   - ✅ Enum is JSON serializable (str, Enum pattern)
   - ✅ Equality and comparison work correctly

2. **TestVisibleToFunction**
   - ✅ Basic visibility attachment works
   - ✅ Additional kwargs pass through to Field
   - ✅ Merges with existing json_schema_extra
   - ✅ Works with all visibility levels

3. **TestConvenienceHelpers**
   - ✅ Each helper (public, owner, admin, internal) works
   - ✅ Kwargs pass-through is correct
   - ✅ Helpers equivalent to visible_to() with explicit level

4. **TestPydanticIntegration**
   - ✅ Fields work in actual Pydantic models
   - ✅ Visibility appears in model JSON schema
   - ✅ Metadata is programmatically accessible
   - ✅ Multiple fields with different visibility levels

5. **TestEdgeCases**
   - ✅ Empty kwargs handling
   - ✅ Complex Field parameters
   - ✅ json_schema_extra override behavior

### Edge Cases

1. **Empty json_schema_extra**: Test merging works when target dict is empty
2. **Non-dict json_schema_extra**: Test handling when existing value isn't dict
3. **All Field parameters**: Test compatibility with all pydantic Field params
4. **Model inheritance**: Test visibility metadata persists through inheritance

## Dependencies

### Existing Dependencies Used
- `enum.Enum`: Python standard library (already used throughout codebase)
- `typing.Any`: Python standard library (already used in atoms/api/)
- `pydantic.Field`: Already a core dependency (pydantic>=2.0.0 in pyproject.toml)
- `pydantic.BaseModel`: For test integration tests

### New Dependencies Needed
None - all required dependencies already exist in the project.

## Validation Commands

Execute these commands to validate implementation:

```bash
# 1. Run unit tests for permissions module
pytest pattern_stack/__tests__/atoms/api/test_permissions.py -v

# 2. Check test coverage (should be 95%+)
pytest pattern_stack/__tests__/atoms/api/test_permissions.py --cov=pattern_stack/atoms/api/permissions --cov-report=term-missing

# 3. Run type checking (must pass --strict)
mypy pattern_stack/atoms/api/permissions.py --strict

# 4. Run linting
ruff check pattern_stack/atoms/api/permissions.py

# 5. Run all atoms/api tests to ensure no regressions
pytest pattern_stack/__tests__/atoms/api/ -v

# 6. Run complete CI pipeline
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **json_schema_extra merging**: Must handle case where existing json_schema_extra is not a dict (could be None or callable in some Pydantic versions)

2. **String enum pattern**: Must use `str, Enum` (not just `Enum`) for JSON serialization compatibility. This is critical for API responses.

3. **Type hints for Any**: The return type of visible_to() and helpers should be `Any` to avoid conflicts with Pydantic's Field type system

4. **Import location**: Import `Field` inside functions (not module-level) to avoid potential circular import issues if this module is imported early

5. **Metadata key naming**: Use "visibility" (not "field_visibility" or "level") for consistency with potential future metadata keys

### Performance Considerations

- All functions are lightweight wrappers with minimal overhead
- No database queries or I/O operations
- Enum comparison is O(1)
- json_schema_extra dict operations are O(1) for typical use

### Security Considerations

- This is metadata-only; actual permission enforcement happens elsewhere
- Enum values are safe strings (no injection risk)
- No user input is processed by these functions
- Visibility metadata is declarative only (doesn't execute code)

### Future Enhancements

Potential improvements for later (NOT in this spec):
1. Custom visibility levels beyond the standard four
2. Visibility predicates (functions that determine visibility dynamically)
3. Field-level permission decorators for additional metadata
4. Integration with dependency injection for context-aware filtering
5. Visibility inheritance/override patterns for schema composition

## References

### Code References
- `pattern_stack/atoms/shared/events/types.py:14` - EventCategory enum (str, Enum pattern)
- `pattern_stack/atoms/security/audit.py:17` - AuditEventType enum (docstring style)
- `pattern_stack/atoms/api/responses.py:9` - Pydantic Field usage
- `pattern_stack/atoms/api/pagination.py:7` - Field with metadata
- `pattern_stack/__tests__/atoms/api/test_responses.py` - Test organization pattern

### Documentation
- `CLAUDE.md` - Atomic Architecture principles, atoms layer constraints
- `README.md` - Framework overview, testing requirements
- `docs/FIELD_ABSTRACTION.md` - Field abstraction patterns (for reference)

### Issue Context
- **Parent Epic**: BE-128 - Enhanced API Facade Pattern with Permission Filtering
- **Related Issues**: Future issues will build permission filtering on this foundation

## Estimated Effort

**Size**: Small

**Time**: 2-3 hours

**Breakdown**:
- Implementation: 1 hour (simple, well-defined utilities)
- Testing: 1 hour (comprehensive test coverage)
- Documentation: 30 minutes (docstrings and examples)
- Validation: 30 minutes (CI checks, type checking)

**Complexity**: Low
- No external integrations
- No database operations
- Pure utility functions
- Well-established patterns to follow

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Next Steps**:
1. Review spec for completeness
2. Run `/implement BE-129` to execute TDD implementation
3. Implementation will follow test-first approach:
   - Write tests first (test_permissions.py)
   - Implement to pass tests (permissions.py)
   - Update exports (__init__.py)
   - Run full CI validation

**Success Metrics**:
- ✅ All tests pass (95%+ coverage)
- ✅ Type checking passes (mypy --strict)
- ✅ Linting passes (ruff)
- ✅ Architecture validation passes
- ✅ No regressions in existing tests
- ✅ Comprehensive docstrings with examples
