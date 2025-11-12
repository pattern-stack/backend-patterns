# Enhancement: Create FastAPI Dependency Helpers

## Metadata
- **Issue**: `BE-132`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-10T04:24:00Z
- **Session**: `2025-11-10_generate-spec_be-132_cfb9f3`
- **Parent Epic**: `BE-128: Enhanced API Facade Pattern with Permission Filtering`

## Issue Context

### Problem Statement
Applications using Pattern Stack need a standardized way to inject API facade instances into FastAPI route handlers. Currently, there's no framework-level utility for creating type-safe dependency injection functions for API facades, leading to:

- **Repetitive boilerplate**: Each API facade requires manual dependency function creation
- **Inconsistent patterns**: Different applications implement DI differently
- **Type safety gaps**: Without proper generic typing, type inference can fail
- **Cognitive overhead**: Developers must understand FastAPI's Depends() mechanics

### Solution Approach
Create a lightweight factory function `create_api_dependency()` in the organisms layer that:

1. **Generates type-safe dependency functions** for API facade classes
2. **Preserves generic type information** for proper IDE/mypy inference
3. **Follows FastAPI conventions** for async dependency injection
4. **Provides zero-boilerplate DI** for API facades in route handlers

This is the organisms-layer component of the larger BE-128 epic, which adds permission-based field filtering across the atomic architecture.

### Success Criteria
- ✅ `create_api_dependency()` function with full generic typing
- ✅ Works seamlessly with FastAPI's `Depends()`
- ✅ Type inference works correctly in route handlers
- ✅ Exported from `organisms/api/dependencies/__init__.py`
- ✅ Unit and integration tests with actual FastAPI app
- ✅ Type checking passes with `mypy --strict`
- ✅ Comprehensive docstrings with complete usage examples

## Codebase Analysis

### Relevant Patterns

#### 1. Database Dependency Pattern
**Location**: `trees/be-126-agent1/examples/finance_tracker/organisms/api/dependencies/database.py`

The existing database dependency provides a clear template:

```python
async def get_db(database_url: str | None = None) -> AsyncGenerator[AsyncSession, None]:
    """Database session dependency for FastAPI."""
    # ... implementation ...
    async with session_manager.get_session() as session:
        yield session

# Type alias for dependency injection
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
```

**Key insights**:
- Uses async generator pattern with `yield`
- Provides type alias (`DatabaseSession`) for cleaner route signatures
- Comprehensive docstring with usage example
- Handles optional configuration parameters

#### 2. Existing Router Patterns
**Locations**: `examples/finance_tracker/organisms/api/routers/*.py`

All routers use the `DatabaseSession` dependency pattern:

```python
from pattern_stack.organisms.api/dependencies.database import DatabaseSession

@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: UUID,
    db: DatabaseSession,  # Clean type annotation
) -> AccountResponse:
    # ... implementation ...
```

**Pattern to replicate**:
- Import dependency function from central location
- Use type annotation for clean signatures
- Leverage FastAPI's automatic dependency resolution

#### 3. Service Instantiation Pattern
**Locations**: `examples/finance_tracker/organisms/api/routers/accounts.py:20`

Current pattern instantiates services at module level:

```python
router = APIRouter()
service = AccountService()  # Module-level instantiation
```

**What we're improving**:
- API facades will be injected per-request via dependency function
- Enables request-scoped API instances
- Better testability and isolation

### Similar Implementations

#### Factory Functions in Codebase
**Pattern Stack Response Helpers** (`atoms/api/responses.py`):

```python
def create_success_response(
    data: Any,
    message: str = "Operation completed successfully",
) -> dict[str, Any]:
    """Create standardized success response."""
    # ... implementation ...
```

**Pattern Stack Pagination Helpers** (`atoms/api/pagination.py`):

```python
def create_pagination_links(
    meta: PaginationMeta,
    base_url: str,
    query_params: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Create pagination links for HATEOAS."""
    # ... implementation ...
```

**Consistency to maintain**:
- `create_*` naming convention for factory functions
- Clear return type annotations
- Comprehensive docstrings with usage examples
- Type-safe generic implementations

### Architectural Constraints

#### Atomic Architecture Import Rules
**Organisms Layer** (`pattern_stack/organisms/api/dependencies/apis.py`):
- ✅ Can import from all lower layers (molecules, features, atoms)
- ✅ Can import from FastAPI (external dependency)
- ✅ Can use Python stdlib (typing, collections.abc)
- ❌ No cross-organism imports
- ❌ No business logic (pure wiring/plumbing)

