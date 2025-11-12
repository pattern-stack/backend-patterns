# Feature: Comprehensive Test Suite

## Metadata
- **Issue**: `BE-134`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-10T04:25:00Z
- **Session**: `2025-11-10_generate-spec_be-134_550459`

## Issue Context

### Problem Statement
The API Facade Pattern implementation (Epic BE-128) requires comprehensive test coverage to validate all components and their integration. Currently, there are no tests for:
- Field visibility/permissions system (atoms/api/permissions.py)
- Enhanced pagination helpers (atoms/api/pagination.py enhancements)
- API facade base classes (molecules/apis/base.py)
- FastAPI dependency helpers (organisms/api/dependencies/apis.py)
- Full stack integration testing

Without these tests, we cannot:
- Verify component functionality works as designed
- Ensure type safety and architectural compliance
- Validate cross-layer collaboration
- Prevent regressions during future development
- Meet the 80% coverage requirement for the framework

### Solution Approach
Create a comprehensive, structured test suite in `pattern_stack/__tests__/` that validates:

1. **Unit Tests** - Each component in isolation with 90%+ coverage:
   - Field visibility abstractions (PUBLIC/OWNER/ADMIN/INTERNAL)
   - Enhanced pagination utilities
   - API facade base classes (EntityAPIBase, SchemaBasedAPIBase)
   - FastAPI dependency helpers

2. **Integration Tests** - Cross-layer collaboration:
   - Full request → response flow through all layers
   - Permission filtering in practice with real entities
   - Multiple viewer roles and permission scenarios

3. **Validation Tests** - Architectural compliance:
   - Type checking passes (MyPy)
   - Import rules enforced (atoms ← molecules ← organisms)
   - No cross-layer violations

4. **Performance Tests** - Benchmarks for:
   - Serialization overhead for different permission levels
   - Large list handling (1000+ items)
   - Schema selection performance

### Success Criteria
- ✅ Unit tests for all components (90%+ coverage each)
- ✅ Integration tests showing full workflow
- ✅ All tests pass: `make test-ci`
- ✅ Type checking passes: `make typecheck`
- ✅ Architecture validation passes: `make validate`
- ✅ Lint passes: `make lint`
- ✅ Overall coverage ≥ 80% maintained
- ✅ Performance benchmarks documented
- ✅ Test fixtures properly organized

## Codebase Analysis

### Relevant Patterns

**1. Async-First Testing Pattern**
```python
@pytest.mark.asyncio
async def test_async_operation(fixture):
    result = await async_function()
    assert result == expected
```
All framework operations are async. Tests must use `@pytest.mark.asyncio` decorator.

**2. Test Class Organization**
```python
@pytest.mark.unit
class TestComponent:
    """Test Component functionality."""

    def test_feature(self):
        """Test specific feature."""
        # Arrange, Act, Assert
```
Group related tests in classes with appropriate markers at class level.

**3. Parametrized Fixtures**
```python
@pytest.fixture(params=["memory", "redis"])
def backend(request):
    if request.param == "memory":
        return MemoryBackend()
    # ...
```
Test same behavior across multiple implementations.

**4. Pattern Factory Usage**
```python
from pattern_stack.testing.patterns import pattern_factory

TestModel = pattern_factory(
    "TestModel",
    __tablename__="test_models",
    Pattern=type("Pattern", (), {"entity": "test"}),
    field=Field(str, required=True),
)
```
Create test models dynamically without database persistence.

### Similar Implementations

**Reference: `pattern_stack/__tests__/atoms/cache/test_base_contract.py`**
- Comprehensive edge case coverage
- Async test functions
- Parametrized fixtures for backend testing
- Context manager testing
- Clear test naming conventions

**Reference: `pattern_stack/__tests__/atoms/patterns/test_base_pattern.py`**
- Test class organization
- Abstract class behavior testing
- Dynamic model creation with pattern_factory
- Registry validation
- Property testing

**Reference: `pattern_stack/atoms/api/pagination.py`**
- Existing pagination implementation to enhance
- Pydantic models for structured data
- Generic types for type safety
- Helper functions and properties
- Extensive docstrings

### Architectural Constraints

1. **Unidirectional Dependencies**: Tests must verify:
   - Atoms import only from atoms
   - Molecules import from atoms (not from other molecules)
   - Organisms import from atoms + molecules
   - NO circular dependencies

2. **Async-First Design**: All database operations and many framework operations are async

3. **Type Safety**: All code must pass MyPy type checking with proper annotations

4. **Coverage Requirements**: 80% minimum overall, 90%+ for new code

5. **Test Markers**: Required markers:
   - `@pytest.mark.unit` - Fast, isolated tests
   - `@pytest.mark.integration` - Cross-component tests
   - `@pytest.mark.benchmark` - Performance tests
   - `@pytest.mark.architecture` - Architecture validation

## Implementation Plan

### Phase 1: Foundation - Test Infrastructure Setup

**Why**: Establish reusable test fixtures, factories, and utilities before writing actual tests.

**Tasks**:
1. **Create Test Fixtures for API Facade Testing**
   - File: `pattern_stack/__tests__/conftest.py`
   - Action: Add fixtures for test users with different roles (public, owner, admin)
   - Pattern: Follow existing fixture pattern from testing.fixtures.database

   ```python
   @pytest.fixture
   def public_viewer():
       """Create public viewer (anonymous) for permission tests."""
       return {"role": "public", "user_id": None}

   @pytest.fixture
   def owner_viewer():
       """Create owner viewer for permission tests."""
       return {"role": "owner", "user_id": uuid4()}

   @pytest.fixture
   def admin_viewer():
       """Create admin viewer for permission tests."""
       return {"role": "admin", "user_id": uuid4(), "is_admin": True}
   ```

