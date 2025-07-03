# Atoms - The Foundation Layer

Atoms are the bedrock of your application - shared utilities and infrastructure that everything else builds upon.

## What Are Atoms?

Think of atoms like the utilities in a city - power, water, roads. Every building (feature) needs them, but they don't belong to any specific building.

### Examples of Atoms

```
atoms/
├── database/
│   ├── __init__.py
│   ├── connection.py      # Database session management
│   └── base.py           # Base models and mixins
├── auth/
│   ├── __init__.py
│   ├── security.py       # Password hashing, JWT
│   └── permissions.py    # Permission decorators
├── events/
│   ├── __init__.py
│   ├── bus.py           # Event bus implementation
│   └── publishers.py    # Convenience publishers
├── integrations/
│   ├── __init__.py
│   ├── dbt_client.py    # External API clients
│   ├── stripe_client.py
│   └── redis_client.py
└── validators/
    ├── __init__.py
    └── common.py        # Email, URL validators
```

## Key Characteristics

### 1. No Business Logic
Atoms contain **zero** business logic. They're pure infrastructure.

```python
# ✅ GOOD - Generic utility
class DatabaseConnection:
    async def get_session(self):
        async with self.async_session() as session:
            yield session

# ❌ BAD - Business logic in atoms
class DatabaseConnection:
    async def get_active_users(self):  # This belongs in features!
        # ...
```

### 2. Used Everywhere
If multiple features need it, it probably belongs in atoms.

```python
# atoms/validators/common.py
def validate_email(email: str) -> bool:
    """Used by user, organization, and invitation features."""
    return bool(email_regex.match(email))
```

### 3. Stable Interfaces
Atoms change rarely. When they do, it affects everything.

```python
# atoms/events/publishers.py
async def publish_event(event_type: str, data: dict):
    """This signature should rarely change."""
    # Implementation details hidden
```

## Common Atom Types

### Database Configuration
```python
# atoms/database/connection.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

class Database:
    def __init__(self, database_url: str):
        self.engine = create_async_engine(database_url)
        self.async_session = sessionmaker(
            self.engine, 
            class_=AsyncSession,
            expire_on_commit=False
        )
```

### Authentication
```python
# atoms/auth/security.py
from passlib.context import CryptContext
import jwt

pwd_context = CryptContext(schemes=["bcrypt"])

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict) -> str:
    # JWT creation logic
```

### Event System (Global Pattern)
```python
# atoms/events/publishers.py
# Global convenience publishers - no injection needed
async def publish_user_created(user_id: UUID, email: str):
    await _event_bus.publish(Event(
        type="user.created",
        data={"user_id": str(user_id), "email": email}
    ))
```

### External Integrations
```python
# atoms/integrations/stripe_client.py
import stripe

class StripeClient:
    def __init__(self, api_key: str):
        stripe.api_key = api_key
    
    async def create_customer(self, email: str):
        # Stripe-specific logic
```

## Design Principles

### 1. Configuration Over Code
```python
# atoms/config.py
from pydantic import BaseSettings

class Settings(BaseSettings):
    database_url: str
    redis_url: str
    jwt_secret: str
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### 2. Singleton When Appropriate
```python
# atoms/cache/redis.py
from functools import lru_cache

@lru_cache()
def get_redis_client():
    """Single Redis client for the application."""
    return Redis.from_url(settings.redis_url)
```

### 3. Abstract External Services
```python
# atoms/integrations/base.py
class ExternalAPIClient(ABC):
    """Base class for all external API clients."""
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Every external service should be health-checkable."""
```

## What Doesn't Belong in Atoms?

### ❌ Business Rules
```python
# This belongs in features/users/service.py, not atoms!
def can_user_create_project(user: User) -> bool:
    return user.subscription_level >= SubscriptionLevel.PRO
```

### ❌ Feature-Specific Validation
```python
# This belongs in features/invoices/validators.py
def validate_invoice_number(number: str) -> bool:
    return number.startswith("INV-")
```

### ❌ Data Models
```python
# This belongs in features/users/models.py
class User(Base):
    __tablename__ = "users"
    id = Column(UUID, primary_key=True)
```

## Evolution and Extraction

When you extract microservices, atoms often become:
1. **Shared packages** - Published internally for all services
2. **Service mesh features** - Handled by infrastructure
3. **External services** - Dedicated auth service, event bus, etc.

## Best Practices

1. **Keep interfaces minimal** - Fewer parameters = more reusable
2. **Document thoroughly** - Atoms are used everywhere
3. **Version carefully** - Changes affect all features
4. **Test exhaustively** - Bugs in atoms affect everything
5. **Avoid feature coupling** - Atoms shouldn't know about features

## Example: Global Event Publishers

Here's our pragmatic approach to events:

```python
# atoms/events/__init__.py
from .publishers import (
    publish_user_created,
    publish_user_updated,
    publish_order_placed,
    # ... all your event publishers
)

# atoms/events/publishers.py
async def publish_user_created(user_id: UUID, email: str, org_id: UUID):
    """
    Global publisher - no injection needed.
    Used by any service that creates users.
    """
    await _global_event_bus.publish(
        Event(
            type="user.created",
            source="user_service",
            data={
                "user_id": str(user_id),
                "email": email,
                "organization_id": str(org_id)
            }
        )
    )
```

Usage is dead simple:
```python
# In any feature service
from app.atoms.events import publish_user_created

async def create_user(self, data: UserCreate):
    user = User(**data.dict())
    # ... save user ...
    
    # Just call the global publisher
    await publish_user_created(user.id, user.email, user.org_id)
```

## Summary

Atoms are your foundation. Keep them:
- **Generic** - No business logic
- **Stable** - Rarely changing interfaces  
- **Reusable** - Used by multiple features
- **Well-tested** - They affect everything

Next: [Features - The Domain Layer →](./02-FEATURES.md)