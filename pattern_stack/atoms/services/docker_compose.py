"""Docker Compose wrapper for service management."""

import os
import subprocess
import time
from pathlib import Path
from typing import Optional

from pattern_stack.atoms.services.config import ServiceConfig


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
        if self.config.project_prefix:
            env["PROJECT_PREFIX"] = self.config.project_prefix

        # Check if docker-compose.yml exists in working directory
        compose_file = self.working_dir / self.config.compose_file
        if not compose_file.exists():
            # Use the Pattern Stack docker-compose.yml
            pattern_stack_root = Path(__file__).parent.parent.parent.parent
            compose_file = pattern_stack_root / "docker-compose.yml"
            if compose_file.exists():
                # Override the command to use Pattern Stack's docker-compose
                cmd = ["docker-compose", "-f", str(compose_file)]
                if self.config.env_file and Path(self.config.env_file).exists():
                    cmd.extend(["--env-file", self.config.env_file])
                if profiles:
                    for profile in profiles:
                        cmd.extend(["--profile", profile])
                cmd.extend(args)

        return subprocess.run(
            cmd,
            cwd=self.working_dir if compose_file == self.working_dir / self.config.compose_file else compose_file.parent,
            check=check,
            capture_output=capture_output,
            text=True,
            env=env
        )

    def up(self, profiles: list[str] = None, detach: bool = True) -> None:
        """Start services.

        Args:
            profiles: Profiles to use
            detach: Run in detached mode
        """
        args = ["up"]
        if detach:
            args.append("-d")

        self._run_command(args, profiles=profiles)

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