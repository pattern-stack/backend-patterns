"""Auth router factory for authentication endpoints.

This module provides a factory function for creating standardized authentication
endpoints (login, register, refresh, me) that can be included in any FastAPI
application.

Example:
    >>> from pattern_stack.organisms.api.auth_router import create_auth_router
    >>> from pattern_stack.atoms.data.session import get_session_manager
    >>>
    >>> # Create session dependency
    >>> session_manager = get_session_manager()
    >>> async def get_db():
    ...     async with session_manager.get_session() as session:
    ...         yield session
    >>>
    >>> # Create auth router with session dependency
    >>> auth_router = create_auth_router(
    ...     prefix="/auth",
    ...     get_session=get_db,
    ... )
    >>>
    >>> # Include in app
    >>> app.include_router(auth_router)
    >>>
    >>> # Endpoints created:
    >>> # POST /auth/login    - Login with email/password
    >>> # POST /auth/register - Create new account
    >>> # POST /auth/refresh  - Refresh access token
    >>> # GET  /auth/me       - Get current user

Security Notes:
    Rate limiting is NOT included in this router. Authentication endpoints
    are common targets for brute-force attacks. Consumers MUST implement
    rate limiting at the application or infrastructure level.

    Recommended limits:
    - /login: 5 attempts per minute per IP
    - /register: 3 attempts per minute per IP
    - /refresh: 10 requests per minute per user

    Example using slowapi:
        >>> from slowapi import Limiter
        >>> from slowapi.util import get_remote_address
        >>> limiter = Limiter(key_func=get_remote_address)
        >>> # Apply to individual routes after including router
"""

from collections.abc import AsyncGenerator, Callable, Sequence
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.auth.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidRefreshTokenError,
    WeakPasswordError,
)
from pattern_stack.features.auth.schemas import (
    LoginRequest,
    RefreshRequest,
    RefreshResult,
    RegisterRequest,
    TokenResponse,
)
from pattern_stack.features.users.schemas import UserResponse
from pattern_stack.molecules.apis.auth import AuthAPI


def create_auth_router(
    get_session: Callable[..., AsyncGenerator[AsyncSession, None]],
    prefix: str = "/auth",
    tags: Sequence[str] | None = None,
    auth_api: AuthAPI | None = None,
) -> APIRouter:
    """Create authentication router with standard endpoints.

    Creates an APIRouter with login, register, refresh, and me endpoints.
    The router uses AuthAPI for business logic and can be customized with
    different prefixes and tags.

    Warning:
        This router does NOT include rate limiting. Authentication endpoints
        should be rate-limited to prevent brute-force attacks. Implement
        rate limiting at the application level using middleware like slowapi
        or at the infrastructure level (nginx, API gateway, etc.).

    Args:
        get_session: FastAPI dependency function that yields AsyncSession
        prefix: URL prefix for auth endpoints (default: "/auth")
        tags: OpenAPI tags for the router (default: ["auth"])
        auth_api: AuthAPI instance to use (creates new one if not provided)

    Returns:
        Configured APIRouter with authentication endpoints

    Example:
        >>> auth_router = create_auth_router(
        ...     get_session=get_db,
        ...     prefix="/api/auth",
        ...     tags=["authentication"],
        ... )
        >>> app.include_router(auth_router)
    """
    tag_list: list[Any] = list(tags) if tags else ["auth"]
    router = APIRouter(prefix=prefix, tags=tag_list)
    api = auth_api or AuthAPI()
    bearer_scheme = HTTPBearer()

    @router.post(
        "/login",
        response_model=TokenResponse,
        summary="Login with email and password",
        description="Authenticate user with email and password credentials.",
        responses={
            200: {"description": "Login successful"},
            401: {"description": "Invalid credentials"},
        },
    )
    async def login(
        credentials: LoginRequest,
        db: Annotated[AsyncSession, Depends(get_session)],
    ) -> TokenResponse:
        """Authenticate user and return tokens."""
        result = await api.login(db, credentials)

        if not result:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return result.to_token_response()

    @router.post(
        "/register",
        response_model=TokenResponse,
        status_code=status.HTTP_201_CREATED,
        summary="Register new user",
        description="Create a new user account with email and password.",
        responses={
            201: {"description": "Registration successful"},
            400: {"description": "Invalid registration data"},
            409: {"description": "Email already registered"},
        },
    )
    async def register(
        data: RegisterRequest,
        db: Annotated[AsyncSession, Depends(get_session)],
    ) -> TokenResponse:
        """Register new user and return tokens."""
        try:
            result = await api.register(db, data)
            return result.to_token_response()
        except EmailAlreadyRegisteredError as e:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            ) from e
        except WeakPasswordError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            ) from e

    @router.post(
        "/refresh",
        response_model=RefreshResult,
        summary="Refresh access token",
        description="Exchange a refresh token for a new access token.",
        responses={
            200: {"description": "Token refreshed successfully"},
            401: {"description": "Invalid or expired refresh token"},
        },
    )
    async def refresh(
        request: RefreshRequest,
        db: Annotated[AsyncSession, Depends(get_session)],
    ) -> RefreshResult:
        """Refresh access token using refresh token."""
        try:
            return await api.refresh_tokens(db, request.refresh_token)
        except InvalidRefreshTokenError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
                headers={"WWW-Authenticate": "Bearer"},
            ) from e

    @router.get(
        "/me",
        response_model=UserResponse,
        summary="Get current user",
        description="Get the currently authenticated user's profile.",
        responses={
            200: {"description": "Current user profile"},
            401: {"description": "Not authenticated or invalid token"},
        },
    )
    async def get_me(
        credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
        db: Annotated[AsyncSession, Depends(get_session)],
    ) -> UserResponse:
        """Get current authenticated user."""
        user = await api.get_current_user(db, credentials.credentials)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return UserResponse.model_validate(user)

    return router
