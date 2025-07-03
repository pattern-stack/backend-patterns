# Features - The Domain Layer

Features contain your business logic, data models, and domain rules. Each feature is a self-contained unit representing a business domain.

## What Are Features?

Features are the "buildings" in your application city. Each building (feature) serves a specific purpose and contains everything needed for that domain.

### Example Features

```
features/
├── users/
│   ├── __init__.py
│   ├── models.py        # SQLAlchemy models
│   ├── schemas/         # Pydantic schemas
│   │   ├── input.py    # UserCreate, UserUpdate
│   │   ├── output.py   # UserResponse, UserSummary
│   │   └── internal.py # UserInDB
│   └── service.py      # Business logic
├── projects/
│   ├── models.py
│   ├── schemas/
│   └── service.py
├── billing/
│   ├── models.py
│   ├── schemas/
│   └── service.py
└── metrics/
    ├── models.py
    ├── schemas/
    └── service.py
```

## Key Characteristics

### 1. Self-Contained Domains
Each feature contains everything for its domain:

```python
# features/users/models.py
class User(Base):
    __tablename__ = "users"
    id = Column(UUID, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    organization_id = Column(UUID, ForeignKey("organizations.id"))

# features/users/service.py
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: UserCreate) -> User:
        # Business logic here
```

### 2. No Cross-Feature Imports
Features CANNOT import from each other:

```python
# ❌ BAD - Cross-feature import
# features/projects/service.py
from features.users.service import UserService  # FORBIDDEN!
from features.users.models import User  # FORBIDDEN!

# ✅ GOOD - Use string references for relationships
# features/projects/models.py
class Project(Base):
    __tablename__ = "projects"
    owner_id = Column(UUID, ForeignKey("users.id"))
    
    # String reference - no import needed!
    owner = relationship("User", back_populates="owned_projects")

# ✅ GOOD - Use molecules for service orchestration
# This coordination happens in molecules layer
```

**Important:** SQLAlchemy string references DO work! See [String Relationships Pattern](../03-PATTERNS/SQLALCHEMY_STRING_RELATIONSHIPS.md) for setup details.

### 3. Business Logic Lives Here
All domain rules and business logic belong in features:

```python
# features/billing/service.py
class BillingService:
    async def calculate_invoice(self, subscription: Subscription) -> Invoice:
        """Complex business logic for invoice calculation."""
        base_amount = subscription.plan.monthly_price
        
        # Business rules
        if subscription.annual_billing:
            base_amount *= 12 * 0.9  # 10% annual discount
        
        # Feature-specific logic
        if subscription.seats > subscription.plan.included_seats:
            extra_seats = subscription.seats - subscription.plan.included_seats
            base_amount += extra_seats * subscription.plan.per_seat_price
        
        return Invoice(amount=base_amount, ...)
```

## Standard Feature Structure

### Models (SQLAlchemy)
```python
# features/metrics/models.py
from sqlalchemy import Column, String, UUID, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.atoms.database import Base

class Metric(Base):
    __tablename__ = "metrics"
    
    id = Column(UUID, primary_key=True, default=uuid4)
    name = Column(String, nullable=False)
    calculation = Column(String, nullable=False)
    metadata = Column(JSON, default=dict)
    project_id = Column(UUID, ForeignKey("projects.id"))
    
    # String reference for cross-feature relationship - no import needed!
    project = relationship("Project", back_populates="metrics")
    
    # If project was in same feature, you could import directly:
    # project = relationship(Project, back_populates="metrics")
```

**Critical Setup for String References:**
```python
# app/main.py or wherever you initialize the app
# Import all models at startup to register them
from app.features.users import models
from app.features.projects import models
from app.features.metrics import models
# ... import all feature models

# Configure mappers after all imports
from sqlalchemy.orm import configure_mappers
configure_mappers()
```

### Schemas (Pydantic)
```python
# features/metrics/schemas/input.py
from pydantic import BaseModel, Field

class MetricCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    calculation: str
    project_id: UUID

class MetricUpdate(BaseModel):
    name: str | None = None
    calculation: str | None = None

# features/metrics/schemas/output.py
class MetricResponse(BaseModel):
    id: UUID
    name: str
    calculation: str
    created_at: datetime
    
    class Config:
        orm_mode = True

# features/metrics/schemas/internal.py
class MetricInDB(MetricResponse):
    """Internal representation with all fields."""
    metadata: dict
    project_id: UUID
```

