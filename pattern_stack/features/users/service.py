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
from pattern_stack.atoms.security.utils import rate_limit_check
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
            Created user instance

        Raises:
            ValueError: If email or username already exists

        Example:
            >>> user_data = UserCreate(
            ...     email="john.doe@example.com",
            ...     password="SecurePassword123!",
            ...     first_name="John",
            ...     last_name="Doe",
            ...     username="johndoe",
            ...     timezone="America/New_York"
            ... )
            >>> user = await user_service.create_user(db, user_data)
            >>> print(user.email)
            'john.doe@example.com'
            >>> print(user.id)  # UUID automatically generated
            UUID('...')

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
            # Parse the error more robustly using the original exception
            error_msg = self._parse_integrity_error(e)
            if error_msg:
                raise ValueError(error_msg) from e
            # If we can't parse it, re-raise the original error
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
            email: User email (case-insensitive)

        Returns:
            User if found, None otherwise

        Example:
            >>> # Email lookup is case-insensitive
            >>> user = await user_service.get_by_email(db, "JOHN.DOE@EXAMPLE.COM")
            >>> if user:
            ...     print(user.email)  # Stored as lowercase
            'john.doe@example.com'
            >>> # Returns None if not found
            >>> user = await user_service.get_by_email(db, "nonexistent@example.com")
            >>> print(user)
            None

        Performance target: <10ms (uses functional index)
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
            update_data: Fields to update (only provided fields are updated)

        Returns:
            Updated user instance

        Raises:
            ValueError: If user not found or email/username conflict
            IntegrityError: If database constraint violated

        Example:
            >>> # Update only specific fields
            >>> update_data = UserUpdate(
            ...     first_name="Jane",
            ...     timezone="Europe/London"
            ... )
            >>> user = await user_service.update_user(db, user_id, update_data)
            >>> print(user.first_name)
            'Jane'
            >>> # Email and other fields remain unchanged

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

        try:
            await db.commit()
            await db.refresh(user)
        except IntegrityError as e:
            await db.rollback()
            # Parse the error robustly
            error_msg = self._parse_integrity_error(e)
            if error_msg:
                raise ValueError(error_msg) from e
            raise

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

    async def list_users(
        self,
        db: AsyncSession,
        offset: int = 0,
        limit: int = 100,
        is_active: bool | None = None,
        is_superuser: bool | None = None,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> tuple[list[User], int]:
        """List users with pagination, filtering, and sorting.

        Args:
            db: Database session
            offset: Number of records to skip
            limit: Maximum number of records to return
            is_active: Filter by active status (None for all)
            is_superuser: Filter by superuser status (None for all)
            order_by: Field to order by ('created_at', 'email', 'username')
            order_desc: Whether to order in descending order

        Returns:
            Tuple of (users list, total count) for proper pagination

        Example:
            >>> # Get first 10 active users ordered by creation date (newest first)
            >>> users, total = await user_service.list_users(
            ...     db, offset=0, limit=10, is_active=True
            ... )
            >>> print(f"Found {len(users)} users out of {total} total")
            >>> # Get page 2 of inactive users ordered by email
            >>> users, total = await user_service.list_users(
            ...     db, offset=10, limit=10, is_active=False,
            ...     order_by="email", order_desc=False
            ... )

        Performance target: <100ms for typical pagination queries
        """
        # Build base query
        query = select(User)
        count_query = select(func.count(User.id))

        # Apply filters
        if is_active is not None:
            query = query.where(User.is_active == is_active)
            count_query = count_query.where(User.is_active == is_active)

        if is_superuser is not None:
            query = query.where(User.is_superuser == is_superuser)
            count_query = count_query.where(User.is_superuser == is_superuser)

        # Apply ordering
        order_field = getattr(User, order_by, User.created_at)
        if order_desc:
            query = query.order_by(order_field.desc())
        else:
            query = query.order_by(order_field.asc())

        # Apply pagination
        query = query.offset(offset).limit(limit)

        # Execute both queries
        users_result = await db.execute(query)
        users = users_result.scalars().all()

        total_result = await db.execute(count_query)
        total_count = total_result.scalar() or 0

        return list(users), total_count

    # ============================================================
    # Batch Operations
    # ============================================================

    async def create_users_batch(
        self,
        db: AsyncSession,
        users_data: list[UserCreate],
    ) -> list[User]:
        """Create multiple users efficiently in batch.

        Args:
            db: Database session
            users_data: List of user creation data

        Returns:
            List of created users

        Raises:
            ValueError: If any email or username already exists

        Example:
            >>> users_data = [
            ...     UserCreate(email="user1@example.com", password="Pass123!", ...),
            ...     UserCreate(email="user2@example.com", password="Pass456!", ...),
            ... ]
            >>> users = await user_service.create_users_batch(db, users_data)
            >>> len(users)
            2

        Performance: Significantly faster than individual creates for large batches
        """
        # Pre-validate all emails and usernames to avoid partial commits
        emails_to_check = [data.email.lower() for data in users_data]
        usernames_to_check = [data.username for data in users_data if data.username]

        # Check for existing emails
        if emails_to_check:
            existing_emails = await db.execute(
                select(User.email).where(func.lower(User.email).in_(emails_to_check))
            )
            existing = {email.lower() for (email,) in existing_emails}
            for data in users_data:
                if data.email.lower() in existing:
                    raise ValueError(f"User with email {data.email} already exists")

        # Check for existing usernames
        if usernames_to_check:
            existing_usernames = await db.execute(
                select(User.username).where(User.username.in_(usernames_to_check))
            )
            existing = {username for (username,) in existing_usernames}
            for data in users_data:
                if data.username and data.username in existing:
                    raise ValueError(
                        f"User with username {data.username} already exists"
                    )

        # Create all users
        users = []
        for user_data in users_data:
            # Auto-generate display name if not provided
            display_name = user_data.display_name
            if not display_name:
                display_name = f"{user_data.first_name} {user_data.last_name}"

            user = User(
                email=user_data.email.lower(),
                hashed_password=get_password_hash(user_data.password),
                first_name=user_data.first_name,
                last_name=user_data.last_name,
                username=user_data.username,
                display_name=display_name,
                timezone=user_data.timezone,
                locale=user_data.locale,
            )
            db.add(user)
            users.append(user)

        try:
            await db.commit()
            # Refresh all users to get their IDs
            for user in users:
                await db.refresh(user)
        except IntegrityError as e:
            await db.rollback()
            error_msg = self._parse_integrity_error(e)
            if error_msg:
                raise ValueError(error_msg) from e
            raise

        return users

    async def update_users_batch(
        self,
        db: AsyncSession,
        updates: list[tuple[uuid.UUID, UserUpdate]],
    ) -> list[User]:
        """Update multiple users efficiently in batch.

        Args:
            db: Database session
            updates: List of tuples (user_id, update_data)

        Returns:
            List of updated users

        Raises:
            ValueError: If any user not found or email/username conflict

        Example:
            >>> updates = [
            ...     (user1_id, UserUpdate(first_name="John")),
            ...     (user2_id, UserUpdate(last_name="Smith")),
            ... ]
            >>> users = await user_service.update_users_batch(db, updates)
            >>> len(users)
            2

        Performance: More efficient than individual updates for multiple users
        """
        user_ids = [user_id for user_id, _ in updates]

        # Fetch all users to update
        result = await db.execute(select(User).where(User.id.in_(user_ids)))
        users_by_id = {user.id: user for user in result.scalars().all()}

        # Validate all users exist
        for user_id, _ in updates:
            if user_id not in users_by_id:
                raise ValueError(f"User {user_id} not found")

        # Pre-validate emails and usernames for conflicts
        email_updates = {}
        username_updates = {}

        for user_id, update_data in updates:
            if update_data.email:
                email_updates[user_id] = update_data.email.lower()
            if update_data.username:
                username_updates[user_id] = update_data.username

        # Check email conflicts
        if email_updates:
            existing_emails = await db.execute(
                select(User.id, User.email).where(
                    func.lower(User.email).in_(list(email_updates.values()))
                )
            )
            for existing_id, existing_email in existing_emails:
                for user_id, new_email in email_updates.items():
                    if existing_email.lower() == new_email and existing_id != user_id:
                        raise ValueError(f"Email {new_email} already in use")

        # Check username conflicts
        if username_updates:
            existing_usernames = await db.execute(
                select(User.id, User.username).where(
                    User.username.in_(list(username_updates.values()))
                )
            )
            for existing_id, existing_username in existing_usernames:
                for user_id, new_username in username_updates.items():
                    if existing_username == new_username and existing_id != user_id:
                        raise ValueError(f"Username {new_username} already in use")

        # Apply updates
        updated_users = []
        for user_id, update_data in updates:
            user = users_by_id[user_id]
            update_dict = update_data.model_dump(exclude_unset=True)
            for field, value in update_dict.items():
                if field == "email" and value:
                    setattr(user, field, value.lower())
                else:
                    setattr(user, field, value)
            updated_users.append(user)

        try:
            await db.commit()
            # Refresh all users
            for user in updated_users:
                await db.refresh(user)
        except IntegrityError as e:
            await db.rollback()
            error_msg = self._parse_integrity_error(e)
            if error_msg:
                raise ValueError(error_msg) from e
            raise

        return updated_users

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
            ValueError: If user not found, current password incorrect, or rate limit exceeded

        Performance target: <200ms (includes hashing)
        """
        # Rate limit check for password change attempts
        identifier = f"password_change:{user_id}"
        allowed, _remaining = rate_limit_check(
            identifier,
            max_attempts=5,
            window_seconds=3600,  # 5 attempts per hour
        )
        if not allowed:
            raise ValueError("Too many password change attempts. Try again later.")

        user = await self.get_user(db, user_id)
        if not user:
            raise ValueError("User not found")

        # Verify current password
        if not verify_password(old_password, user.hashed_password):
            # Track failed attempt for rate limiting
            identifier = f"password_change_failed:{user_id}"
            rate_limit_check(
                identifier, max_attempts=3, window_seconds=900
            )  # 3 failures per 15 min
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
            ValueError: If user not found or rate limit exceeded

        Performance target: <50ms
        """
        # Rate limit check for account lock operations
        identifier = f"account_lock:{user_id}"
        allowed, _remaining = rate_limit_check(
            identifier,
            max_attempts=3,
            window_seconds=3600,  # 3 lock attempts per hour
        )
        if not allowed:
            raise ValueError("Too many account lock attempts. Try again later.")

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
            ValueError: If user not found or rate limit exceeded

        Performance target: <50ms
        """
        # Rate limit check for account unlock operations
        identifier = f"account_unlock:{user_id}"
        allowed, _remaining = rate_limit_check(
            identifier,
            max_attempts=3,
            window_seconds=3600,  # 3 unlock attempts per hour
        )
        if not allowed:
            raise ValueError("Too many account unlock attempts. Try again later.")

        user = await self.get_user(db, user_id)
        if not user:
            raise ValueError("User not found")

        user.locked_at = None
        user.is_active = True

        await db.commit()
        await db.refresh(user)

        return user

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

        # Check for common constraint violations
        # PostgreSQL patterns
        if "duplicate key" in error_str:
            if "email" in error_str or "users_email_key" in error_str:
                return "User with this email already exists"
            if "username" in error_str or "users_username_key" in error_str:
                return "User with this username already exists"

        # MySQL patterns
        if "duplicate entry" in error_str:
            if "email" in error_str:
                return "User with this email already exists"
            if "username" in error_str:
                return "User with this username already exists"

        # SQLite patterns
        if "unique constraint failed" in error_str:
            if "email" in error_str:
                return "User with this email already exists"
            if "username" in error_str:
                return "User with this username already exists"

        # Generic fallback
        if "email" in error_str:
            return "User with this email already exists"
        if "username" in error_str:
            return "User with this username already exists"

        return None
