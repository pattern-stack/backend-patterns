"""User API facade with permission checking and response shaping.

This module implements the UserAPI facade that adds permission checking
and response shaping to UserEntity operations following the Atomic Architecture.
"""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.api.pagination import PaginationParams
from pattern_stack.atoms.config.preferences import user_preferences
from pattern_stack.atoms.security.audit import auditor
from pattern_stack.atoms.security.rate_limit import rate_limiter
from pattern_stack.features.users.models import User
from pattern_stack.features.users.schemas import UserCreate, UserUpdate
from pattern_stack.molecules.apis.base import EntityAPIBase
from pattern_stack.molecules.entities.user import UserEntity


class UserAPI(EntityAPIBase):
    """User API facade with permission checking and response shaping.

    This facade adds permission checking and response shaping to UserEntity
    operations, ensuring that users only see and modify data they're authorized to access.
    """

    def __init__(self, user_entity: UserEntity | None = None) -> None:
        """Initialize UserAPI with optional UserEntity dependency.

        Args:
            user_entity: Optional UserEntity instance for dependency injection
        """
        self.user_entity = user_entity or UserEntity()

    async def check_permissions(
        self, operation: str, user: Any, resource: Any = None
    ) -> bool:
        """Check if user can perform operation on resource.

        Permission model:
        - Users can read their own data (all fields)
        - Users can read public fields of other users
        - Users can update their own data (limited fields)
        - Admins can read/write all user data
        - Only admins can delete users
        - Only admins can suspend/activate users

        Args:
            operation: The operation being attempted
            user: The user attempting the operation
            resource: The resource being accessed (User object or user_id)

        Returns:
            True if operation is allowed, False otherwise
        """
        if not user:
            # Log failed permission check for unauthenticated user
            auditor.log_permission_check(
                user_id=None,
                operation=operation,
                resource_type="user",
                resource_id=resource.id if hasattr(resource, "id") else resource,
                granted=False,
                reason="Unauthenticated user",
            )
            return False

        # Admin can do everything
        if getattr(user, "is_superuser", False):
            auditor.log_permission_check(
                user_id=user.id,
                operation=operation,
                resource_type="user",
                resource_id=resource.id if hasattr(resource, "id") else resource,
                granted=True,
                reason="Admin access",
            )
            return True

        # Handle resource identification
        resource_user_id = None
        if hasattr(resource, "id"):
            resource_user_id = resource.id
        elif isinstance(resource, (str, UUID)):
            resource_user_id = resource

        # Operation-specific permissions
        granted = False
        reason = None

        if operation == "read":
            granted = True  # All authenticated users can read (with field filtering)
            reason = "Authenticated user can read"
        elif operation == "write":
            # Users can only update themselves
            granted = resource_user_id == user.id if resource_user_id else False
            reason = (
                "User can update own profile"
                if granted
                else "Cannot update other users"
            )
        elif operation == "delete":
            granted = False  # Only admins can delete (already handled above)
            reason = "Admin-only operation"
        elif operation == "suspend":
            granted = False  # Only admins can suspend (already handled above)
            reason = "Admin-only operation"
        elif operation == "create":
            granted = True  # All authenticated users can create accounts
            reason = "Authenticated user can create accounts"
        elif operation == "dashboard":
            # Users can only see their own dashboard
            granted = resource_user_id == user.id if resource_user_id else False
            reason = (
                "User can view own dashboard"
                if granted
                else "Cannot view other users' dashboards"
            )
        elif operation == "settings":
            # Users can only see their own settings
            granted = resource_user_id == user.id if resource_user_id else False
            reason = (
                "User can view own settings"
                if granted
                else "Cannot view other users' settings"
            )
        else:
            reason = f"Unknown operation: {operation}"

        # Log the permission check
        auditor.log_permission_check(
            user_id=user.id,
            operation=operation,
            resource_type="user",
            resource_id=resource_user_id,
            granted=granted,
            reason=reason,
        )

        return granted

    def get_visible_fields(self, viewer: Any) -> list[str]:
        """Get list of fields visible to the viewer for the target user.

        Field visibility rules:
        - Public fields: id, username, display_name (visible to all)
        - Owner fields: + email, first_name, last_name, timezone, locale, is_active, timestamps
        - Admin fields: + is_superuser, all other fields

        Args:
            viewer: The user viewing the data

        Returns:
            List of field names visible to the viewer
        """
        if not viewer:
            return []

        # Get target_user from temporary storage (set by shape_response)
        target_user = getattr(self, "_current_target_user", None)

        # Public fields visible to everyone
        public_fields = ["id", "username", "display_name"]

        # Check if viewer is admin
        if getattr(viewer, "is_superuser", False):
            # Admin sees all fields
            return [
                "id",
                "email",
                "username",
                "first_name",
                "last_name",
                "display_name",
                "is_active",
                "is_superuser",
                "timezone",
                "locale",
                "email_verified_at",
                "created_at",
                "updated_at",
            ]

        # Check if viewer is the owner (if target_user is provided)
        if target_user:
            target_user_id = getattr(target_user, "id", None)
            if target_user_id and target_user_id == viewer.id:
                # Owner sees personal fields but not admin fields
                return [
                    "id",
                    "email",
                    "username",
                    "first_name",
                    "last_name",
                    "display_name",
                    "is_active",
                    "timezone",
                    "locale",
                    "email_verified_at",
                    "created_at",
                    "updated_at",
                ]

        # Default: only public fields
        return public_fields

    def shape_response(
        self, data: Any, viewer: Any, target_user: Any = None
    ) -> dict[str, Any]:
        """Shape response data based on viewer permissions.

        Uses composition to leverage base class implementation.

        Args:
            data: The raw data to be shaped
            viewer: The user viewing the data
            target_user: The user whose data is being viewed (for permission checks)

        Returns:
            Dictionary containing the shaped response data
        """
        # Temporarily store target_user for get_visible_fields
        self._current_target_user = target_user
        result = super().shape_response(data, viewer)
        self._current_target_user = None
        return result

    async def create_user(
        self, session: AsyncSession, user_data: UserCreate
    ) -> dict[str, Any]:
        """Create a new user.

        Args:
            session: Database session
            user_data: User creation data

        Returns:
            Shaped response with created user data

        Raises:
            ValueError: If creation fails due to validation or constraint violations
            RateLimitExceededError: If rate limit is exceeded
        """
        # Check rate limit for user creation
        # Note: In a real implementation, you'd get the IP from the request context
        rate_limiter.check_user_creation(user_id=None, ip_address=None)

        try:
            user = await self.user_entity.create_user(session, user_data)

            # Log successful user creation
            auditor.log_user_management(
                admin_id=None,  # Self-registration
                action="create",
                target_user_id=user.id,
                success=True,
            )

            # Always return clean response (no sensitive data)
            return self.shape_response(user, user, user)  # User sees their own data
        except ValueError:
            raise
        except Exception as e:
            # Log failed user creation
            auditor.log_user_management(
                admin_id=None,
                action="create",
                target_user_id=user_data.email,  # Use email as identifier
                success=False,
                reason=str(e),
            )
            raise ValueError(f"User creation failed: {e}") from e

    async def get_user(
        self, session: AsyncSession, user_id: UUID, viewer: User
    ) -> dict[str, Any]:
        """Get user by ID with permission-based field filtering.

        Args:
            session: Database session
            user_id: ID of user to retrieve
            viewer: User making the request

        Returns:
            Shaped response with user data

        Raises:
            NotFoundException: If user not found
        """
        enriched_data = await self.user_entity.get_user_enriched(session, user_id)
        if not enriched_data:
            raise self.handle_not_found("User not found")

        user = enriched_data["user"]

        # Check read permissions
        if not await self.check_permissions("read", viewer, user):
            raise self.handle_permission_denied("Access denied")

        # Log data access
        visible_fields = self.get_visible_fields(viewer)
        auditor.log_data_access(
            user_id=viewer.id,
            operation="read",
            resource_type="user",
            resource_id=user_id,
            fields=visible_fields,
            success=True,
        )

        # Convert user to dictionary first
        user_dict = self._user_to_dict(user)

        # Store target_user temporarily for get_visible_fields
        self._current_target_user = user
        visible_fields = self.get_visible_fields(viewer)
        self._current_target_user = None
        response_data = {
            field: value
            for field, value in user_dict.items()
            if field in visible_fields
        }

        # Add enriched data for owner/admin (after field filtering to avoid being filtered out)
        result = self.shape_response(response_data, viewer, user)

        if user.id == viewer.id or getattr(viewer, "is_superuser", False):
            if "permissions" in enriched_data:
                result["data"]["permissions"] = enriched_data["permissions"]
            if "metadata" in enriched_data:
                result["data"]["metadata"] = enriched_data["metadata"]

        return result

    async def list_users(
        self, session: AsyncSession, pagination: PaginationParams, viewer: User
    ) -> dict[str, Any]:
        """List users with pagination and permission filtering.

        Args:
            session: Database session
            pagination: Pagination parameters
            viewer: User making the request

        Returns:
            Shaped response with user list and pagination info
        """
        # Validate pagination with max page size of 100
        pagination.max_size = 100  # Enforce max page size
        validated_pagination = self.validate_pagination(pagination)

        # Get users from entity layer with efficient pagination
        users, total_count = await self.user_entity.list_users(
            session,
            offset=(validated_pagination.page - 1) * validated_pagination.size,
            limit=validated_pagination.size,
            is_active=None,  # Show all users (filtering done at field level)
            order_by="created_at",
            order_desc=True,
        )

        # Log list operation
        auditor.log_data_access(
            user_id=viewer.id,
            operation="read",
            resource_type="user_list",
            success=True,
        )

        # Shape each user based on viewer permissions
        shaped_users = []
        for user in users:
            # Store target_user temporarily for get_visible_fields
            self._current_target_user = user
            visible_fields = self.get_visible_fields(viewer)
            self._current_target_user = None

            user_data = {}
            for field in visible_fields:
                if hasattr(user, field):
                    value = getattr(user, field)
                    # Convert datetime objects to ISO format
                    if hasattr(value, "isoformat"):
                        value = value.isoformat()
                    elif isinstance(value, UUID):
                        value = str(value)
                    user_data[field] = value

            shaped_users.append(user_data)

        return {
            "data": shaped_users,
            "pagination": {
                "page": validated_pagination.page,
                "size": validated_pagination.size,
                "total": total_count,
                "pages": (total_count + validated_pagination.size - 1)
                // validated_pagination.size,
            },
        }

    async def update_user(
        self, session: AsyncSession, user_id: UUID, updates: UserUpdate, viewer: User
    ) -> dict[str, Any]:
        """Update user with permission checking.

        Args:
            session: Database session
            user_id: ID of user to update
            updates: Update data
            viewer: User making the request

        Returns:
            Shaped response with updated user data

        Raises:
            ForbiddenException: If viewer lacks permission
            NotFoundException: If user not found
        """
        # Check write permissions
        if not await self.check_permissions("write", viewer, user_id):
            raise self.handle_permission_denied("Cannot update this user")

        try:
            # Convert updates to dict for logging
            changes = updates.model_dump(exclude_unset=True)

            updated_user = await self.user_entity.update_user(session, user_id, updates)

            # Log successful update
            auditor.log_user_management(
                admin_id=viewer.id,
                action="update",
                target_user_id=user_id,
                changes=changes,
                success=True,
            )

            return self.shape_response(updated_user, viewer, updated_user)
        except ValueError as e:
            # Log failed update
            auditor.log_user_management(
                admin_id=viewer.id,
                action="update",
                target_user_id=user_id,
                success=False,
                reason=str(e),
            )
            if "not found" in str(e).lower():
                raise self.handle_not_found("User not found") from e
            raise

    async def delete_user(
        self, session: AsyncSession, user_id: UUID, viewer: User
    ) -> dict[str, Any]:
        """Delete user (admin only).

        Args:
            session: Database session
            user_id: ID of user to delete
            viewer: User making the request

        Returns:
            Success response

        Raises:
            ForbiddenException: If viewer is not admin
            NotFoundException: If user not found
        """
        # Check delete permissions (admin only)
        if not await self.check_permissions("delete", viewer, user_id):
            raise self.handle_permission_denied("Only administrators can delete users")

        success = await self.user_entity.delete_user(session, user_id, cascade=True)

        if not success:
            # Log failed deletion
            auditor.log_user_management(
                admin_id=viewer.id,
                action="delete",
                target_user_id=user_id,
                success=False,
                reason="User not found",
            )
            raise self.handle_not_found("User not found")

        # Log successful deletion
        auditor.log_user_management(
            admin_id=viewer.id,
            action="delete",
            target_user_id=user_id,
            success=True,
        )

        return {"data": {"success": True}}

    async def suspend_user(
        self, session: AsyncSession, user_id: UUID, viewer: User
    ) -> dict[str, Any]:
        """Suspend user (admin only).

        Args:
            session: Database session
            user_id: ID of user to suspend
            viewer: User making the request

        Returns:
            Shaped response with updated user data

        Raises:
            ForbiddenException: If viewer is not admin
        """
        # Check suspend permissions (admin only)
        if not await self.check_permissions("suspend", viewer, user_id):
            raise self.handle_permission_denied("Only administrators can suspend users")

        # Log suspension attempt
        auditor.log_user_management(
            admin_id=viewer.id,
            action="suspend",
            target_user_id=user_id,
            success=True,
        )

        # Update user to inactive
        updates = UserUpdate(is_active=False)
        return await self.update_user(session, user_id, updates, viewer)

    async def get_user_dashboard(
        self, session: AsyncSession, user_id: UUID, viewer: User
    ) -> dict[str, Any]:
        """Get user dashboard data (owner only).

        Args:
            session: Database session
            user_id: ID of user whose dashboard to retrieve
            viewer: User making the request

        Returns:
            Dashboard data with aggregated information

        Raises:
            ForbiddenException: If viewer is not the owner
        """
        # Check dashboard permissions (owner only)
        if not await self.check_permissions("dashboard", viewer, user_id):
            raise self.handle_permission_denied("Can only view your own dashboard")

        enriched_data = await self.user_entity.get_user_enriched(session, user_id)
        if not enriched_data:
            raise self.handle_not_found("User not found")

        # Prepare dashboard data
        dashboard_data = {
            "user": self._user_to_dict(enriched_data["user"]),
            "permissions": enriched_data.get("permissions", []),
            "active_sessions_count": len(enriched_data.get("active_sessions", [])),
            **enriched_data.get("metadata", {}),
        }

        return {"data": dashboard_data}

    async def get_user_profile(
        self, session: AsyncSession, user_id: UUID, viewer: User
    ) -> dict[str, Any]:
        """Get user profile information.

        Args:
            session: Database session
            user_id: ID of user whose profile to retrieve
            viewer: User making the request

        Returns:
            Profile data filtered by viewer permissions
        """
        enriched_data = await self.user_entity.get_user_enriched(session, user_id)
        if not enriched_data:
            raise self.handle_not_found("User not found")

        user = enriched_data["user"]
        full_name = self.user_entity.get_full_name(user)

        # Base profile data
        profile_data = {
            "full_name": full_name,
            "username": user.username,
            "display_name": user.display_name,
        }

        # Add owner-specific data
        if user.id == viewer.id:
            profile_data.update(
                {
                    "email": user.email,
                    "profile_completeness": enriched_data.get("metadata", {}).get(
                        "profile_completeness", 0
                    ),
                }
            )

        return {"data": profile_data}

    async def get_user_settings(
        self, session: AsyncSession, user_id: UUID, viewer: User
    ) -> dict[str, Any]:
        """Get user settings (owner only).

        Args:
            session: Database session
            user_id: ID of user whose settings to retrieve
            viewer: User making the request

        Returns:
            Settings data

        Raises:
            ForbiddenException: If viewer is not the owner
        """
        # Check settings permissions (owner only)
        if not await self.check_permissions("settings", viewer, user_id):
            raise self.handle_permission_denied("Can only view your own settings")

        enriched_data = await self.user_entity.get_user_enriched(session, user_id)
        if not enriched_data:
            raise self.handle_not_found("User not found")

        user = enriched_data["user"]

        # Prepare settings data using UserPreferences configuration
        user_settings = user_preferences.get_user_settings(
            user_timezone=user.timezone,
            user_locale=user.locale,
        )

        # Extract relevant settings for this endpoint
        settings_data = {
            "timezone": user_settings.get("timezone", user.timezone),
            "locale": user_settings.get("locale", user.locale),
            "email_notifications": user_settings.get("email_notifications", True),
            "marketing_emails": user_settings.get("marketing_emails", False),
            "security_alerts": user_settings.get("security_alerts", True),
            "notification_frequency": user_settings.get(
                "notification_frequency", "immediate"
            ),
            "theme": user_settings.get("theme", "system"),
            "date_format": user_settings.get("date_format", "LOCAL"),
            "time_format": user_settings.get("time_format", "12"),
        }

        return {"data": settings_data}

    def _user_to_dict(self, user: User) -> dict[str, Any]:
        """Convert User object to dictionary.

        Args:
            user: User object to convert

        Returns:
            User data as dictionary
        """
        user_dict = {}
        for field in [
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "display_name",
            "is_active",
            "is_superuser",
            "timezone",
            "locale",
            "email_verified_at",
            "created_at",
            "updated_at",
        ]:
            if hasattr(user, field):
                value = getattr(user, field)
                # Convert datetime objects to ISO format
                if hasattr(value, "isoformat"):
                    value = value.isoformat()
                elif isinstance(value, UUID):
                    value = str(value)
                user_dict[field] = value
        return user_dict
