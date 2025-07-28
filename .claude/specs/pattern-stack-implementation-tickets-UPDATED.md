# Pattern Stack Implementation - Updated Ticket Breakdown with Migration Steps

## Overview
This document contains the UPDATED implementation plan that includes migration of existing code from the fantasy app. The plan now includes 42 tickets across 10 phases, with detailed migration steps for existing components.

### Key Changes from Original Plan:
1. Added Phase 0.5: Root Application Migration (2 new tickets)
2. Added Phase 1.5: Migrate Existing Atoms (8 new tickets - expanded)
3. Added Phase 3.5: Migrate Existing Molecules (2 new tickets - expanded)  
4. Added Phase 5.5: Migrate Existing Organisms (2 new tickets - expanded)
5. Added Phase 6.5: Testing Infrastructure Migration (3 new tickets)
6. Added Phase 6.6: Configuration & Build Migration (1 new ticket)
7. Updated existing tickets to reference migrated components
8. Added explicit CI checks for each migration

### Execution Strategy:
1. **Phase 0 is MANDATORY FIRST** - No code migration until CI/CD is operational
2. Each ticket represents an atomic, testable unit of work
3. All tickets must pass CI checks before merge
4. Migration tickets follow the established workflow in code-migration-workflow-v2.md
5. **Domain-specific code will be removed, not ported**

### Phase Summary:
- **Phase 0**: CI/CD Infrastructure (3 tickets) - BLOCKER
- **Phase 0.5**: Root Application Migration (2 tickets) - NEW
- **Phase 1**: Package Identity & Structure (3 tickets)
- **Phase 1.5**: Migrate Existing Atoms (8 tickets) - EXPANDED
- **Phase 2**: Complete Atoms Layer (3 tickets)
- **Phase 3**: Complete Features Layer (2 tickets)
- **Phase 3.5**: Migrate Existing Components (2 tickets) - EXPANDED
- **Phase 4**: Complete Molecules Layer (3 tickets)
- **Phase 5**: Complete Organisms Layer (2 tickets)
- **Phase 5.5**: Migrate Existing Organisms (2 tickets) - EXPANDED
- **Phase 6**: Testing Infrastructure (2 tickets)
- **Phase 6.5**: Testing Infrastructure Migration (3 tickets) - NEW
- **Phase 6.6**: Configuration & Build Migration (1 ticket) - NEW
- **Phase 7**: Cleanup & Documentation (2 tickets)

---

## **EPIC: Pattern Stack Framework Implementation**

---

## **Phase 0: CI/CD Infrastructure Setup (BLOCKER - Do First)**

### **TICKET 1: Set up GitHub Actions CI/CD Pipeline**
**Priority: CRITICAL**
**Subtasks:**
- [ ] 1.1: Create `.github/workflows/` directory structure
- [ ] 1.2: Implement `ci.yml` with test job
  - [ ] Install uv and dependencies
  - [ ] Run pytest with coverage
  - [ ] Enforce 80% coverage threshold
  - [ ] Upload coverage to codecov
- [ ] 1.3: Add code-quality job to `ci.yml`
  - [ ] Run ruff linting
  - [ ] Run mypy type checking
  - [ ] Run atomic architecture validation
- [ ] 1.4: Add performance-regression job
  - [ ] Checkout and benchmark main branch
  - [ ] Benchmark PR branch
  - [ ] Compare results and fail on regression
- [ ] 1.5: Configure branch protection rules
  - [ ] Require CI checks to pass
  - [ ] Require PR reviews
  - [ ] Prevent direct pushes to main

### **TICKET 2: Implement Performance Benchmarking System**
**Priority: CRITICAL**
**Subtasks:**
- [ ] 2.1: Create `pattern_stack/testing/` directory
- [ ] 2.2: Implement `benchmarks.py`
  - [ ] Create PerformanceMetric class
  - [ ] Implement @performance_benchmark decorator
  - [ ] Support time-based metrics
  - [ ] Support custom metrics
- [ ] 2.3: Configure pytest for benchmarks
  - [ ] Add benchmark markers to pytest.ini
  - [ ] Install pytest-benchmark
  - [ ] Create benchmark comparison utilities
- [ ] 2.4: Create example benchmark tests
  - [ ] `tests/benchmarks/test_auth_performance.py`
  - [ ] Password hashing benchmark (<200ms)
  - [ ] Token generation benchmark (<10ms)
  - [ ] Token validation benchmark (<5ms)
- [ ] 2.5: Document benchmark usage
  - [ ] Add docstrings with examples
  - [ ] Create benchmark writing guide
- [ ] 2.6: Handle existing benchmarks
  - [ ] Analyze existing `tests/test_performance_benchmarks.py`
  - [ ] Integrate or replace with new system
  - [ ] Ensure no functionality loss

### **TICKET 3: Update Makefile for CI/CD Support**
**Priority: HIGH**
**Subtasks:**
- [ ] 3.1: Add CI/CD targets
  - [ ] `make ci-local` (runs all checks)
  - [ ] `make coverage-check` (enforce 80%)
  - [ ] `make quality-check` (lint + type + atomic)
- [ ] 3.2: Add benchmark targets
  - [ ] `make benchmark-run`
  - [ ] `make benchmark-compare`
  - [ ] `make performance-regression`
- [ ] 3.3: Update existing targets
  - [ ] Ensure all use `uv run`
  - [ ] Add help descriptions
  - [ ] Remove fantasy-specific references
- [ ] 3.4: Test all targets
  - [ ] Verify each target works
  - [ ] Document any prerequisites
