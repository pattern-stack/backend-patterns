# Infrastructure Subsystems

All subsystems follow the same pattern: **Protocol → Backend → Factory (singleton)**
API: `configure_X(config)` at startup, `get_X()` to use, `reset_X()` for testing.

---

## Jobs Subsystem

**File**: `pattern_stack/atoms/jobs/`
**Purpose**: Async job queue — replaces Celery entirely.

### Protocol (`JobQueue`)
```python
class JobQueue(Protocol):
    async def enqueue(self, job_type: str, payload: dict, priority: int = 0) -> JobRecord
    async def dequeue(self) -> JobRecord | None
    async def complete(self, job_id: UUID, result: dict) -> None
    async def fail(self, job_id: UUID, error: str) -> None
    def register_handler(self, job_type: str, handler: Callable) -> None
    def get_handler(self, job_type: str) -> Callable | None
    async def get_job(self, job_id: UUID) -> JobRecord | None
```

### JobRecord Model
6-state lifecycle: `pending → running → completed | failed | retrying | dead`
Fields: `id`, `job_type`, `payload` (JSON), `status`, `priority`, `attempts`, `max_retries`, `result` (JSON), `error`, `created_at`, `started_at`, `completed_at`.

### Backends
- **InMemoryBackend**: `asyncio.PriorityQueue`, dict lookup. Dev/test only.
- **DatabaseBackend**: PostgreSQL with `SELECT FOR UPDATE SKIP LOCKED`. Production multi-worker safe.

### Worker
```python
from pattern_stack.atoms.jobs import get_job_queue, configure_jobs, Worker, JobConfig

# Configure at startup
configure_jobs(
    JobConfig(backend="database", max_concurrent=3),
    session_factory=get_async_session,
)

# Register handlers
queue = get_job_queue()
queue.register_handler("develop.run", handle_develop_job)
queue.register_handler("integration.sync", handle_sync_job)

# Start worker (in-process or separate process)
worker = Worker(queue, max_concurrent=3)
await worker.start()  # Non-blocking, processes jobs
```

### Handler Pattern
```python
async def handle_develop_job(job: JobRecord) -> None:
    """Handlers are async, receive JobRecord, raise on failure."""
    payload = job.payload
    async with get_async_session() as db:
        workflow = DevelopWorkflow(db, runner_pool)
        app_job = await job_service.get(db, UUID(payload["job_id"]))
        await workflow.run(app_job)
        await db.commit()
```

---

## Cache Subsystem

**File**: `pattern_stack/atoms/cache/`

### Protocol (`CacheBase`)
```python
async def get(self, key: str, namespace: str = "default") -> Any | None
async def set(self, key: str, value: Any, ttl: int | None = None, namespace: str = "default") -> None
async def delete(self, key: str, namespace: str = "default") -> None
async def clear(self, namespace: str | None = None) -> None
async def health_check(self) -> bool
```

### Backends
- **MemoryCache**: LRU with TTL, max_size=10000. Single-process only.
- **RedisCache**: Async Redis, JSON serialization, batch scanning. Production.
- **FileCache**: Disk JSON, atomic writes, corrupt file recovery. Persistence without Redis.

### Configuration
```
CACHE_BACKEND=memory|redis|file
CACHE_TTL_DEFAULT=300
CACHE_MAX_SIZE=10000
CACHE_FILE_DIR=~/.pattern-stack/cache
REDIS_URL=redis://localhost:6379
```

### Decorator
```python
from pattern_stack.atoms.cache import get_cache

@cached(ttl=60, namespace="users")
async def get_user_profile(user_id: UUID) -> dict:
    ...

# Or manual
cache = get_cache()
await cache.set("key", value, ttl=300)
result = await cache.get("key")
```

---

## Storage Subsystem

**File**: `pattern_stack/atoms/storage/`

### Protocol (`StorageBase`)
```python
async def upload(self, file_data: bytes, object_key: str, category: str, metadata: dict | None = None, content_type: str | None = None) -> str
async def download(self, object_key: str, category: str) -> bytes
async def delete(self, object_key: str, category: str) -> bool
async def list_files(self, category: str, prefix: str | None = None, max_keys: int = 1000) -> list[dict]
async def get_presigned_url(self, object_key: str, category: str, expires_in: int = 3600) -> str
async def health_check(self) -> bool
```

### Backend
- **S3Storage**: AWS S3 or S3-compatible (MinIO). Async via `aioboto3`. Bucket routing by category.

### Configuration
```
STORAGE_BACKEND=s3
STORAGE_ENDPOINT=http://localhost:9000  # MinIO
STORAGE_ACCESS_KEY=minioadmin
STORAGE_SECRET_KEY=minioadmin
STORAGE_REGION=us-east-1
STORAGE_BUCKET_MAPPINGS={"attachments": "uploads", "exports": "data"}
```

### Exceptions
`StorageError`, `BucketNotFoundError`, `ObjectNotFoundError`, `StorageConfigurationError`, `StorageConnectionError`

---

## Events Subsystem

**File**: `pattern_stack/atoms/shared/events/`

