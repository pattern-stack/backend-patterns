# Enhancement: Update Finance Tracker Example

## Metadata
- **Issue**: `BE-133`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-10
- **Session**: `2025-11-10_generate-spec_be-133_fa4ff0`
- **Parent Epic**: BE-128 (Enhanced API Facade Pattern with Permission Filtering)

## Issue Context

### Problem Statement
The Pattern Stack framework is adding a new API facade pattern with permission-based field filtering (SchemaBasedAPIBase). This pattern needs to be demonstrated in a real-world example so developers can understand how to use it. Currently, the finance_tracker example application does not showcase this pattern, leaving developers without a concrete reference implementation.

### Solution Approach
Add a complete example implementation of the SchemaBasedAPIBase pattern to the finance_tracker example application, demonstrating:
1. Three-tier permission schemas (Public/Owner/Admin) for the Transaction entity
2. An API facade class that handles permission-based field filtering
3. FastAPI router integration using dependency injection
4. Comprehensive tests showing different permission levels in action

### Success Criteria
- Example schemas defined with clear permission levels (Public/Owner/Admin)
- TransactionAPI facade implementing SchemaBasedAPIBase
- Updated transactions router using the new API facade pattern
- Tests demonstrating permission-based field filtering
- Documentation explaining the pattern
- All tests pass with 80%+ coverage
- Follows finance_tracker architecture conventions

## Codebase Analysis

### Relevant Patterns

**1. Finance Tracker Architecture**
- Uses Atomic Architecture v2.1 layering
- Current transaction implementation has:
  - `features/transactions/models.py` - Transaction model (EventPattern)
  - `features/transactions/schemas/output.py` - TransactionResponse schema
  - `features/transactions/service.py` - TransactionService (data operations)
  - `organisms/api/routers/transactions.py` - Existing router with basic CRUD

**2. Existing Router Pattern**
All finance_tracker routers follow this pattern:
- Import service from features layer
- Import DatabaseSession dependency
- Instantiate service at module level: `service = ServiceClass()`
- Use service methods in route handlers
- Return Pydantic response schemas

**3. Testing Pattern**
Tests are organized by layer:
- `examples/finance_tracker/__tests__/features/` - Feature tests
- Use `@pytest.mark.unit` and `@pytest.mark.integration` markers
- Fixtures in `conftest.py` files
- Comprehensive coverage of model properties, service methods, validation

**4. Transaction Model**
The Transaction model uses EventPattern and has:
- Core fields: account_id, amount, description, transaction_date
- Optional: subcategory_id, assigned_users
- State machine: pending → active
- Computed properties: is_pending, is_active, needs_categorization
- Generated reference numbers with "TXN-" prefix

### Similar Implementations

**Accounts Router** (`examples/finance_tracker/organisms/api/routers/accounts.py`):
```python
from examples.finance_tracker.features.accounts import (
    AccountCreate,
    AccountResponse,
    AccountService,
    AccountUpdate,
)
from pattern_stack.organisms.api.dependencies.database import DatabaseSession

router = APIRouter()
service = AccountService()

@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: UUID,
    db: DatabaseSession,
) -> AccountResponse:
    result = await service.get(db, account_id)
    if not result:
        raise NotFoundError(message="Account not found")
    return result
```

This pattern will be **extended** with the API facade layer for permission filtering.

### Architectural Constraints

**1. Import Rules (Atomic Architecture)**
- Molecules (apis/) can import from: atoms, features
- Organisms (api/routers/) can import from: all layers
- Must follow unidirectional dependencies

**2. Framework Dependencies**
- SchemaBasedAPIBase will be in `pattern_stack/molecules/apis/base.py` (BE-131)
- create_api_dependency will be in `pattern_stack/organisms/api/dependencies/apis.py` (BE-132)
- These are sibling issues in the same epic (BE-128)

**3. Finance Tracker Conventions**
- No breaking changes to existing router functionality
- Additive enhancements only
- Maintain 80%+ test coverage
- Follow existing service instantiation pattern

## Implementation Plan

### Phase 1: Create Permission-Based Schemas

**Why**: Define three views of Transaction data with different field visibility levels based on viewer permissions.

**Tasks**:
1. Create transaction_schemas.py with three Pydantic schemas
   - File: `examples/finance_tracker/molecules/apis/transaction_schemas.py` (NEW)
   - Action: Define TransactionPublic, TransactionOwner, TransactionAdmin
   - Pattern: Use Pydantic BaseModel with from_attributes config
   - Inheritance: Owner extends Public, Admin extends Owner

