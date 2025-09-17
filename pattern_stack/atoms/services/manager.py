"""Service manager for Pattern Stack development services."""

import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from pattern_stack.atoms.services.config import (
    RedisUI,
    ServiceConfig,
    ServiceProfile
)
from pattern_stack.atoms.services.docker_compose import DockerComposeWrapper
from pattern_stack.atoms.services.ui_info import UIInfoProvider


class ServiceManager:
    """Manages Pattern Stack development services."""

    def __init__(
        self,
        project_prefix: Optional[str] = None,
        working_dir: Optional[Path] = None,
        env_file: Optional[str] = ".env"
    ):
        """Initialize service manager.

        Args:
            project_prefix: Optional prefix for container names
            working_dir: Working directory for docker-compose
            env_file: Path to environment file
        """
        self.config = ServiceConfig(
            project_prefix=project_prefix,
            env_file=env_file
        )
        self.working_dir = working_dir or Path.cwd()
        self.docker = DockerComposeWrapper(self.config, self.working_dir)
        self.ui_info = UIInfoProvider(self.config)

        # Load environment variables from .env if it exists
        self._load_env_file()

    def _load_env_file(self) -> None:
        """Load environment variables from .env file."""
        if self.config.env_file:
            env_path = self.working_dir / self.config.env_file
            if env_path.exists():
                from dotenv import load_dotenv
                load_dotenv(env_path)

                # Update config with env values
                # PROJECT_NAME is the new standard, but support PROJECT_PREFIX for backwards compat
                if "PROJECT_NAME" in os.environ:
                    self.config.project_prefix = os.environ["PROJECT_NAME"]
                elif "PROJECT_PREFIX" in os.environ:
                    self.config.project_prefix = os.environ["PROJECT_PREFIX"]
            else:
                # If .env doesn't exist, set env_file to None to avoid docker-compose error
                self.config.env_file = None

    def start(
        self,
        profile: ServiceProfile = ServiceProfile.CORE,
        redis_ui: Optional[RedisUI] = None,
        wait: bool = True
    ) -> None:
        """Start services with specified profile.

        Args:
            profile: Service profile to use
            redis_ui: Redis UI choice (overrides profile)
            wait: Wait for services to be healthy
        """
        profiles = self._get_profiles(profile, redis_ui)

        print(f"🚀 Starting services with profile: {profile.value}")
        if redis_ui:
            print(f"   Using Redis UI: {redis_ui.value}")

        try:
            self.docker.up(profiles=profiles)
        except subprocess.CalledProcessError as e:
            if "container name" in str(e) and "already in use" in str(e):
                print("\n⚠️  Container name conflict detected!")
                print("This happens when switching between projects or after unclean shutdowns.")
                print("\nOptions to fix:")
                print("1. Stop existing containers: pts services down")
                print("2. Remove all containers: docker rm -f $(docker ps -aq)")
                print("3. Use a different PROJECT_NAME in .env")
                raise
            else:
                raise

        if wait:
            print("⏳ Waiting for services to be healthy...")
            if self.docker.wait_for_healthy(timeout=30):
                print("✅ All services are healthy!")
            else:
                print("⚠️  Services may not be fully ready yet")

        # Display UI URLs if UI services are included
        if profile in [ServiceProfile.UI, ServiceProfile.UI_NATIVE, ServiceProfile.FULL]:
            self.show_urls(redis_ui or self._default_redis_ui(profile))

    def stop(self, remove_volumes: bool = False) -> None:
        """Stop all services.

        Args:
            remove_volumes: Also remove data volumes
        """
        if remove_volumes:
            print("⚠️  WARNING: This will delete all service data!")
            print("Press Ctrl+C to cancel, or wait 5 seconds to continue...")
            try:
                time.sleep(5)
            except KeyboardInterrupt:
                print("\n❌ Cancelled")
                sys.exit(1)

        print("🛑 Stopping services...")
        self.docker.down(volumes=remove_volumes)
        print("✅ Services stopped")

    def restart(self, profile: ServiceProfile = ServiceProfile.CORE) -> None:
        """Restart services.

        Args:
            profile: Service profile to use
        """
        print("🔄 Restarting services...")
        self.stop()
        self.start(profile)

    def status(self) -> None:
        """Show status of all services."""
        print("📊 Service Status:")
        print("─" * 60)
        status = self.docker.ps()
        if status:
            print(status)
        else:
            print("No services running")

    def logs(self, service: Optional[str] = None, follow: bool = False) -> None:
        """Show service logs.

        Args:
            service: Specific service to show logs for
            follow: Follow log output
        """
        print(f"📜 Showing logs{f' for {service}' if service else ''}...")
        self.docker.logs(service=service, follow=follow)

    def show_urls(self, redis_ui: RedisUI = RedisUI.NONE) -> None:
        """Display UI URLs.

        Args:
            redis_ui: Which Redis UI is active
        """
        self.ui_info.display_ui_urls(redis_ui)

    def check_health(self) -> bool:
        """Check health of all services.

        Returns:
            True if all services are healthy
        """
        print("🏥 Checking service health...")

        services = ["postgres", "redis", "minio"]
        all_healthy = True

        for service in services:
            if self.docker.is_running(service):
                print(f"  ✅ {service}: Running")
            else:
                print(f"  ❌ {service}: Not running")
                all_healthy = False

        return all_healthy

    def init_services(self) -> None:
        """Initialize services (run migrations, create buckets, etc.)."""
        print("🎯 Initializing services...")

        # Check if init script exists
        init_script = self.working_dir / "scripts" / "init-services.sh"
        if init_script.exists():
            subprocess.run([str(init_script)], check=True)
            print("✅ Services initialized")
        else:
            print("⚠️  No init script found")

    def exec(self, service: str, command: list[str]) -> None:
        """Execute command in a service container.

        Args:
            service: Service name
            command: Command to execute
        """
        result = self.docker.exec(service, command)
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)

    def _get_profiles(
        self,
        profile: ServiceProfile,
        redis_ui: Optional[RedisUI] = None
    ) -> list[str]:
        """Get Docker Compose profiles for a service profile.

        Args:
            profile: Service profile
            redis_ui: Redis UI override

        Returns:
            List of Docker Compose profile names
        """
        if profile == ServiceProfile.CORE:
            return []  # No profiles needed for core services

        if profile == ServiceProfile.UI:
            if redis_ui == RedisUI.INSIGHT:
                return ["ui-native", "redis-insight"]
            return ["ui", "redis-commander"]

        if profile == ServiceProfile.UI_NATIVE:
            return ["ui-native", "redis-insight"]

        if profile == ServiceProfile.FULL:
            return ["full"]

        if profile == ServiceProfile.REDIS_COMMANDER:
            return ["redis-commander", "ui"]

        if profile == ServiceProfile.REDIS_INSIGHT:
            return ["redis-insight", "ui-native"]

        return []

    def _default_redis_ui(self, profile: ServiceProfile) -> RedisUI:
        """Get default Redis UI for a profile.

        Args:
            profile: Service profile

        Returns:
            Default Redis UI
        """
        if profile == ServiceProfile.UI:
            return RedisUI.COMMANDER
        if profile == ServiceProfile.UI_NATIVE:
            return RedisUI.INSIGHT
        if profile == ServiceProfile.REDIS_COMMANDER:
            return RedisUI.COMMANDER
        if profile == ServiceProfile.REDIS_INSIGHT:
            return RedisUI.INSIGHT
        return RedisUI.NONE