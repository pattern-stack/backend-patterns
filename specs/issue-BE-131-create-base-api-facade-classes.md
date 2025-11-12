# Feature: Create Base API Facade Classes

## Metadata
- **Issue**: `BE-131`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-10
- **Session**: `2025-11-10_generate-spec_be-131_e2b43a`
- **Parent**: BE-128: Epic: Enhanced API Facade Pattern with Permission Filtering

## Issue Context

### Problem Statement
The Pattern Stack framework needs base classes for API facades that provide permission-aware interfaces to domain entities. Currently, the molecules/apis/ layer is empty, and there's no standardized way for users to build API facades that automatically filter response fields based on viewer permissions.

Without this foundation:
- Users must manually implement permission checks in every API endpoint
- Field-level access control is inconsistent across entities
- Schema selection logic is duplicated across the codebase
- Permission filtering is error-prone and hard to maintain

### Solution Approach
Implement two abstract base classes in `pattern_stack/molecules/apis/base.py`:

1. **EntityAPIBase**: Minimal abstract base defining the API facade contract
2. **SchemaBasedAPIBase**: Generic implementation with automatic field filtering using Pydantic schemas

The schema-based approach uses multiple Pydantic schemas (public, owner, admin) and automatically selects the appropriate one based on viewer permissions, enabling declarative field-level access control.

### Success Criteria
- ✅ EntityAPIBase and SchemaBasedAPIBase classes implemented with full type safety
- ✅ Generic typing with 4 type parameters (TModel, TPublic, TOwner, TAdmin)
- ✅ Permission-based schema selection (get_response_schema method)
- ✅ Serialization methods with automatic field filtering
- ✅ Abstract _is_owner method enforces implementation in subclasses
- ✅ Default _is_admin implementation (checks is_superuser)
- ✅ Exported from molecules/apis/__init__.py
- ✅ Comprehensive unit tests with mock entities (80%+ coverage)
- ✅ Type checking passes with mypy --strict
- ✅ Extensive docstrings with usage examples

## Codebase Analysis

### Relevant Patterns

**Abstract Base Classes**: The codebase uses ABC pattern extensively for extensible components (see BasePattern). We'll follow the same approach:
- Mark classes as abstract with ABC inheritance
- Use @abstractmethod for methods that must be implemented
- Provide default implementations where reasonable

**Generic Typing**: The framework heavily uses generic types for reusable components. SchemaBasedAPIBase needs 4 type parameters bound to specific types:
- TModel: The domain model (e.g., User, Product)
- TPublic, TOwner, TAdmin: Pydantic schemas bound to BaseModel

**Pydantic v2 Conventions**: All schemas use Pydantic v2 with:
- `from_attributes = True` (replaces old orm_mode)
- Field() for field descriptions and validation
- BaseModel as the base class

### Similar Implementations

**BasePattern** (pattern_stack/atoms/patterns/base.py):
- Abstract base with clear documentation
- Uses __abstract__ = True for SQLAlchemy
- Comprehensive docstrings with examples
- Type hints throughout
- Configuration via inner Pattern class

**Pydantic Schemas** (examples/finance_tracker/features/accounts/schemas/output.py):
- Shows the Pydantic v2 schema pattern we'll use for testing
- Demonstrates from_attributes = True configuration
- Clear field descriptions with Field()

### Architectural Constraints

1. **Molecules Layer**: Can ONLY import from atoms layer, never from features or organisms
2. **Generic and Reusable**: No domain-specific logic, must work for any entity
3. **Type Safety**: Must pass mypy --strict with complete type annotations
4. **Module Structure**: Must export from __init__.py for clean imports
5. **Documentation**: Comprehensive docstrings with usage examples required
6. **Testing**: 80% coverage requirement with unit tests

## Implementation Plan

### Phase 1: Directory Structure Setup
**Why**: The molecules/apis/ directory is empty (only __pycache__). We need to create the full module structure before implementing the classes.

**Tasks**:
1. Create `pattern_stack/molecules/apis/__init__.py`
   - File: `pattern_stack/molecules/apis/__init__.py`
   - Action: Create module initialization file
   - Pattern: Similar to `pattern_stack/atoms/patterns/__init__.py`

2. Verify `pattern_stack/molecules/__init__.py` exists
   - File: `pattern_stack/molecules/__init__.py`
   - Action: Create if missing, ensure it's a proper Python package

