#!/usr/bin/env python3
"""CLI for Pattern Stack service management."""

import argparse
import shutil
import sys
from pathlib import Path
from typing import Optional

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from pattern_stack.atoms.services import ServiceManager
from pattern_stack.atoms.services.config import RedisUI, ServiceProfile


def init_project(target_dir: Path, force: bool = False) -> None:
    """Initialize a project with Pattern Stack service files.

    Args:
        target_dir: Directory to initialize
        force: Overwrite existing files
    """
    target_dir = target_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    print(f"🚀 Initializing Pattern Stack services in {target_dir}")

    # Create docker-compose.override.yml template
    override_file = target_dir / "docker-compose.override.yml"
    if not override_file.exists() or force:
        override_content = """# Docker Compose Override for Pattern Stack
# This file extends the base Pattern Stack services
# Add your customizations here

version: '3.8'

services:
  # Example: Change PostgreSQL port
  # postgres:
  #   ports:
  #     - "5433:5432"

  # Example: Add your own service
  # my-app:
  #   build: .
  #   depends_on:
  #     - postgres
  #     - redis
  #   environment:
  #     DATABASE_URL: postgresql://pattern_stack:password@postgres:5432/pattern_stack
  #     REDIS_URL: redis://redis:6379/0
"""
        override_file.write_text(override_content)
        print(f"✅ Created {override_file.name}")
    else:
        print(f"⚠️  {override_file.name} already exists (use --force to overwrite)")

    # Create .env.example
    env_example = target_dir / ".env.example"
    if not env_example.exists() or force:
        env_content = """# Pattern Stack Services Configuration
PROJECT_NAME=myapp  # Your project name (creates myapp-pattern-stack-postgres, etc.)
# COMPOSE_PROJECT_NAME is auto-set to PROJECT_NAME-pattern-stack if not specified

# Database Configuration
DB_USER=pattern_stack
DB_PASSWORD=password
DB_NAME=pattern_stack

# Service Ports
REDIS_COMMANDER_PORT=8081
REDIS_INSIGHT_PORT=8001

# MinIO Configuration
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
"""
        env_example.write_text(env_content)
        print(f"✅ Created {env_example.name}")

    # Create .gitignore if needed
    gitignore = target_dir / ".gitignore"
    if not gitignore.exists():
        gitignore_content = """.env
*.pyc
__pycache__/
.pytest_cache/
.coverage
"""
        gitignore.write_text(gitignore_content)
        print(f"✅ Created {gitignore.name}")

    print("\n📦 Pattern Stack services initialized!")
    print("\n🎯 Next steps:")
    print(f"  1. cd {target_dir}")
    print("  2. cp .env.example .env")
    print("  3. pattern-stack services up")
    print("\n💡 Tips:")
    print("  - Edit docker-compose.override.yml to add your services")
    print("  - The base services are provided by Pattern Stack")
    print("  - Your override file extends/modifies the base services")


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser for service CLI.

    Returns:
        Configured argument parser
    """
    parser = argparse.ArgumentParser(
        prog="pattern-stack-services",
        description="Manage Pattern Stack development services"
    )

    # Global options
    parser.add_argument(
        "--project-prefix",
        help="Project prefix for container names"
    )
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Environment file path (default: .env)"
    )
    parser.add_argument(
        "--working-dir",
        type=Path,
        help="Working directory (default: current directory)"
    )

    # Subcommands
    subparsers = parser.add_subparsers(
        dest="command",
        help="Service management commands"
    )

    # Up command
    up_parser = subparsers.add_parser("up", help="Start services")
    up_parser.add_argument(
        "--profile",
        type=str,
        choices=[p.value for p in ServiceProfile],
        default=ServiceProfile.CORE.value,
        help="Service profile to use"
    )
    up_parser.add_argument(
        "--redis-ui",
        type=str,
        choices=[r.value for r in RedisUI],
        help="Redis UI to use (overrides profile)"
    )
    up_parser.add_argument(
        "--no-wait",
        action="store_true",
        help="Don't wait for services to be healthy"
    )
    up_parser.add_argument(
        "--with-ui",
        action="store_true",
        help="Include UI services (shorthand for --profile=ui)"
    )

    # Down command
    down_parser = subparsers.add_parser("down", help="Stop services")
    down_parser.add_argument(
        "--volumes",
        action="store_true",
        help="Also remove data volumes"
    )

    # Restart command
    restart_parser = subparsers.add_parser("restart", help="Restart services")
    restart_parser.add_argument(
        "--profile",
        type=str,
        choices=[p.value for p in ServiceProfile],
        default=ServiceProfile.CORE.value,
        help="Service profile to use"
    )

    # Status command
    subparsers.add_parser("status", help="Show service status")

    # Logs command
    logs_parser = subparsers.add_parser("logs", help="Show service logs")
    logs_parser.add_argument(
        "service",
        nargs="?",
        help="Specific service to show logs for"
    )
    logs_parser.add_argument(
        "-f", "--follow",
        action="store_true",
        help="Follow log output"
    )

    # URLs command
    urls_parser = subparsers.add_parser("urls", help="Show UI URLs")
    urls_parser.add_argument(
        "--redis-ui",
        type=str,
        choices=[r.value for r in RedisUI],
        default=RedisUI.NONE.value,
        help="Which Redis UI is active"
    )

    # Check command
    subparsers.add_parser("check", help="Check service health")

    # Init command
    init_parser = subparsers.add_parser(
        "init",
        help="Initialize project with Pattern Stack services"
    )
    init_parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to initialize (default: current directory)"
    )
    init_parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing files"
    )

    # Exec command
    exec_parser = subparsers.add_parser(
        "exec",
        help="Execute command in service container"
    )
    exec_parser.add_argument("service", help="Service name")
    exec_parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="Command to execute"
    )

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Main CLI entry point.

    Args:
        argv: Command line arguments

    Returns:
        Exit code
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    # Create service manager
    manager = ServiceManager(
        project_prefix=args.project_prefix,
        working_dir=args.working_dir,
        env_file=args.env_file
    )

    try:
        # Handle commands
        if args.command == "up":
            profile = ServiceProfile(args.profile)
            if args.with_ui:
                profile = ServiceProfile.UI

            redis_ui = RedisUI(args.redis_ui) if args.redis_ui else None
            manager.start(
                profile=profile,
                redis_ui=redis_ui,
                wait=not args.no_wait
            )

        elif args.command == "down":
            manager.stop(remove_volumes=args.volumes)

        elif args.command == "restart":
            profile = ServiceProfile(args.profile)
            manager.restart(profile=profile)

        elif args.command == "status":
            manager.status()

        elif args.command == "logs":
            manager.logs(service=args.service, follow=args.follow)

        elif args.command == "urls":
            redis_ui = RedisUI(args.redis_ui)
            manager.show_urls(redis_ui=redis_ui)

        elif args.command == "check":
            if not manager.check_health():
                return 1

        elif args.command == "init":
            # Init doesn't need a service manager, just create files
            init_project(Path(args.path), force=args.force)

        elif args.command == "exec":
            if not args.command:
                print("Error: No command specified", file=sys.stderr)
                return 1
            manager.exec(args.service, args.command)

        return 0

    except KeyboardInterrupt:
        print("\n❌ Interrupted")
        return 130
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())