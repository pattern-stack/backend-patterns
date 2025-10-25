# BE-58 Finance Tracker Demo - Execution Plan

## Objective
Complete the Finance Tracker demo application to showcase Pattern Stack's Phase 1 capabilities. This will create a working, production-ready finance tracking application that demonstrates all 5 pattern types working together.

## Timeline: 2-3 Days
- **Day 1**: Complete missing features (transactions, user_households, user_accounts)
- **Day 2**: Build API layer and wire everything together
- **Day 3**: Create rich demo script and polish

## Ticket Management with TP

### Initial Setup
```bash
# Start working on the main ticket
tp working BE-58

# This will create sub-tickets for each phase (see below)
```

### Phase Tickets (to be created later)
- **[PLACEHOLDER-1]**: Implement missing features (transactions, user_households, user_accounts)
- **[PLACEHOLDER-2]**: Build API layer and routers
- **[PLACEHOLDER-3]**: Create rich demo script and documentation

### TP Commands Throughout Development
```bash
# Check current work status
tp context

# Add subtasks as you discover them
tp add "Fix import error in transaction service"

# Comment on progress
tp comment BE-58 "Completed transaction feature, moving to user_households"

# Mark subtasks complete
tp done <task-id>

# When a phase is complete
tp done [PLACEHOLDER-1-ID]
tp working [PLACEHOLDER-2-ID]

# Final completion
tp done BE-58
```

## Pre-flight Checklist
- [ ] Ensure PostgreSQL is running: `make db-up`
- [ ] Redis is running: `make redis-up`
- [ ] BE-36 (events infrastructure) is merged
- [ ] Tests are passing: `make test`
- [ ] Start work on BE-58: `tp working BE-58`

## Phase 1: Complete Missing Features (Day 1)

### Task 1.1: Create Transactions Feature
**Location**: `examples/finance_tracker/features/transactions/`
**Pattern**: EventPattern (simple state machine for demo)
**Reference**: Follow CODEGEN_STANDARDS.md exactly

#### Files to Create:
1. **models.py** - Transaction entity with EventPattern
   - States: pending → active (simple flow for import → enriched)
   - Reference prefix: "TXN"
   - Track changes with 7 year retention (financial requirement)
   - Fields:
     - account_id (FK, required)
     - subcategory_id (FK to categories.id, nullable - only child categories)
     - amount (Decimal)
     - description (from bank)
     - transaction_date
     - assigned_users (JSON array of user_ids)
   - Use Decimal for amounts
   - Initial state: "pending" (just imported)

2. **schemas/input.py** - TransactionCreate, TransactionUpdate
   - TransactionCreate: account_id, amount, description, transaction_date
   - TransactionUpdate: subcategory_id, assigned_users (for enrichment)

3. **schemas/output.py** - TransactionResponse, TransactionListResponse
   - Include state, reference_number, all fields
   - Add computed fields: is_pending, is_active, needs_categorization

4. **service.py** - TransactionService extending BaseService
   - SIMPLE data operations only (no cross-feature validation):
     - `import_transaction(data)` - create as pending
     - `assign_subcategory(id, subcategory_id)` - set subcategory
     - `assign_users(id, user_ids)` - set assigned users
     - `activate(id)` - transition to active if ready
     - `get_pending()` - get transactions needing attention
     - `get_by_account(account_id, start_date, end_date)`

5. **__init__.py** - Export Transaction, TransactionService, schemas

### Task 1.2: Create UserHouseholds Feature (RelationalPattern + EventPattern)
**Location**: `examples/finance_tracker/features/user_households/`
**Pattern**: Combination of RelationalPattern and EventPattern
**Purpose**: Many-to-many relationship with state management

#### Files to Create:
1. **models.py** - UserHousehold relationship entity
   - Inherits both RelationalPattern and EventPattern
   - States: invited → active → suspended → removed
   - Reference prefix: "UH"
   - Fields: user_id, household_id, role (OWNER, ADMIN, MEMBER, VIEWER), invited_by, invited_at

2. **schemas/input.py** - UserHouseholdCreate, UserHouseholdUpdate
   - Create: user_id, household_id, role, invited_by
   - Update: role, status

3. **schemas/output.py** - UserHouseholdResponse
   - Include user details, household details, role, state

