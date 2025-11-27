# Blessed Features Plan: Users & Auth

## Executive Summary

Extract and refine user/auth implementation from sales-patterns into reusable Pattern Stack blessed features. Follow Pattern Stack's composition patterns: Protocol + DI (not strategies/ subdirectory), keeping architecture clean and extensible for future OAuth/social auth.

## Current State Analysis

### Sales Patterns Implementation
```
app/features/users/
  ├── models.py           # User (ActorPattern) - ~150 LOC
  ├── service.py          # UserService with auth methods - ~130 LOC
  └── schemas/            # Pydantic schemas - ~50-100 LOC

app/organisms/api/
  ├── routers/auth.py     # Auth endpoints - ~180 LOC
  └── dependencies/auth.py # get_current_user - ~110 LOC

app/atoms/security/
  └── __init__.py         # Re-exports from pattern_stack.atoms.security
```

**Problems:**
- UserService mixes data operations with auth logic (violates SRP)
- Auth tightly coupled to email/password (hard to add OAuth)
- No clear extensibility point for new auth methods

### Finance Tracker Implementation
```
features/finance_users/
  ├── models.py           # FinanceUser (ActorPattern) - NO AUTH
  └── service.py          # Pure data CRUD only
```

**Observation:** Finance tracker has NO auth - just pure user data model.

## Architecture: Pattern Stack Composition Style

### Pattern Stack Patterns (from codebase analysis)

**Composition mechanisms:**
1. **Protocol classes** for interfaces (not ABC with strategies/)
2. **Dependency injection** via `__init__` parameters
3. **Factory functions** for singleton/configuration
4. **Generic base classes** (BaseService[ModelT, CreateT, UpdateT])

**Examples from framework:**
```python
# Cache: Protocol + implementations (no strategies/ dir)
class CacheBase(ABC): ...
class MemoryCache(CacheBase): ...
class RedisCache(CacheBase): ...

# Service: Generic base with DI
class BaseService(Generic[ModelT, CreateSchemaT, UpdateSchemaT]):
    model: type[ModelT]  # Subclass sets this

# Permissions: Protocol for loose coupling
class User(Protocol):
    permissions: list[str]
    roles: list[str]
```

**Anti-pattern:** `strategies/` subdirectory (implementation detail, not needed)

## Proposed Architecture

### 1. Features Layer: Separate Users and Auth

```
pattern_stack/features/
├── users/                      # User data management
│   ├── __init__.py
│   ├── models.py               # User model (ActorPattern)
│   ├── service.py              # UserService (CRUD only)
│   └── schemas/
│       ├── __init__.py
│       ├── input.py            # UserCreate, UserUpdate
│       └── output.py           # UserResponse
│
└── auth/                       # Authentication logic
    ├── __init__.py
    ├── models.py               # RefreshToken, OAuthAccount (future)
    ├── service.py              # AuthService (orchestration)
    ├── providers.py            # Protocol + implementations
    ├── tokens.py               # Token generation/validation
    └── schemas/
        ├── __init__.py
        ├── input.py            # LoginRequest, RegisterRequest
        └── output.py           # TokenResponse, AuthResult
```

### 2. Composition via Protocol + DI

**Protocol (interface):**
```python
# pattern_stack/features/auth/providers.py
from typing import Protocol
from sqlalchemy.ext.asyncio import AsyncSession

class AuthProvider(Protocol):
    """Protocol for authentication providers.

    Enables composition: email/password, OAuth, SAML, magic links, etc.
    Implementations injected via DI, not strategies/ subdirectory.
    """

    async def authenticate(
        self,
        db: AsyncSession,
        credentials: Any
    ) -> User | None:
        """Authenticate user with given credentials."""
        ...

    async def supports_registration(self) -> bool:
        """Whether this provider supports user registration."""
        ...
```

**Implementations (same file, no strategies/ dir):**
```python
# pattern_stack/features/auth/providers.py (continued)

class EmailPasswordProvider:
    """Email/password authentication provider."""

    def __init__(self, user_service: UserService):
        self.user_service = user_service

    async def authenticate(
        self,
        db: AsyncSession,
        credentials: EmailPasswordCredentials
    ) -> User | None:
        user = await self.user_service.get_by_email(db, credentials.email)
        if user and verify_password(credentials.password, user.password_hash):
            return user
        return None

    async def supports_registration(self) -> bool:
        return True


# Future: OAuth provider (same file, DI pattern)
class OAuthProvider:
    """Generic OAuth2 authentication provider."""

    def __init__(
        self,
        user_service: UserService,
        oauth_client: OAuthClient,  # Injected dependency
        provider_name: str,
    ):
        self.user_service = user_service
        self.oauth_client = oauth_client
        self.provider_name = provider_name

    async def authenticate(
        self,
        db: AsyncSession,
        credentials: OAuthCredentials
    ) -> User | None:
        # Verify OAuth token with provider
        oauth_user = await self.oauth_client.verify_token(credentials.token)

        # Find or create user
        user = await self.user_service.get_by_oauth(
            db, self.provider_name, oauth_user.id
        )
        if not user:
            user = await self._create_from_oauth(db, oauth_user)
        return user

    async def supports_registration(self) -> bool:
        return True  # OAuth can create users
```