### Service Layer
```python
# features/metrics/service.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class MetricService:
    """Service containing all business logic for metrics."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: MetricCreate) -> Metric:
        """Create a new metric with validation."""
        # Validate calculation syntax
        if not self._validate_calculation(data.calculation):
            raise ValueError("Invalid calculation syntax")
        
        # Check for duplicates
        existing = await self._get_by_name(data.project_id, data.name)
        if existing:
            raise ValueError(f"Metric {data.name} already exists")
        
        # Create metric
        metric = Metric(**data.dict())
        self.db.add(metric)
        await self.db.commit()
        await self.db.refresh(metric)
        
        return metric
    
    async def get(self, id: UUID) -> Metric:
        """Get metric by ID."""
        stmt = select(Metric).where(Metric.id == id)
        result = await self.db.execute(stmt)
        metric = result.scalar_one_or_none()
        
        if not metric:
            raise NotFoundError(f"Metric {id} not found")
        
        return metric
    
    def _validate_calculation(self, calculation: str) -> bool:
        """Validate metric calculation syntax."""
        # Business logic for validation
        return True
```

## Service Patterns

### Simple Services (80% of cases)
Direct instantiation for database-only operations:

```python
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # Usage in molecules:
    # service = UserService(db)
```

### Complex Services (20% of cases)
Factory pattern for external dependencies:

```python
# features/sync/service.py
class SyncService:
    def __init__(self, dbt_client: DBTClient, cache: Redis):
        self.dbt_client = dbt_client
        self.cache = cache

# features/sync/providers.py
from functools import lru_cache

@lru_cache()
def get_sync_service():
    return SyncService(
        dbt_client=get_dbt_client(),
        cache=get_redis()
    )
```

## What Belongs in Features?

### ✅ Data Models
- SQLAlchemy models
- Relationships between models
- Model methods and properties

### ✅ Business Logic
- Domain rules and calculations
- Data validation beyond basic types
- Business-specific algorithms

### ✅ Data Access
- Queries and filters
- Data transformation
- Batch operations

### ✅ Domain Events
Using global publishers:
```python
from app.atoms.events import publish_metric_created

async def create(self, data: MetricCreate) -> Metric:
    metric = Metric(**data.dict())
    # ... save ...
    
    # Publish domain event
    await publish_metric_created(
        metric_id=metric.id,
        name=metric.name
    )
```

## What Doesn't Belong?

### ❌ HTTP Concerns
```python
# This belongs in organisms, not features!
@router.post("/users")
async def create_user(data: UserCreate):
    # ...
```

### ❌ Permission Checks
```python
# This belongs in molecules, not features!
if not user.has_permission("write:users"):
    raise PermissionError()
```

### ❌ Cross-Feature Orchestration
```python
# This belongs in molecules!
# Creating a project and assigning users requires molecules
```

## Testing Features

Features are the easiest layer to test:

```python
# tests/features/test_metric_service.py
async def test_create_metric():
    # Setup
    db = create_test_session()
    service = MetricService(db)
    
    # Execute
    metric = await service.create(MetricCreate(
        name="revenue",
        calculation="sum(sales.amount)",
        project_id=test_project_id
    ))
    
    # Assert
    assert metric.name == "revenue"
    assert metric.id is not None
```

## Evolution Tips

1. **Start with one service per feature** - Split only when needed
2. **Keep schemas organized** - input/, output/, internal/
3. **Use type hints everywhere** - Helps with refactoring
4. **Test business logic thoroughly** - This is your core
5. **Document domain rules** - Future you will thank you

## Summary

Features are where your business value lives. Keep them:
- **Focused** - One domain per feature
- **Independent** - No cross-feature imports
- **Complete** - Models, schemas, and services together
- **Well-tested** - Your business logic is here

Next: [Molecules - The Orchestration Layer →](./03-MOLECULES.md)