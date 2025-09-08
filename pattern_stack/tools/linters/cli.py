"""CLI interface for the atomic architecture linter."""

import argparse
import sys
from pathlib import Path

from pattern_stack.tools.linters.atomic_linter import AtomicArchitectureLinter


def main() -> int:
    """Main entry point for the atomic linter CLI."""
    parser = argparse.ArgumentParser(
        description="Atomic Architecture Linter - Enforce architecture boundaries"
    )

    parser.add_argument("paths", nargs="+", help="Files or directories to lint")

    parser.add_argument(
        "-c",
        "--config",
        help="Path to configuration file (default: .atomic-linter.yaml)",
        default=".atomic-linter.yaml",
    )

    parser.add_argument(
        "-q", "--quiet", action="store_true", help="Only show errors, not warnings"
    )

    parser.add_argument(
        "--no-color", action="store_true", help="Disable colored output"
    )

    parser.add_argument(
        "--fix",
        action="store_true",
        help="Automatically fix issues where possible (not yet implemented)",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )

    args = parser.parse_args()

    # Initialize linter
    try:
        linter = AtomicArchitectureLinter(config_path=args.config)
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 1

    # Collect all violations
    all_violations = []

    for path in args.paths:
        path_obj = Path(path)

        if path_obj.is_file():
            violations = linter.lint_file(str(path_obj))
            all_violations.extend(violations)
        elif path_obj.is_dir():
            violations = linter.lint_directory(str(path_obj))
            all_violations.extend(violations)
        else:
            print(f"Error: {path} is not a valid file or directory", file=sys.stderr)
            return 1

    # Filter warnings if quiet mode
    if args.quiet:
        all_violations = [v for v in all_violations if v["severity"] == "error"]

    # Output results
    if args.json:
        import json

        print(json.dumps(all_violations, indent=2))
    else:
        output = linter.format_violations(all_violations, no_color=args.no_color)
        print(output)

    # Return exit code based on errors
    error_count = sum(1 for v in all_violations if v["severity"] == "error")
    return 1 if error_count > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