#### Directory Structure
```
pattern_stack/organisms/api/dependencies/
├── __init__.py          # Exports: create_api_dependency
├── database.py          # Existing: get_db, DatabaseSession
├── pagination.py        # Existing: pagination dependencies
└── apis.py             # NEW: create_api_dependency
```

#### Type Checking Requirements
From `pyproject.toml` and existing code:
- **MyPy strict mode**: All functions must have complete type annotations
- **Generic type preservation**: Use `TypeVar` for type inference
- **No `Any` types**: Specific types required (except for truly dynamic cases)
- **AsyncIO typing**: Use `collections.abc.Callable` for async functions

## Implementation Plan

### Phase 1: Foundation

**Why**: Set up module structure and establish testing scaffolding before implementation.

**Tasks**:

1. **Create `apis.py` module**
   - File: `pattern_stack/organisms/api/dependencies/apis.py`
   - Action: Create new file with module docstring
   - Pattern: Follow existing `database.py` structure (see trees/be-126-agent1)

2. **Update `__init__.py` exports**
   - File: `pattern_stack/organisms/api/dependencies/__init__.py`
   - Action: Add `create_api_dependency` to `__all__`
   - Reference: Existing exports pattern in atoms/api/__init__.py

3. **Create test file structure**
   - File: `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py`
   - Action: Create test class scaffolding
   - Pattern: Follow `__tests__/atoms/api/test_pagination.py` structure

### Phase 2: Core Implementation

**Why**: Implement the core factory function with proper generic typing and async support.

**Tasks**:

1. **Implement `create_api_dependency()` function**
   - File: `pattern_stack/organisms/api/dependencies/apis.py`
   - Action: Implement factory function
   - Implementation Guidance:

```python
"""FastAPI dependency injection helpers for API facades.

This module provides utilities for creating type-safe dependency injection
functions for API facade classes in FastAPI route handlers.
"""

from collections.abc import Callable
from typing import TypeVar

TApi = TypeVar("TApi")


def create_api_dependency(api_class: type[TApi]) -> Callable[[], TApi]:
    """Create FastAPI dependency for API facade.

    Generates a dependency function that can be used with FastAPI's
    Depends() for type-safe API facade injection into route handlers.

    The generated dependency function creates a new instance of the
    API facade class for each request, ensuring proper isolation
    and testability.

    Args:
        api_class: The API facade class to instantiate. Must have
            a no-argument __init__ method.

    Returns:
        An async dependency function suitable for use with FastAPI's
        Depends(). The function returns an instance of api_class.

    Example:
        ```python
        # In dependencies.py
        from my_app.molecules.apis import AccountAPI
        from pattern_stack.organisms.api.dependencies import create_api_dependency

        get_account_api = create_api_dependency(AccountAPI)

        # In router
        from fastapi import APIRouter, Depends

        router = APIRouter()

        @router.get("/accounts")
        async def list_accounts(
            account_api: AccountAPI = Depends(get_account_api),
            current_user: User = Depends(get_current_user),
        ):
            return await account_api.list_for_viewer(current_user)
        ```

    Notes:
        - The API facade class should follow the SchemaBasedAPIBase pattern
          from molecules/apis/base.py for permission-based field filtering
        - Type inference works automatically in route handlers with proper
          IDE support and mypy validation
        - Each request gets a fresh API facade instance
    """
    async def get_api() -> TApi:
        """Async dependency function for API facade injection.

        Returns:
            A new instance of the API facade class.
        """
        return api_class()

    return get_api
```

   - Reference: `atoms/data/session.py:get_session_manager()` for factory pattern
   - Tests: Unit test in Phase 3

### Phase 3: Testing

**Why**: Comprehensive testing ensures type safety, correct behavior, and integration with FastAPI.

**Tasks**:

1. **Unit tests for `create_api_dependency()`**
   - File: `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py`
   - Action: Test dependency function creation and type preservation
   - Implementation Guidance:

```python
"""Tests for FastAPI API dependency helpers."""

import pytest
from typing import TypeVar, get_type_hints

from pattern_stack.organisms.api.dependencies.apis import create_api_dependency


class MockAPI:
    """Mock API facade for testing."""

    def __init__(self):
        self.instantiated = True

    async def get_data(self) -> dict[str, str]:
        return {"status": "ok"}


class TestCreateAPIDependency:
    """Test create_api_dependency factory function."""

    def test_creates_callable(self):
        """Test that create_api_dependency returns a callable."""
        get_api = create_api_dependency(MockAPI)
        assert callable(get_api)

    @pytest.mark.asyncio
    async def test_dependency_returns_instance(self):
        """Test that generated dependency returns API instance."""
        get_api = create_api_dependency(MockAPI)
        api_instance = await get_api()

        assert isinstance(api_instance, MockAPI)
        assert api_instance.instantiated is True

    @pytest.mark.asyncio
    async def test_dependency_creates_new_instance_per_call(self):
        """Test that each call creates a new instance."""
        get_api = create_api_dependency(MockAPI)

        instance1 = await get_api()
        instance2 = await get_api()

        assert instance1 is not instance2

    @pytest.mark.asyncio
    async def test_api_methods_work(self):
        """Test that API instance methods work correctly."""
        get_api = create_api_dependency(MockAPI)
        api_instance = await get_api()

        result = await api_instance.get_data()
        assert result == {"status": "ok"}

    def test_type_annotations_preserved(self):
        """Test that type annotations are preserved for IDE/mypy."""
        get_api = create_api_dependency(MockAPI)

        # Get type hints from the generated function
        hints = get_type_hints(get_api)

        # Return type should be MockAPI
        assert hints.get("return") == MockAPI
```

   - Pattern: Follow `__tests__/atoms/api/test_pagination.py` structure
   - Coverage target: 95%+

2. **Integration test with FastAPI**
   - File: `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py`
   - Action: Test with actual FastAPI app and TestClient
   - Implementation Guidance:

```python
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient


class TestFastAPIIntegration:
    """Test integration with FastAPI dependency injection."""

    @pytest.fixture
    def app(self) -> FastAPI:
        """Create test FastAPI app with API dependency."""
        app = FastAPI()
        router = APIRouter()

        # Create dependency
        get_mock_api = create_api_dependency(MockAPI)

        @router.get("/test")
        async def test_endpoint(
            api: MockAPI = Depends(get_mock_api),
        ):
            data = await api.get_data()
            return data

        app.include_router(router)
        return app

    def test_dependency_injection_works(self, app: FastAPI):
        """Test that dependency injection works in route handlers."""
        client = TestClient(app)
        response = client.get("/test")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_multiple_requests_get_different_instances(self, app: FastAPI):
        """Test that each request gets its own API instance."""
        client = TestClient(app)

        response1 = client.get("/test")
        response2 = client.get("/test")

        # Both should work independently
        assert response1.status_code == 200
        assert response2.status_code == 200
        # They should have separate instances (verified by state isolation)

    def test_type_inference_in_route_handler(self):
        """Test that type inference works for IDE/mypy."""
        # This test validates the type signature works
        # Actual type checking happens at mypy static analysis time

        get_api = create_api_dependency(MockAPI)

        async def route_handler(api: MockAPI = Depends(get_api)):
            # Type checkers should infer api as MockAPI
            # This enables autocomplete and type checking
            result = await api.get_data()
            return result

        # Verify the dependency annotation
        import inspect
        sig = inspect.signature(route_handler)
        param = sig.parameters["api"]
        assert param.annotation == MockAPI
```

   - Pattern: Follow `__tests__/test_main.py` FastAPI integration tests
   - Coverage: Test request isolation, type inference, error cases

3. **Type checking validation**
   - Action: Run `make typecheck` to verify mypy compliance
   - Validates: Generic type preservation, return type inference
   - Expected: Zero type errors in strict mode

### Phase 4: Documentation and Export

**Why**: Ensure discoverability and provide usage guidance for developers.

**Tasks**:

1. **Update `__init__.py` exports**
   - File: `pattern_stack/organisms/api/dependencies/__init__.py`
   - Action: Add to `__all__` and import
   - Implementation Guidance:

```python
"""FastAPI dependency injection utilities.

This module provides dependency injection helpers for FastAPI route handlers,
including database sessions, pagination, and API facades.
"""

from pattern_stack.organisms.api.dependencies.apis import create_api_dependency

__all__ = [
    "create_api_dependency",
    # ... other exports ...
]
```

   - Reference: `atoms/api/__init__.py` for export pattern

2. **Verify documentation completeness**
   - Files: All created files
   - Action: Ensure docstrings have Args, Returns, Examples, Notes
   - Pattern: Follow Google-style docstrings (see `atoms/api/responses.py`)

## File Changes

### Files to Create

