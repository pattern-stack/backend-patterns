"""User Entity - Rich domain object that composes multiple services.

The User Entity orchestrates UserService, AuthService, and PermissionService
to provide a complete user domain object with business logic.
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.auth.service import AuthService
from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import UserCreate, UserUpdate
from pattern_stack.features.users.service import UserService

logger = logging.getLogger(__name__)


class UserEntity:
    """User Entity that composes multiple services for rich domain operations.

    This entity orchestrates:
    - UserService: Core user CRUD operations
    - AuthService: Authentication and session management
    - PermissionService: Role and permission management (stubbed)
    """

    def __init__(
        self,
        user_service: Optional[UserService] = None,
        auth_service: Optional[AuthService] = None,
        permission_service: Optional[Any] = None,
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
        self.permission_service = permission_service or self._create_stub_permission_service()

    def _create_stub_permission_service(self) -> Any:
        """Create a stub permission service for now."""
        class StubPermissionService:
            async def assign_default_role(self, session: Any, user_id: UUID) -> None:
                pass

            async def get_user_permissions(self, session: Any, user_id: UUID) -> list[str]:
                return ["users.read", "users.write"]

            async def remove_all_permissions(self, session: Any, user_id: UUID) -> None:
                pass

            async def user_has_permission(self, session: Any, user_id: UUID, permission: str) -> bool:
                return permission in ["users.read", "users.write"]

            async def get_user_roles(self, session: Any, user_id: UUID) -> list[str]:
                return ["user"]

        return StubPermissionService()

    # ============================================================
    # CRUD Operations with Orchestration
    # ============================================================

    async def create_user(
        self,
        session: AsyncSession,
        user_data: UserCreate
    ) -> User:
        """Create a new user with complete setup.

        This orchestrates:
        1. Password hashing
        2. User creation
        3. Default role assignment
        4. Welcome email trigger (if enabled)

        Args:
            session: Database session
            user_data: User creation data

        Returns:
            Created user instance

        Raises:
            ValueError: If user with email already exists
        """
        try:
            # Hash the password before creation
            hashed_password = self.auth_service.hash_password(user_data.password)

            # Create user dict with hashed password
            user_dict = user_data.model_dump(exclude={"password"})
            user_dict["hashed_password"] = hashed_password

            # Create the user
            user = await self.user_service.create_user(session, user_dict)

            # Assign default role
            await self.permission_service.assign_default_role(session, user.id)

            logger.info(f"Created user entity: {user.email}")
            return user

        except IntegrityError as e:
            await session.rollback()
            if "email" in str(e.orig):
                raise ValueError(f"User with email {user_data.email} already exists")
            raise

    async def get_user_enriched(
        self,
        session: AsyncSession,
        user_id: UUID
    ) -> Optional[dict[str, Any]]:
        """Get user with enriched data from multiple services.

        Args:
            session: Database session
            user_id: User ID to fetch

        Returns:
            Dictionary with user data, permissions, and active sessions
            None if user not found
        """
        # Get base user data
        user = await self.user_service.get_user(session, user_id)
        if not user:
            return None

        # Enrich with permissions
        permissions = await self.permission_service.get_user_permissions(session, user_id)

        # Get active sessions
        active_sessions = await self.auth_service.get_active_sessions(session, user_id)

        return {
            "user": user,
            "permissions": permissions,
            "active_sessions": active_sessions,
            "metadata": {
                "profile_completeness": self.get_profile_completeness(user),
                "is_premium": self.is_premium_user(user),
                "account_age_days": (datetime.now(UTC) - user.created_at).days
            }
        }

    async def update_user(
        self,
        session: AsyncSession,
        user_id: UUID,
        updates: UserUpdate
    ) -> User:
        """Update user with validation and audit logging.

        Args:
            session: Database session
            user_id: User ID to update
            updates: Update data

        Returns:
            Updated user instance

        Raises:
            ValueError: If user not found
        """
        # Verify user exists
        user = await self.user_service.get_user(session, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Apply updates
        updated_user = await self.user_service.update_user(
            session,
            user_id,
            updates.model_dump(exclude_unset=True)
        )

        logger.info(f"Updated user entity: {user_id}")
        return updated_user

    async def delete_user(
        self,
        session: AsyncSession,
        user_id: UUID,
        cascade: bool = False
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
            # Revoke all auth tokens
            await self.auth_service.revoke_all_tokens(session, user_id)

            # Remove all permissions
            await self.permission_service.remove_all_permissions(session, user_id)

        # Delete the user
        result = await self.user_service.delete_user(session, user_id)

        if result:
            logger.info(f"Deleted user entity: {user_id} (cascade={cascade})")

        return result

    # ============================================================
    # Business Logic Methods
    # ============================================================

    def calculate_age(self, user: User) -> Optional[int]:
        """Calculate user's age from birth date.

        Args:
            user: User instance

        Returns:
            Age in years, None if birth_date not set
        """
        if not hasattr(user, 'birth_date') or not user.birth_date:
            return None

        today = datetime.now(UTC).date()
        birth_date = user.birth_date

        age = today.year - birth_date.year
        if today.month < birth_date.month or (
            today.month == birth_date.month and today.day < birth_date.day
        ):
            age -= 1

        return age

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

    def is_premium_user(self, user: User) -> bool:
        """Check if user has premium subscription.

        Args:
            user: User instance

        Returns:
            True if user is premium
        """
        if not hasattr(user, 'subscription_tier'):
            return False

        premium_tiers = ['premium', 'pro', 'enterprise']
        return getattr(user, 'subscription_tier', 'free').lower() in premium_tiers

    def get_profile_completeness(self, user: User) -> int:
        """Calculate profile completeness percentage.

        Args:
            user: User instance

        Returns:
            Percentage of profile completion (0-100)
        """
        fields = [
            'email',
            'username',
            'first_name',
            'last_name',
            'display_name',
            'bio',
            'avatar_url',
            'timezone',
            'locale'
        ]

        completed = sum(
            1 for field in fields
            if hasattr(user, field) and getattr(user, field)
        )

        return int((completed / len(fields)) * 100)

    # ============================================================
    # Security Operations
    # ============================================================

    async def authenticate_user(
        self,
        session: AsyncSession,
        email: str,
        password: str
    ) -> dict[str, Any]:
        """Authenticate user and create session.

        Args:
            session: Database session
            email: User email
            password: Plain text password

        Returns:
            Dictionary with user, token, and refresh token

        Raises:
            ValueError: If credentials are invalid
        """
        # Get user by email
        user = await self.user_service.get_user_by_email(session, email)
        if not user:
            raise ValueError("Invalid credentials")

        # Verify password
        if not self.auth_service.verify_password(password, user.hashed_password):
            raise ValueError("Invalid credentials")

        # Check if account is active
        if not user.is_active:
            raise ValueError("Account is inactive")

        # Create session tokens
        tokens = await self.auth_service.create_session(session, user.id)

        return {
            "user": user,
            "token": tokens["token"],
            "refresh": tokens["refresh"]
        }

    async def change_password(
        self,
        session: AsyncSession,
        user_id: UUID,
        current_password: str,
        new_password: str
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
            ValueError: If current password is incorrect
        """
        # Get user
        user = await self.user_service.get_user(session, user_id)
        if not user:
            raise ValueError("User not found")

        # Verify current password
        if not self.auth_service.verify_password(current_password, user.hashed_password):
            raise ValueError("Current password is incorrect")

        # Hash new password
        new_hashed = self.auth_service.hash_password(new_password)

        # Update password
        await self.user_service.update_user(
            session,
            user_id,
            {"hashed_password": new_hashed}
        )

        # Revoke existing sessions for security
        await self.auth_service.revoke_all_tokens(session, user_id)

        logger.info(f"Password changed for user: {user_id}")
        return True

    # ============================================================
    # Permission Operations
    # ============================================================

    async def check_permission(
        self,
        session: AsyncSession,
        user_id: UUID,
        permission: str
    ) -> bool:
        """Check if user has specific permission.

        Args:
            session: Database session
            user_id: User ID
            permission: Permission to check

        Returns:
            True if user has permission
        """
        return await self.permission_service.user_has_permission(
            session,
            user_id,
            permission
        )

    async def get_user_roles(
        self,
        session: AsyncSession,
        user_id: UUID
    ) -> list[str]:
        """Get user's assigned roles.

        Args:
            session: Database session
            user_id: User ID

        Returns:
            List of role names
        """
        return await self.permission_service.get_user_roles(session, user_id)