2. **Create Test Model Factories**
   - File: `pattern_stack/__tests__/atoms/api/fixtures.py` (NEW)
   - Action: Create reusable test models with permission metadata
   - Pattern: Use pattern_factory from testing.patterns

   ```python
   from pattern_stack.testing.patterns import pattern_factory
   from pattern_stack.atoms.patterns import BasePattern, Field

   TestUser = pattern_factory(
       "TestUser",
       __tablename__="test_users_permissions",
       Pattern=type("Pattern", (), {"entity": "test_user"}),
       id=Field(UUID, primary_key=True),
       email=Field(str, required=True),  # Public field
       name=Field(str, required=True),  # Public field
       phone=Field(str, nullable=True),  # Owner field
       ssn=Field(str, nullable=True),  # Admin field
       internal_notes=Field(str, nullable=True),  # Internal field
   )
   ```

3. **Create Helper Functions for Test Data**
   - File: `pattern_stack/__tests__/atoms/api/helpers.py` (NEW)
   - Action: Create helper functions to generate test data
   - Pattern: Use Faker for realistic test data

   ```python
   from faker import Faker

   fake = Faker()

   def create_test_user_data():
       """Create test user data for permission tests."""
       return {
           "id": uuid4(),
           "email": fake.email(),
           "name": fake.name(),
           "phone": fake.phone_number(),
           "ssn": fake.ssn(),
           "internal_notes": fake.text(),
       }
   ```

### Phase 2: Core Implementation - Unit Tests

**Why**: Validate each component in isolation with comprehensive coverage.

**Tasks**:

1. **Create test_permissions.py (Atoms Layer)**
   - File: `pattern_stack/__tests__/atoms/api/test_permissions.py` (NEW)
   - Action: Test FieldVisibility enum and helper functions
   - Tests: ~15 test cases, 90%+ coverage

   Test cases:
   - `test_field_visibility_enum_values()` - Verify all enum values exist
   - `test_field_visibility_ordering()` - Verify PUBLIC < OWNER < ADMIN < INTERNAL
   - `test_visible_to_public()` - Test visible_to("public") metadata
   - `test_visible_to_owner()` - Test visible_to("owner") metadata
   - `test_visible_to_admin()` - Test visible_to("admin") metadata
   - `test_visible_to_internal()` - Test visible_to("internal") metadata
   - `test_public_field_helper()` - Test public_field() shorthand
   - `test_owner_field_helper()` - Test owner_field() shorthand
   - `test_admin_field_helper()` - Test admin_field() shorthand
   - `test_internal_field_helper()` - Test internal_field() shorthand
   - `test_invalid_visibility_level()` - Test validation for invalid levels
   - `test_field_without_visibility()` - Test default behavior
   - `test_metadata_attachment_format()` - Verify metadata structure
   - `test_multiple_metadata_keys()` - Test fields with multiple metadata
   - `test_visibility_comparison()` - Test comparing visibility levels

2. **Create test_pagination_enhanced.py (Atoms Layer)**
   - File: `pattern_stack/__tests__/atoms/api/test_pagination_enhanced.py` (NEW)
   - Action: Test enhanced pagination helpers (apply_to_query, create_paginated_response)
   - Tests: ~20 test cases, 90%+ coverage

   Test cases:
   - `test_apply_to_query_basic()` - Basic query application
   - `test_apply_to_query_with_offset()` - Offset calculation
   - `test_apply_to_query_with_limit()` - Limit application
   - `test_apply_to_query_preserves_filters()` - Query filters preserved
   - `test_apply_to_query_preserves_ordering()` - Query ordering preserved
   - `test_create_paginated_response_basic()` - Basic response creation
   - `test_create_paginated_response_empty()` - Empty results handling
   - `test_create_paginated_response_single_page()` - Single page response
   - `test_create_paginated_response_multiple_pages()` - Multi-page response
   - `test_create_paginated_response_last_page()` - Last page handling
   - `test_create_paginated_response_metadata()` - Metadata structure
   - `test_create_paginated_response_links()` - Navigation links
   - `test_pagination_params_validation()` - Parameter validation
   - `test_pagination_max_size_enforcement()` - Max size limit
   - `test_pagination_edge_cases()` - Edge cases (page 0, size 0, etc.)
   - `test_backward_compatibility()` - Existing pagination still works
   - `test_pagination_with_custom_count()` - Custom count query
   - `test_pagination_large_dataset()` - Large dataset handling (1000+ items)
   - `test_pagination_type_safety()` - Generic types work correctly
   - `test_pagination_async_operations()` - Async query support

3. **Create test_base.py (Molecules Layer)**
   - File: `pattern_stack/__tests__/molecules/apis/test_base.py` (NEW)
   - Action: Test EntityAPIBase and SchemaBasedAPIBase classes
   - Tests: ~25 test cases, 90%+ coverage

   Test cases:
   - `test_entity_api_base_is_abstract()` - Cannot instantiate directly
   - `test_entity_api_base_requires_entity()` - Must set entity property
   - `test_schema_based_api_base_inheritance()` - Inherits from EntityAPIBase
   - `test_schema_based_api_base_requires_schemas()` - Must define schemas
   - `test_schema_selection_public_viewer()` - Public schema for anonymous
   - `test_schema_selection_owner_viewer()` - Owner schema for owner
   - `test_schema_selection_admin_viewer()` - Admin schema for admin
   - `test_schema_selection_internal_viewer()` - Internal schema for system
   - `test_serialize_with_permissions_public()` - Public fields only
   - `test_serialize_with_permissions_owner()` - Public + owner fields
   - `test_serialize_with_permissions_admin()` - Public + owner + admin fields
   - `test_serialize_with_permissions_internal()` - All fields
   - `test_serialize_list_with_permissions_public()` - List serialization public
   - `test_serialize_list_with_permissions_owner()` - List serialization owner
   - `test_serialize_list_with_permissions_admin()` - List serialization admin
   - `test_serialize_empty_list()` - Empty list handling
   - `test_serialize_single_item_list()` - Single item list
   - `test_serialize_large_list()` - Large list performance (1000+ items)
   - `test_type_safety_generic_entity()` - Generic types work correctly
   - `test_type_safety_generic_schema()` - Schema types enforced
   - `test_missing_schema_raises_error()` - Error when schema undefined
   - `test_invalid_viewer_role()` - Error for invalid role
   - `test_viewer_context_propagation()` - Viewer passed through methods
   - `test_custom_schema_mapping()` - Custom role → schema mapping
   - `test_schema_inheritance()` - Schema inheritance support