**Service with DI (follows BaseService pattern):**
```python
# pattern_stack/features/auth/service.py
from typing import Protocol

class AuthService:
    """Authentication orchestration service.

    Composes user service + auth provider via DI.
    NO knowledge of specific auth methods (email/password, OAuth, etc).
    """

    def __init__(
        self,
        provider: AuthProvider,  # Protocol - any implementation
        user_service: UserService,
        token_service: TokenService | None = None,
    ):
        self.provider = provider
        self.user_service = user_service
        self.token_service = token_service or TokenService()

    async def authenticate(
        self,
        db: AsyncSession,
        credentials: Any
    ) -> AuthResult | None:
        """Authenticate user and generate tokens."""
        user = await self.provider.authenticate(db, credentials)

        if not user:
            return None

        if not user.is_active:
            return None

        tokens = self.token_service.generate_tokens(user)

        return AuthResult(
            user=user,
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
        )

    async def register(
        self,
        db: AsyncSession,
        data: UserCreate
    ) -> AuthResult:
        """Register new user (if provider supports it)."""
        if not await self.provider.supports_registration():
            raise ValueError(f"Registration not supported by {self.provider}")

        # Create user via UserService
        user = await self.user_service.create(db, data)

        # Generate tokens
        tokens = self.token_service.generate_tokens(user)

        return AuthResult(user=user, **tokens.model_dump())

    async def refresh_tokens(
        self,
        refresh_token: str
    ) -> RefreshResult:
        """Generate new access token from refresh token."""
        return self.token_service.refresh(refresh_token)
```

### 3. Usage Patterns

**Simple email/password (default):**
```python
from pattern_stack.features.users import User, UserService
from pattern_stack.features.auth import AuthService, EmailPasswordProvider

# Create services with DI
user_service = UserService()
auth_provider = EmailPasswordProvider(user_service)
auth_service = AuthService(auth_provider, user_service)

# Use
result = await auth_service.authenticate(db, EmailPasswordCredentials(
    email="user@example.com",
    password="secret"
))
```

**OAuth (future - same DI pattern):**
```python
from pattern_stack.features.auth import AuthService, OAuthProvider
from my_app.oauth import GoogleOAuthClient

# Compose with different provider
google_client = GoogleOAuthClient(client_id=..., client_secret=...)
auth_provider = OAuthProvider(user_service, google_client, "google")
auth_service = AuthService(auth_provider, user_service)

# Use (same interface!)
result = await auth_service.authenticate(db, OAuthCredentials(
    token="google_id_token_here"
))
```

**Multi-provider (advanced):**
```python
from pattern_stack.features.auth import MultiProvider

# Combine multiple providers
multi_provider = MultiProvider([
    EmailPasswordProvider(user_service),
    OAuthProvider(user_service, google_client, "google"),
    OAuthProvider(user_service, github_client, "github"),
])

auth_service = AuthService(multi_provider, user_service)
```

### 4. Models

**User Model (features/users/models.py):**
```python
from pattern_stack.atoms.patterns import ActorPattern, Field

class User(ActorPattern):
    """Base User model for authentication and ownership.

    Extends ActorPattern to gain:
    - reference_number (USR-2025-ABC123)
    - display_name (auto-generated from first/last name)
    - email (for auth and contact)
    - is_active (soft delete)
    - activity_count, last_activity_at
    - profile_data (JSONB metadata)
    """

    __tablename__ = "users"

    class Pattern:
        entity = "user"
        reference_prefix = "USR"
        field_defaults: ClassVar[dict[str, Any]] = {"actor_type": "user"}
        track_changes = True
        change_retention = "730d"

    # Identity fields
    first_name = Field(str, required=True, max_length=100)
    last_name = Field(str, required=True, max_length=100)
    email = Field(str, unique=True, required=True, max_length=255, index=True)

    # Security fields
    password_hash = Field(str, required=True, max_length=255)

    # Status fields
    is_active = Field(bool, default=True, required=True, index=True)

    # Optional: OAuth linkage (for future)
    oauth_accounts = Field(dict, default=dict, required=True)

    def __init__(self, **kwargs: Any) -> None:
        if "display_name" not in kwargs and "first_name" in kwargs and "last_name" in kwargs:
            kwargs["display_name"] = f"{kwargs['first_name']} {kwargs['last_name']}"
        super().__init__(**kwargs)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
```

