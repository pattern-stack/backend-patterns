"""Service for user operations.

Handles all user-related data operations including CRUD.
NO authentication logic here - that belongs in the auth feature.
"""

from typing import Any, cast
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.services import BaseService
from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import UserCreate, UserUpdate


class UserService(BaseService[User, UserCreate, UserUpdate]):
    """Service for user data operations.

    Extends BaseService with user-specific operations.
    All CRUD operations are inherited from BaseService.

    This service handles DATA ONLY - no authentication logic.
    Authentication (login, password verification, tokens) belongs
    in the auth feature's AuthAPI molecule.
    """

    # Specify the model class for BaseService
    model = User

    # ============================================================
    # Custom Query Methods
    # ============================================================

    async def get_by_email(
        self,
        db: AsyncSession,
        email: str,
    ) -> User | None:
        """Get user by email address.

        Args:
            db: Database session
            email: Email address to search for

        Returns:
            User if found, None otherwise
        """
        return await self.get_by_field(db, "email", email)

    async def get_by_oauth(
        self,
        db: AsyncSession,
        provider: str,
        provider_user_id: str,
    ) -> User | None:
        """Get user by OAuth provider and ID (future support).

        Args:
            db: Database session
            provider: OAuth provider name (e.g., "google", "github")
            provider_user_id: User ID from the OAuth provider

        Returns:
            User if found, None otherwise
        """
        # Query all users and check oauth_accounts JSON
        # Note: In production, consider a separate OAuthAccount table
        # for better indexing
        users, _ = await self.list(db, limit=1000, exclude_deleted=True)

        for user in users:
            oauth_accounts = cast("dict[str, Any]", user.oauth_accounts or {})
            if (
                provider in oauth_accounts
                and oauth_accounts[provider].get("id") == provider_user_id
            ):
                return user

        return None

    # ============================================================
    # Status Management Methods
    # ============================================================

    async def deactivate(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> User:
        """Deactivate a user account.

        Sets is_active to False. The user data is preserved but
        they cannot authenticate until reactivated.

        Args:
            db: Database session
            user_id: User ID to deactivate

        Returns:
            Updated User instance

        Raises:
            ValueError: If user not found
        """
        user = await self.get(db, user_id)
        if not user:
            raise ValueError("User not found")

        user.is_active = False
        await db.commit()
        await db.refresh(user)
        return user

    async def reactivate(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> User:
        """Reactivate a deactivated user account.

        Sets is_active to True, allowing the user to authenticate again.

        Args:
            db: Database session
            user_id: User ID to reactivate

        Returns:
            Updated User instance

        Raises:
            ValueError: If user not found
        """
        user = await self.get(db, user_id)
        if not user:
            raise ValueError("User not found")

        user.is_active = True
        await db.commit()
        await db.refresh(user)
        return user

    # ============================================================
    # Inherited from BaseService
    # ============================================================

    # These methods are automatically available:
    # - create(db, data: UserCreate) -> User
    # - get(db, id: UUID) -> User | None
    # - get_by_field(db, field_name: str, value: Any) -> User | None
    # - update(db, id: UUID, data: UserUpdate) -> User
    # - delete(db, id: UUID, soft: bool = True) -> bool
    # - list(db, offset: int, limit: int, **filters) -> tuple[list[User], int]
    # - exists(db, **filters) -> bool
    # - count(db, **filters) -> int
    # - bulk_create(db, items: list[UserCreate]) -> list[User]
    # - bulk_update(db, updates: list[tuple[UUID, UserUpdate]]) -> list[User]
    # - bulk_delete(db, ids: list[UUID], soft: bool) -> int
