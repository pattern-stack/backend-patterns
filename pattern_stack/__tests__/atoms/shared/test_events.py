"""Tests for events system."""

import asyncio
import pytest
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List
from unittest.mock import Mock

from pattern_stack.atoms.shared.events import (
    Event,
    SystemEvent,
    EventHandler,
    EventBus,
    get_event_bus,
    set_event_bus,
)


@dataclass(frozen=True)
class TestEvent(Event):
    """Test event for testing."""
    message: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def event_type(self) -> str:
        return "test.event"


@dataclass(frozen=True)
class AnotherTestEvent(Event):
    """Another test event."""
    value: int = 0
    
    @property
    def event_type(self) -> str:
        return "test.another"


class TestEventClass:
    """Test Event base class."""
    
    def test_event_attributes(self):
        """Test event has required attributes."""
        event = SystemEvent(message="test")
        
        assert hasattr(event, "event_id")
        assert hasattr(event, "timestamp")
        assert isinstance(event.timestamp, datetime)
        assert event.event_type == "system.event"
        assert event.message == "test"
        
    def test_event_immutable(self):
        """Test events are immutable."""
        event = SystemEvent(message="test")
        
        with pytest.raises(AttributeError):
            event.message = "changed"


class TestEventHandler:
    """Test EventHandler class."""
    
    def test_sync_handler(self):
        """Test synchronous event handler."""
        mock_func = Mock(return_value="result")
        handler = EventHandler(mock_func)
        
        assert not handler.is_async
        assert handler.priority == 0
        assert handler.event_types == []
        
    def test_async_handler(self):
        """Test asynchronous event handler."""
        async def async_func(event):
            return "async_result"
            
        handler = EventHandler(async_func)
        
        assert handler.is_async
        
    def test_can_handle_any_event(self):
        """Test handler without specific event types."""
        handler = EventHandler(Mock())
        event = TestEvent(message="test")
        
        assert handler.can_handle(event)
        
    def test_can_handle_specific_event(self):
        """Test handler with specific event types."""
        handler = EventHandler(Mock(), event_types=["test.event"])
        
        event1 = TestEvent(message="test")
        event2 = AnotherTestEvent(value=42)
        
        assert handler.can_handle(event1)
        assert not handler.can_handle(event2)
        
    async def test_call_sync_handler(self):
        """Test calling synchronous handler."""
        mock_func = Mock(return_value="result")
        handler = EventHandler(mock_func)
        event = TestEvent(message="test")
        
        result = await handler(event)
        
        assert result == "result"
        mock_func.assert_called_once_with(event)
        
    async def test_call_async_handler(self):
        """Test calling asynchronous handler."""
        async def async_func(event):
            return "async_result"
            
        handler = EventHandler(async_func)
        event = TestEvent(message="test")
        
        result = await handler(event)
        
        assert result == "async_result"
        
    async def test_handler_exception(self, caplog):
        """Test handler exception handling."""
        def failing_handler(event):
            raise ValueError("test error")
            
        handler = EventHandler(failing_handler)
        event = TestEvent(message="test")
        
        with pytest.raises(ValueError):
            await handler(event)
            
        assert "Error in event handler" in caplog.text