4. **Create test_apis.py (Organisms Layer)**
   - File: `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py` (NEW)
   - Action: Test create_api_dependency() and FastAPI integration
   - Tests: ~15 test cases, 90%+ coverage

   Test cases:
   - `test_create_api_dependency_basic()` - Basic factory creation
   - `test_create_api_dependency_returns_callable()` - Returns Depends() compatible
   - `test_create_api_dependency_type_inference()` - Types inferred correctly
   - `test_create_api_dependency_with_service()` - Service injection works
   - `test_create_api_dependency_with_db()` - DB session injection works
   - `test_create_api_dependency_with_viewer()` - Viewer context injection
   - `test_dependency_in_fastapi_route()` - Works in actual FastAPI route
   - `test_dependency_async_behavior()` - Async dependencies work
   - `test_dependency_scope_management()` - Proper dependency scoping
   - `test_dependency_lifecycle()` - Setup/teardown behavior
   - `test_dependency_error_handling()` - Error propagation
   - `test_dependency_with_multiple_apis()` - Multiple API facades
   - `test_dependency_caching()` - Dependency results cached per request
   - `test_dependency_type_safety()` - MyPy validates types
   - `test_dependency_with_permissions()` - Permission context passed through

### Phase 3: Integration - Cross-Layer Tests

**Why**: Validate that all components work together correctly across architectural layers.

**Tasks**:

1. **Create test_api_facade_integration.py**
   - File: `pattern_stack/__tests__/integration/test_api_facade_integration.py` (NEW)
   - Action: Test full request → response flow through all layers
   - Tests: ~12 integration test cases

   Test cases:
   - `test_full_stack_public_viewer()` - Anonymous user gets public fields only
   - `test_full_stack_owner_viewer()` - Owner gets public + owner fields
   - `test_full_stack_admin_viewer()` - Admin gets public + owner + admin fields
   - `test_full_stack_list_endpoint()` - List endpoint with pagination + permissions
   - `test_full_stack_detail_endpoint()` - Detail endpoint with permissions
   - `test_full_stack_multiple_entities()` - Multiple entity types
   - `test_full_stack_nested_entities()` - Nested entity serialization
   - `test_full_stack_permission_boundary()` - Owner can't see admin fields
   - `test_full_stack_pagination_with_permissions()` - Paginated results filtered
   - `test_full_stack_error_handling()` - Errors handled gracefully
   - `test_full_stack_performance()` - Response time within limits
   - `test_architecture_import_rules()` - No import violations

### Phase 4: Performance & Validation

**Why**: Ensure performance is acceptable and architecture is sound.

**Tasks**:

1. **Create Performance Benchmarks**
   - File: `pattern_stack/__tests__/integration/test_api_facade_integration.py` (append)
   - Action: Add benchmark tests using pytest-benchmark
   - Tests: ~5 benchmark test cases

   ```python
   @pytest.mark.benchmark
   def test_serialize_performance_public(benchmark):
       """Benchmark serialization for public viewer."""
       result = benchmark(serialize_with_permissions, entity, viewer="public")
       assert result is not None

   @pytest.mark.benchmark
   def test_serialize_performance_large_list(benchmark):
       """Benchmark serialization of 1000 item list."""
       entities = [create_entity() for _ in range(1000)]
       result = benchmark(serialize_list_with_permissions, entities, viewer="public")
       assert len(result) == 1000

   @pytest.mark.benchmark
   def test_schema_selection_performance(benchmark):
       """Benchmark schema selection for different roles."""
       result = benchmark(select_schema, viewer_role="owner")
       assert result is not None
   ```

2. **Create Architecture Validation Tests**
   - File: `pattern_stack/__tests__/atoms/api/test_permissions_architecture.py` (NEW)
   - Action: Validate import rules and architectural compliance
   - Tests: ~5 architecture test cases

   ```python
   @pytest.mark.architecture
   def test_permissions_imports_only_atoms():
       """Verify permissions.py only imports from atoms."""
       from pattern_stack.testing.architecture import assert_follows_atomic_architecture
       assert_follows_atomic_architecture("pattern_stack.atoms.api.permissions")

   @pytest.mark.architecture
   def test_api_base_imports_atoms_only():
       """Verify molecules/apis/base.py imports atoms only."""
       assert_follows_atomic_architecture("pattern_stack.molecules.apis.base")

   @pytest.mark.architecture
   def test_api_dependencies_imports_valid():
       """Verify organisms dependencies import from atoms + molecules."""
       assert_follows_atomic_architecture("pattern_stack.organisms.api.dependencies.apis")
   ```

## Detailed Task Breakdown

### Task 1: Create Test Fixtures and Infrastructure

**File**: `pattern_stack/__tests__/conftest.py` (modify)

**Action**: Add test fixtures for API facade testing

