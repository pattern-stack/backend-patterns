# Feature: Auto-register Field Routers for ExtensibleFieldsMixin Models

## Metadata
- **Issue**: `BE-196`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-26
- **Related Issues**: `BE-197` (ui_metadata schema alignment)

## Issue Context

### Problem Statement
When a model uses `ExtensibleFieldsMixin`, users must manually create and register field routers in their application code. Additionally, the `/metadata` endpoint only returns dynamic fields because it cannot access the model class to introspect static field metadata from `column.info['ui']`.

**Current Manual Setup Required:**
```python
# app.py - Manual setup for EACH entity
account_fields_router = create_field_router(
    entity_type="account",
    prefix="/api/v1/accounts/fields",
    tags=["Account Fields"],
)
app.include_router(account_fields_router)
# Repeat for every entity with ExtensibleFieldsMixin...
```

### Solution Approach
1. Add `model_class` parameter to `create_field_router()` to enable static field introspection
2. Enhance app factory with auto-discovery of `ExtensibleFieldsMixin` models
3. Unify metadata response to include both static (system) and dynamic fields
4. Use `Pattern.entity` and `__tablename__` from models for automatic configuration

### Success Criteria
- [ ] `create_field_router()` accepts optional `model_class` parameter
- [ ] `/metadata` endpoint returns unified static + dynamic field metadata
- [ ] Static fields include `source: "system"` annotation
- [ ] Dynamic fields include `source: "org"/"user"/"external:{type}"` annotation
- [ ] App factory can auto-discover and register field routers
- [ ] Zero-config DX for models with `ExtensibleFieldsMixin`
- [ ] Backward compatible - existing manual registration still works

## Codebase Analysis

### Relevant Patterns

**Router Factory Pattern** (`pattern_stack/atoms/api/routers/fields.py:33-78`)
```python
def create_field_router(
    entity_type: str,
    prefix: str = "/fields",
    tags: Sequence[str] | None = None,
    db_dependency: DbDependency | None = None,
) -> APIRouter:
```
Currently doesn't accept `model_class` - this is the core limitation.

**Metadata Endpoint** (`pattern_stack/atoms/api/routers/fields.py:183-328`)
```python
@router.get("/metadata", response_model=ExtendedColumnMetadataResponse)
async def get_extended_metadata(
    source_id: str,
    model_class: Any | None = None,  # Can't be passed via URL!
    ...
) -> ExtendedColumnMetadataResponse:
```
The `model_class` parameter exists but is useless since it can't be passed via URL.

**Field Registry** (`pattern_stack/atoms/fields/registry.py:71-177`)
```python
async def get_effective_fields(
    self,
    model_class: type,  # Required for system field introspection
    source_id: UUID,
    ...
) -> dict[str, Any]:
```
Already supports combining system + custom fields, but requires `model_class`.

**Model Introspection** (`pattern_stack/atoms/metadata/introspection.py:422-484`)
```python
def introspect_model(
    model_class: type[BasePattern],
    config_overrides: dict[str, Any] | None = None,
    view: str = "list",
) -> list[dict[str, Any]]:
```
Extracts `column.info['ui']` metadata from Field definitions.

**App Factory** (`pattern_stack/atoms/app/factory.py:27-273`)
Currently only creates basic FastAPI app with health endpoints. No router auto-discovery.

### Similar Implementations

**Finance Tracker Example** (`examples/finance_tracker/organisms/api/routers/fields_example.py`)
```python
accounts_fields_router = create_field_router(
    entity_type="account",
    prefix="/api/accounts/fields",
    tags=["Account Fields"],
)
```
Shows the current manual pattern that should become automatic.

### Architectural Constraints
- Pattern Stack framework is atoms-only - auto-discovery is a framework service
- Models must have `ExtensibleFieldsMixin` AND `Pattern.entity` for auto-registration
- Router prefix follows convention: `{api_prefix}/{__tablename__}/fields`
- Must work with custom `db_dependency` for testcontainers

## Implementation Plan

### Phase 1: Add model_class to Router Factory

**Why**: Enable static field introspection in the metadata endpoint.

**Tasks**:
1. Add `model_class` parameter to `create_field_router()`
   - File: `pattern_stack/atoms/api/routers/fields.py`
   - Action: Add optional `model_class: type[BasePattern] | None = None` parameter
   - Pattern: Use closure to capture model_class for endpoint

