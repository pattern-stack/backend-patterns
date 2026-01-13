# Integration Subsystem - Orchestration Guide

> **Purpose**: Guide for orchestrator agent to delegate implementation phases to background sub-agents.
> **Source Spec**: `specs/integration-pattern-plan.md`
> **Created**: 2025-01-11
> **Last Updated**: 2025-01-13

---

## Progress Summary

### Completed Work

| Phase | Status | PR | Notes |
|-------|--------|-----|-------|
| **Phase 1: Jobs Subsystem** | ✅ Complete | [#346](https://github.com/pattern-stack/backend-patterns/pull/346) | Merged to main |
| **Phase 2: Core Sync Infrastructure** | ✅ Complete | [#347](https://github.com/pattern-stack/backend-patterns/pull/347) | SyncRecord + IntegrationMixin |
| **Phase 2b: State Resolution** | ✅ Complete | TBD | ProviderState + StateMapping + Services |
| **Phase 3: DI Registry** | ✅ Complete | TBD | IntegrationConfig + IntegrationRegistry |
| Phase 4: Webhook Router | ⏳ Pending | - | Requires Phase 3 |
| Phase 5: Sync Service | ⏳ Pending | - | Requires Phase 4 |
| Phase 6: Demo | ⏳ Pending | - | Requires Phase 5 |

### Key Design Changes from Original Plan

**Phase 1 Refactor**: During implementation, we simplified the architecture to mirror the events subsystem:

| Original Plan | Actual Implementation | Rationale |
|--------------|----------------------|-----------|
| `Job` dataclass + `JobRecord` model | `JobRecord` only | Eliminates conversion layer, mirrors events pattern |
| `queue_job_id` separate from `id` | Use `id` as job identifier | Simpler, server-generated for DB, client-generated for memory |
| Convert between types | No conversion needed | Both backends return `JobRecord` directly |

This change removed ~200 lines of conversion code and type ignores.

**Phase 2 Refactor**: During design discussion, we revised the sync metadata storage approach:

| Original Plan | Actual Implementation | Rationale |
|--------------|----------------------|-----------|
| JSONB `sync_status` field on model | Separate `SyncRecord` table | Queryable, proper indexes, supports multi-provider |
| IntegrationMixin adds columns | Marker mixin + methods only | Clean models, single source of truth in SyncRecord |
| IntegrationCapability in Phase 2 | Deferred to Phase 3 | Focus on core pattern first |
| State resolution in Phase 2 | Deferred to Phase 2b | Validate entity↔external_id mapping first |
| Connection model in Phase 2 | Deferred to Phase 3 | Needs workspace/tenancy design |

Reference: geography-patterns `sync_engine` for prior art on sync infrastructure.

---

## Overview

This document defines how to orchestrate the incremental implementation of the Integration Subsystem using background agents. The orchestrator reads this document and delegates each phase to specialized sub-agents.

### PR Strategy

| PR | Phases | Branch | Deliverable | Status |
|----|--------|--------|-------------|--------|
| **PR1** | 1 | `integration-implementation` | Jobs subsystem | ✅ Merged |
| **PR2** | 2 | `feature/phase2-sync-infrastructure` | SyncRecord + IntegrationMixin | ✅ Merged |
| **PR3** | 2b | `feature/phase2b-state-resolution` | State Resolution | ✅ Ready for review |
| **PR4** | 3 | `feature/phase3-registry` | IntegrationRegistry | ✅ Ready for review |
| **PR5** | 4, 5, 6 | `feature/integration-service-demo` | Router, Service, Jira Demo | ⏳ Pending |

### Dependency Graph

```
Phase 1: Jobs Subsystem ✅
    │
    ▼
Phase 2: Core Sync Infrastructure ✅ (SyncRecord + IntegrationMixin)
    │
═══════════════════════════════════════════════════ PR2 ✅
    │
    ▼
Phase 2b: State Resolution ✅ (ProviderState, StateMapping, Services)
    │
═══════════════════════════════════════════════════ PR3 ✅
    │
    ▼
Phase 3: DI Registry ✅ (IntegrationConfig, IntegrationRegistry)
    │
═══════════════════════════════════════════════════ PR4 ✅
    │
    ▼
Phase 4: Webhook Router ← NEXT
    │
    ▼
Phase 5: Sync Service
    │
    ▼
Phase 6: Demo
    │
═══════════════════════════════════════════════════ PR5
```

---

## Orchestration Protocol

### Before Starting

1. Ensure you're on the correct branch for the PR
2. Verify the source spec is up to date
3. Run `make ci` to ensure clean starting state

### Phase Execution Pattern

For each phase:

```
1. DELEGATE   → Spawn background agent with phase prompt
2. MONITOR    → Check agent output file periodically
3. VERIFY     → Run verification commands when complete
4. GATE       → Confirm quality gate passes before next phase
```

### Quality Gate (All Phases)

After each phase, run:
```bash
make lint && make typecheck && make test
```

All must pass before proceeding to next phase.

---

## Phase 1: Jobs Subsystem ✅ COMPLETE

> **Status**: Merged in PR #346
> **Completed**: 2025-01-12
> **Branch**: `integration-implementation`

### What Was Built

```
pattern_stack/atoms/jobs/
├── __init__.py          # Module singleton (configure_jobs, get_job_queue, reset_jobs)
├── types.py             # JobStatus enum, JobConfig, JobResult dataclasses
├── models.py            # JobRecord SQLAlchemy model
├── protocol.py          # JobQueue Protocol
├── worker.py            # Worker with semaphore concurrency control
└── backends/
    ├── __init__.py
    ├── memory.py        # InMemoryBackend (for dev/test)
    └── database.py      # DatabaseBackend (for production)

pattern_stack/__tests__/atoms/jobs/
├── __init__.py
├── conftest.py
├── test_types.py
├── test_protocol.py
├── test_memory_backend.py
├── test_database_backend.py
└── test_worker.py
```

### Key Implementation Details

**Architecture Pattern** (mirrors events subsystem):
- `JobRecord` is the primary type (SQLAlchemy model used everywhere)
- No separate `Job` dataclass - eliminates conversion layer
- Memory backend generates `id` client-side with `uuid4()`
- Database backend uses `server_default` for `id` generation

**JobQueue Protocol**:
```python
async def enqueue(job_type: str, payload: dict, priority: int = 0) -> JobRecord
async def dequeue() -> JobRecord | None
async def complete(job_id: UUID, result: dict | None = None) -> None
async def fail(job_id: UUID, error: str) -> None
def register_handler(job_type: str, handler: Callable) -> None
def get_handler(job_type: str) -> Callable | None
async def get_job(job_id: UUID) -> JobRecord | None
```

**Test Coverage**: 44 tests passing (11 skipped - architecture + postgres integration)

### Exit Criteria (All Met)

- [x] All 8 source files created (7 + backends/__init__.py)
- [x] All 7 test files created
- [x] `make lint` passes
- [x] `make typecheck` passes
- [x] All jobs tests pass
- [x] PR merged to main

---

## Phase 2: Core Sync Infrastructure

> **Revised**: 2025-01-12 - Simplified based on design discussion

### Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Sync metadata storage | Separate `SyncRecord` table | Supports multiple providers per entity type, queryable, proper indexes |
| Mixin approach | Marker + methods (no columns) | Clean models, lookup via entity_type + entity_id |
| Multi-tenancy | Deferred (single-tenant for now) | Validate core pattern first, add Connection + workspace_id later |
| State resolution | Deferred to Phase 2b | Focus on core entity↔external_id mapping first |

### Dependencies

- **Requires**: Phase 1 complete (jobs subsystem)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement SyncRecord and IntegrationMixin"
```

### Prompt

```
Implement Phase 2 of the Integration Subsystem: Core Sync Infrastructure.

## Context
This phase creates the foundational sync record table and mixin for tracking
entity ↔ external system mappings.

## Prerequisites
Phase 1 (Jobs Subsystem) is complete. Verify with:
- `ls pattern_stack/atoms/jobs/` shows all files
- `uv run pytest pattern_stack/__tests__/atoms/jobs/ -v` passes

## Goal
Create SyncRecord model and IntegrationMixin for entity sync tracking.

## Files to Create

### 1. `atoms/integrations/__init__.py`
   - Public exports for the module

### 2. `atoms/integrations/types.py`
   - SyncStatus enum (PENDING, SYNCED, ERROR)
   - Basic type definitions

### 3. `atoms/integrations/models.py`
   - SyncRecord(Base) - Infrastructure table, NOT BasePattern
   - Fields:
     - id: UUID (PK)
     - entity_type: str (e.g., "Contact", "Deal")
     - entity_id: UUID (the local entity's ID)
     - provider: str (e.g., "jira", "salesforce") - placeholder for future connection_id
     - external_id: str (the ID in the external system)
     - last_job_id: UUID | None (FK to jobs, for traceability)
     - synced_at: datetime | None
     - status: SyncStatus
     - last_error: str | None
     - error_count: int (default 0)
     - created_at: datetime
     - updated_at: datetime
   - Constraints:
     - UniqueConstraint("entity_type", "entity_id", name="uq_sync_record_entity")
     - Index on (provider, external_id) for reverse lookups
   - Follow pattern in atoms/jobs/models.py for infrastructure tables

### 4. `atoms/integrations/mixins.py`
   - IntegrationMixin class
   - This is a MARKER mixin - does NOT add columns to the model
   - Provides async methods that query SyncRecord table:
     - get_sync_record(db: AsyncSession) -> SyncRecord | None
     - set_sync_record(db: AsyncSession, provider: str, external_id: str) -> SyncRecord
     - clear_sync_record(db: AsyncSession) -> None
   - Provides class methods:
     - find_by_external_id(db: AsyncSession, provider: str, external_id: str) -> Self | None
   - Uses self.__class__.__name__ as entity_type
   - Uses self.id as entity_id

### 5. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - `__init__.py`
   - `conftest.py` - fixtures for SyncRecord, test models with IntegrationMixin
   - `test_types.py` - SyncStatus enum
   - `test_models.py` - SyncRecord CRUD, constraints, indexes
   - `test_mixins.py` - IntegrationMixin methods, reverse lookup

## Key Patterns to Follow

1. Look at `atoms/jobs/models.py` for infrastructure table pattern (Base, not BasePattern)
2. Look at `atoms/data/mixins.py` for mixin patterns
3. Look at `atoms/jobs/__tests__/` for test structure

## Example Usage (for tests)

```python
# Model with IntegrationMixin
class Contact(ActorPattern, IntegrationMixin):
    __tablename__ = "contacts"
    name = Field(str, required=True)

# Using the mixin
contact = await contact_service.get(db, contact_id)
sync_record = await contact.get_sync_record(db)
if not sync_record:
    sync_record = await contact.set_sync_record(db, "jira", "PROJ-123")

# Reverse lookup
contact = await Contact.find_by_external_id(db, "jira", "PROJ-123")
```

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/ -v` - must pass

## Do NOT Create Yet (Deferred)
- Connection model (needs workspace/tenancy design)
- IntegrationCapability (needs Connection first)
- State resolution (ProviderState, StateMapping)
- IntegrationAdapter protocol
- Webhook infrastructure
- IntegrationRegistry
- IntegrationService
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/
ls -la pattern_stack/__tests__/atoms/integrations/

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/ -v --tb=short
```

### Exit Criteria

- [x] `atoms/integrations/__init__.py` created with exports
- [x] `atoms/integrations/types.py` with SyncStatus enum
- [x] `atoms/integrations/models.py` with SyncRecord model
- [x] `atoms/integrations/mixins.py` with IntegrationMixin
- [x] All test files created (5 files, 34 tests)
- [x] `make lint` passes
- [x] `make typecheck` passes
- [x] All integration tests pass

---

## PR2 Checkpoint ✅

Phase 2 completed 2025-01-12:

### Final Verification

```bash
# Full quality gate
make ci

# Full test suite
make test

# Verify no regressions
git diff --stat main
```

### PR Creation

```bash
# Create PR
gh pr create \
  --title "feat(integrations): add SyncRecord and IntegrationMixin for entity sync tracking" \
  --body "## Summary
- Adds SyncRecord infrastructure table for entity ↔ external_id mapping
- Adds IntegrationMixin marker with query methods
- Links to jobs subsystem via last_job_id for traceability

## Design Decisions
- SyncRecord is a separate table (not JSONB on model) for queryability
- IntegrationMixin is marker + methods (no columns added to models)
- Multi-tenancy (Connection, workspace_id) deferred to later phase

## Test Plan
- [ ] SyncRecord model tests pass
- [ ] IntegrationMixin tests pass
- [ ] Reverse lookup (find_by_external_id) works
- [ ] Full CI passes

🤖 Generated with Claude Code"
```

### Await PR Merge

Do NOT proceed to Phase 3 until PR2 is merged to main.

---

## Phase 2b: State Resolution ✅ COMPLETE

> **Status**: Complete
> **Completed**: 2025-01-13
> **Branch**: `feature/phase2b-state-resolution`

### What Was Built

```
pattern_stack/atoms/integrations/states/
├── __init__.py          # Module exports
├── models.py            # ProviderState, StateMapping (BasePattern)
├── patterns.py          # AUTO_MAP_PATTERNS, auto_map_state_name()
├── discovery.py         # StateDiscoveryService
└── mapper.py            # StateMappingService

pattern_stack/__tests__/atoms/integrations/states/
├── __init__.py
├── conftest.py          # Test fixtures
├── test_models.py       # ProviderState, StateMapping tests
├── test_patterns.py     # Auto-mapping pattern tests
├── test_discovery.py    # StateDiscoveryService tests
└── test_mapper.py       # StateMappingService tests
```

### Key Implementation Details

**ProviderState Model** (BasePattern - domain entity with history/soft-delete):
```python
class ProviderState(BasePattern):
    __tablename__ = "provider_states"

    provider = Field(str, required=True, index=True)      # "linear", "jira"
    entity_type = Field(str, required=True, index=True)   # "tasks", "contacts"
    remote_id = Field(str, required=True)                 # Provider's state ID
    remote_name = Field(str, required=True)               # "In Progress", "Done"
    remote_type = Field(str, nullable=True)               # Provider's category
    is_active = Field(bool, default=True, index=True)     # False if removed
    discovered_at = Field(datetime, required=True)
    last_seen_at = Field(datetime, required=True)
```

**StateMapping Model** (BasePattern):
```python
class StateMapping(BasePattern):
    __tablename__ = "state_mappings"

    provider_state_id = Field(UUID, foreign_key="provider_states.id", required=True)
    local_state = Field(str, required=True, index=True)   # "draft", "active", "done"
    direction = Field(str, default="both")                # "inbound", "outbound", "both"
    is_default = Field(bool, default=False)               # Default for outbound?
    mapped_by = Field(str, default="system")              # "system", "user", "auto"
```

**Auto-Mapping Patterns**:
```python
AUTO_MAP_PATTERNS = {
    "draft": ["backlog", "todo", "open", "new", ...],
    "active": ["in progress", "doing", "active", ...],
    "in_review": ["in review", "review", "qa", ...],
    "done": ["done", "completed", "closed", ...],
    "cancelled": ["cancelled", "canceled", "won't do", ...],
}
```

**Services**:
- `StateDiscoveryService`: Discovers states from providers, auto-maps common patterns
- `StateMappingService`: Resolves inbound/outbound state mappings during sync

### Test Coverage

- 137 tests total (96 new for Phase 2b)
- All tests passing
- lint + typecheck passing

### Exit Criteria (All Met)

- [x] `atoms/integrations/states/__init__.py` created
- [x] `atoms/integrations/states/models.py` with ProviderState, StateMapping
- [x] `atoms/integrations/states/patterns.py` with AUTO_MAP_PATTERNS
- [x] `atoms/integrations/states/discovery.py` with StateDiscoveryService
- [x] `atoms/integrations/states/mapper.py` with StateMappingService
- [x] All test files created (5 files)
- [x] `make lint` passes
- [x] `make typecheck` passes
- [x] All integration tests pass

---

## PR3 Checkpoint

Phase 2b completed 2025-01-13:

### Final Verification

```bash
# Full quality gate
make ci

# Full test suite
make test

# Verify no regressions
git diff --stat main
```

### PR Creation

```bash
gh pr create \
  --title "feat(integrations): add state resolution infrastructure" \
  --body "## Summary
- Adds ProviderState model for tracking external provider states
- Adds StateMapping model for state value mappings
- Adds StateDiscoveryService for discovering/refreshing states
- Adds StateMappingService for inbound/outbound state resolution
- Adds AUTO_MAP_PATTERNS for automatic state mapping

## Design Decisions
- ProviderState and StateMapping use BasePattern (domain entities)
- Bidirectional mapping support (inbound, outbound, both)
- Auto-mapping with fallback for zero-config scenarios
- is_default flag for selecting outbound state

## Test Plan
- [ ] ProviderState model tests pass
- [ ] StateMapping model tests pass
- [ ] StateDiscoveryService tests pass
- [ ] StateMappingService tests pass
- [ ] Auto-mapping pattern tests pass
- [ ] Full CI passes

🤖 Generated with Claude Code"
```

### Await PR Merge

Do NOT proceed to Phase 3 until PR3 is merged to main.

---

## Phase 3: DI Registry

### Dependencies

- **Requires**: PR1 merged to main

### Pre-Phase Setup

```bash
# Ensure on main with PR1 changes
git checkout main
git pull origin main

# Create PR2 branch
git checkout -b feature/integration-service-demo
```

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement IntegrationRegistry"
```

### Prompt

```
Implement Phase 3 of the Integration Subsystem: DI Registry.

## Context
Read the full specification at: specs/integration-pattern-plan.md (Section 6, Phase 3)

## Prerequisites
PR1 is merged. The following exist:
- atoms/jobs/ - Jobs subsystem
- atoms/integrations/mixins.py - IntegrationMixin
- atoms/capabilities/integration.py - IntegrationCapability

## Goal
Create IntegrationRegistry for adapter configuration with singleton pattern.

## Files to Create

1. `atoms/integrations/config.py`
   - @dataclass IntegrationConfig with providers list
   - @dataclass ProviderConfig with:
     - name, adapter_factory, webhook_secret
     - entities: dict[str, EntitySyncConfig]
     - retry_config: RetryConfig | None
   - @dataclass EntitySyncConfig (remote_entity, sync_mode, conflict_resolution, field_mapping)
   - @dataclass RetryConfig (max_attempts, backoff, delays)

2. `atoms/integrations/registry.py`
   - IntegrationRegistry class
   - register(provider, adapter_factory, webhook_secret, entities, retry_config)
   - get_adapter(provider) → adapter instance (lazy via factory)
   - get_entity_config(provider, entity_type) → EntitySyncConfig | None
   - get_webhook_secret(provider) → str | None
   - list_providers() → list[str]
   - list_entities(provider) → list[str]
   - is_entity_syncable(provider, entity_type) → bool

3. `atoms/integrations/__init__.py`
   - Module-level singleton pattern (like cache):
   - _registry: IntegrationRegistry | None = None
   - configure_integrations(config: IntegrationConfig) → None
   - get_integration_registry() → IntegrationRegistry
   - reset_integrations() → None (for testing)
   - Public exports

4. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - test_config.py - Config dataclasses
   - test_registry.py - Registry operations, factory instantiation

## Key Patterns to Follow

1. Look at `atoms/cache/__init__.py` for singleton pattern
2. Look at `atoms/jobs/__init__.py` for configure/get pattern

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_config.py pattern_stack/__tests__/atoms/integrations/test_registry.py -v`
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/config.py
ls -la pattern_stack/atoms/integrations/registry.py

# Verify singleton exports
grep -n "configure_integrations\|get_integration_registry" pattern_stack/atoms/integrations/__init__.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_config.py pattern_stack/__tests__/atoms/integrations/test_registry.py -v
```

### Exit Criteria

- [x] Config dataclasses created (RetryConfig, EntitySyncConfig, ProviderConfig, IntegrationConfig)
- [x] Registry with singleton pattern created (IntegrationRegistry)
- [x] `__init__.py` exports configure/get/reset functions
- [x] `make lint` passes
- [x] `make typecheck` passes
- [x] Registry tests pass (61 new tests)

---

## Phase 3 Completion ✅

Phase 3 completed 2025-01-13:

### What Was Built

```
pattern_stack/atoms/integrations/
├── config.py            # RetryConfig, EntitySyncConfig, ProviderConfig, IntegrationConfig
├── registry.py          # IntegrationRegistry class
└── __init__.py          # Updated with singleton pattern (configure/get/reset)

pattern_stack/__tests__/atoms/integrations/
├── test_config.py       # 25 tests for config dataclasses
└── test_registry.py     # 36 tests for registry + singleton
```

### Key Implementation Details

**Config Dataclasses**:
- `RetryConfig`: Exponential backoff configuration with `get_delay()` method
- `EntitySyncConfig`: Per-entity sync settings (mode, conflict resolution, field mapping)
- `ProviderConfig`: Provider registration (factory, secret, entities, retry)
- `IntegrationConfig`: Top-level config container

**IntegrationRegistry**:
- Lazy adapter instantiation via factories
- Provider enable/disable support
- Entity-level sync configuration
- Webhook secret storage
- `get_providers_for_entity()` for multi-provider scenarios
- `clear_adapter_cache()` for testing

**Singleton Pattern** (mirrors jobs subsystem):
- `configure_integrations(config)` - Initialize registry
- `get_integration_registry()` - Get singleton (auto-configures if needed)
- `reset_integrations()` - Clear for testing

### Test Coverage

- 198 tests total for integrations subsystem
- 61 new tests for Phase 3 (config + registry)
- All tests passing, lint + typecheck clean

---

## PR4 Checkpoint

Phase 3 completed 2025-01-13:

### Final Verification

```bash
# Full quality gate
make ci

# Full test suite
make test

# Verify no regressions
git diff --stat main
```

### PR Creation

```bash
gh pr create \
  --title "feat(integrations): add IntegrationRegistry and configuration" \
  --body "## Summary
- Adds RetryConfig for exponential backoff configuration
- Adds EntitySyncConfig for per-entity sync settings
- Adds ProviderConfig for provider registration
- Adds IntegrationConfig as top-level configuration
- Adds IntegrationRegistry with lazy adapter instantiation
- Adds singleton pattern (configure/get/reset)

## Design Decisions
- Lazy adapter instantiation via factories
- Provider and entity enable/disable support
- Mirrors jobs subsystem singleton pattern
- Frozen dataclasses for immutable configs

## Test Plan
- [x] RetryConfig tests pass (exponential backoff)
- [x] EntitySyncConfig tests pass (validation)
- [x] ProviderConfig tests pass (name validation)
- [x] IntegrationConfig tests pass
- [x] IntegrationRegistry tests pass (61 tests)
- [x] Singleton function tests pass
- [x] Full CI passes

🤖 Generated with Claude Code"
```

### Await PR Merge

Do NOT proceed to Phase 4 until PR4 is merged to main.

---

## Phase 4: Webhook Router

### Dependencies

- **Requires**: Phase 3 complete (registry)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement webhook router generator"
```

### Prompt

```
Implement Phase 4 of the Integration Subsystem: Webhook Router.

## Context
Read the full specification at: specs/integration-pattern-plan.md (Section 6, Phase 4)

## Prerequisites
Phase 3 (Registry) is complete. Verify:
- `ls pattern_stack/atoms/integrations/registry.py` exists
- Registry singleton works

## Goal
Create auto-generated webhook routes and handler infrastructure.

## Files to Create

1. `atoms/integrations/models.py`
   - WebhookEvent(Base) - NOT BasePattern, infrastructure table
   - Columns: id, provider, webhook_id, event_type, received_at, processed_at, status
   - UniqueConstraint on (provider, webhook_id) for idempotency
   - Index on received_at for cleanup

2. `atoms/integrations/router.py`
   - generate_webhook_router(registry: IntegrationRegistry) → APIRouter
     - Creates POST /{provider} for each registered provider
     - Signature validation
     - Idempotency check via WebhookEvent
     - Emits SYNC events
   - Signature validation helpers per provider type

3. `atoms/integrations/handlers/base.py`
   - WebhookHandler Protocol
   - extract_event_type(payload) → str
   - extract_entity_data(payload) → dict
   - should_process(event_type) → bool

4. `atoms/integrations/handlers/generic.py`
   - GenericWebhookHandler implementing protocol
   - Default implementations

5. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - test_models.py - WebhookEvent model
   - test_router.py - Route generation, signature validation
   - test_handlers.py - Handler dispatch

## Key Patterns to Follow

1. Look at atoms/api/ for FastAPI route patterns
2. WebhookEvent uses raw Base like JobRecord

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_models.py pattern_stack/__tests__/atoms/integrations/test_router.py -v`
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/models.py
ls -la pattern_stack/atoms/integrations/router.py
ls -la pattern_stack/atoms/integrations/handlers/

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_models.py pattern_stack/__tests__/atoms/integrations/test_router.py pattern_stack/__tests__/atoms/integrations/test_handlers.py -v
```

### Exit Criteria

- [ ] WebhookEvent model created
- [ ] Router generator creates routes per provider
- [ ] Handler protocol and generic implementation created
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] Router tests pass

---

## Phase 5: Sync Service

### Dependencies

- **Requires**: Phase 4 complete (router)
- **Uses**: Phase 1 (jobs), Phase 2 (mixin, capability, states), Phase 3 (registry)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement IntegrationService"
```

### Prompt

```
Implement Phase 5 of the Integration Subsystem: Sync Service.

## Context
Read the full specification at: specs/integration-pattern-plan.md (Section 6, Phase 5)

## Prerequisites
Phases 1-4 complete. Verify:
- Jobs subsystem works
- IntegrationMixin, IntegrationCapability exist
- State resolution services exist
- Registry and router exist

## Goal
Create IntegrationService that orchestrates sync using jobs subsystem.

## Files to Create/Update

1. `atoms/integrations/service.py`
   - IntegrationService class with:
     - __init__(registry, event_system, sync_service)
     - start() - registers event listeners and job handlers
     - stop() - cleanup

   - Job handlers:
     - _handle_sync_outbound(job) - Push entity to provider
     - _handle_sync_inbound(job) - Apply inbound data
     - _handle_discover_states(job) - Refresh provider states

   - Event handlers:
     - _on_entity_changed(event) - Queue outbound sync jobs
     - Checks SyncContext to prevent loops

   - Uses StateMappingService for state resolution
   - Emits SYNC events throughout

2. `atoms/integrations/constants.py`
   - IntegrationDefaults frozen dataclass
   - All configurable values (TTLs, retries, intervals)
   - No magic numbers in code

3. Update `atoms/app/discovery.py`
   - Add discover_integration_models(base_class) function
   - Scans for models with IntegrationCapability

4. Update `atoms/app/factory.py`
   - Add enable_integrations parameter
   - Add integration_config parameter
   - Wire up discovery, registry, routes when enabled

5. Update `atoms/app/lifecycle.py`
   - Start IntegrationService in lifespan if enabled
   - Stop service on shutdown

6. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - test_service.py - Full service tests
   - test_constants.py - Defaults validation

## Key Patterns to Follow

1. Look at how EventSystem subscribes to events
2. Look at how jobs subsystem registers handlers
3. Use SyncContext for loop prevention

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_service.py -v`
- `make test` - full test suite
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/service.py
ls -la pattern_stack/atoms/integrations/constants.py

# Check factory updates
grep -n "enable_integrations" pattern_stack/atoms/app/factory.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_service.py -v

# Full test suite
make test
```

### Exit Criteria

- [ ] IntegrationService fully implemented
- [ ] Constants centralized
- [ ] Factory wires integrations when enabled
- [ ] Lifespan manages service lifecycle
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] Service tests pass
- [ ] Full test suite passes

---

## Phase 6: Demo

### Dependencies

- **Requires**: Phase 5 complete (service)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Create Jira integration demo"
```

### Prompt

```
Implement Phase 6 of the Integration Subsystem: Jira Demo.

## Context
Read the full specification at: specs/integration-pattern-plan.md (Section 6, Phase 6)

## Prerequisites
Phases 1-5 complete. Full integration subsystem works.

## Goal
Create a working Jira integration demo in examples/integration_demo/.

## Files to Create

1. `examples/integration_demo/adapters/jira.py`
   - JiraAdapter implementing IntegrationAdapter protocol
   - API token authentication
   - discover_states() using Jira Workflow API
   - CRUD operations for issues
   - Webhook signature validation

2. `examples/integration_demo/models.py`
   - Task(ActorPattern, IntegrationMixin) with:
     - title, description, status, priority
     - class Pattern with IntegrationCapability(providers=["jira"])

3. `examples/integration_demo/main.py`
   - FastAPI app using create_app with enable_integrations=True
   - IntegrationConfig with Jira provider
   - Basic CRUD endpoints for Task

4. `examples/integration_demo/config.py`
   - Settings with JIRA_* env vars

5. `examples/integration_demo/README.md`
   - Setup instructions
   - Jira project setup
   - Webhook configuration
   - Demo walkthrough

6. Tests at `examples/integration_demo/tests/`
   - test_jira_adapter.py (mock Jira API)
   - test_task_sync.py (end-to-end with mocks)

## Jira API References

- Auth: https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/
- Issues: https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/
- Workflows: https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-workflows/

## Verification

After implementation, run:
- Demo app starts: `cd examples/integration_demo && uvicorn main:app`
- Tests pass: `uv run pytest examples/integration_demo/tests/ -v`
```

### Verification Commands

```bash
# Check files exist
ls -la examples/integration_demo/
ls -la examples/integration_demo/adapters/
ls -la examples/integration_demo/tests/

# Check app starts
cd examples/integration_demo && timeout 5 uvicorn main:app --port 8888 || true

# Run demo tests
uv run pytest examples/integration_demo/tests/ -v

# Full quality gate
make ci
```

### Exit Criteria

- [ ] JiraAdapter fully implements protocol
- [ ] Demo Task model with IntegrationCapability
- [ ] Demo app runs with integration enabled
- [ ] README with setup instructions
- [ ] Demo tests pass
- [ ] Full CI passes

---

## PR2 Completion

After Phase 6 completes:

### Final Verification

```bash
# Full quality gate
make ci

# Demo verification
cd examples/integration_demo
uv run pytest tests/ -v
```

### PR Creation

```bash
gh pr create \
  --title "feat(integrations): add integration service and Jira demo" \
  --body "## Summary
- Adds IntegrationRegistry for provider configuration
- Adds webhook router generator with idempotency
- Adds IntegrationService with jobs-based sync
- Adds create_app integration (enable_integrations flag)
- Adds Jira demo in examples/integration_demo/

## Test Plan
- [ ] Registry tests pass
- [ ] Router tests pass
- [ ] Service tests pass
- [ ] Demo tests pass
- [ ] Full CI passes

## Demo
See examples/integration_demo/README.md for setup.

🤖 Generated with Claude Code"
```

---

## Orchestrator Checklist

### PR1 (Jobs Subsystem) ✅
- [x] Phase 1: Jobs Subsystem - delegated and verified
- [x] PR #346 created and merged

### PR2 (Core Pattern)
- [ ] Phase 2: Core Pattern - delegated and verified
- [ ] PR created and merged

### PR3 (Service + Demo)
- [ ] Phase 3: DI Registry - delegated and verified
- [ ] Phase 4: Webhook Router - delegated and verified
- [ ] Phase 5: Sync Service - delegated and verified
- [ ] Phase 6: Demo - delegated and verified
- [ ] PR created and merged

### Final
- [ ] Full CI passes on main
- [ ] Demo works end-to-end
- [ ] Documentation complete

---

## Next Steps

1. **Phase 2: Core Pattern + State Resolution**
   - Create IntegrationMixin for model sync status
   - Create IntegrationCapability for declarative config
   - Create state resolution infrastructure (ProviderState, StateMapping)
   - Add SYNC event category

2. **Then Phase 3-6** in a separate PR for the service layer and demo
