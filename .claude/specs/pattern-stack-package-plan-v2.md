# Pattern Stack Package Plan (v2)

## Overview

This document outlines the plan to transform the current FantasyHoops application into a reusable Pattern Stack framework package. The package will provide the Atomic Architecture framework, a complete authentication system, and comprehensive testing utilities.

## Package Structure

Based on review of the existing codebase, here's the updated structure:

```
pattern-stack/
├── pattern_stack/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── loader.py        # AtomicLoader for plugin discovery
│   │   ├── registry.py      # Domain registry
│   │   └── validator.py     # Architecture validation
│   ├── atoms/
│   │   ├── __init__.py
│   │   ├── shared/          # Core dependencies
│   │   │   ├── __init__.py
│   │   │   ├── events.py    # Event system
│   │   │   └── config_loader.py  # Configuration file loading utilities
│   │   ├── config/          # Configuration management
│   │   │   ├── __init__.py
│   │   │   └── settings.py  # Main settings with environment support
│   │   ├── data/            # Database layer
│   │   │   ├── __init__.py
│   │   │   ├── base.py      # SQLAlchemy Base and metadata
│   │   │   ├── database.py  # Engine management and connection pooling
│   │   │   ├── session.py   # Session management and get_db dependency
│   │   │   └── mixins.py    # Reusable model mixins (TimestampMixin, etc.)
│   │   ├── exceptions/      # Application-wide exceptions
│   │   │   └── __init__.py  # BaseAppError, NotFoundError, ValidationError, etc.
│   │   ├── models/          # Shared domain types
│   │   │   ├── __init__.py
│   │   │   ├── enums.py     # Generic enums (remove NBA-specific)
│   │   │   └── types.py     # Base type definitions (remove NBA types)
│   │   ├── security/        # Security utilities (NEW - extract from existing)
│   │   │   ├── __init__.py
│   │   │   ├── hashing.py   # Password hashing utilities
│   │   │   └── tokens.py    # JWT token generation/validation
│   │   ├── validators/      # Reusable validators
│   │   │   ├── __init__.py
│   │   │   ├── common.py    # Common field validators
│   │   │   └── pagination.py # Pagination validators
│   │   └── api/             # API utilities
│   │       ├── __init__.py
│   │       ├── pagination.py
│   │       ├── responses.py
│   │       ├── exception_handlers.py  # FastAPI exception handling
│   │       └── versioning.py
│   ├── features/
│   │   ├── __init__.py
│   │   ├── users/           # User data management
│   │   │   ├── __init__.py
│   │   │   ├── models.py    # User model
│   │   │   ├── schemas.py   # User schemas (or schemas/ subdirectory)
│   │   │   └── service.py   # User CRUD operations
│   │   └── auth/            # Authentication infrastructure (NEW)
│   │       ├── __init__.py
│   │       ├── models.py    # RefreshToken model (if storing tokens)
│   │       ├── schemas.py   # Token, TokenResponse, LoginRequest schemas
│   │       └── service.py   # JWT operations, token management
│   ├── molecules/
│   │   ├── __init__.py
│   │   ├── entities/        # Domain entities
│   │   │   ├── __init__.py
│   │   │   └── user.py      # User domain entity
│   │   ├── workflows/       # Business workflows
│   │   │   ├── __init__.py
│   │   │   └── auth_workflow.py  # Login/register/logout orchestration
│   │   └── apis/            # API facades with permissions
│   │       ├── __init__.py
│   │       ├── user_api.py  # User operations with permissions
│   │       └── auth_api.py  # Auth operations with permissions
│   ├── organisms/
│   │   ├── __init__.py
│   │   └── api/
│   │       ├── __init__.py
│   │       ├── deps.py      # Dependency injection (get_db, get_current_user)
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
│   │   └── utils.py         # Test utilities (including AtomicArchitectureValidator)
│   └── cli/                 # CLI tools
│       ├── __init__.py
│       ├── main.py          # CLI entry point
│       ├── init.py          # Project initialization
│       ├── validate.py      # Architecture validation
│       └── migrate.py       # Migration helpers
├── pyproject.toml
├── README.md
└── LICENSE
```

## Key Decisions Based on Code Review

### 1. Atoms Layer Structure

**Keep existing structure with clarifications:**
- `shared/` - Contains `events.py` and `config_loader.py` (no new infra.py needed)
- `config/` - Separate directory for settings (matches current structure)
- `data/` - Keep both `base.py` AND `database.py` as they serve different purposes:
  - `base.py`: SQLAlchemy declarative base and metadata
  - `database.py`: Engine management, connection pooling, health checks
