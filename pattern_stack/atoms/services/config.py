"""Service configuration for Pattern Stack."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class RedisUI(str, Enum):
    """Available Redis UI options."""
    COMMANDER = "commander"
    INSIGHT = "insight"
    NONE = "none"


class ServiceProfile(str, Enum):
    """Service profiles for different configurations."""
    CORE = "core"  # Just postgres, redis, minio
    UI = "ui"  # Core + Adminer + Redis Commander
    UI_NATIVE = "ui-native"  # Core + Adminer + RedisInsight
    FULL = "full"  # All services
    REDIS_COMMANDER = "redis-commander"
    REDIS_INSIGHT = "redis-insight"


@dataclass
class ServicePorts:
    """Default service ports."""
    postgres: int = 5432
    redis: int = 6379
    minio: int = 9000
    minio_console: int = 9001
    adminer: int = 8080
    redis_commander: int = 8081
    redis_insight: int = 8001


@dataclass
class ServiceCredentials:
    """Service credentials."""
    postgres_user: str = "pattern_stack"
    postgres_password: str = "password"
    postgres_db: str = "pattern_stack"
    minio_user: str = "minioadmin"
    minio_password: str = "minioadmin"
    redis_commander_user: Optional[str] = None
    redis_commander_password: Optional[str] = None


@dataclass
class ServiceConfig:
    """Complete service configuration."""
    project_prefix: Optional[str] = None
    compose_file: str = "docker-compose.yml"
    env_file: Optional[str] = ".env"
    ports: ServicePorts = None
    credentials: ServiceCredentials = None

    def __post_init__(self):
        if self.ports is None:
            self.ports = ServicePorts()
        if self.credentials is None:
            self.credentials = ServiceCredentials()

    def get_container_name(self, service: str) -> str:
        """Get the container name for a service."""
        prefix = f"{self.project_prefix}-" if self.project_prefix else ""
        return f"{prefix}pattern-stack-{service}"

    def get_compose_command(self, profiles: list[str] = None) -> list[str]:
        """Build docker-compose command with profiles."""
        cmd = ["docker-compose"]

        if self.compose_file != "docker-compose.yml":
            cmd.extend(["-f", self.compose_file])

        if self.env_file:
            cmd.extend(["--env-file", self.env_file])

        if profiles:
            for profile in profiles:
                cmd.extend(["--profile", profile])

        return cmd