**Auth Models (features/auth/models.py):**
```python
from pattern_stack.atoms.patterns import BasePattern, Field

class RefreshToken(BasePattern):
    """Refresh token for token rotation."""

    __tablename__ = "refresh_tokens"

    user_id = Field(UUID, foreign_key="users.id", required=True, index=True)
    token_hash = Field(str, required=True, unique=True, max_length=255)
    expires_at = Field(datetime, required=True, index=True)
    revoked = Field(bool, default=False, required=True)
    created_at = Field(datetime, server_default=text("NOW()"), required=True)


# Future: OAuth account linking
class OAuthAccount(BasePattern):
    """OAuth account linked to user."""

    __tablename__ = "oauth_accounts"

    user_id = Field(UUID, foreign_key="users.id", required=True, index=True)
    provider = Field(str, required=True, max_length=50, index=True)  # "google", "github"
    provider_user_id = Field(str, required=True, max_length=255)
    access_token = Field(str, max_length=1000)  # Encrypted
    refresh_token = Field(str, max_length=1000)  # Encrypted
    expires_at = Field(datetime)
    created_at = Field(datetime, server_default=text("NOW()"), required=True)
```

### 5. Services

**UserService (features/users/service.py):**
```python
from pattern_stack.atoms.patterns.services import BaseService

class UserService(BaseService[User, UserCreate, UserUpdate]):
    """User data service - CRUD operations only.

    NO auth logic here (that's AuthService responsibility).
    Extends BaseService for automatic CRUD operations.
    """

    model = User

    async def get_by_email(
        self,
        db: AsyncSession,
        email: str
    ) -> User | None:
        """Get user by email address."""
        return await self.get_by_field(db, "email", email)

    async def get_by_oauth(
        self,
        db: AsyncSession,
        provider: str,
        provider_user_id: str,
    ) -> User | None:
        """Get user by OAuth account (future)."""
        # Query oauth_accounts table, join to users
        result = await db.execute(
            select(User)
            .join(OAuthAccount)
            .where(
                OAuthAccount.provider == provider,
                OAuthAccount.provider_user_id == provider_user_id,
            )
        )
        return result.scalar_one_or_none()

    async def deactivate(
        self,
        db: AsyncSession,
        user_id: UUID
    ) -> User:
        """Soft-delete user."""
        user = await self.get(db, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")
        user.is_active = False
        await db.commit()
        await db.refresh(user)
        return user

    async def reactivate(
        self,
        db: AsyncSession,
        user_id: UUID
    ) -> User:
        """Reactivate deactivated user."""
        user = await self.get(db, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")
        user.is_active = True
        await db.commit()
        await db.refresh(user)
        return user
```

**AuthService (already shown above)**

**TokenService (features/auth/tokens.py):**
```python
from pattern_stack.atoms.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
)

class TokenService:
    """Token generation and validation.

    Thin wrapper around pattern_stack.atoms.security functions.
    Centralizes token logic for easier extension (e.g., token rotation).
    """

    def generate_tokens(self, user: User) -> TokenPair:
        """Generate access + refresh tokens for user."""
        return TokenPair(
            access_token=create_access_token(str(user.id)),
            refresh_token=create_refresh_token(str(user.id)),
        )

    def refresh(self, refresh_token: str) -> RefreshResult:
        """Generate new access token from refresh token."""
        payload = decode_token(refresh_token)

        if not payload:
            raise ValueError("Invalid refresh token")

        if payload.get("type") != "refresh":
            raise ValueError("Not a refresh token")

        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Invalid token payload")

        # Generate new access token
        access_token = create_access_token(user_id)

        return RefreshResult(access_token=access_token)

    def verify_access_token(self, token: str) -> str | None:
        """Verify access token and return user_id."""
        payload = decode_token(token)

        if not payload:
            return None

        if payload.get("type") != "access":
            return None

        return payload.get("sub")
```

## Implementation Phases

### Phase 1: Extract Users Feature
**Goal:** Pure user data management (no auth)

**Files:**
- `pattern_stack/features/users/models.py` - User model
- `pattern_stack/features/users/service.py` - UserService (CRUD)
- `pattern_stack/features/users/schemas/` - Pydantic schemas

**Source:** sales-patterns + finance_tracker (merge best of both)

**Changes:**
- Remove auth methods from UserService
- Keep password_hash field (nullable for OAuth-only users)
- Add oauth_accounts field for future linking

