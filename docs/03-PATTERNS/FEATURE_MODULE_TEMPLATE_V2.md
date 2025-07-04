---
tags: [patterns, template, features, hybrid-approach]
aliases: ["Feature Template V2", "Hybrid DI Template"]
created: 2024-01-02
---

# Feature Module Template (Hybrid Approach)

> [!info] Hybrid Dependency Injection
> This template uses our hybrid approach:
> - **Simple services** get just the database
> - **Complex services** get additional dependencies
> - **Events** use global pattern for convenience
> - **API Facades** still handle permissions

## Decision Guide: Simple vs Complex Service

```mermaid
graph TD
    A[New Service] --> B{Needs more than DB?}
    B -->|No| C[Simple Service]
    B -->|Yes| D{What does it need?}
    D -->|External APIs| E[Complex Service]
    D -->|Caching| E
    D -->|Multiple Features| E
    D -->|Just Events| F[Simple + Events]
    
    C --> G[Direct instantiation]
    E --> H[Factory with DI]
    F --> I[Global event functions]
```

## Standard Feature Structure

```
features/{feature_name}/
├── __init__.py
├── models.py         # SQLAlchemy models
├── schemas/          # Pydantic schemas
│   ├── __init__.py
│   ├── input.py      # Create, Update, Filter schemas
│   ├── internal.py   # InDB schemas
│   ├── output.py     # Response, Summary, Reference schemas
│   └── specialized.py # Feature-specific schemas
└── service.py        # Business logic + data access
```

### Critical: Model Registration for String References

```python
# app/main.py or app/__init__.py
# MUST import all models at startup for string relationships to work
def register_all_models():
    """Import all models to register them with SQLAlchemy."""
    from app.features.users import models
    from app.features.projects import models
    from app.features.organizations import models
    from app.features.metrics import models
    # ... import ALL feature models
    
    # Configure mappers after imports
    from sqlalchemy.orm import configure_mappers
    configure_mappers()

# Call during app initialization
register_all_models()
```

## Model Examples

### Models with String Relationships

```python
# features/projects/models.py
from sqlalchemy import Column, String, UUID, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.atoms.database import Base
from datetime import datetime
from uuid import uuid4

class Project(Base):
    __tablename__ = "projects"
    
    # Primary columns
    id = Column(UUID, primary_key=True, default=uuid4)
    name = Column(String, nullable=False)
    description = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Foreign keys
    owner_id = Column(UUID, ForeignKey("users.id"), nullable=False)
    organization_id = Column(UUID, ForeignKey("organizations.id"), nullable=False)
    
    # String relationships - no imports needed!
    owner = relationship("User", back_populates="owned_projects")
    organization = relationship("Organization", back_populates="projects")
    
    # Same-feature relationships can use direct imports
    metrics = relationship("Metric", back_populates="project", cascade="all, delete-orphan")
    
    # Many-to-many via string reference
    members = relationship(
        "User",
        secondary="project_members",
        back_populates="member_projects"
    )
```

```python
# features/users/models.py
class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID, primary_key=True, default=uuid4)
    email = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    
    # Relationships using strings
    owned_projects = relationship("Project", back_populates="owner")
    member_projects = relationship(
        "Project",
        secondary="project_members",
        back_populates="members"
    )
```

## Service Pattern Examples

### Simple Service (Most Common)

```python
# features/organizations/service.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from typing import List
from app.features.organizations.models import Organization
from app.features.organizations.schemas.input import OrganizationCreate

class OrganizationService:
    """Simple service - only needs database access."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: OrganizationCreate) -> Organization:
        """Create organization with validation."""
        # Check if name exists
        existing = await self._find_by_name(data.name)
        if existing:
            raise ValueError(f"Organization '{data.name}' already exists")
        
        org = Organization(**data.model_dump())
        self.db.add(org)
        await self.db.commit()
        await self.db.refresh(org)
        
        # Use global event publishing
        from app.atoms.events import publish_organization_created
        await publish_organization_created(org)
        
        return org
    
    async def get_by_id(self, org_id: UUID) -> Organization | None:
        """Get organization by ID."""
        stmt = select(Organization).where(Organization.id == org_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _find_by_name(self, name: str) -> Organization | None:
        """Check if organization name exists."""
        stmt = select(Organization).where(Organization.name == name)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
```

### Simple Service with Events

