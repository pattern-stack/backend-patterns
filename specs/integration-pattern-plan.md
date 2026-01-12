# Integration Subsystem Implementation Plan

> **Status**: Draft (Reviewed)
> **Author**: Claude + Dug
> **Created**: 2025-01-10
> **Updated**: 2025-01-11 (post-review revisions)
> **Target**: backend-patterns framework

---

## Executive Summary

### What We're Building

A first-class integration subsystem for Pattern Stack that enables any entity to sync bidirectionally with external systems (Linear, Jira, Salesforce, etc.) with full event tracking, retry mechanics, and conflict resolution. Composed of:
- `IntegrationMixin` - Model-level fields and methods
- `IntegrationCapability` - Declarative configuration and route generation
- `atoms/integrations/` - Infrastructure (registry, service, state resolution)
- `atoms/jobs/` - Generic job queue subsystem

### Why It Matters

- **Demo Value**: Proves Python backend superiority with working Linear + Jira integration
- **Framework Value**: Reusable pattern for any CRM-style application
- **Architecture Value**: Clean DI-based design, no config pollution in models

### Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Adapter configuration | DI at app layer | Models stay clean, testable, swappable |
| Field storage | Extend `ExtensibleFieldsMixin` | Already have `external_fields` JSONB |
| Sync tracking | New `sync_status` JSONB field | Separate from field values |
| Event tracking | New `SYNC` event category | Distinct from CHANGE/STATE events |
| Retry mechanism | Queue-based with backoff | Resilient to transient failures |
| Webhook idempotency | `WebhookEvent` table with 7-day retention | Prevent duplicate processing |
| State discovery | Cache + TTL + rate-limited refresh | Reactive, self-healing, no retry storms |
| Demo provider | Jira Software (free tier) | Full API + webhooks available |

### Model Base Class Strategy

Infrastructure records use raw `Base` (like `SystemEvent`), domain entities use `BasePattern`:

| Model | Base Class | Reason |
|-------|------------|--------|
| `JobRecord` | Raw `Base` | Infrastructure audit, no soft-delete/change tracking needed |
| `WebhookEvent` | Raw `Base` | Infrastructure dedup, high-volume, no domain logic |
| `ProviderState` | `BasePattern` | Domain entity, needs history and soft-delete |
| `StateMapping` | `BasePattern` | Domain entity, needs audit trail |

This follows the precedent set by `SystemEvent` in `atoms/shared/events/models.py`.

### PR Strategy

Implementation split into two PRs for incremental delivery:

| PR | Scope | Phases | Deliverable |
|----|-------|--------|-------------|
| **PR1** | Jobs + Core Infrastructure | 1-2 | Jobs subsystem, IntegrationMixin, SYNC events, state models |
| **PR2** | Service + Demo | 3-6 | Registry, Service, Router, Jira demo |

### What Already Exists (Leverage)

- `ExtensibleFieldsMixin` - `external_fields` JSONB storage
- `ExternalSyncService` - `sync_inbound()` / `sync_outbound()`
- `ExternalFieldMapping` - Field mapping with conflict resolution
- `EventSystem` - Full event infrastructure
- `FieldRegistry` - Metadata aggregation

### What We're Adding

