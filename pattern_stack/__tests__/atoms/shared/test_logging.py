"""Tests for logging system."""

import json
import logging
import pytest
from io import StringIO
from unittest.mock import Mock, patch

from pattern_stack.atoms.shared.logging import (
    JSONFormatter,
    ContextLogger,
    configure_logging,
    get_logger,
    set_request_context,
    clear_request_context,
    LoggingContext,
    request_id_var,
    user_id_var,
    trace_id_var,
)


class TestJSONFormatter:
    """Test JSONFormatter class."""
    
    def test_basic_formatting(self):
        """Test basic JSON formatting."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        record.module = "test_module"
        record.funcName = "test_function"
        
        formatted = formatter.format(record)
        data = json.loads(formatted)
        
        assert data["level"] == "INFO"
        assert data["logger"] == "test.logger"
        assert data["message"] == "Test message"
        assert data["module"] == "test_module"
        assert data["function"] == "test_function"
        assert data["line"] == 42
        assert "timestamp" in data
        
    def test_context_variables(self):
        """Test context variables are included."""
        formatter = JSONFormatter()
        
        # Set context variables
        request_id_var.set("req-123")
        user_id_var.set("user-456")
        trace_id_var.set("trace-789")
        
        try:
            record = logging.LogRecord(
                name="test.logger",
                level=logging.INFO,
                pathname="/path/to/file.py",
                lineno=42,
                msg="Test message",
                args=(),
                exc_info=None,
            )
            record.module = "test_module"
            record.funcName = "test_function"
            
            formatted = formatter.format(record)
            data = json.loads(formatted)
            
            assert data["request_id"] == "req-123"
            assert data["user_id"] == "user-456"
            assert data["trace_id"] == "trace-789"
        finally:
            clear_request_context()
            
    def test_exception_info(self):
        """Test exception information is included."""
        formatter = JSONFormatter()
        
        try:
            raise ValueError("Test exception")
        except ValueError:
            record = logging.LogRecord(
                name="test.logger",
                level=logging.ERROR,
                pathname="/path/to/file.py",
                lineno=42,
                msg="Error occurred",
                args=(),
                exc_info=True,
            )
            record.module = "test_module"
            record.funcName = "test_function"
            
            formatted = formatter.format(record)
            data = json.loads(formatted)
            
            assert "exception" in data
            assert data["exception"]["type"] == "ValueError"
            assert data["exception"]["message"] == "Test exception"
            assert "traceback" in data["exception"]
            
    def test_extra_fields(self):
        """Test extra fields are included."""
        formatter = JSONFormatter(include_extra=True)
        
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        record.module = "test_module"
        record.funcName = "test_function"
        record.custom_field = "custom_value"
        
        formatted = formatter.format(record)
        data = json.loads(formatted)
        
        assert data["custom_field"] == "custom_value"
        
    def test_exclude_extra_fields(self):
        """Test extra fields can be excluded."""
        formatter = JSONFormatter(include_extra=False)
        
        record = logging.LogRecord(
            name="test.logger",
            level=logging.INFO,
            pathname="/path/to/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        record.module = "test_module"
        record.funcName = "test_function"
        record.custom_field = "custom_value"
        
        formatted = formatter.format(record)
        data = json.loads(formatted)
        
        assert "custom_field" not in data


class TestContextLogger:
    """Test ContextLogger class."""
    
    @pytest.fixture
    def mock_logger(self):
        """Create mock logger."""
        return Mock(spec=logging.Logger)
        
    def test_log_methods(self, mock_logger):
        """Test all log level methods."""
        context_logger = ContextLogger(mock_logger)
        
        context_logger.debug("debug message")
        context_logger.info("info message")
        context_logger.warning("warning message")
        context_logger.error("error message")
        context_logger.critical("critical message")
        
        assert mock_logger._log.call_count == 5
        
    def test_exception_method(self, mock_logger):
        """Test exception method sets exc_info."""
        context_logger = ContextLogger(mock_logger)
        
        context_logger.exception("exception message")
        
        mock_logger._log.assert_called_once()
        args, kwargs = mock_logger._log.call_args
        assert kwargs["exc_info"] is True
        
    def test_context_variables_added(self, mock_logger):
        """Test context variables are added to extra."""
        context_logger = ContextLogger(mock_logger)
        
        # Set context variables
        request_id_var.set("req-123")
        user_id_var.set("user-456")
        
        try:
            context_logger.info("test message")
            
            args, kwargs = mock_logger._log.call_args
            extra = kwargs["extra"]
            
            assert extra["request_id"] == "req-123"
            assert extra["user_id"] == "user-456"
        finally:
            clear_request_context()
            
    def test_properties(self, mock_logger):
        """Test logger properties."""
        mock_logger.name = "test.logger"
        mock_logger.level = logging.INFO
        
        context_logger = ContextLogger(mock_logger)
        
        assert context_logger.name == "test.logger"
        assert context_logger.level == logging.INFO


class TestConfigureLogging:
    """Test configure_logging function."""
    
    def test_json_format(self):
        """Test JSON format configuration."""
        with patch('logging.config.dictConfig') as mock_config:
            configure_logging(format_type="json", level="DEBUG")
            
            mock_config.assert_called_once()
            config = mock_config.call_args[0][0]
            
            assert config["formatters"]["json"]["()"] == JSONFormatter
            assert config["handlers"]["console"]["formatter"] == "json"
            assert config["root"]["level"] == logging.DEBUG
            
    def test_text_format(self):
        """Test text format configuration."""
        with patch('logging.config.dictConfig') as mock_config:
            configure_logging(format_type="text", level=logging.WARNING)
            
            mock_config.assert_called_once()
            config = mock_config.call_args[0][0]
            
            assert "format" in config["formatters"]["text"]
            assert config["handlers"]["console"]["formatter"] == "text"
            assert config["root"]["level"] == logging.WARNING
            
    def test_custom_handlers(self):
        """Test custom handlers configuration."""
        custom_handlers = {
            "file": {
                "class": "logging.FileHandler",
                "filename": "test.log",
            }
        }
        
        with patch('logging.config.dictConfig') as mock_config:
            configure_logging(handlers=custom_handlers)
            
            config = mock_config.call_args[0][0]
            assert "file" in config["handlers"]
            assert config["handlers"]["file"]["filename"] == "test.log"
            
    def test_custom_loggers(self):
        """Test custom loggers configuration."""
        custom_loggers = {
            "test.logger": {
                "level": "DEBUG",
                "handlers": ["console"],
            }
        }
        
        with patch('logging.config.dictConfig') as mock_config:
            configure_logging(loggers=custom_loggers)
            
            config = mock_config.call_args[0][0]
            assert "loggers" in config
            assert "test.logger" in config["loggers"]
            
    @patch('pattern_stack.atoms.shared.logging.HAS_STRUCTLOG', True)
    def test_structlog_configuration(self):
        """Test structlog configuration when available."""
        with patch('pattern_stack.atoms.shared.logging.structlog') as mock_structlog:
            configure_logging()
            
            mock_structlog.configure.assert_called_once()


class TestGetLogger:
    """Test get_logger function."""
    
    def test_get_logger_with_name(self):
        """Test getting logger with specific name."""
        logger = get_logger("test.logger")
        
        assert isinstance(logger, ContextLogger)
        assert logger.name == "test.logger"
        
    def test_get_logger_without_name(self):
        """Test getting logger without name uses caller's module."""
        logger = get_logger()
        
        assert isinstance(logger, ContextLogger)
        # Should use current module name
        assert "__tests__" in logger.name or "test_logging" in logger.name