```python
# features/tables/service.py
class TableService:
    """Simple service that publishes events."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def update_status(self, table_id: UUID, status: TableStatus) -> Table:
        """Update table status and notify."""
        table = await self.get_by_id(table_id)
        if not table:
            raise ValueError("Table not found")
        
        old_status = table.status
        table.status = status
        await self.db.commit()
        
        # Global event publishing - no injection needed
        from app.atoms.events import publish_table_status_changed
        await publish_table_status_changed(
            table=table,
            old_status=old_status,
            new_status=status
        )
        
        return table
```

### Complex Service (Less Common)

```python
# features/sync/service.py
from app.atoms.integrations.dbt_client import DBTClient
from app.atoms.integrations.looker_client import LookerClient
from redis.asyncio import Redis

class SyncService:
    """Complex service needing multiple dependencies."""
    
    def __init__(
        self,
        db: AsyncSession,
        dbt_client: DBTClient,
        looker_client: LookerClient,
        cache: Redis | None = None
    ):
        self.db = db
        self.dbt_client = dbt_client
        self.looker_client = looker_client
        self.cache = cache
    
    async def sync_metrics(self, project_id: UUID) -> SyncResult:
        """Sync metrics from DBT to our database."""
        # Check cache for recent sync
        if self.cache:
            cached = await self.cache.get(f"sync:{project_id}")
            if cached:
                return SyncResult.model_validate_json(cached)
        
        # Fetch from DBT
        metrics = await self.dbt_client.get_metrics(project_id)
        
        # Store in database
        for metric_data in metrics:
            await self._upsert_metric(metric_data)
        
        # Update cache
        result = SyncResult(metrics_count=len(metrics))
        if self.cache:
            await self.cache.set(
                f"sync:{project_id}", 
                result.model_dump_json(),
                ex=300  # 5 minutes
            )
        
        return result
```

## Event System (Global Pattern)

### Event Setup

```python
# atoms/events/__init__.py
from .manager import EventManager, setup_events
from .publishers import (
    publish_metric_created,
    publish_metric_updated,
    publish_sync_completed,
    publish_table_status_changed,
    publish_organization_created
)

__all__ = [
    "EventManager",
    "setup_events",
    "publish_metric_created",
    "publish_metric_updated", 
    "publish_sync_completed",
    "publish_table_status_changed",
    "publish_organization_created"
]
```

### Event Publishers

```python
# atoms/events/publishers.py
from typing import Optional
from app.atoms.events.manager import get_event_manager
from app.features.metrics.models import Metric
from app.features.tables.models import Table, TableStatus

async def publish_metric_created(metric: Metric) -> None:
    """Publish metric created event."""
    await get_event_manager().entity_changed(
        entity_type="metric",
        entity=metric,
        action="created"
    )

async def publish_table_status_changed(
    table: Table,
    old_status: TableStatus,
    new_status: TableStatus
) -> None:
    """Publish table status change event."""
    await get_event_manager().entity_changed(
        entity_type="table",
        entity=table,
        changes={
            "status": {"old": old_status, "new": new_status}
        },
        action="status_changed"
    )
```

## API Facade Patterns

### Simple Service Usage

```python
# molecules/apis/organization_api.py
from app.features.organizations.service import OrganizationService

class OrganizationAPI:
    """API facade for simple service."""
    
    @require_permission("read:organizations")
    async def get(
        self, 
        db: AsyncSession, 
        org_id: UUID, 
        user: User
    ) -> OrganizationResponse:
        """Get organization with permission check."""
        # Direct instantiation for simple service
        service = OrganizationService(db)
        org = await service.get_by_id(org_id)
        
        if not org:
            raise NotFoundError()
            
        # Permission check
        if org.id != user.organization_id:
            raise ForbiddenError()
            
        return OrganizationResponse.model_validate(org)
    
    @require_permission("write:organizations") 
    async def create(
        self,
        db: AsyncSession,
        data: OrganizationCreate,
        user: User
    ) -> OrganizationResponse:
        """Create organization."""
        # Only admins can create organizations
        if not user.is_admin:
            raise ForbiddenError()
        
        service = OrganizationService(db)
        org = await service.create(data)
        return OrganizationResponse.model_validate(org)
```

