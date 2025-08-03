"""Example usage of the configuration loader."""

import json
import os
import tempfile
from pathlib import Path
from typing import Optional

from pattern_stack.atoms.shared.config import ConfigLoader, load_config

# Example configuration schema (if pydantic is available)
try:
    from pydantic import BaseModel, validator
    
    class DatabaseConfig(BaseModel):
        host: str = "localhost"
        port: int = 5432
        username: str
        password: str
        database: str
        
        @validator('port')
        def validate_port(cls, v):
            if not 1 <= v <= 65535:
                raise ValueError('Port must be between 1 and 65535')
            return v
    
    class ApplicationConfig(BaseModel):
        name: str
        version: str = "1.0.0"
        debug: bool = False
        database: DatabaseConfig
        secret_key: Optional[str] = None
        
    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False
    ApplicationConfig = None
    print("📝 Note: Pydantic not available - schema validation will be skipped")


def create_sample_files():
    """Create sample configuration files for demonstration."""
    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp())
    
    # Base configuration (JSON)
    base_config = {
        "name": "MyApplication",
        "version": "1.0.0",
        "database": {
            "host": "localhost",
            "port": 5432,
            "username": "app_user",
            "database": "myapp"
        }
    }
    
    base_file = temp_dir / "base.json"
    with base_file.open('w') as f:
        json.dump(base_config, f, indent=2)
    
    # Environment-specific configuration (JSON)
    prod_config = {
        "debug": False,
        "database": {
            "host": "prod-db.example.com",
            "port": 5432
        }
    }
    
    prod_file = temp_dir / "production.json"
    with prod_file.open('w') as f:
        json.dump(prod_config, f, indent=2)
    
    return temp_dir, base_file, prod_file


def demonstrate_basic_loading():
    """Demonstrate basic configuration loading."""
    print("1️⃣  Basic Configuration Loading")
    print("-" * 40)
    
    # Create sample files
    temp_dir, base_file, prod_file = create_sample_files()
    
    try:
        # Create loader and add sources
        loader = ConfigLoader()
        loader.add_file(base_file)  # Base configuration
        loader.add_file(prod_file)  # Environment overrides
        
        # Load configuration
        config = loader.load(validate=False)
        
        print(f"📁 Loaded from: {base_file.name} + {prod_file.name}")
        print(f"🏷️  App name: {config['name']}")
        print(f"🏷️  Version: {config['version']}")
        print(f"🏷️  Debug: {config['debug']}")
        print(f"🏷️  DB host: {config['database']['host']}")
        print(f"🏷️  DB port: {config['database']['port']}")
        print()
        
        # Demonstrate nested key access
        print("🔍 Nested key access:")
        print(f"   database.host = {loader.get('database.host')}")
        print(f"   database.port = {loader.get('database.port')}")
        print(f"   nonexistent.key = {loader.get('nonexistent.key', 'DEFAULT')}")
        print()
        
    finally:
        # Clean up temporary files
        import shutil
        shutil.rmtree(temp_dir)


def demonstrate_env_vars():
    """Demonstrate environment variable configuration."""
    print("2️⃣  Environment Variables")
    print("-" * 40)
    
    # Set environment variables
    env_vars = {
        "MYAPP_DATABASE_PASSWORD": "secret123",
        "MYAPP_SECRET_KEY": "super-secret-key",
        "MYAPP_DEBUG": "true",
        "MYAPP_FEATURES": "feature1,feature2,feature3"
    }
    
    # Temporarily set environment variables
    original_env = {}
    for key, value in env_vars.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value
    
    try:
        loader = ConfigLoader()
        loader.add_env(prefix="MYAPP")
        
        config = loader.load(validate=False)
        
        print("🌍 Environment variables loaded:")
        print(f"   database.password = {config.get('database', {}).get('password', 'NOT_SET')}")
        print(f"   secret_key = {config.get('secret_key', 'NOT_SET')}")
        print(f"   debug = {config.get('debug', 'NOT_SET')} (type: {type(config.get('debug'))})")
        print(f"   features = {config.get('features', 'NOT_SET')} (type: {type(config.get('features'))})")
        print()
        
    finally:
        # Restore original environment
        for key, original_value in original_env.items():
            if original_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original_value


