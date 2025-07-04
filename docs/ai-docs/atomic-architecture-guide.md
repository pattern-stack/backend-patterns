# Atomic Architecture Guide
## The Definitive Pattern for CRM-Style Applications

### Table of Contents
1. [Philosophy & Principles](#philosophy--principles)
2. [Architecture Overview](#architecture-overview)
3. [Layer Definitions](#layer-definitions)
4. [Data Flow Patterns](#data-flow-patterns)
5. [Schema Architecture](#schema-architecture)
6. [Implementation Patterns](#implementation-patterns)
7. [Testing Architecture](#testing-architecture)
8. [Common Patterns & Anti-Patterns](#common-patterns--anti-patterns)
9. [Migration Guide](#migration-guide)
10. [Reference Implementation](#reference-implementation)

---

## Philosophy & Principles

### Core Tenets

1. **Unidirectional Dependencies**: Dependencies flow downward only (Organisms → Molecules → Features → Atoms)
2. **Single Responsibility**: Each layer has one clear purpose
3. **Clean Boundaries**: No business logic in models, no permissions in services
4. **Explicit Over Implicit**: Clear imports, no magic, predictable behavior
5. **Composition Over Inheritance**: Prefer combining simple pieces over complex hierarchies
6. **Testability First**: Every component must be independently testable

### The Four Questions

Every architectural decision should answer:
1. **Where does this belong?** (Which layer?)
2. **What can it import?** (Dependency rules)
3. **Who can use it?** (Consumer rules)
4. **How is it tested?** (Testing strategy)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        ORGANISMS                             │
│                    (User Interfaces)                         │
│    • HTTP APIs  • GraphQL  • CLI  • WebSockets  • MCP      │
└────────────────────────┬────────────────────────────────────┘
                         │ uses
┌────────────────────────▼────────────────────────────────────┐
│                       MOLECULES                              │
│              (Orchestration & Composition)                   │
│    • API Facades  • Workflows                               │
└────────────────────────┬────────────────────────────────────┘
                         │ uses
┌────────────────────────▼────────────────────────────────────┐
│                       FEATURES                               │
│                  (Domain Entities)                           │
│    • Models  • Schemas  • Services  • Data Access           │
└────────────────────────┬────────────────────────────────────┘
                         │ uses
┌────────────────────────▼────────────────────────────────────┐
│                        ATOMS                                 │
│                 (Foundation Layer)                           │
│    • Shared  • Data  • Models  • Security  • Validators     │
└─────────────────────────────────────────────────────────────┘
```

---

## Layer Definitions

### 1. Atoms Layer - Foundation Building Blocks

**Purpose**: Provide reusable, domain-agnostic utilities and base functionality

**Structure**:
```
app/atoms/
├── shared/           # Core dependencies
│   ├── settings.py   # Application configuration
│   ├── events.py     # Event system
│   └── infra.py      # Infrastructure utilities
├── data/             # Database layer
│   ├── base.py       # SQLAlchemy Base
│   ├── session.py    # Session management
│   └── mixins.py     # Reusable model mixins
├── models/           # Shared domain types
│   ├── enums.py      # Application-wide enums
│   └── types.py      # Custom type definitions
├── security/         # Auth & security
│   ├── auth.py       # Authentication utilities
│   ├── hashing.py    # Password hashing
│   └── tokens.py     # JWT handling
└── validators/       # Reusable validators
    ├── common.py     # Common field validators
    └── business.py   # Business rule validators
```

**Import Rules**:
- `shared/` imports nothing (it's the foundation)
- Other atoms import from `shared/` only
- No cross-imports between atoms subdirectories
- No imports from features or higher layers

**Examples**:
```python
# atoms/models/enums.py
from enum import Enum

class UserRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"

# atoms/validators/common.py
def validate_name(v: str) -> str:
    """Reusable name validation."""
    v = v.strip()
    if not v:
        raise ValueError("Name cannot be empty")
    return v
```

### 2. Features Layer - Domain Entities

**Purpose**: Implement core business entities with their models, schemas, and services

**Structure**:
```
app/features/{feature}/
├── __init__.py       # Public exports
├── models.py         # SQLAlchemy models (NO business logic)
├── schemas/          # Pydantic schemas (organized by type)
│   ├── __init__.py   # Re-exports all schemas
│   ├── input.py      # Input schemas (Create, Update, Filter)
│   ├── internal.py   # Internal schemas (InDB)
│   ├── output.py     # Output schemas (Response, Summary, Reference)
│   └── specialized.py # Specialized schemas (Stats, Export, etc.)
├── service.py        # Business logic & operations
└── data.py          # Complex queries (optional)
```

**Key Principles**:
- **Models**: Pure data representation, no methods except property getters
- **Schemas**: Handle serialization, validation, and presentation
  - Organized in subfolders by type (input, internal, output, specialized)
  - All schemas re-exported through schemas/__init__.py for backward compatibility
  - Includes computed fields and multiple output format methods
- **Services**: ALL business logic lives here
- **Data**: Complex queries that don't fit in service (rare)

**Import Rules**:
- Import from atoms layer only
- No imports from other features (use molecules for cross-feature)
- No imports from molecules or organisms

**Model Example**:
```python
# features/users/models.py
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.atoms.data.base import Base
from app.atoms.models.enums import UserRole

class User(Base):
    __tablename__ = "users"
    
    # Data fields only - no business logic
    id: Mapped[UUID] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    full_name: Mapped[str] = mapped_column(String(255))
    
    # Relationships
    household_memberships: Mapped[List["HouseholdMember"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )
```

**Service Example**:
```python
# features/users/service.py
class UserService:
    """All user business logic lives here."""
    
    async def create_user(
        self, 
        db: AsyncSession, 
        user_data: UserCreate
    ) -> User:
        """Create a new user with validation."""
        # Business rule: Check email uniqueness
        existing = await self.get_by_email(db, user_data.email)
        if existing:
            raise ValueError("Email already registered")
        
        # Create user
        user = User(**user_data.model_dump())
        db.add(user)
        await db.commit()
        return user
    
    def can_user_access_resource(
        self, 
        user: User, 
        resource: Any
    ) -> bool:
        """Business rule for resource access."""
        # Complex business logic here
        return True
```

### 3. Molecules Layer - Orchestration

**Purpose**: Coordinate between features and provide unified interfaces

**Structure**:
```
app/molecules/
├── apis/             # API Facades (external interfaces)
│   ├── user_api.py   # User operations with permissions
│   ├── order_api.py  # Order operations with permissions
│   └── report_api.py # Reporting with permissions
└── workflows/        # Multi-feature orchestration
    ├── onboarding_workflow.py   # User + Account + Permissions
    ├── order_workflow.py        # Order + Inventory + Payment
    └── billing_workflow.py      # Subscription + Payment + Notification
```

**API Facades**: Single entry point for external interfaces
- Handle permission checks
- Route to appropriate services/workflows
- Manage transaction boundaries
- Provide consistent error handling

**Workflows**: Orchestrate complex multi-feature operations
- Coordinate between multiple services
- Handle distributed transactions
- Implement saga patterns if needed
- NO permission checks (that's for API facades)

**Import Rules**:
- Import from features and atoms
- No imports from organisms
- Molecules can import other molecules carefully

**API Facade Example**:
```python
# molecules/apis/user_api.py
class UserAPI:
    """External interface for user operations."""
    
    def __init__(self):
        self.user_service = UserService()
        self.audit_service = AuditService()
    
    async def get_user(
        self, 
        db: AsyncSession,
        user_id: UUID,
        current_user: User
    ) -> UserResponse:
        """Get user with permission check."""
        # Permission check
        if not self._can_view_user(current_user, user_id):
            raise PermissionError("Cannot view user")
        
        # Delegate to service
        user = await self.user_service.get(db, user_id)
        if not user:
            raise NotFoundError("User not found")
        
        # Audit
        await self.audit_service.log_access(
            db, current_user, "view_user", user_id
        )
        
        return UserResponse.from_orm(user)
    
    def _can_view_user(
        self, 
        current_user: User, 
        target_user_id: UUID
    ) -> bool:
        """Permission logic for viewing users."""
        # Can view self
        if current_user.id == target_user_id:
            return True
        # Admins can view anyone
        if current_user.is_admin:
            return True
        # Same organization members can view each other
        # ... more permission logic
        return False
```

**Workflow Example**:
```python
# molecules/workflows/onboarding_workflow.py
class OnboardingWorkflow:
    """Multi-step user onboarding process."""
    
    def __init__(self):
        self.user_service = UserService()
        self.account_service = AccountService()
        self.notification_service = NotificationService()
    
    async def onboard_new_customer(
        self,
        db: AsyncSession,
        signup_data: CustomerSignup
    ) -> OnboardingResult:
        """Complete customer onboarding process."""
        try:
            # Step 1: Create user
            user = await self.user_service.create_user(
                db, signup_data.user_data
            )
            
            # Step 2: Create default account
            account = await self.account_service.create_account(
                db, 
                AccountCreate(
                    name=f"{user.full_name}'s Account",
                    owner_id=user.id
                )
            )
            
            # Step 3: Send welcome email
            await self.notification_service.send_welcome_email(
                user.email, user.full_name
            )
            
            await db.commit()
            return OnboardingResult(user=user, account=account)
            
        except Exception as e:
            await db.rollback()
            # Compensating transactions if needed
            raise
```

### 4. Organisms Layer - User Interfaces

**Purpose**: Expose functionality through various interfaces (HTTP, CLI, etc.)

**Structure**:
```
app/organisms/
├── api/              # HTTP APIs
│   ├── v1/           # Version 1
│   │   ├── users.py  # User endpoints
│   │   └── orders.py # Order endpoints
│   └── deps.py       # Dependencies (auth, etc.)
├── cli/              # Command line interface
├── graphql/          # GraphQL interface
└── mcp/              # Model Context Protocol
```

**Key Principles**:
- Thin wrappers around molecules
- NO business logic
- Handle protocol-specific concerns only
- Transform between protocol and domain formats

**Import Rules**:
- Import from molecules primarily
- Can import from features for schemas
- Can import from atoms for types/enums
- No cross-imports within organisms

**Example**:
```python
# organisms/api/v1/users.py
from fastapi import APIRouter, Depends, HTTPException
from app.molecules.apis.user_api import UserAPI
from app.features.users.schemas import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])
user_api = UserAPI()

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user by ID."""
    try:
        return await user_api.get_user(db, user_id, current_user)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
```

---

## Data Flow Patterns

### 1. Request Flow (Top-Down)
```
HTTP Request
    ↓
Organism (HTTP endpoint)
    ↓ [validates request format]
API Facade (Molecule)
    ↓ [checks permissions]
Service/Workflow
    ↓ [executes business logic]
Model/Repository
    ↓ [persists data]
Database
```

### 2. Response Flow (Bottom-Up)
```
Database
    ↓
Model (ORM object)
    ↓ [fetched by service]
Service (returns model)
    ↓ [processed by facade]
API Facade (enriches if needed)
    ↓ [converts to schema]
Schema (Pydantic response)
    ↓ [serialized by organism]
HTTP Response
```

### 3. Cross-Feature Communication
```
Feature A Service
    ↓
Workflow (Molecule)
    ↓ [orchestrates]
Feature B Service
```

Never direct feature-to-feature communication!

---

## Schema Architecture

### Schema Organization

Schemas are organized into four distinct files within a `schemas/` directory:

1. **input.py** - User input schemas (Create, Update, Filter)
2. **internal.py** - Internal system schemas (InDB)
3. **output.py** - API response schemas (Response, Summary, Reference)
4. **specialized.py** - Feature-specific schemas (Stats, Export, etc.)

### Standard Schema Categories

Every feature MUST implement these schema categories:

```python
# schemas/input.py
# 1. BASE SCHEMA - Shared fields and validation
class {Feature}Base(BaseModel):
    """Common fields used in create/update."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

# 2. INPUT SCHEMAS - External data coming in
class {Feature}Create({Feature}Base):
    """Creation with required relationships."""
    organization_id: UUID

class {Feature}Update(BaseModel):
    """All fields optional for partial updates."""
    name: Optional[str] = None
    description: Optional[str] = None

class {Feature}Filter(BaseModel):
    """Query parameters for listing."""
    search: Optional[str] = None
    is_active: Optional[bool] = None

# schemas/internal.py
# 3. DOMAIN SCHEMAS - Database representation
class {Feature}InDB({Feature}Base):
    """Complete database fields."""
    id: UUID
    organization_id: UUID
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# schemas/output.py
# 4. SUMMARY SCHEMAS - Lightweight for nesting
class {Feature}Summary(BaseModel):
    """Minimal fields for embedding."""
    id: UUID
    name: str

class {Feature}Reference(BaseModel):
    """Just ID and display name."""
    id: UUID
    display_name: str

# 5. RESPONSE SCHEMAS - Rich API responses
class {Feature}Response({Feature}InDB):
    """Full response with computed fields."""
    # Nested summaries (never full objects!)
    organization: OrganizationSummary
    created_by: UserSummary
    
    # Computed display fields
    @computed_field
    @property
    def display_name(self) -> str:
        return f"{self.name} ({self.organization.name})"
    
    # Multiple output formats
    def to_cli_output(self) -> str:
        """Format for CLI display."""
        return f"{self.name} [ID: {self.id}]"
    
    def to_mcp_output(self) -> dict:
        """Format for MCP interface."""
        return {"id": str(self.id), "name": self.name}

# schemas/specialized.py
# 6. SPECIALIZED SCHEMAS - Feature-specific
class {Feature}Stats(BaseModel):
    """Aggregated statistics."""
    total_count: int
    active_count: int
    
    @computed_field
    @property
    def active_percentage(self) -> float:
        return (self.active_count / self.total_count) * 100
```

### Schema Design Rules

1. **No Circular Imports**: Import summaries at the bottom
2. **No Deep Nesting**: Use summaries to avoid recursion
3. **Computed Over Stored**: Calculate display values
4. **Validation in Base**: Reuse validators via inheritance
5. **Protocol-Specific Methods**: to_cli(), to_mcp(), etc.
6. **Organized by Type**: Split schemas into separate files for clarity
7. **Backward Compatible**: All schemas re-exported through __init__.py

---

## Implementation Patterns

### 1. Service Pattern
```python
class {Feature}Service:
    """Pure business logic - no permissions, no presentation."""
    
    async def create(
        self,
        db: AsyncSession,
        data: {Feature}Create
    ) -> {Feature}:
        """Create with business rules."""
        # Validate business rules
        await self._validate_creation(db, data)
        
        # Create entity
        entity = {Feature}(**data.model_dump())
        db.add(entity)
        await db.commit()
        
        return entity
    
    async def _validate_creation(
        self,
        db: AsyncSession,
        data: {Feature}Create
    ):
        """Business rule validation."""
        # Check uniqueness, limits, etc.
        pass
```

### 2. API Facade Pattern
```python
class {Feature}API:
    """External interface with permissions."""
    
    def __init__(self):
        self.service = {Feature}Service()
    
    async def create(
        self,
        db: AsyncSession,
        data: {Feature}Create,
        current_user: User
    ) -> {Feature}Response:
        """Create with permission check."""
        # Check permissions
        if not self._can_create(current_user, data):
            raise PermissionError()
        
        # Delegate to service
        entity = await self.service.create(db, data)
        
        # Return response schema
        return {Feature}Response.from_orm(entity)
    
    def _can_create(
        self,
        user: User,
        data: {Feature}Create
    ) -> bool:
        """Permission logic."""
        return user.organization_id == data.organization_id
```

### 3. Workflow Pattern
```python
class ComplexWorkflow:
    """Orchestrate multiple services."""
    
    async def execute(
        self,
        db: AsyncSession,
        input_data: WorkflowInput
    ) -> WorkflowResult:
        """Multi-step process."""
        # Step 1: Service A
        result_a = await self.service_a.process(db, input_data.a_data)
        
        # Step 2: Service B (depends on A)
        result_b = await self.service_b.process(
            db, 
            input_data.b_data,
            result_a.id
        )
        
        # Step 3: Service C (parallel with B)
        result_c = await self.service_c.process(db, input_data.c_data)
        
        return WorkflowResult(a=result_a, b=result_b, c=result_c)
```

### 4. Repository Pattern (Optional)
```python
# features/{feature}/data.py
class {Feature}Repository:
    """Complex queries that don't fit in service."""
    
    async def find_by_complex_criteria(
        self,
        db: AsyncSession,
        criteria: ComplexCriteria
    ) -> List[{Feature}]:
        """Complex query with joins, CTEs, etc."""
        query = (
            select({Feature})
            .join(RelatedTable)
            .where(
                # Complex conditions
            )
            .order_by({Feature}.created_at.desc())
        )
        
        result = await db.execute(query)
        return result.scalars().all()
```

---

## Testing Architecture

### Test Structure (Mirror of App)
```
app/__tests__/
├── atoms/
│   ├── models/
│   │   └── test_enums.py
│   └── validators/
│       └── test_common.py
├── features/
│   └── users/
│       ├── test_models.py
│       ├── test_schemas.py    # Tests all schema types
│       └── test_service.py
├── molecules/
│   ├── apis/
│   │   └── test_user_api.py
│   └── workflows/
│       └── test_onboarding.py
└── organisms/
    └── api/
        └── v1/
            └── test_users.py
```

### Testing Patterns

```python
# Class-based organization
class Test{Feature}Service:
    """Test {feature} business logic."""
    
    @pytest.fixture
    def service(self):
        return {Feature}Service()
    
    @pytest.fixture
    def sample_{feature}_data(self):
        return {Feature}Create(
            name="Test {Feature}",
            organization_id=uuid4()
        )
    
    async def test_create_{feature}(
        self,
        db_session,
        service,
        sample_{feature}_data
    ):
        """Test {feature} creation."""
        # Act
        result = await service.create(db_session, sample_{feature}_data)
        
        # Assert
        assert result.name == sample_{feature}_data.name
        assert result.id is not None
    
    async def test_duplicate_{feature}_rejected(
        self,
        db_session,
        service,
        sample_{feature}_data
    ):
        """Test business rule enforcement."""
        # Arrange
        await service.create(db_session, sample_{feature}_data)
        
        # Act & Assert
        with pytest.raises(ValueError, match="already exists"):
            await service.create(db_session, sample_{feature}_data)
```

---

## Common Patterns & Anti-Patterns

### ✅ DO: Clean Separation

```python
# GOOD: Clear separation of concerns
class UserModel:  # Pure data
    id: UUID
    email: str

class UserService:  # Business logic
    def can_user_perform_action(self, user: User, action: str) -> bool:
        # Business rules here
        pass

class UserAPI:  # Permissions
    def get_user(self, user_id: UUID, current_user: User):
        if not self._can_view(current_user, user_id):
            raise PermissionError()
        return self.service.get(user_id)
```

### ❌ DON'T: Mixed Concerns

```python
# BAD: Business logic in model
class User:
    def can_view_resource(self, resource):  # ❌ Business logic in model
        return self.role == "admin"
    
    def check_permission(self, action):  # ❌ Permission in model
        return action in self.permissions

# BAD: Permissions in service
class UserService:
    def get_user(self, user_id, current_user):
        if current_user.role != "admin":  # ❌ Permission in service
            raise PermissionError()
```

### ✅ DO: Explicit Dependencies

```python
# GOOD: Clear imports
from app.atoms.models.enums import UserRole
from app.features.users.models import User
from app.features.users.schemas import UserCreate
```

### ❌ DON'T: Circular Dependencies

```python
# BAD: Feature importing from another feature
from app.features.orders.models import Order  # ❌ In user feature

# BAD: Atoms importing from features
from app.features.users.models import User  # ❌ In atoms layer
```

### ✅ DO: Composition

```python
# GOOD: Compose behaviors
class AuditableMixin:
    created_at: datetime
    updated_at: datetime

class SoftDeletableMixin:
    deleted_at: Optional[datetime]

class User(Base, AuditableMixin, SoftDeletableMixin):
    # Composed from mixins
    pass
```

### ❌ DON'T: Deep Inheritance

```python
# BAD: Deep inheritance hierarchies
class BaseModel:
    pass

class AuditableModel(BaseModel):
    pass

class DeletableModel(AuditableModel):
    pass

class User(DeletableModel):  # ❌ Too deep
    pass
```

---

## Migration Guide

### From Traditional MVC to Atomic

1. **Controllers → Organisms + Molecules**
   - Thin endpoints in organisms
   - Permission logic to API facades
   - Business logic to services

2. **Models → Models + Services**
   - Keep models data-only
   - Move methods to services
   - Extract validators to atoms

3. **Views/Serializers/Presenters → Schemas**
   - Create schema categories organized by type
   - Add computed fields for display logic
   - Support multiple output formats (to_api_response, to_cli_output, to_mcp_output)
   - Remove presenter layer entirely

### Step-by-Step Migration

1. **Phase 1: Create Structure**
   ```bash
   mkdir -p app/{atoms,features,molecules,organisms}
   mkdir -p app/atoms/{shared,data,models,security,validators}
   ```

2. **Phase 2: Move Foundation**
   - Database config → atoms/data
   - Enums → atoms/models
   - Auth → atoms/security

3. **Phase 3: Refactor Features**
   - One feature at a time
   - Extract business logic to services
   - Create standard schemas

4. **Phase 4: Add Orchestration**
   - Create API facades
   - Build workflows
   - Update endpoints

---

## Reference Implementation

### Complete Feature Example

Let's implement a complete "Customer" feature:

```python
# atoms/models/enums.py
class CustomerStatus(str, Enum):
    PROSPECT = "prospect"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CHURNED = "churned"

# features/customers/models.py
from sqlalchemy import String, Enum as SQLEnum
from app.atoms.data.base import Base
from app.atoms.models.enums import CustomerStatus

class Customer(Base):
    __tablename__ = "customers"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    status: Mapped[CustomerStatus] = mapped_column(SQLEnum(CustomerStatus))
    
    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="customers")
    orders: Mapped[List["Order"]] = relationship(back_populates="customer")

# features/customers/schemas/
# ... (organized in input.py, internal.py, output.py, specialized.py)

# features/customers/service.py
class CustomerService:
    async def create_customer(
        self,
        db: AsyncSession,
        customer_data: CustomerCreate
    ) -> Customer:
        # Check business rules
        if await self._email_exists(db, customer_data.email):
            raise ValueError("Email already registered")
        
        # Create customer
        customer = Customer(**customer_data.model_dump())
        db.add(customer)
        await db.commit()
        
        return customer
    
    async def transition_status(
        self,
        db: AsyncSession,
        customer: Customer,
        new_status: CustomerStatus
    ) -> Customer:
        # Business rules for status transitions
        valid_transitions = {
            CustomerStatus.PROSPECT: [CustomerStatus.ACTIVE],
            CustomerStatus.ACTIVE: [CustomerStatus.SUSPENDED, CustomerStatus.CHURNED],
            CustomerStatus.SUSPENDED: [CustomerStatus.ACTIVE, CustomerStatus.CHURNED],
            CustomerStatus.CHURNED: []  # No transitions from churned
        }
        
        if new_status not in valid_transitions.get(customer.status, []):
            raise ValueError(f"Cannot transition from {customer.status} to {new_status}")
        
        customer.status = new_status
        await db.commit()
        
        return customer

# molecules/apis/customer_api.py
class CustomerAPI:
    def __init__(self):
        self.service = CustomerService()
    
    async def create_customer(
        self,
        db: AsyncSession,
        customer_data: CustomerCreate,
        current_user: User
    ) -> CustomerResponse:
        # Check permissions
        if not current_user.can_create_customers:
            raise PermissionError("Cannot create customers")
        
        if customer_data.organization_id != current_user.organization_id:
            raise PermissionError("Cannot create customers for other organizations")
        
        # Create via service
        customer = await self.service.create_customer(db, customer_data)
        
        # Return enriched response
        return CustomerResponse.from_orm_with_relations(
            customer,
            organization=customer.organization
        )

# molecules/workflows/customer_onboarding_workflow.py
class CustomerOnboardingWorkflow:
    def __init__(self):
        self.customer_service = CustomerService()
        self.project_service = ProjectService()
        self.notification_service = NotificationService()
    
    async def onboard_customer(
        self,
        db: AsyncSession,
        onboarding_data: CustomerOnboardingData
    ) -> CustomerOnboardingResult:
        # Multi-step process
        customer = await self.customer_service.create_customer(
            db, onboarding_data.customer_data
        )
        
        project = await self.project_service.create_default_project(
            db, customer.id, onboarding_data.project_name
        )
        
        await self.notification_service.send_welcome_sequence(
            customer.email, customer.name
        )
        
        return CustomerOnboardingResult(
            customer=customer,
            project=project
        )

# organisms/api/v1/customers.py
router = APIRouter(prefix="/customers", tags=["Customers"])
customer_api = CustomerAPI()

@router.post("/", response_model=CustomerResponse)
async def create_customer(
    customer_data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new customer."""
    try:
        return await customer_api.create_customer(
            db, customer_data, current_user
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
```

---

## Conclusion

This Atomic Architecture provides:
- **Clear boundaries** between concerns
- **Predictable structure** for any CRM-style application
- **Testable components** at every layer
- **Scalable patterns** that grow with your application
- **Maintainable code** through explicit dependencies

The key to success is discipline: respect the layer boundaries, follow the patterns consistently, and resist the temptation to take shortcuts. The initial investment in proper architecture pays dividends as your application grows.