### Complex Service Usage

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
        """Sync project data from external sources."""
        # Verify user has access to project
        project = await self._verify_project_access(db, project_id, user)
        
        # Use injected service
        result = await self.sync_service.sync_metrics(project_id)
        
        return SyncResponse(
            project_id=project_id,
            metrics_synced=result.metrics_count,
            completed_at=datetime.utcnow()
        )
```

## Endpoint Patterns

### For Simple Services

```python
# organisms/api/v1/organizations.py
@router.get("/{org_id}")
async def get_organization(
    org_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Direct API instantiation for simple services."""
    api = OrganizationAPI()
    return await api.get(db, org_id, user)

@router.post("/")
async def create_organization(
    data: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    api = OrganizationAPI()
    return await api.create(db, data, user)
```

### For Complex Services

```python
# organisms/api/v1/sync.py
from app.organisms.api.dependencies import get_sync_api

@router.post("/projects/{project_id}/sync")
async def sync_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    api: SyncAPI = Depends(get_sync_api),
    user: User = Depends(get_current_user)
):
    """Injected API for complex services."""
    return await api.sync_project(db, project_id, user)
```

## Dependency Providers

```python
# organisms/api/dependencies.py
from functools import lru_cache

# Simple services - no providers needed
# They're instantiated directly in endpoints

# Complex services - use factories
@lru_cache
def get_dbt_client() -> DBTClient:
    return DBTClient(api_key=settings.DBT_API_KEY)

@lru_cache
def get_looker_client() -> LookerClient:
    return LookerClient(
        base_url=settings.LOOKER_URL,
        client_id=settings.LOOKER_CLIENT_ID,
        client_secret=settings.LOOKER_CLIENT_SECRET
    )

@lru_cache
def get_redis() -> Redis:
    return Redis.from_url(settings.REDIS_URL)

# Complex service factory
def get_sync_service(db: AsyncSession = Depends(get_db)) -> SyncService:
    return SyncService(
        db=db,
        dbt_client=get_dbt_client(),
        looker_client=get_looker_client(),
        cache=get_redis() if settings.REDIS_URL else None
    )

# Complex API factory
@lru_cache
def get_sync_api() -> SyncAPI:
    # Note: db will be injected per-request
    return SyncAPI(sync_service=get_sync_service)
```

## Testing Patterns

### Testing Simple Services

```python
# tests/features/organizations/test_service.py
async def test_create_organization(db_session):
    """Test simple service directly."""
    service = OrganizationService(db_session)
    
    data = OrganizationCreate(name="Test Org")
    org = await service.create(data)
    
    assert org.name == "Test Org"
    assert org.id is not None
```

### Testing Complex Services

```python
# tests/features/sync/test_service.py
async def test_sync_metrics(db_session):
    """Test complex service with mocks."""
    # Mock external clients
    mock_dbt = AsyncMock()
    mock_dbt.get_metrics.return_value = [
        {"name": "revenue", "sql": "SELECT SUM(amount)..."}
    ]
    
    mock_cache = AsyncMock()
    mock_cache.get.return_value = None
    
    # Create service with mocks
    service = SyncService(
        db=db_session,
        dbt_client=mock_dbt,
        looker_client=AsyncMock(),
        cache=mock_cache
    )
    
    result = await service.sync_metrics(project_id)
    assert result.metrics_count == 1
    mock_dbt.get_metrics.assert_called_once()
```

## When to Use Each Pattern

### Use Simple Service When:
- ✅ Only needs database access
- ✅ Basic CRUD operations
- ✅ Single domain focus
- ✅ No external dependencies

### Use Complex Service When:
- ✅ Needs external API clients
- ✅ Requires caching layer
- ✅ Orchestrates multiple features
- ✅ Heavy async operations

### Examples by Feature:

**Simple Services:**
- `OrganizationService` - Just CRUD
- `UserService` - Database only
- `TableService` - Status updates
- `ProjectService` - Basic operations

**Complex Services:**
- `SyncService` - DBT + Looker APIs
- `LineageService` - Graph algorithms + cache
- `SearchService` - ElasticSearch/Redis
- `MetricBuilderService` - Multiple integrations

## Key Takeaways

1. **Start Simple** - Most services only need DB
2. **Global Events** - Easier than injection
3. **Progressive Complexity** - Add dependencies as needed
4. **API Facades Always** - For permission checks
5. **Test-Friendly** - Both patterns easy to test

Remember: **Simplicity is a feature, not a bug!**