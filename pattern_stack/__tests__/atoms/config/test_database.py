"""Tests for database configuration."""

import os
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.config import database
from pattern_stack.atoms.config.database import (
    DatabaseConfig,
    TestingDatabaseConfig,
    get_database_config,
    get_sync_database_config,
    get_cached_database_config,
    get_cached_test_database_config,
)


class TestDatabaseConfigModel:
    """Test database configuration model."""

    def test_default_values(self):
        """Test default configuration values."""
        config = DatabaseConfig(url="postgresql://user:pass@localhost/db")
        
        assert config.url == "postgresql://user:pass@localhost/db"
        assert config.echo is False
        assert config.pool_size == 10
        assert config.max_overflow == 20
        assert config.pool_timeout == 30
        assert config.pool_recycle == 3600
        assert config.pool_pre_ping is True
        assert config.query_timeout == 30
        assert config.isolation_level is None
        assert config.migration_timeout == 300
        assert config.migration_lock_timeout == 60

    def test_url_validation(self):
        """Test database URL validation."""
        # Valid URLs
        valid_urls = [
            "postgresql://user:pass@localhost/db",
            "postgresql+asyncpg://user:pass@localhost/db",
            "sqlite:///path/to/db.sqlite",
            "sqlite+aiosqlite:///:memory:",
            "mysql://user:pass@localhost/db",
            "mysql+aiomysql://user:pass@localhost/db",
        ]
        
        for url in valid_urls:
            config = DatabaseConfig(url=url)
            assert config.url == url
        
        # Invalid URLs - empty URL has different error message
        with pytest.raises(ValidationError, match="Database URL cannot be empty"):
            DatabaseConfig(url="")
        
        # Invalid scheme URLs
        invalid_scheme_urls = [
            "invalid://user:pass@localhost/db",
            "http://example.com",
            "redis://localhost:6379",
        ]
        
        for url in invalid_scheme_urls:
            with pytest.raises(ValidationError, match="Unsupported database scheme"):
                DatabaseConfig(url=url)

    def test_pool_size_validation(self):
        """Test pool size validation."""
        # Valid pool sizes
        for size in [1, 5, 10, 50, 100]:
            config = DatabaseConfig(url="postgresql://test", pool_size=size)
            assert config.pool_size == size
        
        # Invalid pool sizes
        for size in [0, -1, 101]:
            with pytest.raises(ValidationError):
                DatabaseConfig(url="postgresql://test", pool_size=size)

    def test_max_overflow_validation(self):
        """Test max overflow validation."""
        # Valid overflow values
        for overflow in [0, 10, 50, 200]:
            config = DatabaseConfig(url="postgresql://test", max_overflow=overflow)
            assert config.max_overflow == overflow
        
        # Invalid overflow values
        for overflow in [-1, 201]:
            with pytest.raises(ValidationError):
                DatabaseConfig(url="postgresql://test", max_overflow=overflow)

    def test_isolation_level_validation(self):
        """Test isolation level validation."""
        # Valid isolation levels (case insensitive)
        valid_levels = [
            "READ_UNCOMMITTED",
            "READ_COMMITTED",
            "REPEATABLE_READ",
            "SERIALIZABLE",
            "AUTOCOMMIT",
            "read_committed",  # Should be converted to uppercase
        ]
        
        for level in valid_levels:
            config = DatabaseConfig(url="postgresql://test", isolation_level=level)
            assert config.isolation_level == level.upper()
        
        # None should be allowed
        config = DatabaseConfig(url="postgresql://test", isolation_level=None)
        assert config.isolation_level is None
        
        # Invalid isolation level
        with pytest.raises(ValidationError, match="Invalid isolation level"):
            DatabaseConfig(url="postgresql://test", isolation_level="INVALID")

    def test_database_type_detection(self):
        """Test database type detection methods."""
        # PostgreSQL
        pg_config = DatabaseConfig(url="postgresql+asyncpg://user:pass@localhost/db")
        assert pg_config.is_postgresql() is True
        assert pg_config.is_sqlite() is False
        assert pg_config.is_mysql() is False
        assert pg_config.is_async() is True
        
        # SQLite
        sqlite_config = DatabaseConfig(url="sqlite+aiosqlite:///:memory:")
        assert sqlite_config.is_postgresql() is False
        assert sqlite_config.is_sqlite() is True
        assert sqlite_config.is_mysql() is False
        assert sqlite_config.is_async() is True
        
        # MySQL
        mysql_config = DatabaseConfig(url="mysql://user:pass@localhost/db")
        assert mysql_config.is_postgresql() is False
        assert mysql_config.is_sqlite() is False
        assert mysql_config.is_mysql() is True
        assert mysql_config.is_async() is False

    def test_get_sync_url(self):
        """Test sync URL generation."""
        # Async URLs should be converted
        async_urls = {
            "postgresql+asyncpg://user:pass@localhost/db": "postgresql://user:pass@localhost/db",
            "sqlite+aiosqlite:///:memory:": "sqlite:///:memory:",
            "mysql+aiomysql://user:pass@localhost/db": "mysql://user:pass@localhost/db",
        }
        
        for async_url, expected_sync in async_urls.items():
            config = DatabaseConfig(url=async_url)
            assert config.get_sync_url() == expected_sync
        
        # Sync URLs should remain unchanged
        sync_url = "postgresql://user:pass@localhost/db"
        config = DatabaseConfig(url=sync_url)
        assert config.get_sync_url() == sync_url

    def test_get_database_name(self):
        """Test database name extraction."""
        test_cases = [
            ("postgresql://user:pass@localhost/mydb", "mydb"),
            ("mysql://user:pass@localhost:3306/testdb", "testdb"),
            ("sqlite:///path/to/database.db", "database.db"),
            ("sqlite:///:memory:", ":memory:"),
        ]
        
        for url, expected_name in test_cases:
            config = DatabaseConfig(url=url)
            assert config.get_database_name() == expected_name

    def test_get_engine_kwargs_postgresql(self):
        """Test engine kwargs for PostgreSQL."""
        config = DatabaseConfig(
            url="postgresql+asyncpg://user:pass@localhost/db",
            echo=True,
            pool_size=15,
            max_overflow=25,
            isolation_level="READ_COMMITTED"
        )
        
        kwargs = config.get_engine_kwargs()
        
        assert kwargs["echo"] is True
        assert kwargs["pool_size"] == 15
        assert kwargs["max_overflow"] == 25
        assert kwargs["pool_pre_ping"] is True
        assert kwargs["isolation_level"] == "READ_COMMITTED"

    def test_get_engine_kwargs_sqlite(self):
        """Test engine kwargs for SQLite."""
        config = DatabaseConfig(url="sqlite+aiosqlite:///:memory:")
        kwargs = config.get_engine_kwargs()
        
        # SQLite-specific settings should be removed/modified
        assert "pool_size" not in kwargs
        assert "max_overflow" not in kwargs
        assert "pool_timeout" not in kwargs
        assert "pool_recycle" not in kwargs
        assert "pool_pre_ping" not in kwargs
        
        # Should have StaticPool for in-memory
        from sqlalchemy.pool import StaticPool
        assert kwargs["poolclass"] == StaticPool
        assert kwargs["connect_args"] == {"check_same_thread": False}

    def test_get_async_engine_kwargs(self):
        """Test async engine kwargs."""
        config = DatabaseConfig(url="postgresql+asyncpg://user:pass@localhost/db")
        
        async_kwargs = config.get_async_engine_kwargs()
        regular_kwargs = config.get_engine_kwargs()
        
        # Should be the same for now
        assert async_kwargs == regular_kwargs


