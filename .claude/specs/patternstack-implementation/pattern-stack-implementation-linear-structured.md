# Pattern Stack Implementation - Linear Project Structure

> **Note**: This implementation plan is the result of the design process documented in [ADR-001: Pattern Stack Framework Design Process](../../../docs/patterns/ADR-001-pattern-stack-framework-design.md)

## Design Evolution & Current Status

This implementation plan has evolved through iterative AI-assisted design. The original plan (below) focused on migrating from FantasyHoops. The **current architecture** has evolved to:

### Updated Framework Architecture (2025-01-11)

Based on our design iteration, the framework now features:

1. **7 Core Patterns** (replacing simple migration):
   - EventPattern (formerly TransactionalPattern)
   - CatalogPattern
   - ActorPattern
   - TemporalPattern
   - HierarchicalPattern
   - CategoricalPattern
   - RelationalPattern

2. **Progressive Enhancement Approach**:
   - Magic Mode (single-file features)
   - Enhanced Magic (add custom logic)
   - Explicit Mode (full control)

3. **Configuration via Inner Pattern Class**:
   ```python
   class Order(EventPattern):
       class Pattern:  # Not PatternMeta - this is PatternStack!
           reference_prefix = "ORD"
           reference_reset = "yearly"
   ```

### Design Artifacts Created

The following documents define the new architecture:

1. **[Core Patterns Analysis](../../../docs/patterns/pattern-stack-abstraction-analysis.md)** - Defines the 7 core patterns with real-world validation
2. **[Framework Architecture v2](../../../docs/patterns/pattern-stack-framework-architecture-v2.md)** - Complete technical architecture with vertical slices
3. **[Progressive Enhancement](../../../docs/patterns/pattern-stack-progressive-enhancement.md)** - Three-stage development approach
4. **[Multi-Pattern Examples](../../../docs/patterns/pattern-stack-multi-pattern-examples.md)** - How to combine patterns for complex entities
5. **[Updated Roadmap](../../../docs/patterns/pattern-stack-roadmap.md)** - New timeline with BE-10 through BE-27

### New Implementation Plan (Supersedes Below)

The updated implementation focuses on:
- **Phase 1 (4 weeks)**: Core Framework & Patterns (BE-10 to BE-18)
- **Phase 2 (2 weeks)**: Progressive Enhancement Support (BE-19 to BE-23)
- **Phase 3 (2 weeks)**: Enterprise Features (BE-24 to BE-27)

See the [Updated Roadmap](../../../docs/patterns/pattern-stack-roadmap.md) for details.

---

## Original Implementation Plan (For Reference)

## Implementation Status

### ✅ Created in Linear (2025-07-30)
- **Project**: Pattern Stack Framework Implementation (linked to PTS and BE teams)
- **Milestones**: M0-CICD (Week 1), M5-TESTING (Week 8)
- **Epics Created**:
  - PTS-4: CI/CD Infrastructure Setup (Urgent, critical-path)
  - PTS-8: Testing Infrastructure (Medium priority)
- **Issues Created**:
  - PTS-5: Set up GitHub Actions CI/CD Pipeline (3 days)
  - PTS-6: Implement Performance Benchmarking Infrastructure (2 days)
  - PTS-7: Update Makefile for CI/CD Support (1 day)
  - PTS-9: Create pattern_stack/testing Package (2 days)
  - BE-1: Migrate Test Infrastructure (2 days)
  - PTS-10: Create Architecture Testing Tools (2 days)

### 🔲 To Be Created
- Remaining milestones: M1-IDENTITY, M2-ATOMS, M3-FEATURES, M4-ORGANISMS, M6-DOCS
- Remaining epics: Package Identity, Root Migration, Atoms Migration, Security/Auth, Molecules, CLI/API, Database Migration, Cleanup/Docs

## Linear Project Configuration

### Project Details
- **Project Name**: Pattern Stack Framework Implementation
- **Description**: Extract reusable Atomic Architecture framework from FantasyHoops
- **Status**: Active
- **Lead**: TBD
- **Duration**: 8-10 weeks (estimated)

