"""UI information for Pattern Stack services."""

from dataclasses import dataclass
from typing import Optional

from pattern_stack.atoms.services.config import ServiceConfig, RedisUI


@dataclass
class ServiceUIInfo:
    """Information about a service's UI."""
    name: str
    url: str
    username: Optional[str] = None
    password: Optional[str] = None
    additional_info: Optional[dict] = None

    def format(self) -> str:
        """Format UI info for display."""
        lines = [f"  {self.name:20} {self.url}"]
        if self.username:
            lines.append(f"    Username: {self.username}")
        if self.password:
            lines.append(f"    Password: {self.password}")
        if self.additional_info:
            for key, value in self.additional_info.items():
                lines.append(f"    {key}: {value}")
        return "\n".join(lines)


class UIInfoProvider:
    """Provides UI information for services."""

    def __init__(self, config: ServiceConfig):
        """Initialize with configuration.

        Args:
            config: Service configuration
        """
        self.config = config

    def get_all_ui_info(self, redis_ui: RedisUI = RedisUI.NONE) -> list[ServiceUIInfo]:
        """Get UI info for all services.

        Args:
            redis_ui: Which Redis UI is being used

        Returns:
            List of UI information
        """
        ui_info = []

        # Adminer (PostgreSQL)
        ui_info.append(ServiceUIInfo(
            name="Adminer (PostgreSQL):",
            url=f"http://localhost:{self.config.ports.adminer}",
            username=self.config.credentials.postgres_user,
            password=self.config.credentials.postgres_password,
            additional_info={
                "Server": "postgres",
                "Database": self.config.credentials.postgres_db
            }
        ))

        # Redis UI
        if redis_ui == RedisUI.COMMANDER:
            ui_info.append(ServiceUIInfo(
                name="Redis Commander:",
                url=f"http://localhost:{self.config.ports.redis_commander}",
                username=self.config.credentials.redis_commander_user or "(none by default)",
                password=self.config.credentials.redis_commander_password or "(none by default)",
                additional_info={
                    "Note": "Set REDIS_COMMANDER_USER/PASSWORD in .env for auth"
                } if not self.config.credentials.redis_commander_user else None
            ))
        elif redis_ui == RedisUI.INSIGHT:
            ui_info.append(ServiceUIInfo(
                name="RedisInsight:",
                url=f"http://localhost:{self.config.ports.redis_insight}",
                additional_info={"Note": "No authentication required"}
            ))

        # MinIO Console
        ui_info.append(ServiceUIInfo(
            name="MinIO Console:",
            url=f"http://localhost:{self.config.ports.minio_console}",
            username=self.config.credentials.minio_user,
            password=self.config.credentials.minio_password
        ))

        return ui_info

    def display_ui_urls(self, redis_ui: RedisUI = RedisUI.NONE) -> None:
        """Display UI URLs to console.

        Args:
            redis_ui: Which Redis UI is being used
        """
        print("\n🌐 Web UI URLs:")
        print("━" * 60)

        for info in self.get_all_ui_info(redis_ui):
            print(info.format())

        print("━" * 60)
        print()

    def get_service_urls(self) -> dict[str, str]:
        """Get service URLs as a dictionary.

        Returns:
            Dictionary of service names to URLs
        """
        return {
            "postgres": f"postgresql://{self.config.credentials.postgres_user}:"
                       f"{self.config.credentials.postgres_password}@"
                       f"localhost:{self.config.ports.postgres}/"
                       f"{self.config.credentials.postgres_db}",
            "redis": f"redis://localhost:{self.config.ports.redis}/0",
            "minio": f"http://localhost:{self.config.ports.minio}",
            "adminer": f"http://localhost:{self.config.ports.adminer}",
            "redis_commander": f"http://localhost:{self.config.ports.redis_commander}",
            "redis_insight": f"http://localhost:{self.config.ports.redis_insight}",
            "minio_console": f"http://localhost:{self.config.ports.minio_console}"
        }