- [ ] 3.5: Add pre-push hooks
  - [ ] Configure git hooks for ci-local

---

## **Phase 0.5: Root Application Migration (NEW)**

### **TICKET 0A: Migrate Root main.py**
**Priority: HIGH**
**Dependencies**: None (can run in parallel with Phase 0)
**Subtasks:**
- [ ] 0A.1: Create migration branch
  - [ ] `git checkout -b migrate-root-main`
  - [ ] Analyze differences between `/main.py` and `/app/main.py`
- [ ] 0A.2: Choose canonical version
  - [ ] Compare functionality between both files
  - [ ] Select most complete version as base
  - [ ] Document decision
- [ ] 0A.3: Remove fantasy-specific content
  - [ ] Change description from "Fantasy basketball companion platform"
  - [ ] Update to generic framework description
  - [ ] Clean up imports
- [ ] 0A.4: Test root application
  - [ ] Ensure application starts correctly
  - [ ] Test health check endpoint
  - [ ] Verify API routing
- [ ] 0A.5: Run CI checks
  - [ ] `make test` if tests exist
  - [ ] `make ci-local` when available

### **TICKET 0B: Migrate Root Package Metadata**
**Priority: MEDIUM**
**Dependencies**: None
**Subtasks:**
- [ ] 0B.1: Create migration branch
  - [ ] `git checkout -b migrate-root-metadata`
- [ ] 0B.2: Move py.typed marker
  - [ ] Move `/app/py.typed` to `/pattern_stack/py.typed`
  - [ ] Update any references
- [ ] 0B.3: Clean up duplicate files
  - [ ] Remove `/app/main.py` if keeping root version
  - [ ] Or remove `/main.py` if keeping app version
  - [ ] Update any conflicting configurations
- [ ] 0B.4: Verify package structure
  - [ ] Ensure proper Python package structure
  - [ ] Test imports work correctly

---

## **Phase 1: Package Identity and Core Structure**

### **TICKET 4: Rename Package to pattern-stack**
**Priority: HIGH**
**Subtasks:**
- [ ] 4.1: Update pyproject.toml
  - [ ] Change name from "fantasyhoops" to "pattern-stack"
  - [ ] Update description to framework description
  - [ ] Update authors and maintainers
  - [ ] Update project URLs
- [ ] 4.2: Remove domain-specific metadata
  - [ ] Remove NBA/fantasy references from description
  - [ ] Update license if needed
  - [ ] Update classifiers for framework
- [ ] 4.3: Add CLI entry point
  - [ ] Add `[project.scripts]` section
  - [ ] Define `pattern-stack = "pattern_stack.organisms.cli.main:cli"`
- [ ] 4.4: Update package configuration
  - [ ] Update `[tool.setuptools.packages.find]`
  - [ ] Change from "app*" to "pattern_stack*"
- [ ] 4.5: Run CI checks
  - [ ] Ensure package builds correctly
  - [ ] Test installation in fresh environment

### **TICKET 5: Restructure app/ to pattern_stack/**
**Priority: HIGH**
**Subtasks:**
- [ ] 5.1: Create pattern_stack/ directory
- [ ] 5.2: Move all directories
  - [ ] `mv app/atoms pattern_stack/atoms`
  - [ ] `mv app/features pattern_stack/features`
  - [ ] `mv app/molecules pattern_stack/molecules`
  - [ ] `mv app/organisms pattern_stack/organisms`
- [ ] 5.3: Update all imports in source files
  - [ ] Use sed/awk to replace "from app." with "from pattern_stack."
  - [ ] Handle relative imports
  - [ ] Update __init__.py files
- [ ] 5.4: Update all test imports
  - [ ] Update conftest.py imports
  - [ ] Update all test file imports
  - [ ] Update fixtures
- [ ] 5.5: Verify and fix
  - [ ] Run all tests
  - [ ] Fix any broken imports
  - [ ] Update any hardcoded paths

### **TICKET 6: Create Core Framework Directory**
**Priority: MEDIUM**
**Subtasks:**
- [ ] 6.1: Create core directory structure
  - [ ] `mkdir pattern_stack/core`
  - [ ] Create `__init__.py`
- [ ] 6.2: Implement AtomicLoader
  - [ ] Create `core/loader.py`
  - [ ] Plugin discovery mechanism
  - [ ] Dynamic loading support
  - [ ] Add comprehensive tests
- [ ] 6.3: Implement Domain Registry
  - [ ] Create `core/registry.py`
  - [ ] Domain registration system
  - [ ] Feature discovery
  - [ ] Add tests with examples
- [ ] 6.4: Move Architecture Validator
  - [ ] Move from `tests/utils.py` to `core/validator.py`
  - [ ] Make it a reusable component
  - [ ] Add CLI integration
  - [ ] Enhance validation rules
- [ ] 6.5: Create core tests
  - [ ] Test plugin loading
  - [ ] Test domain registry
  - [ ] Test architecture validation
  - [ ] Achieve >90% coverage

---

## **Phase 1.5: Migrate Existing Atoms (EXPANDED)**

### **TICKET 7A: Migrate atoms/api Components**
**Priority: HIGH**
**Dependencies**: Tickets 4, 5
**Subtasks:**
- [ ] 7A.1: Create migration branch
  - [ ] `git checkout -b migrate-atoms-api`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7A.2: Write tests first
  - [ ] Create `tests/atoms/api/test_exception_handlers.py`
  - [ ] Create `tests/atoms/api/test_pagination.py`
  - [ ] Create `tests/atoms/api/test_responses.py`
  - [ ] Create `tests/atoms/api/test_versioning.py`
  - [ ] Add performance benchmarks for response serialization