### Team Structure (Hierarchical)
- **PTS**: Pattern Stack Team (epics, cross-cutting concerns, DevOps/infrastructure)
- **BE**: Backend Patterns Team (backend implementation, children of PTS epics)
- **FRO**: Frontend Patterns Team (frontend implementation if needed, children of PTS epics)
- Note: Epics are created in PTS team, with implementation issues as children in BE/FRO teams

### Labels/Tags
- `infrastructure` - CI/CD, build tools, deployment
- `migration` - Code migration from existing app
- `core` - Core framework functionality
- `auth` - Authentication system
- `testing` - Testing infrastructure
- `cli` - Command-line interface
- `api` - API layer
- `cleanup` - Code cleanup and refactoring
- `docs` - Documentation
- `critical-path` - Blocking other work
- `performance` - Performance-critical components

### Milestones

#### Milestone: Phase 0 - CI/CD Foundation
- **Code**: M0-CICD
- **Target**: Week 1
- **Description**: Establish CI/CD infrastructure (BLOCKER)

#### Milestone: Phase 1 - Package Identity
- **Code**: M1-IDENTITY
- **Target**: Week 2
- **Description**: Package restructuring and core setup

#### Milestone: Phase 2 - Atoms Migration
- **Code**: M2-ATOMS
- **Target**: Week 3-4
- **Description**: Migrate and complete atoms layer

#### Milestone: Phase 3 - Features & Molecules
- **Code**: M3-FEATURES
- **Target**: Week 5-6
- **Description**: Complete features and molecules layers

#### Milestone: Phase 4 - Organisms & CLI
- **Code**: M4-ORGANISMS
- **Target**: Week 7
- **Description**: Complete organisms layer and CLI

#### Milestone: Phase 5 - Testing & Polish
- **Code**: M5-TESTING
- **Target**: Week 8
- **Description**: Testing infrastructure and final cleanup

#### Milestone: Phase 6 - Documentation
- **Code**: M6-DOCS
- **Target**: Week 9-10
- **Description**: Documentation and examples

---

## Linear Epic Structure

### EPIC: CI/CD Infrastructure Setup ✅
- **Epic Code**: PTS-4 (Created as PTS-001)
- **Title**: Establish CI/CD Pipeline and Performance Benchmarking
- **Milestone**: M0-CICD ✅
- **Team**: PTS ✅
- **Labels**: `Epic`, `critical-path` ✅
- **Priority**: Urgent ✅
- **Size**: L (5-8 days)
- **Description**: Set up GitHub Actions CI/CD pipeline with testing, linting, type checking, and performance benchmarking. This is a blocker for all other work.
- **Status**: Created in Linear

#### Issues:

##### ISSUE: GitHub Actions CI Pipeline ✅
- **Issue Code**: PTS-5 (Created as PTS-002)
- **Parent**: PTS-4
- **Title**: Set up GitHub Actions CI/CD Pipeline
- **Team**: PTS ✅
- **Labels**: `Task` ✅
- **Priority**: Urgent ✅
- **Estimate**: 3 days ✅
- **Acceptance Criteria**:
  - [ ] GitHub Actions workflow created
  - [ ] Test job with coverage enforcement (80%)
  - [ ] Code quality checks (ruff, mypy)
  - [ ] Architecture validation integrated
  - [ ] Branch protection rules configured

##### ISSUE: Performance Benchmarking System ✅
- **Issue Code**: PTS-6 (Created as PTS-003)
- **Parent**: PTS-4
- **Title**: Implement Performance Benchmarking Infrastructure
- **Team**: PTS ✅
- **Labels**: `Task` ✅
- **Priority**: High ✅
- **Estimate**: 2 days ✅
- **Acceptance Criteria**:
  - [ ] Benchmarking framework implemented
  - [ ] CI integration for performance regression detection
  - [ ] Example benchmarks created
  - [ ] Documentation for benchmark writing