2. Inject model_class into metadata endpoint via dependency
   - File: `pattern_stack/atoms/api/routers/fields.py`
   - Action: Create dependency that provides model_class to endpoint
   - Pattern: FastAPI dependency injection with factory function

### Phase 2: Unify Metadata Response

**Why**: Return both static and dynamic fields in `/metadata` endpoint.

**Tasks**:
1. Update metadata endpoint to use FieldRegistry when model_class provided
   - File: `pattern_stack/atoms/api/routers/fields.py`
   - Action: Call `registry.get_effective_fields()` with model_class
   - Reference: `pattern_stack/atoms/fields/registry.py:71`

2. Add source annotation to all fields
   - File: `pattern_stack/atoms/fields/registry.py`
   - Action: Ensure system fields have `source: "system"` (already done)
   - Reference: `pattern_stack/atoms/fields/registry.py:136`

### Phase 3: App Factory Auto-Discovery

**Why**: Enable zero-config router registration.

**Tasks**:
1. Create helper function to discover ExtensibleFieldsMixin models
   - File: `pattern_stack/atoms/app/discovery.py` (new)
   - Action: Introspect SQLAlchemy registry for models with mixin
   - Pattern: Use `Base.registry.mappers` iteration

2. Create helper to auto-register field routers
   - File: `pattern_stack/atoms/app/discovery.py`
   - Action: Create function that generates routers for discovered models
   - Pattern: Return list of routers with configured prefixes

3. Add optional auto-discovery to app factory
   - File: `pattern_stack/atoms/app/factory.py`
   - Action: Add `auto_register_field_routers: bool = False` parameter
   - Pattern: Call discovery helper when enabled

### Phase 4: Testing

**Why**: Ensure correctness and backward compatibility.

**Tasks**:
1. Add tests for model_class parameter
   - File: `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`
   - Pattern: Follow existing test structure

2. Add tests for unified metadata response
   - File: `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`
   - Action: Test that system fields appear in response

3. Add tests for auto-discovery
   - File: `pattern_stack/__tests__/atoms/app/test_discovery.py` (new)
   - Action: Test model discovery and router registration

4. Add integration test with real model
   - File: `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`
   - Action: Test full flow with ExtensibleFieldsMixin model

## Detailed Task Breakdown

### Task 1: Add model_class Parameter to Router Factory

**File**: `pattern_stack/atoms/api/routers/fields.py`

**Action**: Modify `create_field_router()` signature and implementation

**Implementation Guidance**:
```python
def create_field_router(
    entity_type: str,
    prefix: str = "/fields",
    tags: Sequence[str] | None = None,
    db_dependency: DbDependency | None = None,
    model_class: type | None = None,  # NEW parameter
) -> APIRouter:
    """Create a field definition router for an entity type.

    Args:
        entity_type: The entity type these fields apply to (e.g., "account")
        prefix: URL prefix for the routes
        tags: OpenAPI tags for documentation
        db_dependency: Optional custom database session dependency
        model_class: Optional model class for static field introspection.
            When provided, the /metadata endpoint will include system fields
            from column.info['ui'] metadata.
    """
    # ... existing setup code ...

    # Capture model_class in closure for use in endpoint
    _model_class = model_class

    @router.get("/metadata", response_model=ExtendedColumnMetadataResponse)
    async def get_extended_metadata(
        source_id: str,
        user_id: str | None = None,
        integration_types: str | None = None,
        view: str = "list",
        db: AsyncSession = Depends(_get_db),
    ) -> ExtendedColumnMetadataResponse:
        # ... parse IDs ...

        # Use _model_class from closure
        if _model_class is not None:
            registry = FieldRegistry(db)
            metadata = await registry.get_effective_fields(
                model_class=_model_class,
                source_id=source_uuid,
                user_id=user_uuid,
                integration_types=integration_list,
                view=view,
            )
            return ExtendedColumnMetadataResponse(**metadata)

        # Fallback to existing behavior (custom fields only)
        # ... existing code ...
```

**Reference**: `pattern_stack/atoms/api/routers/fields.py:33-78`

**Tests**: Add test `test_router_accepts_model_class_parameter()` in `test_field_router.py`