4. **service.py** - UserHouseholdService
   - Methods:
     - `invite_user_to_household(user_id, household_id, role, invited_by)`
     - `accept_invitation(id)` - transition to active
     - `suspend_member(id, reason)` - transition to suspended
     - `remove_member(id)` - transition to removed
     - `get_household_members(household_id)`
     - `get_user_households(user_id)`

### Task 1.3: Create UserAccounts Feature (RelationalPattern)
**Location**: `examples/finance_tracker/features/user_accounts/`
**Pattern**: RelationalPattern
**Purpose**: Many-to-many with ownership percentages

#### Files to Create:
1. **models.py** - UserAccount relationship entity
   - Inherits RelationalPattern
   - Reference prefix: "UA"
   - Fields: user_id, account_id, ownership_percentage, can_view, can_write, can_manage, can_close, nickname

2. **schemas/input.py** - UserAccountCreate, UserAccountUpdate
   - Create: user_id, account_id, ownership_percentage, permissions, nickname
   - Update: ownership_percentage, permissions, nickname

3. **schemas/output.py** - UserAccountResponse
   - Include user details, account details, ownership, permissions

4. **service.py** - UserAccountService
   - Methods:
     - `link_user_to_account(user_id, account_id, ownership_percentage, **permissions)`
     - `update_permissions(id, **permissions)`
     - `get_account_owners(account_id)`
     - `get_user_accounts(user_id)`
     - `validate_ownership_total(account_id)` - ensure sum = 100%

## Phase 1.5: Create Molecules Layer (Optional but Recommended)

### Task 1.5.1: Create EnrichedTransaction Entity
**Location**: `examples/finance_tracker/molecules/entities/enriched_transaction.py`
**Purpose**: Compose Transaction + Category services for business logic

```python
from examples.finance_tracker.features.transactions.service import TransactionService
from examples.finance_tracker.features.categories.service import CategoryService

class EnrichedTransaction:
    """Handles cross-feature validation and business logic."""

    def __init__(self):
        self.transaction_service = TransactionService()
        self.category_service = CategoryService()

    async def assign_subcategory_with_validation(
        self, db, transaction_id, subcategory_id
    ):
        """Validate category is a child before assigning."""
        # Cross-feature validation that can't happen in service layer
        category = await self.category_service.get(db, subcategory_id)
        if not category or category.is_parent:
            raise ValueError("Must assign to subcategory, not parent category")

        # Now safe to assign
        return await self.transaction_service.assign_subcategory(
            db, transaction_id, subcategory_id
        )

    async def complete_transaction(
        self, db, transaction_id, subcategory_id, user_ids
    ):
        """Full enrichment workflow."""
        # Validate and assign subcategory
        await self.assign_subcategory_with_validation(
            db, transaction_id, subcategory_id
        )

        # Assign users
        await self.transaction_service.assign_users(
            db, transaction_id, user_ids
        )

        # Activate
        return await self.transaction_service.activate(db, transaction_id)
```

**Note**: This layer enforces business rules that span multiple features.
If skipped, these validations would need to happen in the API layer.

## Phase 2: Build API Layer (Day 2)

### Task 2.1: Create Base API Application
**Location**: `examples/finance_tracker/organisms/api/app.py`

```python
from fastapi import FastAPI
from contextlib import asynccontextmanager
from examples.finance_tracker.config.settings import settings
from pattern_stack.atoms.data.database import get_database_manager

# Import all routers
from .routers import (
    households, finance_users, accounts, categories,
    transactions, user_households, user_accounts
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.state.db_manager = get_database_manager(settings.DATABASE_URL)
    yield
    # Shutdown
    await app.state.db_manager.close()

app = FastAPI(
    title="Finance Tracker API",
    description="Pattern Stack Finance Tracker Demo",
    version="1.0.0",
    lifespan=lifespan
)

# Include routers
app.include_router(households.router, prefix="/api/households", tags=["households"])
app.include_router(finance_users.router, prefix="/api/users", tags=["users"])
app.include_router(accounts.router, prefix="/api/accounts", tags=["accounts"])
app.include_router(categories.router, prefix="/api/categories", tags=["categories"])
app.include_router(transactions.router, prefix="/api/transactions", tags=["transactions"])
app.include_router(user_households.router, prefix="/api/memberships", tags=["memberships"])
app.include_router(user_accounts.router, prefix="/api/ownership", tags=["ownership"])
```

