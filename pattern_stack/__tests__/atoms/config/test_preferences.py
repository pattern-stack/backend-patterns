"""Tests for user preferences configuration."""

from unittest.mock import patch

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.config.preferences import (
    AccessibilityPreferences,
    DisplayPreferences,
    NotificationPreferences,
    PrivacyPreferences,
    UserPreferences,
    get_cached_user_preferences_config,
    get_user_preferences_config,
    user_preferences,
)


class TestNotificationPreferences:
    """Test notification preferences model."""

    def test_default_values(self):
        """Test default notification values."""
        config = NotificationPreferences()

        assert config.email_notifications is True
        assert config.marketing_emails is False
        assert config.security_alerts is True
        assert config.push_notifications is True
        assert config.notification_frequency == "immediate"

    def test_custom_values(self):
        """Test custom notification values."""
        config = NotificationPreferences(
            email_notifications=False,
            marketing_emails=True,
            security_alerts=False,
            push_notifications=False,
            notification_frequency="daily",
        )

        assert config.email_notifications is False
        assert config.marketing_emails is True
        assert config.security_alerts is False
        assert config.push_notifications is False
        assert config.notification_frequency == "daily"

    def test_notification_frequency_validation(self):
        """Test notification frequency validation."""
        # Valid frequencies
        valid_frequencies = ["immediate", "daily", "weekly", "never"]
        for freq in valid_frequencies:
            config = NotificationPreferences(notification_frequency=freq)
            assert config.notification_frequency == freq

        # Invalid frequency should raise ValidationError
        with pytest.raises(ValidationError):
            NotificationPreferences(notification_frequency="invalid")


class TestDisplayPreferences:
    """Test display preferences model."""

    def test_default_values(self):
        """Test default display values."""
        config = DisplayPreferences()

        assert config.theme == "system"
        assert config.language == "en"
        assert config.timezone == "UTC"
        assert config.locale == "en-US"
        assert config.date_format == "LOCAL"
        assert config.time_format == "12"
        assert config.number_format == "LOCAL"

    def test_custom_values(self):
        """Test custom display values."""
        config = DisplayPreferences(
            theme="dark",
            language="es",
            timezone="America/New_York",
            locale="es-ES",
            date_format="EU",
            time_format="24",
            number_format="EU",
        )

        assert config.theme == "dark"
        assert config.language == "es"
        assert config.timezone == "America/New_York"
        assert config.locale == "es-ES"
        assert config.date_format == "EU"
        assert config.time_format == "24"
        assert config.number_format == "EU"

    def test_language_validation(self):
        """Test language code validation."""
        # Valid language codes
        valid_languages = ["en", "es", "fr", "de", "ja", "zh", "en-US", "es-ES"]
        for lang in valid_languages:
            config = DisplayPreferences(language=lang)
            assert config.language == lang.lower()

        # Invalid language codes should raise ValidationError
        invalid_languages = ["english", "x", "toolong", "en-US-invalid"]
        for lang in invalid_languages:
            with pytest.raises(ValidationError):
                DisplayPreferences(language=lang)

    def test_timezone_validation(self):
        """Test timezone validation."""
        # Valid timezones
        valid_timezones = ["UTC", "America/New_York", "Europe/London", "Asia/Tokyo"]
        for tz in valid_timezones:
            config = DisplayPreferences(timezone=tz)
            assert config.timezone == tz

        # Invalid timezones should raise ValidationError
        invalid_timezones = ["", "x" * 51]  # Empty or too long
        for tz in invalid_timezones:
            with pytest.raises(ValidationError):
                DisplayPreferences(timezone=tz)

    def test_locale_validation(self):
        """Test locale validation."""
        # Valid locales
        valid_locales = ["en-US", "es-ES", "fr-FR", "de-DE", "ja-JP", "zh-CN"]
        for locale in valid_locales:
            config = DisplayPreferences(locale=locale)
            assert config.locale == locale

        # Invalid locales should raise ValidationError
        invalid_locales = ["", "x" * 11]  # Empty or too long
        for locale in invalid_locales:
            with pytest.raises(ValidationError):
                DisplayPreferences(locale=locale)

    def test_theme_validation(self):
        """Test theme validation."""
        # Valid themes
        valid_themes = ["light", "dark", "system"]
        for theme in valid_themes:
            config = DisplayPreferences(theme=theme)
            assert config.theme == theme

        # Invalid theme should raise ValidationError
        with pytest.raises(ValidationError):
            DisplayPreferences(theme="invalid")

    def test_time_format_validation(self):
        """Test time format validation."""
        # Valid time formats
        valid_formats = ["12", "24"]
        for fmt in valid_formats:
            config = DisplayPreferences(time_format=fmt)
            assert config.time_format == fmt

        # Invalid time format should raise ValidationError
        with pytest.raises(ValidationError):
            DisplayPreferences(time_format="invalid")


