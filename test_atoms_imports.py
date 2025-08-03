"""Test script to validate all atoms imports work correctly."""

import sys
from pathlib import Path

# Add the pattern_stack directory to sys.path
pattern_stack_dir = Path(__file__).parent / "pattern_stack"
sys.path.insert(0, str(pattern_stack_dir))


def test_data_imports():
    """Test that data atoms can be imported."""
    try:
        from atoms.data.database import Base, DatabaseEngine, _db_engine
        from atoms.data.session import get_db

        print("✓ Data atoms imports successful")
        return True
    except ImportError as e:
        print(f"✗ Data atoms import failed: {e}")
        return False


def test_shared_imports():
    """Test that shared atoms can be imported."""
    try:
        from atoms.shared import (
            ConfigLoader,
            Event,
            EventBus,
            cached,
            configure_logging,
            get_logger,
            retry,
            timed,
            validate,
        )

        print("✓ Shared atoms imports successful")
        return True
    except ImportError as e:
        print(f"✗ Shared atoms import failed: {e}")
        return False


def test_validators_imports():
    """Test that validator atoms can be imported."""
    try:
        from atoms.validators import (
            ValidationError,
            is_numeric,
            validate_email,
            validate_positive,
            validate_range,
            validate_required,
        )

        print("✓ Validator atoms imports successful")
        return True
    except ImportError as e:
        print(f"✗ Validator atoms import failed: {e}")
        return False


def test_config_imports():
    """Test that config atoms can be imported."""
    try:
        from atoms.config import Settings, settings

        print("✓ Config atoms imports successful")
        return True
    except ImportError as e:
        print(f"✗ Config atoms import failed: {e}")
        return False


def test_api_imports():
    """Test that API atoms can be imported."""
    try:
        # These modules don't exist yet, so we expect import failures
        # This is expected behavior since they were referenced but not implemented
        from atoms.api import (
            APIException,
            APIVersion,
            BadRequestException,
            ErrorResponse,
            PaginatedResponse,
        )

        print("✓ API atoms imports successful")
        return True
    except ImportError as e:
        print(f"✗ API atoms import failed (expected): {e}")
        return False


def main():
    """Run all import tests."""
    print("Testing atoms imports in canonical structure...")
    print("=" * 50)

    all_passed = True

    tests = [
        test_data_imports,
        test_shared_imports,
        test_validators_imports,
        test_config_imports,
        test_api_imports,
    ]

    for test in tests:
        passed = test()
        if not passed:
            all_passed = False
        print()

    print("=" * 50)
    if all_passed:
        print("All critical imports passed! (API imports expected to fail)")
    else:
        print("Some imports failed.")

    return all_passed


if __name__ == "__main__":
    main()
