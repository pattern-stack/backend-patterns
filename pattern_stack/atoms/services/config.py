"""Service configuration for Pattern Stack."""

from dataclasses import dataclass, field
from enum import Enum


class RedisUI(str, Enum):
    """Available Redis UI options."""

    INSIGHT = "insight"
    NONE = "none"


class ServiceProfile(str, Enum):
    """Service profiles for different configurations."""

    CORE = "core"  # Just postgres, redis, minio
    UI = "ui"  # Core + Adminer + RedisInsight
    FULL = "full"  # All services


@dataclass
class ServicePorts:
    """Service ports using Pattern Stack systematic numbering.

    Format: 5XYZZ where:
    - 5: Pattern Stack namespace
    - X: Project instance (0-9)
    - Y: Service category (0=PostgreSQL, 1=Redis, 2=MinIO)
    - ZZ: Component (00=main, 01=UI/console)

    Default is project 0 (50000-50299 range)
    """

    postgres: int = 50000  # 50000: Project 0, PostgreSQL, main
    adminer: int = 50001  # 50001: Project 0, PostgreSQL, UI
    redis: int = 50100  # 50100: Project 0, Redis, main
    redis_insight: int = 50101  # 50101: Project 0, Redis, UI
    minio: int = 50200  # 50200: Project 0, MinIO, API
    minio_console: int = 50201  # 50201: Project 0, MinIO, Console


@dataclass
class ServiceCredentials:
    """Service credentials."""

    postgres_user: str = "pattern_stack"
    postgres_password: str = "password"
    postgres_db: str = "pattern_stack"
    minio_user: str = "minioadmin"
    minio_password: str = "minioadmin"


@dataclass
class ServiceConfig:
    """Complete service configuration."""

    project_prefix: str | None = None
    compose_file: str = "docker-compose.yml"
    env_file: str | None = ".env"
    ports: ServicePorts = field(default_factory=ServicePorts)
    credentials: ServiceCredentials = field(default_factory=ServiceCredentials)

    def get_container_name(self, service: str) -> str:
        """Get the container name for a service."""
        prefix = f"{self.project_prefix}-" if self.project_prefix else ""
        return f"{prefix}pattern-stack-{service}"

    def get_compose_command(self, profiles: list[str] | None = None) -> list[str]:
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
