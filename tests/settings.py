"""Test settings and configuration."""

import os

from passlib.context import CryptContext

# Import centralized settings
from pattern_stack.atoms.config import settings


class TestSettings:
    """Centralized test configuration that extends main settings."""

    def __init__(self):
        # Use centralized settings as base
        self._settings = settings

        # Force test environment
        os.environ["ENVIRONMENT"] = "testing"

        # Database URLs from centralized config
        self.TEST_DATABASE_URL: str = self._settings.TEST_DATABASE_URL
        self.SYNC_TEST_DATABASE_URL: str = self._settings.SYNC_TEST_DATABASE_URL

        # Test database options
        self.TEST_DB_ECHO: bool = self._settings.TEST_DB_ECHO
        self.TEST_DB_POOL_SIZE: int | None = None  # Use StaticPool for in-memory

        # Test user defaults
        self.DEFAULT_TEST_EMAIL: str = "test@example.com"
        self.DEFAULT_TEST_USERNAME: str = "testuser"
        self.DEFAULT_TEST_PASSWORD: str = "Test123!@#"
        self.DEFAULT_TEST_FULL_NAME: str = "Test User"

        # Generate password hash dynamically instead of hardcoding (HOOP-25)
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.DEFAULT_TEST_HASHED_PASSWORD: str = pwd_context.hash(
            self.DEFAULT_TEST_PASSWORD
        )

        # Test league defaults
        self.DEFAULT_TEST_LEAGUE_NAME: str = "Test League"
        self.DEFAULT_TEST_MAX_TEAMS: int = 12
        self.DEFAULT_TEST_SEASON_YEAR: int = 2024

        # External service mocks
        self.MOCK_NBA_API_PATH: str = "app.atoms.external.nba_api.NBAAPIClient"
        self.MOCK_REDIS_PATH: str = "app.atoms.cache.redis_client"
        self.MOCK_EMAIL_PATH: str = "app.atoms.notifications.email.send_email"


# Single instance
test_settings = TestSettings()
