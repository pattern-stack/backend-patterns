"""User preferences configuration settings."""

from functools import lru_cache
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from pattern_stack.atoms.config.settings import settings


class NotificationPreferences(BaseModel):
    """User notification preferences."""

    # Email notifications
    email_notifications: bool = Field(
        default=True, description="Enable email notifications by default"
    )
    marketing_emails: bool = Field(
        default=False, description="Enable marketing email notifications"
    )
    security_alerts: bool = Field(
        default=True, description="Enable security alert emails"
    )

    # Push notifications
    push_notifications: bool = Field(
        default=True, description="Enable push notifications"
    )

    # Notification frequency
    notification_frequency: Literal["immediate", "daily", "weekly", "never"] = Field(
        default="immediate", description="Notification frequency preference"
    )


class DisplayPreferences(BaseModel):
    """User display and interface preferences."""

    # Theme and appearance
    theme: Literal["light", "dark", "system"] = Field(
        default="system", description="UI theme preference"
    )
    language: str = Field(default="en", description="Display language (ISO 639-1 code)")
    timezone: str = Field(default="UTC", description="User's preferred timezone")
    locale: str = Field(default="en-US", description="User's locale for formatting")

    # Data display
    date_format: Literal["ISO", "US", "EU", "LOCAL"] = Field(
        default="LOCAL", description="Preferred date format"
    )
    time_format: Literal["12", "24"] = Field(
        default="12", description="Preferred time format (12 or 24 hour)"
    )
    number_format: Literal["US", "EU", "LOCAL"] = Field(
        default="LOCAL", description="Preferred number format"
    )

    @field_validator("language")
    @classmethod
    def validate_language(cls, v: str) -> str:
        """Validate language code format."""
        if len(v) not in [2, 5]:  # Accept both 'en' and 'en-US' formats
            raise ValueError(
                "Language must be 2-letter ISO code or locale format (e.g., 'en' or 'en-US')"
            )
        return v.lower()

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: str) -> str:
        """Validate timezone format."""
        # Basic validation - in production, you might want to validate against pytz/zoneinfo
        if not v or len(v) > 50:
            raise ValueError("Invalid timezone format")
        return v

    @field_validator("locale")
    @classmethod
    def validate_locale(cls, v: str) -> str:
        """Validate locale format."""
        if not v or len(v) > 10:
            raise ValueError("Invalid locale format")
        return v


class PrivacyPreferences(BaseModel):
    """User privacy preferences."""

    # Profile visibility
    profile_public: bool = Field(
        default=True, description="Make profile visible to other users"
    )
    show_email: bool = Field(
        default=False, description="Show email address in public profile"
    )
    show_real_name: bool = Field(
        default=True, description="Show real name in public profile"
    )

    # Activity tracking
    track_activity: bool = Field(
        default=True, description="Allow activity tracking for analytics"
    )
    share_analytics: bool = Field(
        default=False, description="Share anonymized data for product improvement"
    )

    # Data retention
    keep_data_on_delete: bool = Field(
        default=False, description="Keep anonymized data after account deletion"
    )


class AccessibilityPreferences(BaseModel):
    """User accessibility preferences."""

    # Visual accessibility
    high_contrast: bool = Field(default=False, description="Enable high contrast mode")
    large_text: bool = Field(default=False, description="Enable larger text size")
    reduce_motion: bool = Field(
        default=False, description="Reduce animations and motion"
    )

    # Screen reader support
    screen_reader_mode: bool = Field(
        default=False, description="Enable screen reader optimizations"
    )

    # Keyboard navigation
    keyboard_navigation: bool = Field(
        default=False, description="Enable enhanced keyboard navigation"
    )


class UserPreferences(BaseModel):
    """Comprehensive user preferences configuration."""

    # Default preferences for new users
    defaults_enabled: bool = Field(
        default=True, description="Use system defaults for new users"
    )

    # Preference categories
    notifications: NotificationPreferences = Field(
        default_factory=NotificationPreferences,
        description="User notification preferences",
    )
    display: DisplayPreferences = Field(
        default_factory=DisplayPreferences, description="User display preferences"
    )
    privacy: PrivacyPreferences = Field(
        default_factory=PrivacyPreferences, description="User privacy preferences"
    )
    accessibility: AccessibilityPreferences = Field(
        default_factory=AccessibilityPreferences,
        description="User accessibility preferences",
    )

    def get_default_settings(self) -> dict[str, Any]:
        """Get default user settings for new users."""
        return {
            "email_notifications": self.notifications.email_notifications,
            "marketing_emails": self.notifications.marketing_emails,
            "security_alerts": self.notifications.security_alerts,
            "push_notifications": self.notifications.push_notifications,
            "notification_frequency": self.notifications.notification_frequency,
            "theme": self.display.theme,
            "language": self.display.language,
            "timezone": self.display.timezone,
            "locale": self.display.locale,
            "date_format": self.display.date_format,
            "time_format": self.display.time_format,
            "number_format": self.display.number_format,
            "profile_public": self.privacy.profile_public,
            "show_email": self.privacy.show_email,
            "show_real_name": self.privacy.show_real_name,
            "track_activity": self.privacy.track_activity,
            "share_analytics": self.privacy.share_analytics,
            "keep_data_on_delete": self.privacy.keep_data_on_delete,
            "high_contrast": self.accessibility.high_contrast,
            "large_text": self.accessibility.large_text,
            "reduce_motion": self.accessibility.reduce_motion,
            "screen_reader_mode": self.accessibility.screen_reader_mode,
            "keyboard_navigation": self.accessibility.keyboard_navigation,
        }

    def get_user_settings(
        self, user_timezone: str | None = None, user_locale: str | None = None
    ) -> dict[str, Any]:
        """Get user settings with user-specific overrides."""
        settings_data = self.get_default_settings()

        # Override with user-specific values if provided
        if user_timezone:
            settings_data["timezone"] = user_timezone
        if user_locale:
            settings_data["locale"] = user_locale

        return settings_data


def get_user_preferences_config() -> UserPreferences:
    """Get user preferences configuration from settings."""
    # Create config with environment-based overrides
    return UserPreferences(
        defaults_enabled=True,
        notifications=NotificationPreferences(
            # Can be overridden by environment variables
            email_notifications=getattr(settings, "DEFAULT_EMAIL_NOTIFICATIONS", True),
            marketing_emails=getattr(settings, "DEFAULT_MARKETING_EMAILS", False),
            security_alerts=getattr(settings, "DEFAULT_SECURITY_ALERTS", True),
            push_notifications=getattr(settings, "DEFAULT_PUSH_NOTIFICATIONS", True),
        ),
        display=DisplayPreferences(
            theme=getattr(settings, "DEFAULT_THEME", "system"),
            language=getattr(settings, "DEFAULT_LANGUAGE", "en"),
            timezone=getattr(settings, "DEFAULT_TIMEZONE", "UTC"),
            locale=getattr(settings, "DEFAULT_LOCALE", "en-US"),
        ),
        privacy=PrivacyPreferences(
            profile_public=getattr(settings, "DEFAULT_PROFILE_PUBLIC", True),
            track_activity=getattr(settings, "DEFAULT_TRACK_ACTIVITY", True),
            share_analytics=getattr(settings, "DEFAULT_SHARE_ANALYTICS", False),
        ),
        accessibility=AccessibilityPreferences(),
    )


@lru_cache
def get_cached_user_preferences_config() -> UserPreferences:
    """Get cached user preferences configuration."""
    return get_user_preferences_config()


# Global user preferences instance
user_preferences = get_cached_user_preferences_config()
