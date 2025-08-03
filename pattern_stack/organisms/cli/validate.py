#!/usr/bin/env python3
"""Architecture validation CLI for Pattern Stack.

This module provides command-line interface for validating that code follows
the Atomic Architecture patterns and layer boundaries.
"""

import argparse
import sys
from pathlib import Path
from typing import NoReturn

# Add the project root to the Python path to import from tests
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from pattern_stack.testing.architecture import AtomicArchitectureValidator  # noqa: E402


def validate_architecture(root_path: Path) -> tuple[list[str], int]:
    """Validate architecture for all Python files in the given directory.

    Args:
        root_path: Root directory to scan for Python files

    Returns:
        Tuple of (violations list, violation count)
    """
    violations: list[str] = []
    file_count = 0

    # Find all Python files in pattern_stack directory
    app_path = root_path / "pattern_stack"
    if not app_path.exists():
        print(f"Error: pattern_stack directory not found at {app_path}")
        return violations, 0

    for py_file in app_path.rglob("*.py"):
        # Skip __pycache__ and migration files
        if "__pycache__" in str(py_file) or "migrations" in str(py_file):
            continue

        file_count += 1
        file_violations = AtomicArchitectureValidator.validate_imports(str(py_file))

        if file_violations:
            violations.append(f"\n{py_file}:")
            violations.extend(f"  - {v}" for v in file_violations)

    return violations, file_count


def main() -> NoReturn:
    """Main entry point for the architecture validation CLI."""
    parser = argparse.ArgumentParser(
        description="Validate Pattern Stack architecture boundaries",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Architecture Rules:
  - Atoms can only import from atoms
  - Features can import from atoms and other features
  - Molecules can import from atoms, features, and other molecules
  - Organisms can import from any layer
  - No circular dependencies between layers
  - Each layer must maintain its specific responsibility
        """,
    )

    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Root directory of the project (default: current directory)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Show verbose output including files checked",
    )

    args = parser.parse_args()

    # Validate the architecture
    print("Validating Atomic Architecture boundaries...")
    violations, file_count = validate_architecture(args.root)

    if args.verbose:
        print(f"Checked {file_count} Python files")

    if violations:
        print("\n" + "=" * 60)
        print("ARCHITECTURE VIOLATIONS FOUND:")
        print("=" * 60)
        for violation in violations:
            print(violation)
        print("\n" + "=" * 60)
        print(
            f"Total violations: {len([v for v in violations if v.startswith('  -')])}"
        )
        print("=" * 60)
        sys.exit(1)
    else:
        print(f"✓ All {file_count} files follow Atomic Architecture rules")
        sys.exit(0)


if __name__ == "__main__":
    main()