- [ ] 7A.3: Migrate and generalize code
  - [ ] Remove any fantasy-specific error types
  - [ ] Ensure pagination is generic
  - [ ] Clean up response formats
  - [ ] Update versioning logic
- [ ] 7A.4: Update imports
  - [ ] Change all "app.atoms" to "pattern_stack.atoms"
  - [ ] Fix cross-references
- [ ] 7A.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make benchmark-run` - establish baselines
  - [ ] `make ci-local` - all checks pass

### **TICKET 7B: Migrate atoms/data Components**
**Priority: HIGH**
**Dependencies**: Tickets 4, 5
**Subtasks:**
- [ ] 7B.1: Create migration branch
  - [ ] `git checkout -b migrate-atoms-data`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7B.2: Write tests first
  - [ ] Create `tests/atoms/data/test_base.py`
  - [ ] Create `tests/atoms/data/test_database.py`
  - [ ] Create `tests/atoms/data/test_mixins.py`
  - [ ] Create `tests/atoms/data/test_session.py`
  - [ ] Add performance benchmarks for DB operations
- [ ] 7B.3: Migrate and generalize code
  - [ ] Update database.py to use generic names
  - [ ] Ensure mixins are reusable
  - [ ] Clean session management
  - [ ] Remove any domain-specific logic
- [ ] 7B.4: Update configuration
  - [ ] Use pattern_db instead of fantasy-specific names
  - [ ] Update connection strings
- [ ] 7B.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make benchmark-run` - DB operation benchmarks
  - [ ] `make ci-local` - all checks pass

### **TICKET 7C: Migrate atoms/shared Components**
**Priority: MEDIUM**
**Dependencies**: Tickets 4, 5
**Subtasks:**
- [ ] 7C.1: Create migration branch
  - [ ] `git checkout -b migrate-atoms-shared`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7C.2: Write tests first
  - [ ] Create `tests/atoms/shared/test_events.py`
  - [ ] Create `tests/atoms/shared/test_config_loader.py`
  - [ ] Add performance benchmarks for event emission
- [ ] 7C.3: Migrate and enhance code
  - [ ] Keep events.py generic
  - [ ] Enhance config_loader for framework use
  - [ ] Add logging integration per ticket 8
- [ ] 7C.4: Add new shared components
  - [ ] Create logging.py (per ticket 8)
  - [ ] Create decorators.py (per ticket 8)
- [ ] 7C.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make benchmark-run` - event performance
  - [ ] `make ci-local` - all checks pass

### **TICKET 7D: Migrate atoms/validators Components**
**Priority: MEDIUM**
**Dependencies**: Tickets 4, 5
**Subtasks:**
- [ ] 7D.1: Create migration branch
  - [ ] `git checkout -b migrate-atoms-validators`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7D.2: Write tests first
  - [ ] Create `tests/atoms/validators/test_common.py`
  - [ ] Create `tests/atoms/validators/test_pagination.py`
- [ ] 7D.3: Migrate and generalize code
  - [ ] Ensure validators are domain-agnostic
  - [ ] Add more common validators
  - [ ] Document usage patterns
- [ ] 7D.4: Clean up any domain logic
  - [ ] Remove fantasy-specific validators
  - [ ] Keep only generic validation
- [ ] 7D.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make ci-local` - all checks pass

### **TICKET 7E: Remove atoms/jobs (Domain-Specific)**
**Priority: HIGH**
**Dependencies**: Tickets 4, 5
**Subtasks:**
- [ ] 7E.1: Create migration branch
  - [ ] `git checkout -b remove-atoms-jobs`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7E.2: Identify dependencies
  - [ ] Search for imports of atoms.jobs
  - [ ] List all files that reference it
- [ ] 7E.3: Remove jobs atom
  - [ ] Delete `pattern_stack/atoms/jobs/` directory
  - [ ] Remove from atoms/__init__.py
- [ ] 7E.4: Update dependent code
  - [ ] Remove/update any imports
  - [ ] Fix any broken references
- [ ] 7E.5: Run CI checks
  - [ ] `make test` - ensure nothing broke
  - [ ] `make ci-local` - all checks pass

### **TICKET 7F: Migrate atoms/config Components (NEW)**
**Priority: HIGH**
**Dependencies**: Tickets 4, 5
**Subtasks:**
- [ ] 7F.1: Create migration branch
  - [ ] `git checkout -b migrate-atoms-config`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7F.2: Clean fantasy-specific settings
  - [ ] Remove NBA_API_* variables (lines 64-79)
  - [ ] Remove fantasy database defaults
  - [ ] Change APP_NAME from "Fantasy Hoops" to "Pattern Stack"
  - [ ] Remove fantasy-specific feature flags
- [ ] 7F.3: Generalize configuration
  - [ ] Make database names configurable
  - [ ] Add framework-specific defaults
  - [ ] Keep security and infrastructure settings
  - [ ] Update documentation strings
- [ ] 7F.4: Write tests for settings
  - [ ] Create `tests/atoms/config/test_settings.py`
  - [ ] Test environment validation
  - [ ] Test configuration overrides