### Phase 2: Create Auth Feature
**Goal:** Authentication orchestration with email/password

**Files:**
- `pattern_stack/features/auth/service.py` - AuthService
- `pattern_stack/features/auth/providers.py` - Protocol + EmailPasswordProvider
- `pattern_stack/features/auth/tokens.py` - TokenService
- `pattern_stack/features/auth/schemas/` - Auth request/response schemas
- `pattern_stack/features/auth/models.py` - RefreshToken model

**Source:** Extract from sales-patterns, refactor for DI

**Key changes:**
- Protocol-based provider system (not strategies/)
- DI for composability
- Clean separation from UserService

### Phase 3: Testing & Documentation
**Goal:** Comprehensive tests and usage docs

**Deliverables:**
- Unit tests for UserService
- Unit tests for AuthService
- Integration tests for auth flow
- Example apps showing usage patterns
- Migration guide from sales-patterns

### Phase 4: OAuth Preparation (not implementation)
**Goal:** Validate architecture supports OAuth

**Deliverables:**
- OAuthAccount model (stubbed)
- OAuthProvider protocol implementation (commented/documented)
- UserService.get_by_oauth() method
- Architecture validation that DI pattern works

## Migration Path

### For sales-patterns

**Before:**
```python
# app/features/users/service.py
class UserService(BaseService):
    async def authenticate(self, db, email, password):
        # Auth logic here
```

**After:**
```python
# Import from blessed features
from pattern_stack.features.users import User, UserService
from pattern_stack.features.auth import (
    AuthService,
    EmailPasswordProvider,
    TokenService,
)

# Compose services
user_service = UserService()
auth_provider = EmailPasswordProvider(user_service)
auth_service = AuthService(auth_provider, user_service)

# Update routers to use AuthService
```

### For finance_tracker

**Before:**
```python
# features/finance_users/ (custom implementation)
```

**After:**
```python
# Option 1: Use blessed User directly
from pattern_stack.features.users import User, UserService

# Option 2: Extend it
from pattern_stack.features.users import User as BaseUser

class FinanceUser(BaseUser):
    preferences = Field(dict, default=dict, ...)
```

## Benefits of This Architecture

1. **Separation of Concerns**
   - UserService: Data operations only
   - AuthService: Authentication orchestration
   - Providers: Specific auth methods

2. **Pattern Stack Composition Style**
   - Protocol for interface (not strategies/ dir)
   - DI for composition
   - Follows BaseService pattern
   - Consistent with cache/event subsystems

3. **Extensibility**
   - Add OAuth: Implement OAuthProvider, inject via DI
   - Add magic links: Implement MagicLinkProvider
   - Multi-provider: Compose with MultiProvider

4. **Framework Integration**
   - Works with existing Pattern Stack atoms (security, patterns)
   - Compatible with ActorPattern benefits
   - Follows established patterns (BaseService, Protocol, DI)

5. **Testing**
   - Easy to test: inject mock providers
   - No tight coupling to auth methods
   - Clear boundaries

## Open Questions

1. **Should RefreshToken be stored in DB or just validated via JWT?**
   - Pro DB: Can revoke tokens
   - Pro JWT: Stateless, simpler
   - Recommendation: Start with JWT-only, add DB storage later if needed

2. **How to handle password reset?**
   - Add PasswordResetService?
   - Or extend AuthService with reset methods?
   - Recommendation: Separate service (outside initial scope)

3. **Should User.password_hash be nullable for OAuth-only users?**
   - Recommendation: Yes - nullable, users can have OAuth only

4. **Session management?**
   - JWT only (stateless)?
   - Or session store (Redis/DB)?
   - Recommendation: JWT initially, sessions optional later

5. **Rate limiting for auth endpoints?**
   - Framework level or app level?
   - Recommendation: Document pattern, implement in apps (not blessed features)

## Success Criteria

- [ ] Users feature: Pure data management, no auth logic
- [ ] Auth feature: Works with email/password
- [ ] Protocol + DI: Easy to add new auth methods
- [ ] No strategies/ directory: Follow Pattern Stack patterns
- [ ] Tests: 80%+ coverage on both features
- [ ] Documentation: Clear usage examples
- [ ] Migration: sales-patterns can adopt without breaking changes
- [ ] Validation: Architecture ready for OAuth (even if not implemented)

## Timeline Estimate

- Phase 1 (Users): 2-3 days
- Phase 2 (Auth): 3-4 days
- Phase 3 (Testing/Docs): 2-3 days
- Phase 4 (OAuth prep): 1-2 days

**Total: 8-12 days** for complete blessed features implementation.