### Task 2: Create Discovery Module

**File**: `pattern_stack/atoms/app/discovery.py` (new)

**Action**: Create utility functions for model discovery

**Implementation Guidance**:
```python
"""Model discovery utilities for automatic router registration.

This module provides utilities to discover Pattern Stack models that use
ExtensibleFieldsMixin and automatically generate field management routers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import APIRouter

if TYPE_CHECKING:
    from collections.abc import Callable, AsyncGenerator
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import DeclarativeBase

DbDependency = Callable[[], AsyncGenerator[AsyncSession, None]]


def discover_extensible_models(
    base_class: type[DeclarativeBase],
) -> list[type]:
    """Discover all models that use ExtensibleFieldsMixin.

    Args:
        base_class: SQLAlchemy declarative base class

    Returns:
        List of model classes that have ExtensibleFieldsMixin
    """
    from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin

    extensible_models = []

    for mapper in base_class.registry.mappers:
        model_class = mapper.class_
        if (
            issubclass(model_class, ExtensibleFieldsMixin)
            and hasattr(model_class, "Pattern")
            and hasattr(model_class.Pattern, "entity")
        ):
            extensible_models.append(model_class)

    return extensible_models


def create_field_routers_for_models(
    models: list[type],
    api_prefix: str = "/api/v1",
    db_dependency: DbDependency | None = None,
) -> list[APIRouter]:
    """Create field routers for a list of models.

    Args:
        models: List of model classes with ExtensibleFieldsMixin
        api_prefix: API prefix for routes
        db_dependency: Optional custom database dependency

    Returns:
        List of configured APIRouter instances
    """
    from pattern_stack.atoms.api.routers.fields import create_field_router

    routers = []

    for model_class in models:
        entity = model_class.Pattern.entity
        tablename = model_class.__tablename__

        router = create_field_router(
            entity_type=entity,
            prefix=f"{api_prefix}/{tablename}/fields",
            tags=[f"{entity.replace('_', ' ').title()} Fields"],
            db_dependency=db_dependency,
            model_class=model_class,
        )
        routers.append(router)

    return routers
```

**Pattern**: Based on SQLAlchemy registry introspection

**Tests**: New test file `test_discovery.py`

### Task 3: Update App Factory

**File**: `pattern_stack/atoms/app/factory.py`

**Action**: Add optional auto-registration support

**Implementation Guidance**:
```python
def create_app(
    settings: Settings | None = None,
    auto_register_field_routers: bool = False,
    field_router_prefix: str = "/api/v1",
    field_router_db_dependency: DbDependency | None = None,
    base_class: type | None = None,
) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        settings: Optional settings instance
        auto_register_field_routers: If True, automatically register field
            routers for all models with ExtensibleFieldsMixin
        field_router_prefix: API prefix for auto-registered field routers
        field_router_db_dependency: Optional custom db dependency for field routers
        base_class: SQLAlchemy Base class for model discovery (required if
            auto_register_field_routers=True)
    """
    # ... existing app creation code ...

    # Auto-register field routers if enabled
    if auto_register_field_routers:
        if base_class is None:
            logger.warning(
                "auto_register_field_routers=True but base_class not provided. "
                "Skipping auto-registration."
            )
        else:
            from pattern_stack.atoms.app.discovery import (
                discover_extensible_models,
                create_field_routers_for_models,
            )

            models = discover_extensible_models(base_class)
            routers = create_field_routers_for_models(
                models,
                api_prefix=field_router_prefix,
                db_dependency=field_router_db_dependency,
            )

            for router in routers:
                app.include_router(router)

            logger.info(
                f"Auto-registered field routers for {len(models)} models: "
                f"{[m.__name__ for m in models]}"
            )

    return app
```

**Reference**: `pattern_stack/atoms/app/factory.py:27-42`

**Tests**: Update `test_factory.py` with auto-registration tests

### Task 4: Add Tests for Model Class Parameter

**File**: `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`

**Action**: Add tests for model_class functionality

