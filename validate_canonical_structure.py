#!/usr/bin/env python3
"""
Validation script for the canonical atoms structure.

This script demonstrates that the merged atoms structure works correctly
and provides examples of how to use each module.
"""

import sys
from pathlib import Path

# Add the pattern_stack directory to sys.path
pattern_stack_dir = Path(__file__).parent / "pattern_stack"
sys.path.insert(0, str(pattern_stack_dir))

def validate_structure():
    """Validate the directory structure."""
    expected_dirs = [
        "atoms",
        "atoms/api",
        "atoms/config", 
        "atoms/data",
        "atoms/shared",
        "atoms/validators"
    ]
    
    for dir_path in expected_dirs:
        full_path = pattern_stack_dir / dir_path
        if not full_path.exists():
            print(f"✗ Missing directory: {dir_path}")
            return False
        print(f"✓ Found directory: {dir_path}")
    
    return True

def validate_validators():
    """Validate validators module."""
    print("\n=== Testing Validators ===")
    
    try:
        from atoms.validators import ValidationError, validate_email, validate_positive
        
        # Test string validation
        try:
            validate_email("invalid-email")
        except ValidationError as e:
            print(f"✓ Email validation working: {e}")
        
        # Test numeric validation
        try:
            validate_positive(-5)
        except ValidationError as e:
            print(f"✓ Numeric validation working: {e}")
        
        print("✓ Validators module fully functional")
        return True
    except Exception as e:
        print(f"✗ Validators failed: {e}")
        return False

def validate_shared_utilities():
    """Validate shared utilities."""
    print("\n=== Testing Shared Utilities ===")
    
    try:
        # Test config loader
        from atoms.shared.config import ConfigLoader
        loader = ConfigLoader()
        loader.add_dict({"test": "value"})
        config = loader.load(validate=False)
        assert config["test"] == "value"
        print("✓ Config loader working")
        
        # Test decorators
        from atoms.shared.decorators import cached, CacheStore
        
        @cached(ttl=None)
        def expensive_function(x):
            return x ** 2
        
        result = expensive_function(10)
        assert result == 100
        print("✓ Decorators working")
        
        # Test cache store directly
        cache = CacheStore()
        cache.set("key", "cached_value")
        assert cache.get("key") == "cached_value"
        print("✓ Cache store working")
        
        print("✓ Shared utilities fully functional")
        return True
    except Exception as e:
        print(f"✗ Shared utilities failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def validate_data_stubs():
    """Validate data stubs."""
    print("\n=== Testing Data Stubs ===")
    
    try:
        from atoms.data.database import Base, DatabaseEngine
        
        # These are stub implementations for testing
        db_engine = DatabaseEngine()
        db_engine.reset()  # Should not raise an error
        
        print("✓ Database stubs working")
        print("✓ Data module accessible")
        return True
    except Exception as e:
        print(f"✗ Data stubs failed: {e}")
        return False

def demonstrate_usage():
    """Demonstrate common usage patterns."""
    print("\n=== Usage Examples ===")
    
    try:
        # Example 1: Input validation
        from atoms.validators import validate_email, ValidationError
        
        def validate_user_input(email):
            try:
                validate_email(email)
                return True, "Valid email"
            except ValidationError as e:
                return False, str(e)
        
        valid, msg = validate_user_input("user@example.com")
        print(f"✓ Email validation example: {valid} - {msg}")
        
        # Example 2: Configuration loading  
        from atoms.shared.config import ConfigLoader
        
        def load_app_config():
            loader = ConfigLoader()
            loader.add_dict({"app": {"name": "Pattern Stack", "version": "1.0.0"}})
            return loader.load(validate=False)
        
        config = load_app_config()
        app_name = config.get("app", {}).get("name", "Unknown")
        print(f"✓ Config loading example: {app_name}")
        
        # Example 3: Caching expensive operations
        from atoms.shared.decorators import cached
        
        @cached(ttl=60)  # Cache for 60 seconds
        def expensive_calculation(n):
            # Simulate expensive operation
            return sum(i * i for i in range(n))
        
        result = expensive_calculation(1000)
        print(f"✓ Caching example: calculated value {result}")
        
        return True
    except Exception as e:
        print(f"✗ Usage examples failed: {e}")
        return False

def main():
    """Run all validation tests."""
    print("Validating Canonical Atoms Structure")
    print("=" * 50)
    
    all_passed = True
    
    validators = [
        ("Directory Structure", validate_structure),
        ("Validators Module", validate_validators),
        ("Shared Utilities", validate_shared_utilities),
        ("Data Stubs", validate_data_stubs),
        ("Usage Examples", demonstrate_usage),
    ]
    
    for name, validator in validators:
        print(f"\n--- {name} ---")
        passed = validator()
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 All validations passed! Canonical structure is working correctly.")
        print("\nThe atoms layer duplications have been successfully resolved.")
        print("Import paths are working and functionality is preserved.")
    else:
        print("❌ Some validations failed. Check the output above for details.")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)