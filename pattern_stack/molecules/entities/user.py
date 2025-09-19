"""User Entity - Rich domain object that composes multiple services.

The User Entity orchestrates UserService, AuthService, and PermissionService
to provide a complete user domain object with business logic.
"""

import asyncio
import logging
from datetime import UTC, datetime
from enum import Enum
from typing import Any, TypedDict, cast
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.cache import get_cache
from pattern_stack.atoms.security.hashing import (
    validate_password_strength,
    verify_password,
)
from pattern_stack.atoms.validators import validate_email
from pattern_stack.features.auth.service import AuthService
from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import UserCreate, UserUpdate
from pattern_stack.features.users.service import UserService

logger = logging.getLogger(__name__)


class SubscriptionTier(str, Enum):
    """Subscription tier levels."""

    FREE = "free"
    PREMIUM = "premium"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class UserRole(str, Enum):
    """User role types."""

    USER = "user"
    MODERATOR = "moderator"
    ADMIN = "admin"


# Constants
PREMIUM_TIERS = [
    SubscriptionTier.PREMIUM,
    SubscriptionTier.PRO,
    SubscriptionTier.ENTERPRISE,
]
DEFAULT_PERMISSIONS = ["users.read", "users.write"]
DEFAULT_ROLE = UserRole.USER

# Profile completeness fields (configurable)
PROFILE_FIELDS = [
    "email",
    "username",
    "first_name",
    "last_name",
    "display_name",
    "bio",
    "avatar_url",
    "timezone",
    "locale",
]


class UserEnrichedData(TypedDict):
    """Type definition for enriched user data."""

    user: User
    permissions: list[str]
    active_sessions: list[dict[str, Any]]
    metadata: dict[str, Any]


