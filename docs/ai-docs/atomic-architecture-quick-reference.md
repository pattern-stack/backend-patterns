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
- ❌ Feature → Feature imports
- ❌ Atoms → Features/Molecules/Organisms imports
- ❌ Cross-imports within atoms subdirectories
- ❌ Business logic in models
- ❌ Permissions in services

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
│       ├── models.py    # Data only, no logic!
│       ├── schemas/     # Organized by type
│       │   ├── __init__.py     # Re-exports all
│       │   ├── input.py       # Create, Update, Filter
│       │   ├── internal.py    # InDB
│       │   ├── output.py      # Response, Summary, Reference
│       │   └── specialized.py # Stats, Export, etc.
│       ├── service.py   # ALL business logic
│       └── data.py      # Complex queries (optional)
├── molecules/
│   ├── apis/        # Permission checks + routing
│   └── workflows/   # Multi-feature orchestration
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
    
    # ✅ Relationships
    orders: Mapped[List["Order"]]
    
    # ❌ NO business methods
    # ❌ NO validation beyond DB constraints
```

### Services (ALL business logic)
```python
class UserService:
    # ✅ Business rules
    async def can_user_purchase(self, user: User) -> bool:
        return user.status == "active"
    
    # ✅ Domain operations
    async def create_user(self, db, data: UserCreate) -> User:
        # Validate business rules
        # Create entity
        # Return result
    
    # ❌ NO permissions
    # ❌ NO HTTP concerns
```

### API Facades (Permissions + Routing)
```python
class UserAPI:
    # ✅ Permission checks
    def _can_view_user(self, current_user, target_user_id):
        return current_user.id == target_user_id
    
    # ✅ Route to appropriate service/workflow
    async def get_user(self, db, user_id, current_user):
        if not self._can_view_user(current_user, user_id):
            raise PermissionError()
        return await self.service.get(db, user_id)
    
    # ❌ NO business logic
    # ❌ NO direct DB access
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

## Decision Tree

**Q: Where does this code belong?**

1. Is it a reusable utility/type/enum? → **Atoms**
2. Is it business logic for one entity? → **Feature Service**
3. Is it orchestrating multiple features? → **Molecule Workflow**
4. Is it checking permissions? → **Molecule API Facade**
5. Is it handling HTTP/CLI/GraphQL? → **Organism**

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
- Presenter layer exists? → **YES** (migrate to schemas with computed fields)