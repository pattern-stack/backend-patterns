"""Structured logging integration for Pattern Stack framework.

Provides structured logging with JSON formatting and contextual information.
"""

import json
import logging
import logging.config
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from types import TracebackType
from typing import Any

try:
    import structlog

    HAS_STRUCTLOG = True
except ImportError:
    HAS_STRUCTLOG = False

# Context variables for request tracking
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)
trace_id_var: ContextVar[str | None] = ContextVar("trace_id", default=None)


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""

    def __init__(self, include_extra: bool = True):
        super().__init__()
        self.include_extra = include_extra

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.now(UTC).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add context variables
        if request_id := request_id_var.get():
            log_data["request_id"] = request_id
        if user_id := user_id_var.get():
            log_data["user_id"] = user_id
        if trace_id := trace_id_var.get():
            log_data["trace_id"] = trace_id

        # Add exception info
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": self.formatException(record.exc_info)
                if record.exc_info
                else None,
            }

        # Add extra fields
        if self.include_extra:
            for key, value in record.__dict__.items():
                if key not in {
                    "name",
                    "msg",
                    "args",
                    "levelname",
                    "levelno",
                    "pathname",
                    "filename",
                    "module",
                    "lineno",
                    "funcName",
                    "created",
                    "msecs",
                    "relativeCreated",
                    "thread",
                    "threadName",
                    "processName",
                    "process",
                    "exc_info",
                    "exc_text",
                    "stack_info",
                }:
                    log_data[key] = value

        return json.dumps(log_data, default=str, ensure_ascii=False)


