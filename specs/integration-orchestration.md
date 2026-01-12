# Integration Subsystem - Orchestration Guide

> **Purpose**: Guide for orchestrator agent to delegate implementation phases to background sub-agents.
> **Source Spec**: `specs/integration-pattern-plan.md`
> **Created**: 2025-01-11

---

## Overview

This document defines how to orchestrate the incremental implementation of the Integration Subsystem using background agents. The orchestrator reads this document and delegates each phase to specialized sub-agents.

### PR Strategy

| PR | Phases | Branch | Deliverable |
|----|--------|--------|-------------|
| **PR1** | 1, 2 | `feature/integration-jobs-core` | Jobs subsystem + IntegrationMixin + IntegrationCapability |
| **PR2** | 3, 4, 5, 6 | `feature/integration-service-demo` | Registry, Router, Service, Jira Demo |

### Dependency Graph

```
Phase 1: Jobs Subsystem
    │
    ▼
Phase 2: Core Pattern + State Resolution ──────┐
    │                                          │
    ▼                                          │
═══════════════════════════════════════════════╪═══ PR1 Complete
    │                                          │
    ▼                                          │
Phase 3: DI Registry ◄─────────────────────────┘
    │
    ▼
Phase 4: Webhook Router
    │
    ▼
Phase 5: Sync Service
    │
    ▼
Phase 6: Demo
    │
═══════════════════════════════════════════════════ PR2 Complete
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

## Phase 1: Jobs Subsystem

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement jobs subsystem"
```

### Prompt

```
Implement Phase 1 of the Integration Subsystem: Jobs Subsystem.

## Context
Read the full specification at: specs/integration-pattern-plan.md (Section 6, Phase 1)

## Goal
Create a generic job queue subsystem at `pattern_stack/atoms/jobs/` following the cache subsystem pattern.

## Files to Create

1. `atoms/jobs/types.py`
   - Job dataclass with: id, job_type, payload, status, priority, attempts, max_retries, timestamps
   - JobStatus enum: PENDING, RUNNING, COMPLETED, FAILED, RETRYING, DEAD
   - JobConfig dataclass with: backend, max_concurrent, poll_interval

2. `atoms/jobs/models.py`
   - JobRecord model using raw Base (NOT BasePattern)
   - Follow SystemEvent pattern at atoms/shared/events/models.py
   - Columns: id, queue_job_id, job_type, payload, status, attempts, timestamps, result, error

3. `atoms/jobs/protocol.py`
   - JobQueue Protocol with: enqueue, dequeue, complete, fail, register_handler

4. `atoms/jobs/backends/memory.py`
   - InMemoryBackend implementing JobQueue protocol
   - Uses asyncio.Queue for pending jobs
   - Optional history persistence to JobRecord

5. `atoms/jobs/backends/database.py`
   - DatabaseBackend implementing JobQueue protocol
   - Uses SELECT FOR UPDATE SKIP LOCKED for dequeue
   - Full persistence

6. `atoms/jobs/worker.py`
   - Worker class with semaphore-based concurrency control
   - Graceful shutdown support
   - Saves JobRecord after completion

7. `atoms/jobs/__init__.py`
   - configure_jobs(config: JobConfig) → None
   - get_job_queue() → JobQueue
   - reset_jobs() for testing
   - Public exports

8. Tests at `pattern_stack/__tests__/atoms/jobs/`
   - test_types.py - Job, JobStatus, JobConfig
   - test_protocol.py - Protocol compliance
   - test_memory_backend.py - InMemoryBackend
   - test_database_backend.py - DatabaseBackend (mark with @pytest.mark.postgres)
   - test_worker.py - Concurrency, shutdown

## Key Patterns to Follow

1. Look at `atoms/cache/` for subsystem structure
2. Look at `atoms/shared/events/models.py` for raw Base usage
3. Use `@dataclass` for Job, JobConfig (not Pydantic)
4. Use Protocol for JobQueue (not ABC)

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/jobs/ -v` - must pass

