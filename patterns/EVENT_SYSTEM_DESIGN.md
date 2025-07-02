# Event System Design

## What are Events?

The `events.py` in the atoms layer is for **domain events** - things that happen in your system that other parts might need to react to. This is different from an audit log (though events can be used to build one).

## Event Types

### 1. Domain Events (What we're implementing)
```python
# atoms/shared/events.py
from typing import Dict, Any, List, Callable
from datetime import datetime
from uuid import UUID, uuid4
from pydantic import BaseModel

class DomainEvent(BaseModel):
    """Base class for all domain events."""
    event_id: UUID = Field(default_factory=uuid4)
    event_type: str
    occurred_at: datetime = Field(default_factory=datetime.utcnow)
    aggregate_id: UUID  # The entity this event is about
    aggregate_type: str  # "metric", "table", etc.
    data: Dict[str, Any]
    user_id: UUID | None = None
    organization_id: UUID

# Specific event types
class MetricCreatedEvent(DomainEvent):
    event_type: str = "metric.created"
    data: Dict[str, Any]  # Contains metric details

class MetricCalculationChangedEvent(DomainEvent):
    event_type: str = "metric.calculation_changed"
    data: Dict[str, Any]  # old_calculation, new_calculation

class SyncCompletedEvent(DomainEvent):
    event_type: str = "sync.completed"
    data: Dict[str, Any]  # project_id, metrics_synced, tables_synced, duration
```

### 2. Event Bus Implementation
```python
# atoms/shared/events.py
class EventBus:
    """In-memory event bus for publishing domain events."""
    
    def __init__(self):
        self._handlers: Dict[str, List[Callable]] = {}
    
    def subscribe(self, event_type: str, handler: Callable):
        """Subscribe to events of a specific type."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
    
    async def publish(self, event: DomainEvent):
        """Publish an event to all subscribers."""
        handlers = self._handlers.get(event.event_type, [])
        handlers.extend(self._handlers.get("*", []))  # Wildcard subscribers
        
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                # Log error but don't stop other handlers
                logger.error(f"Event handler error: {e}")

# Global event bus instance
event_bus = EventBus()
```

## Use Cases for Events

### 1. Search Index Updates
```python
# features/metrics/service.py
class MetricService:
    async def create(self, db: AsyncSession, data: MetricCreate) -> Metric:
        # Create metric
        metric = Metric(**data.model_dump())
        db.add(metric)
        await db.commit()
        
        # Publish event
        await event_bus.publish(MetricCreatedEvent(
            aggregate_id=metric.id,
            aggregate_type="metric",
            organization_id=metric.organization_id,
            data={"name": metric.name, "type": metric.type}
        ))
        
        return metric

# features/search/service.py
class SearchService:
    def __init__(self):
        # Subscribe to events
        event_bus.subscribe("metric.created", self.handle_metric_created)
        event_bus.subscribe("metric.updated", self.handle_metric_updated)
        event_bus.subscribe("metric.deleted", self.handle_metric_deleted)
    
    async def handle_metric_created(self, event: MetricCreatedEvent):
        """Update search index when metric is created."""
        await self.index_metric(event.aggregate_id)
```

### 2. Cache Invalidation
```python
# features/lineage/service.py
class LineageService:
    def __init__(self, cache: Redis):
        self.cache = cache
        # Subscribe to events that affect lineage
        event_bus.subscribe("table.schema_changed", self.invalidate_lineage_cache)
        event_bus.subscribe("metric.calculation_changed", self.invalidate_lineage_cache)
    
    async def invalidate_lineage_cache(self, event: DomainEvent):
        """Clear cached lineage when structure changes."""
        await self.cache.delete(f"lineage:{event.aggregate_id}")
```

### 3. Notifications
```python
# features/notifications/service.py
class NotificationService:
    def __init__(self):
        event_bus.subscribe("sync.failed", self.notify_sync_failure)
        event_bus.subscribe("metric.validation_failed", self.notify_validation_failure)
    
    async def notify_sync_failure(self, event: DomainEvent):
        """Send notification when sync fails."""
        # Send email, Slack message, etc.
```

### 4. Audit Trail (Optional)
```python
# features/audit/service.py
class AuditService:
    def __init__(self):
        # Subscribe to all events
        event_bus.subscribe("*", self.record_audit_entry)
    
    async def record_audit_entry(self, event: DomainEvent):
        """Store event as audit log entry."""
        audit_entry = AuditLog(
            event_type=event.event_type,
            entity_id=event.aggregate_id,
            entity_type=event.aggregate_type,
            user_id=event.user_id,
            organization_id=event.organization_id,
            changes=event.data,
            occurred_at=event.occurred_at
        )
        await self.save_audit_entry(audit_entry)
```

## Benefits

1. **Decoupling**: Features don't need to know about each other
2. **Extensibility**: Easy to add new reactions to events
3. **Async Processing**: Can handle events asynchronously
4. **Testing**: Easy to test by publishing test events
5. **Event Sourcing Ready**: Can evolve to full event sourcing if needed

## When to Use Events

- **DO** use events for:
  - Cross-feature notifications (search indexing, cache invalidation)
  - Async processing (sending emails, generating reports)
  - Building audit trails
  - Triggering workflows

- **DON'T** use events for:
  - Simple CRUD operations
  - Synchronous business logic
  - Request/response patterns
  - Direct feature-to-feature calls (use Molecules layer instead)

## Alternative: Simple Audit Log

If you just need audit logging without the event bus:

```python
# atoms/data/mixins.py
class AuditMixin:
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    updated_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    
    @property
    def audit_data(self) -> Dict[str, Any]:
        """Get current state for audit logging."""
        return {
            col.name: getattr(self, col.name) 
            for col in self.__table__.columns
        }
```

But the event system is more powerful for complex workflows and integrations.