##### ISSUE: Makefile CI Support ✅
- **Issue Code**: PTS-7 (Created as PTS-004)
- **Parent**: PTS-4
- **Title**: Update Makefile for CI/CD Support
- **Team**: PTS ✅
- **Labels**: `Task` ✅
- **Priority**: High ✅
- **Estimate**: 1 day ✅
- **Acceptance Criteria**:
  - [ ] CI/CD make targets added
  - [ ] Benchmark targets implemented
  - [ ] All targets use `uv run`
  - [ ] Pre-push hooks configured

---

### EPIC: Package Identity and Structure
- **Epic Code**: PTS-005
- **Title**: Rename and Restructure Package to Pattern Stack
- **Milestone**: M1-IDENTITY
- **Team**: PTS
- **Labels**: `core`, `migration`
- **Priority**: High
- **Size**: M (3-5 days)
- **Description**: Transform the package from fantasyhoops to pattern-stack, including directory restructuring and core framework setup.

#### Issues:

##### ISSUE: Package Rename
- **Issue Code**: BE-001
- **Parent**: PTS-005
- **Title**: Rename Package to pattern-stack
- **Team**: BE
- **Labels**: `core`, `migration`
- **Priority**: High
- **Estimate**: 1 day
- **Acceptance Criteria**:
  - [ ] pyproject.toml updated with new name
  - [ ] Domain-specific metadata removed
  - [ ] CLI entry point configured
  - [ ] Package builds correctly

##### ISSUE: Directory Restructuring
- **Issue Code**: BE-002
- **Parent**: PTS-005
- **Title**: Restructure app/ to pattern_stack/
- **Team**: BE
- **Labels**: `core`, `migration`
- **Priority**: High
- **Estimate**: 2 days
- **Dependencies**: BE-001
- **Acceptance Criteria**:
  - [ ] All directories moved to pattern_stack/
  - [ ] All imports updated throughout codebase
  - [ ] Tests passing with new structure
  - [ ] No broken references

##### ISSUE: Core Framework Directory
- **Issue Code**: BE-003
- **Parent**: PTS-005
- **Title**: Create Core Framework Components
- **Team**: BE
- **Labels**: `core`
- **Priority**: Medium
- **Estimate**: 2 days
- **Dependencies**: BE-002
- **Acceptance Criteria**:
  - [ ] AtomicLoader implemented
  - [ ] Domain Registry created
  - [ ] Architecture Validator moved to core
  - [ ] >90% test coverage

---

### EPIC: Root Application Migration
- **Epic Code**: BE-004
- **Title**: Migrate Root Application Structure
- **Milestone**: M1-IDENTITY
- **Team**: BE
- **Labels**: `migration`, `cleanup`
- **Priority**: High
- **Size**: S (1-2 days)
- **Description**: Clean up root application files and resolve duplications.

#### Issues:

##### ISSUE: Migrate Root main.py
- **Issue Code**: BE-005
- **Parent**: BE-004
- **Title**: Migrate and Clean Root Application Entry Point
- **Team**: BE
- **Labels**: `migration`, `cleanup`
- **Priority**: High
- **Estimate**: 1 day
- **Acceptance Criteria**:
  - [ ] Canonical main.py version selected
  - [ ] Fantasy-specific content removed
  - [ ] Application starts correctly
  - [ ] Health check endpoint works

##### ISSUE: Root Package Metadata
- **Issue Code**: BE-006
- **Parent**: BE-004
- **Title**: Clean Root Package Metadata
- **Team**: BE
- **Labels**: `migration`, `cleanup`
- **Priority**: Medium
- **Estimate**: 0.5 days
- **Acceptance Criteria**:
  - [ ] py.typed marker in correct location
  - [ ] Duplicate files removed
  - [ ] Package structure verified

---

### EPIC: Atoms Layer Migration
- **Epic Code**: BE-007
- **Title**: Migrate Existing Atoms Components
- **Milestone**: M2-ATOMS
- **Team**: BE
- **Labels**: `migration`, `core`
- **Priority**: High
- **Size**: XL (8-10 days)
- **Description**: Migrate all existing atoms components, removing domain-specific code and generalizing for framework use.

