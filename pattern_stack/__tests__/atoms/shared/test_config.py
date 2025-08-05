"""Tests for configuration loader."""

import json
import os
import tempfile
from typing import Any
from unittest.mock import Mock, patch

import pytest

from pattern_stack.atoms.shared.config import (
    ConfigError,
    ConfigLoader,
    ConfigSource,
    ConfigValidationError,
    DictConfigSource,
    EnvConfigSource,
    FileConfigSource,
    load_config,
)

# Mock YAML/TOML for testing
yaml_mock = Mock()
yaml_mock.safe_load = Mock(return_value={"yaml": "data"})

toml_mock = Mock()
toml_mock.loads = Mock(return_value={"toml": "data"})


class TestFileConfigSource:
    """Test FileConfigSource class."""

    def test_json_file(self) -> None:
        """Test loading JSON configuration file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"key": "value", "number": 42}, f)
            temp_path = f.name

        try:
            source = FileConfigSource(temp_path)

            assert source.exists()
            config = source.load()

            assert config == {"key": "value", "number": 42}
        finally:
            os.unlink(temp_path)

    @patch("pattern_stack.atoms.shared.config.yaml")
    @patch("pattern_stack.atoms.shared.config.HAS_YAML", True)
    def test_yaml_file(self, mock_yaml: Any) -> None:
        """Test loading YAML configuration file."""
        mock_yaml.safe_load.return_value = {"key": "value", "number": 42}

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yml", delete=False) as f:
            f.write("key: value\nnumber: 42")
            temp_path = f.name

        try:
            source = FileConfigSource(temp_path)
            config = source.load()

            assert config == {"key": "value", "number": 42}
            mock_yaml.safe_load.assert_called_once()
        finally:
            os.unlink(temp_path)

    @patch("pattern_stack.atoms.shared.config.toml")
    @patch("pattern_stack.atoms.shared.config.HAS_TOML", True)
    def test_toml_file(self, mock_toml: Any) -> None:
        """Test loading TOML configuration file."""
        mock_toml.loads.return_value = {"section": {"key": "value"}}

        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write('[section]\nkey = "value"')
            temp_path = f.name

        try:
            source = FileConfigSource(temp_path)
            config = source.load()

            assert config == {"section": {"key": "value"}}
            mock_toml.loads.assert_called_once()
        finally:
            os.unlink(temp_path)

    def test_nonexistent_file(self) -> None:
        """Test loading nonexistent file raises error."""
        source = FileConfigSource("/nonexistent/file.json")

        assert not source.exists()

        with pytest.raises(ConfigError, match="Configuration file not found"):
            source.load()

    def test_invalid_json(self) -> None:
        """Test loading invalid JSON raises error."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("invalid json {")
            temp_path = f.name

        try:
            source = FileConfigSource(temp_path)

            with pytest.raises(ConfigError, match="Failed to parse configuration"):
                source.load()
        finally:
            os.unlink(temp_path)

    def test_unsupported_format(self) -> None:
        """Test loading unsupported file format raises error."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("some text")
            temp_path = f.name

        try:
            source = FileConfigSource(temp_path)

            with pytest.raises(ConfigError, match="Unsupported file format"):
                source.load()
        finally:
            os.unlink(temp_path)


class TestEnvConfigSource:
    """Test EnvConfigSource class."""

    def test_load_env_vars(self) -> None:
        """Test loading environment variables."""
        env_vars = {
            "TEST_STRING": "value",
            "TEST_NUMBER": "42",
            "TEST_FLOAT": "3.14",
            "TEST_BOOL_TRUE": "true",
            "TEST_BOOL_FALSE": "false",
            "TEST_NULL": "null",
            "TEST_LIST": "a,b,c",
        }

        with patch.dict(os.environ, env_vars):
            source = EnvConfigSource(prefix="TEST")
            config = source.load()

            assert config["string"] == "value"
            assert config["number"] == 42
            assert config["float"] == 3.14
            assert config["bool"]["true"] is True
            assert config["bool"]["false"] is False
            assert config["null"] is None
            assert config["list"] == ["a", "b", "c"]

    def test_nested_env_vars(self) -> None:
        """Test nested environment variables."""
        env_vars = {
            "APP_DATABASE_HOST": "localhost",
            "APP_DATABASE_PORT": "5432",
            "APP_DEBUG": "true",
        }

        with patch.dict(os.environ, env_vars):
            source = EnvConfigSource(prefix="APP")
            config = source.load()

            assert config["database"]["host"] == "localhost"
            assert config["database"]["port"] == 5432
            assert config["debug"] is True

    def test_no_prefix(self) -> None:
        """Test loading all environment variables without prefix."""
        # Use a clean environment to avoid conflicts
        clean_env = {"TEST_VAR": "value", "SIMPLE": "test"}
        with patch.dict(os.environ, clean_env, clear=True):
            source = EnvConfigSource()
            config = source.load()

            # TEST_VAR becomes nested test.var
            assert config["test"]["var"] == "value"
            assert config["simple"] == "test"

    def test_custom_separator(self) -> None:
        """Test custom separator for nested keys."""
        env_vars = {
            "APP__DATABASE__HOST": "localhost",
        }

        with patch.dict(os.environ, env_vars):
            source = EnvConfigSource(prefix="APP", separator="__")
            config = source.load()

            assert config["database"]["host"] == "localhost"


class TestDictConfigSource:
    """Test DictConfigSource class."""

    def test_load_dict(self) -> None:
        """Test loading from dictionary."""
        data = {"key": "value", "nested": {"inner": "data"}}
        source = DictConfigSource(data)

        assert source.exists()
        config = source.load()

        assert config == data
        assert config is not data  # Should be a copy


class TestConfigLoader:
    """Test ConfigLoader class."""

    def test_add_sources(self) -> None:
        """Test adding various sources."""
        loader = ConfigLoader()

        loader.add_dict({"dict": "value"})
        loader.add_source(DictConfigSource({"source": "value"}))

        assert len(loader.sources) == 2

    def test_load_merge_sources(self) -> None:
        """Test loading and merging multiple sources."""
        loader = ConfigLoader()

        loader.add_dict({"key1": "value1", "nested": {"a": 1}})
        loader.add_dict({"key2": "value2", "nested": {"b": 2}})

        config = loader.load(validate=False)

        assert config["key1"] == "value1"
        assert config["key2"] == "value2"
        assert config["nested"]["a"] == 1
        assert config["nested"]["b"] == 2

    def test_source_override_order(self) -> None:
        """Test later sources override earlier ones."""
        loader = ConfigLoader()

        loader.add_dict({"key": "first"})
        loader.add_dict({"key": "second"})

        config = loader.load(validate=False)

        assert config["key"] == "second"

    def test_deep_merge(self) -> None:
        """Test deep merging of nested dictionaries."""
        loader = ConfigLoader()

        loader.add_dict(
            {"db": {"host": "localhost", "port": 5432}, "app": {"name": "test"}}
        )
        loader.add_dict({"db": {"user": "admin"}, "app": {"version": "1.0"}})

        config = loader.load(validate=False)

        assert config["db"]["host"] == "localhost"
        assert config["db"]["port"] == 5432
        assert config["db"]["user"] == "admin"
        assert config["app"]["name"] == "test"
        assert config["app"]["version"] == "1.0"

    def test_get_nested_value(self) -> None:
        """Test getting nested configuration values."""
        loader = ConfigLoader()
        loader.add_dict(
            {"database": {"connection": {"host": "localhost", "port": 5432}}}
        )

        assert loader.get("database.connection.host") == "localhost"
        assert loader.get("database.connection.port") == 5432
        assert loader.get("nonexistent.key", "default") == "default"

    def test_caching(self) -> None:
        """Test configuration caching."""
        mock_source = Mock(spec=ConfigSource)
        mock_source.load.return_value = {"key": "value"}

        loader = ConfigLoader()
        loader.add_source(mock_source)

        # First call should load from source
        config1 = loader.load(validate=False)
        assert mock_source.load.call_count == 1

        # Second call should use cache
        config2 = loader.load(validate=False)
        assert mock_source.load.call_count == 1
        assert config1 is config2

    def test_reload_clears_cache(self) -> None:
        """Test reload clears cache."""
        mock_source = Mock(spec=ConfigSource)
        mock_source.load.return_value = {"key": "value"}

        loader = ConfigLoader()
        loader.add_source(mock_source)

        # First load
        loader.load(validate=False)
        assert mock_source.load.call_count == 1

        # Reload should call source again
        loader.reload()
        assert mock_source.load.call_count == 2

    def test_add_file_required(self) -> None:
        """Test adding required file that doesn't exist."""
        loader = ConfigLoader()

        with pytest.raises(ConfigError, match="Required configuration file not found"):
            loader.add_file("/nonexistent/file.json", required=True)

    def test_add_file_optional(self) -> None:
        """Test adding optional file that doesn't exist."""
        loader = ConfigLoader()

        # Should not raise exception
        loader.add_file("/nonexistent/file.json", required=False)

        # Should have no sources since file doesn't exist
        assert len(loader.sources) == 0

    @patch.dict("sys.modules", {"pydantic": Mock()})
    def test_validation_with_schema(self) -> None:
        """Test configuration validation with schema."""
        # Mock pydantic BaseModel
        mock_model = Mock()
        mock_model.__pydantic_model__ = True
        mock_instance = Mock()
        mock_instance.dict.return_value = {"validated": "data"}
        mock_model.return_value = mock_instance

        with (
            patch("pattern_stack.atoms.shared.config.HAS_PYDANTIC", True),
            patch("pattern_stack.atoms.shared.config.BaseModel", Mock()),
            patch("builtins.issubclass", return_value=True),
        ):
            loader = ConfigLoader(schema=mock_model)
            loader.add_dict({"key": "value"})

            config = loader.load()

            mock_model.assert_called_once_with(key="value")
            assert config == {"validated": "data"}

    def test_validation_error(self) -> None:
        """Test configuration validation error."""

        def failing_validator(config: dict[str, Any]) -> dict[str, Any]:
            raise ValueError("Validation failed")

        loader = ConfigLoader(schema=failing_validator)  # type: ignore[arg-type]
        loader.add_dict({"key": "value"})

        with pytest.raises(
            ConfigValidationError, match="Configuration validation error"
        ):
            loader.load()

    def test_source_load_error(self, caplog: Any) -> None:
        """Test handling source load errors."""
        failing_source = Mock(spec=ConfigSource)
        failing_source.load.side_effect = Exception("Source error")

        working_source = Mock(spec=ConfigSource)
        working_source.load.return_value = {"key": "value"}

        loader = ConfigLoader()
        loader.add_source(failing_source)
        loader.add_source(working_source)

        config = loader.load(validate=False)

        assert config == {"key": "value"}
        assert "Failed to load" in caplog.text


class TestLoadConfigFunction:
    """Test load_config convenience function."""

    def test_load_with_sources(self) -> None:
        """Test loading with various sources."""
        # Create temporary JSON file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"file": "data"}, f)
            temp_path = f.name

        try:
            with patch.dict(os.environ, {"TEST_ENV": "value"}):
                config = load_config(
                    sources=[temp_path, {"dict": "data"}],
                    env_prefix="TEST",
                    override="final",
                )

                assert config["file"] == "data"
                assert config["dict"] == "data"
                assert config["env"] == "value"
                assert config["override"] == "final"
        finally:
            os.unlink(temp_path)

    def test_load_minimal(self) -> None:
        """Test loading with minimal configuration."""
        config = load_config(key="value")

        assert config["key"] == "value"