**Implementation Guidance**:
```python
import pytest
from uuid import uuid4

@pytest.fixture
def public_viewer():
    """Create public viewer (anonymous) for permission tests."""
    return {"role": "public", "user_id": None}

@pytest.fixture
def owner_viewer():
    """Create owner viewer for permission tests."""
    user_id = uuid4()
    return {"role": "owner", "user_id": user_id, "owned_entity_id": user_id}

@pytest.fixture
def admin_viewer():
    """Create admin viewer for permission tests."""
    return {"role": "admin", "user_id": uuid4(), "is_admin": True}

@pytest.fixture
def test_entity_data():
    """Create test entity data with all permission levels."""
    return {
        "id": uuid4(),
        "email": "test@example.com",  # Public
        "name": "Test User",  # Public
        "phone": "+1234567890",  # Owner
        "address": "123 Test St",  # Owner
        "ssn": "123-45-6789",  # Admin
        "credit_score": 750,  # Admin
        "internal_notes": "Test notes",  # Internal
    }
```

**Reference**: Similar fixture patterns in pattern_stack/__tests__/conftest.py

**Tests**: Fixtures will be tested implicitly by tests that use them

---

### Task 2: Create test_permissions.py

**File**: `pattern_stack/__tests__/atoms/api/test_permissions.py` (NEW)

**Action**: Test FieldVisibility enum and helper functions

**Implementation Guidance**:
```python
"""Test field visibility abstractions for permission-based filtering."""

import pytest
from enum import Enum
from pattern_stack.atoms.api.permissions import (
    FieldVisibility,
    visible_to,
    public_field,
    owner_field,
    admin_field,
    internal_field,
)

@pytest.mark.unit
class TestFieldVisibility:
    """Test FieldVisibility enum."""

    def test_enum_values_exist(self):
        """All visibility levels are defined."""
        assert hasattr(FieldVisibility, "PUBLIC")
        assert hasattr(FieldVisibility, "OWNER")
        assert hasattr(FieldVisibility, "ADMIN")
        assert hasattr(FieldVisibility, "INTERNAL")

    def test_enum_is_ordered(self):
        """Visibility levels have correct ordering."""
        assert FieldVisibility.PUBLIC < FieldVisibility.OWNER
        assert FieldVisibility.OWNER < FieldVisibility.ADMIN
        assert FieldVisibility.ADMIN < FieldVisibility.INTERNAL

    def test_enum_string_representation(self):
        """Enum values have readable string representation."""
        assert str(FieldVisibility.PUBLIC) == "FieldVisibility.PUBLIC"

@pytest.mark.unit
class TestVisibleToDecorator:
    """Test visible_to() metadata function."""

    def test_visible_to_public(self):
        """visible_to('public') creates correct metadata."""
        metadata = visible_to("public")
        assert "visibility" in metadata
        assert metadata["visibility"] == FieldVisibility.PUBLIC

    def test_visible_to_owner(self):
        """visible_to('owner') creates correct metadata."""
        metadata = visible_to("owner")
        assert metadata["visibility"] == FieldVisibility.OWNER

    # Add more test cases...

@pytest.mark.unit
class TestHelperFunctions:
    """Test helper functions for common visibility patterns."""

    def test_public_field(self):
        """public_field() is shorthand for visible_to('public')."""
        public_meta = public_field()
        explicit_meta = visible_to("public")
        assert public_meta == explicit_meta

    # Add more test cases...
```

**Reference**: Similar test structure in pattern_stack/__tests__/atoms/cache/test_base_contract.py

**Tests**: Self-testing file with 15 test cases

---

### Task 3: Create test_pagination_enhanced.py

**File**: `pattern_stack/__tests__/atoms/api/test_pagination_enhanced.py` (NEW)

**Action**: Test enhanced pagination helpers

**Implementation Guidance**:
```python
"""Test enhanced pagination utilities."""

import pytest
from sqlalchemy import select
from pattern_stack.atoms.api.pagination import (
    PaginationParams,
    apply_to_query,
    create_paginated_response,
)
from pattern_stack.testing.patterns import pattern_factory
from pattern_stack.atoms.patterns import BasePattern, Field

@pytest.mark.unit
class TestApplyToQuery:
    """Test apply_to_query() helper."""

    @pytest.mark.asyncio
    async def test_basic_application(self, db):
        """apply_to_query applies offset and limit."""
        TestModel = pattern_factory(
            "PaginationTestModel",
            __tablename__="test_pagination",
            name=Field(str, required=True),
        )

        query = select(TestModel)
        params = PaginationParams(page=2, size=10)

        result_query = apply_to_query(query, params)

        # Verify offset and limit applied
        assert result_query._offset_clause == 10  # (page-1) * size
        assert result_query._limit_clause == 10

    # Add more test cases...

@pytest.mark.unit
class TestCreatePaginatedResponse:
    """Test create_paginated_response() helper."""

    @pytest.mark.asyncio
    async def test_basic_response(self, db):
        """create_paginated_response creates proper structure."""
        items = [{"id": i, "name": f"Item {i}"} for i in range(5)]
        params = PaginationParams(page=1, size=10)
        total_items = 5

        response = create_paginated_response(items, params, total_items)

        assert "items" in response
        assert "meta" in response
        assert len(response["items"]) == 5
        assert response["meta"]["total_items"] == 5
        assert response["meta"]["total_pages"] == 1

    # Add more test cases...
```

**Reference**: Existing pattern_stack/atoms/api/pagination.py for structure

**Tests**: Self-testing file with 20 test cases

---

### Task 4: Create test_base.py (Molecules)

**File**: `pattern_stack/__tests__/molecules/apis/test_base.py` (NEW)

**Action**: Test EntityAPIBase and SchemaBasedAPIBase

