"""Test script to validate direct atoms imports work correctly."""

import sys
from pathlib import Path

# Add the pattern_stack directory to sys.path
pattern_stack_dir = Path(__file__).parent / "pattern_stack"
sys.path.insert(0, str(pattern_stack_dir))

def test_validators_direct():
    """Test direct validator imports."""
    try:
        from atoms.validators.string import ValidationError, validate_required, is_string
        from atoms.validators.numeric import validate_positive, is_numeric
        
        # Test basic functionality
        try:
            validate_required("")
        except ValidationError:
            print("✓ string validators working - ValidationError raised correctly")
        
        assert is_string("test") == True
        assert is_string(123) == False
        
        assert is_numeric(123) == True
        assert is_numeric("123") == False
        
        try:
            validate_positive(-1)
        except ValidationError:
            print("✓ numeric validators working - ValidationError raised correctly")
        
        print("✓ all validator functions working")
        return True
    except Exception as e:
        print(f"✗ validators test failed: {e}")
        return False

def test_config_direct():
    """Test direct config imports."""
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
        
        print("✓ config loader working")
        return True
    except Exception as e:
        print(f"✗ config test failed: {e}")
        return False

def test_decorators_direct():
    """Test direct decorator imports."""
    try:
        from atoms.shared.decorators import CacheStore, cached, retry, timed
        
        # Test cache store
        cache = CacheStore()
        cache.set("key", "value")
        assert cache.get("key") == "value"
        assert cache.size() == 1
        
        # Test decorator
        @cached(ttl=None)
        def test_func(x):
            return x * 2
        
        result = test_func(5)
        assert result == 10
        
        print("✓ decorators working")
        return True
    except Exception as e:
        print(f"✗ decorators test failed: {e}")
        return False

def test_settings_direct():
    """Test direct settings imports."""
    try:
        from atoms.config.settings import Settings
        
        # Test basic functionality - this should work without external deps
        settings = Settings()
        assert hasattr(settings, 'APP_NAME')
        assert hasattr(settings, 'ENVIRONMENT')
        assert settings.is_development() or settings.is_production() or settings.is_testing()
        
        print("✓ settings working")
        return True
    except Exception as e:
        print(f"✗ settings test failed: {e}")
        return False

def main():
    """Run all direct import tests."""
    print("Testing direct atoms imports...")
    print("=" * 50)
    
    all_passed = True
    
    tests = [
        test_validators_direct,
        test_config_direct,
        test_decorators_direct,
        test_settings_direct,
    ]
    
    for test in tests:
        passed = test()
        if not passed:
            all_passed = False
        print()
    
    print("=" * 50)
    if all_passed:
        print("All direct import tests passed!")
    else:
        print("Some tests failed.")
    
    return all_passed

if __name__ == "__main__":
    main()