- `exceptions/` - Already exists as separate directory (good separation)
- `security/` - NEW: Extract auth utilities from current code into dedicated module

### 2. Features Layer Separation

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
        
    async def get_by_username(self, db: AsyncSession, username: str) -> Optional[User]:
        """Get user by username."""
        
    async def update(self, db: AsyncSession, user: User, update_data: UserUpdate) -> User:
        """Update user data."""
        
    async def delete(self, db: AsyncSession, user_id: UUID) -> None:
        """Soft delete user."""
        
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash."""
        
    def hash_password(self, password: str) -> str:
        """Hash password for storage."""
```

#### Auth Feature (JWT Only)
```python
# features/auth/service.py
class AuthService:
    """Pure JWT and token operations."""
    
    def create_access_token(self, user_id: UUID, scopes: List[str] = None) -> str:
        """Generate JWT access token."""
        
    def create_refresh_token(self, user_id: UUID) -> str:
        """Generate JWT refresh token."""
        
    def verify_token(self, token: str) -> Optional[TokenData]:
        """Verify and decode JWT token."""
        
    async def blacklist_token(self, db: AsyncSession, token: str) -> None:
        """Add token to blacklist (if using blacklist strategy)."""
        
    async def is_token_blacklisted(self, db: AsyncSession, token: str) -> bool:
        """Check if token is blacklisted."""
```

### 3. Molecules Layer Composition

#### Auth Workflow (includes logout)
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
        
    async def register(
        self,
        db: AsyncSession,
        user_data: UserCreate
    ) -> RegisterResponse:
        """Complete registration flow."""
        
    async def refresh_tokens(
        self,
        db: AsyncSession,
        refresh_token: str
    ) -> TokenResponse:
        """Refresh access token."""
        
    async def logout(
        self,
        db: AsyncSession,
        access_token: str,
        refresh_token: Optional[str] = None
    ) -> None:
        """Logout user and invalidate tokens."""
        # If using blacklist strategy, add tokens to blacklist
        # If using JWT-only, this might just be a client-side operation
```

## What to Extract/Create

### From Existing Code:

1. **Extract security utilities** from various places into `atoms/security/`:
   - Password hashing (from wherever it currently lives)
   - JWT token creation/validation (from auth dependencies)

2. **Create auth feature** from scratch in `features/auth/`:
   - New models for token storage (if needed)
   - New schemas for auth operations
   - New service for JWT operations

3. **Generalize users feature**:
   - Remove any FantasyHoops references
   - Keep it as pure user data management

4. **Extract testing utilities**:
   - Move `AtomicArchitectureValidator` from test utils to `testing/utils.py`
   - Include base test classes

### Configuration Changes:

1. **Settings.py updates:**
   ```python
   # FROM:
   DATABASE_URL = "postgresql+asyncpg://fantasy_user:fantasy_pass@localhost:5432/fantasy_basketball"
   APP_NAME = "Fantasy Hoops"
   
   # TO:
   DATABASE_URL = Field(
       default="postgresql+asyncpg://user:pass@localhost:5432/dbname",
       description="Database connection URL"
   )
   APP_NAME = Field(
       default="My Application",
       description="Application name"
   )
   ```

2. **Remove all NBA/sports specific settings**

3. **Update hardcoded references**:
   - `guest@fantasyhoops.com` → `guest@example.com`
   - Remove NBA types from `atoms/models/types.py`

## Implementation Order

1. **Phase 1: Core Structure**
   - Create pattern_stack package directory structure
   - Copy and clean atoms layer (remove domain-specific code)
   - Extract security utilities

2. **Phase 2: Auth Implementation**
   - Create auth feature (new)
   - Clean users feature (existing)
   - Create auth molecules (entities, workflows, APIs)

3. **Phase 3: Framework Components**
   - Build AtomicLoader and plugin system
   - Extract testing framework
   - Create CLI tools

4. **Phase 4: Package Configuration**
   - Update pyproject.toml
   - Create documentation
   - Add examples

## Success Criteria

- [ ] Package installs cleanly with `pip install pattern-stack`
- [ ] Auth system works out of the box with login/register/logout
- [ ] Architecture validator catches violations
- [ ] Test utilities simplify testing
- [ ] Clear separation between framework and domain
- [ ] No FantasyHoops-specific code remains in package