**Implementation Guidance**:
```python
"""Test API facade base classes."""

import pytest
from uuid import UUID
from pydantic import BaseModel
from pattern_stack.molecules.apis.base import EntityAPIBase, SchemaBasedAPIBase
from pattern_stack.testing.patterns import pattern_factory
from pattern_stack.atoms.patterns import BasePattern, Field

@pytest.mark.unit
class TestEntityAPIBase:
    """Test EntityAPIBase abstract class."""

    def test_cannot_instantiate_directly(self):
        """EntityAPIBase is abstract and cannot be instantiated."""
        with pytest.raises(TypeError):
            EntityAPIBase()

    def test_requires_entity_property(self):
        """Concrete class must implement entity property."""
        class ConcreteAPI(EntityAPIBase):
            pass

        with pytest.raises(TypeError):
            ConcreteAPI()

    # Add more test cases...

@pytest.mark.unit
class TestSchemaBasedAPIBase:
    """Test SchemaBasedAPIBase functionality."""

    def test_schema_selection_public(self, public_viewer):
        """Public viewer gets public schema."""
        # Create test API facade
        class TestAPI(SchemaBasedAPIBase):
            entity = "test"

            class PublicSchema(BaseModel):
                id: UUID
                name: str

            class OwnerSchema(BaseModel):
                id: UUID
                name: str
                email: str

            schemas = {
                "public": PublicSchema,
                "owner": OwnerSchema,
            }

        api = TestAPI()
        schema = api.select_schema(public_viewer)
        assert schema == TestAPI.PublicSchema

    @pytest.mark.asyncio
    async def test_serialize_with_permissions(self, owner_viewer):
        """serialize_with_permissions filters fields correctly."""
        # Create test entity
        entity_data = {
            "id": uuid4(),
            "name": "Test",
            "email": "test@example.com",
            "phone": "+1234567890",
        }

        # Serialize for owner
        result = await api.serialize_with_permissions(entity_data, owner_viewer)

        assert "id" in result
        assert "name" in result
        assert "email" in result
        assert "phone" not in result  # Admin field not included

    # Add more test cases...
```

**Reference**: Similar abstract class testing in pattern_stack/__tests__/atoms/patterns/test_base_pattern.py

**Tests**: Self-testing file with 25 test cases

---

### Task 5: Create test_apis.py (Organisms)

**File**: `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py` (NEW)

**Action**: Test create_api_dependency() and FastAPI integration

**Implementation Guidance**:
```python
"""Test FastAPI dependency helpers for API facades."""

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pattern_stack.organisms.api.dependencies.apis import create_api_dependency
from pattern_stack.molecules.apis.base import SchemaBasedAPIBase

@pytest.mark.unit
class TestCreateAPIDependency:
    """Test create_api_dependency() factory."""

    def test_returns_callable(self):
        """create_api_dependency returns a callable."""
        class TestAPI(SchemaBasedAPIBase):
            entity = "test"

        dependency = create_api_dependency(TestAPI)
        assert callable(dependency)

    def test_works_with_fastapi_depends(self):
        """Dependency works with FastAPI Depends()."""
        class TestAPI(SchemaBasedAPIBase):
            entity = "test"

        dependency = create_api_dependency(TestAPI)

        # Should not raise error
        Depends(dependency)

    # Add more test cases...

@pytest.mark.integration
class TestDependencyIntegration:
    """Test dependency in actual FastAPI routes."""

    @pytest.mark.asyncio
    async def test_dependency_in_route(self):
        """Dependency injection works in FastAPI route."""
        app = FastAPI()

        class TestAPI(SchemaBasedAPIBase):
            entity = "test"

        @app.get("/test")
        async def test_route(api: TestAPI = Depends(create_api_dependency(TestAPI))):
            return {"api": api.entity}

        client = TestClient(app)
        response = client.get("/test")

        assert response.status_code == 200
        assert response.json()["api"] == "test"

    # Add more test cases...
```

**Reference**: FastAPI dependency testing patterns

**Tests**: Self-testing file with 15 test cases

---

### Task 6: Create test_api_facade_integration.py

**File**: `pattern_stack/__tests__/integration/test_api_facade_integration.py` (NEW)

**Action**: Test full stack integration

**Implementation Guidance**:
```python
"""Integration tests for API facade pattern."""

import pytest
from uuid import uuid4
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.molecules.apis.base import SchemaBasedAPIBase
from pattern_stack.organisms.api.dependencies.apis import create_api_dependency
from pattern_stack.testing.patterns import pattern_factory

@pytest.mark.integration
class TestFullStackIntegration:
    """Test complete request → response flow."""

    @pytest.mark.asyncio
    async def test_public_viewer_gets_public_fields_only(self, db, public_viewer):
        """Anonymous user sees only public fields."""
        # Create test model
        User = pattern_factory(
            "IntegrationTestUser",
            __tablename__="integration_test_users",
            email=Field(str, required=True),  # Public
            name=Field(str, required=True),  # Public
            phone=Field(str, nullable=True),  # Owner
            ssn=Field(str, nullable=True),  # Admin
        )

        # Create API facade
        class UserAPI(SchemaBasedAPIBase):
            # Implementation...
            pass

        # Create FastAPI app
        app = FastAPI()

        @app.get("/users/{user_id}")
        async def get_user(
            user_id: str,
            api: UserAPI = Depends(create_api_dependency(UserAPI))
        ):
            user = await api.get_by_id(user_id, viewer=public_viewer)
            return await api.serialize_with_permissions(user, public_viewer)

        # Test request
        client = TestClient(app)
        user_id = str(uuid4())
        response = client.get(f"/users/{user_id}")

        assert response.status_code == 200
        data = response.json()
        assert "email" in data
        assert "name" in data
        assert "phone" not in data  # Owner field filtered
        assert "ssn" not in data  # Admin field filtered

    @pytest.mark.asyncio
    async def test_paginated_list_with_permissions(self, db, owner_viewer):
        """Paginated list endpoint filters fields correctly."""
        # Similar to above but with pagination
        pass

    # Add more integration test cases...

@pytest.mark.benchmark
class TestPerformanceBenchmarks:
    """Performance benchmarks for API facade."""

    def test_serialization_performance(self, benchmark, test_entity):
        """Benchmark entity serialization."""
        result = benchmark(serialize_with_permissions, test_entity, viewer="public")
        assert result is not None

    def test_large_list_serialization(self, benchmark):
        """Benchmark 1000 item list serialization."""
        entities = [create_test_entity() for _ in range(1000)]
        result = benchmark(serialize_list_with_permissions, entities, viewer="public")
        assert len(result) == 1000

    # Add more benchmark cases...
```

