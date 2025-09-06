"""Finance Tracker Demo Application Settings."""

from functools import lru_cache
from typing import ClassVar

from pydantic import Field

from pattern_stack.atoms.config.settings import Settings as BaseSettings


class FinanceTrackerSettings(BaseSettings):
    """Settings for the Finance Tracker demo application."""

    # Override app-specific settings
    APP_NAME: str = Field(
        default="Finance Tracker Demo", description="Application name"
    )
    APP_VERSION: str = Field(default="0.1.0", description="Application version")

    # Database - use environment variable with fallback
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://pattern_stack:password@localhost:5432/finance_tracker_demo",
        description="PostgreSQL database connection URL",
    )

    # API Configuration
    API_V1_PREFIX: str = Field(default="/api/v1", description="API version 1 prefix")
    API_TITLE: str = Field(
        default="Finance Tracker API", description="API documentation title"
    )
    API_DESCRIPTION: str = Field(
        default="Demo application showcasing Pattern Stack's capabilities for building "
        "financial applications using Atomic Architecture.",
        description="API documentation description",
    )

    # Demo-specific settings
    DEMO_MODE: bool = Field(default=True, description="Enable demo mode features")
    DEMO_SEED_DATA: bool = Field(
        default=False, description="Automatically seed demo data on startup"
    )

    # Simplified auth for demo
    DEMO_USER_EMAIL: str = Field(
        default="demo@finance-tracker.example", description="Default demo user email"
    )
    DEMO_USER_PASSWORD: str = Field(
        default="DemoPass123!", description="Default demo user password"
    )

    # Server configuration
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")
    RELOAD: bool = Field(default=True, description="Enable auto-reload in development")

    model_config: ClassVar = {
        "env_file": ".env",
        "env_prefix": "FINANCE_TRACKER_",
        "case_sensitive": True,
        "env_file_encoding": "utf-8",
    }


@lru_cache
def get_settings() -> FinanceTrackerSettings:
    """Get cached settings instance for the finance tracker."""
    return FinanceTrackerSettings()


settings = get_settings()
