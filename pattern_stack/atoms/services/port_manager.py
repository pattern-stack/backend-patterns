"""Port conflict resolution for Pattern Stack services."""

import socket
from typing import ClassVar


class PortManager:
    """Manages port allocation using Pattern Stack systematic numbering.

    Port Format: 5XYZZ where:
    - 5: Pattern Stack namespace
    - X: Project instance (0-9)
    - Y: Service category
    - ZZ: Component/purpose
    """

    # Base port for Pattern Stack (50000)
    BASE_PORT = 50000

    # Service categories (Y position)
    SERVICE_CATEGORIES: ClassVar[dict[str, int]] = {
        "postgres": 0,  # 0xx
        "adminer": 0,  # 0xx (PostgreSQL ecosystem)
        "redis": 1,  # 1xx
        "redis_insight": 1,  # 1xx (Redis ecosystem)
        "minio": 2,  # 2xx
        "minio_console": 2,  # 2xx (MinIO ecosystem)
    }

    # Component offsets (ZZ position)
    COMPONENT_OFFSETS: ClassVar[dict[str, int]] = {
        "postgres": 0,  # x00
        "adminer": 1,  # x01
        "redis": 0,  # x00
        "redis_insight": 1,  # x01
        "minio": 0,  # x00
        "minio_console": 1,  # x01
    }

    # Default ports for project 0
    DEFAULT_PORTS: ClassVar[dict[str, int]] = {
        "postgres": 50000,
        "adminer": 50001,
        "redis": 50100,
        "redis_insight": 50101,
        "minio": 50200,
        "minio_console": 50201,
    }

    # Port increment for next project
    PROJECT_INCREMENT = 1000
    PORT_INCREMENT = 10  # Port increment for finding available ports
    MAX_RETRIES = 10

    @staticmethod
    def is_port_available(port: int, host: str = "localhost") -> bool:
        """Check if a port is available.

        Args:
            port: Port number to check
            host: Host to check on

        Returns:
            True if port is available, False otherwise
        """
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                result = sock.connect_ex((host, port))
                return result != 0
        except Exception:
            return False

    @classmethod
    def find_available_ports(
        cls, base_ports: dict[str, int] | None = None
    ) -> dict[str, int]:
        """Find available ports for all services.

        Args:
            base_ports: Base ports to start from (defaults to DEFAULT_PORTS)

        Returns:
            Dictionary of service names to available ports

        Raises:
            RuntimeError: If no available ports found after MAX_RETRIES
        """
        if base_ports is None:
            base_ports = cls.DEFAULT_PORTS.copy()

        available_ports = {}

        for service, base_port in base_ports.items():
            port = base_port
            found = False

            for _attempt in range(cls.MAX_RETRIES):
                if cls.is_port_available(port):
                    available_ports[service] = port
                    found = True
                    break
                port += cls.PORT_INCREMENT

            if not found:
                raise RuntimeError(
                    f"Could not find available port for {service} after {cls.MAX_RETRIES} attempts. "
                    f"Tried ports {base_port} to {port - cls.PORT_INCREMENT}"
                )

        return available_ports

    @classmethod
    def hash_project_name(cls, project_name: str) -> int:
        """Hash project name to a project ID (0-9).

        Args:
            project_name: Project name to hash

        Returns:
            Project ID between 0 and 9
        """
        if not project_name:
            return 0

        # Simple hash: sum of character codes modulo 10
        # This gives consistent mapping for the same project name
        hash_value = sum(ord(c) for c in project_name)
        return hash_value % 10

    @classmethod
    def calculate_port(cls, service: str, project_id: int = 0) -> int:
        """Calculate the port for a service based on project ID.

        Args:
            service: Service name (e.g., 'postgres', 'redis')
            project_id: Project ID (0-9)

        Returns:
            Calculated port number

        Raises:
            ValueError: If service is unknown or project_id is invalid
        """
        if project_id < 0 or project_id > 9:
            raise ValueError(f"Project ID must be between 0 and 9, got {project_id}")

        if service not in cls.SERVICE_CATEGORIES:
            raise ValueError(f"Unknown service: {service}")

        # Formula: 50000 + (project * 1000) + (category * 100) + component
        port = cls.BASE_PORT
        port += project_id * cls.PROJECT_INCREMENT
        port += cls.SERVICE_CATEGORIES[service] * 100
        port += cls.COMPONENT_OFFSETS[service]

        return port

    @classmethod
    def get_ports_for_project(cls, project: str | int | None = None) -> dict[str, int]:
        """Get all service ports for a project.

        Args:
            project: Either a project ID (0-9) or project name (will be hashed)

        Returns:
            Dictionary of service names to port numbers
        """
        # Determine project ID
        if project is None:
            project_id = 0
        elif isinstance(project, str):
            project_id = cls.hash_project_name(project)
        elif isinstance(project, int):
            if project < 0 or project > 9:
                raise ValueError(f"Project ID must be between 0 and 9, got {project}")
            project_id = project
        else:
            raise ValueError(
                f"Project must be string, int, or None, got {type(project)}"
            )

        # Calculate all ports
        ports = {}
        for service in cls.DEFAULT_PORTS:
            ports[service] = cls.calculate_port(service, project_id)

        return ports

    @classmethod
    def check_and_suggest_ports(
        cls, current_ports: dict[str, int]
    ) -> tuple[bool, dict[str, int]]:
        """Check if current ports are available and suggest alternatives if not.

        Args:
            current_ports: Currently configured ports

        Returns:
            Tuple of (all_available, suggested_ports)
        """
        all_available = True
        conflicts = []

        for service, port in current_ports.items():
            if not cls.is_port_available(port):
                all_available = False
                conflicts.append(f"{service}:{port}")

        if all_available:
            return True, current_ports

        print(f"\n⚠️  Port conflicts detected: {', '.join(conflicts)}")
        print("🔄 Finding available ports...")

        # Try to find available ports
        suggested_ports = cls.find_available_ports(current_ports)

        return False, suggested_ports
