# Feature: Restructure Pattern Stack - Remove Non-Framework Code and Formalize App Factory

## Metadata
- **Issue**: `BE-126`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-07
- **Session**: `2025-11-07_generate-spec_be-126_d30a88`

## Issue Context

### Problem Statement
Pattern Stack's framework scope is unclear, causing confusion about what code is framework vs example code. The project currently ships with `features/`, `molecules/`, and `organisms/` layers that contain example implementations (auth, users, entities, APIs), not framework code. This creates:

1. **User Confusion**: Developers don't know what to import from the framework
2. **Type Errors**: 27 mypy errors in non-framework code (features/molecules services)
3. **Maintenance Burden**: Example code mixed with framework code
4. **Unclear Boundaries**: No clear separation between framework building blocks and application code
5. **Mislocated Code**: App factory (`main.py`) at wrong location in framework structure

### Solution Approach
Define Pattern Stack's framework boundary as **atoms/ only**, with users building their own features/molecules/organisms in their applications. This requires:

1. **Restructure App Factory**: Move `pattern_stack/main.py` → `pattern_stack/atoms/app/` module
2. **Delete Non-Framework Code**: Remove features/, molecules/, organisms/ directories
3. **Update Architecture Validator**: Support atoms-only framework while remaining extensible for user projects
4. **Update Documentation**: Clarify framework scope throughout all docs
5. **Preserve Example**: Ensure `examples/finance_tracker/` demonstrates the correct pattern

### Success Criteria
- `pattern_stack/atoms/app/` module exists with clean `create_app()` API
- `pattern_stack/main.py` deleted
- Non-framework layers deleted: features/, molecules/, organisms/
- All framework tests pass (80%+ coverage maintained)
- `examples/finance_tracker` runs successfully with updated imports
- CLAUDE.md and README.md reflect atoms-only architecture
- Mypy errors in framework code reduced to ~0 (currently 27 in non-framework code)
- Architecture validator updated to support atoms-only framework

## Codebase Analysis

### Relevant Patterns

**Pattern 1: Atoms Module Organization** (from `atoms/cache/`, `atoms/security/`)
- Clean `__init__.py` exports only public API
- Implementation in focused modules (factory.py, base.py, etc.)
- Clear docstrings explaining module purpose
- Type-safe with full type hints
- `__all__` explicitly lists public exports

**Pattern 2: Factory Pattern** (from `atoms/cache/factory.py`)
- Singleton pattern with `get_cache()` function
- `reset_cache()` helper for testing
- Configuration loaded from settings
- Lazy initialization

**Pattern 3: Health Endpoints** (from `pattern_stack/main.py:241-351`)
- Simple `/health` endpoint returning status + version
- Complex `/ready` endpoint checking database, cache, dependencies
- 503 status code when not ready
- Timeout protection on database checks

**Pattern 4: Middleware Registration** (from `pattern_stack/main.py:113-161`)
- CORS middleware configured from settings
- Custom LoggingMiddleware for request tracking
- Request ID generation and propagation

### Similar Implementations

**Reference: `examples/finance_tracker/organisms/api/app.py`**
- Shows how users currently create minimal apps (25 lines)
- Uses simple `FastAPI(...)` initialization
- Custom lifespan manager
- Includes routers after app creation
- **Should be updated** to demonstrate using framework's `create_app()`

**Reference: `pattern_stack/atoms/cache/__init__.py`**
- Excellent example of clean module structure
- Public API clearly defined
- Convenience functions for common operations
- Type-safe exports

### Architectural Constraints

1. **Unidirectional Dependencies**: Must preserve atoms-only imports (no cross-layer dependencies after restructure)
2. **Module Discovery**: AtomicLoader must continue supporting features/molecules/organisms for USER projects
3. **Test Coverage**: Must maintain 80% minimum coverage requirement
4. **Type Safety**: All code must pass mypy strict type checking
5. **Backward Compatibility**: Breaking change - document migration path for users

## Implementation Plan

### Phase 1: Create atoms/app/ Module (Foundation)

**Why**: Establish the new home for the app factory before deleting old code. This ensures we have a working replacement before removing `main.py`.

**Tasks**:

1. **Create atoms/app/ directory structure**
   - Create: `pattern_stack/atoms/app/__init__.py`
   - Create: `pattern_stack/atoms/app/factory.py`
   - Create: `pattern_stack/atoms/app/lifecycle.py`
   - Create: `pattern_stack/atoms/app/middleware.py`

