"""AuthAPI molecule for authentication business logic.

This module provides the business logic layer for authentication,
composing UserService with security primitives from atoms.

Architecture:
    Router (/login)
      → AuthAPI.login() [business logic - THIS MODULE]
        → UserService.get_by_email() [data]
        → verify_password() [atom]
        → create_access_token() [atom]
"""

from typing import TYPE_CHECKING

from pattern_stack.atoms.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    validate_password_strength,
    verify_password,
)
from pattern_stack.features.auth.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidRefreshTokenError,
    WeakPasswordError,
)
from pattern_stack.features.auth.schemas import (
    AuthResult,
    LoginRequest,
    RefreshResult,
    RegisterRequest,
)
from pattern_stack.features.users import User, UserCreate, UserService

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class AuthAPI:
    """Authentication business logic layer.

    Composes UserService + security atoms to provide authentication operations.
    This class contains NO HTTP concerns - that's the router's job.

    Example:
        >>> # Create AuthAPI with dependencies
        >>> user_service = UserService()
        >>> auth_api = AuthAPI(user_service)
        >>>
        >>> # Use in router
        >>> @router.post("/login")
        >>> async def login(request: LoginRequest, db: AsyncSession):
        >>>     result = await auth_api.login(db, request)
        >>>     if not result:
        >>>         raise HTTPException(401, "Invalid credentials")
        >>>     return result.to_token_response()
    """

    def __init__(self, user_service: UserService | None = None) -> None:
        """Initialize AuthAPI with dependencies.

        Args:
            user_service: UserService instance for user data operations.
                         If not provided, creates a new instance.
        """
        self.user_service = user_service or UserService()

    async def login(
        self,
        db: "AsyncSession",
        credentials: LoginRequest,
    ) -> AuthResult | None:
        """Authenticate user with email and password.

        Args:
            db: Database session
            credentials: Login credentials (email + password)

        Returns:
            AuthResult with tokens if successful, None if invalid credentials
        """
        # Get user by email
        user = await self.user_service.get_by_email(db, credentials.email)

        if not user:
            return None

        # Check if user has a password (not OAuth-only)
        if not user.password_hash:
            return None

        # Verify password
        if not verify_password(credentials.password, user.password_hash):
            return None

        # Check if user is active
        if not user.is_active:
            return None

        # Generate tokens
        return self._create_auth_result(user)

    async def register(
        self,
        db: "AsyncSession",
        data: RegisterRequest,
    ) -> AuthResult:
        """Register a new user.

        Args:
            db: Database session
            data: Registration data (name, email, password)

        Returns:
            AuthResult with tokens for the new user

        Raises:
            WeakPasswordError: If password is too weak
            EmailAlreadyRegisteredError: If email already exists
        """
        # Validate password strength
        is_valid, errors = validate_password_strength(data.password)
        if not is_valid:
            raise WeakPasswordError(errors)

        # Check if email already exists
        existing = await self.user_service.get_by_email(db, data.email)
        if existing:
            raise EmailAlreadyRegisteredError(data.email)

        # Hash password
        password_hash = get_password_hash(data.password)

        # Create user
        user_create = UserCreate(
            first_name=data.first_name,
            last_name=data.last_name,
            email=data.email,
            password_hash=password_hash,
        )

        user = await self.user_service.create(db, user_create)

        # Generate tokens
        return self._create_auth_result(user)

    async def refresh_tokens(
        self,
        db: "AsyncSession",
        refresh_token: str,
    ) -> RefreshResult:
        """Generate new access token from refresh token.

        Args:
            db: Database session
            refresh_token: Valid refresh token

        Returns:
            RefreshResult with new access token

        Raises:
            InvalidRefreshTokenError: If refresh token is invalid, expired, user not found, or user is inactive
        """
        from uuid import UUID

        # Decode and validate refresh token
        payload = decode_token(refresh_token)

        if not payload:
            raise InvalidRefreshTokenError("Invalid or expired refresh token")

        # Check token type
        if payload.get("type") != "refresh":
            raise InvalidRefreshTokenError("Not a refresh token")

        # Get user ID from token
        user_id_str = payload.get("sub")
        if not user_id_str:
            raise InvalidRefreshTokenError("Invalid token payload")

        # Convert user_id to UUID
        try:
            user_id = UUID(user_id_str)
        except ValueError as e:
            raise InvalidRefreshTokenError("Invalid token payload") from e

        # Verify user exists and is active
        user = await self.user_service.get(db, user_id)

        if not user:
            raise InvalidRefreshTokenError("User not found")

        if not user.is_active:
            raise InvalidRefreshTokenError("User is not active")

        # Generate new access token
        access_token = create_access_token(user_id_str)

        return RefreshResult(access_token=access_token)

    async def get_current_user(
        self,
        db: "AsyncSession",
        access_token: str,
    ) -> User | None:
        """Get user from access token.

        Args:
            db: Database session
            access_token: Valid access token

        Returns:
            User if token is valid and user exists, None otherwise
        """
        from uuid import UUID

        # Decode token
        payload = decode_token(access_token)

        if not payload:
            return None

        # Check token type
        if payload.get("type") != "access":
            return None

        # Get user ID
        user_id_str = payload.get("sub")
        if not user_id_str:
            return None

        try:
            user_id = UUID(user_id_str)
        except ValueError:
            return None

        # Get user
        user = await self.user_service.get(db, user_id)

        # Check if active
        if user and not user.is_active:
            return None

        return user

    def _create_auth_result(self, user: User) -> AuthResult:
        """Create AuthResult with tokens for a user.

        Args:
            user: User to create tokens for

        Returns:
            AuthResult with access and refresh tokens
        """
        user_id = str(user.id)

        return AuthResult(
            user_id=user.id,
            user_email=user.email,
            user_first_name=user.first_name,
            user_last_name=user.last_name,
            user_display_name=user.display_name,
            user_reference_number=user.reference_number,
            access_token=create_access_token(user_id),
            refresh_token=create_refresh_token(user_id),
        )
