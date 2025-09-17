#!/usr/bin/env python3
"""Main CLI entry point for Pattern Stack."""

import argparse
import sys
from typing import Optional


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser.

    Returns:
        Configured argument parser
    """
    parser = argparse.ArgumentParser(
        prog="pattern-stack",
        description="Pattern Stack CLI - Atomic Architecture Framework"
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    # Subcommands
    subparsers = parser.add_subparsers(
        dest="command",
        help="Available commands"
    )

    # Services command
    subparsers.add_parser(
        "services",
        help="Manage development services",
        add_help=False  # Let the services CLI handle its own help
    )

    # Validate command
    subparsers.add_parser(
        "validate",
        help="Validate architecture",
        add_help=False  # Let the validate CLI handle its own help
    )

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Main CLI entry point.

    Args:
        argv: Command line arguments

    Returns:
        Exit code
    """
    # Parse just the command
    parser = create_parser()

    # If no args, show help
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        parser.print_help()
        return 0

    # Parse to get the command
    args, remaining = parser.parse_known_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    # Dispatch to appropriate sub-command
    if args.command == "services":
        from pattern_stack.__cli__.services import main as services_main
        return services_main(remaining)

    elif args.command == "validate":
        # Validate stays in organisms since it validates app architecture
        from pattern_stack.organisms.cli.validate import main as validate_main
        return validate_main()

    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())