#### Issues:

##### ISSUE: Migrate atoms/api
- **Issue Code**: BE-008
- **Parent**: BE-007
- **Title**: Migrate and Generalize API Atoms
- **Team**: BE
- **Labels**: `migration`, `api`, `core`
- **Priority**: High
- **Estimate**: 2 days
- **Acceptance Criteria**:
  - [ ] Tests written first (TDD)
  - [ ] Fantasy-specific code removed
  - [ ] Generic error handling
  - [ ] Performance benchmarks established
  - [ ] >90% coverage

##### ISSUE: Migrate atoms/data
- **Issue Code**: BE-009
- **Parent**: BE-007
- **Title**: Migrate Database and Data Atoms
- **Team**: BE
- **Labels**: `migration`, `core`
- **Priority**: High
- **Estimate**: 2 days
- **Acceptance Criteria**:
  - [ ] Tests written first
  - [ ] Generic database utilities
  - [ ] Domain-agnostic mixins
  - [ ] Performance benchmarks for DB ops
  - [ ] >90% coverage

##### ISSUE: Migrate atoms/shared
- **Issue Code**: BE-010
- **Parent**: BE-007
- **Title**: Migrate Shared Atoms Components
- **Team**: BE
- **Labels**: `migration`, `core`
- **Priority**: Medium
- **Estimate**: 1.5 days
- **Acceptance Criteria**:
  - [ ] Event system migrated
  - [ ] Config loader enhanced
  - [ ] Logging integration added
  - [ ] Common decorators implemented

##### ISSUE: Migrate atoms/validators
- **Issue Code**: BE-011
- **Parent**: BE-007
- **Title**: Migrate Validation Atoms
- **Team**: BE
- **Labels**: `migration`, `core`
- **Priority**: Medium
- **Estimate**: 1 day
- **Acceptance Criteria**:
  - [ ] Domain-agnostic validators
  - [ ] Common validators added
  - [ ] Usage patterns documented

##### ISSUE: Clean atoms/config
- **Issue Code**: BE-012
- **Parent**: BE-007
- **Title**: Clean Configuration Settings
- **Team**: BE
- **Labels**: `migration`, `cleanup`
- **Priority**: High
- **Estimate**: 1 day
- **Acceptance Criteria**:
  - [ ] Fantasy-specific settings removed
  - [ ] Generic framework defaults
  - [ ] Environment validation tests

##### ISSUE: Handle Duplications
- **Issue Code**: BE-013
- **Parent**: BE-007
- **Title**: Resolve Atoms Layer Duplications
- **Team**: BE
- **Labels**: `migration`, `cleanup`
- **Priority**: Medium
- **Estimate**: 0.5 days
- **Dependencies**: BE-009
- **Acceptance Criteria**:
  - [ ] database.py duplication resolved
  - [ ] All imports updated
  - [ ] Functionality preserved

---

### EPIC: Security and Auth Implementation
- **Epic Code**: BE-014
- **Title**: Implement Security Atoms and Auth Features
- **Milestone**: M2-ATOMS
- **Team**: BE
- **Labels**: `auth`, `core`, `security`
- **Priority**: High
- **Size**: L (5-8 days)
- **Description**: Build complete authentication and security system for the framework.

#### Issues:

##### ISSUE: Security Atoms
- **Issue Code**: BE-015
- **Parent**: BE-014
- **Title**: Implement atoms/security Components
- **Team**: BE
- **Labels**: `auth`, `security`, `core`
- **Priority**: High
- **Estimate**: 2 days
- **Acceptance Criteria**:
  - [ ] Password hashing with bcrypt (<200ms)
  - [ ] JWT token generation (<10ms)
  - [ ] Permission decorators
  - [ ] >90% test coverage