class TestTestDatabaseConfigModel:
    """Test specialized test database configuration."""

    def test_test_defaults(self):
        """Test test-specific defaults."""
        config = TestingDatabaseConfig(url="sqlite+aiosqlite:///:memory:")
        
        assert config.echo is False  # Disabled by default in tests
        assert config.pool_size == 1  # Minimal for tests
        assert config.max_overflow == 0  # No overflow in tests
        assert config.pool_timeout == 5  # Short timeout

    def test_test_engine_kwargs_memory_db(self):
        """Test test engine kwargs for in-memory database."""
        config = TestingDatabaseConfig(url="sqlite+aiosqlite:///:memory:")
        kwargs = config.get_engine_kwargs()
        
        # Should force StaticPool for in-memory databases
        from sqlalchemy.pool import StaticPool
        assert kwargs["poolclass"] == StaticPool
        assert kwargs["connect_args"] == {"check_same_thread": False}


class TestDatabaseConfigFunctions:
    """Test database configuration factory functions."""

    def test_get_database_config_normal(self):
        """Test getting normal database configuration."""
        with patch('pattern_stack.atoms.config.database.settings') as mock_settings:
            mock_settings.is_testing.return_value = False
            mock_settings.DATABASE_URL = "postgresql://test"
            mock_settings.DATABASE_ECHO = True
            mock_settings.DATABASE_POOL_SIZE = 15
            mock_settings.DATABASE_MAX_OVERFLOW = 25
            mock_settings.DATABASE_POOL_TIMEOUT = 45
            mock_settings.DATABASE_POOL_RECYCLE = 7200
            
            config = get_database_config()
            
            assert isinstance(config, DatabaseConfig)
            assert not isinstance(config, TestingDatabaseConfig)
            assert config.url == "postgresql://test"
            assert config.echo is True
            assert config.pool_size == 15

    def test_get_database_config_testing(self):
        """Test getting test database configuration."""
        with patch('pattern_stack.atoms.config.database.settings') as mock_settings:
            mock_settings.is_testing.return_value = True
            mock_settings.get_database_url.return_value = "sqlite+aiosqlite:///:memory:"
            mock_settings.TEST_DB_ECHO = False
            
            config = get_database_config()
            
            assert isinstance(config, TestingDatabaseConfig)
            assert config.url == "sqlite+aiosqlite:///:memory:"
            assert config.echo is False

    def test_get_database_config_force_testing(self):
        """Test forcing test configuration."""
        with patch('pattern_stack.atoms.config.database.settings') as mock_settings:
            mock_settings.is_testing.return_value = False
            mock_settings.get_database_url.return_value = "sqlite+aiosqlite:///:memory:"
            
            config = get_database_config(for_testing=True)
            
            assert isinstance(config, TestingDatabaseConfig)

    def test_get_sync_database_config(self):
        """Test getting sync database configuration."""
        with patch('pattern_stack.atoms.config.database.settings') as mock_settings:
            mock_settings.is_testing.return_value = False
            mock_settings.DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/db"
            mock_settings.DATABASE_ECHO = False
            mock_settings.DATABASE_POOL_SIZE = 10
            mock_settings.DATABASE_MAX_OVERFLOW = 20
            mock_settings.DATABASE_POOL_TIMEOUT = 30
            mock_settings.DATABASE_POOL_RECYCLE = 3600
            
            config = get_sync_database_config()
            
            # Should convert async URL to sync
            assert config.url == "postgresql://user:pass@localhost/db"

    def test_get_sync_database_config_testing(self):
        """Test getting sync test database configuration."""
        with patch('pattern_stack.atoms.config.database.settings') as mock_settings:
            mock_settings.is_testing.return_value = True
            mock_settings.get_database_url.return_value = "sqlite:///:memory:"
            
            config = get_sync_database_config()
            
            assert isinstance(config, TestingDatabaseConfig)
            assert config.url == "sqlite:///:memory:"

    def test_cached_functions(self):
        """Test cached configuration functions."""
        # These should return cached instances
        config1 = get_cached_database_config()
        config2 = get_cached_database_config()
        assert config1 is config2
        
        test_config1 = get_cached_test_database_config()
        test_config2 = get_cached_test_database_config()
        assert test_config1 is test_config2

    def test_config_validation_assignment(self):
        """Test that validate_assignment works."""
        # In Pydantic v2, test validation during model construction
        with pytest.raises(ValidationError):
            DatabaseConfig(url="postgresql://test", pool_size=0)  # Invalid value
        
        # Valid assignment should work during construction
        config = DatabaseConfig(url="postgresql://test", pool_size=15)
        assert config.pool_size == 15