### Phase 2: Core Implementation
**Why**: Implement the base classes with full type safety and proper abstractions.

**Tasks**:
1. Create EntityAPIBase abstract base class
   - File: `pattern_stack/molecules/apis/base.py`
   - Action: Define minimal abstract base for API facades
   - Pattern: Similar to BasePattern's abstract structure
   - Implementation: Abstract base with docstrings only

2. Create SchemaBasedAPIBase with generic typing
   - File: `pattern_stack/molecules/apis/base.py`
   - Action: Implement generic class with 4 type parameters
   - Pattern: Generic[TModel, TPublic, TOwner, TAdmin]
   - Implementation: Complete implementation with all methods

3. Implement get_response_schema method
   - File: `pattern_stack/molecules/apis/base.py`
   - Action: Schema selection logic based on permissions
   - Implementation: Check admin first, then owner, fallback to public

4. Implement serialization methods
   - File: `pattern_stack/molecules/apis/base.py`
   - Action: Add serialize_with_permissions and serialize_list_with_permissions
   - Implementation: Use selected schema to serialize data

5. Implement permission check methods
   - File: `pattern_stack/molecules/apis/base.py`
   - Action: Add _is_admin (default impl) and _is_owner (abstract)
   - Implementation: _is_admin checks is_superuser, _is_owner must be implemented

### Phase 3: Module Exports
**Why**: Ensure clean imports and proper module structure.

**Tasks**:
1. Export classes from apis/__init__.py
   - File: `pattern_stack/molecules/apis/__init__.py`
   - Action: Add imports and __all__ export
   - Pattern: Follow atoms/patterns/__init__.py structure

2. Update molecules/__init__.py if needed
   - File: `pattern_stack/molecules/__init__.py`
   - Action: Ensure apis module is accessible
   - Pattern: Simple package marker or re-export

### Phase 4: Testing
**Why**: Ensure correctness, type safety, and achieve 80%+ coverage.

**Tasks**:
1. Create test module structure
   - Files: `pattern_stack/__tests__/molecules/__init__.py`,
            `pattern_stack/__tests__/molecules/apis/__init__.py`
   - Action: Create test package structure
   - Pattern: Mirror production structure

2. Create test file with mock entities
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py`
   - Action: Implement comprehensive unit tests
   - Pattern: Follow test_base_pattern.py structure

3. Test EntityAPIBase abstract behavior
   - Tests: Verify ABC enforcement, cannot instantiate directly
   - Coverage: Abstract base class validation

4. Test SchemaBasedAPIBase generic typing
   - Tests: Verify type parameters, schema class variables
   - Coverage: Generic type handling

5. Test schema selection logic
   - Tests: Admin returns admin schema, owner returns owner schema, public is fallback
   - Coverage: get_response_schema method with all permission levels

6. Test serialization methods
   - Tests: Single object and list serialization with different permissions
   - Coverage: serialize_with_permissions and serialize_list_with_permissions

7. Test permission check methods
   - Tests: _is_admin default behavior, _is_owner abstract enforcement
   - Coverage: Permission check logic

8. Test type checking with mypy
   - Action: Run mypy --strict on implementation and tests
   - Coverage: Type safety verification

## Detailed Task Breakdown

### Task 1: Create APIs Module Structure

**Files**:
- `pattern_stack/molecules/apis/__init__.py`
- `pattern_stack/molecules/__init__.py` (verify/create)

**Action**: Set up Python package structure for APIs module

**Implementation Guidance**:
```python
# pattern_stack/molecules/apis/__init__.py
"""API facade base classes for permission-aware entity interfaces.

This module provides base classes for building API facades that handle
authorization and response shaping based on viewer permissions.
"""

from pattern_stack.molecules.apis.base import EntityAPIBase, SchemaBasedAPIBase

__all__ = [
    "EntityAPIBase",
    "SchemaBasedAPIBase",
]
```

**Reference**: pattern_stack/atoms/patterns/__init__.py (lines 1-53)

**Tests**: Verify imports work correctly

### Task 2: Implement EntityAPIBase

**File**: `pattern_stack/molecules/apis/base.py`

**Action**: Create abstract base class for API facades

**Implementation Guidance**:
```python
"""Base classes for API facades with permission-based field filtering."""