class TestPrivacyPreferences:
    """Test privacy preferences model."""

    def test_default_values(self):
        """Test default privacy values."""
        config = PrivacyPreferences()

        assert config.profile_public is True
        assert config.show_email is False
        assert config.show_real_name is True
        assert config.track_activity is True
        assert config.share_analytics is False
        assert config.keep_data_on_delete is False

    def test_custom_values(self):
        """Test custom privacy values."""
        config = PrivacyPreferences(
            profile_public=False,
            show_email=True,
            show_real_name=False,
            track_activity=False,
            share_analytics=True,
            keep_data_on_delete=True,
        )

        assert config.profile_public is False
        assert config.show_email is True
        assert config.show_real_name is False
        assert config.track_activity is False
        assert config.share_analytics is True
        assert config.keep_data_on_delete is True


class TestAccessibilityPreferences:
    """Test accessibility preferences model."""

    def test_default_values(self):
        """Test default accessibility values."""
        config = AccessibilityPreferences()

        assert config.high_contrast is False
        assert config.large_text is False
        assert config.reduce_motion is False
        assert config.screen_reader_mode is False
        assert config.keyboard_navigation is False

    def test_custom_values(self):
        """Test custom accessibility values."""
        config = AccessibilityPreferences(
            high_contrast=True,
            large_text=True,
            reduce_motion=True,
            screen_reader_mode=True,
            keyboard_navigation=True,
        )

        assert config.high_contrast is True
        assert config.large_text is True
        assert config.reduce_motion is True
        assert config.screen_reader_mode is True
        assert config.keyboard_navigation is True


class TestUserPreferences:
    """Test user preferences model."""

    def test_default_values(self):
        """Test default user preferences values."""
        config = UserPreferences()

        assert config.defaults_enabled is True
        assert isinstance(config.notifications, NotificationPreferences)
        assert isinstance(config.display, DisplayPreferences)
        assert isinstance(config.privacy, PrivacyPreferences)
        assert isinstance(config.accessibility, AccessibilityPreferences)

    def test_custom_values(self):
        """Test custom user preferences values."""
        custom_notifications = NotificationPreferences(email_notifications=False)
        custom_display = DisplayPreferences(theme="dark")
        custom_privacy = PrivacyPreferences(profile_public=False)
        custom_accessibility = AccessibilityPreferences(high_contrast=True)

        config = UserPreferences(
            defaults_enabled=False,
            notifications=custom_notifications,
            display=custom_display,
            privacy=custom_privacy,
            accessibility=custom_accessibility,
        )

        assert config.defaults_enabled is False
        assert config.notifications.email_notifications is False
        assert config.display.theme == "dark"
        assert config.privacy.profile_public is False
        assert config.accessibility.high_contrast is True

    def test_get_default_settings(self):
        """Test get_default_settings method."""
        config = UserPreferences()
        settings = config.get_default_settings()

        # Check that all expected keys are present
        expected_keys = {
            "email_notifications",
            "marketing_emails",
            "security_alerts",
            "push_notifications",
            "notification_frequency",
            "theme",
            "language",
            "timezone",
            "locale",
            "date_format",
            "time_format",
            "number_format",
            "profile_public",
            "show_email",
            "show_real_name",
            "track_activity",
            "share_analytics",
            "keep_data_on_delete",
            "high_contrast",
            "large_text",
            "reduce_motion",
            "screen_reader_mode",
            "keyboard_navigation",
        }
        assert set(settings.keys()) == expected_keys

        # Check some default values
        assert settings["email_notifications"] is True
        assert settings["marketing_emails"] is False
        assert settings["theme"] == "system"
        assert settings["language"] == "en"
        assert settings["timezone"] == "UTC"
        assert settings["locale"] == "en-US"
        assert settings["profile_public"] is True
        assert settings["high_contrast"] is False

    def test_get_user_settings_no_overrides(self):
        """Test get_user_settings without overrides."""
        config = UserPreferences()
        settings = config.get_user_settings()

        # Should return same as get_default_settings when no overrides
        default_settings = config.get_default_settings()
        assert settings == default_settings

    def test_get_user_settings_with_overrides(self):
        """Test get_user_settings with user-specific overrides."""
        config = UserPreferences()
        settings = config.get_user_settings(
            user_timezone="America/New_York", user_locale="es-ES"
        )

        # Should use user-specific values
        assert settings["timezone"] == "America/New_York"
        assert settings["locale"] == "es-ES"

        # Other values should remain default
        assert settings["theme"] == "system"
        assert settings["language"] == "en"
        assert settings["email_notifications"] is True

    def test_get_user_settings_partial_overrides(self):
        """Test get_user_settings with partial overrides."""
        config = UserPreferences()

        # Only timezone override
        settings = config.get_user_settings(user_timezone="Europe/Paris")
        assert settings["timezone"] == "Europe/Paris"
        assert settings["locale"] == "en-US"  # Should remain default

        # Only locale override
        settings = config.get_user_settings(user_locale="fr-FR")
        assert settings["timezone"] == "UTC"  # Should remain default
        assert settings["locale"] == "fr-FR"