**New Subsystem: `atoms/jobs/`** (Generic job queue infrastructure)
- `JobQueue` protocol (Pattern Stack's opinion on job queues)
- `InMemoryBackend` (dev/testing)
- `DatabaseBackend` (simple production, uses existing PostgreSQL)
- `Worker` (processes jobs with concurrency control)

**New: `atoms/integrations/`** (Integration infrastructure)
- `IntegrationMixin` (extends ExtensibleFieldsMixin)
- `IntegrationRegistry` (DI container for adapters)
- `IntegrationService` (orchestrates sync, uses JobQueue directly)
- `IntegrationAdapter` protocol (including `discover_states()`)
- `SyncContext` (loop prevention via context variables)
- `WebhookEvent` model (idempotency tracking)
- Webhook router generator

**New: `atoms/integrations/states/`** (Dynamic state resolution)
- `ProviderState` + `StateMapping` models
- `StateDiscoveryService` + `StateMappingService`

**New Events**
- `SYNC` event category with 19 event types (inbound, outbound, conflict, reconcile, states)

### Effort Estimate

| Phase | Effort | Deliverable | PR |
|-------|--------|-------------|-----|
| Phase 1: Jobs Subsystem | 4-5 hours | JobQueue protocol, Memory + Database backends, Worker | PR1 |
| Phase 2: Core Pattern + State Resolution | 6-8 hours* | IntegrationMixin + IntegrationCapability, SYNC events, dynamic state discovery | PR1 |
| Phase 3: DI Registry | 2-3 hours | IntegrationRegistry, configuration | PR2 |
| Phase 4: Webhook Router | 3-4 hours | Auto-generated routes, signature validation, idempotency | PR2 |
| Phase 5: Sync Service | 4-6 hours* | IntegrationService using JobQueue, state mapping, loop prevention | PR2 |
| Phase 6: Demo | 4-6 hours* | Jira integration with state discovery | PR2 |
| **PR1 Total** | **10-13 hours** | Jobs subsystem + core infrastructure | |
| **PR2 Total** | **13-19 hours** | Service + demo | |
| **Grand Total** | **23-32 hours** | Full integration infrastructure with jobs subsystem | |

*\*Phases 2, 5, and 6 may trend toward upper bounds due to state discovery complexity, state mapping integration, and Jira API quirks. Conservative estimate: 26-37 hours total.*

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Existing Infrastructure](#2-existing-infrastructure)
3. [New Components](#3-new-components)
   - 3.1 IntegrationMixin + IntegrationCapability
   - 3.2 IntegrationRegistry
   - 3.3 IntegrationService
   - 3.4 Webhook Router Generator
   - 3.5 Jobs Subsystem (NEW)
   - 3.6 Dynamic State Resolution
   - 3.7 Webhook Idempotency (NEW)
   - 3.8 Integration Constants (NEW)
4. [SYNC Event Category](#4-sync-event-category)
5. [File Structure](#5-file-structure)
6. [Implementation Phases](#6-implementation-phases)
7. [API Design](#7-api-design)
8. [MVP vs Nice-to-Have](#8-mvp-vs-nice-to-have)
9. [Testing Strategy](#9-testing-strategy)
10. [Migration Guide](#10-migration-guide)

---

## 1. Architecture Overview

### Layered Design

```
┌─────────────────────────────────────────────────────────────┐
│                    USER APPLICATION                          │
│                                                              │
│   class Contact(ActorPattern, IntegrationMixin):            │
│       __tablename__ = "contacts"                            │
│       # No integration config - just declares capability    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 APPLICATION CONFIG (DI)                      │
│                                                              │
│   # your_app/config/integrations.py                         │
│   def configure_integrations(registry):                     │
│       registry.register(                                    │
│           provider="linear",                                │
│           adapter_factory=lambda: LinearAdapter(...),       │
│           entities={"contacts": SyncConfig(...)},           │
│       )                                                     │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│           PATTERN STACK ATOMS (NEW)                          │
│           pattern_stack/atoms/integrations/                  │
│                                                              │
│   ┌─────────────────┐  ┌─────────────────┐                  │
│   │ IntegrationMixin │  │IntegrationRegistry│                │
│   │    (mixin)      │  │  (DI container) │                  │
│   └─────────────────┘  └─────────────────┘                  │
│                                                              │
│   ┌─────────────────┐  ┌─────────────────┐                  │
│   │IntegrationService│  │ WebhookRouter  │                  │
│   │  (orchestrator) │  │  (generator)   │                  │
│   └─────────────────┘  └─────────────────┘                  │
│                                                              │
│   ┌─────────────────┐  ┌─────────────────┐                  │
│   │   SyncQueue     │  │  SYNC Events   │                  │
│   │ (retry/backoff) │  │  (19 types)    │                  │
│   └─────────────────┘  └─────────────────┘                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│           EXISTING INFRASTRUCTURE (LEVERAGE)                 │
│                                                              │
│   ExtensibleFieldsMixin    ExternalSyncService              │
│   ExternalFieldMapping     EventSystem                       │
│   FieldRegistry            GatedEventBus                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Data Flow: Outbound Sync

```
User updates Contact in app
         │
         ▼
┌─────────────────────┐
│  BasePattern fires  │
│   CHANGE event      │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ IntegrationService  │
│ catches CHANGE      │
│ (EventBus listener) │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ Check: Is source    │──── Yes ───▶ Skip (prevent loop)
│ from webhook?       │
└─────────────────────┘
         │ No
         ▼
┌─────────────────────┐
│ For each provider:  │
│ • Get from registry │
│ • Check sync config │
│ • Queue outbound    │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│    SyncQueue        │
│ • Emit SYNC.queued  │
│ • Process async     │
│ • Retry on failure  │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ ExternalSyncService │
│ .sync_outbound()    │
│ (existing!)         │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│   Adapter.update()  │
│   or .create()      │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ • mark_synced()     │
│ • Emit SYNC.completed│
└─────────────────────┘
```

### Data Flow: Inbound Webhook

```
Linear sends webhook
         │
         ▼
┌─────────────────────┐
│ POST /webhooks/linear│
│ (generated route)   │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ Validate signature  │──── Invalid ───▶ 401 Unauthorized
│ (from registry)     │
└─────────────────────┘
         │ Valid
         ▼
┌─────────────────────┐
│ Emit SYNC.inbound   │
│ .received event     │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ WebhookHandler      │
│ .process()          │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ Adapter._to_model() │
│ Transform payload   │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ ExternalSyncService │
│ .sync_inbound()     │
│ (existing!)         │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ DB upsert with      │
│ source="webhook"    │
│ in metadata         │
└─────────────────────┘
         │
         ▼
┌─────────────────────┐
│ Emit SYNC.inbound   │
│ .applied event      │
└─────────────────────┘
```

---

## 2. Existing Infrastructure

### ExtensibleFieldsMixin (atoms/fields/mixins.py)

**What it provides:**
```python
class ExtensibleFieldsMixin:
    org_fields: dict[str, Any]      # Organization fields
    user_fields: dict[str, Any]     # User fields
    external_fields: dict[str, dict[str, Any]]  # {provider: {field: value}}

    def get_field_value(field_name, source) -> Any
    def set_field_value(field_name, value, source) -> None
    def get_all_custom_fields() -> dict
```

**How we'll use it:**
- IntegrationMixin extends this mixin
- `external_fields["linear"]["_id"]` stores external ID
- `external_fields["linear"]["field_name"]` stores synced fields

### ExternalSyncService (atoms/fields/sync.py)

**What it provides:**
```python
class ExternalSyncService:
    async def sync_inbound(entity, integration_type, external_data) -> SyncResult
    async def sync_outbound(entity, integration_type) -> dict
```

**Features:**
- Conflict resolution (external_wins, local_wins, newest_wins, manual)
- Fixed field sync (external → schema field)
- Value transformation
- Validation with error collection

**How we'll use it:**
- IntegrationService wraps this
- Called after adapter transforms data

### ExternalFieldMapping (atoms/fields/models.py)

**What it provides:**
```python
class ExternalFieldMapping:
    integration_id: UUID
    integration_type: str  # "salesforce", "linear"
    entity_type: str       # "contact", "deal"
    external_field: str    # "Industry"
    local_field: str       # "industry"
    also_maps_to_fixed: str | None  # Schema field
    fixed_field_sync: FixedFieldSync  # ON_CREATE, ALWAYS, NEVER
    conflict_resolution: ConflictResolution
    sync_direction: SyncDirection
```

**How we'll use it:**
- Already integrated with ExternalSyncService
- No changes needed

### EventSystem (atoms/shared/events/)

**What it provides:**
- EventStore (database + memory backends)
- EventBus (pub/sub with priorities)
- GatedEventBus (rate limiting)
- 6 event categories: LIFECYCLE, ACTIVITY, BUSINESS, STATE, CHANGE, UI

**How we'll use it:**
- Add SYNC as 7th category
- Emit sync events through existing infrastructure

---

## 3. New Components

### 3.1 IntegrationMixin + IntegrationCapability

**Location:**
- Mixin: `pattern_stack/atoms/integrations/mixins.py`
- Capability: `pattern_stack/atoms/capabilities/integration.py`

**Purpose:**
- **IntegrationMixin**: Adds sync_status field and helper methods to models
- **IntegrationCapability**: Declares sync behavior, enables route auto-discovery

```python
# atoms/integrations/mixins.py
class IntegrationMixin(ExtensibleFieldsMixin):
    """Mixin providing external integration fields and methods.

    Extends ExtensibleFieldsMixin with:
    - sync_status tracking per provider
    - External ID helper methods
    - Sync state detection

    Usage:
        class Contact(ActorPattern, IntegrationMixin):
            __tablename__ = "contacts"

            class Pattern:
                integration = IntegrationCapability(providers=["linear"])
    """

    __abstract__ = True

    # New field: sync status per provider
    sync_status = Field(
        dict,
        default=dict,
        server_default=text("'{}'::jsonb"),
        description="Sync status per provider: {provider: {synced_at, version, status}}"
    )

    # === External ID Management ===

    def get_external_id(self, provider: str) -> str | None:
        """Get external ID for a provider (convention: _id key)."""

    def set_external_id(self, provider: str, external_id: str) -> None:
        """Set external ID for a provider."""

    def has_integration(self, provider: str) -> bool:
        """Check if entity is linked to a provider."""

    def list_integrations(self) -> list[str]:
        """List all providers this entity is linked to."""

    # === Sync Status Management ===

    def get_sync_state(self, provider: str) -> SyncState:
        """Get sync state for a provider."""

    def mark_synced(self, provider: str) -> None:
        """Mark entity as synced with provider."""

    def mark_sync_failed(self, provider: str, error: str) -> None:
        """Mark sync as failed, increment error count."""

    def needs_sync(self, provider: str) -> bool:
        """Check if entity needs sync (updated after last sync)."""

    def get_sync_history(self, provider: str) -> list[SyncEvent]:
        """Get sync event history from EventStore."""

    # === Convenience Properties ===

    @property
    def is_synced(self) -> bool:
        """Check if synced with all linked providers."""

    @property
    def has_sync_errors(self) -> bool:
        """Check if any provider has sync errors."""
```

**SyncState Model:**
```python
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class SyncState:
    """Sync status for a single provider.

    Stored in sync_status JSONB field as {provider: SyncState.to_dict()}.
    Uses @dataclass for simple serialization without ORM overhead.
    """
    synced_at: datetime | None = None
    sync_version: int = 0
    status: str = "pending"  # pending, synced, failed, conflict
    last_error: str | None = None
    error_count: int = 0
    last_attempt_at: datetime | None = None

    def to_dict(self) -> dict:
        """Serialize for JSONB storage."""
        return {
            "synced_at": self.synced_at.isoformat() if self.synced_at else None,
            "sync_version": self.sync_version,
            "status": self.status,
            "last_error": self.last_error,
            "error_count": self.error_count,
            "last_attempt_at": self.last_attempt_at.isoformat() if self.last_attempt_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SyncState":
        """Deserialize from JSONB."""
        return cls(
            synced_at=datetime.fromisoformat(data["synced_at"]) if data.get("synced_at") else None,
            sync_version=data.get("sync_version", 0),
            status=data.get("status", "pending"),
            last_error=data.get("last_error"),
            error_count=data.get("error_count", 0),
            last_attempt_at=datetime.fromisoformat(data["last_attempt_at"]) if data.get("last_attempt_at") else None,
        )
```

### 3.2 IntegrationRegistry

**Location:** `pattern_stack/atoms/integrations/registry.py`

**Purpose:** DI container for adapter configuration

```python
class IntegrationRegistry:
    """Runtime registry for integration providers.

    Provides dependency injection for adapters, keeping model
    classes clean and enabling easy testing with mock adapters.

    Usage:
        registry = IntegrationRegistry()

        registry.register(
            provider="linear",
            adapter_factory=lambda: LinearAdapter(client, team_id),
            webhook_secret=os.environ["LINEAR_WEBHOOK_SECRET"],
            entities={
                "contacts": EntitySyncConfig(
                    remote_entity="Issue",
                    sync_mode=SyncMode.BIDIRECTIONAL,
                    conflict_resolution=ConflictResolution.LOCAL_WINS,
                ),
            },
        )

        # Later, in service:
        adapter = registry.get_adapter("linear")
        config = registry.get_entity_config("linear", "contacts")
    """

    def register(
        self,
        provider: str,
        adapter_factory: Callable[[], Any],
        webhook_secret: str | None = None,
        entities: dict[str, EntitySyncConfig] | None = None,
        retry_config: RetryConfig | None = None,
    ) -> None:
        """Register an integration provider."""

    def get_adapter(self, provider: str) -> Any:
        """Get adapter instance (lazy via factory)."""

    def get_entity_config(self, provider: str, entity_type: str) -> EntitySyncConfig | None:
        """Get sync config for an entity type."""

    def get_webhook_secret(self, provider: str) -> str | None:
        """Get webhook secret for signature validation."""

    def list_providers(self) -> list[str]:
        """List all registered providers."""

    def list_entities(self, provider: str) -> list[str]:
        """List entity types configured for a provider."""

    def is_entity_syncable(self, provider: str, entity_type: str) -> bool:
        """Check if entity type is configured for provider."""
```

**Configuration Models:**
```python
from dataclasses import dataclass
from enum import Enum

class SyncMode(str, Enum):
    BIDIRECTIONAL = "bidirectional"
    INBOUND_ONLY = "inbound_only"
    OUTBOUND_ONLY = "outbound_only"

@dataclass
class EntitySyncConfig:
    """Sync configuration for an entity type.

    Defines how a local entity syncs with a remote provider entity.
    """
    remote_entity: str  # What the provider calls it (e.g., "Issue" for Linear)
    sync_mode: SyncMode = SyncMode.BIDIRECTIONAL
    conflict_resolution: ConflictResolution = ConflictResolution.LOCAL_WINS
    field_mapping: dict[str, str] | None = None  # {local_field: remote_field}
    sync_on_create: bool = True
    sync_on_update: bool = True
    sync_on_delete: bool = False

@dataclass
class RetryConfig:
    """Retry configuration for a provider.

    Controls exponential backoff behavior for failed sync operations.
    """
    max_attempts: int = 5
    backoff: str = "exponential"  # "linear", "exponential", "fixed"
    initial_delay_seconds: float = 1.0
    max_delay_seconds: float = 300.0  # 5 minutes ceiling
    dead_letter_after: int = 5  # Move to dead letter queue after N failures
```

### 3.3 IntegrationService

**Location:** `pattern_stack/atoms/integrations/service.py`

**Purpose:** Orchestrate sync operations

**Key Design Principle:** BasePattern already emits CHANGE and LIFECYCLE events automatically
via SQLAlchemy event listeners (`before_update`, `after_update`, `after_insert`, `after_delete`).
IntegrationService **subscribes to these existing events** rather than implementing custom tracking.

```python
class IntegrationService:
    """High-level integration operations.

    Orchestrates:
    - Registry lookups
    - Sync service calls (wraps ExternalSyncService)
    - Event emission (SYNC events only - CHANGE events come from BasePattern)
    - Job queue management (via jobs subsystem)

    IMPORTANT: Does NOT implement change tracking. BasePattern already handles this.
    This service subscribes to EventCategory.CHANGE events emitted by BasePattern.

    Usage:
        service = IntegrationService(registry, event_system, sync_service)

        # Push changes to all providers
        results = await service.push_entity(entity, db)

        # Push to specific provider
        result = await service.push_to_provider(entity, "linear", db)

        # Process inbound webhook
        result = await service.process_webhook("linear", payload, db)
    """

    def __init__(
        self,
        registry: IntegrationRegistry,
        event_system: EventSystem,
        sync_service: ExternalSyncService,
    ):
        self.registry = registry
        self.event_system = event_system
        self.sync_service = sync_service
        self.queue = get_job_queue()  # From jobs subsystem - no custom queue needed

    # === Outbound Operations ===

    async def push_entity(
        self,
        entity: IntegrationMixin,
        db: AsyncSession,
    ) -> dict[str, SyncResult]:
        """Push entity to all configured providers."""

    async def push_to_provider(
        self,
        entity: IntegrationMixin,
        provider: str,
        db: AsyncSession,
        force: bool = False,
    ) -> SyncResult:
        """Push entity to specific provider."""

    async def queue_outbound(
        self,
        entity: IntegrationMixin,
        provider: str,
    ) -> None:
        """Queue entity for async outbound sync."""

    # === Inbound Operations ===

    async def process_webhook(
        self,
        provider: str,
        payload: dict,
        db: AsyncSession,
    ) -> WebhookResult:
        """Process inbound webhook payload."""

    async def apply_inbound(
        self,
        entity: IntegrationMixin,
        provider: str,
        external_data: dict,
        db: AsyncSession,
    ) -> SyncResult:
        """Apply inbound data to entity."""

    # === Reconciliation ===

    async def reconcile(
        self,
        entity_type: str,
        provider: str,
        db: AsyncSession,
        since: datetime | None = None,
    ) -> ReconcileResult:
        """Full or delta reconciliation with provider."""

    async def reconcile_entity(
        self,
        entity: IntegrationMixin,
        provider: str,
        db: AsyncSession,
    ) -> SyncResult:
        """Reconcile single entity with provider."""

    # === Event Handlers ===

    async def on_entity_changed(self, event: Event) -> None:
        """Handle CHANGE events - queue outbound syncs."""

    async def on_entity_created(self, event: Event) -> None:
        """Handle LIFECYCLE.created events."""
```

### 3.4 Webhook Router Generator

**Location:** `pattern_stack/atoms/integrations/router.py`

**Purpose:** Generate webhook routes from registry

```python
def generate_webhook_router(
    registry: IntegrationRegistry,
    prefix: str = "",
) -> APIRouter:
    """Generate webhook routes from registry configuration.

    Creates POST /{provider} routes for each registered provider.
    Routes include:
    - Signature validation
    - Event emission
    - Handler dispatch

    Usage:
        router = generate_webhook_router(registry)
        app.include_router(router, prefix="/webhooks")

        # Creates:
        # POST /webhooks/linear
        # POST /webhooks/salesforce
        # etc.
    """

def generate_sync_router(
    registry: IntegrationRegistry,
    prefix: str = "",
) -> APIRouter:
    """Generate sync management routes.

    Creates routes for:
    - GET /{provider}/status - Sync status for provider
    - POST /{provider}/push/{entity_id} - Manual push
    - POST /{provider}/reconcile - Full reconciliation

    Usage:
        router = generate_sync_router(registry)
        app.include_router(router, prefix="/sync")
    """
```

### 3.5 Jobs Subsystem

**Location:** `pattern_stack/atoms/jobs/`

**Purpose:** Generic job queue infrastructure following the subsystem pattern (like `cache/`)

This is a **framework-level subsystem** that provides Pattern Stack's opinion on job queues.
IntegrationService (and other future services) use this directly—no sync-specific queue needed.

#### Why a Subsystem?

Job scheduling is a generic need (sync, emails, reports, imports). Rather than:
- Build sync-specific queue (not reusable)
- Require Celery/ARQ (heavy dependencies)

We define a **protocol** (the opinion) with **swappable backends** (the flexibility).

#### JobQueue Protocol

```python
# atoms/jobs/protocol.py

class JobQueue(Protocol):
    """Pattern Stack's opinion on job queues.

    Defines the contract that all backends must implement.
    IntegrationService and other services depend on this protocol,
    not specific implementations.
    """

    async def enqueue(
        self,
        job_type: str,
        payload: dict,
        *,
        priority: int = 0,
        delay_seconds: float = 0,
        max_retries: int = 3,
    ) -> str:
        """Submit a job, return job ID."""
        ...

    async def dequeue(
        self,
        job_types: list[str] | None = None,
    ) -> Job | None:
        """Get next available job (or None if queue empty)."""
        ...

    async def complete(self, job_id: str, result: dict | None = None) -> None:
        """Mark job as successfully completed."""
        ...

    async def fail(self, job_id: str, error: str, *, retry: bool = True) -> None:
        """Mark job as failed, optionally schedule retry."""
        ...

    def register_handler(
        self,
        job_type: str,
        handler: Callable[[Job], Awaitable[None]],
    ) -> None:
        """Register a handler for a job type."""
        ...
```

#### Job Types

```python
# atoms/jobs/types.py

class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    DEAD = "dead"  # Max retries exceeded


@dataclass
class Job:
    """A job in the queue."""
    id: str
    job_type: str                    # e.g., "integration.sync_outbound"
    payload: dict                    # Job-specific data
    status: JobStatus = JobStatus.PENDING
    priority: int = 0
    attempts: int = 0
    max_retries: int = 3
    created_at: datetime = field(default_factory=datetime.utcnow)
    scheduled_at: datetime | None = None  # For delayed jobs
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None
    result: dict | None = None


@dataclass
class JobConfig:
    """Configuration for the jobs subsystem."""
    backend: str = "memory"          # "memory", "database"
    database_url: str | None = None  # For database backend
    max_concurrent: int = 10         # Worker concurrency limit
    poll_interval: float = 0.1       # Seconds between dequeue attempts
```

#### JobRecord Model (Persistent History)

```python
# atoms/jobs/models.py

from sqlalchemy import Column, DateTime, Index, Integer, String, text
from sqlalchemy.dialects.postgresql import JSON, UUID as PostgresUUID

from pattern_stack.atoms.data.database import Base


class JobRecord(Base):
    """Persistent record of job execution for audit/history.

    Uses raw Base (NOT BasePattern) following SystemEvent precedent at
    atoms/shared/events/models.py. Infrastructure tables don't need:
    - Soft delete (completed jobs are immutable history)
    - Change tracking (would be recursive and nonsensical)
    - updated_at (jobs transition once: pending → running → completed/failed)

    Persistence Strategy:
    - DatabaseBackend: Jobs live here during processing AND after completion
    - InMemoryBackend: Only persists AFTER completion (for audit trail)
      Queue operations stay in-memory for speed; history goes to DB.
    """
    __tablename__ = "jobs"

    # Primary key (follows SystemEvent pattern)
    id = Column(
        PostgresUUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=text("gen_random_uuid()"),
    )

    # Job identity
    job_id = Column(String(100), nullable=False, unique=True, index=True,
                    comment="Original job ID from queue")
    job_type = Column(String(100), nullable=False, index=True,
                      comment="Job type like 'integration.sync_outbound'")

    # Payload (what was the job?)
    payload = Column(JSON, nullable=False, default=dict,
                     comment="Job-specific data")

    # Execution status
    status = Column(String(20), nullable=False, index=True,
                    comment="Final status: completed, failed, dead")
    attempts = Column(Integer, nullable=False, default=1,
                      comment="Number of execution attempts")

    # Timing
    queued_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        comment="When job was enqueued",
    )
    started_at = Column(DateTime(timezone=True), nullable=True,
                        comment="When execution started")
    completed_at = Column(DateTime(timezone=True), nullable=True,
                          comment="When execution finished")
    duration_ms = Column(Integer, nullable=True,
                         comment="Execution duration in milliseconds")

    # Result/Error
    result = Column(JSON, nullable=True,
                    comment="Job result data if successful")
    error = Column(String(1000), nullable=True,
                   comment="Error message if failed")
    error_traceback = Column(String, nullable=True,
                             comment="Full traceback for debugging")

    # Context
    worker_id = Column(String(100), nullable=True,
                       comment="ID of worker that processed this job")

    # Indexes for common queries
    __table_args__ = (
        Index("ix_job_history_type_status", "job_type", "status"),
        Index("ix_job_history_queued_at", "queued_at"),
        Index("ix_job_history_completed_at", "completed_at"),
    )

    def __repr__(self) -> str:
        return f"<JobRecord(id={self.id}, type={self.job_type}, status={self.status})>"
```

**Why raw `Base` instead of `BasePattern`:**

| Feature | BasePattern | JobRecord Needs |
|---------|-------------|-----------------|
| UUID primary key | ✅ | ✅ (manual) |
| `created_at` | ✅ | ✅ `queued_at` instead |
| `updated_at` | ✅ | ❌ Jobs don't update |
| Soft delete | ✅ | ❌ Archive, don't delete |
| Change tracking | ✅ | ❌ Would be recursive |

This is consistent with `SystemEvent` in `atoms/shared/events/models.py`.

#### Subsystem API

```python
# atoms/jobs/__init__.py

from pattern_stack.atoms.jobs.protocol import JobQueue
from pattern_stack.atoms.jobs.types import Job, JobStatus, JobConfig

_queue: JobQueue | None = None

def configure_jobs(config: JobConfig) -> None:
    """Configure job subsystem - call at app startup."""
    global _queue
    match config.backend:
        case "memory":
            from .backends.memory import InMemoryBackend
            _queue = InMemoryBackend(config)
        case "database":
            from .backends.database import DatabaseBackend
            _queue = DatabaseBackend(config)
        case _:
            raise ValueError(f"Unknown backend: {config.backend}")

def get_job_queue() -> JobQueue:
    """Get configured job queue instance."""
    if _queue is None:
        raise RuntimeError("Jobs not configured. Call configure_jobs() first.")
    return _queue

__all__ = ["JobQueue", "Job", "JobStatus", "JobConfig", "configure_jobs", "get_job_queue"]
```

#### Built-in Backends

**InMemoryBackend** (dev/testing):
```python
# atoms/jobs/backends/memory.py

class InMemoryBackend:
    """In-memory job queue for development and testing.

    Queue Operations (in-memory, fast):
    - Pending jobs stored in asyncio.Queue
    - Running jobs tracked in dict
    - Lost on restart (acceptable for dev/test)

    History Persistence (optional, for audit):
    - Completed/failed jobs written to JobRecord table
    - Configurable via `persist_history` parameter
    - Default: True in dev (for debugging), False in unit tests (speed)

    Usage:
        # Dev mode - persist history for debugging
        backend = InMemoryBackend(config, persist_history=True)

        # Unit tests - pure in-memory for speed
        backend = InMemoryBackend(config, persist_history=False)
    """

    def __init__(
        self,
        config: JobConfig,
        persist_history: bool = True,
        db_session_factory: Callable[[], AsyncSession] | None = None,
    ):
        self._queue: asyncio.Queue[Job] = asyncio.Queue()
        self._jobs: dict[str, Job] = {}
        self._handlers: dict[str, Callable] = {}
        self._config = config
        self._persist_history = persist_history
        self._db_factory = db_session_factory
```

**DatabaseBackend** (simple production):
```python
# atoms/jobs/backends/database.py

class DatabaseBackend:
    """PostgreSQL-backed job queue for production.

    - Persistent (survives restarts)
    - Uses existing Pattern Stack database
    - Supports multiple workers via SELECT FOR UPDATE SKIP LOCKED
    - Good for most production workloads
    """

    # Jobs stored in 'jobs' table with proper indexing
    # Uses PostgreSQL advisory locks for coordination
```

#### Worker

```python
# atoms/jobs/worker.py

class Worker:
    """Processes jobs from the queue.

    Runs as a background task in the same process (asyncio)
    or as a separate worker process for scale.

    Features:
    - Concurrent job processing with semaphore limit
    - Per-job-type rate limiting (optional)
    - Graceful shutdown
    - Error handling with retry
    """

    def __init__(
        self,
        queue: JobQueue,
        max_concurrent: int = 10,
        rate_limits: dict[str, int] | None = None,  # job_type: max_per_second
    ):
        self._queue = queue
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._rate_limits = rate_limits or {}
        self._running = False

    async def start(self) -> None:
        """Start processing jobs."""
        self._running = True
        while self._running:
            job = await self._queue.dequeue()
            if job:
                asyncio.create_task(self._process_job(job))
            else:
                await asyncio.sleep(0.1)

    async def stop(self) -> None:
        """Graceful shutdown - finish current jobs."""
        self._running = False

    async def _process_job(self, job: Job) -> None:
        """Process a single job with concurrency control."""
        async with self._semaphore:
            # Apply rate limit if configured
            if job.job_type in self._rate_limits:
                await self._apply_rate_limit(job.job_type)

            handler = self._queue._handlers.get(job.job_type)
            if not handler:
                await self._queue.fail(job.id, f"No handler for {job.job_type}")
                return

            try:
                await handler(job)
                await self._queue.complete(job.id)
            except Exception as e:
                await self._queue.fail(job.id, str(e), retry=job.attempts < job.max_retries)
```

#### How IntegrationService Uses Jobs

```python
# atoms/integrations/service.py

from pattern_stack.atoms.jobs import get_job_queue, Job

class IntegrationService:
    """Orchestrates sync operations using the jobs subsystem."""

    def __init__(self, registry: IntegrationRegistry, event_system: EventSystem):
        self.registry = registry
        self.event_system = event_system
        self.queue = get_job_queue()  # Uses configured subsystem

    async def start(self) -> None:
        """Register event listeners and job handlers."""
        # Subscribe to entity changes
        self.event_system.bus.subscribe(EventCategory.CHANGE, self._on_entity_changed)

        # Register job handlers
        self.queue.register_handler("integration.sync_outbound", self._handle_sync_outbound)
        self.queue.register_handler("integration.sync_inbound", self._handle_sync_inbound)
        self.queue.register_handler("integration.discover_states", self._handle_discover_states)

    async def _on_entity_changed(self, event: Event) -> None:
        """Entity changed → queue sync jobs (fast, non-blocking)."""
        ctx = sync_context.get()
        if ctx and ctx.source == "webhook":
            return  # Don't sync back to source provider

        for provider in self._get_providers_for(event.entity_type):
            await self.queue.enqueue(
                job_type="integration.sync_outbound",
                payload={
                    "entity_id": str(event.entity_id),
                    "entity_type": event.entity_type,
                    "provider": provider,
                },
                max_retries=3,
            )

    async def _handle_sync_outbound(self, job: Job) -> None:
        """Job handler: actually perform the outbound sync."""
        # Load entity, resolve state, transform, push to provider
        ...
```

#### Extension Point for External Schedulers

For high-volume production, users can implement adapters:

```python
# In user's app (not in Pattern Stack core)
# pip install pattern-stack[arq]

from arq import ArqRedis
from pattern_stack.atoms.jobs import JobQueue

class ARQAdapter(JobQueue):
    """Adapter wrapping ARQ for Redis-backed job queue."""

    def __init__(self, redis_pool: ArqRedis):
        self._redis = redis_pool

    async def enqueue(self, job_type: str, payload: dict, **kwargs) -> str:
        job = await self._redis.enqueue_job(job_type, payload, **kwargs)
        return job.job_id

    # ... implement rest of protocol
```

### 3.6 Dynamic State Resolution

**Location:** `pattern_stack/atoms/integrations/states.py`

**Purpose:** Track provider states dynamically and map them to local states

States/statuses are the most critical field in integration syncing, but they're inherently dynamic:
- Each Linear team has different workflow states
- Monday boards have custom status columns
- Salesforce has configurable picklist values
- Providers add/remove states over time

Rather than hardcode mappings in adapters, we track states as first-class objects with full history.

#### ProviderState Model

```python
class ProviderState(BasePattern):
    """A state/status value from an external provider.

    Discovered via adapter.discover_states() and stored for mapping.
    Tracks when states are added, renamed, or removed by the provider.

    Example:
        ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="abc-123-def",
            remote_name="In Progress",
            remote_type="started",  # Provider's category (backlog, started, completed)
            is_active=True,
            discovered_at=datetime.now(),
        )
    """
    __tablename__ = "provider_states"

    # Identity
    provider = Field(str, required=True, index=True)          # "linear", "monday"
    entity_type = Field(str, required=True, index=True)       # "tasks", "contacts"
    remote_id = Field(str, required=True)                     # Provider's ID for the state

    # State info from provider
    remote_name = Field(str, required=True)                   # "In Progress", "Done"
    remote_type = Field(str, nullable=True)                   # Provider's category if any
    remote_color = Field(str, nullable=True)                  # For UI display
    remote_position = Field(int, nullable=True)               # Sort order from provider

    # Lifecycle
    is_active = Field(bool, default=True, index=True)         # False if removed from provider
    discovered_at = Field(datetime, required=True)
    last_seen_at = Field(datetime, required=True)             # Updated on each discovery
    removed_at = Field(datetime, nullable=True)               # When we noticed it was gone

    # Unique constraint
    __table_args__ = (
        UniqueConstraint("provider", "entity_type", "remote_id", name="uq_provider_state"),
    )
```

#### StateMapping Model

```python
class StateMapping(BasePattern):
    """Maps a provider state to a local state value.

    Supports many-to-one mapping (multiple remote states → one local state)
    and tracks mapping history for audit purposes.

    Example:
        StateMapping(
            provider_state_id=backlog_state.id,
            local_state="draft",
            direction="both",
            is_default=False,
            mapped_by="user",
        )
    """
    __tablename__ = "state_mappings"

    # References
    provider_state_id = Field(UUID, foreign_key="provider_states.id", required=True, index=True)

    # Mapping
    local_state = Field(str, required=True, index=True)       # "draft", "active", "done"
    local_field = Field(str, default="status")                # Which field on local model
    direction = Field(str, default="both")                    # "inbound", "outbound", "both"

    # Metadata
    is_default = Field(bool, default=False)                   # Default outbound for this local_state?
    mapped_by = Field(str, default="system")                  # "system", "user", "auto"
    mapped_at = Field(datetime, required=True)

    # Relationship
    provider_state: ProviderState  # SQLAlchemy relationship
```

#### Adapter Protocol Addition

```python
class IntegrationAdapter(Protocol):
    """Protocol that adapters must implement.

    Each provider (Linear, Jira, Salesforce) implements this protocol.
    The protocol is minimal - only methods needed for bidirectional sync.
    """

    # === CRUD Operations ===

    async def create(self, entity_type: str, data: dict) -> dict:
        """Create entity in provider. Returns {id: external_id, ...}."""
        ...

    async def update(self, entity_type: str, external_id: str, data: dict) -> dict:
        """Update entity in provider. Returns updated data."""
        ...

    async def delete(self, entity_type: str, external_id: str) -> bool:
        """Delete entity in provider. Returns True if deleted."""
        ...

    async def get(self, entity_type: str, external_id: str) -> dict | None:
        """Get single entity from provider. For reconciliation."""
        ...

    async def list(self, entity_type: str, filters: dict | None = None) -> list[dict]:
        """List entities from provider. For reconciliation."""
        ...

    # === State Discovery ===

    async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
        """Fetch available states from the provider.

        Called on integration setup and periodically to detect changes.

        Returns:
            List of discovered states with id, name, type, color, position
        """
        ...

    # === Webhook Processing ===

    def extract_webhook_id(self, payload: dict) -> str:
        """Extract unique webhook ID from payload for idempotency.

        Each provider has different webhook ID conventions:
        - Linear: payload["webhookId"] or hash of payload
        - Jira: headers["X-Atlassian-Webhook-Identifier"]
        - Salesforce: payload["replayId"]

        MUST be implemented by each adapter.
        """
        ...

    def validate_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Validate webhook signature. Provider-specific HMAC validation."""
        ...

    def transform_inbound(self, entity_type: str, payload: dict) -> dict:
        """Transform webhook payload to local field format.

        Returns dict with:
        - Standard fields mapped to local names
        - _remote_state_id or _remote_state_name for state resolution
        - _external_id for entity lookup
        """
        ...

    def transform_outbound(self, entity_type: str, data: dict) -> dict:
        """Transform local data to provider format for create/update."""
        ...


@dataclass
class DiscoveredState:
    """State discovered from a provider."""
    remote_id: str
    remote_name: str
    remote_type: str | None = None      # "backlog", "started", "completed", etc.
    remote_color: str | None = None
    remote_position: int | None = None
```

#### StateDiscoveryService

```python
class StateDiscoveryService:
    """Discovers and syncs provider states to local database.

    Usage:
        discovery = StateDiscoveryService(registry, db)

        # Initial discovery for a provider
        await discovery.discover_all("linear")

        # Periodic refresh (detects added/removed states)
        await discovery.refresh("linear")

        # Get unmapped states (need user attention)
        unmapped = await discovery.get_unmapped_states("linear", "tasks")
    """

    async def discover_all(
        self,
        provider: str,
        entity_types: list[str] | None = None,
    ) -> DiscoveryResult:
        """Discover states for all entity types from a provider.

        Creates ProviderState records for each discovered state.
        Applies auto-mapping for common state names.
        """

    async def refresh(self, provider: str) -> RefreshResult:
        """Refresh states from provider, detecting changes.

        - Marks removed states as is_active=False
        - Adds newly discovered states
        - Updates last_seen_at for existing states
        - Emits sync.states.changed event if changes detected
        """

    async def get_unmapped_states(
        self,
        provider: str,
        entity_type: str,
    ) -> list[ProviderState]:
        """Get states that have no mapping (need user attention)."""

    async def auto_map_state(
        self,
        provider_state: ProviderState,
    ) -> StateMapping | None:
        """Attempt automatic mapping based on common patterns.

        Uses fuzzy matching on state names:
        - "Backlog", "Todo", "Open" → "draft"
        - "In Progress", "Doing", "Active" → "active"
        - "Done", "Completed", "Closed" → "done"
        - "Cancelled", "Canceled", "Won't Do" → "cancelled"
        """

    async def create_mapping(
        self,
        provider_state_id: UUID,
        local_state: str,
        direction: str = "both",
        is_default: bool = False,
    ) -> StateMapping:
        """Create a mapping (typically from user input)."""
```

#### StateMappingService

```python
class StateMappingService:
    """Resolves state mappings during sync operations.

    Usage:
        mapper = StateMappingService(db)

        # Inbound: remote state → local state
        local_state = await mapper.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_id="abc-123",
        )

        # Outbound: local state → remote state ID
        remote_id = await mapper.resolve_outbound(
            provider="linear",
            entity_type="tasks",
            local_state="active",
        )
    """

    async def resolve_inbound(
        self,
        provider: str,
        entity_type: str,
        remote_state_id: str | None = None,
        remote_state_name: str | None = None,
    ) -> str | None:
        """Resolve remote state to local state.

        Returns None if state is unknown (triggers unmapped state handling).
        """

    async def resolve_outbound(
        self,
        provider: str,
        entity_type: str,
        local_state: str,
    ) -> str | None:
        """Resolve local state to remote state ID.

        Uses the mapping marked as is_default=True for this local_state.
        Returns None if no mapping exists.
        """

    async def get_all_mappings(
        self,
        provider: str,
        entity_type: str,
    ) -> dict[str, str]:
        """Get all mappings as {remote_id: local_state} dict."""
```

#### Integration with Sync Flow

```python
# In IntegrationService

async def _apply_inbound_data(
    self,
    entity: IntegrationMixin,
    provider: str,
    data: dict,
    db: AsyncSession,
) -> None:
    """Apply inbound data, resolving states dynamically."""

    # Check for state field in incoming data
    if "_remote_state_id" in data or "_remote_state_name" in data:
        local_state = await self.state_mapper.resolve_inbound(
            provider=provider,
            entity_type=entity.__tablename__,
            remote_state_id=data.pop("_remote_state_id", None),
            remote_state_name=data.pop("_remote_state_name", None),
        )

        if local_state is None:
            # Unknown state - emit event, use default, flag for review
            await self._handle_unmapped_state(entity, provider, data)
            local_state = "draft"  # Safe default

        data["status"] = local_state

    # Apply remaining fields...
```

#### New SYNC Events for States

Add to event types table:

| Event Type | When Emitted | Key Metadata |
|------------|--------------|--------------|
| `sync.states.discovered` | New states found | provider, count, states |
| `sync.states.removed` | States no longer in provider | provider, states |
| `sync.states.mapped` | User created mapping | provider, remote_state, local_state |
| `sync.states.unmapped` | Inbound had unknown state | provider, remote_state, entity_id |

#### Example: Linear State Discovery

```python
# In LinearAdapter

async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
    """Fetch workflow states from Linear."""
    query = """
    query GetWorkflowStates($teamId: String!) {
        team(id: $teamId) {
            states {
                nodes {
                    id
                    name
                    type      # backlog, unstarted, started, completed, canceled
                    color
                    position
                }
            }
        }
    }
    """
    result = await self._query(query, {"teamId": self.team_id})

    return [
        DiscoveredState(
            remote_id=state["id"],
            remote_name=state["name"],
            remote_type=state["type"],
            remote_color=state["color"],
            remote_position=state["position"],
        )
        for state in result["team"]["states"]["nodes"]
    ]
```

#### Auto-Mapping Patterns

```python
# Common state name patterns for auto-mapping
AUTO_MAP_PATTERNS: dict[str, list[str]] = {
    "draft": [
        "backlog", "todo", "open", "new", "triage",
        "unstarted", "not started", "pending",
    ],
    "active": [
        "in progress", "doing", "active", "started",
        "in development", "working", "wip",
    ],
    "in_review": [
        "in review", "review", "code review", "qa",
        "testing", "validation", "awaiting review",
    ],
    "done": [
        "done", "completed", "closed", "resolved",
        "finished", "shipped", "deployed",
    ],
    "cancelled": [
        "cancelled", "canceled", "won't do", "wontfix",
        "duplicate", "invalid", "won't fix",
    ],
}

def auto_map_state_name(remote_name: str) -> str | None:
    """Attempt to auto-map a state name to a local state."""
    normalized = remote_name.lower().strip()
    for local_state, patterns in AUTO_MAP_PATTERNS.items():
        if normalized in patterns:
            return local_state
    return None
```

### 3.7 Webhook Idempotency

**Location:** `pattern_stack/atoms/integrations/models.py`

**Purpose:** Prevent duplicate webhook processing when providers retry delivery

Providers (Linear, Jira, etc.) retry webhooks if they don't receive timely responses. Without idempotency tracking, the same webhook could be processed multiple times.

#### WebhookEvent Model

```python
class WebhookEvent(Base):
    """Track processed webhooks for deduplication.

    Uses raw Base (not BasePattern) - infrastructure table like JobRecord.
    """
    __tablename__ = "webhook_events"

    id = Column(UUID, primary_key=True, server_default=text("gen_random_uuid()"))
    provider = Column(String(50), nullable=False, index=True)
    webhook_id = Column(String(200), nullable=False)  # Provider's ID for the webhook
    event_type = Column(String(100), nullable=False)  # "issue.updated", etc.
    received_at = Column(DateTime(timezone=True), server_default=text("CURRENT_TIMESTAMP"))
    processed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), default="received")  # received, processing, completed, failed

    __table_args__ = (
        UniqueConstraint("provider", "webhook_id", name="uq_webhook_event"),
        Index("ix_webhook_received", "received_at"),  # For cleanup job
    )
```

#### Idempotent Processing Flow

```python
async def process_webhook(provider: str, payload: dict, db: AsyncSession) -> WebhookResult:
    webhook_id = extract_webhook_id(provider, payload)  # Provider-specific extraction

    # Idempotency check - early return for duplicates
    existing = await db.execute(
        select(WebhookEvent).where(
            WebhookEvent.provider == provider,
            WebhookEvent.webhook_id == webhook_id,
        )
    )
    if existing.scalar_one_or_none():
        await emit_event("sync.inbound.duplicate", provider=provider, webhook_id=webhook_id)
        return WebhookResult(status="duplicate", skipped=True)

    # Record receipt BEFORE processing (prevents race conditions)
    event = WebhookEvent(
        provider=provider,
        webhook_id=webhook_id,
        event_type=payload.get("type", "unknown"),
    )
    db.add(event)
    await db.commit()  # Commit early - concurrent webhook will see this

    try:
        result = await _apply_webhook(provider, payload, db)
        event.status = "completed"
        event.processed_at = datetime.utcnow()
    except Exception as e:
        event.status = "failed"
        raise
    finally:
        await db.commit()

    return result
```

#### Cleanup Job

```python
# Scheduled job to clean old webhook records
# Registered as: integration.cleanup_webhooks

async def cleanup_old_webhooks(db: AsyncSession) -> int:
    """Delete webhook events older than retention period."""
    cutoff = datetime.utcnow() - timedelta(days=IntegrationDefaults.WEBHOOK_RETENTION_DAYS)
    result = await db.execute(
        delete(WebhookEvent).where(WebhookEvent.received_at < cutoff)
    )
    return result.rowcount
```

### 3.8 Integration Constants

**Location:** `pattern_stack/atoms/integrations/constants.py`

**Purpose:** Centralize configurable defaults, eliminate magic numbers

```python
"""Integration subsystem constants.

All configurable values in one place. No magic numbers scattered through code.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class IntegrationDefaults:
    """Default values for integration configuration.

    These can be overridden via IntegrationConfig at app startup.
    """

    # === State Cache ===
    STATE_CACHE_TTL_HOURS: int = 24
    """Maximum age of cached provider states before forced refresh."""

    # === Webhook Processing ===
    WEBHOOK_RETENTION_DAYS: int = 7
    """Days to retain webhook events for idempotency tracking."""

    # === Retry Configuration ===
    DEFAULT_MAX_RETRIES: int = 3
    """Default maximum retry attempts for failed sync jobs."""

    INITIAL_RETRY_DELAY_SECONDS: float = 1.0
    """Initial delay before first retry (exponential backoff base)."""

    MAX_RETRY_DELAY_SECONDS: float = 300.0
    """Maximum delay between retries (5 minutes ceiling)."""

    # === Job Queue ===
    DEFAULT_JOB_TIMEOUT_SECONDS: int = 30
    """Default timeout for sync job execution."""

    WORKER_POLL_INTERVAL_SECONDS: float = 0.1
    """Interval between queue polls when idle."""

    DEFAULT_CONCURRENCY_LIMIT: int = 10
    """Default maximum concurrent jobs per worker."""

    # === State Discovery ===
    STATE_REFRESH_ON_UNKNOWN: bool = True
    """Trigger state refresh when inbound has unmapped state."""

    STATE_REFRESH_ON_ERROR: bool = True
    """Trigger state refresh when sync fails (might be stale state ID)."""

    STATE_REFRESH_ON_STARTUP: bool = True
    """Discover states when app starts (non-blocking job)."""

    STATE_REFRESH_ON_WEBHOOK_HINT: bool = True
    """Refresh states when provider sends state-change webhook."""

    # === State Discovery Rate Limiting (Prevents Retry Storms) ===
    STATE_REFRESH_MIN_INTERVAL_SECONDS: int = 60
    """Minimum seconds between state discovery jobs for same provider.
    Prevents retry storms when sync failures trigger repeated discoveries."""

    STATE_REFRESH_MAX_PER_HOUR: int = 10
    """Maximum state discovery jobs per provider per hour.
    Circuit breaker to prevent runaway discovery loops."""

    STATE_REFRESH_BACKOFF_ON_ERROR: bool = True
    """Apply exponential backoff if state discovery itself fails.
    Prevents hammering provider API when it's having issues."""


# Singleton instance for easy import
DEFAULTS = IntegrationDefaults()
```

#### StateCacheConfig (Using Constants)

```python
from dataclasses import dataclass
from pattern_stack.atoms.integrations.constants import DEFAULTS

@dataclass
class StateCacheConfig:
    """Configuration for state caching and refresh behavior.

    Controls when provider states are discovered/refreshed.
    All defaults come from IntegrationDefaults - no magic numbers.
    """

    cache_ttl_hours: int = DEFAULTS.STATE_CACHE_TTL_HOURS
    """Max age before forced refresh."""

    # Rate limiting (prevents retry storms)
    min_interval_seconds: int = DEFAULTS.STATE_REFRESH_MIN_INTERVAL_SECONDS
    """Minimum seconds between discoveries for same provider."""

    max_per_hour: int = DEFAULTS.STATE_REFRESH_MAX_PER_HOUR
    """Maximum discoveries per provider per hour."""

    refresh_on_unknown_state: bool = DEFAULTS.STATE_REFRESH_ON_UNKNOWN
    """Trigger refresh when inbound webhook has unmapped state."""

    refresh_on_sync_error: bool = DEFAULTS.STATE_REFRESH_ON_ERROR
    """Trigger refresh when sync fails (might be stale state ID)."""

    refresh_on_startup: bool = DEFAULTS.STATE_REFRESH_ON_STARTUP
    """Discover states when app starts (non-blocking job)."""

    refresh_on_webhook_hint: bool = DEFAULTS.STATE_REFRESH_ON_WEBHOOK_HINT
    """Refresh when provider sends state-change webhook."""
```

---

## 4. SYNC Event Category

### New Category

```python
class EventCategory(str, Enum):
    LIFECYCLE = "lifecycle"
    ACTIVITY = "activity"
    BUSINESS = "business"
    STATE = "state"
    CHANGE = "change"
    UI = "ui"
    SYNC = "sync"  # NEW
```

### Event Types

| Event Type | When Emitted | Key Metadata |
|------------|--------------|--------------|
| `sync.inbound.received` | Webhook received | provider, webhook_id |
| `sync.inbound.validated` | Signature valid | provider |
| `sync.inbound.applied` | Changes written | provider, fields_updated |
| `sync.inbound.skipped` | No changes needed | provider, reason |
| `sync.inbound.rejected` | Validation failed | provider, errors |
| `sync.inbound.duplicate` | Duplicate webhook | provider, webhook_id |
| `sync.outbound.queued` | Change detected | provider, job_id |
| `sync.outbound.started` | Sync attempt started | provider, attempt |
| `sync.outbound.completed` | Successfully pushed | provider, external_id |
| `sync.outbound.failed` | Attempt failed | provider, error, will_retry |
| `sync.outbound.dead_letter` | Max retries exceeded | provider, error |
| `sync.conflict.detected` | Both sides changed | provider, conflicts |
| `sync.conflict.resolved` | Auto-resolved | provider, resolution |
| `sync.reconcile.started` | Reconciliation started | provider, scope |
| `sync.reconcile.completed` | Reconciliation done | provider, stats |
| `sync.states.discovered` | New states found | provider, count, states |
| `sync.states.removed` | States no longer in provider | provider, states |
| `sync.states.mapped` | User created mapping | provider, remote_state, local_state |
| `sync.states.unmapped` | Inbound had unknown state | provider, remote_state, entity_id |

### Default Behavior

```python
# In EventSystem defaults
SYNC: {"persist": True, "broadcast": True}
```

### Event Data Example

```python
EventData(
    event_category=EventCategory.SYNC,
    event_type="sync.outbound.completed",
    entity_type="contact",
    entity_id="uuid-here",
    metadata={
        "provider": "linear",
        "external_id": "AGENT-123",
        "fields_synced": ["name", "email", "status"],
        "sync_version": 5,
        "duration_ms": 234,
    },
)
```

---

## 5. File Structure

```
pattern_stack/atoms/
├── jobs/                            # NEW SUBSYSTEM: Generic job queue
│   ├── __init__.py                 # configure_jobs(), get_job_queue()
│   ├── types.py                    # Job, JobStatus, JobConfig
│   ├── models.py                   # JobRecord (persistent history, uses raw Base)
│   ├── protocol.py                 # JobQueue protocol
│   ├── worker.py                   # Worker with concurrency control
│   └── backends/
│       ├── __init__.py
│       ├── memory.py               # InMemoryBackend (dev/testing)
│       └── database.py             # DatabaseBackend (production)
│
├── integrations/                    # NEW DIRECTORY
│   ├── __init__.py                 # Public exports, configure_integrations()
│   ├── mixins.py                   # IntegrationMixin (model fields/methods)
│   ├── constants.py                # IntegrationDefaults (no magic numbers)
│   ├── config.py                   # IntegrationConfig, ProviderConfig
│   ├── types.py                    # SyncMode, SyncState, DiscoveredState
│   ├── models.py                   # WebhookEvent (idempotency tracking)
│   ├── context.py                  # SyncContext for loop prevention
│   ├── registry.py                 # IntegrationRegistry
│   ├── service.py                  # IntegrationService (uses get_job_queue())
│   ├── router.py                   # generate_webhook_router
│   ├── protocols.py                # IntegrationAdapter protocol
│   ├── states/                     # Dynamic state resolution
│   │   ├── __init__.py
│   │   ├── models.py               # ProviderState, StateMapping
│   │   ├── discovery.py            # StateDiscoveryService
│   │   ├── mapper.py               # StateMappingService
│   │   └── patterns.py             # AUTO_MAP_PATTERNS, auto_map_state_name
│   └── handlers/                   # Provider-specific webhook handlers
│       ├── __init__.py
│       ├── base.py                 # WebhookHandler protocol
│       └── generic.py              # Generic handler implementation
│
├── capabilities/
│   ├── integration.py              # NEW: IntegrationCapability
│   └── routers/
│       └── integration.py          # NEW: sync routes
│
├── shared/events/
│   └── types.py                    # Add SYNC to EventCategory
│
├── testing/
│   └── integrations.py             # NEW: MockAdapter for testing
│
└── fields/                         # EXISTING - no changes needed
    ├── mixins.py                   # ExtensibleFieldsMixin
    ├── sync.py                     # ExternalSyncService
    └── models.py                   # ExternalFieldMapping
```

---

## 6. Implementation Phases

### Phase 1: Jobs Subsystem (4-5 hours)

**Goal:** Generic job queue infrastructure following subsystem pattern

**Tasks:**
1. Create `atoms/jobs/types.py`
   - Job dataclass (runtime representation)
   - JobStatus enum
   - JobConfig dataclass

2. Create `atoms/jobs/models.py`
   - JobRecord model (persistent history)
   - Uses raw `Base` (follows SystemEvent pattern)
   - Includes indexes for common queries

3. Create `atoms/jobs/protocol.py`
   - JobQueue protocol
   - enqueue, dequeue, complete, fail, register_handler

4. Create `atoms/jobs/backends/memory.py`
   - InMemoryBackend implementation
   - asyncio.Queue-based for queue operations
   - Persists completed jobs to JobRecord table

5. Create `atoms/jobs/backends/database.py`
   - DatabaseBackend implementation
   - PostgreSQL with SELECT FOR UPDATE SKIP LOCKED
   - Persistent queue + history

6. Create `atoms/jobs/worker.py`
   - Worker class with concurrency control
   - Semaphore-based rate limiting
   - Saves JobRecord after each job completion
   - Graceful shutdown

7. Create `atoms/jobs/__init__.py`
   - configure_jobs(), get_job_queue()
   - Public exports

8. Write tests
   - Protocol compliance for both backends
   - JobRecord persistence
   - Worker concurrency behavior
   - Job lifecycle (enqueue → process → complete/fail → history)
   - Retry behavior

**Deliverable:** Working jobs subsystem with memory and database backends, persistent history

### Phase 2: Core Pattern + State Resolution (6-8 hours)

**Goal:** IntegrationMixin + IntegrationCapability with sync status tracking AND dynamic state resolution

**Tasks:**
1. Create `atoms/integrations/types.py`
   - SyncState, SyncMode, SyncResult models
   - DiscoveredState dataclass

2. Create `atoms/integrations/protocols.py`
   - IntegrationAdapter protocol (including `discover_states()`)

3. Create `atoms/integrations/context.py`
   - SyncContext dataclass for loop prevention
   - Context variable management (follows `atoms/patterns/context.py` precedent)
   - Use `contextvars.ContextVar` like existing `get_current_user_id()` pattern
   - Async context manager for webhook processing scope

4. Create `atoms/integrations/mixins.py`
   - IntegrationMixin extending ExtensibleFieldsMixin
   - sync_status JSONB field
   - External ID helpers (get/set/has)
   - Sync status management (mark_synced, mark_sync_failed)
   - needs_sync() detection

5. Create `atoms/capabilities/integration.py`
   - IntegrationCapability dataclass implementing Capability protocol
   - configure() → returns integration config for BasePattern
   - get_router() → returns sync routes for entity
   - Attributes: providers, sync_mode, state_field, expose_api

6. Create `atoms/capabilities/routers/integration.py`
   - create_sync_router() function
   - GET /{id}/sync-status endpoint
   - POST /{id}/sync endpoint
   - POST /{id}/reconcile endpoint

7. Create `atoms/integrations/states/` directory:
   - `models.py`: ProviderState, StateMapping models
   - `discovery.py`: StateDiscoveryService
   - `mapper.py`: StateMappingService
   - `patterns.py`: AUTO_MAP_PATTERNS, auto_map_state_name()

8. Add SYNC to EventCategory
   - Update `atoms/shared/events/types.py`
   - Add default behavior in EventSystem
   - Include state-specific events (discovered, mapped, unmapped)

9. Write tests
   - Unit tests for IntegrationMixin
   - Unit tests for IntegrationCapability
   - Test sync status tracking
   - Test state discovery and mapping
   - Test auto-mapping patterns

**Deliverable:** Working IntegrationMixin + IntegrationCapability with dynamic state resolution

### Phase 3: DI Registry (2-3 hours)

**Goal:** IntegrationRegistry for adapter configuration

**Tasks:**
1. Create `atoms/integrations/registry.py`
   - IntegrationRegistry class
   - Provider registration
   - Adapter factory pattern
   - Entity config lookups

2. Create `atoms/integrations/__init__.py`
   - Public exports

3. Write tests
   - Registry operations
   - Factory instantiation
   - Config lookups

**Deliverable:** Working DI container

### Phase 4: Webhook Router (3-4 hours)

**Goal:** Auto-generated webhook routes

**Tasks:**
1. Create `atoms/integrations/router.py`
   - generate_webhook_router()
   - generate_sync_router()
   - Signature validation helpers

2. Create `atoms/integrations/handlers/base.py`
   - WebhookHandler protocol
   - Common validation logic

3. Create `atoms/integrations/handlers/generic.py`
   - Generic handler implementation

4. Write tests
   - Route generation
   - Signature validation
   - Handler dispatch

**Deliverable:** Working webhook infrastructure

### Phase 5: Sync Service (4-6 hours)

**Goal:** IntegrationService using jobs subsystem

**Tasks:**
1. Create `atoms/integrations/service.py`
   - IntegrationService class
   - Uses `get_job_queue()` from jobs subsystem (no sync-specific queue)
   - Outbound sync orchestration via job handlers
   - Inbound webhook processing
   - Loop prevention via SyncContext
   - State mapping integration (resolve_inbound/resolve_outbound)

2. Define job types:
   - `integration.sync_outbound` - Push entity to provider
   - `integration.sync_inbound` - Apply inbound webhook data
   - `integration.discover_states` - Refresh provider states

3. Wire up EventBus listeners
   - Listen for CHANGE events
   - Queue outbound sync jobs
   - Handle unmapped states

4. Write tests
   - Outbound sync flow with state mapping
   - Inbound webhook flow with state resolution
   - Loop prevention
   - Job handler behavior

**Deliverable:** Full sync orchestration using jobs subsystem

### Phase 6: Demo (4-6 hours)

**Goal:** Working Jira integration with state discovery

**Why Jira:**
- Free tier includes full API access + webhooks
- 10 users, unlimited projects (sufficient for demo)
- OAuth 2.0 and API token authentication
- Workflow States API available
- Industry-standard integration target

**Tasks:**
1. Create JiraAdapter
   - Implement IntegrationAdapter protocol
   - Implement `discover_states()` using Workflow States API
   - Support API token authentication (simpler for demo)

2. Create demo application in `examples/integration_demo/`
   - Configure jobs subsystem
   - Configure integration registry
   - Set up webhooks (Jira Software webhooks)
   - Show bidirectional sync

3. State discovery demo flow:
   - On app startup, discover Jira workflow states (To Do, In Progress, Done, etc.)
   - Auto-map common states (To Do→draft, In Progress→active, Done→done)
   - Show unmapped states (if any) requiring user attention
   - Demonstrate state changes flowing both directions

4. Create demo script/video showing:
   - Initial state discovery from Jira project
   - Auto-mapping in action
   - Change in app → appears in Jira with correct status
   - Change in Jira → appears in app with mapped state
   - Audit trail visible (SYNC events in event store)
   - Adding a new status in Jira → detected on refresh
   - Job queue processing visible
   - Webhook idempotency (duplicate webhooks handled)

**Deliverable:** Compelling demo showcasing jobs subsystem + dynamic state resolution with real-world Jira integration

---

## 7. API Design

### Configuration API

```python
# your_app/config/integrations.py

from pattern_stack.atoms.integrations import (
    IntegrationRegistry,
    EntitySyncConfig,
    SyncMode,
    RetryConfig,
)
from your_app.adapters import LinearAdapter, JiraAdapter

def configure_integrations() -> IntegrationRegistry:
    """Configure all integrations - called at app startup."""

    registry = IntegrationRegistry()

    # Linear
    registry.register(
        provider="linear",
        adapter_factory=lambda: LinearAdapter(
            api_key=settings.LINEAR_API_KEY,
            team_id=settings.LINEAR_TEAM_ID,
        ),
        webhook_secret=settings.LINEAR_WEBHOOK_SECRET,
        entities={
            "tasks": EntitySyncConfig(
                remote_entity="Issue",
                sync_mode=SyncMode.BIDIRECTIONAL,
            ),
            "projects": EntitySyncConfig(
                remote_entity="Project",
                sync_mode=SyncMode.INBOUND_ONLY,
            ),
        },
        retry_config=RetryConfig(
            max_attempts=5,
            backoff="exponential",
        ),
    )

    # Jira
    registry.register(
        provider="jira",
        adapter_factory=lambda: JiraAdapter(
            base_url=settings.JIRA_BASE_URL,
            api_token=settings.JIRA_API_TOKEN,
            email=settings.JIRA_EMAIL,
            project_key=settings.JIRA_PROJECT_KEY,
        ),
        webhook_secret=settings.JIRA_WEBHOOK_SECRET,
        entities={
            "tasks": EntitySyncConfig(
                remote_entity="Issue",
                sync_mode=SyncMode.BIDIRECTIONAL,
            ),
        },
    )

    return registry
```

### Application Setup

```python
# your_app/main.py

from fastapi import FastAPI
from pattern_stack.atoms.integrations import (
    generate_webhook_router,
    generate_sync_router,
    IntegrationMiddleware,
    IntegrationService,
)
from your_app.config.integrations import configure_integrations

app = FastAPI()

# Configure integrations
registry = configure_integrations()

# Add middleware
app.add_middleware(IntegrationMiddleware, registry=registry)

# Add routes
app.include_router(
    generate_webhook_router(registry),
    prefix="/webhooks",
    tags=["Webhooks"],
)
app.include_router(
    generate_sync_router(registry),
    prefix="/sync",
    tags=["Sync"],
)

# Create service using lifespan (NOT deprecated @app.on_event)
# This follows the pattern in atoms/app/factory.py
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # === Startup ===
    # Configure jobs subsystem
    configure_jobs(JobConfig(backend="database"))

    # Create integration service
    app.state.integration_service = IntegrationService(
        registry=registry,
        event_system=get_event_system(),
        sync_service=ExternalSyncService(),
    )

    # Start service (registers event listeners and job handlers)
    await app.state.integration_service.start()

    yield  # Application runs here

    # === Shutdown ===
    await app.state.integration_service.stop()

# Pass lifespan to FastAPI
app = FastAPI(lifespan=lifespan)
```

### Using in Code

```python
# In your service layer

async def update_task(
    task_id: UUID,
    data: TaskUpdate,
    db: AsyncSession,
    integration_service: IntegrationService,
) -> Task:
    # Update task
    task = await db.get(Task, task_id)
    for key, value in data.dict(exclude_unset=True).items():
        setattr(task, key, value)

    await db.commit()

    # Sync will happen automatically via EventBus listener
    # OR explicitly:
    # await integration_service.push_entity(task, db)

    return task
```

### Generated Routes

```
POST /webhooks/linear          # Receive Linear webhooks
POST /webhooks/jira            # Receive Jira webhooks

GET  /sync/linear/status       # Get Linear sync status
GET  /sync/jira/status         # Get Jira sync status

POST /sync/linear/push/{id}    # Manual push to Linear
POST /sync/jira/push/{id}      # Manual push to Jira

POST /sync/linear/reconcile    # Full Linear reconciliation
POST /sync/jira/reconcile      # Full Jira reconciliation

POST /sync/{provider}/discover-states  # Trigger state discovery
```

---

## 8. MVP vs Nice-to-Have

### MVP (Demo-Ready)

| Feature | Priority | Notes | PR |
|---------|----------|-------|-----|
| Jobs subsystem | P0 | Generic job queue infrastructure | PR1 |
| IntegrationMixin mixin | P0 | Core pattern | PR1 |
| sync_status field | P0 | Track sync state | PR1 |
| External ID helpers | P0 | get/set/has | PR1 |
| SYNC event category | P0 | 19 event types | PR1 |
| ProviderState + StateMapping | P0 | Dynamic state models | PR1 |
| IntegrationDefaults | P0 | Constants, no magic numbers | PR1 |
| IntegrationRegistry | P0 | DI container | PR2 |
| IntegrationService | P0 | Orchestration | PR2 |
| Webhook router generator | P0 | Auto routes | PR2 |
| Webhook idempotency | P0 | Prevent duplicates | PR2 |
| Signature validation | P0 | Security | PR2 |
| MockAdapter | P0 | Testing infrastructure | PR1 |
| Jira adapter | P0 | Demo (free tier available) | PR2 |
| Basic retry (3x) | P1 | Resilience | PR2 |

### Nice-to-Have (Future)

| Feature | Priority | Notes |
|---------|----------|-------|
| RedisSyncQueue | P2 | High-volume production |
| Circuit breaker | P2 | Provider outage handling |
| Conflict detection | P2 | Version-based |
| Conflict resolution UI | P3 | Manual resolution |
| Reconciliation service | P2 | Catchup after outage |
| Delta sync | P2 | Only changed records |
| Batch operations | P2 | Bulk sync |
| Health dashboard | P3 | Sync status UI |
| Webhook replay | P3 | Re-process missed |
| Linear adapter | P2 | Second provider (agentic-patterns) |
| Salesforce adapter | P3 | Enterprise CRM |
| Rate limit handling | P2 | Provider rate limits |

---

## 9. Testing Strategy

### Test Organization

```
pattern_stack/__tests__/
├── atoms/
│   ├── jobs/
│   │   ├── test_protocol.py          # Protocol compliance
│   │   ├── test_memory_backend.py    # InMemoryBackend
│   │   ├── test_database_backend.py  # DatabaseBackend (postgres marker)
│   │   ├── test_worker.py            # Concurrency, shutdown
│   │   └── test_job_record.py        # History persistence
│   │
│   └── integrations/
│       ├── test_pattern.py           # IntegrationMixin mixin
│       ├── test_registry.py          # DI container
│       ├── test_service.py           # Orchestration
│       ├── test_context.py           # Loop prevention
│       ├── test_router.py            # Route generation
│       ├── test_idempotency.py       # Webhook deduplication
│       │
│       └── states/
│           ├── test_models.py        # ProviderState, StateMapping
│           ├── test_discovery.py     # StateDiscoveryService
│           ├── test_mapper.py        # StateMappingService
│           └── test_auto_mapping.py  # Pattern matching
```

### Priority Test Cases

#### P0 (Critical - PR1)

| Category | Test | What We're Verifying |
|----------|------|---------------------|
| Network | `test_outbound_network_timeout` | Job retries on timeout |
| Network | `test_outbound_connection_refused` | Graceful error handling |
| Auth | `test_inbound_webhook_signature_validation_fails` | 401 on invalid signature |
| Idempotency | `test_rapid_webhook_sequence_idempotency` | Duplicates detected |
| Idempotency | `test_rapid_webhook_sequence_out_of_order` | Version check prevents stale |
| Loop Prevention | `test_webhook_prevents_sync_loop` | source=webhook skips outbound |
| Loop Prevention | `test_webhook_exception_clears_sync_context` | No context pollution |
| State Mapping | `test_inbound_webhook_unknown_new_state` | Fallback + unmapped event |
| State Mapping | `test_discover_states_finds_new_state` | New state → ProviderState |
| Data Integrity | `test_inbound_webhook_entity_not_found_create` | sync_on_create=true |
| Data Integrity | `test_inbound_webhook_finds_entity_by_external_id` | Lookup by external ID |
| Concurrency | `test_concurrent_local_and_remote_update_local_wins` | Conflict resolution |

#### P1 (Important - PR2)

| Category | Test | What We're Verifying |
|----------|------|---------------------|
| Rate Limit | `test_outbound_rate_limit_429_response` | Backoff on 429 |
| Rate Limit | `test_exponential_backoff_ceiling` | Max delay respected |
| Rate Limit | `test_state_discovery_rate_limit_min_interval` | 60s min between discoveries |
| Rate Limit | `test_state_discovery_rate_limit_max_per_hour` | Circuit breaker at 10/hour |
| State Mapping | `test_discover_states_state_removed_from_provider` | Marks inactive |
| State Mapping | `test_outbound_multiple_mappings_picks_default` | is_default honored |
| State Mapping | `test_ambiguous_outbound_no_default_mapping` | Error on ambiguous |
| Concurrency | `test_concurrent_local_and_remote_update_remote_wins` | REMOTE_WINS strategy |
| Concurrency | `test_concurrent_local_and_remote_update_newest_wins` | NEWEST_WINS strategy |
| Concurrency | `test_job_retry_races_with_entity_update` | Version prevents stale |
| Data Integrity | `test_inbound_webhook_entity_soft_deleted_locally` | Soft delete handling |
| Data Integrity | `test_field_type_mismatch_string_to_number` | Transform via adapter |

### MockAdapter (Framework)

**Location:** `pattern_stack/testing/integrations.py`

```python
class MockAdapter:
    """Mock adapter for integration testing with configurable failure modes.

    Implements full IntegrationAdapter protocol for realistic testing.
    Lives in pattern_stack.testing so user apps can import for their tests.
    """

    def __init__(self):
        self.created: list[dict] = []
        self.updated: list[tuple[str, dict]] = []
        self.deleted: list[str] = []
        self.webhooks_processed: list[dict] = []
        self._side_effects: dict[str, Callable] = {}
        self._webhook_counter = 0

    # === CRUD Operations ===

    async def create(self, entity_type: str, data: dict) -> dict:
        """Mock create - tracks calls, can raise configured errors."""
        if "create" in self._side_effects:
            return await self._side_effects["create"](entity_type, data)
        self.created.append({"entity_type": entity_type, "data": data})
        return {"id": str(uuid4())}

    async def update(self, entity_type: str, external_id: str, data: dict) -> dict:
        """Mock update - tracks calls, can raise configured errors."""
        if "update" in self._side_effects:
            return await self._side_effects["update"](entity_type, external_id, data)
        self.updated.append((external_id, data))
        return {"id": external_id}

    async def delete(self, entity_type: str, external_id: str) -> bool:
        """Mock delete."""
        if "delete" in self._side_effects:
            return await self._side_effects["delete"](entity_type, external_id)
        self.deleted.append(external_id)
        return True

    async def get(self, entity_type: str, external_id: str) -> dict | None:
        """Mock get for reconciliation."""
        if "get" in self._side_effects:
            return await self._side_effects["get"](entity_type, external_id)
        return {"id": external_id, "name": f"Mock {entity_type}"}

    async def list(self, entity_type: str, filters: dict | None = None) -> list[dict]:
        """Mock list for reconciliation."""
        if "list" in self._side_effects:
            return await self._side_effects["list"](entity_type, filters)
        return []

    # === State Discovery ===

    async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
        """Mock state discovery - returns configurable states."""
        if "discover_states" in self._side_effects:
            return await self._side_effects["discover_states"](entity_type)
        return self._default_states()

    # === Webhook Processing ===

    def extract_webhook_id(self, payload: dict) -> str:
        """Extract webhook ID - uses payload's id or generates sequential ID."""
        if "webhookId" in payload:
            return payload["webhookId"]
        if "id" in payload:
            return f"mock-webhook-{payload['id']}"
        self._webhook_counter += 1
        return f"mock-webhook-{self._webhook_counter}"

    def validate_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Mock signature validation - configurable for testing."""
        if "validate_signature" in self._side_effects:
            return self._side_effects["validate_signature"](payload, signature, secret)
        # Default: accept "valid-signature", reject others
        return signature == "valid-signature"

    def transform_inbound(self, entity_type: str, payload: dict) -> dict:
        """Mock inbound transform - pass through with standard conventions."""
        if "transform_inbound" in self._side_effects:
            return self._side_effects["transform_inbound"](entity_type, payload)
        return {
            "_external_id": payload.get("id"),
            "_remote_state_id": payload.get("status", {}).get("id"),
            "_remote_state_name": payload.get("status", {}).get("name"),
            **{k: v for k, v in payload.items() if k not in ("id", "status")},
        }

    def transform_outbound(self, entity_type: str, data: dict) -> dict:
        """Mock outbound transform - pass through."""
        if "transform_outbound" in self._side_effects:
            return self._side_effects["transform_outbound"](entity_type, data)
        return data

    # === Test Utilities ===

    def set_side_effect(self, method: str, func: Callable) -> None:
        """Configure failure modes for testing.

        Example:
            adapter.set_side_effect("update", AsyncMock(side_effect=HTTPError(429)))
        """
        self._side_effects[method] = func

    def reset(self) -> None:
        """Clear call history between tests."""
        self.created.clear()
        self.updated.clear()
        self.deleted.clear()
        self.webhooks_processed.clear()
        self._webhook_counter = 0

    @staticmethod
    def _default_states() -> list[DiscoveredState]:
        """Default states for testing."""
        return [
            DiscoveredState("1", "Backlog", "backlog"),
            DiscoveredState("2", "In Progress", "started"),
            DiscoveredState("3", "Done", "completed"),
        ]
```

### Test Fixture Examples

```python
# conftest.py

@pytest.fixture
def mock_adapter():
    """Provide fresh MockAdapter for each test."""
    return MockAdapter()

@pytest.fixture
def registry_with_mock(mock_adapter):
    """Registry configured with mock adapter."""
    registry = IntegrationRegistry()
    registry.register(
        provider="test",
        adapter_factory=lambda: mock_adapter,
        entities={"tasks": EntitySyncConfig(remote_entity="Issue")},
    )
    return registry

@pytest.fixture
def failing_adapter():
    """Adapter that fails on first update, succeeds on retry."""
    adapter = MockAdapter()
    call_count = {"update": 0}

    async def flaky_update(entity_id, data):
        call_count["update"] += 1
        if call_count["update"] == 1:
            raise HTTPError(503, "Service Unavailable")
        return {"id": entity_id}

    adapter.set_side_effect("update", flaky_update)
    return adapter
```

---

## 10. Migration Guide

### Adding to Existing Model

```python
# Before
class Contact(ActorPattern):
    __tablename__ = "contacts"
    name = Field(str, required=True)

# After
class Contact(ActorPattern, IntegrationMixin):
    __tablename__ = "contacts"
    name = Field(str, required=True)
```

### Database Migration

```python
# alembic revision

def upgrade():
    # Add sync_status column (IntegrationMixin)
    # external_fields already exists from ExtensibleFieldsMixin
    op.add_column(
        'contacts',
        sa.Column('sync_status', JSONB, server_default='{}', nullable=False)
    )

def downgrade():
    op.drop_column('contacts', 'sync_status')
```

### Configuring Integrations

```python
# 1. Create config file
# your_app/config/integrations.py

# 2. Configure in main.py
registry = configure_integrations()
app.include_router(generate_webhook_router(registry), prefix="/webhooks")

# 3. Set up webhooks in provider
# Linear: Settings > API > Webhooks > Add
# Jira: Project Settings > Automation > Webhooks
# URL: https://your-app.com/webhooks/{provider}
```

### Jira Setup (Free Tier)

1. **Create Jira Cloud Account**: https://www.atlassian.com/software/jira/free
2. **Get API Token**: https://id.atlassian.com/manage-profile/security/api-tokens
3. **Configure Webhook**:
   - Project Settings → Automation → Create Rule
   - Trigger: Issue Created/Updated
   - Action: Send Webhook
   - URL: `https://your-app.com/webhooks/jira`
4. **Environment Variables**:
   ```bash
   JIRA_BASE_URL=https://your-org.atlassian.net
   JIRA_EMAIL=your-email@example.com
   JIRA_API_TOKEN=your-api-token
   JIRA_PROJECT_KEY=PROJ
   JIRA_WEBHOOK_SECRET=your-webhook-secret
   ```

---

## Appendix A: Protocol Compatibility

IntegrationMixin works with adapters implementing these protocols from agentic-patterns:

- `TaskProtocol` - Issue/task CRUD
- `ProjectProtocol` - Project CRUD
- `UserProtocol` - User/team read
- `TagProtocol` - Label/tag CRUD
- `CommentProtocol` - Comment CRUD
- `DocumentProtocol` - Document CRUD
- `SprintProtocol` - Sprint/cycle CRUD

The adapter transforms between provider format and protocol format.
IntegrationMixin + ExternalSyncService handle the local storage.

---

## Appendix B: Conflict Resolution Strategies

| Strategy | Behavior | Use Case |
|----------|----------|----------|
| `LOCAL_WINS` | Local changes overwrite remote | Your app is source of truth |
| `REMOTE_WINS` | Remote changes overwrite local | External system is source of truth |
| `NEWEST_WINS` | Most recent timestamp wins | Eventual consistency |
| `MANUAL` | Flag for human review | Critical data |

Configured per entity in `EntitySyncConfig.conflict_resolution`.

---

## Appendix C: Signature Validation

### Linear

```python
import hmac
import hashlib

def verify_linear_signature(request: Request, secret: str) -> bool:
    signature = request.headers.get("Linear-Signature")
    body = await request.body()
    expected = hmac.new(
        secret.encode(),
        body,
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected)
```

### Salesforce

```python
# Salesforce uses different mechanism - org ID validation
def verify_salesforce_webhook(request: Request, org_id: str) -> bool:
    payload = await request.json()
    return payload.get("organizationId") == org_id
```

### Generic

```python
# Registry stores validator per provider
registry.register(
    provider="custom",
    signature_validator=my_custom_validator,
)
```

---

## Appendix D: Review Changelog (2025-01-11)

Changes made based on codebase analysis and review feedback:

### Model Base Class Strategy (NEW)
- Added explicit table showing which models use raw `Base` vs `BasePattern`
- `JobRecord` and `WebhookEvent` → raw `Base` (infrastructure)
- `ProviderState` and `StateMapping` → `BasePattern` (domain entities)
- References `SystemEvent` precedent at `atoms/shared/events/models.py`

### Data Type Corrections
- Changed `SyncState` from undefined `ProtocolModel` to `@dataclass` with serialization
- Changed `EntitySyncConfig` and `RetryConfig` from `ProtocolModel` to `@dataclass`
- Changed `StateCacheConfig` from `ProtocolModel` to `@dataclass`

### IntegrationService Clarifications
- Added note: BasePattern already emits CHANGE/LIFECYCLE events automatically
- IntegrationService **subscribes** to existing events (doesn't duplicate tracking)
- Removed custom queue parameter - uses `get_job_queue()` from jobs subsystem

### IntegrationAdapter Protocol Expansion
- Added full protocol with all methods: `create`, `update`, `delete`, `get`, `list`
- Added `extract_webhook_id()` - required for idempotency (provider-specific)
- Added `validate_signature()` - provider-specific HMAC validation
- Added `transform_inbound()` and `transform_outbound()` - data transformation

### App Setup Modernization
- Replaced deprecated `@app.on_event("startup")` with lifespan context manager
- Added `configure_jobs()` call in startup
- Added `service.start()` and `service.stop()` lifecycle methods

### Rate Limiting for State Discovery (NEW)
- Added `STATE_REFRESH_MIN_INTERVAL_SECONDS` (60s between discoveries)
- Added `STATE_REFRESH_MAX_PER_HOUR` (10 max, circuit breaker)
- Added `STATE_REFRESH_BACKOFF_ON_ERROR` (exponential backoff on failures)
- Prevents retry storms when sync failures trigger repeated discoveries

### InMemoryBackend Persistence Strategy (CLARIFIED)
- Queue operations stay in-memory (fast, simple)
- History persistence is configurable via `persist_history` parameter
- Default: `True` for dev (debugging), `False` for unit tests (speed)

### Event Type Count Standardization
- Corrected inconsistent counts (was "12 types", "16 types" in various places)
- Standardized to **19 event types** throughout document

### MockAdapter Enhancement
- Expanded to implement full `IntegrationAdapter` protocol
- Added `extract_webhook_id()`, `validate_signature()`, `transform_inbound/outbound()`
- Added `get()` and `list()` for reconciliation testing
- Added `webhooks_processed` tracking and `_webhook_counter`

### Context Variable Pattern Reference
- Added reference to existing `atoms/patterns/context.py` precedent
- `SyncContext` follows same `contextvars.ContextVar` pattern as `get_current_user_id()`

### Testing Additions
- Added rate limiting tests to P1 priority:
  - `test_state_discovery_rate_limit_min_interval`
  - `test_state_discovery_rate_limit_max_per_hour`

### Effort Estimate Adjustment
- Added footnote: conservative estimate 26-37 hours (vs 23-32)
- Noted Phases 2, 5, 6 may trend toward upper bounds

---

## Appendix E: Review Corrections (2025-01-11 #2)

Based on codebase review comparing against existing patterns and structures:

### E.1 Naming: IntegrationMixin → IntegrationMixin

**Issue:** Pattern Stack uses `*Pattern` for domain base classes that inherit from `BasePattern` (CatalogPattern, ActorPattern, EventPattern). These define entity archetypes.

Mixins use `*Mixin` for capability additions:
- `ExtensibleFieldsMixin` - custom fields capability
- `ReferenceNumberMixin` - human-readable IDs
- `UUIDMixin`, `TimestampMixin`, `SoftDeleteMixin` - data layer capabilities

`IntegrationMixin` is a capability mixin (extends ExtensibleFieldsMixin), not a domain archetype.

**Fix:** Use `IntegrationMixin` naming throughout:
- File: `atoms/integrations/mixins.py` (lives with integration infrastructure)
- Usage: `class Contact(ActorPattern, IntegrationMixin):`

### E.2 sync_status Field Default

**Issue:** Original example used `default=dict` which passes the class, not an instance.

**Clarification:** The Field class already handles this correctly (lines 227-236 of `atoms/patterns/fields.py`):
```python
# Field auto-wraps mutable defaults in lambda
if isinstance(default, (list, dict, set)):
    self.default = lambda: default.copy()
```

**Correct usage:**
```python
sync_status = Field(
    dict,
    default={},  # Field auto-wraps this
    server_default=text("'{}'::jsonb"),
    description="Sync status per provider: {provider: {synced_at, version, status}}"
)
```

### E.3 EventCategory Location Confirmed

**Verified:** EventCategory is at `pattern_stack/atoms/shared/events/types.py:14`

The plan correctly identifies this location. No change needed.

### E.4 IntegrationDefaults + Settings Pattern

**Issue:** The plan introduces `IntegrationDefaults` but doesn't show how to override via environment.

**Solution:** Two-tier pattern (matches existing subsystems):

```python
# atoms/integrations/constants.py
@dataclass(frozen=True)
class IntegrationDefaults:
    """Framework defaults - frozen, never change."""
    STATE_CACHE_TTL_HOURS: int = 24
    WEBHOOK_RETENTION_DAYS: int = 7
    # ... etc

DEFAULTS = IntegrationDefaults()


# atoms/integrations/config.py
from pydantic import Field
from pydantic_settings import BaseSettings

class IntegrationSettings(BaseSettings):
    """User-overridable settings via environment."""

    # Override defaults via env vars
    INTEGRATION_STATE_CACHE_TTL_HOURS: int = Field(
        default=DEFAULTS.STATE_CACHE_TTL_HOURS
    )
    INTEGRATION_WEBHOOK_RETENTION_DAYS: int = Field(
        default=DEFAULTS.WEBHOOK_RETENTION_DAYS
    )

    class Config:
        env_prefix = ""  # Use exact env var names


# Usage in service:
from pattern_stack.atoms.config import get_settings

settings = get_settings()
ttl = settings.INTEGRATION_STATE_CACHE_TTL_HOURS  # From env or default
```

### E.5 Lifespan Example Fix

**Issue:** Lines 2241 and 2287 both create `app = FastAPI()`, resulting in two app instances.

**Fixed example:**

```python
# your_app/main.py

from contextlib import asynccontextmanager
from fastapi import FastAPI

from pattern_stack.atoms.integrations import (
    configure_integrations,
    generate_webhook_router,
    generate_sync_router,
    IntegrationService,
)
from pattern_stack.atoms.jobs import configure_jobs, JobConfig
from pattern_stack.atoms.shared.events import get_event_system
from your_app.config.integrations import get_integration_config


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - setup and teardown."""
    # === Startup ===

    # 1. Configure jobs subsystem
    configure_jobs(JobConfig(backend="database"))

    # 2. Configure integrations
    config = get_integration_config()
    configure_integrations(config)

    # 3. Create and start integration service
    from pattern_stack.atoms.integrations import get_integration_registry
    from pattern_stack.atoms.fields.sync import ExternalSyncService

    service = IntegrationService(
        registry=get_integration_registry(),
        event_system=get_event_system(),
        sync_service=ExternalSyncService(),
    )
    await service.start()
    app.state.integration_service = service

    yield  # Application runs

    # === Shutdown ===
    await service.stop()


# Single app instance with lifespan
app = FastAPI(lifespan=lifespan)

# Add routes
app.include_router(
    generate_webhook_router(get_integration_registry()),
    prefix="/webhooks",
    tags=["Webhooks"],
)
app.include_router(
    generate_sync_router(get_integration_registry()),
    prefix="/sync",
    tags=["Sync"],
)
```

### E.6 Registry Singleton Pattern

**Issue:** Registry created ad-hoc, not following subsystem singleton pattern.

**Fix:** Add module-level singleton like cache/events subsystems:

```python
# atoms/integrations/__init__.py

from pattern_stack.atoms.integrations.registry import IntegrationRegistry
from pattern_stack.atoms.integrations.config import IntegrationConfig

_registry: IntegrationRegistry | None = None

def configure_integrations(config: IntegrationConfig) -> None:
    """Configure integration subsystem - call at app startup.

    Follows same pattern as configure_jobs() and configure_cache().
    """
    global _registry
    _registry = IntegrationRegistry()

    # Apply config (register providers from config)
    for provider_config in config.providers:
        _registry.register(**provider_config.to_register_kwargs())

def get_integration_registry() -> IntegrationRegistry:
    """Get configured registry instance.

    Raises:
        RuntimeError: If configure_integrations() not called
    """
    if _registry is None:
        raise RuntimeError(
            "Integrations not configured. Call configure_integrations() first."
        )
    return _registry

def reset_integrations() -> None:
    """Reset for testing - allows fresh configuration."""
    global _registry
    _registry = None
```

### E.7 JobRecord Naming Clarification

**Issue:** Having both `id` (UUID PK) and `job_id` (string from queue) is confusing.

**Resolution:** Keep both, but clarify purpose:

| Column | Type | Purpose |
|--------|------|---------|
| `id` | UUID | Database primary key (for FK references, DB operations) |
| `job_id` | String | Queue's job identifier (for lookup from queue, correlation) |

**Rename for clarity:**
```python
# More descriptive names
id = Column(UUID, ...)           # Keep: standard PK
queue_job_id = Column(String, ...)  # Rename from job_id
```

This matches the pattern of having a DB identity separate from external identifiers (like `external_fields[provider]["_id"]` for external system IDs).

### E.8 State Caching Strategy Clarification

**Issue:** Plan mentions cache TTL but ProviderState is a DB model. What's being cached?

**Clarification:** Two layers of caching:

```
┌─────────────────────────────────────────────────────────────┐
│                    State Resolution Flow                      │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│   1. In-Memory Cache (StateMappingService)                   │
│      ├─ Key: (provider, entity_type, remote_state_id)        │
│      ├─ Value: local_state string                            │
│      ├─ TTL: 5 minutes (short, for hot path)                 │
│      └─ Purpose: Avoid DB query on every webhook             │
│                                                               │
│   2. Database (ProviderState + StateMapping tables)          │
│      ├─ last_seen_at: When state was last confirmed          │
│      ├─ TTL check: STATE_CACHE_TTL_HOURS (24h default)       │
│      └─ Purpose: Persistent state tracking, history          │
│                                                               │
│   3. Provider API (discover_states())                        │
│      └─ Called when: TTL expired, unknown state, startup     │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

**Flow:**
1. Webhook arrives with `remote_state_id`
2. Check in-memory cache → hit = instant response
3. Cache miss → query StateMapping table
4. DB miss → check ProviderState.last_seen_at
5. If stale (> TTL) or unknown → queue `integration.discover_states` job
6. Use fallback state, emit `sync.states.unmapped` event

**Implementation:**
```python
class StateMappingService:
    def __init__(self, db: AsyncSession, cache: CacheBase | None = None):
        self._db = db
        self._cache = cache or get_cache()  # Uses cache subsystem
        self._memory_cache_ttl = 300  # 5 minutes

    async def resolve_inbound(
        self,
        provider: str,
        entity_type: str,
        remote_state_id: str,
    ) -> str | None:
        # 1. Check in-memory cache
        cache_key = f"state_map:{provider}:{entity_type}:{remote_state_id}"
        cached = await self._cache.get(cache_key)
        if cached:
            return cached

        # 2. Query database
        mapping = await self._query_mapping(provider, entity_type, remote_state_id)
        if mapping:
            await self._cache.set(cache_key, mapping.local_state, ttl=self._memory_cache_ttl)
            return mapping.local_state

        # 3. Unknown state - trigger discovery (rate-limited)
        await self._maybe_trigger_discovery(provider, entity_type)
        return None
```

---

## Summary of Changes

| # | Issue | Resolution |
|---|-------|------------|
| E.1 | Naming convention | Use `IntegrationMixin` (not `IntegrationPattern`) |
| E.2 | Mutable default | Field already handles; use `default={}` |
| E.3 | EventCategory location | Confirmed correct |
| E.4 | Defaults vs Settings | Two-tier: frozen defaults + env overrides |
| E.5 | Two FastAPI apps | Fixed lifespan example |
| E.6 | Registry DI | Added singleton pattern |
| E.7 | JobRecord naming | Rename `job_id` → `queue_job_id` |
| E.8 | State caching | Clarified 2-layer cache strategy |

---

## Appendix F: Capabilities-Based Architecture (2025-01-11 #3)

Integration should follow the **Capability protocol** pattern established by `HistoryCapability`. This provides a cleaner, more consistent API.

### F.1 IntegrationCapability Design

```python
# atoms/capabilities/integration.py

from dataclasses import dataclass, field
from typing import Any

from fastapi import APIRouter


@dataclass
class IntegrationCapability:
    """Capability for external system integration (Linear, Jira, etc.).

    Implements the Capability protocol. Declared in Pattern inner class:

        class Task(ActorPattern):
            class Pattern:
                integration = IntegrationCapability(
                    providers=["linear", "jira"],
                    sync_mode=SyncMode.BIDIRECTIONAL,
                    state_field="status",
                    expose_api=True,
                )

    Provides:
    - Sync status tracking (sync_status JSONB field)
    - External ID management
    - Auto-queueing of outbound sync on changes
    - Webhook processing for inbound sync
    - Optional /sync endpoints

    Attributes:
        providers: List of provider names to sync with
        sync_mode: BIDIRECTIONAL, INBOUND_ONLY, or OUTBOUND_ONLY
        state_field: Which field contains state/status for mapping
        sync_on_create: Sync when entity is created
        sync_on_update: Sync when entity is updated
        sync_on_delete: Sync when entity is deleted (soft or hard)
        expose_api: Whether to expose /sync endpoints
    """

    providers: list[str] = field(default_factory=list)
    sync_mode: str = "bidirectional"
    state_field: str = "status"
    sync_on_create: bool = True
    sync_on_update: bool = True
    sync_on_delete: bool = False
    expose_api: bool = True

    def configure(self, model: type) -> dict[str, Any]:
        """Return configuration for BasePattern.

        Tells BasePattern this model needs:
        - sync_status JSONB field
        - external_fields JSONB field (via ExtensibleFieldsMixin)
        - CHANGE event subscription for outbound sync
        """
        return {
            "integration_enabled": True,
            "integration_providers": list(self.providers),
            "integration_sync_mode": self.sync_mode,
            "integration_state_field": self.state_field,
            "integration_sync_on_create": self.sync_on_create,
            "integration_sync_on_update": self.sync_on_update,
            "integration_sync_on_delete": self.sync_on_delete,
        }

    def get_router(
        self,
        model: type,
        db_dependency: Any = None,
    ) -> APIRouter | None:
        """Get FastAPI router for sync endpoints.

        Creates router with:
        - GET /{id}/sync-status - Get sync status for entity
        - POST /{id}/sync - Manual sync trigger
        - POST /{id}/reconcile - Reconcile with provider

        Args:
            model: The model class this capability is attached to
            db_dependency: Database session dependency

        Returns:
            Configured FastAPI router, or None if expose_api is False
        """
        if not self.expose_api:
            return None

        from pattern_stack.atoms.capabilities.routers.integration import (
            create_sync_router,
        )

        return create_sync_router(
            entity_type=model.__name__,
            capability=self,
            db_dependency=db_dependency,
        )

    def __repr__(self) -> str:
        providers = ",".join(self.providers) if self.providers else "none"
        api = "api" if self.expose_api else "no-api"
        return f"IntegrationCapability(providers=[{providers}], {self.sync_mode}, {api})"
```

### F.2 Usage Example

```python
# user_app/models/task.py

from pattern_stack.atoms.patterns import ActorPattern
from pattern_stack.atoms.capabilities import IntegrationCapability
from pattern_stack.atoms.integrations import SyncMode


class Task(ActorPattern):
    """Task with Linear/Jira integration."""

    __tablename__ = "tasks"

    title = Field(str, required=True)
    status = Field(str, default="draft", choices=["draft", "active", "done"])
    priority = Field(int, default=3)

    class Pattern:
        entity = "task"

        # Declare integration capability
        integration = IntegrationCapability(
            providers=["linear", "jira"],
            sync_mode=SyncMode.BIDIRECTIONAL,
            state_field="status",
            expose_api=True,
        )

        # Can combine with other capabilities
        history = HistoryCapability(
            track_changes=True,
            track_state=True,
        )
```

### F.3 IntegrationMixin Still Needed

The capability **declares behavior**, the mixin **provides implementation**:

```python
# atoms/integrations/mixins.py

class IntegrationMixin(ExtensibleFieldsMixin):
    """Mixin providing sync status and external ID methods.

    Adds:
    - sync_status JSONB field
    - get_external_id(), set_external_id(), has_integration()
    - mark_synced(), mark_sync_failed(), needs_sync()
    - get_sync_state(), is_synced, has_sync_errors
    """

    __abstract__ = True

    sync_status = Field(
        dict,
        default={},
        server_default=text("'{}'::jsonb"),
        description="Sync status per provider"
    )

    # ... methods as previously defined ...
```

### F.4 Relationship

```
┌─────────────────────────────────────────────────────────────┐
│                      User Model                             │
│                                                             │
│   class Task(ActorPattern, IntegrationMixin):               │
│       class Pattern:                                        │
│           integration = IntegrationCapability(...)          │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   IntegrationMixin              IntegrationCapability       │
│   ├─ sync_status field          ├─ configure() → config    │
│   ├─ get_external_id()          ├─ get_router() → routes   │
│   ├─ mark_synced()              └─ Discovered by BasePattern│
│   └─ Implementation                                         │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   BasePattern discovers IntegrationCapability via:          │
│   - Scans Pattern class for Capability protocol objects     │
│   - Calls capability.configure(model) for config            │
│   - Calls capability.get_router(model) for routes           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### F.5 Benefits of Capability Approach

| Aspect | Before (Mixin-only) | After (Capability + Mixin) |
|--------|---------------------|---------------------------|
| **Declaration** | Model inheritance only | Declarative in Pattern class |
| **Discovery** | Manual registry | Auto-discovered by BasePattern |
| **Configuration** | Scattered | Centralized in capability |
| **API Routes** | Manual setup | Auto-generated from capability |
| **Composition** | Fixed | Combine with other capabilities |
| **Testing** | Mock model | Mock capability instance |

### F.6 Updated File Structure

```
pattern_stack/atoms/
├── capabilities/
│   ├── __init__.py              # Export IntegrationCapability
│   ├── protocol.py              # Existing Capability protocol
│   ├── history.py               # Existing HistoryCapability
│   ├── integration.py           # NEW: IntegrationCapability
│   └── routers/
│       ├── __init__.py
│       ├── history.py           # Existing
│       └── integration.py       # NEW: sync routes
│
├── patterns/
│   ├── integrations.py          # NEW: IntegrationMixin (implementation)
│   └── ...
│
├── integrations/                # Subsystem (unchanged)
│   ├── __init__.py
│   ├── registry.py
│   ├── service.py
│   └── ...
```

### F.7 create_app() Factory Integration

The `create_app()` factory auto-discovers and wires integration capabilities, following the same pattern as `auto_register_field_routers`.

#### Factory Signature Addition

```python
# atoms/app/factory.py

def create_app(
    settings: Settings | None = None,
    *,
    # Existing...
    auto_register_field_routers: bool = True,
    field_router_prefix: str = "/api/v1",
    field_router_db_dependency: DbDependency | None = None,

    # NEW: Integration support
    enable_integrations: bool = False,
    integration_config: IntegrationConfig | None = None,
    webhook_prefix: str = "/webhooks",
    sync_router_prefix: str = "/api/v1",
) -> FastAPI:
    """Create and configure FastAPI application.

    Args:
        ...existing args...

        enable_integrations: Enable the integration subsystem. When True:
            - Configures jobs subsystem
            - Configures integration registry from integration_config
            - Auto-discovers models with IntegrationCapability
            - Registers webhook routes for each provider
            - Registers sync routes for each integrated entity
            - Starts IntegrationService in lifespan

        integration_config: Configuration for integration providers.
            Required when enable_integrations=True.

        webhook_prefix: URL prefix for webhook endpoints (default: "/webhooks").
            Creates routes like POST /webhooks/linear, POST /webhooks/jira

        sync_router_prefix: URL prefix for entity sync routes (default: "/api/v1").
            Creates routes like GET /api/v1/tasks/{id}/sync-status
    """
```

#### Factory Implementation

```python
# Inside create_app()

if enable_integrations:
    if integration_config is None:
        raise ValueError(
            "integration_config required when enable_integrations=True"
        )

    # 1. Configure jobs subsystem (prerequisite)
    from pattern_stack.atoms.jobs import configure_jobs, JobConfig
    configure_jobs(JobConfig(
        backend=settings.JOB_QUEUE_BACKEND,  # "memory" or "database"
    ))

    # 2. Configure integration registry
    from pattern_stack.atoms.integrations import configure_integrations
    configure_integrations(integration_config)

    # 3. Discover models with IntegrationCapability
    from pattern_stack.atoms.app.discovery import discover_integration_models
    integration_models = discover_integration_models(base_class)

    # 4. Register webhook routes (one per provider)
    from pattern_stack.atoms.integrations import (
        get_integration_registry,
        generate_webhook_router,
    )
    registry = get_integration_registry()
    webhook_router = generate_webhook_router(registry)
    app.include_router(webhook_router, prefix=webhook_prefix, tags=["Webhooks"])

    # 5. Register sync routes for each integrated entity
    for model in integration_models:
        capability = model.Pattern.integration
        router = capability.get_router(
            model=model,
            db_dependency=field_router_db_dependency,
        )
        if router:
            entity_name = model.__tablename__
            app.include_router(
                router,
                prefix=f"{sync_router_prefix}/{entity_name}",
                tags=[f"{model.__name__} Sync"],
            )

    # 6. Add integration service to lifespan
    # (handled in atoms/app/lifecycle.py)
```

#### Discovery Function

```python
# atoms/app/discovery.py

def discover_integration_models(
    base_class: type[DeclarativeBase] | None = None,
) -> list[type[BasePattern]]:
    """Discover models with IntegrationCapability.

    Scans all BasePattern subclasses for Pattern.integration attribute
    that implements the Capability protocol.

    Returns:
        List of model classes with IntegrationCapability
    """
    from pattern_stack.atoms.capabilities.protocol import Capability
    from pattern_stack.atoms.patterns.base import BasePattern

    if base_class is None:
        from pattern_stack.atoms.data.database import Base
        base_class = Base

    integration_models = []

    for mapper in base_class.registry.mappers:
        model_class = mapper.class_

        # Must be a BasePattern subclass
        if not issubclass(model_class, BasePattern):
            continue

        # Must have Pattern inner class with integration attribute
        pattern_cls = getattr(model_class, "Pattern", None)
        if pattern_cls is None:
            continue

        integration = getattr(pattern_cls, "integration", None)
        if integration is None:
            continue

        # Must implement Capability protocol
        if isinstance(integration, Capability):
            integration_models.append(model_class)

    return integration_models
```

#### Lifespan Integration

```python
# atoms/app/lifecycle.py

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan with integration support."""

    # === Startup ===

    # ... existing startup code ...

    # Start integration service if enabled
    if hasattr(app.state, "integration_config"):
        from pattern_stack.atoms.integrations import (
            get_integration_registry,
            IntegrationService,
        )
        from pattern_stack.atoms.shared.events import get_event_system
        from pattern_stack.atoms.fields.sync import ExternalSyncService

        service = IntegrationService(
            registry=get_integration_registry(),
            event_system=get_event_system(),
            sync_service=ExternalSyncService(),
        )
        await service.start()
        app.state.integration_service = service

    yield  # Application runs

    # === Shutdown ===

    # Stop integration service if running
    if hasattr(app.state, "integration_service"):
        await app.state.integration_service.stop()

    # ... existing shutdown code ...
```

#### User Application Example

```python
# user_app/main.py

from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.integrations import IntegrationConfig, ProviderConfig
from user_app.adapters import LinearAdapter, JiraAdapter

# Define integration config
integration_config = IntegrationConfig(
    providers=[
        ProviderConfig(
            name="linear",
            adapter_factory=lambda: LinearAdapter(
                api_key=settings.LINEAR_API_KEY,
                team_id=settings.LINEAR_TEAM_ID,
            ),
            webhook_secret=settings.LINEAR_WEBHOOK_SECRET,
        ),
        ProviderConfig(
            name="jira",
            adapter_factory=lambda: JiraAdapter(
                base_url=settings.JIRA_BASE_URL,
                api_token=settings.JIRA_API_TOKEN,
            ),
            webhook_secret=settings.JIRA_WEBHOOK_SECRET,
        ),
    ],
)

# Create app with integrations enabled
app = create_app(
    settings,
    enable_integrations=True,
    integration_config=integration_config,
    webhook_prefix="/webhooks",
)

# That's it! Factory auto-discovers and wires:
# - POST /webhooks/linear
# - POST /webhooks/jira
# - GET /api/v1/tasks/{id}/sync-status
# - POST /api/v1/tasks/{id}/sync
# - etc. for all models with IntegrationCapability
```

#### Generated Routes Summary

| Route | Source | Purpose |
|-------|--------|---------|
| `POST /webhooks/{provider}` | `generate_webhook_router()` | Receive webhooks from provider |
| `GET /{entity}/{id}/sync-status` | `IntegrationCapability.get_router()` | Get sync status for entity |
| `POST /{entity}/{id}/sync` | `IntegrationCapability.get_router()` | Trigger manual sync |
| `POST /{entity}/{id}/reconcile` | `IntegrationCapability.get_router()` | Reconcile with provider |

### F.8 Migration Path

Models migrate incrementally:

```python
# Step 1: Add mixin (provides fields/methods)
class Task(ActorPattern, IntegrationMixin):
    ...

# Step 2: Add capability (enables auto-discovery, routes)
class Task(ActorPattern, IntegrationMixin):
    class Pattern:
        integration = IntegrationCapability(providers=["linear"])

# Step 3: Enable in create_app (wires everything)
app = create_app(
    enable_integrations=True,
    integration_config=IntegrationConfig(providers=[...]),
)
```

---

## Final Architecture Summary

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         USER APPLICATION                                 │
│                                                                         │
│   # Model definition                                                    │
│   class Task(ActorPattern, IntegrationMixin):                           │
│       class Pattern:                                                    │
│           integration = IntegrationCapability(providers=["linear"])     │
│                                                                         │
│   # App setup                                                           │
│   app = create_app(enable_integrations=True, integration_config=...)    │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
┌─────────────────────────┐ ┌─────────────────────────┐ ┌──────────────────┐
│  IntegrationMixin       │ │  IntegrationCapability  │ │  create_app()    │
│  atoms/integrations/    │ │  atoms/capabilities/    │ │  atoms/app/      │
│  mixins.py              │ │  integration.py         │ │  factory.py      │
│                         │ │                         │ │                  │
│  • sync_status field    │ │  • configure() → config │ │  • Discovery     │
│  • get_external_id()    │ │  • get_router() → routes│ │  • Route wiring  │
│  • mark_synced()        │ │  • Provider list        │ │  • Lifespan mgmt │
│  • needs_sync()         │ │  • Sync mode            │ │                  │
└─────────────────────────┘ └─────────────────────────┘ └──────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    ▼                               ▼
┌─────────────────────────────────────┐ ┌─────────────────────────────────┐
│  atoms/integrations/                │ │  atoms/jobs/                    │
│  (Integration Infrastructure)       │ │  (Generic Job Queue)            │
│                                     │ │                                 │
│  • IntegrationRegistry              │ │  • JobQueue protocol            │
│  • IntegrationService               │ │  • InMemoryBackend              │
│  • ProviderState, StateMapping      │ │  • DatabaseBackend              │
│  • StateDiscoveryService            │ │  • Worker                       │
│  • WebhookEvent (idempotency)       │ │  • JobRecord (history)          │
│  • generate_webhook_router()        │ │                                 │
└─────────────────────────────────────┘ └─────────────────────────────────┘
```

**Key Architectural Decisions:**
1. **Mixin** adds model fields/methods (`IntegrationMixin`)
2. **Capability** declares behavior + generates routes (`IntegrationCapability`)
3. **Factory** auto-discovers and wires everything (`create_app`)
4. **Subsystems** are infrastructure atoms (`jobs/`, `integrations/`)
