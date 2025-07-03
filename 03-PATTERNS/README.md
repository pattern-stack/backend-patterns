---
tags: [patterns, index]
aliases: ["Pattern Index", "Development Patterns"]
created: 2024-01-02
---

# Development Patterns

> [!important] Hybrid Approach
> We use a pragmatic hybrid approach:
> - **Simple services** (80%) for basic CRUD
> - **Complex services** (20%) for external dependencies
> - **Global events** for all cross-cutting concerns

## Core Patterns (Updated)

### 1. [Feature Module Template V2](./FEATURE_MODULE_TEMPLATE_V2.md) 🆕
**Hybrid approach** template with simple vs complex service examples.

### 2. [Dependency Injection - Hybrid](./DEPENDENCY_INJECTION_HYBRID.md) 🆕
When to use simple instantiation vs factory pattern.

### 3. [Event System - Global](./EVENT_SYSTEM_GLOBAL.md) 🆕
Global event pattern with convenience publishers.

### 4. [Molecular Organization](./MOLECULAR_ORGANIZATION.md) 🆕
How to organize molecules: standalone facades vs contexts.

## Original References

### [Feature Module Template V1](./FEATURE_MODULE_TEMPLATE.md)
Original template with full DI (kept for reference).

### [Dependency Injection V1](./DEPENDENCY_INJECTION_PATTERNS.md)
Original DI patterns (superseded by hybrid approach).

### [Event System V1](./EVENT_SYSTEM_DESIGN.md)
Original event design (superseded by global pattern).

## Common Patterns

### Service Instantiation Decision

```mermaid
graph TD
    A[New Service] --> B{Dependencies?}
    B -->|DB Only| C[Simple Service]
    B -->|External APIs| D[Complex Service]
    
    C --> E[Direct: service = UserService(db)]
    D --> F[Factory: service = get_sync_service()]
```

### Filter Abstraction
```python
# Define filter with naming conventions
class MetricFilter(BaseModel):
    name_like: str | None = None      # ILIKE %value%
    tags_in: List[str] | None = None  # IN (values)
    created_at_gte: datetime | None   # >= value
    created_at_lte: datetime | None   # <= value

# Apply automatically in service
stmt = BaseFilter.apply_filters(stmt, Metric, filter)
```

### Permission Checks
```python
# Always in Molecules layer
class MetricAPI:
    @require_permission("read:metrics")
    async def get(self, db, id, user):
        # Simple service - direct instantiation
        service = MetricService(db)
        return await service.get_metric(id)
```

### Event Publishing
```python
# Global events - no injection needed
from app.atoms.events import publish_metric_created

async def create_metric(self, data):
    metric = Metric(**data.dict())
    # ... save logic ...
    
    # Just call the global publisher
    await publish_metric_created(
        metric_id=metric.id,
        name=metric.name,
        organization_id=metric.organization_id
    )
```

### Schema Organization
```python
# Input schemas - user provided data
class MetricCreate(BaseModel):
    name: str
    calculation: str

# Output schemas - API responses  
class MetricResponse(BaseModel):
    id: UUID
    name: str
    calculation: str
    created_at: datetime

# Reference schemas - minimal data
class MetricReference(BaseModel):
    id: UUID
    name: str
```

### Service Patterns

**Simple Service (Most Common):**
```python
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: UserCreate) -> User:
        # Business logic
        # Use global events
        # Return result
```

**Complex Service (When Needed):**
```python
class SyncService:
    def __init__(self, dbt: DBTClient, looker: LookerClient, cache: Redis):
        self.dbt = dbt
        self.looker = looker
        self.cache = cache
    
    async def sync_project(self, db: AsyncSession, project_id: UUID):
        # Orchestrate external services
        # Cache results
        # Publish events
```

### Error Handling
```python
# Consistent error types
class NotFoundError(Exception):
    pass

class ValidationError(Exception):
    pass

class PermissionError(Exception):
    pass

# Usage in service
if not entity:
    raise NotFoundError(f"Metric {id} not found")

# Handled in organisms layer
@router.get("/{id}")
async def get_metric(id: UUID):
    try:
        return await api.get(db, id, user)
    except NotFoundError:
        raise HTTPException(404, "Metric not found")
```

## Quick Decision Guide

| Question | Answer |
|----------|--------|
| Service only needs DB? | Simple service, direct instantiation |
| Service needs external APIs? | Complex service, use factory |
| How to handle cross-feature relationships? | Use string references - see [String Relationships](./SQLALCHEMY_STRING_RELATIONSHIPS.md) |
| How to publish events? | Import global publishers from `atoms/events` |
| Where to check permissions? | Always in Molecules API facades |
| How to organize schemas? | input/, output/, internal/, specialized/ |
| Where to validate business rules? | In service methods (not atoms) |
| Standalone facade or context? | Simple CRUD → standalone, Complex → context |
| Where do workflows live? | Inside molecular contexts (private/public) |

## Pattern Evolution

```mermaid
graph LR
    A[Original: Full DI] --> B[Lesson: Over-engineered]
    B --> C[Hybrid: Simple + Complex]
    C --> D[Result: Pragmatic & Clean]
```

Remember: **Start simple, add complexity only when needed!**