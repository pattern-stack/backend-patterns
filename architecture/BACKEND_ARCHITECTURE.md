---
tags: [architecture, backend, structure]
aliases: ["Backend Architecture", "Architecture Plan"]
created: 2024-01-02
---

# Backend Architecture Structure

## Directory Organization

```
backend/
├── app/
│   ├── atoms/                    # Foundation Layer
│   │   ├── shared/              # Core utilities
│   │   │   ├── settings.py      # Configuration management
│   │   │   ├── events.py        # Global event system
│   │   │   ├── logging.py       # Logging setup
│   │   │   └── exceptions.py    # Custom exceptions
│   │   ├── data/                # Database utilities
│   │   │   ├── base.py          # SQLAlchemy base
│   │   │   ├── session.py       # Session management
│   │   │   ├── mixins.py        # Common mixins
│   │   │   └── filters.py       # Query filter utilities
│   │   ├── models/              # Shared models
│   │   │   ├── enums.py         # Application enums
│   │   │   └── types.py         # Custom types
│   │   ├── security/            # Auth & security
│   │   │   ├── auth.py          # Authentication
│   │   │   ├── permissions.py   # Permission system
│   │   │   └── tokens.py        # Token management
│   │   ├── validators/          # Input validators
│   │   │   ├── common.py        # Generic validators
│   │   │   └── sql.py           # SQL safety
│   │   └── integrations/        # External APIs
│   │       ├── base_client.py   # Base HTTP client
│   │       └── [service]/       # Service-specific clients
│   │
│   ├── features/                 # Domain Layer
│   │   └── {feature}/           # Feature module
│   │       ├── models.py        # SQLAlchemy models
│   │       ├── schemas/         # Pydantic schemas
│   │       │   ├── input.py     # Create, Update, Filter
│   │       │   ├── internal.py  # Database representation
│   │       │   ├── output.py    # API responses
│   │       │   └── specialized.py # Feature-specific
│   │       └── service.py       # Business logic
│   │
│   ├── molecules/                # Orchestration Layer
│   │   ├── apis/                # API facades
│   │   │   └── {feature}_api.py # Permission-wrapped APIs
│   │   └── workflows/           # Multi-feature workflows
│   │       └── {workflow}.py    # Complex orchestrations
│   │
│   └── organisms/                # Interface Layer
│       ├── api/                 # HTTP interfaces
│       │   ├── v1/              # API version
│       │   │   └── {feature}.py # Route definitions
│       │   └── dependencies.py  # FastAPI dependencies
│       ├── cli/                 # CLI commands
│       └── websocket/           # WebSocket handlers
│
├── tests/                       # Test organization
│   ├── atoms/
│   ├── features/
│   ├── molecules/
│   └── organisms/
│
├── alembic/                     # Database migrations
├── scripts/                     # Utility scripts
└── main.py                      # Application entry
```

## Layer Responsibilities

### Atoms (Foundation)
- Shared utilities and infrastructure
- No business logic
- Used by all other layers
- Examples: database config, authentication, validators

### Features (Domain)
- Single domain business logic
- Self-contained modules
- Cannot import from other features
- Examples: users, projects, metrics

### Molecules (Orchestration)
- Cross-feature coordination
- Permission enforcement
- Complex workflows
- Examples: sync workflows, API facades

### Organisms (Interface)
- External interfaces only
- Minimal logic
- Parameter validation
- Examples: HTTP endpoints, CLI commands

## Schema Organization

Each feature follows a standard schema structure:

```python
schemas/
├── input.py       # User input schemas
├── internal.py    # Database representation
├── output.py      # API response schemas
└── specialized.py # Feature-specific schemas
```

### Schema Categories

**Input Schemas** (`input.py`):
- `{Entity}Create` - Creation payload
- `{Entity}Update` - Update payload
- `{Entity}Filter` - Query filters

**Internal Schemas** (`internal.py`):
- `{Entity}InDB` - Database representation

**Output Schemas** (`output.py`):
- `{Entity}Response` - Full response
- `{Entity}Summary` - List view
- `{Entity}Reference` - Minimal reference

**Specialized Schemas** (`specialized.py`):
- Feature-specific schemas
- Bulk operations
- Statistics/analytics

## Service Patterns

### Simple Services (80%)
Services that only need database access:

```python
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: UserCreate) -> User:
        # Business logic here
        pass
```

### Complex Services (20%)
Services needing external dependencies:

```python
class SyncService:
    def __init__(
        self,
        api_client: APIClient,
        cache: Redis
    ):
        self.api_client = api_client
        self.cache = cache
```

## Event System

Global event publishing for cross-cutting concerns:

```python
# Publishing events
from app.atoms.events import publish_entity_created

await publish_entity_created(
    entity_id=entity.id,
    entity_type="user"
)

# Subscribing to events
event_manager.subscribe("user.created", handle_user_created)
```

## Import Rules

### Allowed Imports
- Atoms ← Features ← Molecules ← Organisms
- Within same layer (carefully)

### Forbidden Imports
- Features → Features (use Molecules)
- Upward imports (Features → Molecules)
- Circular dependencies

## Testing Structure

Tests mirror the application structure:

```
tests/
├── atoms/          # Unit tests for utilities
├── features/       # Feature service tests
├── molecules/      # Workflow tests
└── organisms/      # API integration tests
```

## Key Patterns

1. **Dependency Injection**: Use hybrid approach
2. **Permission Checks**: Always in Molecules layer
3. **Event Publishing**: Global publishers
4. **Error Handling**: Consistent exceptions
5. **Schema Validation**: Pydantic models