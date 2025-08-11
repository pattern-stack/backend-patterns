# Organisms HTTP API - Users/Auth Implementation Specification

## Overview

**Title**: HTTP API Layer for Users and Authentication  
**Purpose**: Implement fully explicit FastAPI routers for users and auth in the organisms layer  
**Status**: Specification  
**Created**: 2025-01-11  

Following Atomic Architecture v2.1, this is a thin HTTP layer that:
- Exposes molecules (entities, facades, workflows) via HTTP
- Handles HTTP-specific concerns (routing, status codes, headers)
- Performs no business logic
- Uses dependency injection for all components

## File Structure

```
pattern_stack/organisms/
├── api/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app setup
│   ├── dependencies/
│   │   ├── __init__.py
│   │   ├── database.py         # Database session
│   │   ├── auth.py             # Auth validation  
│   │   ├── entities.py         # Entity injection
│   │   └── pagination.py       # Pagination params
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── cors.py
│   │   ├── auth.py             # JWT validation middleware
│   │   └── logging.py          # Request/response logging
│   └── v1/
│       ├── __init__.py         # Router aggregation
│       ├── auth.py             # Auth endpoints
│       ├── users.py            # User endpoints
│       └── health.py           # Health checks
```

## Core Components

### 1. Main Application Setup

```python
# organisms/api/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pattern_stack.atoms.api.exceptions import setup_exception_handlers
from pattern_stack.atoms.api.responses import APIResponse

from .middleware import setup_middleware
from .v1 import router as v1_router

def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title="Pattern Stack API",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json"
    )
    
    # Setup middleware
    setup_middleware(app)
    
    # Setup exception handlers
    setup_exception_handlers(app)
    
    # Include routers
    app.include_router(v1_router, prefix="/api/v1")
    
    return app

app = create_app()
```

### 2. Dependencies

#### Database Session
```python
# organisms/api/dependencies/database.py
from sqlalchemy.ext.asyncio import AsyncSession
from pattern_stack.atoms.data.session import async_session

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide database session."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
```

#### Authentication
```python
# organisms/api/dependencies/auth.py
from fastapi import Depends, HTTPException, Header
from pattern_stack.features.auth.service import AuthService
from pattern_stack.features.users.models import User

async def get_current_token(
    authorization: str = Header(...)
) -> TokenPayload:
    """Extract and validate JWT token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    
    token = authorization.replace("Bearer ", "")
    auth_service = AuthService()
    
    try:
        payload = await auth_service.validate_token(token)
        return payload
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(
    token: TokenPayload = Depends(get_current_token),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user."""
    from pattern_stack.features.users.service import UserService
    
    user_service = UserService()
    user = await user_service.get(db, token.user_id)
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User is inactive")
    
    return user

async def require_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Ensure user is active."""
    if not current_user.is_active:
        raise HTTPException(status_code=403, detail="User account is not active")
    return current_user

class RequirePermissions:
    """Dependency for checking permissions."""
    
    def __init__(self, permissions: List[str]):
        self.permissions = permissions
    
    async def __call__(
        self,
        current_user: User = Depends(get_current_user)
    ) -> User:
        # Check if user has required permissions
        user_permissions = await self._get_user_permissions(current_user)
        
        for permission in self.permissions:
            if permission not in user_permissions:
                raise HTTPException(
                    status_code=403,
                    detail=f"Missing required permission: {permission}"
                )
        
        return current_user
```

#### Entity Injection
```python
# organisms/api/dependencies/entities.py
from pattern_stack.molecules.entities.user import UserEntity
from pattern_stack.molecules.apis.user_api import UserAPI

async def get_user_entity(
    db: AsyncSession = Depends(get_db)
) -> UserEntity:
    """Inject User entity with db session."""
    return UserEntity(db)

async def get_user_api() -> UserAPI:
    """Inject User API facade."""
    return UserAPI()
```

#### Pagination
```python
# organisms/api/dependencies/pagination.py
from fastapi import Query
from pattern_stack.atoms.api.pagination import PaginationParams

async def get_pagination(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: Optional[str] = Query(None, description="Sort field"),
    sort_order: str = Query("asc", regex="^(asc|desc)$")
) -> PaginationParams:
    """Parse pagination parameters."""
    return PaginationParams(
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order
    )
```

### 3. User Endpoints