class TestEventBus:
    """Test EventBus class."""
    
    @pytest.fixture
    def event_bus(self):
        """Create fresh event bus for each test."""
        return EventBus()
        
    def test_subscribe_handler(self, event_bus):
        """Test subscribing a handler."""
        mock_handler = Mock()
        
        event_bus.subscribe("test.event", mock_handler)
        
        assert event_bus.get_handler_count("test.event") == 1
        assert event_bus.get_handler_count() == 1
        
    def test_subscribe_with_priority(self, event_bus):
        """Test subscribing handlers with priority."""
        handler1 = Mock()
        handler2 = Mock()
        
        event_bus.subscribe("test.event", handler1, priority=1)
        event_bus.subscribe("test.event", handler2, priority=2)
        
        # Handlers should be sorted by priority
        handlers = event_bus._handlers["test.event"]
        assert handlers[0].priority == 2
        assert handlers[1].priority == 1
        
    def test_subscribe_all(self, event_bus):
        """Test subscribing to all events."""
        mock_handler = Mock()
        
        event_bus.subscribe_all(mock_handler)
        
        assert len(event_bus._global_handlers) == 1
        
    def test_unsubscribe(self, event_bus):
        """Test unsubscribing a handler."""
        mock_handler = Mock()
        
        event_bus.subscribe("test.event", mock_handler)
        assert event_bus.get_handler_count("test.event") == 1
        
        event_bus.unsubscribe("test.event", mock_handler)
        assert event_bus.get_handler_count("test.event") == 0
        
    def test_unsubscribe_all(self, event_bus):
        """Test unsubscribing from all events."""
        mock_handler = Mock()
        
        event_bus.subscribe_all(mock_handler)
        assert len(event_bus._global_handlers) == 1
        
        event_bus.unsubscribe_all(mock_handler)
        assert len(event_bus._global_handlers) == 0
        
    async def test_publish_to_specific_handlers(self, event_bus):
        """Test publishing to specific event handlers."""
        handler1 = Mock(return_value="result1")
        handler2 = Mock(return_value="result2")
        
        event_bus.subscribe("test.event", handler1)
        event_bus.subscribe("test.another", handler2)
        
        event = TestEvent(message="test")
        results = await event_bus.publish(event)
        
        assert len(results) == 1
        assert "result1" in results
        handler1.assert_called_once_with(event)
        handler2.assert_not_called()
        
    async def test_publish_to_global_handlers(self, event_bus):
        """Test publishing to global handlers."""
        global_handler = Mock(return_value="global")
        specific_handler = Mock(return_value="specific")
        
        event_bus.subscribe_all(global_handler)
        event_bus.subscribe("test.event", specific_handler)
        
        event = TestEvent(message="test")
        results = await event_bus.publish(event)
        
        assert len(results) == 2
        assert "global" in results
        assert "specific" in results
        
    async def test_publish_with_priority(self, event_bus):
        """Test handlers are called in priority order."""
        call_order = []
        
        def handler1(event):
            call_order.append(1)
            return "handler1"
            
        def handler2(event):
            call_order.append(2)
            return "handler2"
            
        event_bus.subscribe("test.event", handler1, priority=1)
        event_bus.subscribe("test.event", handler2, priority=2)
        
        event = TestEvent(message="test")
        await event_bus.publish(event)
        
        assert call_order == [2, 1]  # Higher priority first
        
    async def test_publish_async_handlers(self, event_bus):
        """Test publishing to async handlers."""
        async def async_handler(event):
            await asyncio.sleep(0.01)
            return "async_result"
            
        event_bus.subscribe("test.event", async_handler)
        
        event = TestEvent(message="test")
        results = await event_bus.publish(event)
        
        assert results == ["async_result"]
        
    async def test_publish_handler_exception(self, event_bus, caplog):
        """Test handler exceptions don't stop other handlers."""
        def failing_handler(event):
            raise ValueError("test error")
            
        def working_handler(event):
            return "success"
            
        event_bus.subscribe("test.event", failing_handler, priority=2)
        event_bus.subscribe("test.event", working_handler, priority=1)
        
        event = TestEvent(message="test")
        results = await event_bus.publish(event)
        
        assert results == ["success"]
        assert "Handler failing_handler failed" in caplog.text
        
    def test_add_middleware(self, event_bus):
        """Test adding middleware."""
        middleware = Mock(return_value=None)
        
        event_bus.add_middleware(middleware)
        
        assert len(event_bus._middleware) == 1
        
    async def test_middleware_processing(self, event_bus):
        """Test middleware processes events."""
        def middleware(event):
            # Modify event message
            return TestEvent(message="modified", data=event.data)
            
        handler = Mock()
        
        event_bus.add_middleware(middleware)
        event_bus.subscribe("test.event", handler)
        
        original_event = TestEvent(message="original")
        await event_bus.publish(original_event)
        
        # Handler should receive modified event
        called_event = handler.call_args[0][0]
        assert called_event.message == "modified"
        
    async def test_middleware_stop_propagation(self, event_bus):
        """Test middleware can stop event propagation."""
        def stopping_middleware(event):
            return None  # Stop propagation
            
        handler = Mock()
        
        event_bus.add_middleware(stopping_middleware)
        event_bus.subscribe("test.event", handler)
        
        event = TestEvent(message="test")
        results = await event_bus.publish(event)
        
        assert results == []
        handler.assert_not_called()
        
    async def test_async_middleware(self, event_bus):
        """Test async middleware."""
        async def async_middleware(event):
            await asyncio.sleep(0.01)
            return event
            
        handler = Mock()
        
        event_bus.add_middleware(async_middleware)
        event_bus.subscribe("test.event", handler)
        
        event = TestEvent(message="test")
        await event_bus.publish(event)
        
        handler.assert_called_once_with(event)
        
    def test_clear(self, event_bus):
        """Test clearing all handlers and middleware."""
        event_bus.subscribe("test.event", Mock())
        event_bus.subscribe_all(Mock())
        event_bus.add_middleware(Mock())
        
        event_bus.clear()
        
        assert len(event_bus._handlers) == 0
        assert len(event_bus._global_handlers) == 0
        assert len(event_bus._middleware) == 0


class TestGlobalEventBus:
    """Test global event bus functions."""
    
    def test_get_event_bus(self):
        """Test getting global event bus."""
        bus1 = get_event_bus()
        bus2 = get_event_bus()
        
        assert bus1 is bus2  # Same instance
        assert isinstance(bus1, EventBus)
        
    def test_set_event_bus(self):
        """Test setting global event bus."""
        original_bus = get_event_bus()
        new_bus = EventBus()
        
        set_event_bus(new_bus)
        current_bus = get_event_bus()
        
        assert current_bus is new_bus
        assert current_bus is not original_bus
        
        # Restore original
        set_event_bus(original_bus)