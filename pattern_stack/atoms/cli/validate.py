"""Architecture validation CLI for Pattern Stack.

This module provides command-line tools for validating that code follows
Atomic Architecture principles.
"""

import sys
from pathlib import Path

from pattern_stack.core.validator import ArchitectureValidator


def main() -> None:
    """Main entry point for validation CLI."""
    # Parse arguments
    verbose = "--verbose" in sys.argv

    # Get project root (parent of pattern_stack/)
    project_root = Path(__file__).parent.parent.parent.parent

    # Run validation
    validator = ArchitectureValidator()
    result = validator.validate_project(
        project_root,
        include_warnings=True,
        check_naming=True,
    )

    # Print results
    if verbose or result.errors or result.warnings:
        print("\n" + "=" * 80)
        print("Architecture Validation Results")
        print("=" * 80)

        if result.is_valid:
            print("✅ All checks passed!")
        else:
            print("❌ Validation failed!\n")

        if result.errors:
            print(f"\nErrors ({len(result.errors)}):")
            for error in result.errors:
                print(f"  • {error}")

        if result.warnings:
            print(f"\nWarnings ({len(result.warnings)}):")
            for warning in result.warnings:
                print(f"  ⚠️  {warning}")

        if verbose:
            print(f"\nValidation time: {result.validation_time:.2f}s")

        print("=" * 80 + "\n")
    else:
        print("✅ Architecture validation passed")

    # Exit with appropriate code
    sys.exit(0 if result.is_valid else 1)


if __name__ == "__main__":
    main()