- [ ] 7F.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make ci-local` - all checks pass

### **TICKET 7G: Migrate atoms/exceptions Components (NEW)**
**Priority: MEDIUM**
**Dependencies**: Tickets 4, 5
**Subtasks:**
- [ ] 7G.1: Create migration branch
  - [ ] `git checkout -b migrate-atoms-exceptions`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7G.2: Analyze existing exceptions
  - [ ] Review current exception directory
  - [ ] Identify reusable components
- [ ] 7G.3: Migrate exceptions
  - [ ] Move generic exceptions to framework
  - [ ] Remove domain-specific exceptions
  - [ ] Update imports and references
- [ ] 7G.4: Write comprehensive tests
  - [ ] Update existing tests in `tests/atoms/exceptions/`
  - [ ] Ensure >90% coverage
- [ ] 7G.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make ci-local` - all checks pass

### **TICKET 7H: Handle atoms/database.py Duplication (NEW)**
**Priority: MEDIUM**
**Dependencies**: Tickets 4, 5, 7B
**Subtasks:**
- [ ] 7H.1: Create migration branch
  - [ ] `git checkout -b resolve-database-duplication`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 7H.2: Analyze duplication
  - [ ] Compare `atoms/database.py` vs `atoms/data/database.py`
  - [ ] Identify which has correct implementation
  - [ ] Document differences
- [ ] 7H.3: Resolve duplication
  - [ ] Merge functionality if needed
  - [ ] Remove duplicate file
  - [ ] Update all imports
- [ ] 7H.4: Test resolution
  - [ ] Ensure all database functionality works
  - [ ] Update tests if needed
- [ ] 7H.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make ci-local` - all checks pass

---

## **Phase 2: Complete Atoms Layer**

### **TICKET 7: Implement atoms/security/** (ORIGINAL - Updated)
**Priority: HIGH**
**Dependencies**: Migrated atoms from Phase 1.5
**Subtasks:**
- [ ] 7.1: Create security directory
  - [ ] `mkdir pattern_stack/atoms/security`
  - [ ] Create `__init__.py` with exports
- [ ] 7.2: Implement password hashing
  - [ ] Create `hashing.py`
  - [ ] Implement hash_password() with bcrypt
  - [ ] Implement verify_password()
  - [ ] Add password strength validation
  - [ ] Performance benchmark (<200ms)
- [ ] 7.3: Implement JWT tokens
  - [ ] Create `tokens.py`
  - [ ] Implement create_access_token()
  - [ ] Implement create_refresh_token()
  - [ ] Implement decode_token() with validation
  - [ ] Performance benchmark (<10ms)
- [ ] 7.4: Implement permissions system
  - [ ] Create `permissions.py`
  - [ ] Implement @require_auth decorator
  - [ ] Implement @require_role decorator
  - [ ] Implement @require_permission decorator
  - [ ] Add permission checking utilities
- [ ] 7.5: Create comprehensive tests
  - [ ] Test all hash/verify scenarios
  - [ ] Test token expiration
  - [ ] Test permission decorators
  - [ ] Test edge cases
  - [ ] >90% coverage

### **TICKET 8: Complete atoms/shared/** (ORIGINAL - Updated)
**Priority: MEDIUM**
**Dependencies**: Ticket 7C (migrated shared)
**Note**: Some components already migrated in 7C
**Subtasks:**
- [ ] 8.1: Implement centralized logging (if not done in 7C)
  - [ ] Create `logging.py`
  - [ ] Configure structured logging
  - [ ] Integrate with event system
  - [ ] Auto-emit events for ERROR/CRITICAL
  - [ ] Add context managers
- [ ] 8.2: Implement common decorators (if not done in 7C)
  - [ ] Create `decorators.py`
  - [ ] Implement @timer decorator
  - [ ] Implement @retry decorator with backoff
  - [ ] Implement @deprecated decorator
  - [ ] Implement @cache decorator
- [ ] 8.3: Enhance event integration
  - [ ] Update events.py if needed
  - [ ] Add logging event handlers
  - [ ] Add audit trail support
- [ ] 8.4: Add configuration
  - [ ] Logging configuration options
  - [ ] Event bus configuration
  - [ ] Performance settings
- [ ] 8.5: Create tests
  - [ ] Test all decorators
  - [ ] Test logging integration
  - [ ] Test event emission
  - [ ] >90% coverage

### **TICKET 9: Clean atoms/ of Domain Logic** (ORIGINAL - Updated)
**Priority: HIGH**
**Dependencies**: All Phase 1.5 migrations complete
**Note**: Jobs already removed in 7E
**Subtasks:**
- [ ] 9.1: ~~Remove jobs atom~~ (Done in 7E)
- [ ] 9.2: Clean models atom
  - [ ] Remove NBA/fantasy enums from models/enums.py
  - [ ] Keep only generic types
  - [ ] Make enums configurable
- [ ] 9.3: Clean validators (if not done in 7D)
  - [ ] Remove domain-specific validators
  - [ ] Keep only generic ones
- [ ] 9.4: Update tests
  - [ ] Update model tests
  - [ ] Fix any broken tests
- [ ] 9.5: Verify cleanliness
  - [ ] Search for "fantasy", "nba", "player", "league"
  - [ ] Ensure no domain leakage

---

## **Phase 3: Complete Features Layer**

### **TICKET 10: Implement features/auth/**
**Priority: HIGH**
**Dependencies**: Ticket 7 (security atoms)
**Subtasks:**
- [ ] 10.1: Create auth feature structure
  - [ ] `mkdir pattern_stack/features/auth`
  - [ ] Create `__init__.py`
- [ ] 10.2: Implement auth models
  - [ ] Create `models.py`
  - [ ] RefreshToken model (if storing)
  - [ ] Session model (optional)
  - [ ] Add proper indexes
- [ ] 10.3: Implement auth schemas
  - [ ] Create `schemas.py`
  - [ ] LoginRequest schema
  - [ ] TokenResponse schema
  - [ ] RefreshTokenRequest schema
  - [ ] UserCredentials schema
- [ ] 10.4: Implement auth service
  - [ ] Create `service.py`
  - [ ] Implement login() method
  - [ ] Implement refresh_token() method
  - [ ] Implement logout() method
  - [ ] Use atoms/security components
- [ ] 10.5: Create comprehensive tests
  - [ ] Test all auth flows
  - [ ] Test token expiration
  - [ ] Test invalid credentials
  - [ ] Performance benchmarks
  - [ ] >90% coverage

### **TICKET 11: Clean features/users/** (ORIGINAL - Updated)
**Priority: HIGH**
**Dependencies**: Existing user model
**Note**: Model already exists, needs cleaning and completion
**Subtasks:**
- [ ] 11.1: Clean user model
  - [ ] Remove fantasy-specific comments
  - [ ] Keep generic user fields
  - [ ] Add is_verified, is_superuser flags
  - [ ] Update timestamps
- [ ] 11.2: Create user schemas
  - [ ] Create complete `schemas.py`
  - [ ] UserCreate schema
  - [ ] UserUpdate schema
  - [ ] UserResponse schema
  - [ ] UserFilter schema
- [ ] 11.3: Complete user service
  - [ ] Create `service.py`
  - [ ] Full CRUD operations
  - [ ] Email uniqueness validation
  - [ ] Password hashing on create
  - [ ] Soft delete support
  - [ ] Pagination support
- [ ] 11.4: Add user queries
  - [ ] Create `queries.py`
  - [ ] get_by_email()
  - [ ] get_active_users()
  - [ ] search_users()
  - [ ] bulk operations
- [ ] 11.5: Update tests
  - [ ] Test all CRUD operations
  - [ ] Test validations
  - [ ] Test edge cases
  - [ ] >90% coverage

---

## **Phase 3.5: Migrate Existing Components (EXPANDED)**

### **TICKET 11A: Migrate molecules/auth/dependencies.py**
**Priority: HIGH**
**Dependencies**: Tickets 10, 11
**Subtasks:**
- [ ] 11A.1: Create migration branch
  - [ ] `git checkout -b migrate-molecules-auth`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 11A.2: Write tests first
  - [ ] Create `tests/molecules/auth/test_dependencies.py`
  - [ ] Test current mock functionality
  - [ ] Plan real auth implementation tests
- [ ] 11A.3: Refactor to real authentication
  - [ ] Replace MockUser with real JWT validation
  - [ ] Use features/auth service for authentication
  - [ ] Keep role-based permission system
  - [ ] Remove test user auto-creation
- [ ] 11A.4: Update to use real auth
  - [ ] Integrate with JWT tokens from atoms/security
  - [ ] Use real password verification
  - [ ] Implement proper session management
- [ ] 11A.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make benchmark-run` - auth performance
  - [ ] `make ci-local` - all checks pass

