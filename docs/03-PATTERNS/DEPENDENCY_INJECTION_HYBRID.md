---
tags: [patterns, dependency-injection, hybrid-approach]
aliases: ["Hybrid DI", "Simple vs Complex DI"]
created: 2024-01-02
---

# Dependency Injection Patterns (Hybrid Approach)

> [!warning] Updated Approach
> This document supersedes the original DI patterns with our hybrid approach:
> - Simple services for basic CRUD
> - Complex services for external dependencies
> - Global events instead of injected event bus

## Decision Tree

```mermaid
graph TD
    A[New Service] --> B{What dependencies?}
    B -->|Just DB| C[Simple Service]
    B -->|DB + External APIs| D[Complex Service]
    B -->|DB + Cache| D
    B -->|Multiple Dependencies| D
    
    C --> E[Direct Instantiation]
    D --> F[Factory Pattern]
    
    E --> G[No DI Provider Needed]
    F --> H[Create DI Provider]
```

## Pattern 1: Simple Services (80% of cases)

### When to Use
- ✅ Only needs database access
- ✅ Basic CRUD operations
- ✅ Single domain logic
- ✅ Can use global events

### Implementation

```python
# features/users/service.py
from sqlalchemy.ext.asyncio import AsyncSession

class UserService:
    """Simple service - database only."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: UserCreate) -> User:
        """Create user with validation."""
        # Check email uniqueness
        existing = await self._get_by_email(data.email)
        if existing:
            raise ValueError(f"Email {data.email} already registered")
        
        user = User(**data.model_dump())
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        # Global event - no injection needed
        from app.atoms.events import publish_user_created
        await publish_user_created(
            user_id=user.id,
            email=user.email,
            organization_id=user.organization_id
        )
        
        return user
```

### Usage in API Facade

```python
# molecules/apis/user_api.py
class UserAPI:
    """API facade for simple service."""
    
    @require_permission("write:users")
    async def create(
        self,
        db: AsyncSession,
        data: UserCreate,
        current_user: User
    ) -> UserResponse:
        """Create user with permissions."""
        # Ensure same organization
        data.organization_id = current_user.organization_id
        
        # Direct instantiation - no DI
        service = UserService(db)
        user = await service.create(data)
        
        return UserResponse.model_validate(user)
```

### Usage in Endpoint

```python
# organisms/api/v1/users.py
@router.post("/", response_model=UserResponse)
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Direct API instantiation."""
    api = UserAPI()
    return await api.create(db, data, current_user)
```

## Pattern 2: Complex Services (20% of cases)

### When to Use
- ✅ Needs external API clients
- ✅ Requires caching layer
- ✅ Orchestrates multiple services
- ✅ Heavy async operations

### Implementation

```python
# features/sync/service.py
from app.atoms.integrations import DBTClient, LookerClient
from redis.asyncio import Redis

class SyncService:
    """Complex service with multiple dependencies."""
    
    def __init__(
        self,
        dbt_client: DBTClient,
        looker_client: LookerClient,
        cache: Redis | None = None
    ):
        self.dbt_client = dbt_client
        self.looker_client = looker_client
        self.cache = cache
    
    async def sync_project(
        self,
        db: AsyncSession,
        project_id: UUID
    ) -> SyncResult:
        """Sync project from external sources."""
        # Check cache
        if self.cache:
            cached = await self.cache.get(f"sync:{project_id}")
            if cached:
                return SyncResult.model_validate_json(cached)
        
        # Sync from DBT
        metrics = await self.dbt_client.fetch_metrics(project_id)
        tables = await self.dbt_client.fetch_models(project_id)
        
        # Sync from Looker
        dashboards = await self.looker_client.fetch_dashboards(project_id)
        
        # Process and store
        # ... sync logic ...
        
        # Cache result
        if self.cache:
            await self.cache.set(
                f"sync:{project_id}",
                result.model_dump_json(),
                ex=300
            )
        
        # Publish event
        from app.atoms.events import publish_sync_completed
        await publish_sync_completed(
            project_id=project_id,
            metrics_count=len(metrics),
            tables_count=len(tables),
            organization_id=project.organization_id
        )
        
        return result
```

### DI Provider

```python
# organisms/api/dependencies.py
from functools import lru_cache

@lru_cache
def get_dbt_client() -> DBTClient:
    return DBTClient(
        api_key=settings.DBT_API_KEY,
        account_id=settings.DBT_ACCOUNT_ID
    )

@lru_cache
def get_looker_client() -> LookerClient:
    return LookerClient(
        base_url=settings.LOOKER_URL,
        client_id=settings.LOOKER_CLIENT_ID,
        client_secret=settings.LOOKER_CLIENT_SECRET
    )

@lru_cache
def get_redis_client() -> Redis | None:
    if settings.REDIS_URL:
        return Redis.from_url(settings.REDIS_URL)
    return None

# Complex service factory
@lru_cache
def get_sync_service() -> SyncService:
    return SyncService(
        dbt_client=get_dbt_client(),
        looker_client=get_looker_client(),
        cache=get_redis_client()
    )
```

