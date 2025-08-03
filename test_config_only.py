"""Test script to validate config module only."""

import sys
from pathlib import Path

# Add the pattern_stack directory to sys.path
pattern_stack_dir = Path(__file__).parent / "pattern_stack"
sys.path.insert(0, str(pattern_stack_dir))

def test_config_isolated():
    """Test config module in isolation."""
    try:
        # Import config directly without going through shared module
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
        
        print("✓ config loader working in isolation")
        return True
    except Exception as e:
        print(f"✗ config test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_config_isolated()