2. **Extract create_app() to factory.py**
   - File: `pattern_stack/atoms/app/factory.py`
   - Copy: `create_app()` function from main.py:87-353
   - Preserve: All exception handlers, health endpoints, middleware setup
   - Update: Import paths to use atoms.app modules

3. **Extract lifespan() to lifecycle.py**
   - File: `pattern_stack/atoms/app/lifecycle.py`
   - Copy: `lifespan()` function from main.py:34-84
   - **CRITICAL**: Remove lines 57-59 (features/molecules/organisms module checks)
   - Keep: Only atoms module checks (lines 51-56, 60)

4. **Extract LoggingMiddleware to middleware.py**
   - File: `pattern_stack/atoms/app/middleware.py`
   - Copy: LoggingMiddleware class from main.py:124-159
   - Import: Required dependencies (BaseHTTPMiddleware, uuid, time, logging)

5. **Create clean public API**
   - File: `pattern_stack/atoms/app/__init__.py`
   - Export: `create_app` from factory
   - Export: `lifespan` from lifecycle (optional - users may not need direct access)
   - Docstring: Explain module purpose and public API

### Phase 2: Update Tests (Integration)

**Why**: Update tests to use new import path before deleting old code. This validates the restructure works correctly.

**Tasks**:

1. **Update test_main.py imports**
   - File: `pattern_stack/__tests__/test_main.py` (813 lines)
   - Change: `from pattern_stack.main import create_app` → `from pattern_stack.atoms.app import create_app`
   - Verify: All 813 lines of tests still pass

2. **Remove tests expecting non-framework modules**
   - File: `pattern_stack/__tests__/test_main.py`
   - Find: Tests checking for features/molecules/organisms module availability
   - Update: Remove or modify these expectations
   - Reference: Lifespan tests around module checking

3. **Run framework tests**
   - Command: `make test`
   - Verify: All tests pass with new imports
   - Check: 80%+ coverage maintained

### Phase 3: Delete Non-Framework Code (Core Implementation)

**Why**: Remove example code from framework now that app factory is relocated and tests are updated.

**Tasks**:

1. **Delete features/ directory**
   - Remove: `pattern_stack/features/` (244K, 16 files)
   - Includes: auth/, users/ features with models, services, schemas

2. **Delete molecules/ directory**
   - Remove: `pattern_stack/molecules/` (144K, 6 files)
   - Includes: apis/, entities/ with user-related code

3. **Delete organisms/ directory**
   - Remove: `pattern_stack/organisms/` (60K, 7 files)
   - Includes: api/dependencies/, cli/ with validation

4. **Delete test directories**
   - Remove: `pattern_stack/__tests__/features/` (14 test files)
   - Remove: `pattern_stack/__tests__/molecules/` (5 test files)
   - Remove: `pattern_stack/__tests__/organisms/` (6 test files)
   - Total: 25 test files

5. **Delete main.py**
   - Remove: `pattern_stack/main.py` (357 lines)
   - Replaced by: `pattern_stack/atoms/app/`

6. **Verify clean deletion**
   - Command: `make test`
   - Expected: Tests pass (some removed with deleted code)
   - Command: `make typecheck`
   - Expected: Mypy errors drop from 27 to ~0-3

### Phase 4: Update Core Framework (Critical Updates)

**Why**: Update validator and types to support atoms-only framework while remaining extensible for user projects.

**Tasks**:

1. **Update ArchitectureValidator**
   - File: `pattern_stack/core/validator.py`
   - Change: Make `LAYER_HIERARCHY` configurable (lines 27-32)
   - Approach: Support both atoms-only (framework) and full 4-layer (user apps)
   - Preserve: All validation logic for features/molecules/organisms (user code needs this)

2. **Update LayerType enum (if needed)**
   - File: `pattern_stack/core/types.py`
   - Keep: All layer types (ATOMS, FEATURES, MOLECULES, ORGANISMS)
   - Reason: User applications still use these types

3. **Update validator tests**
   - File: `pattern_stack/__tests__/core/test_validator.py`
   - Update: Tests expecting features/molecules/organisms in framework
   - Add: Tests for atoms-only validation mode
   - File: `pattern_stack/__tests__/core/test_validator_extended.py`
   - Update: Extended validation tests

### Phase 5: Update Documentation (Critical Communication)