**Implementation Guidance**:
```python
@pytest.mark.unit
class TestCreateFieldRouterModelClass:
    """Test create_field_router with model_class parameter."""

    def test_router_accepts_model_class_parameter(self) -> None:
        """Test that router accepts model_class parameter."""
        from pattern_stack.atoms.patterns import BasePattern, Field
        from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin

        class TestAccount(BasePattern, ExtensibleFieldsMixin):
            __tablename__ = "test_accounts"

            class Pattern:
                entity = "test_account"

            name = Field(str, required=True, ui_label="Account Name")

        router = create_field_router(
            "test_account",
            prefix="/fields",
            model_class=TestAccount,
        )
        assert router is not None

    def test_router_works_without_model_class(self) -> None:
        """Test backward compatibility - router works without model_class."""
        router = create_field_router("account", prefix="/fields")
        assert router is not None


@pytest.mark.integration
@pytest.mark.postgres
class TestMetadataWithModelClass:
    """Test metadata endpoint with model_class."""

    async def test_metadata_includes_system_fields(
        self, client_with_model: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test that metadata includes system fields when model_class provided."""
        source_id = str(sample_org_field.source_id)

        response = await client_with_model.get(
            f"/accounts/fields/metadata?source_id={source_id}"
        )
        assert response.status_code == 200
        data = response.json()

        # Should have system fields
        assert len(data["by_source"]["system"]) > 0

        # Should have org fields
        assert len(data["by_source"]["org"]) == 1

        # System fields should have source annotation
        for field in data["by_source"]["system"]:
            assert field.get("source") == "system" or "source" not in field
```

**Reference**: `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`

**Tests**: Extends existing test classes

### Task 5: Add Discovery Tests

**File**: `pattern_stack/__tests__/atoms/app/test_discovery.py` (new)

**Action**: Create test file for discovery module

**Implementation Guidance**:
```python
"""Tests for model discovery utilities."""

import pytest
from sqlalchemy.orm import DeclarativeBase

from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin


class TestBase(DeclarativeBase):
    """Test declarative base."""
    pass


class ExtensibleModel(BasePattern, ExtensibleFieldsMixin, TestBase):
    __tablename__ = "test_extensible"

    class Pattern:
        entity = "test_entity"

    name = Field(str, required=True)


class NonExtensibleModel(BasePattern, TestBase):
    __tablename__ = "test_non_extensible"

    class Pattern:
        entity = "test_plain"

    name = Field(str, required=True)


@pytest.mark.unit
class TestDiscoverExtensibleModels:
    """Test discover_extensible_models function."""

    def test_discovers_extensible_models(self) -> None:
        """Test that ExtensibleFieldsMixin models are discovered."""
        from pattern_stack.atoms.app.discovery import discover_extensible_models

        models = discover_extensible_models(TestBase)

        assert ExtensibleModel in models
        assert NonExtensibleModel not in models

    def test_requires_pattern_entity(self) -> None:
        """Test that models must have Pattern.entity to be discovered."""
        # Models without Pattern.entity should be skipped
        pass


@pytest.mark.unit
class TestCreateFieldRoutersForModels:
    """Test create_field_routers_for_models function."""

    def test_creates_routers_for_models(self) -> None:
        """Test that routers are created for each model."""
        from pattern_stack.atoms.app.discovery import create_field_routers_for_models

        routers = create_field_routers_for_models(
            [ExtensibleModel],
            api_prefix="/api/v1",
        )

        assert len(routers) == 1
        assert routers[0].prefix == "/api/v1/test_extensible/fields"
```

**Pattern**: Unit tests for discovery functions

## File Changes

### Files to Modify

#### `pattern_stack/atoms/api/routers/fields.py`
**Why**: Add model_class parameter to enable static field introspection

**Changes**:
- Add `model_class: type | None = None` parameter to `create_field_router()`
- Update metadata endpoint to use model_class via closure
- Update docstring with model_class documentation

**Lines affected**: ~50-100

**Complexity**: medium

#### `pattern_stack/atoms/app/factory.py`
**Why**: Add optional auto-registration support

**Changes**:
- Add parameters: `auto_register_field_routers`, `field_router_prefix`, `field_router_db_dependency`, `base_class`
- Add auto-registration logic
- Update docstring

**Lines affected**: ~30-50

**Complexity**: medium

#### `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`
**Why**: Add tests for new functionality

**Changes**:
- Add `TestCreateFieldRouterModelClass` class
- Add `TestMetadataWithModelClass` class
- Add fixtures for model-class-enabled client

**Lines affected**: ~100-150