### Usage in API Facade

```python
# molecules/apis/sync_api.py
class SyncAPI:
    """API facade for complex service."""
    
    def __init__(self, sync_service: SyncService):
        # Complex services injected via constructor
        self.sync_service = sync_service
    
    @require_permission("execute:sync")
    async def sync_project(
        self,
        db: AsyncSession,
        project_id: UUID,
        user: User
    ) -> SyncResponse:
        """Execute project sync."""
        # Verify access
        project = await self._get_user_project(db, project_id, user)
        
        # Use injected service
        result = await self.sync_service.sync_project(db, project_id)
        
        return SyncResponse.model_validate(result)

# Factory for API with injected service
@lru_cache
def get_sync_api() -> SyncAPI:
    return SyncAPI(sync_service=get_sync_service())
```

### Usage in Endpoint

```python
# organisms/api/v1/sync.py
@router.post("/projects/{project_id}/sync")
async def sync_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    api: SyncAPI = Depends(get_sync_api),
    current_user: User = Depends(get_current_user)
):
    """Endpoint with injected API."""
    return await api.sync_project(db, project_id, current_user)
```

## Examples by Feature

### Simple Services (Direct Instantiation)

| Feature | Why Simple? | Dependencies |
|---------|-------------|--------------|
| `UserService` | Basic CRUD | DB only |
| `OrganizationService` | Basic CRUD | DB only |
| `ProjectService` | Basic CRUD | DB only |
| `TableService` | CRUD + status | DB only |
| `ConnectionService` | Credential storage | DB only |

### Complex Services (Factory Pattern)

| Feature | Why Complex? | Dependencies |
|---------|-------------|--------------|
| `SyncService` | External APIs | DBT, Looker, Cache |
| `LineageService` | Graph processing | Cache, Graph lib |
| `SearchService` | Search engine | Elasticsearch/Redis |
| `MetricBuilderService` | Multi-integration | DBT, SQL engine |
| `ReportService` | Heavy computation | Cache, S3 |

## Testing Patterns

### Testing Simple Services

```python
# tests/features/users/test_service.py
async def test_create_user(db_session):
    """Test simple service directly."""
    service = UserService(db_session)
    
    data = UserCreate(
        email="test@example.com",
        full_name="Test User"
    )
    user = await service.create(data)
    
    assert user.email == "test@example.com"
    assert user.id is not None

# Mock events
@patch("app.atoms.events.publish_user_created")
async def test_create_publishes_event(mock_publish, db_session):
    service = UserService(db_session)
    user = await service.create(data)
    
    mock_publish.assert_called_once()
```

### Testing Complex Services

```python
# tests/features/sync/test_service.py
async def test_sync_project():
    """Test complex service with mocks."""
    # Mock dependencies
    mock_dbt = AsyncMock()
    mock_dbt.fetch_metrics.return_value = [...]
    
    mock_looker = AsyncMock()
    mock_cache = AsyncMock()
    
    # Create service with mocks
    service = SyncService(
        dbt_client=mock_dbt,
        looker_client=mock_looker,
        cache=mock_cache
    )
    
    # Test behavior
    result = await service.sync_project(db, project_id)
    
    # Verify calls
    mock_dbt.fetch_metrics.assert_called_with(project_id)
    mock_cache.set.assert_called()
```

## Migration Guide

### From Full DI to Hybrid

**Before (Everything Injected):**
```python
class UserService:
    def __init__(self, db: AsyncSession, event_bus: EventBus, logger: Logger):
        self.db = db
        self.event_bus = event_bus
        self.logger = logger
```

**After (Simple Service):**
```python
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
        # Use global events and logging
```

### Key Changes

1. **Remove event bus injection** - Use global publishers
2. **Remove logger injection** - Use module-level logger
3. **Keep external dependencies** - Still inject APIs, cache
4. **Simplify factories** - Only for complex services

## Best Practices

### Do's ✅
- Start with simple service
- Add complexity only when needed
- Use global events for all services
- Test with mocks for external deps
- Keep API facades for permissions

### Don'ts ❌
- Don't over-engineer simple CRUD
- Don't inject what you don't need
- Don't create factories for simple services
- Don't mix patterns in same service

## Summary

| Aspect | Simple Services | Complex Services |
|--------|----------------|------------------|
| **Percentage** | ~80% of services | ~20% of services |
| **Dependencies** | DB only | DB + external |
| **Instantiation** | Direct | Factory |
| **Events** | Global | Global |
| **Testing** | Easy | Mock heavy |
| **Examples** | Users, Tables | Sync, Search |

The hybrid approach gives us the best of both worlds:
- **Simplicity** where possible
- **Power** where needed
- **Consistency** in patterns
- **Testability** throughout