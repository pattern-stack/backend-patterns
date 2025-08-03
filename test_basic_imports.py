"""Test script to validate basic atoms imports work correctly."""

import sys
from pathlib import Path

# Add the pattern_stack directory to sys.path
pattern_stack_dir = Path(__file__).parent / "pattern_stack"
sys.path.insert(0, str(pattern_stack_dir))

def test_atoms_structure():
    """Test that atoms module structure exists."""
    try:
        import atoms
        print("✓ atoms module imported successfully")
        return True
    except ImportError as e:
        print(f"✗ atoms module import failed: {e}")
        return False

def test_validators_basic():
    """Test basic validator functionality."""
    try:
        from atoms.validators.string import ValidationError, validate_required, is_string
        
        # Test basic functionality
        try:
            validate_required("")
        except ValidationError:
            print("✓ validators working - ValidationError raised correctly")
        
        assert is_string("test") == True
        assert is_string(123) == False
        print("✓ validators basic functions working")
        return True
    except Exception as e:
        print(f"✗ validators test failed: {e}")
        return False

def test_shared_config():
    """Test shared config loader without external dependencies."""
    try:
        from atoms.shared.config import ConfigSource, DictConfigSource, ConfigLoader
        
        # Test basic functionality
        source = DictConfigSource({"test": "value"})
        assert source.exists() == True
        config = source.load()
        assert config["test"] == "value"
        
        loader = ConfigLoader()
        loader.add_dict({"key": "value"})
        result = loader.load(validate=False)
        assert result["key"] == "value"
        
        print("✓ shared config loader working")
        return True
    except Exception as e:
        print(f"✗ shared config test failed: {e}")
        return False

def test_shared_decorators():
    """Test shared decorators without external dependencies."""
    try:
        from atoms.shared.decorators import CacheStore, cached
        
        # Test cache store
        cache = CacheStore()
        cache.set("key", "value")
        assert cache.get("key") == "value"
        
        # Test decorator
        @cached(ttl=1)
        def test_func(x):
            return x * 2
        
        result = test_func(5)
        assert result == 10
        
        print("✓ shared decorators working")
        return True
    except Exception as e:
        print(f"✗ shared decorators test failed: {e}")
        return False

def main():
    """Run all import tests."""
    print("Testing basic atoms functionality...")
    print("=" * 50)
    
    all_passed = True
    
    tests = [
        test_atoms_structure,
        test_validators_basic,
        test_shared_config,
        test_shared_decorators,
    ]
    
    for test in tests:
        passed = test()
        if not passed:
            all_passed = False
        print()
    
    print("=" * 50)
    if all_passed:
        print("All basic functionality tests passed!")
    else:
        print("Some tests failed.")
    
    return all_passed

if __name__ == "__main__":
    main()