**Reference**: Integration test patterns from existing tests

**Tests**: Self-testing file with 12 integration + 5 benchmark test cases

---

### Task 7: Create Architecture Validation Tests

**File**: `pattern_stack/__tests__/atoms/api/test_permissions_architecture.py` (NEW)

**Action**: Validate architectural compliance

**Implementation Guidance**:
```python
"""Architecture validation for API facade components."""

import pytest
from pattern_stack.testing.architecture import assert_follows_atomic_architecture

@pytest.mark.architecture
class TestArchitectureCompliance:
    """Test architectural rules are followed."""

    def test_permissions_imports_only_atoms(self):
        """Verify atoms/api/permissions.py only imports from atoms."""
        assert_follows_atomic_architecture("pattern_stack.atoms.api.permissions")

    def test_pagination_imports_only_atoms(self):
        """Verify atoms/api/pagination.py only imports from atoms."""
        assert_follows_atomic_architecture("pattern_stack.atoms.api.pagination")

    def test_api_base_imports_atoms_only(self):
        """Verify molecules/apis/base.py imports atoms only (not other molecules)."""
        assert_follows_atomic_architecture("pattern_stack.molecules.apis.base")

    def test_api_dependencies_imports_valid(self):
        """Verify organisms dependencies can import atoms + molecules."""
        assert_follows_atomic_architecture("pattern_stack.organisms.api.dependencies.apis")

    def test_no_circular_dependencies(self):
        """Verify no circular dependencies in new code."""
        # Use static analysis to detect circular imports
        pass
```

**Reference**: pattern_stack/testing/architecture/validator.py

**Tests**: Self-testing file with 5 architecture test cases

## File Changes

### Files to Create

#### `pattern_stack/__tests__/atoms/api/test_permissions.py`
**Why**: Test field visibility abstractions (FieldVisibility, visible_to, helpers)

**Structure**:
```python
# Test FieldVisibility enum
# Test visible_to() metadata function
# Test helper functions (public_field, owner_field, admin_field, internal_field)
# Test edge cases and validation
# 15 test cases, ~200 lines
```

**Complexity**: Medium

---

#### `pattern_stack/__tests__/atoms/api/test_pagination_enhanced.py`
**Why**: Test enhanced pagination utilities

**Structure**:
```python
# Test apply_to_query() with various queries
# Test create_paginated_response() formatting
# Test edge cases (empty, single page)
# Test backward compatibility
# 20 test cases, ~250 lines
```

**Complexity**: Medium

---

#### `pattern_stack/__tests__/molecules/apis/test_base.py`
**Why**: Test EntityAPIBase and SchemaBasedAPIBase classes

**Structure**:
```python
# Test EntityAPIBase abstract enforcement
# Test SchemaBasedAPIBase schema selection
# Test serialize_with_permissions() for each role
# Test serialize_list_with_permissions()
# Test type safety
# 25 test cases, ~350 lines
```

**Complexity**: High

---

#### `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py`
**Why**: Test create_api_dependency() factory and FastAPI integration

**Structure**:
```python
# Test create_api_dependency() factory
# Test FastAPI Depends() integration
# Test type inference
# Test async behavior
# 15 test cases, ~200 lines
```

**Complexity**: Medium

---

#### `pattern_stack/__tests__/integration/test_api_facade_integration.py`
**Why**: Test full stack integration and performance

**Structure**:
```python
# Test full request → response flow
# Test permission filtering in practice
# Test multiple entities and viewers
# Performance benchmarks
# 17 test cases (12 integration + 5 benchmark), ~400 lines
```

**Complexity**: High

---

#### `pattern_stack/__tests__/atoms/api/test_permissions_architecture.py`
**Why**: Validate architectural compliance

**Structure**:
```python
# Test import rules for permissions.py
# Test import rules for base.py
# Test import rules for dependencies
# Test no circular dependencies
# 5 test cases, ~80 lines
```

**Complexity**: Low

---

#### `pattern_stack/__tests__/atoms/api/fixtures.py`
**Why**: Reusable test models and fixtures

**Structure**:
```python
# Test models with permission metadata
# Factory functions for test data
# Reusable fixtures
# ~100 lines
```

**Complexity**: Low

---

#### `pattern_stack/__tests__/atoms/api/helpers.py`
**Why**: Helper functions for test data generation

**Structure**:
```python
# Data generation functions
# Test data builders
# Faker integration
# ~80 lines
```

**Complexity**: Low

### Files to Modify

#### `pattern_stack/__tests__/conftest.py`
**Why**: Add fixtures for API facade testing

**Changes**:
- Add public_viewer fixture
- Add owner_viewer fixture
- Add admin_viewer fixture
- Add test_entity_data fixture

**Lines affected**: ~30 (add)

**Complexity**: Low

## Testing Strategy

### Unit Tests

**Coverage Target**: 90%+ for each component

**Test Organization**:
```
pattern_stack/__tests__/
├── atoms/api/
│   ├── fixtures.py                      # Test models and fixtures
│   ├── helpers.py                       # Test data helpers
│   ├── test_permissions.py              # 15 tests
│   ├── test_pagination_enhanced.py      # 20 tests
│   └── test_permissions_architecture.py # 5 tests
├── molecules/apis/
│   └── test_base.py                     # 25 tests
└── organisms/api/dependencies/
    └── test_apis.py                     # 15 tests
```