##### ISSUE: Auth Feature
- **Issue Code**: BE-016
- **Parent**: BE-014
- **Title**: Implement features/auth Components
- **Team**: BE
- **Labels**: `auth`, `core`
- **Priority**: High
- **Estimate**: 2 days
- **Dependencies**: BE-015
- **Acceptance Criteria**:
  - [ ] Auth models and schemas
  - [ ] Login/logout service
  - [ ] Token refresh logic
  - [ ] Performance benchmarks

##### ISSUE: User Management
- **Issue Code**: BE-017
- **Parent**: BE-014
- **Title**: Clean and Complete features/users
- **Team**: BE
- **Labels**: `auth`, `core`
- **Priority**: High
- **Estimate**: 2 days
- **Acceptance Criteria**:
  - [ ] Generic user model
  - [ ] Complete CRUD operations
  - [ ] User schemas
  - [ ] Soft delete support

---

### EPIC: Molecules Layer Implementation
- **Epic Code**: BE-018
- **Title**: Build Molecules Layer with Workflows and APIs
- **Milestone**: M3-FEATURES
- **Team**: BE
- **Labels**: `core`
- **Priority**: Medium
- **Size**: L (5-8 days)
- **Description**: Implement the molecules layer with business logic orchestration.

#### Issues:

##### ISSUE: Migrate Auth Dependencies
- **Issue Code**: BE-019
- **Parent**: BE-018
- **Title**: Migrate molecules/auth Dependencies
- **Team**: BE
- **Labels**: `migration`, `auth`
- **Priority**: High
- **Estimate**: 1.5 days
- **Acceptance Criteria**:
  - [ ] Real JWT validation
  - [ ] Mock user removed
  - [ ] Proper session management

##### ISSUE: Molecules Structure
- **Issue Code**: BE-020
- **Parent**: BE-018
- **Title**: Create Molecules Layer Structure
- **Team**: BE
- **Labels**: `core`
- **Priority**: Medium
- **Estimate**: 1 day
- **Dependencies**: BE-019
- **Acceptance Criteria**:
  - [ ] entities/ workflows/ apis/ structure
  - [ ] Base classes created
  - [ ] Examples provided

##### ISSUE: Auth Workflows
- **Issue Code**: BE-021
- **Parent**: BE-018
- **Title**: Implement Authentication Workflows
- **Team**: BE
- **Labels**: `auth`, `core`
- **Priority**: High
- **Estimate**: 2 days
- **Dependencies**: BE-020
- **Acceptance Criteria**:
  - [ ] Login workflow with events
  - [ ] Registration workflow
  - [ ] Token refresh workflow
  - [ ] >90% test coverage

##### ISSUE: API Facades
- **Issue Code**: BE-022
- **Parent**: BE-018
- **Title**: Implement Entity and API Layers
- **Team**: BE
- **Labels**: `core`, `api`
- **Priority**: Medium
- **Estimate**: 2 days
- **Dependencies**: BE-020
- **Acceptance Criteria**:
  - [ ] User entity with business logic
  - [ ] Permission-aware API facades
  - [ ] Error handling
  - [ ] >90% coverage

---

### EPIC: CLI and API Implementation
- **Epic Code**: PTS-006
- **Title**: Build CLI Tools and Clean API Layer
- **Milestone**: M4-ORGANISMS
- **Team**: PTS
- **Labels**: `cli`, `api`
- **Priority**: High
- **Size**: L (5-8 days)
- **Description**: Create developer CLI tools and clean up the API layer. This is cross-cutting as CLI tools will be used by all teams.

#### Issues:

##### ISSUE: CLI Implementation
- **Issue Code**: PTS-007
- **Parent**: PTS-006
- **Title**: Implement Pattern Stack CLI
- **Team**: PTS
- **Labels**: `cli`, `core`
- **Priority**: High
- **Estimate**: 3 days
- **Acceptance Criteria**:
  - [ ] Main CLI with Click
  - [ ] init command for scaffolding
  - [ ] validate command for architecture
  - [ ] migrate command for database
  - [ ] Comprehensive tests

