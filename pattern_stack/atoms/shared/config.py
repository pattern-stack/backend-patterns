"""Configuration loader with schema validation for Pattern Stack framework.

Provides flexible configuration loading from multiple sources with validation.
"""

import json
import os
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, TypeVar, Union

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False
    
try:
    import tomli as toml
    HAS_TOML = True
except ImportError:
    try:
        import toml
        HAS_TOML = True
    except ImportError:
        HAS_TOML = False

try:
    from pydantic import BaseModel, ValidationError
    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ConfigError(Exception):
    """Configuration-related errors."""
    pass


class ConfigValidationError(ConfigError):
    """Configuration validation errors."""
    pass


class ConfigSource(ABC):
    """Abstract base class for configuration sources."""
    
    @abstractmethod
    def load(self) -> Dict[str, Any]:
        """Load configuration data from the source."""
        pass
        
    @abstractmethod
    def exists(self) -> bool:
        """Check if the configuration source exists."""
        pass


class FileConfigSource(ConfigSource):
    """Configuration source from a file."""
    
    def __init__(self, path: Union[str, Path]):
        self.path = Path(path)
        
    def exists(self) -> bool:
        return self.path.exists() and self.path.is_file()
        
    def load(self) -> Dict[str, Any]:
        if not self.exists():
            raise ConfigError(f"Configuration file not found: {self.path}")
            
        suffix = self.path.suffix.lower()
        content = self.path.read_text(encoding="utf-8")
        
        try:
            if suffix == ".json":
                return json.loads(content)
            elif suffix in [".yml", ".yaml"]:
                if not HAS_YAML:
                    raise ConfigError("PyYAML is required for YAML configuration files")
                return yaml.safe_load(content) or {}
            elif suffix == ".toml":
                if not HAS_TOML:
                    raise ConfigError("tomli/toml is required for TOML configuration files")
                return toml.loads(content)
            else:
                raise ConfigError(f"Unsupported file format: {suffix}")
                
        except (json.JSONDecodeError, yaml.YAMLError, Exception) as e:
            raise ConfigError(f"Failed to parse configuration file {self.path}: {e}") from e


class EnvConfigSource(ConfigSource):
    """Configuration source from environment variables."""
    
    def __init__(self, prefix: str = "", separator: str = "_"):
        self.prefix = prefix
        self.separator = separator
        
    def exists(self) -> bool:
        return True  # Environment always exists
        
    def load(self) -> Dict[str, Any]:
        config = {}
        prefix = f"{self.prefix}{self.separator}" if self.prefix else ""
        
        for key, value in os.environ.items():
            if not prefix or key.startswith(prefix):
                # Remove prefix and convert to nested dict
                config_key = key[len(prefix):] if prefix else key
                self._set_nested_value(config, config_key, value)
                
        return config
        
    def _set_nested_value(self, config: Dict[str, Any], key: str, value: str) -> None:
        """Set nested dictionary value from dot-separated key."""
        parts = key.lower().split(self.separator)
        current = config
        
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
            
        # Try to convert value to appropriate type
        final_value = self._convert_value(value)
        current[parts[-1]] = final_value
        
    def _convert_value(self, value: str) -> Any:
        """Convert string value to appropriate Python type."""
        # Boolean conversion
        if value.lower() in ("true", "false"):
            return value.lower() == "true"
            
        # None conversion
        if value.lower() in ("null", "none", ""):
            return None
            
        # Number conversion
        try:
            if "." in value:
                return float(value)
            return int(value)
        except ValueError:
            pass
            
        # List conversion (comma-separated)
        if "," in value:
            return [self._convert_value(item.strip()) for item in value.split(",")]
            
        return value


class DictConfigSource(ConfigSource):
    """Configuration source from a dictionary."""
    
    def __init__(self, data: Dict[str, Any]):
        self.data = data
        
    def exists(self) -> bool:
        return True
        
    def load(self) -> Dict[str, Any]:
        return self.data.copy()