### **TICKET 11B: Migrate Alembic Configuration (NEW)**
**Priority: HIGH**
**Dependencies**: Tickets 7B, 7F (database & config)
**Subtasks:**
- [ ] 11B.1: Create migration branch
  - [ ] `git checkout -b migrate-alembic-config`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 11B.2: Remove all existing migrations
  - [ ] Delete all files in `alembic/versions/`
  - [ ] Document what was removed for reference
  - [ ] Remove player/league/jobs table migrations
- [ ] 11B.3: Update alembic configuration
  - [ ] Update `alembic/env.py` imports
  - [ ] Change from `app.` to `pattern_stack.`
  - [ ] Remove fantasy-specific configurations
- [ ] 11B.4: Create fresh base migration
  - [ ] Generate new initial migration for users table
  - [ ] Test migration runs successfully
  - [ ] Verify database schema
- [ ] 11B.5: Run CI checks
  - [ ] Test migration up/down
  - [ ] `make ci-local` - all checks pass

---

## **Phase 4: Complete Molecules Layer**

### **TICKET 12: Restructure molecules/ Directory** (ORIGINAL - Updated)
**Priority: MEDIUM**
**Dependencies**: Ticket 11A
**Note**: Auth dependencies already migrated
**Subtasks:**
- [ ] 12.1: Create subdirectories
  - [ ] `mkdir pattern_stack/molecules/entities`
  - [ ] `mkdir pattern_stack/molecules/workflows`
  - [ ] `mkdir pattern_stack/molecules/apis`
  - [ ] Add __init__.py files
- [ ] 12.2: Move existing code
  - [ ] Move auth/dependencies.py to appropriate location
  - [ ] Update imports
- [ ] 12.3: Create base classes
  - [ ] BaseEntity in entities/
  - [ ] BaseWorkflow in workflows/
  - [ ] BaseAPI in apis/
- [ ] 12.4: Add examples
  - [ ] Example entity
  - [ ] Example workflow
  - [ ] Example API
- [ ] 12.5: Update tests
  - [ ] Test base classes
  - [ ] Test examples work
  - [ ] Fix any import issues

### **TICKET 13: Implement Auth Workflows**
**Priority: HIGH**
**Dependencies**: Tickets 10, 11A, 12
**Subtasks:**
- [ ] 13.1: Create auth workflow
  - [ ] Create `workflows/auth_workflow.py`
  - [ ] Inject UserService and AuthService