### Three Components
1. **EventStore** — Persistent event storage (query historical events)
2. **EventBus** — Real-time pub/sub (in-process, ephemeral)
3. **EventSystem** — Unified: store + bus combined

### EventStore
```python
from pattern_stack.atoms.shared.events import get_event_store, EventData, EventCategory

store = get_event_store()

# Record event
await store.record(EventData(
    event_category=EventCategory.STATE_TRANSITION,
    event_type="job.state_transition",
    entity_type="Job",
    entity_id=job.id,
    metadata={"from_state": "pending", "to_state": "running"},
))

# Query events
events = await store.query(EventFilters(
    entity_type="Job",
    entity_id=job.id,
    event_category=EventCategory.STATE_TRANSITION,
))
```

### EventBus
```python
from pattern_stack.atoms.shared.events import get_event_bus, Event

bus = get_event_bus()

# Subscribe
async def on_job_completed(event: Event):
    print(f"Job {event.data['job_id']} completed")

bus.on("job.completed", on_job_completed)

# Publish
await bus.publish(Event(type="job.completed", data={"job_id": str(job.id)}))
```

### Event Categories
`STATE_TRANSITION`, `LIFECYCLE`, `BUSINESS`, `SYSTEM`, `AUDIT`

### Configuration
```python
EventStoreConfig(backend="database"|"memory", max_size=10000, retention_days=90)
```

---

## Integrations Subsystem

**File**: `pattern_stack/atoms/integrations/`

### Core Models
- **Connection** — Provider config (encrypted), webhook path, enabled flag, status
- **SyncRecord** — Entity-to-external-ID mapping
- **WebhookEvent** — Incoming webhook log with deduplication

### Protocols
- **TaskProtocol** — Canonical fields for task sync (title, description, status, priority)
- **DocumentProtocol** — Canonical fields for doc sync (title, content, parent_id)
- Models with matching fields auto-sync via protocol-based field matching

### Adapter Pattern
```python
from pattern_stack.atoms.integrations import IntegrationAdapter, DiscoveredState, PushResult

class LinearAdapter(IntegrationAdapter):
    async def discover(self, connection: Connection) -> list[DiscoveredState]:
        """Pull changes from Linear."""
        ...

    async def push(self, connection: Connection, entity, fields: dict) -> PushResult:
        """Push changes to Linear."""
        ...
```

### Registry
```python
from pattern_stack.atoms.integrations import configure_integrations, get_integration_registry

configure_integrations(IntegrationConfig(
    providers={"linear": ProviderConfig(adapter_class=LinearAdapter)},
))

registry = get_integration_registry()
adapter = registry.get_adapter("linear")
```

### Encryption
```python
from pattern_stack.atoms.integrations import encrypt_config, decrypt_config, generate_key

key = generate_key()
encrypted = encrypt_config({"api_key": "secret"}, key)
config = decrypt_config(encrypted, key)
```

### Webhook Router
```python
from pattern_stack.atoms.integrations import create_webhook_router

webhook_router = create_webhook_router(db_dependency=get_db)
app.include_router(webhook_router, prefix="/webhooks")
```

---

## Broadcast Subsystem

**File**: `pattern_stack/atoms/broadcast/`

### Protocol (`BroadcastBackend`)
```python
async def broadcast(self, channel: str, event_type: str, payload: dict) -> None
async def subscribe(self, channel: str, handler: Callable) -> None
async def unsubscribe(self, channel: str) -> None
```

### Backends
- **MemoryBroadcast**: In-process, dev/test
- **RedisBroadcast**: Redis pub/sub, production
- **NoopBroadcast**: Disabled, testing

### Configuration
```
BROADCAST_BACKEND=memory|redis|noop
BROADCAST_CHANNEL_PREFIX=sync
```

---

## Subsystem Initialization Pattern

```python
# In app startup / lifespan
from pattern_stack.atoms.cache import get_cache
from pattern_stack.atoms.jobs import configure_jobs, get_job_queue, Worker, JobConfig
from pattern_stack.atoms.storage import get_storage
from pattern_stack.atoms.shared.events import get_event_store

async def startup():
    # Cache auto-configures from settings
    cache = get_cache()

    # Jobs — configure with database backend
    configure_jobs(
        JobConfig(backend="database", max_concurrent=5),
        session_factory=get_async_session,
    )
    queue = get_job_queue()
    queue.register_handler("develop.run", handle_develop_job)

    # Start worker
    worker = Worker(queue, max_concurrent=5)
    await worker.start()

    # Storage auto-configures from settings
    storage = get_storage()

    # Events auto-configure from settings
    store = get_event_store()
```

---

## Testing Subsystems

All subsystems provide `reset_X()` for test isolation:
```python
from pattern_stack.atoms.cache import reset_cache
from pattern_stack.atoms.jobs import reset_jobs
from pattern_stack.atoms.storage import reset_storage
from pattern_stack.atoms.shared.events import reset_event_store

@pytest.fixture(autouse=True)
def reset_singletons():
    yield
    reset_cache()
    reset_jobs()
    reset_storage()
    reset_event_store()
```