```python
# organisms/api/v1/users.py
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from uuid import UUID

from pattern_stack.atoms.api.responses import APIResponse, PaginatedResponse
from pattern_stack.atoms.api.exceptions import NotFoundError, PermissionError
from pattern_stack.features.users.schemas import (
    UserCreate, UserUpdate, UserResponse, UserFilter
)
from pattern_stack.molecules.apis.user_api import UserAPI
from pattern_stack.molecules.entities.user import UserEntity

from ..dependencies import (
    get_db, get_current_user, get_user_api, 
    get_user_entity, get_pagination, RequirePermissions
)

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/", response_model=PaginatedResponse[UserResponse])
async def list_users(
    filters: UserFilter = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    user_api: UserAPI = Depends(get_user_api),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List users with pagination and filtering."""
    try:
        result = await user_api.list_users(
            db=db,
            filters=filters,
            pagination=pagination,
            current_user=current_user
        )
        return result
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    user_api: UserAPI = Depends(get_user_api),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RequirePermissions(["users.create"]))
):
    """Create a new user."""
    try:
        user = await user_api.create_user(
            db=db,
            user_data=user_data,
            current_user=current_user
        )
        return user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    user_entity: UserEntity = Depends(get_user_entity),
    current_user: User = Depends(get_current_user)
):
    """Get current user's profile."""
    user = await user_entity.get_with_profile(current_user.id)
    return UserResponse.from_orm(user)

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    user_api: UserAPI = Depends(get_user_api),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user by ID."""
    try:
        user = await user_api.get_user(
            db=db,
            user_id=user_id,
            current_user=current_user
        )
        return user
    except NotFoundError:
        raise HTTPException(status_code=404, detail="User not found")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    update_data: UserUpdate,
    user_api: UserAPI = Depends(get_user_api),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update user."""
    try:
        user = await user_api.update_user(
            db=db,
            user_id=user_id,
            update_data=update_data,
            current_user=current_user
        )
        return user
    except NotFoundError:
        raise HTTPException(status_code=404, detail="User not found")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    user_api: UserAPI = Depends(get_user_api),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RequirePermissions(["users.delete"]))
):
    """Delete user."""
    try:
        await user_api.delete_user(
            db=db,
            user_id=user_id,
            current_user=current_user
        )
    except NotFoundError:
        raise HTTPException(status_code=404, detail="User not found")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

@router.post("/{user_id}/suspend", response_model=UserResponse)
async def suspend_user(
    user_id: UUID,
    reason: str,
    user_api: UserAPI = Depends(get_user_api),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RequirePermissions(["users.suspend"]))
):
    """Suspend a user account."""
    try:
        user = await user_api.suspend_user(
            db=db,
            user_id=user_id,
            reason=reason,
            current_user=current_user
        )
        return user
    except NotFoundError:
        raise HTTPException(status_code=404, detail="User not found")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

@router.post("/{user_id}/reactivate", response_model=UserResponse)
async def reactivate_user(
    user_id: UUID,
    user_api: UserAPI = Depends(get_user_api),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RequirePermissions(["users.reactivate"]))
):
    """Reactivate a suspended user account."""
    try:
        user = await user_api.reactivate_user(
            db=db,
            user_id=user_id,
            current_user=current_user
        )
        return user
    except NotFoundError:
        raise HTTPException(status_code=404, detail="User not found")
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
```

### 4. Authentication Endpoints

```python
# organisms/api/v1/auth.py
from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.security import OAuth2PasswordRequestForm

from pattern_stack.atoms.api.responses import APIResponse
from pattern_stack.features.auth.schemas import (
    LoginRequest, LoginResponse, RefreshRequest,
    TokenResponse, RegisterRequest, RegisterResponse
)
from pattern_stack.molecules.workflows.user_registration import UserRegistrationWorkflow
from pattern_stack.molecules.workflows.user_authentication import UserAuthenticationWorkflow

from ..dependencies import get_db, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    registration_data: RegisterRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user."""
    workflow = UserRegistrationWorkflow()
    
    try:
        result = await workflow.execute(
            db=db,
            registration_data=registration_data
        )
        return RegisterResponse(
            user=result.user,
            message="Registration successful. Please check your email to verify your account."
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login", response_model=LoginResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """Authenticate user and return tokens."""
    workflow = UserAuthenticationWorkflow()
    
    try:
        result = await workflow.authenticate(
            db=db,
            credentials=LoginRequest(
                email=form_data.username,  # OAuth2 form uses 'username'
                password=form_data.password
            ),
            device_info=DeviceInfo(
                user_agent=request.headers.get("User-Agent"),
                ip_address=request.client.host
            )
        )
        
        return LoginResponse(
            access_token=result.access_token,
            refresh_token=result.refresh_token,
            token_type="bearer",
            expires_in=result.expires_in,
            user=result.user
        )
    except AuthenticationError as e:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except AccountSuspendedError:
        raise HTTPException(
            status_code=403,
            detail="Account is suspended"
        )
    except TwoFactorRequiredError as e:
        raise HTTPException(
            status_code=428,  # Precondition Required
            detail="Two-factor authentication required",
            headers={"X-2FA-Token": e.temp_token}
        )

@router.post("/logout")
async def logout(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Logout current user."""
    from pattern_stack.features.sessions.service import SessionService
    
    session_service = SessionService()
    await session_service.revoke_user_sessions(db, current_user.id)
    
    # Clear cookies if using cookie auth
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    
    return {"message": "Successfully logged out"}

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_data: RefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """Refresh access token using refresh token."""
    from pattern_stack.features.auth.service import AuthService
    
    auth_service = AuthService()
    
    try:
        tokens = await auth_service.refresh_tokens(
            db=db,
            refresh_token=refresh_data.refresh_token
        )
        return TokenResponse(
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
            token_type="bearer",
            expires_in=tokens.expires_in
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token"
        )

@router.post("/verify-email/{token}")
async def verify_email(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Verify email address using token."""
    from pattern_stack.molecules.workflows.user_lifecycle import UserLifecycleWorkflow
    
    workflow = UserLifecycleWorkflow()
    
    try:
        result = await workflow.activate_user(
            db=db,
            verification_token=token
        )
        return {"message": "Email verified successfully"}
    except InvalidTokenError:
        raise HTTPException(status_code=400, detail="Invalid or expired token")

@router.post("/forgot-password")
async def forgot_password(
    email: str,
    db: AsyncSession = Depends(get_db)
):
    """Request password reset."""
    from pattern_stack.molecules.workflows.user_lifecycle import UserLifecycleWorkflow
    
    workflow = UserLifecycleWorkflow()
    
    # Always return success to avoid user enumeration
    try:
        await workflow.initiate_password_reset(db=db, email=email)
    except Exception:
        pass  # Silently fail to avoid enumeration
    
    return {"message": "If the email exists, a reset link has been sent"}

@router.post("/reset-password")
async def reset_password(
    token: str,
    new_password: str,
    db: AsyncSession = Depends(get_db)
):
    """Reset password using token."""
    from pattern_stack.molecules.workflows.user_lifecycle import UserLifecycleWorkflow
    
    workflow = UserLifecycleWorkflow()
    
    try:
        await workflow.reset_password(
            db=db,
            reset_token=token,
            new_password=new_password
        )
        return {"message": "Password reset successfully"}
    except InvalidTokenError:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
```

