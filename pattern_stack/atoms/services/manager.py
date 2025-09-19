"""Service manager for Pattern Stack development services."""

import os
import subprocess
import sys
import time
from pathlib import Path

from pattern_stack.atoms.services.config import RedisUI, ServiceConfig, ServiceProfile
from pattern_stack.atoms.services.docker_compose import DockerComposeWrapper
from pattern_stack.atoms.services.port_manager import PortManager
from pattern_stack.atoms.services.ui_info import UIInfoProvider


class ServiceManager:
    """Manages Pattern Stack development services."""

    def __init__(
        self,
        project_prefix: str | None = None,
        working_dir: Path | None = None,
        env_file: str | None = ".env",
    ):
        """Initialize service manager.

        Args:
            project_prefix: Optional prefix for container names
            working_dir: Working directory for docker-compose
            env_file: Path to environment file
        """
        self.config = ServiceConfig(project_prefix=project_prefix, env_file=env_file)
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
            else:
                # If .env doesn't exist, set env_file to None to avoid docker-compose error
                self.config.env_file = None

        # Check environment for PROJECT_NAME (whether from .env or shell)
        # PROJECT_NAME is the new standard, but support PROJECT_PREFIX for backwards compat
        if "PROJECT_NAME" in os.environ:
            self.config.project_prefix = os.environ["PROJECT_NAME"]
        elif "PROJECT_PREFIX" in os.environ:
            self.config.project_prefix = os.environ["PROJECT_PREFIX"]

        # Apply systematic port numbering based on project
        self._apply_project_ports()

    def _apply_project_ports(self) -> None:
        """Apply systematic port numbering based on project name."""
        # Check if user has explicitly set Pattern Stack service ports
        pattern_stack_ports = [
            "DB_PORT",
            "ADMINER_PORT",
            "REDIS_PORT",
            "REDIS_INSIGHT_PORT",
            "MINIO_PORT",
            "MINIO_CONSOLE_PORT",
        ]
        if any(port in os.environ for port in pattern_stack_ports):
            # User has explicitly set Pattern Stack ports, respect their choices
            print("📌 Using user-defined ports from environment")
            return

        # Get ports for this project
        ports = PortManager.get_ports_for_project(self.config.project_prefix)

        # Apply to environment for docker-compose
        os.environ["DB_PORT"] = str(ports["postgres"])
        os.environ["ADMINER_PORT"] = str(ports["adminer"])
        os.environ["REDIS_PORT"] = str(ports["redis"])
        os.environ["REDIS_INSIGHT_PORT"] = str(ports["redis_insight"])
        os.environ["MINIO_PORT"] = str(ports["minio"])
        os.environ["MINIO_CONSOLE_PORT"] = str(ports["minio_console"])

        # Update config
        self.config.ports.postgres = ports["postgres"]
        self.config.ports.adminer = ports["adminer"]
        self.config.ports.redis = ports["redis"]
        self.config.ports.redis_insight = ports["redis_insight"]
        self.config.ports.minio = ports["minio"]
        self.config.ports.minio_console = ports["minio_console"]

        # Show which project ID we're using
        if self.config.project_prefix:
            project_id = PortManager.hash_project_name(self.config.project_prefix)
            print(
                f"📍 Using port set {project_id} for project '{self.config.project_prefix}'"
            )
            print(
                f"   Ports: PostgreSQL={ports['postgres']}, Redis={ports['redis']}, MinIO={ports['minio']}"
            )
        else:
            print("📍 Using default port set 0 (no PROJECT_NAME set)")
            print(
                f"   Ports: PostgreSQL={ports['postgres']}, Redis={ports['redis']}, MinIO={ports['minio']}"
            )

    def start(
        self,
        profile: ServiceProfile = ServiceProfile.CORE,
        redis_ui: RedisUI | None = None,
        wait: bool = True,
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
            error_output = str(e.stderr if hasattr(e, "stderr") else str(e))

            # Check for port binding errors
            if "bind" in error_output.lower() and "failed" in error_output.lower():
                print("\n⚠️  Port conflict detected!")
                print("Another service is already using one or more required ports.")

                # Try to identify which port from the error
                import re

                port_match = re.search(r":(\d+).*failed", error_output)
                if port_match:
                    port = port_match.group(1)
                    print(f"Conflicting port: {port}")

                    # Check what's using the port
                    try:
                        result = subprocess.run(
                            ["lsof", "-i", f":{port}"],
                            capture_output=True,
                            text=True,
                            timeout=2,
                        )
                        if result.stdout:
                            lines = result.stdout.strip().split("\n")[1:]  # Skip header
                            if lines:
                                print(
                                    f"Port {port} is being used by: {lines[0].split()[0]}"
                                )
                    except Exception:
                        pass

                print("\n🔧 Solutions:")
                print(
                    "1. Set a unique PROJECT_NAME in .env (recommended for multiple projects)"
                )
                print("   Example: PROJECT_NAME=myapp")
                print("\n2. Stop the conflicting service:")
                print("   docker ps  # to see running containers")
                print("   docker stop <container-name>")
                print("\n3. Use different ports in .env:")
                print("   DB_PORT=5433")
                print("   REDIS_PORT=6380")
                print("   MINIO_PORT=9100")
                raise
            if "container name" in error_output and "already in use" in error_output:
                print("\n⚠️  Container name conflict detected!")

                # Extract container name from error
                import re

                name_match = re.search(r'name "([^"]+)".*already in use', error_output)
                if name_match:
                    container_name = name_match.group(1)
                    print(f"Conflicting container: {container_name}")

                    # Check if it's from another project
                    if "pattern-stack" in container_name:
                        other_project = (
                            container_name.split("-pattern-stack")[0]
                            if "-pattern-stack" in container_name
                            else None
                        )
                        if (
                            other_project
                            and other_project != self.config.project_prefix
                        ):
                            print(f"This container belongs to project: {other_project}")

                print("\n🔧 Solutions:")
                print("1. Stop the existing container:")
                print(
                    f"   docker stop {container_name if name_match else '<container-name>'}"
                )
                print("\n2. Or use a different PROJECT_NAME in .env:")
                print("   PROJECT_NAME=myapp2")
                print("\n3. Or stop all Pattern Stack services:")
                print("   pts services down")
                raise
            raise

        if wait:
            print("⏳ Waiting for services to be healthy...")
            if self.docker.wait_for_healthy(timeout=30):
                print("✅ All services are healthy!")
            else:
                print("⚠️  Services may not be fully ready yet")

        # Display UI URLs if UI services are included
        if profile in [ServiceProfile.UI, ServiceProfile.FULL]:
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

    def logs(self, service: str | None = None, follow: bool = False) -> None:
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
        self, profile: ServiceProfile, redis_ui: RedisUI | None = None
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
            return ["ui"]
        if profile == ServiceProfile.FULL:
            return ["full"]
        # This should never happen if all enum values are handled
        raise ValueError(f"Unknown profile: {profile}")

    def _default_redis_ui(self, profile: ServiceProfile) -> RedisUI:
        """Get default Redis UI for a profile.

        Args:
            profile: Service profile

        Returns:
            Default Redis UI
        """
        if profile in [ServiceProfile.UI, ServiceProfile.FULL]:
            return RedisUI.INSIGHT
        return RedisUI.NONE
