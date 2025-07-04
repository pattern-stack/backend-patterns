# Atomic Architecture Quick Reference

## Layer Hierarchy & Import Rules

```
Organisms → Molecules → Features → Atoms
  ↓           ↓           ↓         ↓
(thin)    (orchestrate) (domain)  (foundation)
```

### Import Rules Cheat Sheet
- **Atoms**: Import from `atoms/shared/` only (or nothing)
- **Features**: Import from atoms only
- **Molecules**: Import from features and atoms
- **Organisms**: Import from molecules (primarily), features (schemas), atoms (types)

### Anti-Pattern Alert 🚫
- ❌ Feature → Feature imports (use molecular workflows instead)
- ❌ Atoms → Features/Molecules/Organisms imports
- ❌ Cross-imports within atoms subdirectories
- ❌ Business logic in models
- ❌ Permissions in services (belongs in API facades)
- ❌ Skipping events in molecule operations
- ❌ Direct feature access from organisms

## File Structure Template

```
app/
├── atoms/
│   ├── shared/      # Settings, events, infrastructure
│   ├── data/        # Base, session, mixins
│   ├── models/      # Enums, types
│   ├── security/    # Auth, hashing, tokens
│   └── validators/  # Reusable validators
├── features/
│   └── {feature}/
│       ├── models.py    # Data only, string relationships!
│       ├── schemas/     # Organized by type
│       │   ├── __init__.py     # Re-exports all
│       │   ├── input.py       # Create, Update, Filter
│       │   ├── internal.py    # InDB
│       │   ├── output.py      # Response (multi-format), Summary, Reference
│       │   └── specialized.py # Stats, Export, etc.
│       ├── service.py   # ALL business logic
│       └── data.py      # Complex queries (optional)
├── molecules/
│   ├── apis/             # Standalone facades (80% of cases)
│   ├── {domain}_context/ # Complex orchestration contexts (20%)
│   │   ├── api_facade.py      # Sync operations with permissions
│   │   ├── workflow_facade.py # Async workflows
│   │   └── workflows/         # Private workflows
│   └── workflows/        # Rare system-level workflows
└── organisms/
    └── api/v1/      # Thin HTTP wrappers
```

## Schema Organization & Categories

### File Structure
```
schemas/
├── __init__.py      # Re-exports all schemas
├── input.py         # User input schemas
├── internal.py      # System schemas
├── output.py        # Response schemas
└── specialized.py   # Feature-specific schemas
```

### Schema Categories (REQUIRED for each feature)

```python
# schemas/input.py
# 1. BASE - Shared fields
class {Feature}Base(BaseModel):
    name: str
    description: Optional[str]

# 2. INPUT - External data
class {Feature}Create({Feature}Base):
    organization_id: UUID

class {Feature}Update(BaseModel):
    name: Optional[str] = None

class {Feature}Filter(BaseModel):
    search: Optional[str] = None

# schemas/internal.py
# 3. DOMAIN - Database representation  
class {Feature}InDB({Feature}Base):
    id: UUID
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# schemas/output.py
# 4. SUMMARY - Lightweight nesting
class {Feature}Summary(BaseModel):
    id: UUID
    name: str

class {Feature}Reference(BaseModel):
    id: UUID
    display_name: str

# 5. RESPONSE - Rich API output
class {Feature}Response({Feature}InDB):
    # Nested summaries (NOT full objects!)
    organization: OrganizationSummary
    
    @computed_field
    @property
    def display_name(self) -> str:
        return f"{self.name} ({self.organization.name})"
    
    # Multiple output formats
    def to_api_response(self) -> dict:
        """Format for HTTP API."""
        return self.model_dump(exclude_none=True)
    
    def to_cli_output(self) -> dict:
        """Format for CLI display."""
        return {
            "ID": str(self.id),
            "Name": self.display_name
        }
    
    def to_mcp_output(self) -> dict:
        """Format for MCP interface."""
        return {
            "id": str(self.id),
            "display_name": self.display_name
        }

# schemas/specialized.py
# 6. SPECIALIZED - Feature-specific
class {Feature}Stats(BaseModel):
    total_count: int
    active_count: int
    
    @computed_field
    @property
    def active_percentage(self) -> float:
        return (self.active_count / self.total_count) * 100
```

## Component Responsibilities