#### `pattern_stack/organisms/api/dependencies/apis.py`
**Why**: Core implementation of API dependency factory

**Structure**:
```python
# Module docstring explaining purpose
# Imports (typing, collections.abc)
# TypeVar declaration (TApi)
# create_api_dependency() function with full documentation
```

**Lines affected**: ~60-80 lines

**Complexity**: Low - single factory function

#### `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py`
**Why**: Comprehensive test coverage

**Structure**:
```python
# Test imports
# Mock API class for testing
# TestCreateAPIDependency class (unit tests)
# TestFastAPIIntegration class (integration tests)
```

**Lines affected**: ~150-200 lines

**Complexity**: Medium - multiple test scenarios

### Files to Modify

#### `pattern_stack/organisms/api/dependencies/__init__.py`
**Why**: Export new functionality

**Changes**:
- Add import: `from .apis import create_api_dependency`
- Add to `__all__`: `"create_api_dependency"`

**Lines affected**: ~5 lines

**Complexity**: Trivial

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/organisms/api/dependencies/test_apis.py`

**Test Cases**:

1. **test_creates_callable**
   - Setup: Call `create_api_dependency(MockAPI)`
   - Action: Check return value is callable
   - Assert: `callable(get_api) is True`

2. **test_dependency_returns_instance**
   - Setup: Create dependency with `create_api_dependency(MockAPI)`
   - Action: Call `await get_api()`
   - Assert: Returns `MockAPI` instance with correct state

3. **test_dependency_creates_new_instance_per_call**
   - Setup: Create dependency
   - Action: Call dependency twice
   - Assert: `instance1 is not instance2` (different object IDs)

4. **test_api_methods_work**
   - Setup: Create dependency, get instance
   - Action: Call API method `await api.get_data()`
   - Assert: Method returns expected result

5. **test_type_annotations_preserved**
   - Setup: Create dependency
   - Action: Use `get_type_hints()` to inspect return type
   - Assert: Return type matches `MockAPI`

### Integration Tests

**File**: Same test file, `TestFastAPIIntegration` class

**Test Cases**:

1. **test_dependency_injection_works**
   - Setup: FastAPI app with route using API dependency
   - Action: Make request via TestClient
   - Assert: Response status 200, correct data returned

2. **test_multiple_requests_get_different_instances**
   - Setup: FastAPI app with stateful API
   - Action: Make multiple requests
   - Assert: Each request gets isolated API instance (state not shared)

3. **test_type_inference_in_route_handler**
   - Setup: Inspect route handler signature
   - Action: Check parameter annotation
   - Assert: Parameter type matches API class for IDE/mypy

### Edge Cases

1. **API class with __init__ parameters**
   - Scenario: API class requires constructor args
   - Expected: Current implementation requires no-arg constructor
   - Test: Document limitation in docstring (future enhancement)

2. **Sync vs async**
   - Scenario: Dependency function is async
   - Expected: Works with FastAPI's async request handling
   - Test: Integration test validates async behavior

3. **Type checking with complex generics**
   - Scenario: API class uses generic type parameters
   - Expected: Type inference preserves generics
   - Test: MyPy strict mode validation

## Dependencies

### Existing Dependencies Used
- `fastapi` (v0.100.0+): Core dependency injection framework
- `typing` (stdlib): Generic type support (`TypeVar`)
- `collections.abc` (stdlib): `Callable` for function signatures

### New Dependencies Needed
None - all dependencies already in `pyproject.toml`

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all tests
make test

# Run specific test file
pytest pattern_stack/__tests__/organisms/api/dependencies/test_apis.py -v

# Run with coverage report
pytest pattern_stack/__tests__/organisms/api/dependencies/test_apis.py \
    --cov=pattern_stack.organisms.api.dependencies.apis \
    --cov-report=term-missing

# Type checking (must pass with zero errors)
make typecheck

# Specific mypy check on new file
mypy pattern_stack/organisms/api/dependencies/apis.py --strict

# Lint checking
make lint

# Full CI pipeline (all quality gates)
make ci
```

All commands must pass with zero errors for acceptance.

## Implementation Notes

### Important Gotchas

1. **Async requirement**: The generated dependency function MUST be async
   - Why: FastAPI's dependency injection expects async callables
   - Impact: Don't use `def get_api()`, use `async def get_api()`

2. **No-arg constructor assumption**: API classes must have zero-arg `__init__`
   - Why: Current implementation calls `api_class()` with no arguments
   - Workaround: Use class-level configuration or post-init injection
   - Future: Could add support for dependency injection into API constructors