**Why**: Ensure users understand the new framework boundary and migration path.

**Tasks**:

1. **Update CLAUDE.md**
   - File: `CLAUDE.md`
   - Remove: Features/Molecules/Organisms layer descriptions (lines describing 4 layers)
   - Add: Atoms-only framework architecture
   - Update: Import examples to use `atoms.app.create_app`
   - Add: Migration section for old imports

2. **Update README.md**
   - File: `README.md`
   - Update: Architecture overview section
   - Remove: 4-layer architecture diagram
   - Add: Atoms-only framework + user app layers diagram
   - Clarify: Framework provides building blocks, users create layers

3. **Update .claude/config/project-config.md**
   - File: `.claude/config/project-config.md`
   - Update: Project overview
   - Document: New atoms/app/ module

4. **Update architecture docs**
   - File: `.claude/ai-docs/architecture.md`
   - File: `.claude/ai-docs/patternstack-2.5.md`
   - File: `.claude/docs/patterns/pattern-stack-framework-architecture-v2.md`
   - Update: All references to framework layers
   - Clarify: Atoms = framework, features/molecules/organisms = user code

5. **Update development guides**
   - File: `docs/AI-AGENT-GUIDE.md`
   - File: `CODEGEN_STANDARDS.md`
   - File: `AGENTS.md`
   - Update: Code generation examples
   - Remove: References to framework features/molecules/organisms

6. **Create MIGRATION.md**
   - File: `docs/MIGRATION-BE-126.md`
   - Document: Breaking changes in this restructure
   - Provide: Old import → new import mapping
   - Guide: How to migrate features/molecules/organisms to user apps

### Phase 6: Update Finance Tracker Example (Validation)

**Why**: Ensure the reference implementation demonstrates the correct pattern.

**Tasks**:

1. **Update finance tracker app.py**
   - File: `examples/finance_tracker/organisms/api/app.py`
   - Consider: Using `create_app()` from `atoms.app` (if beneficial)
   - Alternative: Keep current simple pattern (shows users don't NEED framework factory)
   - Update: Any imports from deleted framework layers

2. **Verify finance tracker works**
   - Command: Start finance tracker demo
   - Verify: All endpoints functional
   - Check: No import errors from deleted code

### Phase 7: Final Validation (Quality Gates)

**Why**: Ensure all changes meet quality standards before completion.

**Tasks**:

1. **Run full test suite**
   - Command: `make test`
   - Required: All tests pass
   - Required: 80%+ coverage maintained

2. **Run type checking**
   - Command: `make typecheck`
   - Required: 0 mypy errors in framework code (down from 27)
   - Allow: Errors in examples/ if user code

3. **Run linting**
   - Command: `make lint`
   - Required: 0 linting errors

4. **Run architecture validation**
   - Command: `make validate`
   - Required: No architecture violations
   - Check: Atoms-only validation mode works

5. **Verify package structure**
   - Command: `tree pattern_stack/ -L 2`
   - Verify: Only atoms/, core/, testing/ exist (no features/molecules/organisms)

## Detailed Task Breakdown

### Task 1: Create atoms/app/__init__.py

**File**: `pattern_stack/atoms/app/__init__.py`

**Action**: Create new file with clean public API

**Implementation Guidance**:
```python
"""Application factory for Pattern Stack framework.

This module provides a pre-configured FastAPI application factory with:
- CORS middleware
- Request logging with request ID tracking
- Exception handlers for common errors
- Health and readiness endpoints
- Settings injection

Public API:
- create_app(): Create FastAPI application with standard configuration
"""

from pattern_stack.atoms.app.factory import create_app

__all__ = [
    "create_app",
]
```

**Pattern**: Based on `pattern_stack/atoms/cache/__init__.py`

**Tests**: Import test in test_main.py

---

### Task 2: Create atoms/app/factory.py

**File**: `pattern_stack/atoms/app/factory.py`

**Action**: Extract create_app() from main.py with all features intact

**Implementation Guidance**:
```python
"""FastAPI application factory for Pattern Stack."""

import asyncio
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy import text

from pattern_stack.atoms.api.exceptions import (
    APIException,
    handle_api_exception,
    handle_pydantic_validation_error,
    handle_unexpected_error,
)
from pattern_stack.atoms.app.lifecycle import lifespan
from pattern_stack.atoms.app.middleware import LoggingMiddleware
from pattern_stack.atoms.config.settings import Settings, get_settings
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        settings: Optional settings instance. If not provided, uses default settings.

    Returns:
        Configured FastAPI application instance with:
        - CORS middleware
        - Request logging middleware
        - Exception handlers
        - Health and readiness endpoints
    """
    # Copy implementation from main.py:87-353
    # Include:
    # - FastAPI app creation (lines 96-110)
    # - CORS middleware (lines 113-119)
    # - LoggingMiddleware (line 161)
    # - Exception handlers (lines 164-238)
    # - Health endpoint (lines 241-252)
    # - Ready endpoint (lines 255-351)

    if settings is None:
        settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # Store settings in app state
    app.state.settings = settings

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_allow_origins(),
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )

    # Add logging middleware
    app.add_middleware(LoggingMiddleware)

    # Register exception handlers
    # ... (copy from main.py:164-238)

    # Register health endpoints
    # ... (copy from main.py:241-351)

    return app
```

**Reference**: `pattern_stack/main.py:87-353`

**Lines affected**: ~270 lines (copy from main.py)

**Complexity**: Medium (mostly copy-paste, ensure all imports updated)

**Tests**: All tests in `test_main.py` that test `create_app()`

---

### Task 3: Create atoms/app/lifecycle.py

**File**: `pattern_stack/atoms/app/lifecycle.py`

**Action**: Extract lifespan() from main.py and remove non-framework module checks

**Implementation Guidance**:
```python
"""Application lifecycle management for Pattern Stack."""

import importlib.util
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application lifecycle with startup and shutdown events.

    This context manager handles application initialization and cleanup,
    replacing the deprecated @app.on_event decorators.
    """
    # Get settings from app state
    settings = app.state.settings

    # Startup
    logger.info(
        f"Application startup initiated - {settings.APP_NAME} v{settings.APP_VERSION}"
    )

    # Cache module availability check at startup for performance
    # CRITICAL: Only check atoms modules (framework code)
    modules_to_check = [
        "pattern_stack.atoms",
        "pattern_stack.atoms.api",
        "pattern_stack.atoms.config",
        "pattern_stack.atoms.data",
        "pattern_stack.atoms.security",
        "pattern_stack.atoms.validators",
        # REMOVED: features, molecules, organisms (not framework code)
    ]

    try:
        for module_name in modules_to_check:
            spec = importlib.util.find_spec(module_name)
            if spec is None:
                raise ImportError(f"Module {module_name} not found")
        app.state.modules_available = True
        logger.info("All Pattern Stack modules verified")
    except ImportError as e:
        logger.warning(f"Module verification failed during startup: {e}")
        app.state.modules_available = False

    logger.info("Application startup complete")

    # Yield control to the application
    yield

    # Shutdown
    logger.info("Application shutdown initiated")
    # Perform any cleanup tasks here
    logger.info("Application shutdown complete")
```

**Reference**: `pattern_stack/main.py:34-84`

**CRITICAL CHANGE**: Remove lines 57-59 (features/molecules/organisms checks)

**Lines affected**: ~60 lines

**Complexity**: Low (copy-paste with deletion)

**Tests**: Lifespan tests in test_main.py

---

### Task 4: Create atoms/app/middleware.py

**File**: `pattern_stack/atoms/app/middleware.py`

**Action**: Extract LoggingMiddleware class from main.py

**Implementation Guidance**:
```python
"""Custom middleware for Pattern Stack FastAPI applications."""

import time
import uuid
from typing import Any

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for request/response logging and request ID tracking.

    This middleware:
    - Generates unique request ID for each request
    - Stores request ID in request state
    - Logs request start with method and path
    - Logs request completion with status code and duration
    - Adds request ID to response headers (X-Request-ID)
    """

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        """Process request and add logging."""
        # Generate unique request ID
        request_id = str(uuid.uuid4())

        # Store request ID in request state for use in logs
        request.state.request_id = request_id

        # Log the request
        start_time = time.time()
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={"request_id": request_id},
        )

        # Process the request
        response = await call_next(request)

        # Calculate request duration
        duration = time.time() - start_time

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        # Log the response
        logger.info(
            f"Request completed: {request.method} {request.url.path} - "
            f"Status: {response.status_code} - Duration: {duration:.3f}s",
            extra={"request_id": request_id},
        )

        return response
```

**Reference**: `pattern_stack/main.py:124-159`

**Lines affected**: ~60 lines

**Complexity**: Low (clean extraction)

**Tests**: Middleware tests in test_main.py

---

### Task 5: Update test_main.py Imports

**File**: `pattern_stack/__tests__/test_main.py`

**Action**: Change import to use new atoms.app module

**Implementation Guidance**:
```python
# OLD:
from pattern_stack.main import create_app

# NEW:
from pattern_stack.atoms.app import create_app
```

**Lines affected**: ~1-2 lines

**Complexity**: Low (simple import change)

**Tests**: Run `make test` to verify all tests still pass

---

### Task 6: Delete Non-Framework Directories

**Files to Delete**:
- `pattern_stack/features/`
- `pattern_stack/molecules/`
- `pattern_stack/organisms/`
- `pattern_stack/__tests__/features/`
- `pattern_stack/__tests__/molecules/`
- `pattern_stack/__tests__/organisms/`
- `pattern_stack/main.py`

**Action**: Use `git rm -r` to delete directories and file

**Implementation Guidance**:
```bash
# Delete source directories
git rm -r pattern_stack/features
git rm -r pattern_stack/molecules
git rm -r pattern_stack/organisms

# Delete test directories
git rm -r pattern_stack/__tests__/features
git rm -r pattern_stack/__tests__/molecules
git rm -r pattern_stack/__tests__/organisms

# Delete main.py (replaced by atoms/app/)
git rm pattern_stack/main.py

# Verify clean state
git status
```

**Complexity**: Low (mechanical deletion)

**Tests**: Run `make test` after deletion to ensure no broken imports

---

### Task 7: Update ArchitectureValidator

**File**: `pattern_stack/core/validator.py`

**Action**: Make layer hierarchy configurable to support both framework and user projects

**Implementation Guidance**:
```python
class ArchitectureValidator:
    """Validator for Atomic Architecture rules.

    Supports both:
    - Atoms-only framework validation
    - Full 4-layer user application validation
    """

    # Default hierarchy includes all layers (for user apps)
    LAYER_HIERARCHY: ClassVar[list[str]] = [
        LayerType.ATOMS.value,
        LayerType.FEATURES.value,
        LayerType.MOLECULES.value,
        LayerType.ORGANISMS.value,
    ]

    def __init__(self, layers: list[str] | None = None) -> None:
        """Initialize validator.

        Args:
            layers: Optional custom layer hierarchy. If None, uses default.
                    For framework validation, use: ["atoms"]
        """
        self._cache: dict[str, Any] = {}
        self._layers = layers or self.LAYER_HIERARCHY

    # Update methods to use self._layers instead of self.LAYER_HIERARCHY
```

**Alternative**: Keep validator unchanged (it's for user projects, not framework validation)

**Lines affected**: ~10-20 lines

**Complexity**: Low to Medium (design decision needed)

**Tests**: Update `test_validator.py` to test both modes

---

### Task 8: Update CLAUDE.md Documentation

**File**: `CLAUDE.md`

**Action**: Remove 4-layer architecture, document atoms-only framework

**Implementation Guidance**:

Replace architecture section:

```markdown
## Architecture

Pattern Stack is an atoms-only framework implementing Atomic Architecture principles.

### Framework Structure (atoms/ only)

Pattern Stack provides building blocks in the `atoms/` layer:

**1. Atoms Layer** (`pattern_stack/atoms/`)
Foundation building blocks - domain-agnostic utilities:
- `app/`: Application factory (create_app, lifespan, middleware)
- `api/`: API utilities (exceptions, pagination, responses)
- `cache/`: Caching subsystem (memory/Redis backends)
- `config/`: Application configuration
- `data/`: Database layer (SQLAlchemy base, sessions, mixins)
- `patterns/`: Pattern base classes (BasePattern, CatalogPattern, etc.)
- `security/`: Authentication, JWT, hashing
- `shared/`: Core dependencies (events, logging, config)
- `validators/`: Reusable field validators

### User Application Structure

Users build their own features/molecules/organisms in their applications:

**2. Features Layer** (user code)
Data services - CRUD operations for specific models
- Each feature handles ONE model/table
- Services contain pure data operations

**3. Molecules Layer** (user code)
Domain entities & orchestration - compose services into business objects
- `entities/`: Domain objects composing multiple services
- `apis/`: Permission facades for entities

**4. Organisms Layer** (user code)
User interfaces - expose functionality through protocols
- `api/`: HTTP APIs (FastAPI)
- `cli/`: Command-line interfaces

### Creating Applications

```python
from pattern_stack.atoms.app import create_app
from my_app.config import get_settings

# Create pre-configured FastAPI app
app = create_app(get_settings())

# Add your routes
from my_app.organisms.api import routers
app.include_router(routers.users)
```

See `examples/finance_tracker/` for complete reference implementation.
```

**Lines affected**: ~50-100 lines (architecture section)

**Complexity**: Medium (rewrite documentation)

**Tests**: Manual review of documentation

---

## File Changes

### Files to Create

#### `pattern_stack/atoms/app/__init__.py`
**Why**: Public API for app factory module

**Structure**:
```python
"""Application factory for Pattern Stack framework."""

from pattern_stack.atoms.app.factory import create_app

__all__ = ["create_app"]
```

**Lines**: ~10 lines

**Complexity**: Low

**Pattern**: Based on atoms/cache/__init__.py

---

#### `pattern_stack/atoms/app/factory.py`
**Why**: Contains create_app() function with all FastAPI configuration

**Structure**: Copy from main.py:87-353 with updated imports

**Lines**: ~270 lines

**Complexity**: Medium (ensure all imports correct)

---

#### `pattern_stack/atoms/app/lifecycle.py`
**Why**: Application lifecycle management

**Structure**: Copy from main.py:34-84, remove lines 57-59

**Lines**: ~60 lines

**Complexity**: Low

**Critical**: Remove features/molecules/organisms module checks

---

#### `pattern_stack/atoms/app/middleware.py`
**Why**: Custom middleware classes

**Structure**: Copy LoggingMiddleware from main.py:124-159

**Lines**: ~60 lines

**Complexity**: Low

---

#### `docs/MIGRATION-BE-126.md`
**Why**: Guide users through breaking changes

**Structure**:
```markdown
# Migration Guide: BE-126 Restructure

## Breaking Changes

### Framework Scope Changed
Pattern Stack framework now contains only `atoms/` layer.

### Import Changes

**Old (deprecated):**
```python
from pattern_stack.main import create_app
from pattern_stack.features.users import UserService
from pattern_stack.molecules.entities import UserEntity
```

**New:**
```python
from pattern_stack.atoms.app import create_app

# Build features/molecules in YOUR app:
from my_app.features.users import UserService
from my_app.molecules.entities import UserEntity
```

### Migration Steps

1. Copy deleted features/molecules/organisms to your app
2. Update imports to use your app's modules
3. Use framework's create_app() or create your own
4. Follow finance_tracker example for reference
```

**Lines**: ~100 lines

**Complexity**: Low (documentation)

---

### Files to Modify

#### `pattern_stack/__tests__/test_main.py`
**Why**: Update import path for create_app

**Changes**:
- Change import from `pattern_stack.main` to `pattern_stack.atoms.app`
- Remove tests expecting features/molecules/organisms modules
- Update lifespan module check tests

**Lines affected**: ~5-10 lines

**Complexity**: Low

---

#### `pattern_stack/core/validator.py`
**Why**: Support atoms-only framework validation

**Changes**:
- Make `LAYER_HIERARCHY` configurable via __init__
- Update methods to use instance variable instead of class variable
- Preserve all validation logic (user apps still need it)

**Lines affected**: ~10-20 lines

**Complexity**: Medium

---

#### `CLAUDE.md`
**Why**: Document new architecture

**Changes**:
- Remove 4-layer architecture description
- Document atoms-only framework
- Update import examples
- Add user application structure section

**Lines affected**: ~50-100 lines

**Complexity**: Medium

---

#### `README.md`
**Why**: Update project overview

**Changes**:
- Update architecture section
- Clarify framework scope
- Update quick start examples

**Lines affected**: ~30-50 lines

**Complexity**: Low

---

### Files to Delete
- `pattern_stack/features/` (244K, 16 files)
- `pattern_stack/molecules/` (144K, 6 files)
- `pattern_stack/organisms/` (60K, 7 files)
- `pattern_stack/__tests__/features/` (14 test files)
- `pattern_stack/__tests__/molecules/` (5 test files)
- `pattern_stack/__tests__/organisms/` (6 test files)
- `pattern_stack/main.py` (357 lines)

**Total**: 54 files (~450K)

---

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/test_main.py`

**Test Cases** (existing, need import update):

1. **test_create_app_basic**
   - Setup: No settings
   - Action: Call create_app()
   - Assert: Returns FastAPI instance with settings in state

2. **test_create_app_with_custom_settings**
   - Setup: Custom settings object
   - Action: Call create_app(settings)
   - Assert: App uses custom settings

3. **test_health_endpoint**
   - Setup: Test client from app
   - Action: GET /health
   - Assert: Returns 200 with status: healthy

4. **test_ready_endpoint_success**
   - Setup: Mock database check to succeed
   - Action: GET /ready
   - Assert: Returns 200 with status: ready

5. **test_ready_endpoint_failure**
   - Setup: Mock database check to fail
   - Action: GET /ready
   - Assert: Returns 503 with status: not_ready

6. **test_logging_middleware**
   - Setup: Test client
   - Action: Make request
   - Assert: X-Request-ID header present, logs generated

7. **test_exception_handlers**
   - Setup: Endpoints that raise various exceptions
   - Action: Trigger exceptions
   - Assert: Proper error responses returned

**New Test Cases**:

8. **test_atoms_app_module_import**
   - Setup: None
   - Action: `from pattern_stack.atoms.app import create_app`
   - Assert: Import succeeds

9. **test_lifespan_only_checks_atoms**
   - Setup: App with lifespan
   - Action: Check app.state.modules_available logic
   - Assert: Only atoms modules checked, not features/molecules/organisms

### Integration Tests

**Test Scenarios**:

1. **Full app lifecycle**
   - Create app with create_app()
   - Start app (lifespan startup)
   - Make requests to health/ready
   - Shutdown app (lifespan shutdown)
   - Assert: Clean startup and shutdown

2. **Middleware chain**
   - Create app
   - Make request through full middleware chain
   - Assert: CORS headers, request ID, logging all work

3. **Exception handling pipeline**
   - Trigger different exception types
   - Assert: Proper error formatting and status codes

### Edge Cases

1. **Missing database connection**
   - Scenario: DATABASE_URL not configured
   - Expected: /ready returns 503, /health returns 200
   - Test: Readiness degrades gracefully

2. **Module import failure**
   - Scenario: Required atom module missing (simulated)
   - Expected: Lifespan warns, continues
   - Test: App doesn't crash on module check failure

3. **Custom settings edge cases**
   - Scenario: Minimal settings vs full settings
   - Expected: App adapts to settings configuration
   - Test: CORS, logging work with various settings

### Architecture Validation

1. **No imports from deleted layers**
   - Command: `make validate`
   - Expected: No violations for features/molecules/organisms imports
   - Why: These layers don't exist in framework anymore

2. **Atoms-only validation mode**
   - Setup: ArchitectureValidator with layers=["atoms"]
   - Action: Validate framework code
   - Expected: No violations

3. **User app validation still works**
   - Setup: ArchitectureValidator with full layer hierarchy
   - Action: Validate finance_tracker example
   - Expected: Catches cross-feature imports, layer violations

---

## Dependencies

### Existing Dependencies Used
- **FastAPI**: App framework
- **Pydantic**: Settings validation
- **SQLAlchemy**: Database connectivity check (ready endpoint)
- **Starlette**: BaseHTTPMiddleware for logging
- **Standard library**: asyncio, importlib, time, uuid, contextlib

### New Dependencies Needed
None - all functionality uses existing dependencies.

---

## Validation Commands

Execute these commands to validate implementation:

```bash
# 1. Run all tests (must pass with 80%+ coverage)
make test

# 2. Run type checking (expect ~0 errors, down from 27)
make typecheck

# 3. Run linting (must pass)
make lint

# 4. Run architecture validation (must pass)
make validate

# 5. Verify package structure
tree pattern_stack/ -L 2 -I '__pycache__|*.pyc'
# Should see: atoms/, core/, testing/, cli/ (no features/molecules/organisms)

# 6. Verify finance tracker still works
cd examples/finance_tracker
# Start the app and test endpoints

# 7. Check import works
python3 -c "from pattern_stack.atoms.app import create_app; print('✅ Import works')"

# 8. Verify removed code is gone
ls pattern_stack/features 2>/dev/null && echo "❌ FAIL: features/ still exists" || echo "✅ PASS: features/ deleted"
ls pattern_stack/molecules 2>/dev/null && echo "❌ FAIL: molecules/ still exists" || echo "✅ PASS: molecules/ deleted"
ls pattern_stack/organisms 2>/dev/null && echo "❌ FAIL: organisms/ still exists" || echo "✅ PASS: organisms/ deleted"
ls pattern_stack/main.py 2>/dev/null && echo "❌ FAIL: main.py still exists" || echo "✅ PASS: main.py deleted"
```

All commands must pass with zero errors.

---

## Implementation Notes

### Important Gotchas

1. **Import Timing**: When extracting code from main.py to atoms/app/factory.py, the LoggingMiddleware is defined inline (lines 124-159). Consider whether to keep it inline in factory.py or extract to middleware.py. Recommendation: Extract to middleware.py for cleaner organization.

2. **Lifespan Module Checks**: CRITICAL - Must remove lines 57-59 from lifespan() that check for features/molecules/organisms. These modules don't exist in framework and shouldn't be checked.

3. **Test Expectations**: Some tests in test_main.py may expect features/molecules/organisms modules to exist. Update or remove these tests.

4. **Architecture Validator**: Decision needed - should validator support atoms-only mode, or just remain as-is for user projects? Recommendation: Make configurable to support both.

5. **Finance Tracker Impact**: The finance tracker example currently creates its own simple app. Consider demonstrating use of `create_app()` from framework, or keep it simple to show users they have flexibility.

6. **Breaking Change**: This is a BREAKING CHANGE for any users importing from pattern_stack.features/molecules/organisms. Document migration path clearly.

7. **Git History**: Use `git rm` instead of `rm` to properly track deletions in version control.

### Performance Considerations

- **No performance impact**: Code is relocated, not rewritten
- **Faster startup**: Fewer modules to check in lifespan (only atoms, not features/molecules/organisms)
- **Reduced package size**: ~450K of example code removed from package

### Security Considerations

- **No security changes**: All security code remains in atoms/security
- **Middleware preserved**: LoggingMiddleware continues to track requests
- **Exception handlers preserved**: Error information exposure controlled by DEBUG setting

### Future Enhancements

1. **Pluggable Middleware**: Allow users to pass custom middleware list to create_app()
2. **Configurable Health Checks**: Allow users to register custom health checks
3. **App Factory Hooks**: Provide hooks for users to customize app creation
4. **Multiple App Profiles**: Support different configurations (api_only, minimal, full)

---

## References

### Code References
- `pattern_stack/main.py:34-84` - lifespan() to extract
- `pattern_stack/main.py:87-353` - create_app() to extract
- `pattern_stack/main.py:124-159` - LoggingMiddleware to extract
- `pattern_stack/main.py:57-59` - Module checks to REMOVE
- `pattern_stack/atoms/cache/__init__.py` - Clean public API pattern
- `pattern_stack/atoms/security/__init__.py` - Multi-module exports pattern
- `examples/finance_tracker/organisms/api/app.py` - User app creation pattern

### Documentation
- `CLAUDE.md` - Architecture section to update
- `README.md` - Project overview to update
- `.claude/config/project-config.md` - Project config to update

### Issue References
- Issue BE-126: This restructure
- Related: Field type checking PR (feature/field-type-checking-pep681) - should merge after this to avoid working around deleted code

---

## Estimated Effort

**Size**: Large

**Breakdown**:
- Create atoms/app/ module: 2-3 hours (careful extraction)
- Update tests: 1-2 hours (import changes, test updates)
- Delete non-framework code: 30 minutes (mechanical)
- Update validator: 1-2 hours (design + implementation)
- Update documentation: 2-3 hours (9 files to update)
- Update finance tracker: 30 minutes (verify/update)
- Validation: 1 hour (run all checks)

**Total**: 8-12 hours

**Complexity**: High (touches many parts of codebase, breaking change)

**Risk**: Medium (well-defined changes, but extensive)

---

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Key deliverables**:
1. ✅ atoms/app/ module created with create_app(), lifespan, middleware
2. ✅ Non-framework code deleted (54 files)
3. ✅ Tests updated and passing
4. ✅ Documentation updated (9 files)
5. ✅ Architecture validator updated
6. ✅ Finance tracker example verified
7. ✅ All quality gates passed (tests, type checking, linting, validation)

**Migration support**:
- MIGRATION-BE-126.md guides users through breaking changes
- finance_tracker shows correct pattern
- Clear framework boundary documented

**Success metrics**:
- Mypy errors: 27 → ~0
- Framework size: -450K
- Framework clarity: atoms-only, well-documented
- User applications: Clear pattern to follow
