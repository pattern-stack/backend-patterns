# Pattern Stack Package Plan

## Overview

This document outlines the plan to transform the current FantasyHoops application into a reusable Pattern Stack framework package. The package will provide the Atomic Architecture framework, a complete authentication system, and comprehensive testing utilities.

## Package Structure

```
pattern-stack/ #Is exceptions handled in api/ specifically? do we need generic exceptions? Compare once more to my /Users/doug/Dug/projects/PatternStack/backend-patterns/app folder (understanding it may not be perfect or complete)
├── pattern_stack/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── loader.py        # AtomicLoader for plugin discovery
│   │   ├── registry.py      # Domain registry
│   │   └── validator.py     # Architecture validation
│   ├── atoms/
│   │   ├── __init__.py
│   │   ├── shared/          # Core dependencies #we're missing config_loader - why? You've also added infra - let;'s discuss
│   │   │   ├── settings.py  # Generic application settings
│   │   │   ├── events.py    # Event system
│   │   │   └── infra.py     # Infrastructure utilities
│   │   ├── data/            # Database layer
│   │   │   ├── base.py      # SQLAlchemy Base QUESTION: I have database.py and base.py - is this a combination or are you ommitting the database.py stuff i have? (Challegge me if your impleemtation is better)
│   │   │   ├── session.py   # Session management
│   │   │   └── mixins.py    # Reusable model mixins
│   │   ├── models/          # Shared domain types
│   │   │   ├── enums.py     # Generic enums
│   │   │   └── types.py     # Base type definitions
│   │   ├── security/        # Security utilities
│   │   │   ├── auth.py      # Authentication helpers
│   │   │   ├── hashing.py   # Password hashing
│   │   │   └── tokens.py    # JWT utilities
│   │   ├── validators/      # Reusable validators
│   │   │   ├── common.py    # Common field validators
│   │   │   └── auth.py      # Auth-specific validators
│   │   └── api/             # API utilities
│   │       ├── pagination.py
│   │       ├── responses.py
│   │       ├── exceptions.py
│   │       └── versioning.py
│   ├── features/
│   │   ├── __init__.py
│   │   ├── users/           # User data management
│   │   │   ├── __init__.py
│   │   │   ├── models.py    # User model
│   │   │   ├── schemas.py   # User schemas
│   │   │   └── service.py   # User CRUD operations
│   │   └── auth/            # Authentication infrastructure
│   │       ├── __init__.py
│   │       ├── models.py    # RefreshToken model (if needed)
│   │       ├── schemas.py   # Token, LoginRequest schemas
│   │       └── service.py   # JWT operations, token management
│   ├── molecules/
│   │   ├── __init__.py
│   │   ├── entities/        # Domain entities
│   │   │   ├── __init__.py
│   │   │   └── user.py      # User domain entity
│   │   ├── workflows/       # Business workflows
│   │   │   ├── __init__.py
│   │   │   └── auth_workflow.py  # Login/register orchestration
│   │   └── apis/            # API facades with permissions
│   │       ├── __init__.py
│   │       ├── user_api.py  # User operations with permissions
│   │       └── auth_api.py  # Auth operations with permissions
│   ├── organisms/
│   │   ├── __init__.py
│   │   └── api/
│   │       ├── __init__.py
│   │       ├── deps.py      # Dependency injection
│   │       └── v1/
│   │           ├── __init__.py
│   │           ├── router.py
│   │           ├── auth.py   # Auth endpoints
│   │           └── users.py  # User endpoints
│   ├── testing/             # Test framework
│   │   ├── __init__.py
│   │   ├── base.py          # BaseServiceTest, BaseAPITest
│   │   ├── fixtures.py      # Common test fixtures
│   │   ├── factories.py     # Generic test factories
│   │   └── utils.py         # Test utilities
│   └── cli/                 # CLI tools
│       ├── __init__.py
│       ├── init.py          # Project initialization
│       ├── validate.py      # Architecture validation
│       └── migrate.py       # Migration helpers
├── pyproject.toml
├── README.md
└── LICENSE
```

## Architecture Details

### Features Layer Separation

#### Users Feature (Data Only)
```python
# features/users/service.py
class UserService:
    """Pure data operations for users."""
    
    async def create(self, db: AsyncSession, user_data: UserCreate) -> User:
        """Create user with hashed password."""
        
    async def get(self, db: AsyncSession, user_id: UUID) -> Optional[User]:
        """Get user by ID."""
        
    async def get_by_email(self, db: AsyncSession, email: str) -> Optional[User]:
        """Get user by email."""
        
    async def update(self, db: AsyncSession, user: User, update_data: UserUpdate) -> User:
        """Update user data."""
        
    async def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash."""
```

#### Auth Feature (JWT Only)
```python
# features/auth/service.py
class AuthService:
    """Pure JWT and token operations."""
    
    def create_access_token(self, user_id: UUID) -> str:
        """Generate JWT access token."""
        
    def create_refresh_token(self, user_id: UUID) -> str:
        """Generate JWT refresh token."""
        
    def verify_token(self, token: str) -> Optional[TokenData]:
        """Verify and decode JWT token."""
        
    async def revoke_token(self, db: AsyncSession, token: str) -> None:
        """Revoke a token (if using blacklist)."""
```

### Molecules Layer Composition