class TestUserPreferencesConfiguration:
    """Test user preferences configuration functions."""

    def test_get_user_preferences_config_defaults(self):
        """Test get_user_preferences_config with default settings."""
        config = get_user_preferences_config()

        assert isinstance(config, UserPreferences)
        assert config.defaults_enabled is True
        assert config.notifications.email_notifications is True
        assert config.display.theme == "system"
        assert config.privacy.profile_public is True

    @patch("pattern_stack.atoms.config.preferences.settings")
    def test_get_user_preferences_config_with_environment_overrides(
        self, mock_settings
    ):
        """Test get_user_preferences_config with environment variable overrides."""
        # Mock settings with custom values
        mock_settings.DEFAULT_EMAIL_NOTIFICATIONS = False
        mock_settings.DEFAULT_THEME = "dark"
        mock_settings.DEFAULT_LANGUAGE = "es"
        mock_settings.DEFAULT_PROFILE_PUBLIC = False

        # Mock getattr to return our custom values
        def mock_getattr(obj, name, default=None):
            if name == "DEFAULT_EMAIL_NOTIFICATIONS":
                return False
            if name == "DEFAULT_THEME":
                return "dark"
            if name == "DEFAULT_LANGUAGE":
                return "es"
            if name == "DEFAULT_PROFILE_PUBLIC":
                return False
            return default

        with patch(
            "pattern_stack.atoms.config.preferences.getattr", side_effect=mock_getattr
        ):
            config = get_user_preferences_config()

            assert config.notifications.email_notifications is False
            assert config.display.theme == "dark"
            assert config.display.language == "es"
            assert config.privacy.profile_public is False

    def test_get_cached_user_preferences_config(self):
        """Test cached user preferences configuration."""
        config1 = get_cached_user_preferences_config()
        config2 = get_cached_user_preferences_config()

        # Should return the same instance (cached)
        assert config1 is config2
        assert isinstance(config1, UserPreferences)

    def test_global_user_preferences_instance(self):
        """Test global user_preferences instance."""
        assert isinstance(user_preferences, UserPreferences)

        # Should be the same as cached config
        cached_config = get_cached_user_preferences_config()
        assert user_preferences is cached_config


class TestUserPreferencesIntegration:
    """Test user preferences integration scenarios."""

    def test_complete_user_settings_workflow(self):
        """Test complete workflow of getting user settings."""
        config = UserPreferences(
            notifications=NotificationPreferences(
                email_notifications=False,
                marketing_emails=True,
            ),
            display=DisplayPreferences(
                theme="dark",
                language="es",
            ),
            privacy=PrivacyPreferences(
                profile_public=False,
                track_activity=False,
            ),
            accessibility=AccessibilityPreferences(
                high_contrast=True,
                large_text=True,
            ),
        )

        # Get settings with user-specific overrides
        settings = config.get_user_settings(
            user_timezone="America/Los_Angeles", user_locale="es-MX"
        )

        # Check configuration values are used
        assert settings["email_notifications"] is False
        assert settings["marketing_emails"] is True
        assert settings["theme"] == "dark"
        assert settings["language"] == "es"
        assert settings["profile_public"] is False
        assert settings["track_activity"] is False
        assert settings["high_contrast"] is True
        assert settings["large_text"] is True

        # Check user-specific overrides are applied
        assert settings["timezone"] == "America/Los_Angeles"
        assert settings["locale"] == "es-MX"

    def test_default_settings_with_environment_simulation(self):
        """Test default settings behavior simulating production environment."""
        # Create config that simulates production environment settings
        config = UserPreferences(
            notifications=NotificationPreferences(
                email_notifications=True,
                marketing_emails=False,  # Disabled by default in production
                security_alerts=True,
            ),
            display=DisplayPreferences(
                theme="system",
                language="en",
            ),
            privacy=PrivacyPreferences(
                profile_public=True,
                track_activity=True,
                share_analytics=False,  # Disabled by default
            ),
        )

        settings = config.get_default_settings()

        # Verify production-appropriate defaults
        assert settings["email_notifications"] is True
        assert settings["marketing_emails"] is False
        assert settings["security_alerts"] is True
        assert settings["share_analytics"] is False
        assert settings["profile_public"] is True
        assert settings["track_activity"] is True
