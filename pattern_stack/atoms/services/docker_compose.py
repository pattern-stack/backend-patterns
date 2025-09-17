"""Docker Compose wrapper for service management."""

import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from pattern_stack.atoms.services.config import ServiceConfig

if sys.version_info >= (3, 9):
    from importlib import resources
else:
    import pkg_resources


class DockerComposeWrapper:
    """Wrapper for docker-compose operations."""

    def __init__(self, config: ServiceConfig, working_dir: Optional[Path] = None):
        """Initialize wrapper with configuration.

        Args:
            config: Service configuration
            working_dir: Working directory for docker-compose commands
        """
        self.config = config
        self.working_dir = working_dir or Path.cwd()

    def _run_command(
        self,
        args: list[str],
        profiles: list[str] = None,
        check: bool = True,
        capture_output: bool = False
    ) -> subprocess.CompletedProcess:
        """Run a docker-compose command.

        Args:
            args: Command arguments
            profiles: Docker Compose profiles to use
            check: Whether to check return code
            capture_output: Whether to capture output

        Returns:
            Completed process result
        """
        cmd = self.config.get_compose_command(profiles)
        cmd.extend(args)

        env = os.environ.copy()
        # Pass project name for container naming
        if self.config.project_prefix:
            env["PROJECT_NAME"] = self.config.project_prefix
            # Keep PROJECT_PREFIX for backwards compatibility
            env["PROJECT_PREFIX"] = self.config.project_prefix

        # Set COMPOSE_PROJECT_NAME to avoid "docker_" prefix
        # Match the container naming pattern: PROJECT_NAME-pattern-stack
        if "COMPOSE_PROJECT_NAME" not in env:
            if self.config.project_prefix:
                env["COMPOSE_PROJECT_NAME"] = f"{self.config.project_prefix}-pattern-stack"
            else:
                env["COMPOSE_PROJECT_NAME"] = "pattern-stack"

        # Build compose command with file discovery
        compose_files = self._find_compose_files()
        if not compose_files:
            raise FileNotFoundError("No docker-compose.yml found")

        # Rebuild command with all compose files
        cmd = ["docker-compose"]
        for compose_file in compose_files:
            cmd.extend(["-f", str(compose_file)])

        if self.config.env_file and Path(self.config.env_file).exists():
            cmd.extend(["--env-file", self.config.env_file])
        if profiles:
            for profile in profiles:
                cmd.extend(["--profile", profile])
        cmd.extend(args)

        # Use the directory of the first compose file as working directory
        working_dir = compose_files[0].parent

        result = subprocess.run(
            cmd,
            cwd=working_dir,
            check=False,  # Don't raise immediately
            capture_output=True,  # Always capture for error handling
            text=True,
            env=env
        )

        # If not capturing output, print it
        if not capture_output:
            if result.stdout:
                print(result.stdout, end='')
            if result.stderr:
                print(result.stderr, end='', file=sys.stderr)

        # Check for errors and enhance the exception
        if check and result.returncode != 0:
            error = subprocess.CalledProcessError(
                result.returncode, result.args, result.stdout, result.stderr
            )
            # Store stderr as an attribute for error handling
            error.stderr = result.stderr
            raise error

        return result

    def up(self, profiles: list[str] = None, detach: bool = True) -> None:
        """Start services.

        Args:
            profiles: Profiles to use
            detach: Run in detached mode
        """
        args = ["up"]
        if detach:
            args.append("-d")

        try:
            self._run_command(args, profiles=profiles)
        except subprocess.CalledProcessError as e:
            # Capture and enhance error message for common issues
            if e.stderr and "already in use" in e.stderr:
                error_msg = (
                    "Container name conflict detected. "
                    "Try 'pts services down' first or set a different PROJECT_NAME."
                )
                raise subprocess.CalledProcessError(
                    e.returncode, e.cmd, e.output, stderr=error_msg
                ) from e
            raise

    def down(self, volumes: bool = False) -> None:
        """Stop services.

        Args:
            volumes: Also remove volumes
        """
        args = ["down"]
        if volumes:
            args.append("-v")

        self._run_command(args)

    def ps(self, profiles: list[str] = None) -> str:
        """Get service status.

        Args:
            profiles: Profiles to check

        Returns:
            Status output
        """
        result = self._run_command(
            ["ps"],
            profiles=profiles,
            capture_output=True,
            check=False
        )
        return result.stdout if result.returncode == 0 else ""

    def logs(self, service: Optional[str] = None, follow: bool = False) -> None:
        """Show service logs.

        Args:
            service: Specific service to show logs for
            follow: Follow log output
        """
        args = ["logs"]
        if follow:
            args.append("-f")
        if service:
            args.append(service)

        self._run_command(args, check=False)

    def exec(self, service: str, command: list[str]) -> subprocess.CompletedProcess:
        """Execute command in service container.

        Args:
            service: Service name
            command: Command to execute

        Returns:
            Completed process result
        """
        args = ["exec", service] + command
        return self._run_command(args, capture_output=True)

    def wait_for_healthy(self, timeout: int = 30) -> bool:
        """Wait for services to be healthy.

        Args:
            timeout: Maximum time to wait in seconds

        Returns:
            True if all services are healthy
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                result = self._run_command(
                    ["ps", "--format", "json"],
                    capture_output=True,
                    check=False
                )

                # Check if all containers are running
                # This is a simplified check - could be enhanced
                if result.returncode == 0 and result.stdout:
                    # Add more sophisticated health checking here
                    time.sleep(2)  # Give services time to fully initialize
                    return True
            except Exception:
                pass

            time.sleep(1)

        return False

    def is_running(self, service: Optional[str] = None) -> bool:
        """Check if services are running.

        Args:
            service: Specific service to check

        Returns:
            True if service(s) are running
        """
        args = ["ps", "-q"]
        if service:
            args.append(service)

        result = self._run_command(args, capture_output=True, check=False)
        return bool(result.stdout.strip())

    def _find_compose_files(self) -> list[Path]:
        """Find all docker-compose files to use.

        Returns:
            List of compose files in order of precedence
        """
        compose_files = []

        # 1. Check for local docker-compose.yml
        local_compose = self.working_dir / "docker-compose.yml"
        if local_compose.exists():
            compose_files.append(local_compose)
        else:
            # 2. Use packaged docker-compose.yml
            packaged = self._get_packaged_compose()
            if packaged:
                compose_files.append(packaged)

        # 3. Add override if exists (only if we have a base file)
        if compose_files:
            override_file = self.working_dir / "docker-compose.override.yml"
            if override_file.exists():
                compose_files.append(override_file)

        return compose_files

    def _get_packaged_compose(self) -> Optional[Path]:
        """Get the packaged docker-compose.yml file.

        Returns:
            Path to packaged docker-compose.yml or None
        """
        # Try package data first
        try:
            if sys.version_info >= (3, 9):
                files = resources.files("pattern_stack")
                compose_file = files / "__docker__" / "docker-compose.yml"
                if compose_file.is_file():
                    return Path(str(compose_file))
            else:
                # For older Python
                resource_path = pkg_resources.resource_filename(
                    "pattern_stack", "__docker__/docker-compose.yml"
                )
                if Path(resource_path).exists():
                    return Path(resource_path)
        except Exception:
            pass

        # Fallback for development
        dev_root = Path(__file__).parent.parent.parent.parent
        dev_compose = dev_root / "docker-compose.yml"
        if dev_compose.exists():
            return dev_compose

        # Try package __docker__ directory
        package_compose = dev_root / "pattern_stack" / "__docker__" / "docker-compose.yml"
        if package_compose.exists():
            return package_compose

        return None