### Models (NO business logic!)
```python
class User(Base):
    # ✅ Data fields
    email: Mapped[str]
    
    # ✅ String relationships (avoid circular imports)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    organization: Mapped["Organization"] = relationship(back_populates="users")
    
    # ❌ NO business methods
    # ❌ NO validation beyond DB constraints
    # ❌ NO complex imports
```

### Services (ALL business logic)
```python
# Simple Service (80% of cases) - DB only
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: UserCreate) -> User:
        # ✅ Business rules
        existing = await self._get_by_email(data.email)
        if existing:
            raise ValueError("Email already registered")
        
        # ✅ Create entity
        user = User(**data.model_dump())
        self.db.add(user)
        await self.db.commit()
        
        # ✅ Global events (no injection needed)
        await publish_user_created(user_id=user.id)
        
        return user

# Complex Service (20% of cases) - External dependencies
class SyncService:
    def __init__(self, dbt_client: DBTClient, cache: Redis):
        self.dbt_client = dbt_client
        self.cache = cache
    
    # ❌ NO permissions
    # ❌ NO HTTP concerns
```

### API Facades (Permissions + Routing)
```python
# Standalone Facade (80% of cases)
class UserAPI:
    # ✅ Permission checks
    @require_permission("write:users")
    async def create(self, db: AsyncSession, data: UserCreate, user: User):
        # ✅ Direct service instantiation
        service = UserService(db)
        result = await service.create(data)
        
        # ✅ ALWAYS publish events
        await publish_user_created(user_id=result.id)
        
        return UserResponse.model_validate(result)

# Context Facade (20% of cases) - Complex orchestration
class CatalogAPI:
    async def create_metric_with_sync(self, db, data, user):
        # ✅ Orchestrate multiple features
        metric = await self._create_metric(db, data)
        await self._sync_workflow.execute(db, metric.project_id)
        
        # ✅ Publish aggregated events
        await publish_catalog_metric_created_with_sync(metric_id=metric.id)
    
    # ❌ NO business logic
    # ❌ NO direct DB writes
```

### Workflows (Multi-feature orchestration)
```python
class OnboardingWorkflow:
    # ✅ Coordinate multiple services
    async def onboard_customer(self, db, data):
        user = await self.user_service.create(...)
        account = await self.account_service.create(...)
        await self.email_service.send_welcome(...)
        
    # ❌ NO permissions (that's for API facades)
    # ❌ NO single-feature operations
```

### Organisms (Thin protocol wrappers)
```python
@router.get("/{id}")
async def get_user(
    id: UUID,
    db = Depends(get_db),
    current_user = Depends(get_current_user)
):
    # ✅ Protocol handling
    try:
        return await user_api.get_user(db, id, current_user)
    except PermissionError:
        raise HTTPException(403)
    
    # ❌ NO business logic
    # ❌ NO permissions
    # ❌ NO data transformation
```

## Molecular Organization

### Hybrid Approach
- **Standalone Facades** (80%): Simple CRUD operations in `molecules/apis/`
- **Molecular Contexts** (20%): Complex orchestration in `molecules/{domain}_context/`
- **Universal Rule**: EVERY molecule operation publishes events

### When to Use Molecular Contexts
```python
# Use Context When:
- ✅ Multiple related workflows
- ✅ Cross-feature orchestration  
- ✅ Team boundary alignment
- ✅ Future microservice candidate

# Stay Standalone When:
- ✅ Simple CRUD operations
- ✅ Single feature focus
- ✅ No orchestration needed
```

### Context Structure
```
molecules/
└── catalog_context/
    ├── api_facade.py       # Sync operations
    ├── workflow_facade.py  # Async workflows
    └── workflows/
        ├── private_workflow.py     # Internal only
        └── public/
            └── stable_workflow.py  # External interface
```

## Common Patterns

### Permission Pattern
```python
# In API Facade (molecules/apis/)
def _can_edit_{feature}(self, user: User, {feature}: {Feature}) -> bool:
    # Check ownership
    if {feature}.owner_id == user.id:
        return True
    # Check role
    if user.role in ["admin", "manager"]:
        return True
    return False
```

### Enrichment Pattern
```python
# In Response Schema (output.py)
@classmethod
def from_orm_with_relations(cls, {feature}, organization=None):
    data = {Feature}InDB.model_validate({feature}).model_dump()
    if organization:
        data["organization"] = OrganizationSummary.model_validate(organization)
    return cls(**data)
```

