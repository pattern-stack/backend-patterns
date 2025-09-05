"""ActorPattern for entity lifecycle management.

ActorPattern provides base functionality for entities that perform actions -
users, organizations, systems, and services. This pattern focuses on identity,
contact information, profile management, and activity tracking.

This pattern is designed for composition with EventPattern for state management,
allowing flexible combinations based on requirements. It integrates cleanly
with auth atoms from the security package without duplicating functionality.
"""

import re
from datetime import UTC, datetime
from typing import Any, ClassVar

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern


class ActorPattern(BasePattern):
    """Pattern for entities that perform actions.

    ActorPattern extends BasePattern to provide functionality for:
    - Actor identification and classification
    - Contact information management (for contactable actors)
    - Profile data and metadata storage
    - Activity tracking and metrics
    - Integration with external systems

    This pattern provides the entity model while auth atoms provide
    authentication mechanisms. Permissions are granted TO actors, not
    stored IN actors.

    Example:
        >>> # Simple actor without state management
        >>> actor = ActorPattern(
        ...     display_name="John Doe",
        ...     actor_type="user",
        ...     email="john@example.com"
        ... )

        >>> # Compose with EventPattern for state management
        >>> class User(ActorPattern, EventPattern):
        ...     class Pattern:
        ...         states = {
        ...             "pending": ["active", "rejected"],
        ...             "active": ["suspended", "archived"]
        ...         }
        ...         initial_state = "pending"
    """

    __abstract__ = True  # ActorPattern is meant to be inherited, not used directly

    # Field length constants
    MAX_DISPLAY_NAME_LENGTH = 255
    MAX_ACTOR_TYPE_LENGTH = 50
    MAX_EMAIL_LENGTH = 320
    MAX_PHONE_LENGTH = 20
    MAX_EXTERNAL_ID_LENGTH = 100

    # Valid actor types
    VALID_ACTOR_TYPES: ClassVar[list[str]] = [
        "user",
        "organization",
        "system",
        "service",
        "account",
    ]

    # Contactable actor types (support email/phone)
    CONTACTABLE_TYPES: ClassVar[list[str]] = ["user", "organization"]

    # Pattern configuration
    class Pattern:
        """Configuration for ActorPattern."""

        entity = "actor"
        reference_prefix = "ACT"

        # Change tracking
        track_changes = True
        change_retention = "1095d"  # 3 years
        track_changes_exclude: ClassVar[list[str]] = ["updated_at", "last_activity_at"]

    # Reference number for tracking
    # TODO(BE-65): Make nullable=False once sequence generation is fully implemented
    reference_number: Mapped[str | None] = mapped_column(
        String(50),
        unique=True,
        nullable=True,  # Temporarily nullable until BE-65 is complete
        index=True,
        comment="Unique reference number",
    )

    # Actor identification fields
    display_name: Mapped[str] = mapped_column(
        String(MAX_DISPLAY_NAME_LENGTH),
        nullable=False,
        index=True,
        comment="Display name for the actor",
    )

    actor_type: Mapped[str] = mapped_column(
        String(MAX_ACTOR_TYPE_LENGTH),
        nullable=False,
        index=True,
        comment="Type of actor (user, organization, system, service)",
    )

    # Contact fields (optional based on actor_type)
    email: Mapped[str | None] = mapped_column(
        String(MAX_EMAIL_LENGTH),
        nullable=True,
        index=True,
        comment="Email address for contactable actors",
    )

    phone: Mapped[str | None] = mapped_column(
        String(MAX_PHONE_LENGTH),
        nullable=True,
        comment="Phone number for contactable actors",
    )

    # Profile and metadata fields
    profile_data: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        comment="Flexible profile information",
    )

    # System integration fields
    external_id: Mapped[str | None] = mapped_column(
        String(MAX_EXTERNAL_ID_LENGTH),
        nullable=True,
        index=True,
        comment="Reference to external system",
    )

    integration_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        comment="Integration-specific data",
    )

    # Activity tracking fields
    last_activity_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of last activity",
    )

    activity_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of actions performed",
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize ActorPattern with validation.

        Args:
            **kwargs: Field values for the actor

        Raises:
            ValueError: If required fields are missing or invalid
        """
        # Validate required fields
        if "display_name" not in kwargs:
            raise ValueError("display_name is required")
        if "actor_type" not in kwargs:
            raise ValueError("actor_type is required")

        # Validate field lengths
        if len(kwargs.get("display_name", "")) > self.MAX_DISPLAY_NAME_LENGTH:
            raise ValueError(
                f"display_name exceeds maximum length of {self.MAX_DISPLAY_NAME_LENGTH}"
            )

        # Validate actor type
        actor_type = kwargs.get("actor_type", "")
        if actor_type not in self.VALID_ACTOR_TYPES:
            raise ValueError(
                f"Invalid actor_type: {actor_type}. "
                f"Must be one of: {', '.join(self.VALID_ACTOR_TYPES)}"
            )

        # Validate email if provided
        email = kwargs.get("email")
        if email is not None:
            self._validate_email(email)

        # Validate phone if provided
        phone = kwargs.get("phone")
        if phone is not None:
            self._validate_phone(phone)

        # Validate activity count
        activity_count = kwargs.get("activity_count", 0)
        if activity_count < 0:
            raise ValueError("activity_count cannot be negative")

        # Reference number will be generated via ensure_reference_number(db)

        # Handle profile/profile_data initialization
        # Check if 'profile' was passed (new typed interface)
        if "profile" in kwargs:
            profile_value = kwargs.pop("profile")
            # We'll set this after __init__ via the property
            defer_profile = profile_value
        else:
            defer_profile = None
            # Set default for profile_data if not provided
            if "profile_data" not in kwargs:
                kwargs["profile_data"] = {}

        # Handle integration_meta/integration_metadata initialization
        if "integration_meta" in kwargs:
            integration_value = kwargs.pop("integration_meta")
            defer_integration = integration_value
            # Don't set integration_metadata default if integration_meta was provided
        elif "integration_metadata" in kwargs and hasattr(
            self.__class__, "integration_meta"
        ):
            # If we have a typed field and raw data was provided, defer setting it
            defer_integration = kwargs.pop("integration_metadata")
        else:
            defer_integration = None
            # Set default for integration_metadata if not provided
            if "integration_metadata" not in kwargs:
                kwargs["integration_metadata"] = {}

        # Set other defaults
        if "activity_count" not in kwargs:
            kwargs["activity_count"] = 0

        # Don't set reference_number here - let ensure_reference_number handle it
        # The field will be populated either:
        # 1. By ensure_reference_number() when called explicitly
        # 2. By the caller if they provide it
        # Note: This may cause issues if objects are saved without calling ensure_reference_number

        super().__init__(**kwargs)

        # Set typed fields after initialization if they were provided
        if defer_profile is not None:
            self.profile = defer_profile
        if defer_integration is not None:
            self.integration_meta = defer_integration

    async def _generate_reference_number(self, session: Any) -> str:
        """Generate a reference number using DB-backed sequence (BE-65)."""
        pattern_config = getattr(self.__class__, "Pattern", None)
        prefix = (
            getattr(pattern_config, "reference_prefix", "ACT")
            if pattern_config
            else "ACT"
        )
        reset = (
            getattr(pattern_config, "sequence_period", "yearly")
            if pattern_config
            else "yearly"
        )

        now = datetime.now(UTC)
        if reset == "yearly":
            period = f"{now.year}"
        elif reset == "monthly":
            period = f"{now.year}-{now.month:02d}"
        elif reset == "daily":
            period = f"{now.year}-{now.month:02d}-{now.day:02d}"
        elif reset in ("never", "none"):
            period = ""
        else:
            period = f"{now.year}"

        from pattern_stack.atoms.patterns.sequences import (
            format_sequence_number,
            get_next_sequence,
        )

        seq = await get_next_sequence(session, prefix, period)
        return format_sequence_number(prefix, period, seq)

    def _validate_email(self, email: str) -> None:
        """Validate email format and length.

        Args:
            email: Email address to validate

        Raises:
            ValueError: If email is invalid
        """
        if len(email) > self.MAX_EMAIL_LENGTH:
            raise ValueError(f"email exceeds maximum length of {self.MAX_EMAIL_LENGTH}")

        # Basic email validation
        email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(email_pattern, email):
            raise ValueError(f"Invalid email format: {email}")

    def _validate_phone(self, phone: str) -> None:
        """Validate phone number length.

        Args:
            phone: Phone number to validate

        Raises:
            ValueError: If phone is invalid
        """
        if len(phone) > self.MAX_PHONE_LENGTH:
            raise ValueError(f"phone exceeds maximum length of {self.MAX_PHONE_LENGTH}")

    def validate(self) -> None:
        """Validate the actor pattern instance.

        Performs validation including:
        - Actor type is valid
        - Email format if provided
        - Activity count is non-negative

        Raises:
            ValueError: If validation fails
        """
        # Validate actor type
        if self.actor_type not in self.VALID_ACTOR_TYPES:
            raise ValueError(
                f"Invalid actor_type: {self.actor_type}. "
                f"Must be one of: {', '.join(self.VALID_ACTOR_TYPES)}"
            )

        # Validate email if present
        if self.email:
            self._validate_email(self.email)

        # Validate phone if present
        if self.phone:
            self._validate_phone(self.phone)

        # Validate activity count
        if self.activity_count < 0:
            raise ValueError("activity_count cannot be negative")

    def record_activity(self) -> None:
        """Record an activity for this actor.

        Updates last_activity_at to current time and increments activity_count.
        """
        self.last_activity_at = datetime.now(UTC)
        self.activity_count += 1

    def get_activity_metrics(self) -> dict[str, Any]:
        """Get comprehensive activity metrics for the actor.

        Returns:
            Dictionary containing activity metrics and status
        """
        now = datetime.now(UTC)

        # Calculate days since last activity
        days_since_last_activity = None
        if self.last_activity_at:
            delta = now - self.last_activity_at
            days_since_last_activity = delta.days

        # Determine if actor is considered active (activity within 30 days)
        is_active = False
        if self.last_activity_at:
            is_active = (
                days_since_last_activity is not None and days_since_last_activity < 30
            )

        return {
            "total_activities": self.activity_count,
            "last_activity_at": self.last_activity_at,
            "days_since_last_activity": days_since_last_activity,
            "is_active": is_active,
            "actor_type": self.actor_type,
            "display_name": self.display_name,
        }

    def is_contactable(self) -> bool:
        """Check if this actor type supports contact information.

        Returns:
            True if actor type can have email/phone, False otherwise
        """
        return self.actor_type in self.CONTACTABLE_TYPES

    def set_contact_info(
        self, email: str | None = None, phone: str | None = None
    ) -> None:
        """Set contact information for the actor.

        Args:
            email: Email address to set
            phone: Phone number to set

        Raises:
            ValueError: If actor type doesn't support contact info or validation fails
        """
        if not self.is_contactable():
            raise ValueError(
                f"Actor type '{self.actor_type}' does not support contact information"
            )

        if email is not None:
            self._validate_email(email)
            self.email = email

        if phone is not None:
            self._validate_phone(phone)
            self.phone = phone

    def update_profile(self, updates: dict[str, Any]) -> None:
        """Safely update profile data.

        Args:
            updates: Dictionary of profile updates to merge

        Note:
            With typed profiles, this now updates individual fields on the
            Pydantic model rather than replacing the whole dictionary.
        """
        if not isinstance(updates, dict):
            raise ValueError("Profile updates must be a dictionary")

        # Check if we have a typed profile
        if hasattr(self, "profile") and hasattr(self.profile, "update"):
            # Update the typed profile using the Pydantic model's update method
            self.profile.update(**updates)
        else:
            # Fallback for non-typed profiles (backward compatibility)
            current_profile = self.profile_data or {}
            current_profile.update(updates)
            self.profile_data = current_profile

    def get_actor_summary(self) -> dict[str, Any]:
        """Get a formatted summary of actor information.

        Returns:
            Dictionary containing key actor information
        """
        # Handle typed profile fields
        profile_fields = []
        if hasattr(self, "profile") and self.profile is not None:
            # Get fields from Pydantic model
            profile_fields = list(self.profile.model_fields.keys())
        elif hasattr(self, "profile_data") and self.profile_data:
            # Fallback to dict keys for non-typed profiles
            profile_fields = list(self.profile_data.keys())

        return {
            "reference_number": self.reference_number,
            "display_name": self.display_name,
            "actor_type": self.actor_type,
            "email": self.email,
            "phone": self.phone,
            "external_id": self.external_id,
            "is_contactable": self.is_contactable(),
            "activity_count": self.activity_count,
            "last_activity_at": self.last_activity_at,
            "profile_fields": profile_fields,
        }
