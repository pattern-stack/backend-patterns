---
tags: [patterns, events, global-pattern]
aliases: ["Global Event System", "Event Publishing"]
created: 2024-01-02
---

# Event System (Global Pattern)

> [!info] Global Event Pattern
> Based on PrismPOS's pragmatic approach, we use a global event system with convenience functions.
> This is simpler than dependency injection for cross-cutting concerns like events.
> 
> **Critical Insight**: Events aren't just for application state - they're the foundation for analytics
> that maintains domain integrity end-to-end. See [Event-Analytics Discovery Session](../ai-sessions/EVENT_ANALYTICS_DISCOVERY_SESSION.md).

## Why Global Events?

```mermaid
graph LR
    A[Service A] -->|publishes| E[Global Event Manager]
    B[Service B] -->|publishes| E
    C[Service C] -->|publishes| E
    
    E -->|notifies| X[Search Index]
    E -->|notifies| Y[Cache Invalidator]
    E -->|notifies| Z[Audit Logger]
    
    style E fill:#9F7AEA
```

**Benefits:**
- ✅ No dependency injection needed
- ✅ Easy to use from any service
- ✅ Clean service constructors
- ✅ Testable with mock publishers

## Implementation

### Event Manager Setup

```python
# atoms/events/manager.py
import logging
from typing import Optional, Dict, List, Callable, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class EventManager:
    """Central event manager for the application."""
    
    def __init__(self):
        self._handlers: Dict[str, List[Callable]] = {}
        self._async_handlers: Dict[str, List[Callable]] = {}
    
    def subscribe(self, event_type: str, handler: Callable) -> None:
        """Subscribe a handler to an event type."""
        if asyncio.iscoroutinefunction(handler):
            if event_type not in self._async_handlers:
                self._async_handlers[event_type] = []
            self._async_handlers[event_type].append(handler)
        else:
            if event_type not in self._handlers:
                self._handlers[event_type] = []
            self._handlers[event_type].append(handler)
    
    async def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """Publish an event to all subscribers."""
        event = {
            "type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }
        
        # Sync handlers
        for handler in self._handlers.get(event_type, []):
            try:
                handler(event)
            except Exception as e:
                logger.error(f"Sync handler error for {event_type}: {e}")
        
        # Async handlers  
        for handler in self._async_handlers.get(event_type, []):
            try:
                await handler(event)
            except Exception as e:
                logger.error(f"Async handler error for {event_type}: {e}")

# Global instance
_event_manager: Optional[EventManager] = None

def setup_events() -> None:
    """Initialize the global event manager."""
    global _event_manager
    _event_manager = EventManager()
    logger.info("Event manager initialized")

def get_event_manager() -> EventManager:
    """Get the global event manager."""
    if _event_manager is None:
        raise RuntimeError("Event manager not initialized. Call setup_events() first.")
    return _event_manager
```

### Convenience Publishers