**Details**:
- **TransactionPublic**: Minimal fields for any authenticated user
  - id, reference_number, amount, transaction_date, description
  - State information (state, is_pending, is_active)
- **TransactionOwner**: Adds account/ownership context
  - Inherits TransactionPublic
  - Adds: account_id, subcategory_id, assigned_users, needs_categorization
- **TransactionAdmin**: Adds audit/system fields
  - Inherits TransactionOwner
  - Adds: created_at, updated_at

### Phase 2: Create Transaction API Facade

**Why**: Implement the permission filtering logic that determines which schema to use based on viewer permissions.

**Tasks**:
1. Create TransactionAPI facade class
   - File: `examples/finance_tracker/molecules/apis/transaction_api.py` (NEW)
   - Action: Implement SchemaBasedAPIBase for Transaction
   - Pattern: Define public_schema, owner_schema, admin_schema class attributes
   - Implement: _is_owner() method checking account ownership

**Details**:
- Import Transaction model from features
- Import schemas from transaction_schemas.py
- Import SchemaBasedAPIBase from pattern_stack.molecules.apis
- Override _is_owner() to check: resource.account.user_id == viewer.id
  - Note: Requires Account relationship and User model (may need fixture data)

### Phase 3: Update Molecules Layer Structure

**Why**: Ensure the molecules/apis/ directory is properly initialized for imports.

**Tasks**:
1. Create/update __init__.py files
   - File: `examples/finance_tracker/molecules/__init__.py`
   - Action: Ensure exists (may already exist, verify)
2. Create apis package init
   - File: `examples/finance_tracker/molecules/apis/__init__.py` (NEW)
   - Action: Export TransactionAPI and schemas
   - Pattern: Standard __all__ exports

### Phase 4: Integrate into Router (Demonstrate Pattern)

**Why**: Show developers how to use the API facade with dependency injection in real FastAPI routes.

**Tasks**:
1. Update transactions router to use API facade
   - File: `examples/finance_tracker/organisms/api/routers/transactions.py`
   - Action: Add optional integration alongside existing pattern
   - Pattern: Create new route demonstrating facade, keep existing routes

**Details**:
- Import create_api_dependency from pattern_stack.organisms.api.dependencies
- Import TransactionAPI from finance_tracker.molecules.apis
- Create dependency: `get_transaction_api = create_api_dependency(TransactionAPI)`
- Add new route: `GET /transactions/{id}/with-permissions`
  - Demonstrates permission-aware serialization
  - Uses current_user dependency (may need to create stub)
  - Calls `transaction_api.serialize_with_permissions(transaction, current_user)`

**Note**: The original routes remain unchanged to avoid breaking changes. The new route demonstrates the pattern.

### Phase 5: Create Test Suite

**Why**: Validate the permission filtering works correctly and provide usage examples.

**Tasks**:
1. Create schema tests
   - File: `examples/finance_tracker/__tests__/molecules/apis/test_transaction_schemas.py` (NEW)
   - Action: Test schema inheritance and field presence
   - Pattern: Unit tests with @pytest.mark.unit

2. Create API facade tests
   - File: `examples/finance_tracker/__tests__/molecules/apis/test_transaction_api.py` (NEW)
   - Action: Test permission logic and serialization
   - Pattern: Integration tests with fixtures

