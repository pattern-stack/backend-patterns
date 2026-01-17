# Integration Subsystem - Orchestration Guide

> **Purpose**: Guide for orchestrator agent to delegate implementation phases to background sub-agents.
> **Source Spec**: `specs/integration-pattern-plan.md`
> **Created**: 2025-01-11
> **Last Updated**: 2025-01-17

---

## Progress Summary

### Completed Work

| Phase | Status | PR | Notes |
|-------|--------|-----|-------|
| **Phase 1: Jobs Subsystem** | ✅ Complete | [#346](https://github.com/pattern-stack/backend-patterns/pull/346) | Merged to main |
| **Phase 2: Core Sync Infrastructure** | ✅ Complete | [#347](https://github.com/pattern-stack/backend-patterns/pull/347) | SyncRecord + IntegrationMixin |
| **Phase 2b: State Resolution** | ✅ Complete | #348 | ProviderState + StateMapping + Services |
| **Phase 3: DI Registry** | ✅ Complete | #349 | IntegrationConfig + IntegrationRegistry |
| **Phase 3b: IntegrationCapability** | ✅ Complete | #349 | Declarative model config + auto-discovery |
| **Phase 3c: SyncCapability** | ✅ Complete | #351 | Protocol-binding API (replaces IntegrationCapability) |
| Phase 4a: Connection Model | ⏳ Pending | - | Connection-centric design from day 1 |
| Phase 4b: Webhook Router | ⏳ Pending | - | Connection-aware webhooks + idempotency |
| Phase 5: Sync Service | ⏳ Pending | - | IntegrationService orchestration |
| Phase 6: Demo | ⏳ Pending | - | Jira adapter + demo app |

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
| IntegrationCapability in Phase 2 | Deferred → Now Phase 3b | Focus on core pattern first, then add declarative layer |
| State resolution in Phase 2 | Deferred to Phase 2b | Validate entity↔external_id mapping first |
| Connection model in Phase 2 | Deferred to Phase 3 | Needs workspace/tenancy design |

Reference: geography-patterns `sync_engine` for prior art on sync infrastructure.

**Phase 4 Refactor (2025-01-17)**: Design discussion established connection-centric architecture:

| Original Plan | Revised Design | Rationale |
|--------------|----------------|-----------|
| Provider-level endpoints (`/webhooks/linear`) | Connection-level endpoints (`/webhooks/connections/{id}`) | Supports multiple connections per provider type |
| `SyncRecord.provider` string | `SyncRecord.connection_id` FK | Connection is the true identity |
| Webhook secret in `ProviderConfig` | Webhook secret in adapter config | Adapter is self-contained, validates its own webhooks |
| Single Phase 4 (webhooks) | Phase 4a (Connection) + 4b (Webhooks) | Foundation before infrastructure |
| Webhook router processes inline | Webhook router queues job only | Option A - keeps router as infrastructure |

**Key Architectural Decisions:**
- **Connection Model**: A `Connection` represents a single configured link to an external system. One company can have multiple Linear connections (Engineering, Design, Sales).
- **Webhook Endpoint**: `/webhooks/connections/{connection_id}` - connection_id tells us everything (provider type is metadata on Connection).
- **Adapter Protocol**: Add `extract_webhook_id(payload) -> str` for idempotency. Each adapter extracts the unique ID differently.
- **Phase Order**: 4a (Connection) → 4b (Webhooks) → 5 (Service). Webhook router queues jobs; service handles processing.

---

## Overview

This document defines how to orchestrate the incremental implementation of the Integration Subsystem using background agents. The orchestrator reads this document and delegates each phase to specialized sub-agents.

### PR Strategy

| PR | Phases | Branch | Deliverable | Status |
|----|--------|--------|-------------|--------|
| **PR1** | 1 | `integration-implementation` | Jobs subsystem | ✅ Merged |
| **PR2** | 2 | `feature/phase2-sync-infrastructure` | SyncRecord + IntegrationMixin | ✅ Merged |
| **PR3** | 2b | `feature/phase2b-state-resolution` | State Resolution | ✅ Merged |
| **PR4** | 3, 3b | `feature/phase3-registry` | IntegrationRegistry + IntegrationCapability | ✅ Merged |
| **PR5** | 3c | `feature/phase3c-sync-capability` | SyncCapability (protocol-binding) | ✅ Merged |
| **PR6** | 4a | `feature/phase4a-connection-model` | Connection model + registry updates | ⏳ NEXT |
| **PR7** | 4b | `feature/phase4b-webhooks` | Webhook router + WebhookEvent | ⏳ Pending |
| **PR8** | 5, 6 | `feature/integration-service-demo` | Service + Jira Demo | ⏳ Pending |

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
    ▼
Phase 3b: IntegrationCapability ✅ (Declarative model config + auto-discovery)
    │
═══════════════════════════════════════════════════ PR4 ✅
    │
    ▼
Phase 3c: SyncCapability ✅ (Protocol-binding API)
    │
═══════════════════════════════════════════════════ PR5 ✅
    │
    ▼
Phase 4a: Connection Model ← NEXT (Connection-centric foundation)
    │
═══════════════════════════════════════════════════ PR6
    │
    ▼
Phase 4b: Webhook Router (Connection-aware webhooks + idempotency)
    │
═══════════════════════════════════════════════════ PR7
    │
    ▼
Phase 5: Sync Service (IntegrationService + job handlers)
    │
    ▼
Phase 6: Demo (Jira adapter + demo app)
    │
═══════════════════════════════════════════════════ PR8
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

### Shared Types (Updated in Phase 2)

Add to `atoms/integrations/types.py`:

```python
class SyncMode(str, Enum):
    """Direction of synchronization for an entity.

    - INBOUND: Provider → Local only (read-only from provider)
    - OUTBOUND: Local → Provider only (push changes to provider)
    - BIDIRECTIONAL: Both directions (full two-way sync)
    - MANUAL: No automatic sync (triggered explicitly)
    """
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    BIDIRECTIONAL = "bidirectional"
    MANUAL = "manual"


@dataclass(frozen=True)
class SyncContext:
    """Context for sync operations to prevent infinite loops.

    When an inbound webhook updates a local entity, we must NOT
    trigger an outbound sync back to the same provider. SyncContext
    tracks the originating source to enable this filtering.

    Example:
        # Inbound webhook handler sets context
        context = SyncContext(source_provider="linear", correlation_id=uuid4())

        # Event handler checks context before queueing outbound
        if context.source_provider != target_provider:
            queue.enqueue("integration.sync_outbound", ...)
    """
    source_provider: str | None = None
    correlation_id: UUID | None = None
    triggered_by: str = "system"  # "webhook", "manual", "schedule", "system"
```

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

### Constants (Promoted from Phase 5)

Create `atoms/integrations/constants.py` - centralized defaults for the entire subsystem:

```python
"""Constants and defaults for the integrations subsystem.

All configurable values are defined here to avoid magic numbers.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class IntegrationDefaults:
    """Default values for integration configuration."""

    # Job type prefixes (namespaced to avoid collision with app jobs)
    JOB_TYPE_SYNC_OUTBOUND = "integration.sync_outbound"
    JOB_TYPE_SYNC_INBOUND = "integration.sync_inbound"
    JOB_TYPE_DISCOVER_STATES = "integration.discover_states"
    JOB_TYPE_REFRESH_STATES = "integration.refresh_states"

    # Timing defaults
    STATE_DISCOVERY_INTERVAL_HOURS = 24
    STATE_TTL_DAYS = 30  # Mark states inactive after this period without seeing
    WEBHOOK_EVENT_TTL_DAYS = 7  # Cleanup old webhook events

    # Retry defaults (can be overridden per-provider)
    DEFAULT_MAX_RETRIES = 3
    DEFAULT_RETRY_BACKOFF = 2.0
    DEFAULT_INITIAL_DELAY_SECONDS = 1.0

    # Concurrency
    DEFAULT_SYNC_CONCURRENCY = 5  # Max concurrent sync jobs per provider

    # Event categories
    EVENT_CATEGORY_SYNC = "SYNC"


# Singleton instance for easy access
DEFAULTS = IntegrationDefaults()
```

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
- [x] `__init__.py` exports all config dataclasses
- [x] `__init__.py` exports SyncMode, SyncStatus, SyncContext
- [x] `make lint` passes
- [x] `make typecheck` passes
- [x] Registry tests pass (61 new tests)

### Required `__init__.py` Exports (Phase 3)

```python
# atoms/integrations/__init__.py should export:

# Phase 2 exports
from pattern_stack.atoms.integrations.mixins import IntegrationMixin
from pattern_stack.atoms.integrations.models import SyncRecord
from pattern_stack.atoms.integrations.types import SyncStatus, SyncMode, SyncContext

# Phase 2b exports
from pattern_stack.atoms.integrations.states import (
    ProviderState,
    StateMapping,
    StateDiscoveryService,
    StateMappingService,
)
from pattern_stack.atoms.integrations.constants import DEFAULTS, IntegrationDefaults

# Phase 3 exports
from pattern_stack.atoms.integrations.config import (
    IntegrationConfig,
    ProviderConfig,
    EntitySyncConfig,
    RetryConfig,
)
from pattern_stack.atoms.integrations.registry import IntegrationRegistry

# Singleton functions
_registry: IntegrationRegistry | None = None

def configure_integrations(config: IntegrationConfig | None = None) -> None: ...
def get_integration_registry() -> IntegrationRegistry: ...
def reset_integrations() -> None: ...
```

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

Do NOT proceed to Phase 3b until PR4 is merged to main.

---

## Phase 3b: IntegrationCapability

> **Status**: Pending
> **Purpose**: Declarative model-level integration config + auto-discovery
> **Rationale**: Eliminates verbose manual entity configuration in registry

### Problem Statement

Current API requires redundant configuration:

```python
# CURRENT: Verbose, duplicates entity info in registry
registry.register(
    name="linear",
    adapter_factory=lambda: LinearAdapter(api_key="..."),
    webhook_secret="whsec_...",
    entities={
        "Task": EntitySyncConfig(
            remote_entity="Issue",
            sync_mode="bidirectional",
            conflict_resolution="newest_wins",
        ),
    },
)
```

### Solution: Declarative Model Configuration via Capability Protocol

Split concerns using the existing Capability protocol pattern (like HistoryCapability):

1. **Model declares WHAT** it syncs with (via IntegrationCapability)
2. **Adapter defines its own typed config** (enforced by ABC)
3. **App configures HOW** to connect (via registry - adapter class + typed config)
4. **BasePattern discovers capabilities** automatically via `Pattern` class introspection

```python
# ADAPTER: Defines its own typed config (enforced by ABC)
@dataclass(frozen=True)
class LinearAdapterConfig:
    api_key: str
    base_url: str = "https://api.linear.app"

class LinearAdapter(IntegrationAdapter[LinearAdapterConfig]):
    config_class = LinearAdapterConfig  # REQUIRED - enforced by __init_subclass__

    async def push(self, entity_type: str, entity_id: UUID, data: dict) -> str: ...
    async def pull(self, external_id: str) -> dict: ...
    async def discover_states(self, entity_type: str) -> list[DiscoveredState]: ...


# MODEL: Declares sync behavior via Capability protocol
class Task(ActorPattern, IntegrationMixin):
    __tablename__ = "tasks"

    title = Field(str, required=True)
    status = Field(str, default="draft")

    class Pattern:
        integration = IntegrationCapability(
            providers=["linear", "jira"],
            sync_mode=SyncMode.BIDIRECTIONAL,
            state_field="status",
        )


# APP: Provides connection details with TYPED config (no lambdas!)
app = create_app(
    enable_integrations=True,
    integration_config=IntegrationConfig(
        providers=[
            ProviderConfig(
                name="linear",
                adapter_class=LinearAdapter,
                config=LinearAdapterConfig(api_key=settings.LINEAR_API_KEY),
                webhook_secret=settings.LINEAR_WEBHOOK_SECRET,
                # NO entities config - discovered from models via Capability
            ),
        ]
    ),
)
```

### Why Typed Adapter Configs?

| Approach | Type Safety | Syntax |
|----------|-------------|--------|
| `adapter_factory=lambda: LinearAdapter(api_key="...")` | ✅ mypy checks lambda | 😬 Ugly |
| `adapter_kwargs={"api_key": "..."}` | ❌ `dict[str, Any]` | 🤷 Cleaner but unsafe |
| `config=LinearAdapterConfig(api_key="...")` | ✅ Fully typed | ✅ Clean |

Each adapter **must** define its own config dataclass. The ABC enforces this via `__init_subclass__`.

### Integration with Capability Protocol

IntegrationCapability implements the existing `Capability` protocol from `atoms/capabilities/protocol.py`:

```python
@runtime_checkable
class Capability(Protocol):
    def configure(self, model: type) -> dict[str, Any]: ...
    def get_router(self, model, db_dependency=None) -> APIRouter | None: ...
```

This means:
- **No separate discovery function needed** - BasePattern already scans for Capability instances
- **Router generation** via `get_router()` provides sync status/trigger endpoints
- **Configuration** via `configure()` returns integration metadata for the model

### Dependencies

- **Requires**: Phase 3 complete (registry)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement IntegrationCapability"
```

### Prompt

```
Implement Phase 3b of the Integration Subsystem: IntegrationCapability.

## Context
This phase adds declarative model-level integration configuration that
eliminates redundant entity config from the registry.

## Prerequisites
Phase 3 (Registry) is complete. Verify:
- `ls pattern_stack/atoms/integrations/registry.py` exists
- Registry singleton works

## Goal
Create IntegrationCapability for declarative model config and auto-discovery.

## Files to Create

### 1. `atoms/integrations/types.py` (UPDATE)
   Add SyncMode enum if not present:
   - INBOUND - Provider → Local only
   - OUTBOUND - Local → Provider only
   - BIDIRECTIONAL - Both directions
   - MANUAL - No automatic sync

### 2. `atoms/integrations/adapter.py` (NEW)
   IntegrationAdapter ABC with typed config enforcement:

   ```python
   from abc import ABC, abstractmethod
   from dataclasses import dataclass
   from typing import Any, Generic, TypeVar
   from uuid import UUID

   TConfig = TypeVar("TConfig")


   @dataclass
   class DiscoveredState:
       """State discovered from a provider."""
       remote_id: str
       remote_name: str
       remote_type: str | None = None


   class IntegrationAdapter(ABC, Generic[TConfig]):
       """Base class for all integration adapters.

       Adapters MUST define a typed config dataclass. This is enforced
       at class definition time via __init_subclass__.

       Example:
           @dataclass(frozen=True)
           class LinearAdapterConfig:
               api_key: str
               base_url: str = "https://api.linear.app"

           class LinearAdapter(IntegrationAdapter[LinearAdapterConfig]):
               config_class = LinearAdapterConfig

               async def push(self, entity_type, entity_id, data) -> str:
                   ...
       """

       config_class: type[TConfig]  # REQUIRED - set by subclass

       def __init__(self, config: TConfig) -> None:
           """Initialize adapter with typed config."""
           self.config = config

       def __init_subclass__(cls, **kwargs: Any) -> None:
           """Enforce that subclasses define config_class."""
           super().__init_subclass__(**kwargs)
           # Skip check for abstract subclasses
           if getattr(cls, "__abstractmethods__", None):
               return
           if not hasattr(cls, "config_class") or cls.config_class is None:
               raise TypeError(
                   f"{cls.__name__} must define 'config_class' with a typed config dataclass"
               )

       @property
       def provider_name(self) -> str:
           """Provider name derived from class name (e.g., LinearAdapter -> linear)."""
           name = self.__class__.__name__
           if name.endswith("Adapter"):
               name = name[:-7]
           return name.lower()

       @abstractmethod
       async def push(
           self,
           entity_type: str,
           entity_id: UUID,
           data: dict[str, Any],
       ) -> str:
           """Push entity to provider.

           Args:
               entity_type: Local entity type (e.g., "Task")
               entity_id: Local entity UUID
               data: Entity data to push

           Returns:
               External ID assigned by provider
           """
           ...

       @abstractmethod
       async def pull(self, external_id: str) -> dict[str, Any]:
           """Pull entity data from provider.

           Args:
               external_id: Provider's ID for the entity

           Returns:
               Entity data from provider
           """
           ...

       @abstractmethod
       async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
           """Discover available states for an entity type.

           Args:
               entity_type: Remote entity type (e.g., "Issue")

           Returns:
               List of states available in the provider
           """
           ...

       def validate_webhook(self, payload: bytes, signature: str) -> bool:
           """Validate webhook signature.

           Default implementation returns False (no webhooks).
           Override in subclass to implement provider-specific validation.

           Args:
               payload: Raw webhook payload bytes
               signature: Signature header value

           Returns:
               True if signature is valid
           """
           return False
   ```

### 3. `atoms/integrations/config.py` (UPDATE)
   Update ProviderConfig to use adapter_class + config instead of adapter_factory:

   ```python
   @dataclass
   class ProviderConfig:
       """Configuration for an external provider integration."""

       name: str
       adapter_class: type[IntegrationAdapter[Any]]  # Class, not instance
       config: Any  # Typed config instance (adapter_class.config_class)
       webhook_secret: str | None = None
       entities: dict[str, EntitySyncConfig] = field(default_factory=dict)
       retry_config: RetryConfig | None = None
       enabled: bool = True

       def __post_init__(self) -> None:
           """Validate configuration values."""
           if not self.name:
               raise ValueError("Provider name cannot be empty")

           # Validate config type matches adapter's config_class
           expected_type = getattr(self.adapter_class, "config_class", None)
           if expected_type and not isinstance(self.config, expected_type):
               raise TypeError(
                   f"config must be {expected_type.__name__}, "
                   f"got {type(self.config).__name__}"
               )
   ```

### 4. `atoms/integrations/registry.py` (UPDATE)
   Update to instantiate from adapter_class + config:

   ```python
   def get_adapter(self, provider: str) -> IntegrationAdapter[Any]:
       """Get an adapter instance for a provider (lazy instantiation)."""
       if provider not in self._providers:
           raise KeyError(f"Provider {provider!r} is not registered")

       config = self._providers[provider]
       if not config.enabled:
           raise RuntimeError(f"Provider {provider!r} is disabled")

       # Lazy instantiation from class + config
       if provider not in self._adapters:
           self._adapters[provider] = config.adapter_class(config.config)

       return self._adapters[provider]
   ```

### 5. `atoms/capabilities/integration.py` (NEW)
   IntegrationCapability dataclass implementing Capability protocol:

   ```python
   @dataclass(frozen=True)
   class IntegrationCapability:
       """Declarative integration configuration for models.

       Usage:
           class Task(ActorPattern, IntegrationMixin):
               class Pattern:
                   integration = IntegrationCapability(
                       providers=["linear", "jira"],
                       sync_mode=SyncMode.BIDIRECTIONAL,
                       state_field="status",
                   )
       """
       providers: list[str] = field(default_factory=list)
       sync_mode: SyncMode = SyncMode.BIDIRECTIONAL
       state_field: str | None = None
       remote_entity: str | None = None  # Defaults to model class name
       conflict_resolution: str = "newest_wins"
       expose_api: bool = True  # Generate sync status/trigger routes

       def configure(self, model: type) -> dict[str, Any]:
           """Return integration config for BasePattern."""
           return {
               "providers": self.providers,
               "sync_mode": self.sync_mode,
               "state_field": self.state_field,
               "remote_entity": self.remote_entity or model.__name__,
               "conflict_resolution": self.conflict_resolution,
           }

       def get_router(self, model: type, db_dependency=None) -> APIRouter | None:
           """Return sync routes for this entity if expose_api=True."""
           if not self.expose_api:
               return None
           # Generate routes: GET /{entity}/{id}/sync-status, POST /{entity}/{id}/sync
           ...
   ```

### 6. Discovery via Existing Capability Protocol (NO NEW FILE)

   **Important**: Do NOT create a separate discovery function. Instead, leverage
   BasePattern's existing capability discovery mechanism.

   BasePattern already scans `Pattern` class attributes for objects implementing
   the Capability protocol. IntegrationCapability implements this protocol, so
   it will be discovered automatically.

   The registry's `register_from_capabilities()` method will receive capabilities
   from the app factory, which collects them during model registration.

### 7. `atoms/integrations/registry.py` (UPDATE)
   Add method to auto-register from discovered capabilities:

   ```python
   def register_from_capabilities(
       self,
       capabilities: dict[str, IntegrationCapability],
   ) -> None:
       """Auto-register entity configs from discovered capabilities.

       For each capability, creates EntitySyncConfig and adds to
       matching providers that are already registered.
       """
       for entity_name, cap in capabilities.items():
           for provider_name in cap.providers:
               if provider_name in self._providers:
                   config = self._providers[provider_name]
                   # Add entity config derived from capability
                   entity_config = EntitySyncConfig(
                       remote_entity=cap.remote_entity or entity_name,
                       sync_mode=cap.sync_mode.value,
                       conflict_resolution=cap.conflict_resolution,
                   )
                   config.entities[entity_name] = entity_config
   ```

### 8. `atoms/capabilities/__init__.py` (UPDATE)
   Export IntegrationCapability

### 9. `atoms/integrations/__init__.py` (UPDATE)
   Export IntegrationAdapter, DiscoveredState

### 10. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - `test_adapter.py` (NEW)
     - Test IntegrationAdapter ABC requires config_class
     - Test __init_subclass__ enforcement (TypeError without config_class)
     - Test adapter with valid config_class works
     - Test provider_name derivation from class name
     - Test validate_webhook default returns False

   - `test_config.py` (UPDATE)
     - Test ProviderConfig validates config type matches adapter_class.config_class
     - Test ProviderConfig with mismatched config raises TypeError

   - `test_registry.py` (UPDATE)
     - Test get_adapter() instantiates from adapter_class + config
     - Test register_from_capabilities() adds entity configs
     - Test capabilities with multiple providers

### 11. Tests at `pattern_stack/__tests__/atoms/capabilities/`
   - `test_integration_capability.py` (NEW)
     - Test capability creation with defaults
     - Test configure() returns correct config
     - Test get_router() generates routes when expose_api=True
     - Test get_router() returns None when expose_api=False
     - Test capability implements Capability protocol (isinstance check)

## Key Patterns to Follow

1. Look at `atoms/capabilities/history.py` for Capability protocol pattern
2. Look at `atoms/capabilities/routers/history.py` for route generation
3. Follow frozen dataclass pattern from existing capabilities

## Example Usage (for tests)

```python
# 1. Define a test adapter with typed config
@dataclass(frozen=True)
class MockAdapterConfig:
    api_key: str
    base_url: str = "https://mock.test"

class MockAdapter(IntegrationAdapter[MockAdapterConfig]):
    config_class = MockAdapterConfig

    async def push(self, entity_type, entity_id, data) -> str:
        return f"mock-{entity_id}"

    async def pull(self, external_id: str) -> dict:
        return {"id": external_id}

    async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
        return [DiscoveredState(remote_id="1", remote_name="Open")]


# 2. Test adapter ABC enforcement
def test_adapter_requires_config_class():
    with pytest.raises(TypeError, match="must define 'config_class'"):
        class BadAdapter(IntegrationAdapter):
            async def push(self, *args): ...
            async def pull(self, *args): ...
            async def discover_states(self, *args): ...


# 3. Test model with capability
class Task(BasePattern, IntegrationMixin):
    __tablename__ = "test_tasks"
    title = Field(str, required=True)
    status = Field(str, default="draft")

    class Pattern:
        integration = IntegrationCapability(
            providers=["linear"],
            sync_mode=SyncMode.BIDIRECTIONAL,
            state_field="status",
        )


# 4. Capability implements protocol (duck typing check)
from pattern_stack.atoms.capabilities.protocol import Capability
cap = Task.Pattern.integration
assert isinstance(cap, Capability)


# 5. Configure returns model-specific metadata
config_dict = cap.configure(Task)
assert config_dict["providers"] == ["linear"]
assert config_dict["remote_entity"] == "Task"


# 6. Registry with typed config (no lambdas!)
registry = IntegrationRegistry()
registry.register(
    name="linear",
    adapter_class=MockAdapter,
    config=MockAdapterConfig(api_key="test-key"),
)
registry.register_from_capabilities({"Task": cap})


# 7. Entity config auto-discovered
assert registry.is_entity_syncable("linear", "Task")
config = registry.get_entity_config("linear", "Task")
assert config.remote_entity == "Task"
assert config.sync_mode == "bidirectional"


# 8. Adapter instantiated with typed config
adapter = registry.get_adapter("linear")
assert isinstance(adapter, MockAdapter)
assert adapter.config.api_key == "test-key"
```

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_adapter.py -v`
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_config.py -v`
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_registry.py -v`
- `uv run pytest pattern_stack/__tests__/atoms/capabilities/test_integration_capability.py -v`
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/adapter.py
ls -la pattern_stack/atoms/capabilities/integration.py

# Verify exports
grep -n "IntegrationAdapter" pattern_stack/atoms/integrations/__init__.py
grep -n "IntegrationCapability" pattern_stack/atoms/capabilities/__init__.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_adapter.py -v
uv run pytest pattern_stack/__tests__/atoms/integrations/test_config.py -v
uv run pytest pattern_stack/__tests__/atoms/integrations/test_registry.py -v
uv run pytest pattern_stack/__tests__/atoms/capabilities/test_integration_capability.py -v
```

### Exit Criteria

- [ ] SyncMode enum in types.py (if not already present)
- [ ] IntegrationAdapter ABC with typed config enforcement
- [ ] DiscoveredState dataclass for state discovery results
- [ ] ProviderConfig updated to use adapter_class + config (not adapter_factory)
- [ ] Registry.get_adapter() instantiates from class + config
- [ ] Registry.register_from_capabilities() method
- [ ] IntegrationCapability implementing Capability protocol
- [ ] IntegrationAdapter exported from integrations
- [ ] IntegrationCapability exported from capabilities
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] All adapter tests pass (ABC enforcement, provider_name)
- [ ] All config tests pass (type validation)
- [ ] All registry tests pass (capability auto-registration)
- [ ] All capability tests pass (protocol compliance)

---

## PR5 Checkpoint

After Phase 3b completes:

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
  --title "feat(capabilities): add IntegrationCapability for declarative model config" \
  --body "## Summary
- Adds IntegrationCapability for declarative integration config on models
- Adds SyncMode enum (INBOUND, OUTBOUND, BIDIRECTIONAL, MANUAL)
- Adds discover_integration_models() for auto-discovery
- Adds Registry.register_from_capabilities() for auto-registration
- Eliminates redundant entity config in registry

## Design Decisions
- Capability declares WHAT syncs (providers, mode, state field)
- Registry provides HOW to connect (adapters, secrets)
- Auto-discovery wires them together at app startup
- Follows existing Capability protocol pattern (like HistoryCapability)

## Before/After

**Before (verbose):**
\`\`\`python
registry.register(
    name=\"linear\",
    adapter_factory=lambda: LinearAdapter(...),
    entities={\"Task\": EntitySyncConfig(remote_entity=\"Issue\", ...)},
)
\`\`\`

**After (declarative):**
\`\`\`python
class Task(ActorPattern, IntegrationMixin):
    class Pattern:
        integration = IntegrationCapability(providers=[\"linear\"])

registry.register(name=\"linear\", adapter_factory=lambda: LinearAdapter(...))
# Entity config auto-discovered!
\`\`\`

## Test Plan
- [ ] IntegrationCapability tests pass
- [ ] SyncMode enum tests pass
- [ ] Discovery tests pass
- [ ] Registry auto-registration tests pass
- [ ] Full CI passes

🤖 Generated with Claude Code"
```

### Await PR Merge

Do NOT proceed to Phase 3c until PR5 is merged to main.

---

## Phase 3c: SyncCapability

> **Status**: Pending
> **Purpose**: Replace IntegrationCapability with protocol-binding API
> **Source**: tempo-patterns/docs/task-patterns/specs/protocol-layer-design.md

### Problem Statement

Current `IntegrationCapability` is provider-centric with explicit field mapping:

```python
# CURRENT: Provider-centric, explicit mapping
class Pattern:
    integration = IntegrationCapability(
        providers=["linear"],
        field_mapping={
            "title": "title",
            "description": "description",
        }
    )
```

### Solution: Protocol-Binding with Convention-Based Fields

`SyncCapability` uses protocol bindings and convention-based field matching:

```python
# NEW: Protocol-centric, convention-based
class Pattern:
    sync = SyncCapability(
        bindings={TaskProtocol: ["linear"]},
    )
    # Fields matching TaskProtocol canonical names → auto-synced
```

**Key Benefits:**
1. **Less boilerplate** - No explicit field_mapping for common cases
2. **Multi-protocol support** - One model can implement multiple protocols
3. **Cleaner mental model** - Protocol = what syncs, Provider = where

### Design

#### Protocol Field Definitions

```python
# atoms/integrations/protocols/task.py
@dataclass(frozen=True)
class TaskFields:
    """Canonical fields for task/issue sync."""
    title: str
    description: str | None = None
    status: str | None = None
    priority: int | None = None
    assignee_id: str | None = None
    due_date: datetime | None = None


# atoms/integrations/protocols/document.py
@dataclass(frozen=True)
class DocumentFields:
    """Canonical fields for document/page sync."""
    title: str
    content: str | None = None
    parent_id: str | None = None
```

#### SyncCapability

```python
@dataclass(frozen=True)
class SyncCapability:
    """Protocol-binding capability for declarative sync configuration.

    Usage:
        class Task(BasePattern, IntegrationMixin):
            title = Field(str)       # Matches TaskFields.title → synced
            status = Field(str)      # Matches TaskFields.status → synced
            internal_notes = Field(str)  # NOT in TaskFields → domain-only

            class Pattern:
                sync = SyncCapability(
                    bindings={TaskProtocol: ["linear", "jira"]},
                )
    """
    bindings: dict[type, list[str]] = field(default_factory=dict)
    expose_api: bool = True
    conflict_resolution: str = "newest_wins"

    def get_synced_fields(self, model: type, protocol: type) -> list[str]:
        """Return model fields that match protocol's canonical fields."""
        protocol_fields = get_protocol_field_names(protocol)
        model_fields = get_model_field_names(model)
        return [f for f in model_fields if f in protocol_fields]

    def configure(self, model: type) -> dict[str, Any]:
        """Return configuration for the model."""
        return {
            "bindings": {
                proto.__name__: providers
                for proto, providers in self.bindings.items()
            },
            "conflict_resolution": self.conflict_resolution,
        }
```

#### Convention-Based Field Matching

```python
# atoms/integrations/protocols/__init__.py

# Registry of protocol → field dataclass
PROTOCOL_FIELDS: dict[type, type] = {
    TaskProtocol: TaskFields,
    DocumentProtocol: DocumentFields,
}

def get_protocol_field_names(protocol: type) -> set[str]:
    """Get canonical field names for a protocol."""
    fields_class = PROTOCOL_FIELDS.get(protocol)
    if not fields_class:
        return set()
    return {f.name for f in dataclasses.fields(fields_class)}

def get_synced_fields(model: type, protocol: type) -> list[str]:
    """Return model fields that match protocol's canonical fields."""
    from pattern_stack.atoms.patterns import get_field_names
    protocol_fields = get_protocol_field_names(protocol)
    model_fields = set(get_field_names(model))
    return sorted(model_fields & protocol_fields)
```

### Dependencies

- **Requires**: Phase 3b complete (IntegrationCapability exists)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement SyncCapability"
```

### Prompt

```
Implement Phase 3c of the Integration Subsystem: SyncCapability.

## Context
This phase replaces IntegrationCapability with a protocol-binding API.
See specs/integration-orchestration.md Phase 3c section for full design.

## Prerequisites
Phase 3b is complete. IntegrationCapability exists at:
- pattern_stack/atoms/capabilities/integration.py

## Goal
Replace IntegrationCapability with SyncCapability using protocol bindings.

## Files to Create/Update

### 1. `atoms/integrations/protocols/__init__.py` (NEW)
   - PROTOCOL_FIELDS registry mapping protocols to field dataclasses
   - get_protocol_field_names(protocol) function
   - get_synced_fields(model, protocol) function

### 2. `atoms/integrations/protocols/task.py` (NEW)
   - TaskProtocol (typing Protocol for duck typing)
   - TaskFields frozen dataclass with canonical fields:
     - title: str (required)
     - description: str | None
     - status: str | None
     - priority: int | None
     - assignee_id: str | None
     - due_date: datetime | None

### 3. `atoms/integrations/protocols/document.py` (NEW)
   - DocumentProtocol
   - DocumentFields frozen dataclass:
     - title: str (required)
     - content: str | None
     - parent_id: str | None

### 4. `atoms/capabilities/integration.py` → `atoms/capabilities/sync.py` (RENAME + UPDATE)
   - Rename file to sync.py
   - Rename IntegrationCapability → SyncCapability
   - Change `providers: list[str]` → `bindings: dict[type, list[str]]`
   - Remove explicit field_mapping (now convention-based)
   - Add get_synced_fields(model, protocol) method
   - Keep expose_api, conflict_resolution

### 5. `atoms/capabilities/__init__.py` (UPDATE)
   - Export SyncCapability (remove IntegrationCapability)

### 6. `atoms/integrations/__init__.py` (UPDATE)
   - Export protocols: TaskProtocol, TaskFields, DocumentProtocol, DocumentFields

### 7. `atoms/capabilities/routers/integration.py` → `atoms/capabilities/routers/sync.py` (RENAME)
   - Update imports to use SyncCapability

### 8. `atoms/integrations/registry.py` (UPDATE)
   - Update register_from_capabilities to work with SyncCapability bindings

### 9. Tests (UPDATE)
   - `test_integration_capability.py` → `test_sync_capability.py`
   - Update all tests to use new SyncCapability API
   - Add tests for convention-based field matching
   - Add tests for multi-protocol bindings

## Key Patterns

1. Protocol = what syncs (defines canonical fields)
2. Provider = where it syncs (Linear, Jira, etc.)
3. Convention: if model field name matches protocol field → synced
4. Explicit override: for non-matching names, use field_overrides param

## Example Usage (for tests)

```python
# Define a test protocol
@dataclass(frozen=True)
class TaskFields:
    title: str
    status: str | None = None

class TaskProtocol(Protocol):
    title: str
    status: str | None

# Model with matching fields
class Task(BasePattern, IntegrationMixin):
    __tablename__ = "test_tasks"
    title = Field(str, required=True)  # Matches TaskFields.title → synced
    status = Field(str, default="draft")  # Matches TaskFields.status → synced
    internal_notes = Field(str, nullable=True)  # NOT in TaskFields → not synced

    class Pattern:
        sync = SyncCapability(
            bindings={TaskProtocol: ["linear"]},
        )

# Test convention-based matching
synced = get_synced_fields(Task, TaskProtocol)
assert synced == ["status", "title"]  # alphabetical
assert "internal_notes" not in synced

# Test multi-protocol
class TaskDocument(BasePattern, IntegrationMixin):
    title = Field(str)
    status = Field(str)
    content = Field(str)  # DocumentFields

    class Pattern:
        sync = SyncCapability(
            bindings={
                TaskProtocol: ["linear"],
                DocumentProtocol: ["notion"],
            },
        )
```

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/capabilities/test_sync_capability.py -v`
- `uv run pytest pattern_stack/__tests__/atoms/integrations/ -v`
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/protocols/
ls -la pattern_stack/atoms/capabilities/sync.py

# Verify exports
grep -n "SyncCapability" pattern_stack/atoms/capabilities/__init__.py
grep -n "TaskProtocol\|TaskFields" pattern_stack/atoms/integrations/__init__.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/capabilities/test_sync_capability.py -v
uv run pytest pattern_stack/__tests__/atoms/integrations/test_registry.py -v
```

### Exit Criteria

- [ ] Protocol field dataclasses created (TaskFields, DocumentFields)
- [ ] Protocol typing classes created (TaskProtocol, DocumentProtocol)
- [ ] SyncCapability with bindings API replaces IntegrationCapability
- [ ] Convention-based field matching implemented
- [ ] Registry updated to work with SyncCapability
- [ ] All tests updated and passing
- [ ] `make lint` passes
- [ ] `make typecheck` passes

---

## PR6 Checkpoint

After Phase 3c completes:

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
  --title "feat(capabilities): replace IntegrationCapability with SyncCapability" \
  --body "## Summary
- Replaces IntegrationCapability with SyncCapability
- Adds protocol-binding API: \`bindings={TaskProtocol: [\"linear\"]}\`
- Adds convention-based field matching (no explicit field_mapping)
- Adds TaskProtocol, TaskFields, DocumentProtocol, DocumentFields
- Supports multi-protocol models

## Design Change
**Before (provider-centric, explicit mapping):**
\`\`\`python
class Pattern:
    integration = IntegrationCapability(
        providers=[\"linear\"],
        field_mapping={\"title\": \"title\", ...}
    )
\`\`\`

**After (protocol-centric, convention-based):**
\`\`\`python
class Pattern:
    sync = SyncCapability(
        bindings={TaskProtocol: [\"linear\"]},
    )
    # Fields matching protocol → auto-synced
\`\`\`

## Test Plan
- [ ] SyncCapability tests pass
- [ ] Protocol field matching tests pass
- [ ] Multi-protocol binding tests pass
- [ ] Registry integration tests pass
- [ ] Full CI passes

🤖 Generated with Claude Code"
```

### Await PR Merge

Do NOT proceed to Phase 4 until PR6 is merged to main.

---

## Phase 4a: Connection Model

> **Status**: Pending (NEXT)
> **Purpose**: Foundation for multi-connection support per provider type
> **Rationale**: A company may have multiple Linear workspaces, multiple Jira projects - Connection is the true identity

### Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Connection as first-class entity | `Connection(BasePattern)` | Domain entity with audit trail, soft-delete |
| SyncRecord relationship | `SyncRecord.connection_id` FK | Connection is the sync identity, not provider |
| Registry keying | By connection_id, not provider name | Multiple connections per provider type |
| Webhook path | `webhook_path` field (unique slug) | Clean URLs: `/webhooks/connections/{webhook_path}` |
| Config storage | `config_encrypted: bytes` | Sensitive adapter config stored encrypted |

### Connection Model

```python
class Connection(BasePattern):
    """A configured connection to an external provider.

    Represents a single link between this system and an external system.
    One company can have multiple connections to the same provider type
    (e.g., Engineering Linear, Design Linear, Sales Linear).

    Attributes:
        provider_type: The provider type (e.g., "linear", "jira")
        name: Human-readable name (e.g., "Engineering Linear")
        webhook_path: Unique slug for webhook URL (auto-generated or custom)
        config_encrypted: Encrypted adapter configuration (API keys, etc.)
        enabled: Whether this connection is active
    """
    __tablename__ = "connections"

    provider_type = Field(str, required=True, index=True)  # "linear", "jira"
    name = Field(str, required=True)                        # "Engineering Linear"
    webhook_path = Field(str, unique=True, required=True)   # "conn_abc123" or custom slug
    config_encrypted = Field(bytes, required=True)          # Encrypted adapter config
    enabled = Field(bool, default=True, index=True)

    # Future: Multi-tenant support
    # workspace_id = Field(UUID, foreign_key="workspaces.id", nullable=True)
```

### SyncRecord Update

```python
class SyncRecord(Base):
    """Track entity-to-external-system mappings."""
    __tablename__ = "sync_records"

    # ... existing fields ...

    # CHANGE: provider string → connection_id FK
    connection_id = Column(
        PostgresUUID(as_uuid=True),
        ForeignKey("connections.id"),
        nullable=False,
        index=True,
        comment="Connection this sync is through",
    )

    # Keep external_id - that's the ID in the external system
    external_id = Column(String(255), nullable=False)
```

### Adapter Protocol Update

```python
class IntegrationAdapter(ABC, Generic[TConfig]):
    """Base class for integration adapters."""

    config_class: type[TConfig]

    # ... existing methods ...

    # NEW: For webhook idempotency
    def extract_webhook_id(self, payload: dict) -> str:
        """Extract unique webhook ID from payload.

        Each provider has different conventions:
        - Linear: payload["webhookId"] or hash of action + data
        - Jira: headers["X-Atlassian-Webhook-Identifier"]
        - Salesforce: payload["replayId"]

        MUST be implemented by each adapter for idempotency.

        Args:
            payload: Raw webhook payload (parsed JSON)

        Returns:
            Unique string identifier for this webhook delivery
        """
        raise NotImplementedError("Adapters must implement extract_webhook_id")
```

### Registry Updates

```python
class IntegrationRegistry:
    """Registry now keyed by connection_id, not provider name."""

    def __init__(self):
        self._connections: dict[UUID, Connection] = {}
        self._adapters: dict[UUID, IntegrationAdapter] = {}

    def register_connection(
        self,
        connection: Connection,
        adapter_class: type[IntegrationAdapter],
    ) -> None:
        """Register a connection with its adapter class."""
        self._connections[connection.id] = connection
        # Adapter instantiated lazily with decrypted config

    def get_adapter(self, connection_id: UUID) -> IntegrationAdapter:
        """Get adapter for a connection (lazy instantiation)."""
        ...

    def get_connection_by_webhook_path(self, webhook_path: str) -> Connection | None:
        """Look up connection by webhook path (for routing)."""
        ...
```

### Dependencies

- **Requires**: Phase 3c complete (SyncCapability) ✅

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement Connection model and registry updates"
```

### Prompt

```
Implement Phase 4a of the Integration Subsystem: Connection Model.

## Context
This phase establishes connection-centric architecture from day 1.
A Connection represents a single configured link to an external provider.
Multiple connections per provider type are supported (e.g., 3 Linear workspaces).

## Prerequisites
Phase 3c (SyncCapability) is complete. Verify:
- `ls pattern_stack/atoms/capabilities/sync.py` exists
- SyncCapability works

## Goal
Create Connection model and update registry for connection-centric design.

## Files to Create/Update

### 1. `atoms/integrations/models.py` (UPDATE)
   Add Connection model alongside existing SyncRecord:

   ```python
   class Connection(BasePattern):
       __tablename__ = "connections"

       provider_type = Field(str, required=True, index=True)
       name = Field(str, required=True)
       webhook_path = Field(str, unique=True, required=True)
       config_encrypted = Field(bytes, required=True)
       enabled = Field(bool, default=True, index=True)
   ```

### 2. `atoms/integrations/models.py` (UPDATE SyncRecord)
   Change SyncRecord.provider → SyncRecord.connection_id:

   ```python
   # Remove: provider = Column(String(50), ...)
   # Add:
   connection_id = Column(
       PostgresUUID(as_uuid=True),
       ForeignKey("connections.id"),
       nullable=False,
       index=True,
   )
   ```

   Update indexes accordingly.

### 3. `atoms/integrations/adapter.py` (UPDATE)
   Add extract_webhook_id abstract method:

   ```python
   @abstractmethod
   def extract_webhook_id(self, payload: dict) -> str:
       """Extract unique webhook ID from payload for idempotency."""
       ...
   ```

### 4. `atoms/integrations/registry.py` (UPDATE)
   Refactor to be connection-centric:
   - Key by connection_id (UUID), not provider name (str)
   - Add register_connection(connection, adapter_class)
   - Add get_connection_by_webhook_path(path)
   - Update get_adapter(connection_id)
   - Keep backward compatibility where possible

### 5. `atoms/integrations/config.py` (UPDATE)
   Add ConnectionConfig for encrypted config handling:

   ```python
   @dataclass
   class ConnectionConfig:
       """Configuration for creating a Connection."""
       provider_type: str
       name: str
       adapter_class: type[IntegrationAdapter]
       adapter_config: Any  # Will be encrypted before storage
       webhook_path: str | None = None  # Auto-generated if None
   ```

### 6. `atoms/integrations/encryption.py` (NEW)
   Simple encryption helpers for config storage:

   ```python
   def encrypt_config(config: Any, key: bytes) -> bytes:
       """Encrypt adapter config for storage."""
       ...

   def decrypt_config(encrypted: bytes, key: bytes) -> Any:
       """Decrypt adapter config for use."""
       ...
   ```

   Use Fernet (from cryptography package) for simplicity.

### 7. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - `test_models.py` (UPDATE) - Add Connection model tests
   - `test_registry.py` (UPDATE) - Test connection-centric registry
   - `test_encryption.py` (NEW) - Test config encryption

## Key Patterns to Follow

1. Connection uses BasePattern (domain entity with history)
2. SyncRecord uses Base (infrastructure table)
3. Registry lazy-loads adapters with decrypted config
4. webhook_path is URL-safe slug (letters, numbers, hyphens, underscores)

## Migration Notes

This is a breaking change to SyncRecord schema:
- Add migration to rename `provider` → `connection_id`
- Existing data will need Connection records created
- For now, focus on new schema - migration script separate PR

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_models.py -v`
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_registry.py -v`
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/models.py
ls -la pattern_stack/atoms/integrations/encryption.py

# Verify Connection model
grep -n "class Connection" pattern_stack/atoms/integrations/models.py

# Verify SyncRecord uses connection_id
grep -n "connection_id" pattern_stack/atoms/integrations/models.py

# Verify adapter has extract_webhook_id
grep -n "extract_webhook_id" pattern_stack/atoms/integrations/adapter.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_models.py -v
uv run pytest pattern_stack/__tests__/atoms/integrations/test_registry.py -v
```

### Exit Criteria

- [ ] Connection model created (BasePattern)
- [ ] SyncRecord updated with connection_id FK
- [ ] IntegrationAdapter has extract_webhook_id method
- [ ] Registry refactored for connection-centric design
- [ ] Config encryption helpers created
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] All model tests pass
- [ ] All registry tests pass

---

## Phase 4b: Webhook Router

> **Status**: Pending
> **Purpose**: Connection-aware webhook infrastructure with idempotency
> **Requires**: Phase 4a complete (Connection model)

### Design

**Endpoint**: `POST /webhooks/connections/{webhook_path}`

The webhook_path in the URL identifies the Connection, which tells us:
- Which adapter to use (via connection.provider_type)
- How to validate the signature (adapter.validate_webhook)
- How to extract webhook ID (adapter.extract_webhook_id)

**Flow (Option A - Infrastructure Only)**:
1. Look up Connection by webhook_path
2. Get adapter for connection
3. Validate signature (adapter.validate_webhook)
4. Extract webhook_id (adapter.extract_webhook_id)
5. Check idempotency (WebhookEvent table)
6. Record WebhookEvent as "received"
7. Queue job: `integration.sync_inbound`
8. Return 200 OK immediately

Processing happens asynchronously in Phase 5 (IntegrationService job handler).

### WebhookEvent Model

```python
class WebhookEvent(Base):
    """Track processed webhooks for deduplication.

    Uses raw Base (not BasePattern) - infrastructure table like JobRecord.
    """
    __tablename__ = "webhook_events"

    id = Column(UUID, primary_key=True, server_default=text("gen_random_uuid()"))
    connection_id = Column(UUID, ForeignKey("connections.id"), nullable=False, index=True)
    webhook_id = Column(String(200), nullable=False)  # From adapter.extract_webhook_id
    event_type = Column(String(100), nullable=False)  # "issue.updated", etc.
    payload_hash = Column(String(64), nullable=True)  # SHA256 for debugging
    received_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
    status = Column(String(20), default="received")  # received, queued, processing, completed, failed
    job_id = Column(UUID, nullable=True)  # Reference to queued job

    __table_args__ = (
        UniqueConstraint("connection_id", "webhook_id", name="uq_webhook_event"),
        Index("ix_webhook_received", "received_at"),  # For cleanup job
    )
```

### Dependencies

- **Requires**: Phase 4a complete (Connection model)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement webhook router with connection-aware design"
```

### Prompt

```
Implement Phase 4b of the Integration Subsystem: Webhook Router.

## Context
This phase creates connection-aware webhook infrastructure.
Endpoint: POST /webhooks/connections/{webhook_path}
The router validates, dedupes, and queues - does NOT process inline.

## Prerequisites
Phase 4a (Connection Model) is complete. Verify:
- Connection model exists
- Registry is connection-centric
- Adapter has extract_webhook_id method

## Goal
Create webhook router that validates, deduplicates, and queues webhooks.

## Files to Create

### 1. `atoms/integrations/models.py` (UPDATE)
   Add WebhookEvent model:

   ```python
   class WebhookEvent(Base):
       __tablename__ = "webhook_events"

       id = Column(UUID, primary_key=True, server_default=text("gen_random_uuid()"))
       connection_id = Column(UUID, ForeignKey("connections.id"), nullable=False, index=True)
       webhook_id = Column(String(200), nullable=False)
       event_type = Column(String(100), nullable=False)
       payload_hash = Column(String(64), nullable=True)
       received_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
       status = Column(String(20), default="received")
       job_id = Column(UUID, nullable=True)

       __table_args__ = (
           UniqueConstraint("connection_id", "webhook_id", name="uq_webhook_event"),
           Index("ix_webhook_received", "received_at"),
       )
   ```

### 2. `atoms/integrations/router.py` (NEW)
   Webhook router generator:

   ```python
   def create_webhook_router(
       registry: IntegrationRegistry,
       db_dependency: DbDependency | None = None,
   ) -> APIRouter:
       """Create webhook router for all connections.

       Creates single endpoint: POST /connections/{webhook_path}

       Flow:
       1. Look up Connection by webhook_path
       2. Get adapter, validate signature
       3. Extract webhook_id, check idempotency
       4. Record WebhookEvent, queue job
       5. Return 200 OK
       """
       router = APIRouter(tags=["webhooks"])

       @router.post("/connections/{webhook_path}")
       async def receive_webhook(
           webhook_path: str,
           request: Request,
           db: AsyncSession = Depends(get_db),
       ):
           # Implementation...

       return router
   ```

### 3. `atoms/integrations/constants.py` (UPDATE)
   Add webhook-related constants:

   ```python
   JOB_TYPE_CLEANUP_WEBHOOKS = "integration.cleanup_webhooks"
   WEBHOOK_RETENTION_DAYS = 7  # Already exists
   ```

### 4. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - `test_webhook_router.py` (NEW)
     - Test valid webhook accepted
     - Test invalid signature rejected (401)
     - Test duplicate webhook returns 200 but skips processing
     - Test job queued on valid webhook
     - Test unknown webhook_path returns 404

## Key Implementation Details

1. **Signature validation**: Get raw bytes from request, pass to adapter.validate_webhook
2. **Idempotency**: INSERT WebhookEvent with ON CONFLICT DO NOTHING, check affected rows
3. **Job payload**: Include connection_id, webhook_id, event_type, raw payload
4. **Error handling**: Return 200 even on internal errors (prevent retries), log errors

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/test_webhook_router.py -v`
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/router.py

# Verify WebhookEvent model
grep -n "class WebhookEvent" pattern_stack/atoms/integrations/models.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/test_webhook_router.py -v
```

### Exit Criteria

- [ ] WebhookEvent model created
- [ ] Webhook router with connection-aware endpoint
- [ ] Signature validation via adapter
- [ ] Idempotency via WebhookEvent table
- [ ] Job queued for processing
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] Router tests pass

---

## Phase 5: Sync Service

### Dependencies

- **Requires**: Phase 4 complete (router)
- **Uses**: Phase 1 (jobs), Phase 2 (mixin, capability, states), Phase 3 (registry)

### Worker Integration Design

IntegrationService uses the **shared worker pattern** - it registers handlers with the
application's existing Worker instance rather than creating a dedicated worker:

```python
# IntegrationService registers its job handlers with the shared worker
class IntegrationService:
    def __init__(
        self,
        registry: IntegrationRegistry,
        worker: Worker,  # Shared worker from app
        event_system: EventSystem,
    ):
        self._registry = registry
        self._worker = worker
        self._event_system = event_system

    async def start(self):
        # Register our job types with job type constants from constants.py
        self._worker.register_handler(
            DEFAULTS.JOB_TYPE_SYNC_OUTBOUND,
            self._handle_sync_outbound
        )
        self._worker.register_handler(
            DEFAULTS.JOB_TYPE_SYNC_INBOUND,
            self._handle_sync_inbound
        )
        self._worker.register_handler(
            DEFAULTS.JOB_TYPE_DISCOVER_STATES,
            self._handle_discover_states
        )

        # Subscribe to entity change events
        self._event_system.subscribe(
            EventCategory.CHANGE,
            self._on_entity_changed
        )
```

**Rationale for shared worker:**
- Single worker manages all job types (integration + app-specific)
- Shared concurrency control via existing semaphore
- Simpler lifecycle (app manages one worker)
- Job type prefixes (`integration.*`) prevent namespace collisions

### Lifecycle Integration

Update `atoms/app/lifecycle.py` with explicit startup/shutdown:

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = app.state.settings
    logger.info(f"Application startup - {settings.APP_NAME}")

    # ... existing module verification ...

    # Integration subsystem startup (if enabled)
    if getattr(settings, "ENABLE_INTEGRATIONS", False):
        from pattern_stack.atoms.integrations import (
            get_integration_registry,
            configure_integrations,
        )
        from pattern_stack.atoms.integrations.service import IntegrationService
        from pattern_stack.atoms.jobs import get_job_queue, Worker

        # Configure registry from settings
        if hasattr(settings, "INTEGRATION_CONFIG"):
            configure_integrations(settings.INTEGRATION_CONFIG)

        registry = get_integration_registry()
        queue = get_job_queue()
        worker = Worker(queue=queue)

        # Create and start integration service
        integration_service = IntegrationService(
            registry=registry,
            worker=worker,
            event_system=app.state.event_system,
        )
        await integration_service.start()
        await worker.start()

        app.state.integration_service = integration_service
        app.state.integration_worker = worker
        logger.info("Integration subsystem started")

    yield  # Application runs

    # Shutdown
    if hasattr(app.state, "integration_service"):
        await app.state.integration_worker.stop(wait=True)
        await app.state.integration_service.stop()
        logger.info("Integration subsystem stopped")
```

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
- constants.py exists with job type constants

## Goal
Create IntegrationService that orchestrates sync using jobs subsystem.

## Files to Create/Update

1. `atoms/integrations/service.py`
   - IntegrationService class with:
     - __init__(registry, worker, event_system) - receives SHARED worker
     - start() - registers job handlers with shared worker, subscribes to events
     - stop() - unsubscribes from events, cleanup

   - Job handlers (use DEFAULTS.JOB_TYPE_* constants):
     - _handle_sync_outbound(job) - Push entity to provider
     - _handle_sync_inbound(job) - Apply inbound data
     - _handle_discover_states(job) - Refresh provider states

   - Event handlers:
     - _on_entity_changed(event) - Queue outbound sync jobs
     - Checks SyncContext to prevent loops (source_provider != target_provider)

   - Uses StateMappingService for state resolution
   - Emits SYNC events throughout

2. Update `atoms/app/factory.py`
   - Add enable_integrations parameter
   - Add integration_config parameter
   - Wire up registry, capability routes when enabled

3. Update `atoms/app/lifecycle.py`
   - Start IntegrationService in lifespan if enabled (see Lifecycle Integration above)
   - Create shared Worker, pass to IntegrationService
   - Stop worker and service on shutdown

4. Tests at `pattern_stack/__tests__/atoms/integrations/`
   - test_service.py - Full service tests with mock worker
   - Test job handler registration
   - Test event subscription
   - Test SyncContext loop prevention

## Key Patterns to Follow

1. Look at how EventSystem subscribes to events
2. Look at how Worker.register_handler() works in atoms/jobs/worker.py
3. Use SyncContext for loop prevention
4. Use DEFAULTS from constants.py for all magic values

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

### PR2 (Core Sync Infrastructure) ✅
- [x] Phase 2: SyncRecord + IntegrationMixin - delegated and verified
- [x] PR #347 created and merged

### PR3 (State Resolution) ✅
- [x] Phase 2b: State Resolution - delegated and verified
- [x] ProviderState, StateMapping models
- [x] StateDiscoveryService, StateMappingService
- [x] AUTO_MAP_PATTERNS for common state names
- [x] PR #348 created and merged

### PR4 (DI Registry + Capability) ✅
- [x] Phase 3: DI Registry - delegated and verified
- [x] Phase 3b: IntegrationCapability - delegated and verified
- [x] IntegrationConfig, ProviderConfig, EntitySyncConfig, RetryConfig
- [x] IntegrationRegistry with lazy adapter instantiation
- [x] Singleton pattern (configure/get/reset)
- [x] PR #349 created and merged

### PR5 (SyncCapability) ✅
- [x] Phase 3c: SyncCapability - delegated and verified
- [x] Protocol-binding API with bindings parameter
- [x] TaskProtocol, DocumentProtocol field definitions
- [x] Convention-based field matching
- [x] PR #351 created and merged

### PR6 (Connection Model) - NEXT
- [ ] Phase 4a: Connection Model - pending
- [ ] Connection entity (BasePattern)
- [ ] SyncRecord.connection_id FK
- [ ] IntegrationAdapter.extract_webhook_id method
- [ ] Registry refactored for connection-centric design
- [ ] Config encryption helpers
- [ ] PR created and merged

### PR7 (Webhook Router)
- [ ] Phase 4b: Webhook Router - pending
- [ ] WebhookEvent model for idempotency
- [ ] Connection-aware webhook endpoint
- [ ] Job queuing (infrastructure only)
- [ ] PR created and merged

### PR8 (Service + Demo)
- [ ] Phase 5: Sync Service (with shared worker) - pending
- [ ] Phase 6: Demo (Jira adapter) - pending
- [ ] PR created and merged

### Final
- [ ] Full CI passes on main
- [ ] Demo works end-to-end
- [ ] Documentation complete
- [ ] `__init__.py` exports verified complete

---

## Next Steps

1. **Phase 4a: Connection Model** (PR6) ← NEXT
   - Create Connection model (BasePattern)
   - Update SyncRecord with connection_id FK
   - Add extract_webhook_id to IntegrationAdapter
   - Refactor registry for connection-centric design
   - Add config encryption helpers

2. **Phase 4b: Webhook Router** (PR7)
   - WebhookEvent model for idempotency
   - Connection-aware webhook endpoint
   - Validate, dedupe, queue pattern

3. **Phase 5-6** (PR8)
   - IntegrationService with shared worker pattern
   - Jira demo adapter

---

## Revision History

| Date | Change | Author |
|------|--------|--------|
| 2025-01-11 | Initial orchestration guide | Claude |
| 2025-01-12 | Phase 1 complete, Phase 2 simplified | Claude |
| 2025-01-13 | Phase 2b, 3 complete; updated for Capability protocol | Claude |
| 2025-01-13 | Added SyncMode, SyncContext; promoted constants.py | Claude |
| 2025-01-13 | Added worker integration design, lifecycle details | Claude |
| 2025-01-17 | Phase 4 redesign: Connection-centric architecture, split 4a/4b | Claude + Dug |