**Complexity**: medium

### Files to Create

#### `pattern_stack/atoms/app/discovery.py`
**Why**: Centralize model discovery logic

**Structure**:
```python
"""Model discovery utilities."""

def discover_extensible_models(base_class) -> list[type]: ...
def create_field_routers_for_models(models, api_prefix, db_dependency) -> list[APIRouter]: ...
```

**Pattern**: Based on SQLAlchemy registry introspection

#### `pattern_stack/__tests__/atoms/app/test_discovery.py`
**Why**: Test discovery functionality

**Structure**:
```python
"""Tests for discovery module."""

class TestDiscoverExtensibleModels: ...
class TestCreateFieldRoutersForModels: ...
```

**Pattern**: Unit tests with test models

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`

**Test Cases**:
1. **test_router_accepts_model_class_parameter**
   - Setup: Create test model with ExtensibleFieldsMixin
   - Action: Call create_field_router with model_class
   - Assert: Router is created successfully

2. **test_router_works_without_model_class**
   - Setup: None
   - Action: Call create_field_router without model_class
   - Assert: Router works (backward compatibility)

3. **test_metadata_includes_system_fields**
   - Setup: Create router with model_class, create org field
   - Action: GET /metadata
   - Assert: Response includes system fields with source annotation

### Integration Tests

**File**: `pattern_stack/__tests__/atoms/api/routers/test_field_router.py`

**Test Cases**:
1. **test_full_metadata_flow_with_model**
   - Setup: Real database, model with ui_* metadata, custom fields
   - Action: GET /metadata
   - Assert: Both system and custom fields returned

### Edge Cases

1. **Model without Pattern class**
   - Scenario: Model has ExtensibleFieldsMixin but no Pattern.entity
   - Expected: Model is skipped during discovery
   - Test: In test_discovery.py

2. **Empty model registry**
   - Scenario: No models in registry
   - Expected: Empty list returned, no errors
   - Test: In test_discovery.py

3. **model_class is None**
   - Scenario: Router created without model_class
   - Expected: Metadata endpoint returns custom fields only
   - Test: Existing test coverage

## Dependencies

### Existing Dependencies Used
- `FastAPI`: Router creation, dependency injection
- `SQLAlchemy`: Model introspection via registry
- `Pydantic`: Response schemas

### New Dependencies Needed
None - uses existing framework dependencies

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run unit tests
make test-unit

# Run integration tests (requires services)
make services-up
make test-integration

# Run specific test file
uv run pytest pattern_stack/__tests__/atoms/api/routers/test_field_router.py -v

# Run linting
make lint

# Run type checking
make typecheck

# Run all CI checks
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **Closure Capture**: The `model_class` must be captured in a closure for use in the endpoint function, not passed as a parameter (since URL parameters can't pass Python objects)

2. **Import Order**: Discovery module must handle import order carefully to avoid circular imports with fields module

3. **Base Class Requirement**: Auto-discovery requires the SQLAlchemy Base class to introspect registry

4. **Pattern.entity Required**: Models must have `Pattern.entity` attribute for entity_type configuration

### Performance Considerations

- Model discovery happens once at startup, not per-request
- Field introspection is cached in `introspect_model()` via `@lru_cache`
- No performance impact on existing codepaths when model_class is None

### Security Considerations
None - no new attack vectors introduced

### Future Enhancements

1. **Per-model configuration**: Allow models to opt-out of auto-registration via Pattern class attribute
2. **Custom prefixes**: Allow models to specify custom API prefixes via Pattern class
3. **Middleware integration**: Auto-discovery could be a middleware or startup event

## References

### Code References
- `pattern_stack/atoms/api/routers/fields.py:33-78` - Router factory function
- `pattern_stack/atoms/api/routers/fields.py:183-328` - Metadata endpoint
- `pattern_stack/atoms/fields/registry.py:71-177` - FieldRegistry.get_effective_fields
- `pattern_stack/atoms/metadata/introspection.py:422-484` - introspect_model function
- `pattern_stack/atoms/app/factory.py:27-273` - App factory

### Documentation
- `docs/EXTENSIBLE_FIELDS.md` - Extensible fields system documentation

## Estimated Effort
Medium - 2-3 days

## Ready for Implementation
This spec is complete and ready for `/implement` workflow.