### Task 2.2: Create Router for Each Feature
**Location**: `examples/finance_tracker/organisms/api/routers/{feature}.py`

For each feature, create a router following this template:

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from pattern_stack.atoms.data.dependencies import get_db
from examples.finance_tracker.features.{feature}.service import {Feature}Service
from examples.finance_tracker.features.{feature}.schemas import (
    {Feature}Create, {Feature}Update, {Feature}Response
)

router = APIRouter()
service = {Feature}Service()

@router.post("/", response_model={Feature}Response)
async def create_{feature}(
    data: {Feature}Create,
    db: AsyncSession = Depends(get_db)
):
    return await service.create(db, data)

@router.get("/{id}", response_model={Feature}Response)
async def get_{feature}(
    id: UUID,
    db: AsyncSession = Depends(get_db)
):
    result = await service.get(db, id)
    if not result:
        raise HTTPException(404, "{Feature} not found")
    return result

@router.put("/{id}", response_model={Feature}Response)
async def update_{feature}(
    id: UUID,
    data: {Feature}Update,
    db: AsyncSession = Depends(get_db)
):
    return await service.update(db, id, data)

@router.delete("/{id}")
async def delete_{feature}(
    id: UUID,
    db: AsyncSession = Depends(get_db)
):
    success = await service.delete(db, id)
    if not success:
        raise HTTPException(404, "{Feature} not found")
    return {"success": True}