3. Create conftest with fixtures
   - File: `examples/finance_tracker/__tests__/molecules/apis/conftest.py` (NEW)
   - Action: Create test fixtures (transaction, users with different roles)
   - Pattern: Follow features/*/conftest.py pattern

**Test Cases**:
- Schema validation (TransactionPublic has correct fields)
- Schema inheritance (TransactionOwner includes Public fields)
- Admin can see all fields
- Owner can see ownership fields but not admin fields
- Public viewer sees only public fields
- List serialization works with mixed permissions

### Phase 6: Add Documentation

**Why**: Help developers understand when and how to use this pattern.

**Tasks**:
1. Add comprehensive docstrings
   - Files: All new files (schemas, API facade, tests)
   - Action: Document purpose, usage, examples
   - Pattern: Google-style docstrings

2. Optional: Add README section
   - File: `examples/finance_tracker/README.md` (UPDATE)
   - Action: Add section on API facade pattern
   - Pattern: Code examples with explanation

## Detailed Task Breakdown

### Task 1: Create TransactionPublic Schema

**File**: `examples/finance_tracker/molecules/apis/transaction_schemas.py`

**Action**: Create base public schema with minimal fields

**Implementation Guidance**:
```python
"""Permission-based schemas for Transaction API responses.

Demonstrates the API facade pattern with three permission levels:
- Public: Minimal transaction info for any authenticated user
- Owner: Additional account/categorization info for account owners
- Admin: Full audit trail and system fields
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from datetime import date, datetime
    from decimal import Decimal
    from uuid import UUID


class TransactionPublic(BaseModel):
    """Public view of transaction - minimal info for any authenticated user.

    Fields visible to any authenticated user who can see this transaction.
    Includes only basic transaction details without sensitive account information.
    """

    model_config = ConfigDict(from_attributes=True)

    # Identity
    id: UUID
    reference_number: str

    # Transaction details
    amount: Decimal
    transaction_date: date
    description: str

    # State
    state: str
    is_pending: bool
    is_active: bool
```

**Reference**: Similar to features/transactions/schemas/output.py:TransactionResponse

**Tests**: Validate schema can be instantiated from Transaction model

### Task 2: Create TransactionOwner Schema

**File**: `examples/finance_tracker/molecules/apis/transaction_schemas.py` (same file)

**Action**: Extend Public schema with ownership context

**Implementation Guidance**:
```python
class TransactionOwner(TransactionPublic):
    """Owner view - includes account and categorization info.

    Fields visible to users who own the account this transaction belongs to.
    Adds account relationship, categorization, and assignment details.
    """

    # Account context
    account_id: UUID
    subcategory_id: UUID | None

    # Assignment and categorization
    assigned_users: list[str]  # List of UUID strings
    needs_categorization: bool
```

**Reference**: Inherits from TransactionPublic, adds fields from TransactionResponse

**Tests**: Verify inheritance and additional fields

### Task 3: Create TransactionAdmin Schema

**File**: `examples/finance_tracker/molecules/apis/transaction_schemas.py` (same file)

**Action**: Extend Owner schema with audit fields

**Implementation Guidance**:
```python
class TransactionAdmin(TransactionOwner):
    """Admin view - includes full audit trail.

    Fields visible only to administrators.
    Adds complete audit information including timestamps.
    """

    # Audit fields
    created_at: datetime
    updated_at: datetime | None
```

**Reference**: Includes all fields from TransactionResponse

**Tests**: Verify full field set available

### Task 4: Create TransactionAPI Facade

**File**: `examples/finance_tracker/molecules/apis/transaction_api.py`

**Action**: Implement API facade with permission checking

**Implementation Guidance**:
```python
"""Transaction API facade with permission-based field filtering.

Demonstrates using SchemaBasedAPIBase to automatically filter response
fields based on viewer permissions (public/owner/admin).
"""

from pattern_stack.molecules.apis import SchemaBasedAPIBase

from examples.finance_tracker.features.transactions.models import Transaction
from examples.finance_tracker.molecules.apis.transaction_schemas import (
    TransactionAdmin,
    TransactionOwner,
    TransactionPublic,
)


class TransactionAPI(
    SchemaBasedAPIBase[
        Transaction,
        TransactionPublic,
        TransactionOwner,
        TransactionAdmin
    ]
):
    """API facade for Transaction with permission-based field filtering.

    Automatically selects the appropriate response schema based on:
    - Admin: Can see all fields including audit trail
    - Owner: Can see account and categorization info
    - Public: Can see only basic transaction details

    Usage:
        transaction_api = TransactionAPI()
        data = transaction_api.serialize_with_permissions(
            transaction, current_user
        )
        # Returns dict with fields filtered by permission level
    """

    # Schema configuration
    public_schema = TransactionPublic
    owner_schema = TransactionOwner
    admin_schema = TransactionAdmin

    def _is_owner(self, viewer, resource: Transaction) -> bool:
        """Check if viewer owns the account this transaction belongs to.

        Args:
            viewer: User object with id attribute
            resource: Transaction instance

        Returns:
            True if viewer owns the transaction's account

        Note:
            This requires Transaction.account relationship to be loaded.
            In production, you'd query the account ownership separately.
            For this example, we assume the relationship is available.
        """
        # TODO: In production, implement proper ownership checking
        # For now, return False to demonstrate public/admin distinction
        # When account relationship is available:
        # return resource.account.user_id == viewer.id
        return False
```

**Reference**: Based on BE-131 SchemaBasedAPIBase pattern

**Tests**: Test schema selection for different viewer types

### Task 5: Create API Package __init__.py

**File**: `examples/finance_tracker/molecules/apis/__init__.py`

**Action**: Export public API of the apis package

**Implementation Guidance**:
```python
"""API facades for finance tracker entities.

Provides permission-aware interfaces to domain entities with
automatic field filtering based on viewer permissions.
"""

from examples.finance_tracker.molecules.apis.transaction_api import TransactionAPI
from examples.finance_tracker.molecules.apis.transaction_schemas import (
    TransactionAdmin,
    TransactionOwner,
    TransactionPublic,
)

__all__ = [
    "TransactionAPI",
    "TransactionPublic",
    "TransactionOwner",
    "TransactionAdmin",
]
```

**Pattern**: Standard package exports

**Tests**: Import validation tests

### Task 6: Add Example Route to Transactions Router

**File**: `examples/finance_tracker/organisms/api/routers/transactions.py`

**Action**: Add new route demonstrating API facade pattern

**Implementation Guidance**:
```python
# Add these imports at the top (after existing imports)
from examples.finance_tracker.molecules.apis import TransactionAPI
from pattern_stack.organisms.api.dependencies import create_api_dependency

# Create API dependency (after service instantiation)
get_transaction_api = create_api_dependency(TransactionAPI)

# Add new route (at the end of file, before existing routes if possible)
@router.get("/{transaction_id}/with-permissions", response_model=dict)
async def get_transaction_with_permissions(
    transaction_id: UUID,
    db: DatabaseSession,
    transaction_api: TransactionAPI = Depends(get_transaction_api),
) -> dict:
    """Get transaction with permission-based field filtering.

    **Demonstrates API Facade Pattern**

    This endpoint shows how the API facade pattern automatically filters
    response fields based on viewer permissions:

    - Public users: See basic transaction info only
    - Account owners: See account context and categorization
    - Admins: See full audit trail

    For demonstration purposes, this endpoint uses a stub user. In production:
    - Add authentication (current_user dependency)
    - Implement proper ownership checking
    - Use real permission roles

    Returns:
        dict: Transaction data with fields filtered by permission level
    """
    from examples.finance_tracker.features.transactions import TransactionService

    service = TransactionService()
    transaction = await service.get(db, transaction_id)

    if not transaction:
        raise NotFoundError(message="Transaction not found")

    # TODO: Replace with real current_user from authentication
    # For demonstration, create a stub public viewer
    class StubUser:
        id = None
        is_superuser = False

    stub_user = StubUser()

    return transaction_api.serialize_with_permissions(transaction, stub_user)
```

**Reference**: Keep existing routes unchanged for backward compatibility

**Tests**: Integration test of the new route

### Task 7: Create Schema Tests

**File**: `examples/finance_tracker/__tests__/molecules/apis/test_transaction_schemas.py`

**Action**: Test schema structure and validation

**Implementation Guidance**:
```python
"""Tests for transaction permission-based schemas."""

import pytest
from decimal import Decimal
from datetime import date, datetime
from uuid import uuid4

from examples.finance_tracker.molecules.apis.transaction_schemas import (
    TransactionPublic,
    TransactionOwner,
    TransactionAdmin,
)


class TestTransactionPublicSchema:
    """Test TransactionPublic schema."""

    @pytest.mark.unit
    def test_public_schema_has_minimal_fields(self):
        """Public schema should have only basic transaction fields."""
        data = TransactionPublic(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="active",
            is_pending=False,
            is_active=True,
        )

        assert data.id is not None
        assert data.amount == Decimal("100.50")
        assert data.reference_number == "TXN-2025-00001"

        # Should not have owner/admin fields
        assert not hasattr(data, "account_id")
        assert not hasattr(data, "created_at")

    @pytest.mark.unit
    def test_public_schema_from_attributes(self):
        """Public schema should support from_attributes mode."""
        # This will be tested with actual Transaction instance in integration tests
        assert TransactionPublic.model_config["from_attributes"] is True


class TestTransactionOwnerSchema:
    """Test TransactionOwner schema."""

    @pytest.mark.unit
    def test_owner_schema_extends_public(self):
        """Owner schema should include all public fields plus ownership info."""
        data = TransactionOwner(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="active",
            is_pending=False,
            is_active=True,
            # Owner-specific fields
            account_id=uuid4(),
            subcategory_id=uuid4(),
            assigned_users=["user-id-1", "user-id-2"],
            needs_categorization=False,
        )

        # Has public fields
        assert data.amount == Decimal("100.50")

        # Has owner fields
        assert data.account_id is not None
        assert len(data.assigned_users) == 2

        # Still no admin fields
        assert not hasattr(data, "created_at")


class TestTransactionAdminSchema:
    """Test TransactionAdmin schema."""

    @pytest.mark.unit
    def test_admin_schema_has_all_fields(self):
        """Admin schema should include all fields including audit trail."""
        data = TransactionAdmin(
            id=uuid4(),
            reference_number="TXN-2025-00001",
            amount=Decimal("100.50"),
            transaction_date=date(2025, 1, 15),
            description="Test transaction",
            state="active",
            is_pending=False,
            is_active=True,
            account_id=uuid4(),
            subcategory_id=None,
            assigned_users=[],
            needs_categorization=True,
            # Admin-specific fields
            created_at=datetime(2025, 1, 15, 10, 30),
            updated_at=None,
        )

        # Has public fields
        assert data.amount == Decimal("100.50")

        # Has owner fields
        assert data.account_id is not None

        # Has admin fields
        assert data.created_at is not None
        assert isinstance(data.created_at, datetime)
```

**Pattern**: Based on features/accounts/test_account.py

**Tests**: Run with `pytest -v -m unit`

### Task 8: Create API Facade Tests

**File**: `examples/finance_tracker/__tests__/molecules/apis/test_transaction_api.py`

**Action**: Test permission logic and serialization

**Implementation Guidance**:
```python
"""Tests for TransactionAPI facade."""

import pytest
from decimal import Decimal

from examples.finance_tracker.molecules.apis import (
    TransactionAPI,
    TransactionPublic,
    TransactionOwner,
    TransactionAdmin,
)


class StubTransaction:
    """Stub Transaction for testing."""
    def __init__(self):
        from uuid import uuid4
        from datetime import date, datetime

        self.id = uuid4()
        self.reference_number = "TXN-2025-00001"
        self.amount = Decimal("100.50")
        self.transaction_date = date(2025, 1, 15)
        self.description = "Test transaction"
        self.state = "active"
        self.is_pending = False
        self.is_active = True
        self.account_id = uuid4()
        self.subcategory_id = None
        self.assigned_users = []
        self.needs_categorization = True
        self.created_at = datetime(2025, 1, 15, 10, 30)
        self.updated_at = None


class StubPublicUser:
    """Stub user with no special permissions."""
    id = None
    is_superuser = False


class StubAdminUser:
    """Stub admin user."""
    id = None
    is_superuser = True


class TestTransactionAPI:
    """Test TransactionAPI permission logic."""

    @pytest.mark.unit
    def test_public_viewer_gets_public_schema(self):
        """Public viewer should get TransactionPublic schema."""
        api = TransactionAPI()
        transaction = StubTransaction()
        user = StubPublicUser()

        schema_class = api.get_response_schema(user, transaction)
        assert schema_class == TransactionPublic

    @pytest.mark.unit
    def test_admin_gets_admin_schema(self):
        """Admin should get TransactionAdmin schema."""
        api = TransactionAPI()
        transaction = StubTransaction()
        admin = StubAdminUser()

        schema_class = api.get_response_schema(admin, transaction)
        assert schema_class == TransactionAdmin

    @pytest.mark.unit
    def test_serialize_with_public_permissions(self):
        """Serialization with public user should filter to public fields."""
        api = TransactionAPI()
        transaction = StubTransaction()
        user = StubPublicUser()

        data = api.serialize_with_permissions(transaction, user)

        # Has public fields
        assert "id" in data
        assert "amount" in data
        assert "reference_number" in data

        # No owner/admin fields
        assert "account_id" not in data
        assert "created_at" not in data

    @pytest.mark.unit
    def test_serialize_with_admin_permissions(self):
        """Serialization with admin should include all fields."""
        api = TransactionAPI()
        transaction = StubTransaction()
        admin = StubAdminUser()

        data = api.serialize_with_permissions(transaction, admin)

        # Has all fields
        assert "id" in data
        assert "amount" in data
        assert "account_id" in data
        assert "created_at" in data

    @pytest.mark.unit
    def test_serialize_list_with_permissions(self):
        """List serialization should work correctly."""
        api = TransactionAPI()
        transactions = [StubTransaction(), StubTransaction()]
        user = StubPublicUser()

        data_list = api.serialize_list_with_permissions(transactions, user)

        assert len(data_list) == 2
        assert all("id" in item for item in data_list)
        assert all("account_id" not in item for item in data_list)
```

**Pattern**: Unit tests with stub objects

**Tests**: Run with `pytest -v -m unit`

### Task 9: Create Integration Test

**File**: `examples/finance_tracker/__tests__/molecules/apis/test_transaction_api_integration.py`

**Action**: Test with real Transaction model and database

**Implementation Guidance**:
```python
"""Integration tests for TransactionAPI with real database."""

import pytest
from decimal import Decimal

from examples.finance_tracker.features.transactions.models import Transaction
from examples.finance_tracker.molecules.apis import TransactionAPI


class StubPublicUser:
    """Stub user with no special permissions."""
    id = None
    is_superuser = False


class StubAdminUser:
    """Stub admin user."""
    id = None
    is_superuser = True


@pytest.mark.integration
async def test_transaction_api_with_real_model(db, test_household, test_account):
    """Test API facade with real Transaction model."""
    # Create a transaction
    transaction = Transaction(
        account_id=test_account.id,
        amount=Decimal("250.00"),
        description="Integration test transaction",
        transaction_date="2025-01-15",
        state="active",
    )
    db.add(transaction)
    await db.commit()
    await db.refresh(transaction)

    # Test with public user
    api = TransactionAPI()
    public_user = StubPublicUser()

    public_data = api.serialize_with_permissions(transaction, public_user)

    # Verify public fields present
    assert "id" in public_data
    assert "amount" in public_data
    assert public_data["amount"] == "250.00"  # Serialized as string

    # Verify owner/admin fields absent
    assert "account_id" not in public_data
    assert "created_at" not in public_data

    # Test with admin
    admin_user = StubAdminUser()
    admin_data = api.serialize_with_permissions(transaction, admin_user)

    # Verify all fields present
    assert "id" in admin_data
    assert "account_id" in admin_data
    assert "created_at" in admin_data
```

**Reference**: Uses fixtures from features/accounts/conftest.py (test_household, test_account)

**Tests**: Run with `pytest -v -m integration`

### Task 10: Create Test Fixtures

**File**: `examples/finance_tracker/__tests__/molecules/apis/conftest.py`

**Action**: Define reusable test fixtures

**Implementation Guidance**:
```python
"""Fixtures for molecules/apis tests."""

import pytest


@pytest.fixture
def stub_public_user():
    """Create a stub public user for testing."""
    class StubPublicUser:
        id = None
        is_superuser = False

    return StubPublicUser()


@pytest.fixture
def stub_admin_user():
    """Create a stub admin user for testing."""
    class StubAdminUser:
        id = None
        is_superuser = True

    return StubAdminUser()
```

**Pattern**: Minimal fixtures, reuse household/account fixtures from features layer

**Tests**: Use in test files with pytest fixture injection

## File Changes

### Files to Create

#### `examples/finance_tracker/molecules/apis/transaction_schemas.py`
**Why**: Define permission-based response schemas

**Structure**:
- TransactionPublic (base schema)
- TransactionOwner (extends Public)
- TransactionAdmin (extends Owner)
- All use Pydantic BaseModel with from_attributes=True

**Lines**: ~100
**Complexity**: Low

#### `examples/finance_tracker/molecules/apis/transaction_api.py`
**Why**: Implement API facade with permission logic

**Structure**:
- TransactionAPI class
- Inherits from SchemaBasedAPIBase
- Defines schema mappings
- Implements _is_owner() method

**Lines**: ~60
**Complexity**: Medium

#### `examples/finance_tracker/molecules/apis/__init__.py`
**Why**: Package initialization and exports

**Structure**:
- Import and export API and schemas
- __all__ declaration

**Lines**: ~20
**Complexity**: Low

#### `examples/finance_tracker/__tests__/molecules/__init__.py`
**Why**: Test package initialization

**Structure**: Empty __init__.py

**Lines**: 0
**Complexity**: Low

#### `examples/finance_tracker/__tests__/molecules/apis/__init__.py`
**Why**: Test subpackage initialization

**Structure**: Empty __init__.py

**Lines**: 0
**Complexity**: Low

#### `examples/finance_tracker/__tests__/molecules/apis/conftest.py`
**Why**: Test fixtures

**Structure**:
- stub_public_user fixture
- stub_admin_user fixture

**Lines**: ~25
**Complexity**: Low

#### `examples/finance_tracker/__tests__/molecules/apis/test_transaction_schemas.py`
**Why**: Test schema definitions

**Structure**:
- TestTransactionPublicSchema
- TestTransactionOwnerSchema
- TestTransactionAdminSchema

**Lines**: ~120
**Complexity**: Low

#### `examples/finance_tracker/__tests__/molecules/apis/test_transaction_api.py`
**Why**: Test API facade logic

**Structure**:
- Stub classes for testing
- TestTransactionAPI with permission tests

**Lines**: ~150
**Complexity**: Medium

#### `examples/finance_tracker/__tests__/molecules/apis/test_transaction_api_integration.py`
**Why**: Integration test with real models

**Structure**:
- Integration test with database
- Uses real Transaction model

**Lines**: ~70
**Complexity**: Medium

### Files to Modify

#### `examples/finance_tracker/organisms/api/routers/transactions.py`
**Why**: Add example route demonstrating API facade

**Changes**:
- Add import for TransactionAPI
- Add import for create_api_dependency
- Create get_transaction_api dependency
- Add new route: GET /{transaction_id}/with-permissions

**Lines affected**: +40 lines added
**Complexity**: Low

**Note**: All existing routes remain unchanged for backward compatibility.

#### `examples/finance_tracker/README.md` (Optional)
**Why**: Document the new pattern

**Changes**:
- Add section on API Facade Pattern
- Include code example
- Link to relevant files

**Lines affected**: +30 lines
**Complexity**: Low

## Testing Strategy

### Unit Tests

**File**: `test_transaction_schemas.py`

**Test Cases**:
1. **Public schema has correct fields**
   - Setup: Create TransactionPublic instance with minimal data
   - Action: Validate fields present
   - Assert: Only public fields exist, no owner/admin fields

2. **Owner schema extends public schema**
   - Setup: Create TransactionOwner instance
   - Action: Validate fields present
   - Assert: Public + owner fields exist, no admin fields

3. **Admin schema has all fields**
   - Setup: Create TransactionAdmin instance
   - Action: Validate all fields
   - Assert: Public + owner + admin fields all present

**File**: `test_transaction_api.py`

**Test Cases**:
1. **Public viewer gets public schema**
   - Setup: Create StubTransaction and StubPublicUser
   - Action: Call get_response_schema()
   - Assert: Returns TransactionPublic class

2. **Admin gets admin schema**
   - Setup: Create StubTransaction and StubAdminUser
   - Action: Call get_response_schema()
   - Assert: Returns TransactionAdmin class

3. **Serialize with public permissions**
   - Setup: Create transaction and public user
   - Action: Call serialize_with_permissions()
   - Assert: Result has public fields only

4. **Serialize with admin permissions**
   - Setup: Create transaction and admin user
   - Action: Call serialize_with_permissions()
   - Assert: Result has all fields

5. **List serialization**
   - Setup: Create list of transactions
   - Action: Call serialize_list_with_permissions()
   - Assert: All items filtered correctly

### Integration Tests

**File**: `test_transaction_api_integration.py`

**Test Cases**:
1. **API facade with real Transaction model**
   - Setup: Create Transaction in database
   - Action: Serialize with different users
   - Assert: Field filtering works correctly
   - Verify: Database models work with from_attributes

2. **Performance with large lists** (optional)
   - Setup: Create 100 transactions
   - Action: Serialize list
   - Assert: Completes in reasonable time

### Edge Cases

1. **Transaction with null optional fields**
   - Scenario: Transaction with subcategory_id=None
   - Expected: Serialization handles None correctly
   - Test: Verify in integration test

2. **Missing account relationship**
   - Scenario: Transaction without loaded account
   - Expected: _is_owner() returns False gracefully
   - Test: Document in docstring, handle in production

## Dependencies

### Existing Dependencies Used
- `pydantic`: BaseModel for schemas
- `fastapi`: APIRouter, Depends for routing
- `pattern_stack.molecules.apis`: SchemaBasedAPIBase (from BE-131)
- `pattern_stack.organisms.api.dependencies`: create_api_dependency (from BE-132)

### New Dependencies Needed
None. All required functionality is provided by the framework components being added in sibling issues (BE-129, BE-130, BE-131, BE-132).

**Note**: This issue (BE-133) depends on:
- BE-131: Create Base API Facade Classes (must be done first)
- BE-132: Create FastAPI Dependency Helpers (must be done first)

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all tests
make test

# Run only new tests
pytest examples/finance_tracker/__tests__/molecules/apis/ -v

# Run with coverage
pytest examples/finance_tracker/__tests__/molecules/apis/ --cov=examples/finance_tracker/molecules/apis --cov-report=term-missing

# Run integration tests
pytest examples/finance_tracker/__tests__/molecules/apis/ -m integration -v

# Run unit tests only
pytest examples/finance_tracker/__tests__/molecules/apis/ -m unit -v

# Type checking
make typecheck

# Linting
make lint

# Architecture validation
make validate

# Full CI pipeline
make ci
```

All commands must pass with zero errors. Minimum 80% coverage required.

## Implementation Notes

### Important Gotchas

1. **Dependency Order**: This issue requires BE-131 and BE-132 to be completed first. The SchemaBasedAPIBase and create_api_dependency must exist.

2. **Account Relationship**: The _is_owner() method assumes Transaction.account relationship is available. In the demo implementation, we return False to show public/admin distinction. In production, implement proper ownership checking.

3. **Authentication Stub**: The new route uses a stub user for demonstration. In production, replace with real authentication (current_user dependency).

4. **Backward Compatibility**: The existing transactions router routes are NOT modified. The new route is additive only.

5. **Test Isolation**: Use stub classes for unit tests to avoid database dependencies. Use real models only in integration tests.

### Performance Considerations

- Schema selection is O(1) - simple attribute check
- Serialization uses Pydantic's optimized model_dump()
- List serialization is O(n) but could be optimized with batch processing
- For large lists (1000+ items), consider pagination

### Security Considerations

- Permission checks happen at serialization time
- No sensitive data should leak in Public schema
- Admin fields (audit trail) should only be visible to admins
- In production, implement proper authentication and authorization
- Consider field-level encryption for sensitive transaction data

### Future Enhancements

1. **Owner Permission**: Implement real ownership checking when Account relationships are properly configured
2. **Additional Schemas**: Add more permission levels (e.g., TransactionAuditor, TransactionReporter)
3. **Field-level Permissions**: Fine-grained control beyond schema-level filtering
4. **Caching**: Cache serialized responses for frequently accessed transactions
5. **Pagination Integration**: Combine with Pattern Stack pagination utilities
6. **GraphQL Support**: Extend pattern to GraphQL resolvers

## References

### Code References
- `examples/finance_tracker/features/transactions/models.py:19` - Transaction model definition
- `examples/finance_tracker/features/transactions/schemas/output.py:15` - TransactionResponse schema
- `examples/finance_tracker/organisms/api/routers/accounts.py:19` - Existing router pattern
- `examples/finance_tracker/__tests__/features/accounts/test_account.py:19` - Testing pattern
- `issue-plan-enhanced-api-facade-pattern.yaml:236` - SchemaBasedAPIBase spec
- `issue-plan-enhanced-api-facade-pattern.yaml:364` - create_api_dependency spec

### Documentation
- `CLAUDE.md` - Atomic Architecture and import rules
- `examples/finance_tracker/README.md` - Finance tracker architecture
- `docs/FIELD_ABSTRACTION.md` - Field abstraction pattern

### Parent Issue
- BE-128: Epic: Enhanced API Facade Pattern with Permission Filtering

### Sibling Issues
- BE-129: Create Field Visibility Abstraction (atoms layer)
- BE-130: Enhance Pagination Utilities (atoms layer)
- BE-131: Create Base API Facade Classes (molecules layer) **[DEPENDENCY]**
- BE-132: Create FastAPI Dependency Helpers (organisms layer) **[DEPENDENCY]**
- BE-134: Comprehensive Test Suite (framework tests)

## Estimated Effort

**Size**: Medium

**Breakdown**:
- Schemas (3 files): 1 hour
- API facade: 1 hour
- Router integration: 0.5 hours
- Tests (3 test files + fixtures): 2-3 hours
- Documentation: 0.5 hours

**Total**: 5-6 hours

**Complexity Factors**:
- Requires understanding of permission patterns
- Need to coordinate with framework components (BE-131, BE-132)
- Multiple layers touched (molecules, organisms, tests)
- Integration testing with database

**Skills Required**:
- Python/Pydantic
- FastAPI
- Pytest
- Atomic Architecture understanding

## Ready for Implementation

This spec is complete and ready for implementation via `/implement` workflow.

**Prerequisites**:
1. BE-131 (Create Base API Facade Classes) must be completed
2. BE-132 (Create FastAPI Dependency Helpers) must be completed
3. Framework molecules/apis and organisms/api/dependencies directories must exist

**Acceptance Criteria Checklist**:
- [ ] TransactionPublic schema created with minimal fields
- [ ] TransactionOwner schema extends Public with ownership fields
- [ ] TransactionAdmin schema extends Owner with audit fields
- [ ] TransactionAPI facade implements SchemaBasedAPIBase
- [ ] _is_owner() method implemented (stub for demo)
- [ ] molecules/apis/__init__.py exports created
- [ ] New route added to transactions router
- [ ] Schema unit tests passing
- [ ] API facade unit tests passing
- [ ] Integration test passing
- [ ] Test coverage ≥ 80%
- [ ] make typecheck passes
- [ ] make lint passes
- [ ] make validate passes
- [ ] make ci passes
- [ ] Documentation added

**Implementation Order**:
1. Create schemas (transaction_schemas.py)
2. Create API facade (transaction_api.py)
3. Create __init__.py
4. Update router
5. Create test fixtures
6. Create unit tests
7. Create integration test
8. Run validation commands
9. Update documentation