- [ ] 13.2: Implement login workflow
  - [ ] Validate credentials
  - [ ] Check user active status
  - [ ] Generate tokens
  - [ ] Log login event
  - [ ] Return user + tokens
- [ ] 13.3: Implement register workflow
  - [ ] Validate unique email
  - [ ] Create user with hashed password
  - [ ] Send verification email (interface)
  - [ ] Log registration event
  - [ ] Auto-login option
- [ ] 13.4: Implement token refresh
  - [ ] Validate refresh token
  - [ ] Check user still active
  - [ ] Generate new access token
  - [ ] Rotate refresh token (optional)
- [ ] 13.5: Create tests
  - [ ] Test all workflows
  - [ ] Test error scenarios
  - [ ] Test event emission
  - [ ] >90% coverage

### **TICKET 14: Implement Entity and API Layers**
**Priority: MEDIUM**
**Dependencies**: Tickets 11, 12
**Subtasks:**
- [ ] 14.1: Create user entity
  - [ ] Create `entities/user.py`
  - [ ] Domain logic (not CRUD)
  - [ ] Business rules
  - [ ] Computed properties
  - [ ] Entity methods
- [ ] 14.2: Create user API
  - [ ] Create `apis/user_api.py`
  - [ ] Permission-aware facade
  - [ ] get_user() (check permissions)
  - [ ] update_user() (check ownership)
  - [ ] list_users() (filter by permissions)
- [ ] 14.3: Create auth API
  - [ ] Create `apis/auth_api.py`
  - [ ] Public login/register
  - [ ] Protected refresh/logout
  - [ ] Permission checks
- [ ] 14.4: Add API helpers
  - [ ] Permission checking utilities
  - [ ] Response formatting
  - [ ] Error handling
- [ ] 14.5: Create tests
  - [ ] Test permission enforcement
  - [ ] Test API contracts
  - [ ] Test error handling
  - [ ] >90% coverage

---

## **Phase 5: Complete Organisms Layer**

### **TICKET 15: Implement CLI in organisms/cli/**
**Priority: HIGH**
**Subtasks:**
- [ ] 15.1: Create CLI structure
  - [ ] `mkdir pattern_stack/organisms/cli`
  - [ ] `mkdir pattern_stack/organisms/cli/commands`
  - [ ] Create __init__.py files
- [ ] 15.2: Implement main CLI
  - [ ] Create `main.py` with Click
  - [ ] Set up command groups
  - [ ] Add --version option
  - [ ] Add --help formatting
  - [ ] Configure logging
- [ ] 15.3: Implement init command
  - [ ] Create `commands/init.py`
  - [ ] Project scaffolding
  - [ ] Template selection
  - [ ] Configuration wizard
  - [ ] Generate structure
- [ ] 15.4: Implement validate command
  - [ ] Create `commands/validate.py`
  - [ ] Run architecture validator
  - [ ] Pretty output formatting
  - [ ] Exit codes for CI
  - [ ] Detailed error reports
- [ ] 15.5: Implement migrate command
  - [ ] Create `commands/migrate.py`
  - [ ] Database migration helpers
  - [ ] Alembic integration
  - [ ] Migration templates
- [ ] 15.6: Test CLI commands
  - [ ] Test all commands
  - [ ] Test error handling
  - [ ] Test output formatting
  - [ ] Integration tests

### **TICKET 16: Clean organisms/api/** (ORIGINAL - Updated)
**Priority: HIGH**
**Dependencies**: Tickets 13, 14
**Note**: Existing API structure needs cleaning
**Subtasks:**
- [ ] 16.1: Remove players endpoints
  - [ ] Delete `v1/players.py`
  - [ ] Remove from router
  - [ ] Update OpenAPI tags
- [ ] 16.2: Implement auth endpoints
  - [ ] Create/update `v1/auth.py`
  - [ ] Use AuthAPI from molecules
  - [ ] Login endpoint
  - [ ] Register endpoint
  - [ ] Refresh endpoint
- [ ] 16.3: Implement user endpoints
  - [ ] Create/update `v1/users.py`
  - [ ] Use UserAPI from molecules
  - [ ] CRUD endpoints
  - [ ] Me endpoint
  - [ ] Proper permissions
- [ ] 16.4: Update dependencies
  - [ ] Clean up deps.py
  - [ ] Add auth dependencies
  - [ ] Add permission dependencies
- [ ] 16.5: Update tests
  - [ ] Test all endpoints
  - [ ] Test permissions
  - [ ] Test error responses
  - [ ] >90% coverage

---

## **Phase 5.5: Migrate Existing Organisms (EXPANDED)**

### **TICKET 16A: Migrate organisms/api Structure**
**Priority: HIGH**
**Dependencies**: Ticket 16
**Subtasks:**
- [ ] 16A.1: Create migration branch
  - [ ] `git checkout -b migrate-organisms-api`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 16A.2: Write tests for existing structure
  - [ ] Test router configuration
  - [ ] Test dependency injection
  - [ ] Test API versioning
- [ ] 16A.3: Clean and migrate router.py
  - [ ] Remove player references
  - [ ] Add auth and user routes
  - [ ] Update API metadata
- [ ] 16A.4: Migrate deps.py
  - [ ] Update to use real auth
  - [ ] Add permission dependencies
  - [ ] Clean up imports
