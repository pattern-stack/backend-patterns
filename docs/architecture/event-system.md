# Event System Architecture

Technical architecture documentation for Pattern Stack's auto-configuring event system.

## Table of Contents

- [System Overview](#system-overview)
- [Auto-Configuration Design](#auto-configuration-design)
- [Component Architecture](#component-architecture)
- [Backend Implementations](#backend-implementations)
- [Event Flow](#event-flow)
- [Hierarchical Behavior Resolution](#hierarchical-behavior-resolution)
- [Performance Characteristics](#performance-characteristics)
- [Thread Safety](#thread-safety)

## System Overview

The Pattern Stack event system provides a unified interface for event persistence (EventStore), real-time broadcasting (EventBus), and orchestration (EventSystem) with zero-configuration auto-setup.

### Design Goals

1. **Zero Configuration**: Work out of the box with sensible defaults
2. **Environment Awareness**: Auto-select appropriate backend (database/memory)
3. **Lazy Initialization**: Defer initialization until first use
4. **Singleton Pattern**: Single instance per application lifetime
5. **Test Isolation**: Clean separation between test runs
6. **Performance**: Efficient caching and minimal overhead
7. **Flexibility**: Configurable at global, pattern, and event levels

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     Application Layer                       │
│  (FastAPI Routes, Background Tasks, Pattern Methods)       │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│                      EventSystem                             │
│  Unified Interface with Intent Methods & Hierarchical Control│
│  • notify() • audit() • broadcast() • emit()                │
└──────────────┬──────────────────────────────┬───────────────┘
               │                              │
               ▼                              ▼
┌──────────────────────────┐    ┌──────────────────────────┐
│      EventStore          │    │       EventBus           │
│   (Persistence)          │    │   (Real-time Pub/Sub)   │
│                          │    │                          │
│  Auto-configured via:    │    │  • Subscribe/Publish     │
│  get_event_store()       │    │  • Async Handlers        │
│                          │    │  • Event Notifications   │
└─────────┬────────────────┘    └──────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│              Backend Factory (Lazy Init)                     │
│  reads EVENT_BACKEND from Settings                          │
└──────────────┬──────────────────────────────────────────────┘
               │
       ┌───────┴────────┐
       ▼                ▼
┌─────────────┐  ┌─────────────┐
│  Database   │  │   Memory    │
│  Backend    │  │   Backend   │
│             │  │             │
│ PostgreSQL  │  │  In-Memory  │
│ Persistent  │  │   Ephemeral │
└─────────────┘  └─────────────┘
```

## Auto-Configuration Design

### Lazy Initialization

The event system uses lazy initialization with the singleton pattern:

```python
# Global singleton
_event_store: EventStore | None = None

def get_event_store() -> EventStore:
    """Lazy initialization with auto-configuration."""
    global _event_store

    if _event_store is None:
        # Read settings
        settings = get_settings()
        backend = getattr(settings, "EVENT_BACKEND", "database")

        # Create backend
        if backend == "database":
            _event_store = DatabaseEventStore(...)
        elif backend == "memory":
            _event_store = MemoryEventStore(...)

    return _event_store
```

**Benefits**:
- No configuration required at app startup
- Settings read at first use (runtime configuration)
- Singleton ensures single instance per app
- Testable with `reset_event_store()`

### Configuration Sources

Configuration is resolved in this order:

1. **Explicit Configuration** (highest priority)
   ```python
   EventStoreConfig.configure_for_testing()
   ```

2. **Environment Variables**
   ```bash
   EVENT_BACKEND=database
   EVENT_PUBLISH_TO_BUS=true
   ```

3. **Settings Class Defaults**
   ```python
   class Settings(BaseSettings):
       EVENT_BACKEND: str = "database"
   ```

4. **Factory Defaults** (lowest priority)
   ```python
   backend = getattr(settings, "EVENT_BACKEND", "database")
   ```

### Decision Flow

```
Application Start
    │
    ▼
First Event Operation
    │
    ▼
get_event_store() Called
    │
    ▼
Singleton Exists? ──Yes──► Return Cached Instance
    │
    No
    ▼
Read Settings (get_settings())
    │
    ▼
Read EVENT_BACKEND Setting
    │
    ├─"database"──► Create DatabaseEventStore
    │               │
    │               ├─ Read DATABASE_URL
    │               ├─ Create session_factory
    │               └─ Initialize with publish_to_bus
    │
    ├─"memory"────► Create MemoryEventStore
    │               │
    │               ├─ Read EVENT_MEMORY_MAX_EVENTS
    │               └─ Initialize with max_events
    │
    └─"redis"─────► Raise NotImplementedError
    │
    ▼
Cache Instance (_event_store = instance)
    │
    ▼
Return Instance
```

## Component Architecture

### EventSystem

**Purpose**: Unified orchestration layer with intent methods and hierarchical control

**Responsibilities**:
- Provide semantic intent methods (`notify`, `audit`, `broadcast`)
- Coordinate EventStore and EventBus
- Resolve event behavior hierarchically
- Validate event metadata
- Handle errors gracefully (fire-and-forget)

**Key Methods**:
```python
class EventSystem:
    async def notify(event: EventData) -> SystemEvent | None:
        """Store AND broadcast."""

    async def audit(event: EventData) -> SystemEvent | None:
        """Store only (audit trail)."""

    async def broadcast(event: EventData) -> None:
        """Broadcast only (ephemeral)."""

    async def emit(
        event: EventData,
        persist: bool | None = None,
        broadcast: bool | None = None,
        source: Any | None = None
    ) -> SystemEvent | None:
        """Flexible emission with hierarchical control."""
```

**Singleton Access**:
```python
def get_event_system() -> EventSystem:
    """Global singleton with lazy init."""
```

### EventStore

**Purpose**: Abstract interface for event persistence

**Responsibilities**:
- Store events with metadata
- Query events by filters
- Clean up expired events
- Health checks

**Interface**:
```python
class EventStore(ABC):
    @abstractmethod
    async def emit(self, event: EventData) -> SystemEvent:
        """Store event and return stored instance."""

    @abstractmethod
    async def query(
        self,
        event_type: str | None = None,
        entity_id: UUID | None = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[SystemEvent]:
        """Query stored events."""

    @abstractmethod
    async def cleanup(self) -> int:
        """Clean up expired events."""

    @abstractmethod
    async def health_check(self) -> dict[str, Any]:
        """Health status."""
```

### EventBus

**Purpose**: Real-time event broadcasting with pub/sub

**Responsibilities**:
- Subscribe handlers to event types
- Publish events to subscribers
- Async handler execution
- Error isolation (failing handlers don't affect others)

**Key Methods**:
```python
class EventBus:
    async def subscribe(
        self,
        event_type: str,
        handler: EventHandler
    ) -> None:
        """Subscribe handler to event type."""

    async def publish(self, event: Event) -> None:
        """Publish event to all subscribers."""

    async def unsubscribe(
        self,
        event_type: str,
        handler: EventHandler
    ) -> None:
        """Remove subscription."""
```

## Backend Implementations

### DatabaseEventStore

**Use Case**: Production persistence with PostgreSQL

**Features**:
- Persistent storage (survives restarts)
- ACID guarantees via PostgreSQL
- Queryable event history
- Concurrent access support
- Optional EventBus integration

**Implementation**:
```python
class DatabaseEventStore(EventStore):
    def __init__(
        self,
        session_factory: Callable,
        publish_to_bus: bool = True
    ):
        self.session_factory = session_factory
        self.publish_to_bus = publish_to_bus

    async def emit(self, event: EventData) -> SystemEvent:
        async with self.session_factory() as session:
            # Create SystemEvent model
            stored = SystemEvent(
                event_category=event.event_category,
                event_type=event.event_type,
                entity_type=event.entity_type,
                entity_id=event.entity_id,
                metadata=event.metadata,
                timestamp=event.timestamp or datetime.now(UTC)
            )

            session.add(stored)
            await session.flush()

            # Optionally publish to bus
            if self.publish_to_bus:
                await get_event_bus().publish(...)

            return stored
```

**Storage Schema**:
```sql
CREATE TABLE system_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_category VARCHAR(50) NOT NULL,
    event_type VARCHAR(200) NOT NULL,
    entity_type VARCHAR(100),
    entity_id UUID,
    metadata JSONB,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_events_entity ON system_events(entity_type, entity_id);
CREATE INDEX idx_events_type ON system_events(event_type);
CREATE INDEX idx_events_timestamp ON system_events(timestamp);
```

### MemoryEventStore

**Use Case**: Testing and development (fast, isolated)

**Features**:
- In-memory storage (no database required)
- LRU eviction when max_events reached
- Automatic test isolation
- Fast synchronous operations
- Optional EventBus integration

**Implementation**:
```python
class MemoryEventStore(EventStore):
    def __init__(
        self,
        max_events: int = 10000,
        publish_to_bus: bool = True
    ):
        self.events: list[SystemEvent] = []
        self.max_events = max_events
        self.publish_to_bus = publish_to_bus

    async def emit(self, event: EventData) -> SystemEvent:
        stored = SystemEvent(...)
        self.events.append(stored)

        # LRU eviction
        if len(self.events) > self.max_events:
            self.events.pop(0)  # Remove oldest

        if self.publish_to_bus:
            await get_event_bus().publish(...)

        return stored

    async def query(self, **filters) -> list[SystemEvent]:
        # Filter in-memory list
        results = self.events
        if filters.get("event_type"):
            results = [e for e in results if e.event_type == filters["event_type"]]
        # ... more filters
        return results[:filters.get("limit", 100)]
```

**Memory Management**:
- Default max: 10,000 events
- LRU eviction (oldest events removed first)
- ~1KB per event average → ~10MB memory usage at max

### RedisEventStore (Planned)

**Use Case**: Distributed systems with TTL expiration

**Planned Features**:
- Redis storage with automatic TTL
- Pub/Sub integration
- Multi-instance support
- Fast queries with Redis indexes

## Event Flow

### Emission Flow

```
Application Code
    │
    ├─ event_system.notify(event)
    │      │
    │      ├─ Validate metadata size (<64KB)
    │      │
    │      ├─ Resolve behavior (persist=True, broadcast=True)
    │      │      │
    │      │      ├─ Check explicit parameters
    │      │      ├─ Check pattern configuration
    │      │      └─ Fall back to category defaults
    │      │
    │      ├─ Persist? ──Yes──► store.emit(event)
    │      │                        │
    │      │                        ├─ Create SystemEvent
    │      │                        ├─ Save to database/memory
    │      │                        └─ Return stored instance
    │      │
    │      └─ Broadcast? ──Yes──► bus.publish(notification)
    │                                  │
    │                                  ├─ Create EventNotification
    │                                  ├─ Find subscribers
    │                                  └─ Call handlers async
    │
    └─ Return stored event (or None)
```

### Subscription Flow

```
Handler Registration
    │
    ├─ bus.subscribe("order.confirmed", handler)
    │      │
    │      └─ Add to subscribers["order.confirmed"].append(handler)
    │
Event Published
    │
    ├─ bus.publish(event)
    │      │
    │      ├─ Get subscribers for event.event_type
    │      │
    │      └─ For each handler:
    │             │
    │             ├─ asyncio.create_task(handler(event))
    │             │
    │             └─ Handle errors (log, don't propagate)
    │
    └─ Return (fire-and-forget)
```

## Hierarchical Behavior Resolution

Events resolve storage and broadcasting behavior hierarchically:

### Resolution Order

1. **Explicit Parameters** (highest priority)
   ```python
   await event_system.emit(event, persist=True, broadcast=False)
   # Always uses explicit values
   ```

2. **Pattern Configuration** (middle priority)
   ```python
   class MyPattern(BasePattern):
       class Pattern:
           event_behavior = {
               EventCategory.CHANGE: {"persist": True, "broadcast": True}
           }

   await event_system.emit(event, source=pattern_instance)
   # Uses pattern config if no explicit params
   ```

3. **Global Defaults** (lowest priority)
   ```python
   EventSystem.GLOBAL_DEFAULTS = {
       EventCategory.STATE: {"persist": True, "broadcast": True},
       EventCategory.CHANGE: {"persist": True, "broadcast": False},
       ...
   }

   await event_system.emit(event)
   # Uses category defaults
   ```

### Resolution Algorithm

```python
def _resolve_behavior(
    event_data: EventData,
    persist: bool | None,
    broadcast: bool | None,
    source: Any | None
) -> tuple[bool, bool]:
    # 1. Explicit wins
    if persist is not None and broadcast is not None:
        return persist, broadcast

    # 2. Check pattern config (with caching)
    if source is not None:
        cached = _cached_behavior(type(source), event_data.event_category)
        if cached is not None:
            persist_cfg, broadcast_cfg = cached
            return (
                persist if persist is not None else (persist_cfg or default_persist),
                broadcast if broadcast is not None else (broadcast_cfg or default_broadcast)
            )

    # 3. Global defaults
    defaults = GLOBAL_DEFAULTS.get(event_data.event_category, {...})
    return (
        persist if persist is not None else defaults["persist"],
        broadcast if broadcast is not None else defaults["broadcast"]
    )
```

### Behavior Cache

Pattern configurations are cached for performance:

```python
@lru_cache(maxsize=256)
def _cached_behavior(
    pattern_cls: type[Any],
    category: EventCategory
) -> tuple[bool | None, bool | None] | None:
    """Cache pattern behavior lookups."""
    pattern_config = getattr(pattern_cls, "Pattern", None)
    if pattern_config and hasattr(pattern_config, "event_behavior"):
        behaviors = pattern_config.event_behavior.get(category)
        if behaviors:
            return behaviors.get("persist"), behaviors.get("broadcast")
    return None
```

**Cache Benefits**:
- Avoid repeated `getattr` calls
- Fast lookup: O(1) vs O(n) attribute traversal
- Cache size: 256 entries (covers most use cases)
- Cache key: `(pattern_class, EventCategory)` tuple

## Performance Characteristics

### Latency

| Operation | Database Backend | Memory Backend |
|-----------|-----------------|----------------|
| emit() with persist | 5-20ms | <1ms |
| emit() with broadcast | 1-5ms | <1ms |
| emit() both | 5-20ms | <1ms |
| query() | 10-50ms | <1ms |
| subscribe() | <1ms | <1ms |

### Throughput

| Backend | Events/second | Limiting Factor |
|---------|--------------|-----------------|
| Database | 100-500 | Database writes |
| Memory | 10,000+ | CPU, metadata serialization |

### Memory Usage

| Component | Memory per Event | Max Events | Total |
|-----------|-----------------|------------|-------|
| MemoryEventStore | ~1KB | 10,000 | ~10MB |
| DatabaseEventStore | ~500B cached | Unlimited | ~PostgreSQL |
| EventBus subscribers | ~100B | 1,000 handlers | ~100KB |

### Optimization Strategies

1. **Lazy Initialization**: Defer backend creation until first use
2. **Singleton Pattern**: Single instance per app (no duplication)
3. **LRU Cache**: Pattern behavior cache (256 entries)
4. **Fire-and-Forget**: Event emission doesn't block
5. **Async Handlers**: EventBus handlers run concurrently
6. **Database Indexes**: Query optimization for common filters

## Thread Safety

### Singleton Thread Safety

```python
_event_store: EventStore | None = None

def get_event_store() -> EventStore:
    global _event_store

    if _event_store is None:
        # Race condition possible in multi-threaded context
        # But FastAPI uses async (single thread per worker)
        # and singleton is initialized at app startup
        _event_store = create_backend()

    return _event_store
```

**Thread Safety Notes**:
- **FastAPI Context**: Safe (single thread per worker, async event loop)
- **Multi-threaded**: Potential race on first init (use lock if needed)
- **Recommended**: Initialize at app startup to avoid race

### EventBus Thread Safety

```python
class EventBus:
    def __init__(self):
        self._subscribers: dict[str, list[EventHandler]] = defaultdict(list)
        # Not thread-safe, but FastAPI is async (single thread)
```

**Thread Safety Notes**:
- **Async-safe**: Works correctly in async context
- **Not thread-safe**: Subscribers dict needs lock for multi-threading
- **FastAPI**: Safe (single thread per worker)

### Best Practices

1. **Initialize at Startup**: Avoid lazy init race conditions
2. **Use Async**: EventSystem is async-first
3. **Single Worker Thread**: FastAPI default (safe)
4. **Test Isolation**: Use `reset_event_store()` in fixtures

## See Also

- [Quick Start Guide](../events/quickstart.md)
- [Configuration Guide](../events/configuration.md)
- [FastAPI Integration](../api/integrations/fastapi.md)
- [Troubleshooting](../events/troubleshooting.md)
