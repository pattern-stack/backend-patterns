"""User service for data operations.

Handles all user-related data operations including CRUD and essential
business operations. This service only handles data; authentication
logic is in atoms/security and features/auth.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.security.hashing import get_password_hash, verify_password
from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import (
    UserCreate,
    UserUpdate,
)


class UserService:
    """Service for user data operations.

    This service handles data operations only. Authentication and
    permission checks are handled by other layers.
    """

    # ============================================================
    # Core CRUD Operations
    # ============================================================

    async def create_user(
        self,
        db: AsyncSession,
        user_data: UserCreate,
    ) -> User:
        """Create a new user.

        Args:
            db: Database session
            user_data: User creation data

        Returns:
            Created user

        Raises:
            ValueError: If email or username already exists

        Performance target: <100ms
        """
        # Check if email already exists
        existing = await self.get_by_email(db, user_data.email)
        if existing:
            raise ValueError("User with this email already exists")

        # Check if username already exists (if provided)
        if user_data.username:
            existing = await self.get_by_username(db, user_data.username)
            if existing:
                raise ValueError("User with this username already exists")

        # Hash the password
        hashed_password = get_password_hash(user_data.password)

        # Auto-generate display name if not provided
        display_name = user_data.display_name
        if not display_name:
            display_name = f"{user_data.first_name} {user_data.last_name}"

        # Create user instance
        user = User(
            email=user_data.email.lower(),  # Store emails in lowercase
            username=user_data.username,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            display_name=display_name,
            hashed_password=hashed_password,
            timezone=user_data.timezone,
            locale=user_data.locale,
            password_changed_at=datetime.now(UTC),
        )

        db.add(user)

        try:
            await db.commit()
            await db.refresh(user)
        except IntegrityError as e:
            await db.rollback()
            # Handle race condition where user was created between checks
            if "email" in str(e):
                raise ValueError("User with this email already exists") from e
            if "username" in str(e):
                raise ValueError("User with this username already exists") from e
            raise

        return user

    async def get_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> User | None:
        """Get user by ID.

        Args:
            db: Database session
            user_id: User UUID

        Returns:
            User if found, None otherwise

        Performance target: <10ms
        """
        return await db.get(User, user_id)

    async def get_by_email(
        self,
        db: AsyncSession,
        email: str,
    ) -> User | None:
        """Get user by email (case-insensitive).

        Args:
            db: Database session
            email: User email

        Returns:
            User if found, None otherwise

        Performance target: <10ms
        """
        result = await db.execute(
            select(User).where(func.lower(User.email) == email.lower())
        )
        return result.scalar_one_or_none()

    async def get_by_username(
        self,
        db: AsyncSession,
        username: str,
    ) -> User | None:
        """Get user by username.

        Args:
            db: Database session
            username: Username to lookup

        Returns:
            User if found, None otherwise

        Performance target: <10ms
        """
        if not username:
            return None

        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def update_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        update_data: UserUpdate,
    ) -> User:
        """Update user information.

        Args:
            db: Database session
            user_id: User UUID
            update_data: Fields to update

        Returns:
            Updated user

        Raises:
            ValueError: If user not found or email/username conflict

        Performance target: <50ms
        """
        user = await self.get_user(db, user_id)
        if not user:
            raise ValueError("User not found")

        # Check for email conflict if updating email
        if update_data.email and update_data.email.lower() != user.email.lower():
            existing = await self.get_by_email(db, update_data.email)
            if existing and existing.id != user_id:
                raise ValueError("Email already in use")

        # Check for username conflict if updating username
        if update_data.username and update_data.username != user.username:
            existing = await self.get_by_username(db, update_data.username)
            if existing and existing.id != user_id:
                raise ValueError("Username already in use")

        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            if field == "email" and value:
                setattr(user, field, value.lower())
            else:
                setattr(user, field, value)

        await db.commit()
        await db.refresh(user)

        return user

    async def delete_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        soft: bool = True,
    ) -> bool:
        """Delete a user (soft or hard delete).

        Args:
            db: Database session
            user_id: User UUID
            soft: If True, soft delete; if False, hard delete

        Returns:
            True if deleted, False if not found

        Performance target: <50ms
        """
        user = await self.get_user(db, user_id)
        if not user:
            return False

        if soft:
            user.soft_delete()
        else:
            await db.delete(user)

        await db.commit()
        return True

    # ============================================================
    # Essential Business Operations
    # ============================================================

    async def change_password(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        old_password: str,
        new_password: str,
    ) -> bool:
        """Change user password.

        Args:
            db: Database session
            user_id: User UUID
            old_password: Current password
            new_password: New password

        Returns:
            True if password changed

        Raises:
            ValueError: If user not found or current password incorrect

        Performance target: <200ms (includes hashing)
        """
        user = await self.get_user(db, user_id)
        if not user:
            raise ValueError("User not found")

        # Verify current password
        if not verify_password(old_password, user.hashed_password):
            raise ValueError("Current password is incorrect")

        # Hash and set new password
        user.hashed_password = get_password_hash(new_password)
        user.password_changed_at = datetime.now(UTC)

        await db.commit()
        return True

    async def verify_email(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> User:
        """Mark user's email as verified.

        Args:
            db: Database session
            user_id: User UUID

        Returns:
            Updated user

        Raises:
            ValueError: If user not found

        Performance target: <50ms
        """
        user = await self.get_user(db, user_id)
        if not user:
            raise ValueError("User not found")

        if not user.email_verified_at:
            user.email_verified_at = datetime.now(UTC)
            await db.commit()
            await db.refresh(user)

        return user

    async def lock_account(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        reason: str | None = None,
    ) -> User:
        """Lock a user account.

        Args:
            db: Database session
            user_id: User UUID
            reason: Optional reason for locking

        Returns:
            Updated user

        Raises:
            ValueError: If user not found

        Performance target: <50ms
        """
        user = await self.get_user(db, user_id)
        if not user:
            raise ValueError("User not found")

        user.locked_at = datetime.now(UTC)
        user.is_active = False

        await db.commit()
        await db.refresh(user)

        return user

    async def unlock_account(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> User:
        """Unlock a user account.

        Args:
            db: Database session
            user_id: User UUID

        Returns:
            Updated user

        Raises:
            ValueError: If user not found

        Performance target: <50ms
        """
        user = await self.get_user(db, user_id)
        if not user:
            raise ValueError("User not found")

        user.locked_at = None
        user.is_active = True

        await db.commit()
        await db.refresh(user)

        return user