class TestRequestContext:
    """Test request context functions."""
    
    def test_set_request_context(self):
        """Test setting request context."""
        set_request_context(
            request_id="req-123",
            user_id="user-456",
            trace_id="trace-789"
        )
        
        assert request_id_var.get() == "req-123"
        assert user_id_var.get() == "user-456"
        assert trace_id_var.get() == "trace-789"
        
        clear_request_context()
        
    def test_clear_request_context(self):
        """Test clearing request context."""
        set_request_context(request_id="req-123")
        assert request_id_var.get() == "req-123"
        
        clear_request_context()
        assert request_id_var.get() is None
        
    def test_partial_context(self):
        """Test setting partial context."""
        set_request_context(request_id="req-123")
        
        assert request_id_var.get() == "req-123"
        assert user_id_var.get() is None
        assert trace_id_var.get() is None
        
        clear_request_context()


class TestLoggingContext:
    """Test LoggingContext context manager."""
    
    def test_context_manager(self):
        """Test context manager sets and restores context."""
        # Set initial context
        set_request_context(request_id="initial")
        
        with LoggingContext(request_id="new", user_id="user-123"):
            assert request_id_var.get() == "new"
            assert user_id_var.get() == "user-123"
            
        # Should restore initial context
        assert request_id_var.get() == "initial"
        assert user_id_var.get() is None
        
        clear_request_context()
        
    def test_nested_context_managers(self):
        """Test nested context managers."""
        with LoggingContext(request_id="outer"):
            assert request_id_var.get() == "outer"
            
            with LoggingContext(request_id="inner", user_id="user-123"):
                assert request_id_var.get() == "inner"
                assert user_id_var.get() == "user-123"
                
            # Should restore outer context
            assert request_id_var.get() == "outer"
            assert user_id_var.get() is None
            
        # Should restore initial context (None)
        assert request_id_var.get() is None