### Output Format Pattern
```python
# In Response Schema (output.py)
class {Feature}Response({Feature}InDB):
    # Support multiple output formats
    def to_api_response(self) -> dict:
        """Standard API JSON response."""
        return self.model_dump(exclude_none=True)
    
    def to_cli_output(self) -> dict:
        """Human-readable CLI format."""
        return {
            "ID": str(self.id),
            "Name": self.name,
            "Status": "Active" if self.is_active else "Inactive"
        }
    
    def to_mcp_output(self) -> dict:
        """MCP interface format."""
        return {
            "resource_id": str(self.id),
            "display_name": self.display_name,
            "metadata": {"type": "{feature}"}
        }
```

### Validation Pattern
```python
# In Service
async def _validate_creation(self, db: AsyncSession, data: {Feature}Create):
    # Check uniqueness
    existing = await self.get_by_name(db, data.name)
    if existing:
        raise ValueError(f"{data.name} already exists")
    
    # Check limits
    count = await self.count_by_organization(db, data.organization_id)
    if count >= 100:
        raise ValueError("Maximum {features} limit reached")
```

### Global Event Pattern
```python
# In any service or facade - use global publishers
from app.atoms.events import publish_{entity}_created

async def create(self, data: EntityCreate) -> Entity:
    # Business logic
    entity = await self._create_entity(data)
    
    # Global event - no injection needed
    await publish_{entity}_created(
        entity_id=entity.id,
        organization_id=entity.organization_id,
        # Domain data only!
    )
    
    return entity
```

## Testing Structure

```
app/__tests__/
└── features/
    └── {feature}/
        ├── test_models.py     # Test constraints
        ├── test_schemas.py    # Test all schema types (input, output, etc.)
        └── test_service.py    # Test business logic
```

### Test Class Pattern
```python
class Test{Feature}Service:
    @pytest.fixture
    def service(self):
        return {Feature}Service()
    
    async def test_create_{feature}(self, db_session, service):
        # Arrange
        data = {Feature}Create(name="Test")
        
        # Act
        result = await service.create(db_session, data)
        
        # Assert
        assert result.name == "Test"
```

## Events as Analytics Foundation

### Core Principle
Events aren't just for application state - they're the foundation for analytics that respects domain boundaries.

```python
# Every molecule operation publishes domain events
await publish_rental_created(
    entity_id=rental.id,
    entity_type="rental",
    data={
        "start_date": rental.start_date,
        "end_date": rental.end_date
        # NO calculated fields like price!
    }
)

# Calculations are separate domain events
await publish_rental_price_calculated(
    entity_id=calculation.id,
    entity_type="price_calculation",
    data={
        "rental_id": rental.id,
        "amount": amount,
        "calculated_at": now()
    }
)
```

## Decision Tree

**Q: Where does this code belong?**

1. Is it a reusable utility/type/enum? → **Atoms**
2. Is it business logic for one entity? → **Feature Service**
3. Is it orchestrating multiple features? → **Molecule Workflow**
4. Is it checking permissions? → **Molecule API Facade**
5. Is it handling HTTP/CLI/GraphQL? → **Organism**

**Q: How should I organize molecules?**

1. Simple CRUD operations? → **Standalone Facade**
2. Complex orchestration? → **Molecular Context**
3. System-level workflow? → **Standalone Workflow**

**Q: What dependencies does my service need?**

1. Just database? → **Simple Service (direct instantiation)**
2. External APIs/Cache? → **Complex Service (factory pattern)**

**Q: What can I import?**

- In Atoms? → Only `atoms/shared/` (or nothing)
- In Features? → Only atoms
- In Molecules? → Features and atoms
- In Organisms? → Primarily molecules, feature schemas, atom types

**Q: Is this an anti-pattern?**

- Model has a `can_edit()` method? → **YES** (move to service/API)
- Service checks user permissions? → **YES** (move to API facade)
- Feature imports another feature? → **YES** (use workflow)
- Organism has business logic? → **YES** (move to service/workflow)
- Deep inheritance hierarchy? → **YES** (use composition)
- Molecule operation doesn't publish events? → **YES** (always publish)
- Calculated field stored in main entity? → **YES** (separate domain)

## Key Architecture Updates

### Recent Changes
1. **Molecular Contexts** - 20% of molecules use contexts for complex orchestration
2. **Hybrid DI** - Simple services (80%) use direct instantiation, complex (20%) use factories
3. **String Relationships** - Models use string refs to avoid circular imports
4. **Global Events** - All services use global event publishers, no injection
5. **Events as Analytics** - Domain events are the analytics schema foundation