from abc import ABC, abstractmethod
from typing import Any, Generic, Type, TypeVar

from pydantic import BaseModel

# Type variables for generic schema-based API
TModel = TypeVar("TModel")
TPublic = TypeVar("TPublic", bound=BaseModel)
TOwner = TypeVar("TOwner", bound=BaseModel)
TAdmin = TypeVar("TAdmin", bound=BaseModel)


class EntityAPIBase(ABC):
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

    pass  # Minimal abstract base - subclasses provide implementation
```

**Reference**: BasePattern abstract base (pattern_stack/atoms/patterns/base.py:52-100)

**Tests**:
- Verify it's an abstract base class
- Cannot be instantiated directly
- Can be subclassed

### Task 3: Implement SchemaBasedAPIBase

**File**: `pattern_stack/molecules/apis/base.py`

**Action**: Create generic class with schema-based permission filtering

**Implementation Guidance**:
```python
class SchemaBasedAPIBase(
    Generic[TModel, TPublic, TOwner, TAdmin],
    EntityAPIBase
):
    """Enhanced API base with schema-based field filtering.

    Automatically selects appropriate Pydantic schema based on viewer
    permissions, enabling declarative field-level access control. This
    eliminates manual permission checks and ensures consistent response
    shaping across the application.

    Type Parameters:
        TModel: The domain model type (e.g., User, Product, Account)
        TPublic: Pydantic schema for public (unauthenticated) viewers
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

    Note:
        Subclasses must implement _is_owner() to define resource ownership logic.
        The default _is_admin() checks for is_superuser attribute but can be overridden.
    """

    # Schema classes - must be set by subclasses
    public_schema: Type[TPublic]
    owner_schema: Type[TOwner]
    admin_schema: Type[TAdmin]

    def get_response_schema(
        self, viewer: Any, resource: TModel
    ) -> Type[BaseModel]:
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
        if self._is_admin(viewer):
            return self.admin_schema
        if self._is_owner(viewer, resource):
            return self.owner_schema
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

    def serialize_with_permissions(
        self, data: TModel, viewer: Any
    ) -> dict[str, Any]:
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
        return [
            self.serialize_with_permissions(item, viewer)
            for item in items
        ]
```

**Reference**:
- BasePattern for documentation style
- Issue description for method signatures

**Tests**:
- Verify generic type parameters
- Test schema selection logic (all permission levels)
- Test serialization methods (single and list)
- Test abstract method enforcement

### Task 4: Create Test Module Structure

**Files**:
- `pattern_stack/__tests__/molecules/__init__.py`
- `pattern_stack/__tests__/molecules/apis/__init__.py`

**Action**: Create test package structure

**Implementation Guidance**:
```python
# pattern_stack/__tests__/molecules/__init__.py
"""Tests for molecules layer."""

# pattern_stack/__tests__/molecules/apis/__init__.py
"""Tests for API facade base classes."""
```

**Tests**: Verify test module imports work

### Task 5: Implement Comprehensive Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Action**: Create comprehensive unit tests with mock entities

**Implementation Guidance**:
```python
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
        is_superuser: bool = False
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


class MockUserAdmin(BaseModel):
    """Admin schema - all fields."""

    id: UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    is_superuser: bool = Field(..., description="Superuser status")

    class Config:
        from_attributes = True