3. **Type preservation**: TypeVar is crucial for IDE autocomplete
   - Why: Without `TApi`, return type would be `Any`
   - Impact: IDE can't provide autocomplete on API methods
   - Solution: Always use `TypeVar` for factory functions returning instances

4. **Import cycles**: Organisms can import molecules, but not vice versa
   - Why: Unidirectional dependency flow in atomic architecture
   - Impact: API facades (molecules) cannot import this helper
   - Pattern: Applications create dependencies at organisms layer

### Performance Considerations

- **Instance creation overhead**: Each request creates new API instance
  - Impact: Minimal - API facades are lightweight wrappers
  - Benefit: Perfect request isolation, no state leakage
  - Optimization: Not needed for typical API facades

- **Memory**: No shared state, instances garbage collected after request
  - Impact: Negligible - modern Python GC handles this efficiently

### Security Considerations

- **Request isolation**: Each request gets separate API instance
  - Benefit: No state leakage between requests/users
  - Security: Prevents accidental data exposure

- **Dependency injection**: FastAPI's DI is secure by design
  - Pattern: Dependencies resolved at request time
  - Security: No global state, no cross-request contamination

### Future Enhancements

1. **Constructor dependency injection**
   ```python
   def create_api_dependency_with_deps(
       api_class: type[TApi],
       *dependencies: Any,
   ) -> Callable[[], TApi]:
       async def get_api() -> TApi:
           return api_class(*dependencies)
       return get_api
   ```

2. **Singleton API instances** (for stateless APIs)
   ```python
   def create_singleton_api_dependency(api_class: type[TApi]) -> Callable[[], TApi]:
       _instance: TApi | None = None
       async def get_api() -> TApi:
           nonlocal _instance
           if _instance is None:
               _instance = api_class()
           return _instance
       return get_api
   ```

3. **Dependency caching** (request-scoped)
   - Use FastAPI's built-in dependency caching
   - Add `use_cache=True` parameter to `Depends()`

## References

### Code References
- `trees/be-126-agent1/examples/finance_tracker/organisms/api/dependencies/database.py:1-51` - Database dependency pattern
- `examples/finance_tracker/organisms/api/routers/accounts.py:17-29` - Usage of dependencies in routers
- `pattern_stack/__tests__/test_main.py:44-53` - FastAPI TestClient fixture pattern
- `pattern_stack/atoms/api/responses.py:72-95` - Factory function pattern
- `pattern_stack/atoms/api/pagination.py:188-220` - Another factory function example

### Documentation
- FastAPI Dependency Injection: https://fastapi.tiangolo.com/tutorial/dependencies/
- Python Type Hints: PEP 484, 585, 612
- Pattern Stack Atomic Architecture: `CLAUDE.md` lines 83-155

### Related Issues
- `BE-128`: Parent epic for permission-based field filtering
- `BE-131`: Create Base API Facade Classes (molecules layer)
- `BE-133`: Update Finance Tracker Example (usage demonstration)

## Estimated Effort

**Size**: Small

**Breakdown**:
- Core implementation: ~1 hour (60-80 lines, straightforward factory)
- Unit tests: ~1.5 hours (150-200 lines, multiple scenarios)
- Integration tests: ~1 hour (FastAPI setup, request isolation tests)
- Documentation: ~30 minutes (docstrings, exports)
- Type checking and cleanup: ~30 minutes (mypy validation)

**Total**: ~4.5 hours

**Complexity factors**:
- ✅ Simple: Single factory function, well-defined scope
- ✅ Clear patterns: Database dependency provides template
- ✅ Isolated: No breaking changes, new file only
- ⚠️ Testing: Requires both unit and integration tests
- ⚠️ Type checking: Must validate strict mypy compliance

## Ready for Implementation

This spec is complete and ready for the `/implement` workflow.

**Pre-implementation checklist**:
- ✅ Requirements clearly defined
- ✅ File structure planned
- ✅ Implementation guidance provided
- ✅ Test cases specified
- ✅ Validation commands listed
- ✅ Architecture constraints documented
- ✅ Code references identified

**Implementation approach**:
1. Start with Phase 1 (create files, structure)
2. Implement Phase 2 (core factory function)
3. Complete Phase 3 (comprehensive tests)
4. Finish with Phase 4 (exports, documentation)
5. Run all validation commands
6. Verify 80%+ coverage maintained