```python
# atoms/events/publishers.py
from typing import Dict, Any, Optional
from uuid import UUID
from app.atoms.events.manager import get_event_manager

# === Metric Events ===

async def publish_metric_created(
    metric_id: UUID,
    name: str,
    organization_id: UUID,
    **kwargs
) -> None:
    """Publish metric created event."""
    await get_event_manager().publish("metric.created", {
        "metric_id": str(metric_id),
        "name": name,
        "organization_id": str(organization_id),
        **kwargs
    })

async def publish_metric_updated(
    metric_id: UUID,
    changes: Dict[str, Any],
    organization_id: UUID
) -> None:
    """Publish metric updated event."""
    await get_event_manager().publish("metric.updated", {
        "metric_id": str(metric_id),
        "changes": changes,
        "organization_id": str(organization_id)
    })

async def publish_metric_deleted(
    metric_id: UUID,
    organization_id: UUID
) -> None:
    """Publish metric deleted event."""
    await get_event_manager().publish("metric.deleted", {
        "metric_id": str(metric_id),
        "organization_id": str(organization_id)
    })

# === Table Events ===

async def publish_table_schema_changed(
    table_id: UUID,
    table_name: str,
    changes: Dict[str, Any],
    organization_id: UUID
) -> None:
    """Publish table schema changed event."""
    await get_event_manager().publish("table.schema_changed", {
        "table_id": str(table_id),
        "table_name": table_name,
        "changes": changes,
        "organization_id": str(organization_id)
    })

# === Sync Events ===

async def publish_sync_started(
    project_id: UUID,
    sync_type: str,
    organization_id: UUID
) -> None:
    """Publish sync started event."""
    await get_event_manager().publish("sync.started", {
        "project_id": str(project_id),
        "sync_type": sync_type,
        "organization_id": str(organization_id),
        "started_at": datetime.utcnow().isoformat()
    })

async def publish_sync_completed(
    project_id: UUID,
    sync_type: str,
    metrics_count: int,
    tables_count: int,
    duration_seconds: float,
    organization_id: UUID
) -> None:
    """Publish sync completed event."""
    await get_event_manager().publish("sync.completed", {
        "project_id": str(project_id),
        "sync_type": sync_type,
        "metrics_count": metrics_count,
        "tables_count": tables_count,
        "duration_seconds": duration_seconds,
        "organization_id": str(organization_id)
    })

async def publish_sync_failed(
    project_id: UUID,
    sync_type: str,
    error: str,
    organization_id: UUID
) -> None:
    """Publish sync failed event."""
    await get_event_manager().publish("sync.failed", {
        "project_id": str(project_id),
        "sync_type": sync_type,
        "error": error,
        "organization_id": str(organization_id)
    })

# === Lineage Events ===

async def publish_lineage_updated(
    entity_id: UUID,
    entity_type: str,
    organization_id: UUID
) -> None:
    """Publish lineage updated event."""
    await get_event_manager().publish("lineage.updated", {
        "entity_id": str(entity_id),
        "entity_type": entity_type,
        "organization_id": str(organization_id)
    })
```

## Usage in Services

### Simple Usage

```python
# features/metrics/service.py
from app.atoms.events import publish_metric_created, publish_metric_updated

class MetricService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: MetricCreate) -> Metric:
        """Create metric and publish event."""
        metric = Metric(**data.model_dump())
        self.db.add(metric)
        await self.db.commit()
        await self.db.refresh(metric)
        
        # Simple function call - no DI needed!
        await publish_metric_created(
            metric_id=metric.id,
            name=metric.name,
            organization_id=metric.organization_id,
            calculation_type=metric.calculation_type
        )
        
        return metric
    
    async def update(self, metric_id: UUID, data: MetricUpdate) -> Metric:
        """Update metric and publish event."""
        metric = await self.get_by_id(metric_id)
        if not metric:
            raise ValueError("Metric not found")
        
        changes = {}
        for field, value in data.model_dump(exclude_unset=True).items():
            if getattr(metric, field) != value:
                changes[field] = {
                    "old": getattr(metric, field),
                    "new": value
                }
                setattr(metric, field, value)
        
        if changes:
            await self.db.commit()
            await self.db.refresh(metric)
            
            # Publish update event
            await publish_metric_updated(
                metric_id=metric.id,
                changes=changes,
                organization_id=metric.organization_id
            )
        
        return metric
```

## Event Subscribers

### Search Indexing

```python
# features/search/indexer.py
from app.atoms.events.manager import get_event_manager

class SearchIndexer:
    """Handles search index updates based on events."""
    
    def __init__(self, search_service: SearchService):
        self.search_service = search_service
        self._subscribe_to_events()
    
    def _subscribe_to_events(self):
        """Subscribe to relevant events."""
        em = get_event_manager()
        em.subscribe("metric.created", self.handle_metric_created)
        em.subscribe("metric.updated", self.handle_metric_updated)
        em.subscribe("metric.deleted", self.handle_metric_deleted)
        em.subscribe("table.schema_changed", self.handle_table_changed)
    
    async def handle_metric_created(self, event: Dict[str, Any]):
        """Index new metric."""
        metric_id = UUID(event["data"]["metric_id"])
        await self.search_service.index_metric(metric_id)
    
    async def handle_metric_updated(self, event: Dict[str, Any]):
        """Reindex updated metric."""
        metric_id = UUID(event["data"]["metric_id"])
        await self.search_service.reindex_metric(metric_id)
    
    async def handle_metric_deleted(self, event: Dict[str, Any]):
        """Remove metric from index."""
        metric_id = UUID(event["data"]["metric_id"])
        await self.search_service.remove_from_index("metric", metric_id)
```

