# Feature Module Template

## Standard Feature Structure

```
features/{feature_name}/
├── __init__.py
├── models.py         # SQLAlchemy models
├── schemas/          # Pydantic schemas
│   ├── __init__.py
│   ├── input.py      # Create, Update, Filter schemas
│   ├── internal.py   # InDB schemas (database representation)
│   ├── output.py     # Response, Summary, Reference schemas
│   └── specialized.py # Feature-specific schemas
└── service.py        # Business logic + data access
```

## File Templates

### models.py
```python
from sqlalchemy import String, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.atoms.data.base import Base
from app.atoms.data.mixins import TimestampMixin, UUIDMixin

class {FeatureName}(Base, UUIDMixin, TimestampMixin):
    """Main model for {feature_name} feature."""
    __tablename__ = "{feature_name}s"
    
    # Core fields
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Foreign keys
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="{feature_name}s")
```

### schemas/input.py
```python
from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime

class {FeatureName}Create(BaseModel):
    """Schema for creating a new {feature_name}."""
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    organization_id: UUID

class {FeatureName}Update(BaseModel):
    """Schema for updating an existing {feature_name}."""
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None

class {FeatureName}Filter(BaseModel):
    """Schema for filtering {feature_name}s."""
    name: str | None = None
    organization_id: UUID | None = None
    created_after: datetime | None = None
    created_before: datetime | None = None
```

### schemas/internal.py
```python
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

class {FeatureName}InDB(BaseModel):
    """Internal schema representing {feature_name} in database."""
    id: UUID
    name: str
    description: str | None
    organization_id: UUID
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
```

### schemas/output.py
```python
from pydantic import BaseModel, computed_field
from uuid import UUID
from datetime import datetime

class {FeatureName}Reference(BaseModel):
    """Minimal {feature_name} reference for listings."""
    id: UUID
    name: str

class {FeatureName}Summary(BaseModel):
    """Summary view of {feature_name} for cards/lists."""
    id: UUID
    name: str
    description: str | None
    created_at: datetime
    
    @computed_field
    @property
    def display_name(self) -> str:
        """Formatted display name."""
        return self.name.title()

class {FeatureName}Response(BaseModel):
    """Full {feature_name} response with all details."""
    id: UUID
    name: str
    description: str | None
    organization_id: UUID
    created_at: datetime
    updated_at: datetime
    
    # Include related data as needed
    # organization: OrganizationReference
```

### schemas/specialized.py
```python
from pydantic import BaseModel
from typing import Dict, List

# Feature-specific schemas that don't fit the standard patterns

class {FeatureName}Stats(BaseModel):
    """Statistics about a {feature_name}."""
    total_count: int
    active_count: int
    usage_by_day: Dict[str, int]

class {FeatureName}BulkOperation(BaseModel):
    """Schema for bulk operations."""
    ids: List[UUID]
    operation: Literal["activate", "deactivate", "delete"]
```

### service.py
```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from uuid import UUID
from typing import List, Optional
from app.features.{feature_name}.models import {FeatureName}
from app.features.{feature_name}.schemas.input import (
    {FeatureName}Create, 
    {FeatureName}Update, 
    {FeatureName}Filter
)

class {FeatureName}Service:
    """Service layer containing all business logic and data access."""
    
    # ===== CRUD Operations =====
    
    async def create(
        self, 
        db: AsyncSession, 
        data: {FeatureName}Create
    ) -> {FeatureName}:
        """Create a new {feature_name}."""
        # Business validation
        await self._validate_create(db, data)
        
        # Create entity
        entity = {FeatureName}(**data.model_dump())
        db.add(entity)
        await db.commit()
        await db.refresh(entity)
        return entity
    
    async def get_by_id(
        self, 
        db: AsyncSession, 
        id: UUID
    ) -> {FeatureName} | None:
        """Get {feature_name} by ID."""
        stmt = select({FeatureName}).where({FeatureName}.id == id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def update(
        self, 
        db: AsyncSession, 
        id: UUID, 
        data: {FeatureName}Update
    ) -> {FeatureName} | None:
        """Update an existing {feature_name}."""
        entity = await self.get_by_id(db, id)
        if not entity:
            return None
            
        # Business validation
        await self._validate_update(db, entity, data)
        
        # Update fields
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(entity, field, value)
            
        await db.commit()
        await db.refresh(entity)
        return entity
    
    async def delete(self, db: AsyncSession, id: UUID) -> bool:
        """Delete a {feature_name}."""
        entity = await self.get_by_id(db, id)
        if not entity:
            return False
            
        # Business validation
        await self._validate_delete(db, entity)
        
        await db.delete(entity)
        await db.commit()
        return True
    
    # ===== Query Operations =====
    
    async def list(
        self, 
        db: AsyncSession, 
        filter: {FeatureName}Filter,
        limit: int = 100,
        offset: int = 0
    ) -> List[{FeatureName}]:
        """List {feature_name}s with filtering."""
        stmt = select({FeatureName})
        

        # Apply filters using base filter utility
        from app.atoms.data.filters import BaseFilter
        stmt = BaseFilter.apply_filters(stmt, {FeatureName}, filter)
            
        stmt = stmt.limit(limit).offset(offset)
        result = await db.execute(stmt)
        return list(result.scalars().all())
    
    async def count(
        self, 
        db: AsyncSession, 
        filter: {FeatureName}Filter
    ) -> int:
        """Count {feature_name}s matching filter."""
        stmt = select(func.count()).select_from({FeatureName})
        
        # Apply same filters as list()
        # ... (conditions logic)
        
        result = await db.execute(stmt)
        return result.scalar() or 0
    
    # ===== Business Logic =====
    # Note: These are business validations specific to this feature,
    # not generic validators. They belong in the service layer. 
    async def _validate_create(
        self, 
        db: AsyncSession, 
        data: {FeatureName}Create
    ) -> None:
        """Validate business rules for creation."""
        # Check uniqueness
        existing = await self._find_by_name(db, data.name, data.organization_id)
        if existing:
            raise ValueError(f"{FeatureName} with name '{data.name}' already exists")
    
    async def _validate_update(
        self, 
        db: AsyncSession, 
        entity: {FeatureName}, 
        data: {FeatureName}Update
    ) -> None:
        """Validate business rules for update."""
        if data.name and data.name != entity.name:
            # Check uniqueness of new name
            existing = await self._find_by_name(db, data.name, entity.organization_id)
            if existing and existing.id != entity.id:
                raise ValueError(f"{FeatureName} with name '{data.name}' already exists")
    
    async def _validate_delete(
        self, 
        db: AsyncSession, 
        entity: {FeatureName}
    ) -> None:
        """Validate business rules for deletion."""
        # Check for dependencies
        # Example: has_dependencies = await self._has_active_dependencies(db, entity.id)
        # if has_dependencies:
        #     raise ValueError(f"Cannot delete {feature_name} with active dependencies")
        pass
    
    # ===== Data Access Helpers =====
    
    async def _find_by_name(
        self, 
        db: AsyncSession, 
        name: str, 
        organization_id: UUID
    ) -> {FeatureName} | None:
        """Find {feature_name} by name within organization."""
        stmt = select({FeatureName}).where(
            and_(
                {FeatureName}.name == name,
                {FeatureName}.organization_id == organization_id
            )
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

# No singleton - use dependency injection
# See organisms/api/dependencies.py for service instantiation
```