@router.get("/", response_model=list[{Feature}Response])
async def list_{feature}s(
    offset: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    items, total = await service.list(db, offset=offset, limit=limit)
    return items
```

### Task 2.3: Add Business Endpoints
Add these specialized endpoints to appropriate routers:

**transactions router**:
- POST /transactions/{id}/clear - Clear transaction
- POST /transactions/{id}/reconcile - Reconcile transaction
- GET /accounts/{account_id}/transactions - Get account transactions
- GET /categories/{category_id}/transactions - Get category transactions

**user_households router**:
- POST /memberships/{id}/accept - Accept invitation
- POST /memberships/{id}/suspend - Suspend member
- GET /households/{household_id}/members - Get household members
- GET /users/{user_id}/households - Get user households

**user_accounts router**:
- GET /accounts/{account_id}/owners - Get account owners
- GET /users/{user_id}/accounts - Get user accounts
- POST /accounts/{account_id}/validate-ownership - Validate ownership totals

## Phase 3: Create Rich Demo Script (Day 3)

### Task 3.1: Install Rich Library
```bash
cd examples/finance_tracker
echo "rich==13.7.0" >> requirements.txt
pip install rich
```

### Task 3.2: Create Interactive Demo Script
**Location**: `examples/finance_tracker/demo_rich.py`

Follow the structure from BE-58 ticket:
1. Setup database and create tables
2. Create household with 3 users (John, Jane, Tim)
3. Create 4 accounts with shared ownership
4. Create category hierarchy
5. Generate 30 days of realistic transactions
6. Display rich reports using tables
7. Show pattern usage statistics

Key elements:
- Use Rich Console for colored output
- Use Rich Tables for data display
- Use Rich Progress for transaction generation
- Add error handling and rollback
- Show state transitions visually
- Calculate real financial metrics

### Task 3.3: Create Seed Data Script
**Location**: `examples/finance_tracker/seed_data.py`

Create a reusable script for seeding demo data:
```python
async def seed_demo_data(db: AsyncSession):
    """Seed the database with demo data."""
    # Create default categories
    categories = await create_default_categories(db)

    # Create sample household
    household = await create_sample_household(db)

    # Create sample users
    users = await create_sample_users(db, household)

    # Create sample accounts
    accounts = await create_sample_accounts(db, household, users)

    # Generate transactions
    await generate_sample_transactions(db, accounts, categories)

    return {
        "household": household,
        "users": users,
        "accounts": accounts,
        "categories": categories
    }
```

### Task 3.4: Update Main Demo.py
Update the existing `demo.py` to:
1. Initialize database with proper async engine
2. Call seed_data if DEMO_SEED_DATA=true
3. Start FastAPI server with proper imports
4. Add health check endpoints
5. Include all routers

## Phase 4: Testing & Documentation

### Task 4.1: Create Integration Tests
**Location**: `examples/finance_tracker/__tests__/integration/`

Create end-to-end tests:
- test_complete_workflow.py - Test entire finance workflow
- test_state_transitions.py - Test all state machines
- test_relationships.py - Test user-household-account relationships

### Task 4.2: Update README
Update `examples/finance_tracker/README.md`:
- Add actual working endpoints
- Include curl examples
- Add architecture diagram
- Document state machines
- Show pattern usage examples

### Task 4.3: Create API Documentation
Create `examples/finance_tracker/API.md`:
- Document all endpoints
- Include request/response examples
- Document state transitions
- Include business rules

## Validation Checklist

After each phase, validate:

### After Phase 1 (Features):
- [ ] All 3 new features have models, schemas, services
- [ ] Services extend BaseService or follow CODEGEN_STANDARDS
- [ ] Reference numbers work (TXN-2024-XXX, UH-2024-XXX, UA-2024-XXX)
- [ ] State machines defined for EventPattern entities
- [ ] Tests pass for new features

### After Phase 2 (API):
- [ ] FastAPI app starts without errors
- [ ] All CRUD endpoints work for all 7 features
- [ ] Business endpoints work (clear, reconcile, accept, etc.)
- [ ] Swagger UI available at /docs
- [ ] Database connections managed properly

### After Phase 3 (Demo):
- [ ] Rich demo script runs without errors
- [ ] Generates realistic data
- [ ] Shows all patterns in action
- [ ] Produces visual reports
- [ ] Demonstrates state transitions

### Final Validation:
- [ ] Run `make test` - all tests pass
- [ ] Run `make lint` - no linting errors
- [ ] Run `make typecheck` - no type errors
- [ ] Demo runs end-to-end
- [ ] API fully functional
- [ ] Documentation complete

## Common Issues & Solutions

### Issue: ImportError for BaseService
**Solution**: Create temporary BaseService in `examples/finance_tracker/features/base.py`:
```python
from pattern_stack.atoms.patterns.services import BaseService as PatternBaseService
BaseService = PatternBaseService  # Re-export
```

### Issue: Database connection errors
**Solution**: Ensure PostgreSQL is running:
```bash
make db-up
createdb finance_tracker_demo
```

### Issue: Import path errors
**Solution**: Always use absolute imports:
```python
# Good
from examples.finance_tracker.features.accounts.models import Account

# Bad
from ..features.accounts.models import Account
```

### Issue: State machine not working
**Solution**: Ensure Pattern.states is defined correctly:
```python
class Pattern:
    states = {
        "initial": ["next"],
        "next": ["final"],
        "final": []
    }
    initial_state = "initial"
```

## Success Criteria

The demo is complete when:
1. ✅ All 7 features implemented (households, users, accounts, categories, transactions, user_households, user_accounts)
2. ✅ API layer complete with all endpoints
3. ✅ Rich demo script shows all patterns
4. ✅ Generates realistic financial data
5. ✅ Shows state transitions visually
6. ✅ Produces business reports
7. ✅ README and documentation updated
8. ✅ Tests passing
9. ✅ Can be completed in ~6 hours of focused work

## Agent Instructions

When executing this plan:
1. Follow CODEGEN_STANDARDS.md exactly
2. Use absolute imports everywhere
3. Test each phase before moving to next
4. Commit after each completed task
5. If blocked, document the issue and workaround
6. Focus on making it WORK first, optimize later
7. Use existing patterns as reference (look at accounts, categories models)

## Command Reference

```bash
# Start services
make services-up

# Run tests
make test

# Run specific test
pytest examples/finance_tracker/__tests__/features/transactions/

# Start API server
cd examples/finance_tracker
uvicorn organisms.api.app:app --reload

# Run demo
python examples/finance_tracker/demo_rich.py

# Check linting
make lint

# Fix formatting
make format
```

This plan provides everything needed to complete BE-58 and create a working Finance Tracker demo that showcases Pattern Stack's capabilities.