**Test Cases by Component**:

1. **test_permissions.py** (15 tests):
   - Enum value existence and ordering (3 tests)
   - visible_to() metadata creation (4 tests)
   - Helper functions (4 tests)
   - Edge cases and validation (4 tests)

2. **test_pagination_enhanced.py** (20 tests):
   - apply_to_query() functionality (8 tests)
   - create_paginated_response() formatting (8 tests)
   - Edge cases and backward compatibility (4 tests)

3. **test_base.py** (25 tests):
   - Abstract class enforcement (3 tests)
   - Schema selection logic (6 tests)
   - Serialization methods (8 tests)
   - Type safety and generics (5 tests)
   - Error handling (3 tests)

4. **test_apis.py** (15 tests):
   - Factory function behavior (5 tests)
   - FastAPI integration (5 tests)
   - Async behavior and scoping (3 tests)
   - Type inference (2 tests)

### Integration Tests

**File**: `pattern_stack/__tests__/integration/test_api_facade_integration.py`

**Test Cases** (12 tests):
1. **Full Stack Workflows** (4 tests):
   - Public viewer → public fields only
   - Owner viewer → public + owner fields
   - Admin viewer → public + owner + admin fields
   - Internal system → all fields

2. **Endpoint Testing** (4 tests):
   - Detail endpoint with permission filtering
   - List endpoint with pagination + permissions
   - Nested entity serialization
   - Multiple entity types