- [ ] 16A.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make benchmark-run` - API performance
  - [ ] `make ci-local` - all checks pass

### **TICKET 16B: Migrate Root Application Structure (NEW)**
**Priority: HIGH**
**Dependencies**: Tickets 0A, 16A
**Subtasks:**
- [ ] 16B.1: Create migration branch
  - [ ] `git checkout -b migrate-root-app-structure`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 16B.2: Finalize main.py structure
  - [ ] Ensure root main.py is framework-ready
  - [ ] Remove all fantasy-specific configurations
  - [ ] Update FastAPI metadata for framework
- [ ] 16B.3: Clean up application structure
  - [ ] Remove redundant files
  - [ ] Ensure clean import structure
  - [ ] Update application configuration
- [ ] 16B.4: Test application startup
  - [ ] Test development server starts
  - [ ] Test all endpoints respond
  - [ ] Verify API documentation
- [ ] 16B.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make ci-local` - all checks pass

---

## **Phase 6: Framework Testing Infrastructure**

### **TICKET 17: Create pattern_stack/testing/ Package** (ORIGINAL - Updated)
**Priority: MEDIUM**
**Dependencies**: Ticket 2 (benchmarks already created)
**Note**: Benchmarking system already exists from Phase 0
**Subtasks:**
- [ ] 17.1: Create testing structure
  - [ ] Already created in ticket 2
  - [ ] Add __init__.py with exports
- [ ] 17.2: Move base test classes
  - [ ] Create BaseServiceTest
  - [ ] Create BaseAPITest
  - [ ] Make them framework features
- [ ] 17.3: Create test factories
  - [ ] Create factory base classes
  - [ ] Create UserFactory
  - [ ] Create generic factories
  - [ ] Add factory utilities
- [ ] 17.4: Create fixtures module
  - [ ] Database fixtures
  - [ ] Auth fixtures
  - [ ] API client fixtures
  - [ ] Mock fixtures
- [ ] 17.5: Document testing
  - [ ] Testing guide
  - [ ] Example tests
  - [ ] Best practices
  - [ ] Performance testing guide

### **TICKET 18: Create Architecture Testing Tools**
**Priority: MEDIUM**
**Dependencies**: Ticket 6 (validator moved)
**Subtasks:**
- [ ] 18.1: Package validator
  - [ ] Already moved in ticket 6
  - [ ] Create pytest plugin
- [ ] 18.2: Create validation commands
  - [ ] CLI integration (done in ticket 15)
  - [ ] Pre-commit hooks
  - [ ] CI integration
- [ ] 18.3: Create project analyzer
  - [ ] Analyze project structure
  - [ ] Generate reports
  - [ ] Suggest improvements
- [ ] 18.4: Add validation rules
  - [ ] Customizable rules
  - [ ] Rule severity levels
  - [ ] Rule documentation
- [ ] 18.5: Create examples
  - [ ] Example configurations
  - [ ] Example rules
  - [ ] Integration examples

---

## **Phase 6.5: Testing Infrastructure Migration (NEW)**

### **TICKET 17A: Migrate Base Test Classes (NEW)**
**Priority: MEDIUM**
**Dependencies**: Ticket 17
**Subtasks:**
- [ ] 17A.1: Create migration branch
  - [ ] `git checkout -b migrate-test-infrastructure`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 17A.2: Migrate core test files
  - [ ] Move and clean `tests/base.py`
  - [ ] Move and clean `tests/factories.py`
  - [ ] Update `tests/conftest.py` imports
  - [ ] Move `tests/fixtures/postgres.py`
- [ ] 17A.3: Update test configuration
  - [ ] Clean up conftest.py for framework use
  - [ ] Remove fantasy-specific fixtures
  - [ ] Update all import statements
- [ ] 17A.4: Test the test infrastructure
  - [ ] Ensure tests can run
  - [ ] Verify fixtures work
  - [ ] Test factory generation
- [ ] 17A.5: Run CI checks
  - [ ] `make test` - infrastructure tests pass
  - [ ] `make ci-local` - all checks pass

### **TICKET 17B: Clean Domain-Specific Test Structure (NEW)**
**Priority: HIGH**
**Dependencies**: None (pure deletion)
**Subtasks:**
- [ ] 17B.1: Create migration branch
  - [ ] `git checkout -b remove-domain-tests`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 17B.2: Remove player test directories
  - [ ] Delete `tests/features/players/` entirely
  - [ ] Delete `tests/molecules/players/` entirely
  - [ ] Remove from any test runners
- [ ] 17B.3: Remove player API tests
  - [ ] Delete `tests/organisms/api/v1/test_players_*.py`
  - [ ] Clean up `tests/organisms/api/v1/test_router_integration.py`
- [ ] 17B.4: Update test runners
  - [ ] Remove references to deleted tests
  - [ ] Update any test collection configuration
- [ ] 17B.5: Run CI checks
  - [ ] `make test` - ensure remaining tests pass
  - [ ] `make ci-local` - all checks pass

### **TICKET 17C: Migrate Test Utilities (NEW)**
**Priority: MEDIUM**
**Dependencies**: Ticket 6 (validator already moved)
**Subtasks:**
- [ ] 17C.1: Create migration branch
  - [ ] `git checkout -b migrate-test-utilities`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 17C.2: Handle validator migration
  - [ ] Validator already moved in ticket 6
  - [ ] Update test references to new location
- [ ] 17C.3: Migrate test settings
  - [ ] Clean `tests/settings.py`
  - [ ] Remove fantasy-specific configurations
  - [ ] Integrate with framework settings
- [ ] 17C.4: Reconcile performance benchmarks
  - [ ] Compare existing `tests/test_performance_benchmarks.py`
  - [ ] Integrate with new system from ticket 2
  - [ ] Ensure no functionality loss