### 5. Router Aggregation

```python
# organisms/api/v1/__init__.py
from fastapi import APIRouter
from .auth import router as auth_router
from .users import router as users_router
from .health import router as health_router

router = APIRouter()

# Include all v1 routers
router.include_router(auth_router)
router.include_router(users_router)
router.include_router(health_router)
```

### 6. Health Check Endpoints

```python
# organisms/api/v1/health.py
from fastapi import APIRouter, Depends
from pattern_stack.atoms.data.session import async_session

router = APIRouter(prefix="/health", tags=["Health"])

@router.get("/")
async def health_check():
    """Basic health check."""
    return {"status": "healthy"}

@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Check if service is ready to accept requests."""
    try:
        # Check database connection
        await db.execute("SELECT 1")
        return {"status": "ready", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail="Service not ready")
```

## Middleware Configuration

```python
# organisms/api/middleware/__init__.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .auth import AuthMiddleware
from .logging import LoggingMiddleware

def setup_middleware(app: FastAPI) -> None:
    """Configure all middleware."""
    
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Custom auth middleware
    app.add_middleware(AuthMiddleware)
    
    # Request/response logging
    app.add_middleware(LoggingMiddleware)
```

## Error Handling

All errors are handled consistently using atoms:

```python
from pattern_stack.atoms.api.exceptions import (
    NotFoundError,
    ValidationError,
    PermissionError,
    AuthenticationError
)

# These map to appropriate HTTP status codes:
# NotFoundError -> 404
# ValidationError -> 400
# PermissionError -> 403
# AuthenticationError -> 401
```

## Testing

```python
# pattern_stack/__tests__/organisms/api/test_users.py
import pytest
from httpx import AsyncClient
from fastapi import status

@pytest.mark.asyncio
async def test_list_users(client: AsyncClient, auth_headers):
    """Test listing users endpoint."""
    response = await client.get("/api/v1/users", headers=auth_headers)
    assert response.status_code == status.HTTP_200_OK
    assert "data" in response.json()
    assert "pagination" in response.json()

@pytest.mark.asyncio
async def test_create_user_requires_permission(client: AsyncClient, user_headers):
    """Test that creating user requires permission."""
    response = await client.post(
        "/api/v1/users",
        json={"name": "Test", "email": "test@example.com"},
        headers=user_headers
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN
```

## Key Design Principles

1. **Thin Layer**: Organisms only handle HTTP concerns
2. **Dependency Injection**: All components injected via FastAPI dependencies
3. **No Business Logic**: All logic in molecules/features
4. **Consistent Responses**: Use atoms response utilities
5. **Explicit Routing**: No magic, all routes defined explicitly
6. **Error Propagation**: Catch domain exceptions, return HTTP errors
7. **Testable**: Each endpoint independently testable

## Implementation Order

1. Dependencies (database, auth, entities)
2. Authentication endpoints
3. User CRUD endpoints
4. User-specific endpoints (suspend, reactivate)
5. Health checks
6. Middleware
7. Tests

## Notes

- This implementation is fully explicit - no auto-generation
- Serves as reference implementation for Pattern Stack
- All business logic stays in molecules layer
- HTTP layer only translates between HTTP and domain
- Use FastAPI's dependency injection throughout
- Follow RESTful conventions for status codes and methods