class ConfigLoader:
    """Flexible configuration loader with multiple sources and validation."""
    
    def __init__(self, schema: Optional[Type] = None):
        self.sources: List[ConfigSource] = []
        self.schema = schema
        self._config_cache: Optional[Dict[str, Any]] = None
        
    def add_source(self, source: ConfigSource) -> "ConfigLoader":
        """Add a configuration source."""
        self.sources.append(source)
        self._config_cache = None  # Clear cache
        return self
        
    def add_file(self, path: Union[str, Path], required: bool = True) -> "ConfigLoader":
        """Add a file configuration source."""
        source = FileConfigSource(path)
        if required and not source.exists():
            raise ConfigError(f"Required configuration file not found: {path}")
        if source.exists():
            self.add_source(source)
        return self
        
    def add_env(self, prefix: str = "", separator: str = "_") -> "ConfigLoader":
        """Add environment variable configuration source."""
        self.add_source(EnvConfigSource(prefix, separator))
        return self
        
    def add_dict(self, data: Dict[str, Any]) -> "ConfigLoader":
        """Add dictionary configuration source."""
        self.add_source(DictConfigSource(data))
        return self
        
    def load(self, validate: bool = True) -> Dict[str, Any]:
        """Load configuration from all sources.
        
        Sources are merged in order, with later sources overriding earlier ones.
        """
        if self._config_cache is not None:
            return self._config_cache
            
        config = {}
        
        for source in self.sources:
            try:
                source_config = source.load()
                config = self._deep_merge(config, source_config)
                logger.debug(f"Loaded configuration from {source.__class__.__name__}")
            except Exception as e:
                logger.warning(f"Failed to load from {source.__class__.__name__}: {e}")
                
        if validate and self.schema:
            config = self._validate_config(config)
            
        self._config_cache = config
        return config
        
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by dot-separated key."""
        config = self.load()
        return self._get_nested_value(config, key, default)
        
    def reload(self) -> Dict[str, Any]:
        """Reload configuration from sources."""
        self._config_cache = None
        return self.load()
        
    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Deep merge two dictionaries."""
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
                
        return result
        
    def _get_nested_value(self, config: Dict[str, Any], key: str, default: Any) -> Any:
        """Get value from nested dictionary using dot-separated key."""
        parts = key.split(".")
        current = config
        
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return default
                
        return current
        
    def _validate_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate configuration against schema."""
        if not HAS_PYDANTIC and hasattr(self.schema, "__pydantic_model__"):
            raise ConfigError("Pydantic is required for schema validation")
            
        try:
            if HAS_PYDANTIC and issubclass(self.schema, BaseModel):
                # Pydantic validation
                validated = self.schema(**config)
                return validated.dict()
            elif hasattr(self.schema, "__call__"):
                # Callable validator
                return self.schema(config)
            else:
                logger.warning(f"Unknown schema type: {type(self.schema)}")
                return config
                
        except ValidationError as e:
            raise ConfigValidationError(f"Configuration validation failed: {e}") from e
        except Exception as e:
            raise ConfigValidationError(f"Configuration validation error: {e}") from e


def load_config(
    sources: Optional[List[Union[str, Path, Dict[str, Any]]]] = None,
    schema: Optional[Type] = None,
    env_prefix: str = "",
    **kwargs
) -> Dict[str, Any]:
    """Convenience function to load configuration.
    
    Args:
        sources: List of configuration sources (files, dicts, etc.)
        schema: Optional schema for validation
        env_prefix: Environment variable prefix
        **kwargs: Additional configuration values
        
    Returns:
        Loaded and validated configuration
    """
    loader = ConfigLoader(schema)
    
    # Add provided sources
    if sources:
        for source in sources:
            if isinstance(source, (str, Path)):
                loader.add_file(source, required=False)
            elif isinstance(source, dict):
                loader.add_dict(source)
                
    # Add environment variables
    loader.add_env(env_prefix)
    
    # Add kwargs as final override
    if kwargs:
        loader.add_dict(kwargs)
        
    return loader.load()