- [ ] 17C.5: Run CI checks
  - [ ] `make test` - ensure >90% coverage
  - [ ] `make benchmark-run` - test benchmarks
  - [ ] `make ci-local` - all checks pass

---

## **Phase 6.6: Configuration & Build Migration (NEW)**

### **TICKET 17D: Update Build Configuration for Pattern Stack (NEW)**
**Priority: MEDIUM**
**Dependencies**: Tickets 3, 7F (Makefile & config updates)
**Subtasks:**
- [ ] 17D.1: Create migration branch
  - [ ] `git checkout -b update-build-config`
  - [ ] Run `make ci-local` to verify clean start
- [ ] 17D.2: Update Makefile help text
  - [ ] Remove fantasy-specific references
  - [ ] Update descriptions for framework
  - [ ] Ensure all new CI targets work
- [ ] 17D.3: Update database commands
  - [ ] Change database names to pattern_db
  - [ ] Update connection strings in make targets
  - [ ] Test database operations
- [ ] 17D.4: Verify build process
  - [ ] Test package builds correctly
  - [ ] Verify all make targets work
  - [ ] Test installation process
- [ ] 17D.5: Run CI checks
  - [ ] `make ci-local` - all checks pass
  - [ ] Test package installation

---

## **Phase 7: Cleanup and Polish**

### **TICKET 19: Remove All Domain-Specific Code**
**Priority: HIGH**
**Dependencies**: All previous phases complete
**Subtasks:**
- [ ] 19.1: Search and destroy
  - [ ] grep for "fantasy", "nba", "player", "league"
  - [ ] Remove all occurrences
  - [ ] Update variable names
- [ ] 19.2: Update database references
  - [ ] Rename database to pattern_db
  - [ ] Rename user to pattern_user
  - [ ] Update all connection strings
- [ ] 19.3: Clean migrations (handled in 11B)
  - [ ] Already done - fresh migration created
- [ ] 19.4: Clean configuration
  - [ ] Remove domain-specific settings
  - [ ] Make settings generic
  - [ ] Add framework defaults
- [ ] 19.5: Final verification
  - [ ] Run all tests
  - [ ] Check for stragglers
  - [ ] Verify clean install

### **TICKET 20: Create Documentation and Examples**
**Priority: MEDIUM**
**Subtasks:**
- [ ] 20.1: Update README.md
  - [ ] Framework overview
  - [ ] Quick start guide
  - [ ] Feature list
  - [ ] Installation instructions
- [ ] 20.2: Create docs/ structure
  - [ ] Architecture guide
  - [ ] API reference
  - [ ] CLI reference
  - [ ] Migration guide
  - [ ] Best practices
- [ ] 20.3: Create example project
  - [ ] `examples/basic-app/`
  - [ ] Show all features
  - [ ] Include tests
  - [ ] Include CI/CD
- [ ] 20.4: Create tutorials
  - [ ] Getting started
  - [ ] Adding features
  - [ ] Testing guide
  - [ ] Deployment guide
- [ ] 20.5: Create templates
  - [ ] Project templates
  - [ ] Feature templates
  - [ ] Test templates
  - [ ] CI/CD templates

---

## Migration-Specific Acceptance Criteria

For all migration tickets (Phase 0.5, 1.5, 3.5, 5.5, 6.5, 6.6):
- [ ] Original functionality preserved (where applicable)
- [ ] **All domain-specific code removed** (not ported)
- [ ] Tests achieve >90% coverage
- [ ] Performance benchmarks established
- [ ] No performance regressions
- [ ] All imports updated
- [ ] `make ci-local` passes
- [ ] Documentation updated

## General Acceptance Criteria for ALL Tickets:
- [ ] Tests written with >90% coverage for new code
- [ ] Performance benchmarks added (where applicable)
- [ ] `make ci-local` passes
- [ ] No architecture violations
- [ ] Documentation updated
- [ ] PR created with proper description
- [ ] CI/CD pipeline green

## Order of Execution:
1. **Phase 0 MUST be completed first** (Tickets 1-3)
2. **Phase 0.5** can run in parallel with Phase 0
3. **Phase 1 next** (Tickets 4-6)
4. **Phase 1.5 migrations** can begin after Phase 1
5. **Phases 2-6** can be worked on in parallel after their dependencies are met
6. **Phase 6.5** and **6.6** handle test and build migration
7. **Phase 7 should be last** to ensure everything is clean

## Summary
- **Total Tickets**: 42 (was 30, was 20)
- **New Migration Tickets**: 22
- **Total Subtasks**: 250+
- **Estimated Effort**: 8-10 weeks with dedicated team
- **Critical Path**: Phase 0 → Phase 0.5 → Phase 1 → Phase 1.5 → Other phases in parallel

## Key Additions from Previous Plan:
1. **Phase 0.5** - Migrates root application files (2 tickets)
2. **Expanded Phase 1.5** - All atoms migration (8 tickets vs 5)
3. **Expanded Phase 3.5** - Database and molecules migration (2 tickets vs 1)
4. **Expanded Phase 5.5** - Complete organisms migration (2 tickets vs 1)
5. **Phase 6.5** - Testing infrastructure migration (3 tickets)
6. **Phase 6.6** - Build configuration migration (1 ticket)
7. **Domain-specific removal** - Not porting, completely removing fantasy code
8. **Import dependency analysis** - Systematic approach to updating imports

This ensures **EVERY EXISTING FILE** goes through proper migration workflow with CI validation while completely removing domain-specific code!