"""Generic YAML configuration loader with caching.

This module provides a configurable YAML loader that can be used
by features to load their domain-specific configurations with
type safety and caching support.

Example:
    from pattern_stack.atoms.shared.config_loader import get_config_loader
    from pattern_stack.features.leagues.schemas import LeagueConfig

    loader = get_config_loader()
    config = loader.load_config(
        "features/leagues/configs/standard_9cat.yml",
        LeagueConfig
    )
"""

from functools import lru_cache
from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ConfigLoader:
    """Generic YAML configuration loader with caching.

    Provides a centralized way to load YAML configuration files
    with automatic caching and Pydantic model validation.
    """

    def __init__(self, base_path: Path | None = None):
        """Initialize the config loader.

        Args:
            base_path: Base directory for resolving config paths.
                      Defaults to the project root (3 levels up from this file).
        """
        if base_path is None:
            # Default to project root (app/atoms/shared -> project root)
            base_path = Path(__file__).parent.parent.parent
        self.base_path = base_path
        self._cache: dict[str, Any] = {}
        # Create a separate cache for yaml loading
        self._load_yaml_cache = lru_cache(maxsize=128)(self._load_yaml_impl)

    def load_yaml(self, file_path: str) -> dict[str, Any]:
        """Load YAML file with caching.

        Args:
            file_path: Path to YAML file relative to base_path

        Returns:
            Parsed YAML content as a dictionary

        Raises:
            FileNotFoundError: If the config file doesn't exist
            yaml.YAMLError: If the YAML file is malformed
        """
        return self._load_yaml_cache(file_path)

    def _load_yaml_impl(self, file_path: str) -> dict[str, Any]:
        """Internal implementation of YAML file loading.

        Args:
            file_path: Path to YAML file relative to base_path

        Returns:
            Parsed YAML content as a dictionary

        Raises:
            FileNotFoundError: If the config file doesn't exist
            yaml.YAMLError: If the YAML file is malformed
        """
        full_path = self.base_path / file_path

        if not full_path.exists():
            raise FileNotFoundError(f"Config file not found: {full_path}")

        with open(full_path) as f:
            data: dict[str, Any] = yaml.safe_load(f)
            return data

    def load_config(self, file_path: str, config_class: type[T]) -> T:
        """Load and validate config with Pydantic model.

        Args:
            file_path: Path to YAML file relative to base_path
            config_class: Pydantic model class to validate against

        Returns:
            Validated configuration instance

        Raises:
            FileNotFoundError: If the config file doesn't exist
            yaml.YAMLError: If the YAML file is malformed
            pydantic.ValidationError: If the config doesn't match the model
        """
        data = self.load_yaml(file_path)
        return config_class(**data)

    def clear_cache(self) -> None:
        """Clear loaded configs - useful for testing.

        This clears both the LRU cache and internal cache,
        allowing configs to be reloaded from disk.
        """
        self._load_yaml_cache.cache_clear()
        self._cache.clear()


# Global config loader instance
_config_loader: ConfigLoader | None = None


def get_config_loader(base_path: Path | None = None) -> ConfigLoader:
    """Get the global config loader instance.

    Args:
        base_path: Optional base path override. If provided on first call,
                  sets the base path for the global instance.

    Returns:
        The global ConfigLoader instance

    Example:
        loader = get_config_loader()
        config = loader.load_config("configs/app.yml", AppConfig)
    """
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader(base_path)
    return _config_loader


def reset_config_loader() -> None:
    """Reset the global config loader (primarily for testing).

    This clears the global instance, allowing a new one to be
    created with different settings.
    """
    global _config_loader
    if _config_loader is not None:
        _config_loader.clear_cache()
    _config_loader = None