3. **Boundary Testing** (2 tests):
   - Permission boundaries enforced (owner can't see admin fields)
   - Invalid viewer role handling

4. **Error Handling** (2 tests):
   - Missing entity handling
   - Invalid permissions handling

### Performance Tests

**File**: `pattern_stack/__tests__/integration/test_api_facade_integration.py`

**Benchmark Cases** (5 tests):
1. **Serialization Performance**:
   - Single entity serialization (all permission levels)
   - Benchmark: < 1ms per entity

2. **Large List Serialization**:
   - 1000 item list serialization
   - Benchmark: < 100ms for 1000 items

3. **Schema Selection Performance**:
   - Schema selection for different roles
   - Benchmark: < 0.1ms per selection

4. **Query Application**:
   - apply_to_query() performance
   - Benchmark: < 0.5ms per query

5. **Paginated Response Creation**:
   - create_paginated_response() performance
   - Benchmark: < 5ms for 100 items

### Architecture Tests

**File**: `pattern_stack/__tests__/atoms/api/test_permissions_architecture.py`

**Test Cases** (5 tests):
1. Atoms import only from atoms
2. Molecules import from atoms only (not other molecules)
3. Organisms import from atoms + molecules
4. No circular dependencies
5. All new files pass `make validate`

## Dependencies

### Existing Dependencies Used
- `pytest>=7.4.0` - Test framework
- `pytest-asyncio>=0.21.0` - Async test support
- `pytest-cov>=4.1.0` - Coverage reporting
- `pytest-benchmark>=4.0.0` - Performance benchmarks
- `fastapi>=0.100.0` - API framework (for integration tests)
- `httpx>=0.24.0` - HTTP client (for API tests)
- `pydantic>=2.0.0` - Data validation
- `sqlalchemy>=2.0.0` - Database ORM
- `faker>=19.0.0` - Test data generation
- `freezegun>=1.2.0` - Time manipulation
- `pattern_stack.testing` - Testing utilities

### Testing Utilities Used
- `pattern_stack.testing.patterns.pattern_factory` - Dynamic model creation
- `pattern_stack.testing.fixtures.db` - Database fixtures
- `pattern_stack.testing.base.BaseAPITest` - Base test class
- `pattern_stack.testing.architecture.assert_follows_atomic_architecture` - Architecture validation

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all tests
make test

# Run tests exactly as in CI (recommended)
make test-ci

# Run unit tests only
make test-unit

# Run integration tests only
make test-integration

# Run benchmark tests
make test-benchmark

# Run specific test file
uv run pytest pattern_stack/__tests__/atoms/api/test_permissions.py -v

# Run with coverage report
make coverage-report

# Run linting
make lint

# Run type checking
make typecheck

# Run architecture validation
make validate

# Run all CI checks (recommended before PR)
make ci
```

All commands must pass with zero errors.

**Coverage Requirement**: 80% minimum overall, 90%+ for new test files

## Implementation Notes

### Important Gotchas

1. **Implementation Files Don't Exist Yet**: This test suite is being created BEFORE the actual implementation. Tests should be written based on the interfaces defined in sibling issues:
   - BE-129: FieldVisibility enum and helpers
   - BE-130: Enhanced pagination utilities
   - BE-131: EntityAPIBase and SchemaBasedAPIBase
   - BE-132: FastAPI dependency helpers

2. **Test-Driven Development**: These tests will initially fail (components not implemented). This is expected. The tests define the expected behavior.

3. **Async Testing**: Almost all tests need `@pytest.mark.asyncio` decorator. Database operations are async.

4. **Fixtures Scope**: Use function-scoped fixtures for database tests to ensure isolation.

5. **Test Markers Required**: Every test must have appropriate marker:
   - `@pytest.mark.unit` for isolated tests
   - `@pytest.mark.integration` for cross-component tests
   - `@pytest.mark.benchmark` for performance tests
   - `@pytest.mark.architecture` for validation tests

6. **Pattern Factory Usage**: Use `pattern_factory` from `pattern_stack.testing.patterns` to create test models dynamically. Don't create actual database tables in tests.

7. **Coverage Gaps**: Some code may be hard to test (error paths, edge cases). Use `pragma: no cover` sparingly and only for truly untestable code.

8. **Type Safety**: All test code must pass MyPy type checking. Add type hints to test functions and fixtures.

9. **Performance Targets**: Benchmarks should document current performance, not enforce strict limits initially. Optimize after establishing baseline.

10. **Import Testing**: Architecture tests use static analysis. Ensure test files themselves follow import rules.

### Performance Considerations

**Serialization Overhead**:
- Target: < 1ms per entity for simple objects
- Target: < 100ms for 1000 item lists
- Use pytest-benchmark to measure and track

**Schema Selection**:
- Should be O(1) lookup (dictionary-based)
- Target: < 0.1ms per selection
- Cache schema instances if possible

**Large Dataset Handling**:
- Test with 1000+ items to validate performance
- Monitor memory usage for large lists
- Consider streaming serialization for very large datasets

**Query Application**:
- apply_to_query() should not execute query
- Should only modify query object (lazy)
- Target: < 0.5ms per query modification

### Testing Best Practices

1. **Arrange-Act-Assert Pattern**:
   ```python
   async def test_example():
       # Arrange: Set up test data and dependencies
       entity = create_test_entity()
       viewer = {"role": "owner"}

       # Act: Execute the operation being tested
       result = await serialize_with_permissions(entity, viewer)

       # Assert: Verify the expected outcome
       assert "id" in result
       assert "email" in result
   ```

2. **Clear Test Names**:
   - Use descriptive names: `test_owner_viewer_sees_owner_fields()`
   - Not: `test_serialization()` or `test_case_1()`

3. **One Assertion Per Test** (when reasonable):
   - Focus each test on one specific behavior
   - Multiple assertions OK if testing same concept

4. **Fixtures Over Setup/Teardown**:
   - Use pytest fixtures for reusable test setup
   - Avoid class-based setup/teardown when possible

5. **Test Edge Cases**:
   - Empty lists, None values, missing fields
   - Invalid inputs, permission boundaries
   - Large datasets, performance limits

6. **Document Expected Behavior**:
   - Docstrings explain WHAT is being tested and WHY
   - Comments explain HOW the test works (if complex)

### Security Considerations

**Permission Boundaries**:
- Tests MUST verify permission boundaries are enforced
- Owner should NOT see admin fields
- Public should NOT see owner or admin fields
- Test bypass attempts (e.g., manually setting viewer role)

**Data Exposure**:
- Verify sensitive data (SSN, passwords) never in public schemas
- Test that internal fields truly never exposed via API
- Validate schema selection can't be manipulated

**Injection Safety**:
- Test with malformed viewer contexts
- Verify type validation on all inputs
- Test SQL injection prevention (if dynamic queries)

### Future Enhancements

**Potential Test Improvements**:
1. **Property-Based Testing**: Use hypothesis for property-based tests
2. **Mutation Testing**: Use mutpy to verify test quality
3. **Load Testing**: Add locust tests for API endpoints
4. **Contract Testing**: Add pact tests for API contracts
5. **Snapshot Testing**: Add snapshot tests for serialization outputs

**Additional Test Coverage**:
1. Concurrent access scenarios
2. Caching behavior with permissions
3. Audit logging integration
4. Rate limiting with permission levels
5. GraphQL integration (future)

## References

### Code References
- `pattern_stack/atoms/api/pagination.py` - Existing pagination to enhance
- `pattern_stack/__tests__/conftest.py` - Main test configuration
- `pattern_stack/__tests__/atoms/cache/test_base_contract.py` - Parametrized fixtures pattern
- `pattern_stack/__tests__/atoms/patterns/test_base_pattern.py` - Test class organization
- `pattern_stack/testing/patterns.py` - pattern_factory usage
- `pattern_stack/testing/base.py` - BaseServiceTest, BaseAPITest
- `pattern_stack/testing/architecture/validator.py` - Architecture validation

### Documentation
- `CLAUDE.md` - Project architecture and conventions
- `README.md` - Testing strategy and commands
- `pyproject.toml` - Test markers and configuration
- Epic BE-128 - Parent epic with overall context
- Issue BE-129 - FieldVisibility specification
- Issue BE-130 - Enhanced pagination specification
- Issue BE-131 - API facade base classes specification
- Issue BE-132 - FastAPI dependencies specification

## Estimated Effort

**Total Estimated Effort**: Large (2-3 days)

**Breakdown**:
- Infrastructure setup (fixtures, helpers): 2-3 hours
- Unit tests (atoms): 4-5 hours
- Unit tests (molecules): 4-5 hours
- Unit tests (organisms): 3-4 hours
- Integration tests: 4-5 hours
- Performance benchmarks: 2-3 hours
- Architecture validation: 1-2 hours
- Documentation and refinement: 2-3 hours

**Complexity Factors**:
- Multiple architectural layers to test
- Complex permission logic
- Integration with FastAPI
- Performance benchmarking requirements
- Architecture validation rules

**Recommended Approach**:
1. **Day 1**: Infrastructure + Atoms layer tests
2. **Day 2**: Molecules + Organisms layer tests
3. **Day 3**: Integration tests + Performance benchmarks + Validation

## Ready for Implementation

This spec is complete and ready for implementation workflow.

**Next Step**:
```bash
/implement BE-134
```

The implementation will create all test files following TDD approach:
1. Write tests (they will fail - components don't exist)
2. Tests define expected behavior and interfaces
3. Tests can be run as implementation progresses
4. All tests pass when implementation complete

**Test-Driven Development Workflow**:
```bash
# 1. Create test files (this spec)
# Tests will fail - implementation doesn't exist yet

# 2. Run tests to see failures
make test

# 3. Implement components to make tests pass
# (Done in sibling issues BE-129, BE-130, BE-131, BE-132)

# 4. Run tests again
make test

# 5. Fix any failing tests
# Iterate until all tests pass

# 6. Verify coverage and quality
make ci
```
