"""Port conflict resolution for Pattern Stack services."""

import socket
from typing import Dict, Optional


class PortManager:
    """Manages port allocation with automatic conflict resolution."""

    # Default ports for services
    DEFAULT_PORTS = {
        'postgres': 5432,
        'redis': 6379,
        'minio': 9000,
        'minio_console': 9001,
        'adminer': 8080,
        'redis_insight': 8001,
    }

    # Port increment step when conflicts occur
    PORT_INCREMENT = 100
    MAX_RETRIES = 10

    @staticmethod
    def is_port_available(port: int, host: str = 'localhost') -> bool:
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
    def find_available_ports(cls, base_ports: Optional[Dict[str, int]] = None) -> Dict[str, int]:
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

            for attempt in range(cls.MAX_RETRIES):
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
    def get_port_offset(cls, project_name: Optional[str] = None) -> int:
        """Get a port offset based on project name.

        Simple hash-based offset to reduce conflicts between projects.

        Args:
            project_name: Optional project name to generate offset from

        Returns:
            Port offset (0-900 in increments of 100)
        """
        if not project_name:
            return 0

        # Simple hash to get a number 0-9
        hash_value = sum(ord(c) for c in project_name) % 10
        return hash_value * cls.PORT_INCREMENT

    @classmethod
    def check_and_suggest_ports(cls, current_ports: Dict[str, int]) -> tuple[bool, Dict[str, int]]:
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