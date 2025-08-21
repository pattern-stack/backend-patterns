"""Tests for event store factory validation and error cases."""

import pytest
from unittest.mock import patch, MagicMock

from pattern_stack.atoms.events import (
    EventStoreConfig,
    get_event_store,
    reset_event_store,
)


class TestFactoryValidation:
    """Test factory configuration validation."""
    
    def teardown_method(self):
        """Reset event store after each test."""
        reset_event_store()
    
    def test_invalid_backend_raises_error(self):
        """Test that invalid backend configuration raises error."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "invalid_backend"
            mock_settings.return_value = settings
            
            with pytest.raises(ValueError, match="Unknown event backend: invalid_backend"):
                get_event_store()
    
    def test_redis_backend_not_implemented(self):
        """Test that redis backend raises NotImplementedError."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "redis"
            mock_settings.return_value = settings
            
            with pytest.raises(NotImplementedError, match="Redis backend is not yet implemented"):
                get_event_store()
    
    def test_memory_backend_validates_max_events(self):
        """Test that memory backend validates max_events configuration."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "memory"
            settings.EVENT_MEMORY_MAX_EVENTS = -100  # Invalid negative value
            mock_settings.return_value = settings
            
            with pytest.raises(ValueError, match="EVENT_MEMORY_MAX_EVENTS must be a positive integer"):
                get_event_store()
    
    def test_memory_backend_validates_max_events_type(self):
        """Test that memory backend validates max_events type."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "memory"
            settings.EVENT_MEMORY_MAX_EVENTS = "not_a_number"
            mock_settings.return_value = settings
            
            with pytest.raises(ValueError, match="EVENT_MEMORY_MAX_EVENTS must be a positive integer"):
                get_event_store()
    
    def test_memory_backend_validates_zero_max_events(self):
        """Test that memory backend rejects zero max_events."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "memory"
            settings.EVENT_MEMORY_MAX_EVENTS = 0
            mock_settings.return_value = settings
            
            with pytest.raises(ValueError, match="EVENT_MEMORY_MAX_EVENTS must be a positive integer"):
                get_event_store()
    
    def test_database_backend_configuration(self):
        """Test database backend configuration."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
            with patch('pattern_stack.atoms.events.factory.get_db') as mock_get_db:
                with patch('pattern_stack.atoms.events.backends.database.DatabaseEventStore') as mock_store:
                    settings = MagicMock()
                    settings.EVENT_BACKEND = "database"
                    settings.EVENT_PUBLISH_TO_BUS = False
                    mock_settings.return_value = settings
                    
                    mock_store_instance = MagicMock()
                    mock_store.return_value = mock_store_instance
                    
                    store = get_event_store()
                    
                    # Verify DatabaseEventStore was created with correct params
                    mock_store.assert_called_once()
                    call_kwargs = mock_store.call_args.kwargs
                    assert call_kwargs['publish_to_bus'] is False
    
    def test_configure_for_production_with_url(self):
        """Test production configuration with custom database URL."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_session_manager') as mock_get_manager:
            with patch('pattern_stack.atoms.events.backends.database.DatabaseEventStore') as mock_store:
                mock_manager = MagicMock()
                mock_manager.get_session = MagicMock()
                mock_get_manager.return_value = mock_manager
                
                mock_store_instance = MagicMock()
                mock_store.return_value = mock_store_instance
                
                EventStoreConfig.configure_for_production(
                    database_url="postgresql://test:test@localhost/test",
                    publish_to_bus=False
                )
                
                # Verify session manager was called with custom URL
                mock_get_manager.assert_called_once_with("postgresql://test:test@localhost/test")
                
                # Verify store was created with correct params
                mock_store.assert_called_once()
                call_kwargs = mock_store.call_args.kwargs
                assert call_kwargs['publish_to_bus'] is False
    
    def test_configure_for_production_without_url(self):
        """Test production configuration using settings database URL."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_session_manager') as mock_get_manager:
            with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
                with patch('pattern_stack.atoms.events.backends.database.DatabaseEventStore') as mock_store:
                    settings = MagicMock()
                    settings.DATABASE_URL = "postgresql://default:default@localhost/default"
                    mock_settings.return_value = settings
                    
                    mock_manager = MagicMock()
                    mock_manager.get_session = MagicMock()
                    mock_get_manager.return_value = mock_manager
                    
                    mock_store_instance = MagicMock()
                    mock_store.return_value = mock_store_instance
                    
                    EventStoreConfig.configure_for_production()
                    
                    # Verify session manager was called with settings URL
                    mock_get_manager.assert_called_once_with("postgresql://default:default@localhost/default")
    
    def test_memory_backend_with_valid_config(self):
        """Test memory backend with valid configuration."""
        reset_event_store()
        
        with patch('pattern_stack.atoms.events.factory.get_settings') as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "memory"
            settings.EVENT_MEMORY_MAX_EVENTS = 5000
            mock_settings.return_value = settings
            
            store = get_event_store()
            
            from pattern_stack.atoms.events import MemoryEventStore
            assert isinstance(store, MemoryEventStore)
            assert store.max_events == 5000