#### User Entity
```python
# molecules/entities/user.py
class User:
    """Domain entity composing user and auth services."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self._user_service = UserService()
        self._auth_service = AuthService()
    
    async def get_with_active_sessions(self, user_id: UUID) -> UserWithSessions:
        """Get user with their active auth sessions."""
        
    async def update_password(self, user_id: UUID, old_password: str, new_password: str) -> None:
        """Update password with verification."""
```

#### Auth Workflow
```python
# molecules/workflows/auth_workflow.py
class AuthWorkflow:
    """Orchestrate authentication flows."""
    
    async def login(
        self, 
        db: AsyncSession, 
        username: str, 
        password: str
    ) -> LoginResponse:
        """Complete login flow."""
        # 1. Get user from UserService
        # 2. Verify password
        # 3. Generate tokens with AuthService
        # 4. Return user + tokens
        
    async def register(
        self,
        db: AsyncSession,
        user_data: UserCreate
    ) -> RegisterResponse:
        """Complete registration flow."""
        # 1. Validate unique email/username
        # 2. Create user with UserService
        # 3. Generate welcome tokens with AuthService
        # 4. Return new user + tokens
        
    async def refresh_tokens(
        self,
        db: AsyncSession,
        refresh_token: str
    ) -> TokenResponse:
        """Refresh access token."""

#do we need logout?
```

## Key Changes from Current Code

### 1. Remove Domain-Specific References

**Settings.py changes:**
```python
# FROM:
DATABASE_URL = "postgresql+asyncpg://fantasy_user:fantasy_pass@localhost:5432/fantasy_basketball"
APP_NAME = "Fantasy Hoops"
NBA_API_BASE_URL = "https://api.sportsdata.io/v3/nba"

# TO:
DATABASE_URL = "postgresql+asyncpg://user:pass@localhost:5432/dbname"
APP_NAME = "Pattern Stack Application"
# Remove all NBA/sports specific settings
```

**Remove from atoms/models/types.py:**
- NBAPlayerId
- NBATeamId
- NBAGameId
- LeagueId (unless made generic)
- SeasonId (unless made generic)

### 2. Generic Test Data

**Update test_settings.py:**
```python
# FROM:
DEFAULT_TEST_LEAGUE_NAME = "Test League"
MOCK_NBA_API_PATH = "app.atoms.external.nba_api.NBAAPIClient"

# TO:
# Remove all domain-specific test settings
```

### 3. Clean Example References

**Update all hardcoded emails:**
- `guest@fantasyhoops.com` → `guest@example.com`

**Update Makefile:**
- Remove hardcoded `fantasy_user` and `fantasy_basketball` references
- Make database commands generic

## Testing Framework

### Included Test Utilities

```python
# pattern_stack/testing/base.py
class BaseServiceTest:
    """Base class for service layer tests."""
    
class BaseAPITest:
    """Base class for API endpoint tests."""

# pattern_stack/testing/utils.py
class AtomicArchitectureValidator:
    """Validate architecture rules."""
```

### Test Structure Template
```
tests/
├── features/
│   ├── test_user_service.py
│   └── test_auth_service.py
├── molecules/
│   ├── test_user_entity.py
│   └── test_auth_workflow.py
└── organisms/
    └── test_auth_endpoints.py
```

## Plugin System

### AtomicLoader
```python
# pattern_stack/core/loader.py
class AtomicLoader:
    """Load and validate atomic components."""
    
    def __init__(self, config_path: str = "pattern-stack.yaml"):
        self._load_config()
        self._discover_atoms()
        self._validate_architecture()
```

### Configuration Schema
```yaml
# pattern-stack.yaml
name: my-app
version: 1.0.0
pattern_stack:
  version: 3.0.0
  base_atoms:
    - auth
    - api
  custom_atoms:
    - path: ./my_atoms
```

## CLI Tools

### Project Initialization
```bash
pattern-stack init my-project
# Creates project structure with auth enabled by default
```

### Architecture Validation
```bash
pattern-stack validate
# Validates import rules and architecture compliance
```

## Package Metadata

**pyproject.toml updates:**
```toml
[project]
name = "pattern-stack"
version = "3.0.0"
description = "Atomic Architecture framework for Python web applications"
authors = [{name = "Your Name", email = "your.email@example.com"}]

[project.optional-dependencies]
dev = [
    # Current dev dependencies
]
postgres = [
    "asyncpg>=0.30.0",
    "psycopg2>=2.9.10",
]
redis = [
    "redis>=5.0.0",
]

[project.scripts]
pattern-stack = "pattern_stack.cli:main"
```

## Migration Path

For existing projects using the current structure:
1. Update imports from `app.*` to `pattern_stack.*`
2. Move custom features to project-specific directory
3. Update settings to use environment variables
4. Run architecture validator to find issues

## Deliverables

1. **Core Package**: Framework with auth implementation
2. **Documentation**: Architecture guide and API docs
3. **Testing Utilities**: Reusable test base classes
4. **CLI Tools**: Project management commands
5. **Migration Guide**: For existing projects

## Success Criteria

- [ ] Package installs cleanly with `pip install pattern-stack`
- [ ] Auth system works out of the box
- [ ] Architecture validator catches violations
- [ ] Test utilities simplify testing
- [ ] Clear separation between framework and domain