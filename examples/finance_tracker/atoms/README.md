# Finance Tracker Atoms Layer

This directory contains domain-agnostic utilities and infrastructure specific to the Finance Tracker application, following Pattern Stack's Atomic Architecture.

## Exception Hierarchy

The exception hierarchy provides a clean mapping from business errors to HTTP status codes, integrating seamlessly with Pattern Stack's API exception framework.

### Available Exceptions

#### `FinanceTrackerError` (Base)
Base exception for all Finance Tracker operations. Use this to catch any finance tracker-specific error.

```python
from examples.finance_tracker.atoms import FinanceTrackerError

try:
    # Some finance tracker operation
    ...
except FinanceTrackerError as e:
    # Handle any finance tracker error
    logger.error(f"Finance tracker error: {e.message}", extra=e.details)
```

#### `NotFoundError` (404)
Raised when a requested resource cannot be found.

```python
from examples.finance_tracker.atoms import NotFoundError

# In a service method
account = db.query(Account).filter_by(id=account_id).first()
if not account:
    raise NotFoundError(
        message=f"Account with ID {account_id} not found",
        details={"account_id": str(account_id)}
    )
```

#### `ValidationError` (400)
Raised when input validation fails.

```python
from examples.finance_tracker.atoms import ValidationError

# In a service method
if amount <= 0:
    raise ValidationError(
        message="Transaction amount must be positive",
        details={"amount": amount, "field": "amount"}
    )
```

#### `BusinessRuleError` (422)
Raised when business logic rules are violated.

```python
from examples.finance_tracker.atoms import BusinessRuleError

# In a service or molecule method
if account.balance < transaction.amount:
    raise BusinessRuleError(
        message="Insufficient funds for transaction",
        details={
            "available_balance": account.balance,
            "transaction_amount": transaction.amount,
            "account_id": str(account.id)
        }
    )
```

#### `AuthorizationError` (403)
Raised when authorization checks fail.

```python
from examples.finance_tracker.atoms import AuthorizationError

# In a molecule or router
if not user_has_access_to_household(user_id, household_id):
    raise AuthorizationError(
        message="User does not have access to this household",
        details={
            "user_id": str(user_id),
            "household_id": str(household_id),
            "required_role": "member"
        }
    )
```

### HTTP Status Code Mapping

| Exception           | HTTP Status | Code                    | Use Case                           |
|---------------------|-------------|-------------------------|------------------------------------|
| `NotFoundError`     | 404         | `NOT_FOUND`             | Resource doesn't exist             |
| `ValidationError`   | 400         | `BAD_REQUEST`           | Invalid input format/type          |
| `BusinessRuleError` | 422         | `UNPROCESSABLE_ENTITY`  | Valid input, invalid business rule |
| `AuthorizationError`| 403         | `FORBIDDEN`             | User lacks permission              |

### Best Practices

1. **Use specific exceptions**: Choose the most specific exception type for your error condition
2. **Include details**: Always provide contextual information in the `details` dictionary
3. **Clear messages**: Write user-friendly error messages that explain what went wrong
4. **Consistent handling**: Catch `FinanceTrackerError` at the organism layer to ensure consistent error responses

### Integration with FastAPI

These exceptions integrate automatically with Pattern Stack's FastAPI error handling:

```python
from fastapi import APIRouter
from examples.finance_tracker.atoms import NotFoundError
from examples.finance_tracker.features.accounts.service import AccountService

router = APIRouter()

@router.get("/accounts/{account_id}")
async def get_account(account_id: UUID):
    # NotFoundError will automatically be converted to HTTP 404
    account = await AccountService.get_by_id(account_id)
    if not account:
        raise NotFoundError(
            message="Account not found",
            details={"account_id": str(account_id)}
        )
    return account
```

The exception will be automatically converted to a proper HTTP response:

```json
{
  "error": {
    "message": "Account not found",
    "code": "NOT_FOUND",
    "status_code": 404,
    "details": {
      "account_id": "123e4567-e89b-12d3-a456-426614174000"
    }
  }
}
```