##### ISSUE: API Cleanup
- **Issue Code**: BE-023
- **Parent**: PTS-006
- **Title**: Clean organisms/api Layer
- **Team**: BE
- **Labels**: `api`, `cleanup`
- **Priority**: High
- **Estimate**: 2 days
- **Dependencies**: BE-022
- **Acceptance Criteria**:
  - [ ] Domain-specific endpoints removed
  - [ ] Auth endpoints implemented
  - [ ] User endpoints with permissions
  - [ ] >90% test coverage

##### ISSUE: API Migration
- **Issue Code**: BE-024
- **Parent**: PTS-006
- **Title**: Complete API Layer Migration
- **Team**: BE
- **Labels**: `migration`, `api`
- **Priority**: High
- **Estimate**: 1 day
- **Dependencies**: BE-023
- **Acceptance Criteria**:
  - [ ] Router configuration cleaned
  - [ ] Dependencies updated
  - [ ] API performance benchmarks

---

### EPIC: Testing Infrastructure ✅
- **Epic Code**: PTS-8 (Created as PTS-008)
- **Title**: Build Framework Testing Infrastructure
- **Milestone**: M5-TESTING ✅
- **Team**: PTS ✅
- **Labels**: `Epic` ✅
- **Priority**: Medium ✅
- **Size**: M (3-5 days)
- **Description**: Create reusable testing utilities and migrate existing test infrastructure. This is cross-cutting infrastructure that all teams will use.
- **Status**: Created in Linear

#### Issues:

##### ISSUE: Testing Package ✅
- **Issue Code**: PTS-9 (Created as PTS-009)
- **Parent**: PTS-8
- **Title**: Create pattern_stack/testing Package
- **Team**: PTS ✅
- **Labels**: `Task` ✅
- **Priority**: Medium ✅
- **Estimate**: 2 days ✅
- **Acceptance Criteria**:
  - [ ] Base test classes
  - [ ] Test factories
  - [ ] Fixture utilities
  - [ ] Documentation

##### ISSUE: Test Migration ✅
- **Issue Code**: BE-1 (Created as BE-025)
- **Parent**: PTS-8
- **Title**: Migrate Test Infrastructure
- **Team**: BE ✅
- **Labels**: `Task`, `Migration` ✅
- **Priority**: Medium ✅
- **Estimate**: 2 days ✅
- **Dependencies**: PTS-9
- **Acceptance Criteria**:
  - [ ] Base test classes migrated
  - [ ] Fixtures cleaned up
  - [ ] Domain tests removed
  - [ ] Test configuration updated

##### ISSUE: Architecture Testing ✅
- **Issue Code**: PTS-10 (Created as PTS-010)
- **Parent**: PTS-8
- **Title**: Create Architecture Testing Tools
- **Team**: PTS ✅
- **Labels**: `Task` ✅
- **Priority**: Medium ✅
- **Estimate**: 2 days ✅
- **Acceptance Criteria**:
  - [ ] Pytest plugin for validation
  - [ ] Project analyzer
  - [ ] Customizable rules
  - [ ] CI integration

---

### EPIC: Database Migration
- **Epic Code**: BE-026
- **Title**: Clean Database Migrations and Configuration
- **Milestone**: M3-FEATURES
- **Team**: BE
- **Labels**: `migration`, `cleanup`
- **Priority**: High
- **Size**: S (1-2 days)
- **Description**: Remove domain-specific migrations and create fresh framework base.

#### Issues:

##### ISSUE: Alembic Migration
- **Issue Code**: BE-027
- **Parent**: BE-026
- **Title**: Clean and Reset Alembic Migrations
- **Team**: BE
- **Labels**: `migration`, `cleanup`
- **Priority**: High
- **Estimate**: 1 day
- **Acceptance Criteria**:
  - [ ] All domain migrations removed
  - [ ] Fresh base migration created
  - [ ] Alembic config updated
  - [ ] Migration tests pass

---

### EPIC: Final Cleanup and Documentation
- **Epic Code**: PTS-011
- **Title**: Remove Domain Code and Create Documentation
- **Milestone**: M6-DOCS
- **Team**: PTS
- **Labels**: `cleanup`, `docs`
- **Priority**: Medium
- **Size**: L (5-8 days)
- **Description**: Final cleanup pass and comprehensive documentation creation. Documentation is cross-team concern.