def demonstrate_multiple_sources():
    """Demonstrate loading from multiple sources with precedence."""
    print("3️⃣  Multiple Sources with Precedence")
    print("-" * 40)
    
    temp_dir, base_file, prod_file = create_sample_files()
    
    # Set environment variables for override
    os.environ["MYAPP_DATABASE_PASSWORD"] = "env-password"
    os.environ["MYAPP_DEBUG"] = "true"
    
    try:
        loader = ConfigLoader()
        
        # Add sources in order of precedence (later sources override earlier ones)
        loader.add_file(base_file)  # Base configuration
        loader.add_file(prod_file)  # Environment-specific
        loader.add_env(prefix="MYAPP")  # Environment variables (highest precedence)
        loader.add_dict({"database": {"port": 3306}})  # Runtime override
        
        config = loader.load(validate=False)
        
        print("📚 Source precedence (lowest to highest):")
        print("   1. base.json")
        print("   2. production.json")
        print("   3. Environment variables (MYAPP_*)")
        print("   4. Runtime dictionary")
        print()
        
        print("🔀 Final configuration:")
        print(f"   name: {config['name']} (from base.json)")
        print(f"   debug: {config['debug']} (from env vars)")
        print(f"   database.host: {config['database']['host']} (from production.json)")
        print(f"   database.port: {config['database']['port']} (from runtime dict)")
        print(f"   database.password: {config['database'].get('password', 'NOT_SET')} (from env vars)")
        print()
        
    finally:
        # Clean up
        import shutil
        shutil.rmtree(temp_dir)
        os.environ.pop("MYAPP_DATABASE_PASSWORD", None)
        os.environ.pop("MYAPP_DEBUG", None)


def demonstrate_validation():
    """Demonstrate configuration validation."""
    print("4️⃣  Configuration Validation")
    print("-" * 40)
    
    if not HAS_PYDANTIC:
        print("⚠️  Pydantic not available - skipping validation example")
        print()
        return
    
    # Valid configuration
    print("✅ Valid configuration:")
    try:
        config = load_config(
            sources=[{
                "name": "TestApp",
                "database": {
                    "host": "localhost",
                    "port": 5432,
                    "username": "test_user", 
                    "password": "test_pass",
                    "database": "testdb"
                }
            }],
            schema=ApplicationConfig
        )
        print(f"   App: {config['name']}")
        print(f"   DB: {config['database']['username']}@{config['database']['host']}:{config['database']['port']}")
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print()
    
    # Invalid configuration
    print("❌ Invalid configuration (invalid port):")
    try:
        config = load_config(
            sources=[{
                "name": "TestApp",
                "database": {
                    "host": "localhost",
                    "port": 70000,  # Invalid port
                    "username": "test_user",
                    "password": "test_pass", 
                    "database": "testdb"
                }
            }],
            schema=ApplicationConfig
        )
        print("   Unexpectedly passed validation!")
        
    except Exception as e:
        print(f"   ✅ Correctly caught validation error: {e}")
    
    print()


def demonstrate_convenience_function():
    """Demonstrate the convenience load_config function."""
    print("5️⃣  Convenience Function")
    print("-" * 40)
    
    # Set some environment variables
    os.environ["DEMO_SECRET"] = "env-secret"
    os.environ["DEMO_PORT"] = "8080"
    
    try:
        # One-liner configuration loading
        config = load_config(
            sources=[
                {"name": "DemoApp", "version": "2.0.0"},  # Dictionary source
                # File sources would go here
            ],
            env_prefix="DEMO",
            # Keyword arguments become final overrides
            debug=True,
            database_host="override-host"
        )
        
        print("🎯 Loaded with convenience function:")
        print(f"   name: {config.get('name')}")
        print(f"   version: {config.get('version')}")
        print(f"   debug: {config.get('debug')}")
        print(f"   secret: {config.get('secret')}")
        print(f"   port: {config.get('port')} (type: {type(config.get('port'))})")
        print(f"   database_host: {config.get('database_host')}")
        print()
        
    finally:
        os.environ.pop("DEMO_SECRET", None)
        os.environ.pop("DEMO_PORT", None)


def main():
    """Run all configuration examples."""
    print("🔧 Configuration System Examples")
    print("=" * 50)
    print()
    
    demonstrate_basic_loading()
    demonstrate_env_vars()
    demonstrate_multiple_sources()
    demonstrate_validation()
    demonstrate_convenience_function()
    
    print("✨ All examples completed!")


if __name__ == "__main__":
    main()