class UserEntity:
    """User Entity that composes multiple services for rich domain operations.

    This entity orchestrates:
    - UserService: Core user CRUD operations
    - AuthService: Authentication and session management
    - PermissionService: Role and permission management (stubbed)
    """

    def __init__(
        self,
        user_service: UserService | None = None,
        auth_service: AuthService | None = None,
        permission_service: Any | None = None,
    ) -> None:
        """Initialize User Entity with service dependencies.

        Args:
            user_service: Optional UserService instance
            auth_service: Optional AuthService instance
            permission_service: Optional PermissionService instance (stubbed)
        """
        self.user_service = user_service or UserService()
        self.auth_service = auth_service or AuthService()
        # Stub out permission service for now
        self.permission_service = (
            permission_service or self._create_stub_permission_service()
        )

    def _create_stub_permission_service(self) -> Any:
        """Create a stub permission service for now.

        TODO: Replace with actual PermissionService when permissions feature is implemented (BE-40)

        Note: This is a temporary implementation that returns hardcoded values.
        All methods will be replaced with actual database operations.
        """

        class StubPermissionService:
            """Temporary stub for permission service.

            WARNING: This is a stub implementation with hardcoded values.
            It provides placeholder functionality until the actual
            permissions feature is implemented in BE-40.
            """

            async def assign_default_role(self, session: Any, user_id: UUID) -> None:
                """Assign default role to user.

                TODO (BE-40): Implement actual role assignment in database.
                Currently only logs the operation.
                """
                logger.debug(f"Stub: Would assign default role to user {user_id}")

            async def get_user_permissions(
                self, session: Any, user_id: UUID
            ) -> list[str]:
                """Get user permissions.

                TODO (BE-40): Fetch actual permissions from database.
                Currently returns hardcoded default permissions.

                Returns:
                    list[str]: Hardcoded default permissions ["users.read", "users.write"]
                """
                logger.debug(f"Stub: Returning default permissions for user {user_id}")
                return DEFAULT_PERMISSIONS.copy()

            async def remove_all_permissions(self, session: Any, user_id: UUID) -> None:
                """Remove all user permissions.

                TODO (BE-40): Implement actual permission removal from database.
                Currently only logs the operation.
                """
                logger.debug(f"Stub: Would remove all permissions for user {user_id}")

            async def user_has_permission(
                self, session: Any, user_id: UUID, permission: str
            ) -> bool:
                """Check if user has specific permission.

                TODO (BE-40): Check actual permissions from database.
                Currently only checks against hardcoded defaults.

                Returns:
                    bool: True if permission is in default permissions, False otherwise
                """
                return permission in DEFAULT_PERMISSIONS

            async def get_user_roles(self, session: Any, user_id: UUID) -> list[str]:
                """Get user roles.

                TODO (BE-40): Fetch actual roles from database.
                Currently returns hardcoded default role.

                Returns:
                    list[str]: Hardcoded default role ["user"]
                """
                return [str(DEFAULT_ROLE)]

        return StubPermissionService()

    # ============================================================
    # CRUD Operations with Orchestration
    # ============================================================

    async def create_user(self, session: AsyncSession, user_data: UserCreate) -> User:
        """Create a new user with complete setup.

        This orchestrates:
        1. Input validation (email format, password strength)
        2. Password hashing
        3. User creation
        4. Default role assignment
        5. Welcome email trigger (if enabled) - TODO: Implement (BE-XXX)

        Args:
            session: Database session
            user_data: User creation data

        Returns:
            Created user instance

        Raises:
            ValueError: If validation fails or user already exists

        Example:
            >>> user_data = UserCreate(
            ...     email="user@example.com",
            ...     password="SecurePass123!",
            ...     first_name="John",
            ...     last_name="Doe"
            ... )
            >>> user = await entity.create_user(session, user_data)
        """
        # Validate email format
        try:
            validate_email(user_data.email)
        except Exception as e:
            raise ValueError(f"Invalid email format: {e}") from e

        # Validate password strength
        is_valid, errors = validate_password_strength(user_data.password)
        if not is_valid:
            raise ValueError(f"Password validation failed: {'; '.join(errors)}")

        try:
            # Create the user - the service handles password hashing internally
            user = await self.user_service.create_user(session, user_data)

            # Assign default role
            await self.permission_service.assign_default_role(session, user.id)

            # TODO (BE-41): Trigger welcome email when email service is implemented
            # await self.email_service.send_welcome_email(user)

            logger.info(f"Created user entity: {user.email}")
            return user

        except IntegrityError as e:
            await session.rollback()
            # Use robust error parsing
            error_msg = self._parse_integrity_error(e)
            if error_msg:
                raise ValueError(error_msg) from e
            # If we can't parse it, log and re-raise with generic message
            logger.error(f"Unhandled IntegrityError: {e}")
            raise ValueError("Unable to create user due to data conflict") from e

    async def get_user_enriched(
        self, session: AsyncSession, user_id: UUID, use_cache: bool = True
    ) -> UserEnrichedData | None:
        """Get user with enriched data from multiple services.

        This method uses caching to improve performance for frequently
        accessed user data. The cache has a 2-minute TTL to balance
        freshness with performance.

        Args:
            session: Database session
            user_id: User ID to fetch
            use_cache: Whether to use cache (default: True)

        Returns:
            Dictionary with user data, permissions, and active sessions
            None if user not found

        Performance target: <50ms for complete enrichment (<5ms with cache hit)

        Example:
            >>> enriched = await entity.get_user_enriched(session, user_id)
            >>> print(enriched["permissions"])
            >>> print(enriched["metadata"]["profile_completeness"])
        """
        # Try to get from cache first
        cache_key = f"user_enriched:{user_id}"
        cache = None
        if use_cache:
            try:
                cache = get_cache()
                cached_data = await cache.get(cache_key, namespace="user_enriched")
                if cached_data is not None:
                    logger.debug(f"Cache hit for user {user_id}")
                    return cast("UserEnrichedData", cached_data)
            except Exception as e:
                # Log cache error but continue without cache
                logger.warning(f"Cache get failed for user {user_id}: {e}")
                cache = None

        # Get base user data first to check if user exists
        user = await self.user_service.get_user(session, user_id)
        if not user:
            return None

        # Fetch enrichment data in parallel for better performance
        # Using asyncio.gather for concurrent execution
        tasks = [
            self.permission_service.get_user_permissions(session, user_id),
            # TODO (BE-42): Add get_active_sessions when auth service is ready
            # self.auth_service.get_active_sessions(session, user_id),
        ]

        # Execute all tasks in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle results with error checking
        permissions: list[str] = []
        if not isinstance(results[0], Exception):
            # Cast the result since we know it's not an Exception
            permissions = cast("list[str]", results[0])
        else:
            logger.warning(
                f"Failed to fetch permissions for user {user_id}: {results[0]}"
            )

        active_sessions: list[
            dict[str, Any]
        ] = []  # Will be results[1] when implemented

        enriched_data = UserEnrichedData(
            user=user,
            permissions=permissions,
            active_sessions=active_sessions,
            metadata={
                "profile_completeness": self.get_profile_completeness(user),
                "account_age_days": self._calculate_account_age_days(user),
                "is_premium": self.is_premium_user(user),
                # TODO (BE-43): Add more metadata (last_login, subscription_info, etc.)
            },
        )

        # Cache the result
        if use_cache and cache is not None:
            try:
                await cache.set(
                    cache_key,
                    enriched_data,
                    ttl=120,  # 2 minutes TTL in seconds
                    namespace="user_enriched",
                )
                logger.debug(f"Cached enriched data for user {user_id}")
            except Exception as e:
                # Log cache error but continue
                logger.warning(f"Cache set failed for user {user_id}: {e}")

        return enriched_data

    def _calculate_account_age_days(self, user: User) -> int:
        """Calculate account age in days.

        Args:
            user: User instance

        Returns:
            Number of days since account creation
        """
        if not user.created_at:
            return 0
        # Ensure timezone-aware comparison
        now = (
            datetime.now(UTC)
            if user.created_at.tzinfo
            else datetime.now(UTC).replace(tzinfo=None)
        )
        return max(0, (now - user.created_at).days)

    async def update_user(
        self, session: AsyncSession, user_id: UUID, updates: UserUpdate
    ) -> User:
        """Update user with validation and audit logging.

        Args:
            session: Database session
            user_id: User ID to update
            updates: Update data

        Returns:
            Updated user instance

        Raises:
            ValueError: If user not found or validation fails

        Example:
            >>> updates = UserUpdate(first_name="Jane", timezone="UTC")
            >>> updated_user = await entity.update_user(session, user_id, updates)
        """
        # Validate email if being updated
        if updates.email is not None:
            try:
                validate_email(updates.email)
            except Exception as e:
                raise ValueError(f"Invalid email format: {e}") from e
        # Verify user exists
        user = await self.user_service.get_user(session, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Apply updates - pass the UserUpdate directly
        updated_user = await self.user_service.update_user(session, user_id, updates)

        # Invalidate cache for this user
        try:
            cache = get_cache()
            await cache.delete(f"user_enriched:{user_id}", namespace="user_enriched")
        except Exception as e:
            # Log cache error but continue
            logger.warning(f"Cache invalidation failed for user {user_id}: {e}")

        logger.info(f"Updated user entity: {user_id}")
        return updated_user

    async def delete_user(
        self, session: AsyncSession, user_id: UUID, cascade: bool = False
    ) -> bool:
        """Delete user with optional cascade operations.

        Args:
            session: Database session
            user_id: User ID to delete
            cascade: If True, clean up all related data

        Returns:
            True if deleted successfully
        """
        if cascade:
            # TODO (BE-46): Revoke all auth tokens when auth service is ready
            # await self.auth_service.revoke_all_tokens(session, user_id)

            # Remove all permissions
            await self.permission_service.remove_all_permissions(session, user_id)

            # TODO (BE-47): Clean up related data (sessions, preferences, etc.)
            # await self._cleanup_user_data(session, user_id)

        # Delete the user
        result = await self.user_service.delete_user(session, user_id)

        if result:
            # Invalidate cache for this user
            try:
                cache = get_cache()
                await cache.delete(
                    f"user_enriched:{user_id}", namespace="user_enriched"
                )
            except Exception as e:
                # Log cache error but continue
                logger.warning(
                    f"Cache invalidation failed for deleted user {user_id}: {e}"
                )

            logger.info(f"Deleted user entity: {user_id} (cascade={cascade})")

        return result

    # ============================================================
    # Business Logic Methods
    # ============================================================

    def calculate_age(self, user: User) -> int | None:
        """Calculate user's age from birth date.

        Args:
            user: User instance

        Returns:
            Age in years or None if birth_date not set

        Example:
            >>> age = entity.calculate_age(user)
            >>> print(f"User is {age} years old")
        """
        if not hasattr(user, "birth_date"):
            return None

        birth_date = getattr(user, "birth_date", None)
        if not birth_date:
            return None

        today = datetime.now(UTC).date()

        # Handle timezone-aware dates properly
        if hasattr(birth_date, "date"):
            birth_date = birth_date.date()

        age: int = today.year - birth_date.year

        # Adjust for birthday not yet occurred this year
        if (today.month, today.day) < (birth_date.month, birth_date.day):
            age -= 1

        return int(age)

    def is_premium_user(self, user: User) -> bool:
        """Check if user has premium subscription.

        Args:
            user: User instance

        Returns:
            True if user has premium tier subscription

        Example:
            >>> if entity.is_premium_user(user):
            ...     print("User has premium features")
        """
        if not hasattr(user, "subscription_tier"):
            return False
        return user.subscription_tier in [tier.value for tier in PREMIUM_TIERS]

    def get_full_name(self, user: User) -> str:
        """Get user's full name.

        Args:
            user: User instance

        Returns:
            Full name or display name
        """
        if user.first_name and user.last_name:
            return f"{user.first_name} {user.last_name}"
        return user.display_name or user.username or user.email

    def get_profile_completeness(self, user: User) -> int:
        """Calculate profile completeness percentage.

        Args:
            user: User instance

        Returns:
            Percentage of profile completion (0-100)
        """
        completed = sum(
            1
            for field in PROFILE_FIELDS
            if hasattr(user, field) and getattr(user, field)
        )

        return int((completed / len(PROFILE_FIELDS)) * 100)

    # ============================================================
    # Security Operations
    # ============================================================

    async def authenticate_user(
        self, session: AsyncSession, email: str, password: str
    ) -> dict[str, Any]:
        """Authenticate user and create session.

        Args:
            session: Database session
            email: User email
            password: Plain text password

        Returns:
            Dictionary with user, token, and refresh token

        Raises:
            ValueError: If credentials are invalid or account is inactive

        Example:
            >>> auth_result = await entity.authenticate_user(
            ...     session, "user@example.com", "SecurePass123!"
            ... )
            >>> print(auth_result["token"])
        """
        # Validate email format
        try:
            validate_email(email)
        except Exception as e:
            # Don't reveal if email exists or not
            raise ValueError("Invalid credentials") from e
        # Get user by email
        user = await self.user_service.get_by_email(session, email)
        if not user:
            raise ValueError("Invalid credentials")

        # Verify password (never log the actual password)
        if not verify_password(password, user.hashed_password):
            # Log authentication failure without exposing password
            logger.warning(f"Authentication failed for email: {email}")
            raise ValueError("Invalid credentials")

        # Check if account is active
        if not user.is_active:
            raise ValueError("Account is inactive")

        # TODO (BE-44): Implement actual token generation when auth service is ready
        # tokens = await self.auth_service.create_session(session, user.id)
        tokens = {
            "token": "jwt_token_stub",  # Stub value - will be replaced
            "refresh": "refresh_token_stub",  # Stub value - will be replaced
        }

        return {"user": user, "token": tokens["token"], "refresh": tokens["refresh"]}

    async def change_password(
        self,
        session: AsyncSession,
        user_id: UUID,
        current_password: str,
        new_password: str,
    ) -> bool:
        """Change user password with validation.

        Args:
            session: Database session
            user_id: User ID
            current_password: Current password for verification
            new_password: New password to set

        Returns:
            True if password changed successfully

        Raises:
            ValueError: If current password is incorrect or new password is invalid

        Example:
            >>> success = await entity.change_password(
            ...     session, user_id, "OldPass123!", "NewPass456!"
            ... )
        """
        # Validate new password strength
        is_valid, errors = validate_password_strength(new_password)
        if not is_valid:
            raise ValueError(f"New password validation failed: {'; '.join(errors)}")

        # Use the UserService's change_password method which handles verification and hashing
        try:
            result = await self.user_service.change_password(
                session, user_id, current_password, new_password
            )

            if result:
                # TODO (BE-45): Revoke existing sessions for security when auth service is ready
                # await self.auth_service.revoke_all_tokens(session, user_id)
                logger.info(f"Password changed for user: {user_id}")

            return result
        except ValueError as e:
            # Re-raise with sanitized message (no password details)
            error_msg = str(e).lower()
            if "incorrect" in error_msg or "invalid" in error_msg:
                raise ValueError("Current password is incorrect") from e
            raise ValueError("Password change failed") from e

    # ============================================================
    # Permission Operations
    # ============================================================

    async def check_permission(
        self, session: AsyncSession, user_id: UUID, permission: str
    ) -> bool:
        """Check if user has specific permission.

        Args:
            session: Database session
            user_id: User ID
            permission: Permission to check

        Returns:
            True if user has permission
        """
        result = await self.permission_service.user_has_permission(
            session, user_id, permission
        )
        return bool(result)

    async def get_user_roles(self, session: AsyncSession, user_id: UUID) -> list[str]:
        """Get user's assigned roles.

        Args:
            session: Database session
            user_id: User ID

        Returns:
            List of role names
        """
        result = await self.permission_service.get_user_roles(session, user_id)

        return list(result) if result else []

    async def list_users(
        self,
        session: AsyncSession,
        offset: int = 0,
        limit: int = 100,
        is_active: bool | None = None,
        is_superuser: bool | None = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> tuple[list[User], int]:
        """List users with pagination and filtering.

        This method delegates to UserService.list_users for efficient
        database queries with proper pagination support.

        Args:
            session: Database session
            offset: Number of records to skip
            limit: Maximum number of records to return
            is_active: Filter by active status (None for all)
            is_superuser: Filter by superuser status (None for all)
            order_by: Field to order by ('created_at', 'email', 'username')
            order_desc: Whether to order in descending order

        Returns:
            Tuple of (users list, total count) for proper pagination

        Performance target: <100ms for typical pagination queries
        """
        return await self.user_service.list_users(
            session,
            offset=offset,
            limit=limit,
            is_active=is_active,
            is_superuser=is_superuser,
            order_by=order_by,
            order_desc=order_desc,
        )

    # ============================================================
    # Helper Methods
    # ============================================================

    def _parse_integrity_error(self, error: IntegrityError) -> str | None:
        """Parse IntegrityError to provide user-friendly messages.

        Args:
            error: The IntegrityError exception

        Returns:
            User-friendly error message or None if cannot parse
        """
        # Get the original database error if available
        orig_error = getattr(error, "orig", None)
        error_str = str(orig_error).lower() if orig_error else str(error).lower()

        # Define constraint mappings for different databases
        constraint_patterns = {
            # PostgreSQL constraint names
            "users_email_key": "User with this email already exists",
            "users_username_key": "User with this username already exists",
            "ix_users_email": "User with this email already exists",
            "ix_users_username": "User with this username already exists",
            # Generic patterns for all databases
            "duplicate key value violates unique constraint": {
                "email": "User with this email already exists",
                "username": "User with this username already exists",
            },
            "duplicate entry": {
                "email": "User with this email already exists",
                "username": "User with this username already exists",
            },
            "unique constraint failed": {
                "users.email": "User with this email already exists",
                "users.username": "User with this username already exists",
            },
        }

        # Check for specific constraint names first
        for constraint_name, message in constraint_patterns.items():
            if isinstance(message, str) and constraint_name in error_str:
                return message
            if isinstance(message, dict) and constraint_name in error_str:
                for field, field_message in message.items():
                    if field in error_str:
                        return cast("str", field_message)

        # Foreign key violations
        if "foreign key constraint" in error_str:
            if "parent_id" in error_str:
                return "Referenced parent user does not exist"
            return "Referenced resource does not exist"

        # Check constraint violations
        if "check constraint" in error_str:
            if "age" in error_str or "birth_date" in error_str:
                return "Invalid birth date or age"
            return "Data validation constraint failed"

        # Generic fallback patterns
        if "duplicate" in error_str:
            if "email" in error_str:
                return "User with this email already exists"
            if "username" in error_str:
                return "User with this username already exists"

        return None