#### Issues:

##### ISSUE: Domain Cleanup
- **Issue Code**: BE-028
- **Parent**: PTS-011
- **Title**: Remove All Domain-Specific Code
- **Team**: BE
- **Labels**: `cleanup`
- **Priority**: High
- **Estimate**: 2 days
- **Acceptance Criteria**:
  - [ ] No fantasy/NBA references
  - [ ] Generic database names
  - [ ] Clean configuration
  - [ ] All tests pass

##### ISSUE: Documentation
- **Issue Code**: PTS-012
- **Parent**: PTS-011
- **Title**: Create Framework Documentation
- **Team**: PTS
- **Labels**: `docs`
- **Priority**: Medium
- **Estimate**: 3 days
- **Acceptance Criteria**:
  - [ ] README.md updated
  - [ ] Architecture guide
  - [ ] API reference
  - [ ] CLI documentation

##### ISSUE: Examples
- **Issue Code**: PTS-013
- **Parent**: PTS-011
- **Title**: Create Example Projects and Templates
- **Team**: PTS
- **Labels**: `docs`
- **Priority**: Medium
- **Estimate**: 2 days
- **Dependencies**: PTS-012
- **Acceptance Criteria**:
  - [ ] Basic example app
  - [ ] Project templates
  - [ ] Tutorial guides
  - [ ] CI/CD templates

---

## Issue Sizing Guidelines

### Small (S) - 0.5-1 day
- Simple file moves or renames
- Configuration updates
- Small bug fixes
- Documentation updates

### Medium (M) - 1-2 days
- Single component implementation
- Moderate refactoring
- Test suite creation
- Integration work

### Large (L) - 3-5 days
- Complex feature implementation
- Major refactoring
- Cross-cutting concerns
- Performance optimization

### Extra Large (XL) - 5+ days
- Should be broken down into smaller issues
- Only for tracking purposes

---

## Linear Workflow States

1. **Backlog** - Not yet started
2. **Todo** - Ready to start
3. **In Progress** - Active development
4. **In Review** - PR submitted
5. **Done** - Merged to main

---

## Dependencies Graph

```
PTS-001 (CI/CD)
    ↓
PTS-005 (Package Identity) ← BE-004 (Root Migration)
    ↓
BE-007 (Atoms Migration) → BE-014 (Security/Auth)
    ↓                           ↓
BE-026 (Database)           BE-018 (Molecules)
    ↓                           ↓
PTS-008 (Testing)           PTS-006 (CLI/API)
    ↓                           ↓
    └─────── PTS-011 (Cleanup/Docs) ←────┘
```

---

## Success Metrics

- **Code Coverage**: Maintain >90% on all new code
- **Performance**: No regressions from benchmarks
- **Architecture**: 100% compliance with atomic architecture
- **Documentation**: 100% of public APIs documented
- **CI/CD**: All checks passing on every PR

---

## Risk Mitigation

### High-Risk Items:
1. **PTS-001**: CI/CD setup - blocks everything else
2. **BE-007**: Atoms migration - core functionality
3. **BE-014**: Auth system - security critical

### Mitigation Strategies:
- Start high-risk items first
- Pair programming on critical components
- Extensive test coverage
- Performance benchmarks from day 1
- Regular architecture validation

---

## Notes for Linear Setup

1. Create epics in appropriate teams:
   - PTS for cross-team/infrastructure epics
   - BE for backend-specific epics
   - FRO for frontend-specific epics (if needed)
2. Create issues in dependency order with proper parent links
3. Add team assignments based on work type:
   - Infrastructure/DevOps → PTS
   - Backend implementation → BE
   - Frontend implementation → FRO
4. Set up automation rules for:
   - Auto-close issues when PR merges
   - Auto-move to "In Review" when PR opens
   - Notifications for blocked issues
5. Create views for:
   - Critical path items
   - Migration work
   - By team
   - By milestone