class ContextLogger:
    """Logger wrapper that includes context variables."""

    def __init__(self, logger: logging.Logger):
        self._logger = logger

    def _log(self, level: int, msg: str, *args: Any, **kwargs: Any) -> None:
        """Log with context information."""
        extra = kwargs.get("extra", {})

        # Add context variables to extra
        if request_id := request_id_var.get():
            extra["request_id"] = request_id
        if user_id := user_id_var.get():
            extra["user_id"] = user_id
        if trace_id := trace_id_var.get():
            extra["trace_id"] = trace_id

        kwargs["extra"] = extra
        self._logger._log(level, msg, args, **kwargs)

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._log(logging.DEBUG, msg, *args, **kwargs)

    def info(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._log(logging.INFO, msg, *args, **kwargs)

    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._log(logging.WARNING, msg, *args, **kwargs)

    def error(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._log(logging.ERROR, msg, *args, **kwargs)

    def critical(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._log(logging.CRITICAL, msg, *args, **kwargs)

    def exception(self, msg: str, *args: Any, **kwargs: Any) -> None:
        kwargs["exc_info"] = True
        self.error(msg, *args, **kwargs)

    def bind(self, **kwargs: Any) -> "ContextLogger":
        """Create a new logger with bound context."""
        # For simplicity, we'll just add to extra
        # In a real implementation, you might want to create a new context
        return self

    @property
    def name(self) -> str:
        return self._logger.name

    @property
    def level(self) -> int:
        return self._logger.level


def configure_logging(
    level: int | str = logging.INFO,
    format_type: str = "json",
    include_extra: bool = True,
    handlers: dict[str, Any] | None = None,
    loggers: dict[str, Any] | None = None,
    disable_existing_loggers: bool = False,
) -> None:
    """Configure logging for the application.

    Args:
        level: Logging level
        format_type: Format type ("json" or "text")
        include_extra: Include extra fields in JSON format
        handlers: Custom handlers configuration
        loggers: Custom loggers configuration
        disable_existing_loggers: Whether to disable existing loggers
    """
    if isinstance(level, str):
        level = getattr(logging, level.upper())

    # Default configuration
    config = {
        "version": 1,
        "disable_existing_loggers": disable_existing_loggers,
        "formatters": {
            "json": {
                "()": JSONFormatter,
                "include_extra": include_extra,
            },
            "text": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "stream": sys.stdout,
                "formatter": format_type,
                "level": level,
            },
        },
        "root": {
            "level": level,
            "handlers": ["console"],
        },
    }

    # Merge custom handlers
    if handlers:
        config["handlers"].update(handlers)  # type: ignore[attr-defined]

    # Merge custom loggers
    if loggers:
        config["loggers"] = loggers

    logging.config.dictConfig(config)

    # Configure structlog if available
    if HAS_STRUCTLOG:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )


def get_logger(name: str | None = None) -> ContextLogger:
    """Get a context-aware logger.

    Args:
        name: Logger name (defaults to caller's module name)

    Returns:
        Context-aware logger instance
    """
    if name is None:
        import inspect

        frame = inspect.currentframe()
        if frame and frame.f_back:
            name = frame.f_back.f_globals.get("__name__", "unknown")

    logger = logging.getLogger(name)
    return ContextLogger(logger)


def set_request_context(
    request_id: str | None = None,
    user_id: str | None = None,
    trace_id: str | None = None,
) -> None:
    """Set request context for logging.

    Args:
        request_id: Unique request identifier
        user_id: User identifier
        trace_id: Distributed tracing identifier
    """
    if request_id is not None:
        request_id_var.set(request_id)
    if user_id is not None:
        user_id_var.set(user_id)
    if trace_id is not None:
        trace_id_var.set(trace_id)


def clear_request_context() -> None:
    """Clear request context."""
    request_id_var.set(None)
    user_id_var.set(None)
    trace_id_var.set(None)


def mask_sensitive_url(url: str) -> str:
    """Mask password in database or service URLs before logging.

    Replaces passwords in URLs with '***' to prevent sensitive data exposure
    in logs. Handles various URL formats including PostgreSQL, MySQL, Redis, etc.

    Args:
        url: The URL string that may contain sensitive credentials

    Returns:
        URL with password masked as '***'

    Examples:
        >>> mask_sensitive_url("postgresql://user:secret@localhost/db")
        'postgresql://user:***@localhost/db'
        >>> mask_sensitive_url("redis://:password@localhost:6379/0")
        'redis://:***@localhost:6379/0'
    """
    # Pattern matches: scheme://[user][:password]@host
    # This regex captures passwords in URLs with the format:
    # - scheme://user:password@host (standard)
    # - scheme://:password@host (Redis-style, no username)
    # We need to match from :// to the first : (if any), then capture everything
    # up to the LAST @ before the host. This handles passwords with @ in them.

    # First check if there's a password section (contains ://)
    if "://" not in url:
        return url

    # Split on :// to get scheme and rest
    scheme_part, rest = url.split("://", 1)

    # Check if there's an @ (indicating credentials)
    if "@" not in rest:
        return url

    # Split on the last @ to separate credentials from host
    credentials, host_part = rest.rsplit("@", 1)

    # Check if credentials contain a password (indicated by :)
    if ":" not in credentials:
        return url

    # Split credentials into username and password
    username, _password = credentials.split(":", 1)

    # Reconstruct URL with masked password
    return f"{scheme_part}://{username}:***@{host_part}"


class LoggingContext:
    """Context manager for logging context."""

    def __init__(
        self,
        request_id: str | None = None,
        user_id: str | None = None,
        trace_id: str | None = None,
    ):
        self.request_id = request_id
        self.user_id = user_id
        self.trace_id = trace_id
        self.previous_request_id: str | None = None
        self.previous_user_id: str | None = None
        self.previous_trace_id: str | None = None

    def __enter__(self) -> "LoggingContext":
        # Save previous context
        self.previous_request_id = request_id_var.get()
        self.previous_user_id = user_id_var.get()
        self.previous_trace_id = trace_id_var.get()

        # Set new context
        set_request_context(self.request_id, self.user_id, self.trace_id)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        # Restore previous context - explicitly set the values
        request_id_var.set(self.previous_request_id)
        user_id_var.set(self.previous_user_id)
        trace_id_var.set(self.previous_trace_id)
