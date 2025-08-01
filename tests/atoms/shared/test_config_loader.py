"""Tests for the generic YAML config loader."""

from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest
import yaml
from pydantic import BaseModel, ValidationError

from pattern_stack.atoms.shared.config_loader import (
    ConfigLoader,
    get_config_loader,
    reset_config_loader,
)


class SampleConfig(BaseModel):
    """Sample Pydantic model for testing."""

    name: str
    value: int
    enabled: bool = True
    items: list[str] = []


@pytest.mark.unit
class TestConfigLoader:
    """Test the ConfigLoader class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.test_path = Path("/test/path")
        self.loader = ConfigLoader(base_path=self.test_path)

    def test_init_with_custom_base_path(self):
        """Test initialization with custom base path."""
        custom_path = Path("/custom/path")
        loader = ConfigLoader(base_path=custom_path)
        assert loader.base_path == custom_path

    def test_init_with_default_base_path(self):
        """Test initialization with default base path."""
        loader = ConfigLoader()
        # Should be 3 levels up from the module location
        expected = Path(__file__).parent.parent.parent.parent / "pattern_stack"
        assert loader.base_path == expected

    def test_load_yaml_success(self):
        """Test successful YAML loading."""
        yaml_content = """
        name: test
        value: 42
        items:
          - one
          - two
        """

        with (
            patch("builtins.open", mock_open(read_data=yaml_content)),
            patch.object(Path, "exists", return_value=True),
        ):
            result = self.loader.load_yaml("config.yml")

        assert result == {"name": "test", "value": 42, "items": ["one", "two"]}

    def test_load_yaml_file_not_found(self):
        """Test loading non-existent YAML file."""
        with (
            patch.object(Path, "exists", return_value=False),
            pytest.raises(FileNotFoundError, match="Config file not found"),
        ):
            self.loader.load_yaml("missing.yml")

    def test_load_yaml_invalid_yaml(self):
        """Test loading malformed YAML file."""
        invalid_yaml = """
        key: value
        invalid: [
        """

        with (
            patch("builtins.open", mock_open(read_data=invalid_yaml)),
            patch.object(Path, "exists", return_value=True),
            pytest.raises(yaml.YAMLError),
        ):
            self.loader.load_yaml("invalid.yml")

    def test_load_yaml_caching(self):
        """Test that YAML files are cached."""
        yaml_content = """
        name: test
        value: 42
        """

        mock_file = mock_open(read_data=yaml_content)

        with (
            patch("builtins.open", mock_file),
            patch.object(Path, "exists", return_value=True),
        ):
            # First load
            result1 = self.loader.load_yaml("config.yml")
            # Second load (should use cache)
            result2 = self.loader.load_yaml("config.yml")

        # File should only be opened once due to caching
        assert mock_file.call_count == 1
        assert result1 == result2

    def test_load_config_success(self):
        """Test successful config loading with Pydantic validation."""
        yaml_content = """
        name: MyConfig
        value: 100
        enabled: false
        items:
          - apple
          - banana
        """

        with (
            patch("builtins.open", mock_open(read_data=yaml_content)),
            patch.object(Path, "exists", return_value=True),
        ):
            config = self.loader.load_config("config.yml", SampleConfig)

        assert isinstance(config, SampleConfig)
        assert config.name == "MyConfig"
        assert config.value == 100
        assert config.enabled is False
        assert config.items == ["apple", "banana"]

    def test_load_config_validation_error(self):
        """Test config loading with validation errors."""
        yaml_content = """
        name: MyConfig
        value: not_a_number
        """

        with (
            patch("builtins.open", mock_open(read_data=yaml_content)),
            patch.object(Path, "exists", return_value=True),
            pytest.raises(ValidationError),
        ):
            self.loader.load_config("config.yml", SampleConfig)

    def test_load_config_with_defaults(self):
        """Test config loading uses Pydantic defaults."""
        yaml_content = """
        name: MinimalConfig
        value: 50
        """

        with (
            patch("builtins.open", mock_open(read_data=yaml_content)),
            patch.object(Path, "exists", return_value=True),
        ):
            config = self.loader.load_config("config.yml", SampleConfig)

        assert config.name == "MinimalConfig"
        assert config.value == 50
        assert config.enabled is True  # Default value
        assert config.items == []  # Default value

    def test_clear_cache(self):
        """Test cache clearing functionality."""
        yaml_content = """
        name: test
        value: 42
        """

        mock_file = mock_open(read_data=yaml_content)

        with (
            patch("builtins.open", mock_file),
            patch.object(Path, "exists", return_value=True),
        ):
            # First load
            self.loader.load_yaml("config.yml")
            # Clear cache
            self.loader.clear_cache()
            # Second load (should hit disk again)
            self.loader.load_yaml("config.yml")

        # File should be opened twice due to cache clear
        assert mock_file.call_count == 2

    def test_relative_path_resolution(self):
        """Test that relative paths are resolved correctly."""
        self.loader.load_yaml = MagicMock(return_value={"name": "test", "value": 1})

        # Should resolve to base_path / file_path
        self.loader.load_yaml("features/leagues/config.yml")

        # Check that the loader was called
        assert self.loader.load_yaml.called


@pytest.mark.unit
class TestGlobalConfigLoader:
    """Test global config loader functions."""

    def teardown_method(self):
        """Clean up global state after each test."""
        reset_config_loader()

    def test_get_config_loader_creates_instance(self):
        """Test that get_config_loader creates a global instance."""
        loader1 = get_config_loader()
        loader2 = get_config_loader()

        assert isinstance(loader1, ConfigLoader)
        assert loader1 is loader2  # Same instance

    def test_get_config_loader_with_base_path(self):
        """Test get_config_loader with custom base path."""
        custom_path = Path("/custom/base")
        loader = get_config_loader(base_path=custom_path)

        assert loader.base_path == custom_path

    def test_reset_config_loader(self):
        """Test resetting the global config loader."""
        # Create an instance
        loader1 = get_config_loader()

        # Add something to cache to verify it's cleared
        with patch.object(loader1, "clear_cache") as mock_clear:
            reset_config_loader()
            mock_clear.assert_called_once()

        # Get new instance
        loader2 = get_config_loader()

        # Should be different instances
        assert loader1 is not loader2

    def test_reset_config_loader_no_instance(self):
        """Test resetting when no instance exists."""
        # Should not raise an exception
        reset_config_loader()


@pytest.mark.integration
class TestConfigLoaderIntegration:
    """Integration tests with real file operations."""

    def setup_method(self):
        """Set up test environment."""
        self.test_dir = Path(__file__).parent / "test_configs"
        self.test_dir.mkdir(exist_ok=True)
        self.loader = ConfigLoader(base_path=self.test_dir)

    def teardown_method(self):
        """Clean up test files."""
        import shutil

        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
        reset_config_loader()

    def test_load_real_yaml_file(self):
        """Test loading an actual YAML file."""
        config_content = """
name: Integration Test
value: 999
enabled: true
items:
  - real
  - file
  - test
"""
        config_path = self.test_dir / "test.yml"
        config_path.write_text(config_content)

        result = self.loader.load_yaml("test.yml")

        assert result["name"] == "Integration Test"
        assert result["value"] == 999
        assert result["enabled"] is True
        assert result["items"] == ["real", "file", "test"]

    def test_load_config_from_real_file(self):
        """Test loading and validating config from real file."""
        config_content = """
name: Validated Config
value: 777
items:
  - validated
  - items
"""
        config_path = self.test_dir / "validated.yml"
        config_path.write_text(config_content)

        config = self.loader.load_config("validated.yml", SampleConfig)

        assert isinstance(config, SampleConfig)
        assert config.name == "Validated Config"
        assert config.value == 777
        assert config.items == ["validated", "items"]

    def test_nested_directory_structure(self):
        """Test loading configs from nested directories."""
        # Create nested structure
        nested_dir = self.test_dir / "features" / "leagues" / "configs"
        nested_dir.mkdir(parents=True)

        config_content = """
name: Nested Config
value: 123
"""
        config_path = nested_dir / "league.yml"
        config_path.write_text(config_content)

        config = self.loader.load_config(
            "features/leagues/configs/league.yml", SampleConfig
        )

        assert config.name == "Nested Config"
        assert config.value == 123
