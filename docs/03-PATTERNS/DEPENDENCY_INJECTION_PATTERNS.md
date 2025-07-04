# Dependency Injection Patterns

## Method-Level vs Class-Level Injection

### Method-Level Injection (FastAPI Style)
```python
# organisms/api/v1/metrics.py
from fastapi import Depends

@router.get("/{id}")
async def get_metric(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    service: MetricService = Depends(get_metric_service),
    current_user: User = Depends(get_current_user)
):
    """Each dependency injected at method level."""
    return await service.get_metric(db, id)
```

### Class-Level Injection (Our Recommendation)
```python
# molecules/apis/metric_api.py
class MetricAPI:
    def __init__(self, metric_service: MetricService):
        self.metric_service = metric_service
    
    @require_permission("read:metrics")
    async def get(
        self, 
        db: AsyncSession, 
        id: UUID, 
        user: User
    ) -> MetricResponse:
        metric = await self.metric_service.get_metric(db, id)
        # Permission checks, transformation, etc.
        return MetricResponse.model_validate(metric)

# organisms/api/v1/metrics.py
@router.get("/{id}")
async def get_metric(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    api: MetricAPI = Depends(get_metric_api),
    current_user: User = Depends(get_current_user)
):
    """API facade injected at method level."""
    return await api.get(db, id, current_user)
```

## Why Class-Level for Services, Method-Level for APIs?

1. **Services are stateless** - No per-request state
2. **Services can have configuration** - Cache clients, settings
3. **APIs need request context** - User, DB session, permissions
4. **Clean layer separation** - Services don't know about HTTP

## Dependency Providers

```python
# organisms/api/dependencies.py
from functools import lru_cache

# Services (singleton-like with caching)
@lru_cache
def get_metric_service() -> MetricService:
    return MetricService(cache_client=get_redis_client())

@lru_cache
def get_table_service() -> TableService:
    return TableService()

# API Facades (also cached)
@lru_cache
def get_metric_api() -> MetricAPI:
    return MetricAPI(metric_service=get_metric_service())

# Request-scoped dependencies
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    # Decode token, fetch user
    return user
```

## Filter Abstraction

```python
# atoms/data/filters.py
from typing import TypeVar, Type, List
from sqlalchemy import Select, and_
from pydantic import BaseModel

T = TypeVar('T')

class BaseFilter:
    """Base class for building SQL filters."""
    
    @classmethod
    def apply_filters(
        cls, 
        stmt: Select[T], 
        model: Type[T], 
        filter_obj: BaseModel
    ) -> Select[T]:
        """Apply filter conditions to query."""
        conditions = []
        
        # Iterate through filter fields
        for field_name, value in filter_obj.model_dump(exclude_unset=True).items():
            if value is None:
                continue
                
            # Handle different filter types
            if field_name.endswith('_like'):
                attr_name = field_name[:-5]
                conditions.append(getattr(model, attr_name).ilike(f"%{value}%"))
            elif field_name.endswith('_in'):
                attr_name = field_name[:-3]
                conditions.append(getattr(model, attr_name).in_(value))
            elif field_name.endswith('_gte'):
                attr_name = field_name[:-4]
                conditions.append(getattr(model, attr_name) >= value)
            elif field_name.endswith('_lte'):
                attr_name = field_name[:-4]
                conditions.append(getattr(model, attr_name) <= value)
            else:
                # Exact match
                conditions.append(getattr(model, field_name) == value)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
            
        return stmt

# features/metrics/schemas/input.py
from app.atoms.data.filters import BaseFilter

class MetricFilter(BaseModel):
    """Filter with naming conventions."""
    name_like: str | None = None
    organization_id: UUID | None = None
    created_at_gte: datetime | None = None
    created_at_lte: datetime | None = None
    tags_in: List[str] | None = None

# features/metrics/service.py
from app.atoms.data.filters import BaseFilter

class MetricService:
    async def list(
        self, 
        db: AsyncSession, 
        filter: MetricFilter,
        limit: int = 100,
        offset: int = 0
    ) -> List[Metric]:
        stmt = select(Metric)
        stmt = BaseFilter.apply_filters(stmt, Metric, filter)
        stmt = stmt.limit(limit).offset(offset)
        
        result = await db.execute(stmt)
        return list(result.scalars().all())
```

## Validation Patterns

Business validations belong in services, not atoms/validators:

```python
# atoms/validators/common.py - Generic, reusable validators
def validate_email(email: str) -> str:
    """Generic email validation."""
    if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
        raise ValueError("Invalid email format")
    return email.lower()

def validate_sql_identifier(name: str) -> str:
    """Prevent SQL injection in identifiers."""
    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", name):
        raise ValueError("Invalid identifier")
    return name

# features/metrics/service.py - Business-specific validations
class MetricService:
    async def _validate_create(self, db: AsyncSession, data: MetricCreate) -> None:
        """Business rules specific to metrics."""
        # This is domain logic, not generic validation
        existing = await self._find_by_name(db, data.name, data.organization_id)
        if existing:
            raise ValueError(f"Metric '{data.name}' already exists")
        
        # Metric-specific rules
        if data.calculation_method == "ratio" and not data.denominator_metric_id:
            raise ValueError("Ratio metrics require a denominator")
```