@pytest.mark.unit
class TestEntityAPIBase:
    """Test EntityAPIBase abstract base class."""

    def test_is_abstract_base(self):
        """EntityAPIBase is an abstract base class."""
        from pattern_stack.molecules.apis import EntityAPIBase
        from abc import ABC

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

    @pytest.fixture
    def mock_user_api(self):
        """Create a mock user API for testing."""
        from pattern_stack.molecules.apis import SchemaBasedAPIBase

        class MockUserAPI(
            SchemaBasedAPIBase[
                MockUser,
                MockUserPublic,
                MockUserOwner,
                MockUserAdmin
            ]
        ):
            public_schema = MockUserPublic
            owner_schema = MockUserOwner
            admin_schema = MockUserAdmin

            def _is_owner(self, viewer: Any, resource: MockUser) -> bool:
                if viewer is None:
                    return False
                return resource.id == viewer.id

        return MockUserAPI()

    @pytest.fixture
    def mock_users(self):
        """Create mock users for testing."""
        user_id = uuid4()
        admin_id = uuid4()

        return {
            "regular": MockUser(
                id=user_id,
                username="alice",
                email="alice@example.com",
                is_superuser=False
            ),
            "admin": MockUser(
                id=admin_id,
                username="admin",
                email="admin@example.com",
                is_superuser=True
            ),
        }

    def test_schema_classes_defined(self, mock_user_api):
        """API has schema classes defined."""
        assert mock_user_api.public_schema == MockUserPublic
        assert mock_user_api.owner_schema == MockUserOwner
        assert mock_user_api.admin_schema == MockUserAdmin

    def test_get_response_schema_admin(self, mock_user_api, mock_users):
        """Admin viewer gets admin schema."""
        schema = mock_user_api.get_response_schema(
            viewer=mock_users["admin"],
            resource=mock_users["regular"]
        )
        assert schema == MockUserAdmin

    def test_get_response_schema_owner(self, mock_user_api, mock_users):
        """Owner viewer gets owner schema."""
        user = mock_users["regular"]
        schema = mock_user_api.get_response_schema(
            viewer=user,
            resource=user
        )
        assert schema == MockUserOwner

    def test_get_response_schema_public(self, mock_user_api, mock_users):
        """Public viewer gets public schema."""
        schema = mock_user_api.get_response_schema(
            viewer=None,
            resource=mock_users["regular"]
        )
        assert schema == MockUserPublic

    def test_get_response_schema_non_owner(self, mock_user_api, mock_users):
        """Non-owner non-admin gets public schema."""
        other_user = MockUser(
            id=uuid4(),
            username="bob",
            email="bob@example.com"
        )
        schema = mock_user_api.get_response_schema(
            viewer=other_user,
            resource=mock_users["regular"]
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
        assert mock_user_api._is_owner(
            mock_users["admin"],
            mock_users["regular"]
        ) is False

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
                MockUserOwner,
                MockUserAdmin
            ]
        ):
            public_schema = MockUserPublic
            owner_schema = MockUserOwner
            admin_schema = MockUserAdmin
            # Missing _is_owner implementation

        api = IncompleteAPI()
        user = MockUser(uuid4(), "test", "test@example.com")

        with pytest.raises(NotImplementedError) as exc_info:
            api._is_owner(user, user)

        assert "must implement _is_owner()" in str(exc_info.value)

    def test_serialize_with_permissions_admin(self, mock_user_api, mock_users):
        """Admin sees all fields when serializing."""
        result = mock_user_api.serialize_with_permissions(
            data=mock_users["regular"],
            viewer=mock_users["admin"]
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
        result = mock_user_api.serialize_with_permissions(
            data=user,
            viewer=user
        )

        assert "id" in result
        assert "username" in result
        assert "email" in result
        assert "is_superuser" not in result  # Owner schema doesn't have this
        assert result["username"] == "alice"
        assert result["email"] == "alice@example.com"

    def test_serialize_with_permissions_public(self, mock_user_api, mock_users):
        """Public viewer sees only public fields."""
        result = mock_user_api.serialize_with_permissions(
            data=mock_users["regular"],
            viewer=None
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
            items=users,
            viewer=mock_users["admin"]
        )

        assert len(results) == 2
        assert all("id" in r for r in results)
        assert all("username" in r for r in results)
        assert all("email" in r for r in results)
        assert all("is_superuser" in r for r in results)

    def test_serialize_list_with_permissions_per_item(
        self, mock_user_api, mock_users
    ):
        """List serialization respects per-item permissions."""
        user1 = mock_users["regular"]
        user2 = MockUser(uuid4(), "bob", "bob@example.com")
        users = [user1, user2]

        # user1 viewing the list should see their own email but not user2's
        results = mock_user_api.serialize_list_with_permissions(
            items=users,
            viewer=user1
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
            items=[],
            viewer=mock_users["admin"]
        )
        assert results == []
```

**Reference**: pattern_stack/__tests__/atoms/patterns/test_base_pattern.py

**Tests Coverage**:
- EntityAPIBase: Abstract base, can be subclassed
- SchemaBasedAPIBase: Generic typing, all methods
- Schema selection: Admin, owner, public, non-owner cases
- Permission checks: _is_admin, _is_owner with various inputs
- Serialization: Single object, list, empty list, per-item permissions
- Abstract enforcement: _is_owner must be implemented

## File Changes

### Files to Create

#### `pattern_stack/molecules/apis/__init__.py`
**Why**: Module initialization and exports

**Structure**:
```python
"""API facade base classes."""

from pattern_stack.molecules.apis.base import EntityAPIBase, SchemaBasedAPIBase

__all__ = [
    "EntityAPIBase",
    "SchemaBasedAPIBase",
]
```

**Lines**: ~10
**Complexity**: Low

#### `pattern_stack/molecules/apis/base.py`
**Why**: Core implementation of base classes

**Structure**:
- Imports (typing, ABC, pydantic)
- Type variables (TModel, TPublic, TOwner, TAdmin)
- EntityAPIBase class (~15 lines with docs)
- SchemaBasedAPIBase class (~150 lines with docs and implementation)

**Lines**: ~180
**Complexity**: Medium

#### `pattern_stack/molecules/__init__.py`
**Why**: Ensure molecules is a proper package

**Structure**:
```python
"""Molecules layer: Domain entities and orchestration."""
```

**Lines**: ~5
**Complexity**: Low

#### `pattern_stack/__tests__/molecules/__init__.py`
**Why**: Test package structure

**Lines**: ~3
**Complexity**: Low

#### `pattern_stack/__tests__/molecules/apis/__init__.py`
**Why**: Test subpackage structure

**Lines**: ~3
**Complexity**: Low

#### `pattern_stack/__tests__/molecules/apis/test_base.py`
**Why**: Comprehensive unit tests

**Structure**:
- Mock models and schemas (~70 lines)
- TestEntityAPIBase class (~20 lines)
- TestSchemaBasedAPIBase class (~200 lines with fixtures and tests)

**Lines**: ~290
**Complexity**: Medium

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py`

**Test Cases**:

1. **EntityAPIBase Tests**
   - Setup: Import EntityAPIBase
   - Action: Check if it's abstract (ABC), can be subclassed
   - Assert: issubclass(EntityAPIBase, ABC), can create subclass instance

2. **Schema Classes Test**
   - Setup: Create MockUserAPI with schema classes
   - Action: Check schema class attributes
   - Assert: public_schema == MockUserPublic, etc.

3. **Admin Schema Selection**
   - Setup: Admin user viewing regular user
   - Action: Call get_response_schema with admin viewer
   - Assert: Returns admin_schema

4. **Owner Schema Selection**
   - Setup: User viewing their own resource
   - Action: Call get_response_schema with owner as viewer
   - Assert: Returns owner_schema

5. **Public Schema Selection**
   - Setup: None viewer or non-owner non-admin
   - Action: Call get_response_schema with None viewer
   - Assert: Returns public_schema

6. **_is_admin Tests**
   - Setup: Users with/without is_superuser attribute
   - Action: Call _is_admin with various viewers
   - Assert: True for superuser, False otherwise

7. **_is_owner Tests**
   - Setup: Same user, different users, None viewer
   - Action: Call _is_owner with various combinations
   - Assert: True when viewer.id == resource.id

8. **_is_owner Abstract Enforcement**
   - Setup: Create API without implementing _is_owner
   - Action: Try to call _is_owner
   - Assert: Raises NotImplementedError with helpful message

9. **Serialize Admin**
   - Setup: Admin viewing user data
   - Action: Call serialize_with_permissions with admin viewer
   - Assert: Result contains all fields (id, username, email, is_superuser)

10. **Serialize Owner**
    - Setup: Owner viewing their own data
    - Action: Call serialize_with_permissions with owner viewer
    - Assert: Result contains owner fields (id, username, email) but not is_superuser

11. **Serialize Public**
    - Setup: None viewer viewing user data
    - Action: Call serialize_with_permissions with None viewer
    - Assert: Result contains only public fields (id, username)

12. **Serialize List**
    - Setup: List of users, admin viewer
    - Action: Call serialize_list_with_permissions
    - Assert: Returns list with all items serialized with admin schema

13. **Serialize List Per-Item Permissions**
    - Setup: List of users, one is owner
    - Action: Call serialize_list_with_permissions with owner viewer
    - Assert: Owner's own data has email, others don't

14. **Serialize Empty List**
    - Setup: Empty list
    - Action: Call serialize_list_with_permissions
    - Assert: Returns empty list

### Integration Tests
Not applicable - these are unit tests with mock objects. No database or external dependencies.

### Edge Cases

1. **None viewer**
   - Scenario: Unauthenticated request (viewer=None)
   - Expected: Always returns public schema
   - Test: test_get_response_schema_public, test_is_admin_with_none_viewer

2. **Viewer without is_superuser attribute**
   - Scenario: Custom user model without is_superuser
   - Expected: _is_admin returns False (uses getattr with default)
   - Test: Covered by default getattr behavior

3. **Empty item list**
   - Scenario: serialize_list_with_permissions with empty list
   - Expected: Returns empty list
   - Test: test_serialize_empty_list

4. **Admin viewing themselves**
   - Scenario: User is both admin and owner
   - Expected: Admin schema takes precedence (checked first)
   - Test: Implicit in admin tests

## Dependencies

### Existing Dependencies Used
- `typing` (stdlib): TypeVar, Generic, Type, Any for generic typing
- `abc` (stdlib): ABC, abstractmethod for abstract base classes
- `pydantic` (already in project): BaseModel for schemas

### New Dependencies Needed
None - all dependencies already in pyproject.toml

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run unit tests for API base classes
pytest pattern_stack/__tests__/molecules/apis/test_base.py -v -m unit

# Run all tests with coverage
make test

# Run type checking with mypy --strict
mypy pattern_stack/molecules/apis/base.py --strict

# Run linting
ruff check pattern_stack/molecules/

# Run all quality checks
make ci
```

All commands must pass with zero errors and achieve 80%+ coverage.

## Implementation Notes

### Important Gotchas

1. **Pydantic v2 Changes**: Use `from_attributes = True` instead of deprecated `orm_mode = True`
2. **Generic Type Bounds**: TPublic, TOwner, TAdmin must be bound to BaseModel for proper type checking
3. **Abstract Method Enforcement**: _is_owner must be abstract to force implementation in subclasses
4. **Schema Selection Order**: Admin check comes first, then owner, then public fallback
5. **None Viewer Handling**: All permission methods must handle viewer=None gracefully
6. **Per-Item Permissions**: List serialization must check permissions for each item individually

### Performance Considerations

- Schema selection (get_response_schema) is called once per item
- For large lists, consider caching schema selection if viewer doesn't change
- Pydantic model_validate and model_dump are already optimized
- No database queries in base classes - pure in-memory operations

### Security Considerations

- Default _is_admin checks is_superuser attribute - document this assumption
- _is_owner MUST be implemented by subclasses - enforced by @abstractmethod
- Schema selection order ensures most restrictive permissions win
- Public schema is always the fallback for unauthorized viewers

### Future Enhancements

- Add method-level permission decorators
- Support for custom permission strategies beyond owner/admin
- Caching layer for schema selection on large lists
- Async versions of serialization methods
- Field-level permission callbacks
- Audit logging for schema selection decisions

## References

### Code References
- `pattern_stack/atoms/patterns/base.py:52-100` - Abstract base class pattern
- `pattern_stack/atoms/patterns/base.py:163-192` - __init__ with configuration
- `pattern_stack/atoms/patterns/__init__.py:1-53` - Module export pattern
- `examples/finance_tracker/features/accounts/schemas/output.py:16-80` - Pydantic v2 schema pattern
- `pattern_stack/__tests__/atoms/patterns/test_base_pattern.py:24-150` - Test structure and patterns

### Documentation
- CLAUDE.md - Architecture principles and import rules
- README.md - Atomic Architecture overview
- Issue BE-131 - Original requirements and implementation guidance

## Estimated Effort
Medium (4-6 hours)

Breakdown:
- Implementation: 2-3 hours (straightforward with clear requirements)
- Testing: 2-3 hours (comprehensive test coverage needed)
- Documentation: Included in implementation (extensive docstrings)
- Type checking: 30 minutes (fixing any mypy strict issues)

## Ready for Implementation
This spec is complete and ready for implementation workflow.

Key strengths:
- ✅ Clear file-by-file implementation guidance
- ✅ Complete code examples with proper typing
- ✅ Comprehensive test coverage plan
- ✅ All edge cases identified and handled
- ✅ Security and performance considerations documented
- ✅ Validation commands provided
- ✅ References to similar code in codebase