## Usage in Molecules Layer 

### API Facade Example
```python
# molecules/apis/{feature_name}_api.py
from app.atoms.security.permissions import require_permission
from app.features.{feature_name}.service import {FeatureName}Service
from app.features.{feature_name}.schemas.input import {FeatureName}Create
from app.features.{feature_name}.schemas.output import {FeatureName}Response

class {FeatureName}API:
    """API facade with permission checks."""
    
    def __init__(self, {feature_name}_service: {FeatureName}Service):
        self.service = {feature_name}_service
    
    @require_permission("read:{feature_name}")
    async def get(self, db: AsyncSession, id: UUID, user: User) -> {FeatureName}Response:
        """Get {feature_name} with permission check."""
        entity = await self.service.get_by_id(db, id)
        if not entity:
            raise NotFoundError()
            
        # Additional permission logic
        if entity.organization_id != user.organization_id:
            raise ForbiddenError()
            
        return {FeatureName}Response.model_validate(entity)
    
    @require_permission("write:{feature_name}")
    async def create(
        self, 
        db: AsyncSession, 
        data: {FeatureName}Create, 
        user: User
    ) -> {FeatureName}Response:
        """Create {feature_name} with permission check."""
        # Ensure organization match
        data.organization_id = user.organization_id
        
        entity = await self.service.create(db, data)
        return {FeatureName}Response.model_validate(entity)
```

## Key Patterns

1. **All data access in service.py** - No separate data.py file
2. **Business logic validation** - Private methods like `_validate_create()`
3. **Query builders** - Complex queries built within service methods
4. **Dependency injection** - Services injected via constructor
5. **Schema organization** - Clear separation of input/output/specialized schemas
6. **Permission checks** - Always in molecules layer, never in features

## End-to-End Dependency Injection Example

### 1. Service Definition (Features Layer)
```python
# features/metrics/service.py
class MetricService:
    def __init__(self, cache_client: Redis | None = None):
        self.cache = cache_client
    
    async def get_metric(self, db: AsyncSession, id: UUID) -> Metric:
        # Check cache first if available
        if self.cache:
            cached = await self.cache.get(f"metric:{id}")
            if cached:
                return Metric.model_validate_json(cached)
        
        # Fetch from database
        # ...
```

### 2. API Facade (Molecules Layer)
```python
# molecules/apis/metric_api.py
class MetricAPI:
    def __init__(self, metric_service: MetricService):
        self.metric_service = metric_service
    
    @require_permission("read:metrics")
    async def get(self, db: AsyncSession, id: UUID, user: User) -> MetricResponse:
        metric = await self.metric_service.get_metric(db, id)
        # Additional permission/business logic
        if metric.organization_id != user.organization_id:
            raise ForbiddenError()
        return MetricResponse.model_validate(metric)
```

### 3. Dependency Providers (Organisms Layer)
```python
# organisms/api/dependencies.py
from functools import lru_cache

@lru_cache
def get_redis_client() -> Redis:
    return Redis.from_url(settings.REDIS_URL)

@lru_cache
def get_metric_service() -> MetricService:
    return MetricService(cache_client=get_redis_client())

@lru_cache
def get_metric_api() -> MetricAPI:
    return MetricAPI(metric_service=get_metric_service())
```

### 4. HTTP Endpoint (Organisms Layer)
```python
# organisms/api/v1/metrics.py
@router.get("/{id}", response_model=MetricResponse)
async def get_metric(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    api: MetricAPI = Depends(get_metric_api),
    current_user: User = Depends(get_current_user)
):
    return await api.get(db, id, current_user)
```

### 5. Testing with Mocked Dependencies
```python
# tests/features/metrics/test_service.py
async def test_get_metric_with_cache():
    # Mock cache
    mock_cache = AsyncMock()
    mock_cache.get.return_value = None
    
    # Create service with mock
    service = MetricService(cache_client=mock_cache)
    
    # Test behavior
    metric = await service.get_metric(db, metric_id)
    mock_cache.get.assert_called_once_with(f"metric:{metric_id}")
```