### Cache Invalidation

```python
# features/lineage/cache_manager.py
from app.atoms.events.manager import get_event_manager

class LineageCacheManager:
    """Manages lineage cache based on events."""
    
    def __init__(self, cache: Redis):
        self.cache = cache
        self._subscribe_to_events()
    
    def _subscribe_to_events(self):
        """Subscribe to events that affect lineage."""
        em = get_event_manager()
        em.subscribe("metric.updated", self.invalidate_metric_lineage)
        em.subscribe("table.schema_changed", self.invalidate_table_lineage)
        em.subscribe("sync.completed", self.invalidate_project_lineage)
    
    async def invalidate_metric_lineage(self, event: Dict[str, Any]):
        """Invalidate lineage cache for metric."""
        metric_id = event["data"]["metric_id"]
        await self.cache.delete(f"lineage:metric:{metric_id}")
        await self.cache.delete(f"lineage:metric:{metric_id}:*")
    
    async def invalidate_table_lineage(self, event: Dict[str, Any]):
        """Invalidate lineage cache for table."""
        table_id = event["data"]["table_id"]
        await self.cache.delete(f"lineage:table:{table_id}")
        await self.cache.delete(f"lineage:table:{table_id}:*")
```

## Application Setup

```python
# main.py
from fastapi import FastAPI
from app.atoms.events import setup_events
from app.features.search.indexer import SearchIndexer
from app.features.lineage.cache_manager import LineageCacheManager

def create_app() -> FastAPI:
    app = FastAPI()
    
    # Initialize event system
    setup_events()
    
    # Initialize event subscribers
    @app.on_event("startup")
    async def startup_event():
        # Create subscribers (they auto-register)
        search_indexer = SearchIndexer(search_service)
        cache_manager = LineageCacheManager(redis_client)
        
        # Optional: Store references if needed
        app.state.search_indexer = search_indexer
        app.state.cache_manager = cache_manager
    
    return app
```

## Testing

### Mock Event Publishing

```python
# tests/test_metrics.py
from unittest.mock import patch, AsyncMock

@patch("app.atoms.events.publish_metric_created")
async def test_create_metric_publishes_event(mock_publish, db_session):
    """Test that creating a metric publishes an event."""
    service = MetricService(db_session)
    
    data = MetricCreate(name="Revenue", calculation_type="sum")
    metric = await service.create(data)
    
    # Verify event was published
    mock_publish.assert_called_once_with(
        metric_id=metric.id,
        name="Revenue",
        organization_id=metric.organization_id,
        calculation_type="sum"
    )
```

### Test Event Handlers

```python
# tests/test_search_indexer.py
async def test_metric_created_indexes_metric(db_session):
    """Test that metric created event triggers indexing."""
    mock_search_service = AsyncMock()
    indexer = SearchIndexer(mock_search_service)
    
    # Simulate event
    await indexer.handle_metric_created({
        "type": "metric.created",
        "data": {
            "metric_id": str(metric_id),
            "name": "Revenue"
        }
    })
    
    # Verify indexing was called
    mock_search_service.index_metric.assert_called_once_with(metric_id)
```

## Best Practices

1. **Event Names**: Use dot notation: `entity.action` (e.g., `metric.created`)
2. **Event Data**: Always include entity ID and organization ID
3. **Async Handlers**: Prefer async handlers for I/O operations
4. **Error Handling**: Event system catches errors to prevent cascade failures
5. **Testing**: Mock publishers in unit tests, test handlers separately

## Common Event Types

```
# Entity lifecycle
{entity}.created
{entity}.updated  
{entity}.deleted

# Status changes
{entity}.status_changed
{entity}.activated
{entity}.deactivated

# Sync operations
sync.started
sync.completed
sync.failed

# Validation
{entity}.validation_passed
{entity}.validation_failed

# Lineage
lineage.updated
lineage.cycle_detected
```

## When NOT to Use Events

❌ **Don't use for:**
- Direct return values
- Synchronous operations that need immediate response
- Simple CRUD within same feature
- Request/response patterns

✅ **Do use for:**
- Cross-feature notifications
- Cache invalidation
- Search indexing
- Audit logging
- Async workflows
- WebSocket broadcasts