## Do NOT
- Create integration-specific job types (that's Phase 5)
- Add to create_app yet (that's Phase 2+)
- Skip tests
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/jobs/
ls -la pattern_stack/atoms/jobs/backends/
ls -la pattern_stack/__tests__/atoms/jobs/

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/jobs/ -v --tb=short
```

### Exit Criteria

- [ ] All 7 source files created
- [ ] All 5 test files created
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] All jobs tests pass

---

## Phase 2: Core Pattern + State Resolution

### Dependencies

- **Requires**: Phase 1 complete (jobs subsystem)

### Agent Configuration

```yaml
subagent_type: pattern-stack-developer
run_in_background: true
description: "Implement IntegrationMixin and IntegrationCapability"
```

### Prompt

```
Implement Phase 2 of the Integration Subsystem: Core Pattern + State Resolution.

## Context
Read the full specification at: specs/integration-pattern-plan.md (Section 6, Phase 2)

## Prerequisites
Phase 1 (Jobs Subsystem) is complete. Verify with:
- `ls pattern_stack/atoms/jobs/` shows all files
- `uv run pytest pattern_stack/__tests__/atoms/jobs/ -v` passes

## Goal
Create IntegrationMixin, IntegrationCapability, and state resolution infrastructure.

## Files to Create

### Integration Types & Protocols
1. `atoms/integrations/types.py`
   - SyncState dataclass (synced_at, sync_version, status, last_error, error_count)
   - SyncMode enum (BIDIRECTIONAL, INBOUND_ONLY, OUTBOUND_ONLY)
   - SyncResult dataclass
   - DiscoveredState dataclass (remote_id, remote_name, remote_type, remote_color, remote_position)

2. `atoms/integrations/protocols.py`
   - IntegrationAdapter Protocol with:
     - create, update, delete, get, list (CRUD)
     - discover_states(entity_type) → list[DiscoveredState]
     - extract_webhook_id, validate_signature
     - transform_inbound, transform_outbound

3. `atoms/integrations/context.py`
   - SyncContext dataclass (source, provider, entity_id)
   - sync_context = ContextVar("sync_context")
   - @asynccontextmanager for webhook processing scope
   - Follow pattern in atoms/patterns/context.py

### IntegrationMixin
4. `atoms/integrations/mixins.py`
   - IntegrationMixin(ExtensibleFieldsMixin)
   - sync_status = Field(dict, default={}, server_default=text("'{}'::jsonb"))
   - get_external_id(provider), set_external_id(provider, id), has_integration(provider)
   - get_sync_state(provider), mark_synced(provider), mark_sync_failed(provider, error)
   - needs_sync(provider), is_synced property, has_sync_errors property

### IntegrationCapability
5. `atoms/capabilities/integration.py`
   - @dataclass IntegrationCapability implementing Capability protocol
   - Attributes: providers, sync_mode, state_field, sync_on_create/update/delete, expose_api
   - configure(model) → dict with integration_* keys
   - get_router(model, db_dependency) → APIRouter or None

6. `atoms/capabilities/routers/integration.py`
   - create_sync_router(entity_type, capability, db_dependency) → APIRouter
   - GET /{id}/sync-status endpoint
   - POST /{id}/sync endpoint
   - POST /{id}/reconcile endpoint

### Testing Infrastructure
7. `atoms/testing/integrations.py`
   - MockAdapter implementing IntegrationAdapter protocol
   - Configurable side effects for failure testing
   - Call tracking (created, updated, deleted lists)
   - Default states for state discovery testing

### State Resolution
8. `atoms/integrations/states/models.py`
   - ProviderState(BasePattern) - provider, entity_type, remote_id, remote_name, etc.
   - StateMapping(BasePattern) - provider_state_id, local_state, direction, is_default

9. `atoms/integrations/states/discovery.py`
   - StateDiscoveryService with discover_all, refresh, get_unmapped_states, auto_map_state

10. `atoms/integrations/states/mapper.py`
    - StateMappingService with resolve_inbound, resolve_outbound, get_all_mappings

11. `atoms/integrations/states/patterns.py`
    - AUTO_MAP_PATTERNS dict mapping local states to common remote names
    - auto_map_state_name(remote_name) → str | None

### Event Category
12. Update `atoms/shared/events/types.py`
    - Add SYNC = "sync" to EventCategory enum

### Tests
13. Tests at `pattern_stack/__tests__/atoms/integrations/`
    - test_types.py
    - test_mixin.py
    - test_capability.py
    - test_context.py
    - states/test_models.py
    - states/test_discovery.py
    - states/test_mapper.py
    - states/test_patterns.py

## Key Patterns to Follow

1. Look at `atoms/capabilities/history.py` for Capability pattern
2. Look at `atoms/capabilities/routers/history.py` for router pattern
3. Look at `atoms/fields/mixins.py` for ExtensibleFieldsMixin
4. Use Field() abstraction for model fields

## Verification

After implementation, run:
- `make lint` - must pass
- `make typecheck` - must pass
- `uv run pytest pattern_stack/__tests__/atoms/integrations/ -v` - must pass

## Do NOT
- Create IntegrationRegistry yet (that's Phase 3)
- Create IntegrationService yet (that's Phase 5)
- Wire into create_app yet (that's after PR1 merge)
```

### Verification Commands

```bash
# Check files exist
ls -la pattern_stack/atoms/integrations/
ls -la pattern_stack/atoms/integrations/states/
ls -la pattern_stack/atoms/capabilities/integration.py
ls -la pattern_stack/atoms/testing/integrations.py
ls -la pattern_stack/__tests__/atoms/integrations/

# Check SYNC added to EventCategory
grep -n "SYNC" pattern_stack/atoms/shared/events/types.py

# Run quality gate
make lint && make typecheck

# Run phase-specific tests
uv run pytest pattern_stack/__tests__/atoms/integrations/ -v --tb=short
```

### Exit Criteria

- [ ] All integration source files created
- [ ] IntegrationMixin with sync_status field
- [ ] IntegrationCapability implements Capability protocol
- [ ] MockAdapter for testing created
- [ ] SYNC added to EventCategory
- [ ] All state resolution files created
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] All integration tests pass

---

## PR1 Checkpoint

After Phase 2 completes:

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
  --title "feat(integrations): add jobs subsystem and core integration infrastructure" \
  --body "## Summary
- Adds generic jobs subsystem (atoms/jobs/)
- Adds IntegrationMixin for model sync status
- Adds IntegrationCapability for declarative integration config
- Adds state resolution infrastructure (ProviderState, StateMapping)
- Adds SYNC event category

## Test Plan
- [ ] Jobs subsystem tests pass
- [ ] Integration mixin tests pass
- [ ] Capability tests pass
- [ ] State resolution tests pass
- [ ] Full CI passes

🤖 Generated with Claude Code"
```

### Await PR Merge

Do NOT proceed to Phase 3 until PR1 is merged to main.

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

- [ ] Config dataclasses created
- [ ] Registry with singleton pattern created
- [ ] `__init__.py` exports configure/get functions
- [ ] `make lint` passes
- [ ] `make typecheck` passes
- [ ] Registry tests pass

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

### PR1
- [ ] Phase 1: Jobs Subsystem - delegated and verified
- [ ] Phase 2: Core Pattern - delegated and verified
- [ ] PR1 created and merged

### PR2
- [ ] Phase 3: DI Registry - delegated and verified
- [ ] Phase 4: Webhook Router - delegated and verified
- [ ] Phase 5: Sync Service - delegated and verified
- [ ] Phase 6: Demo - delegated and verified
- [ ] PR2 created and merged

### Final
- [ ] Full CI passes on main
- [ ] Demo works end-to-end
- [ ] Documentation complete
