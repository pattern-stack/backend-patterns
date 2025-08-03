"""Example usage of the logging system."""

import asyncio
import logging
from pattern_stack.atoms.shared.logging import (
    configure_logging,
    get_logger,
    set_request_context,
    clear_request_context,
    LoggingContext,
)


async def simulate_api_request():
    """Simulate an API request with context."""
    logger = get_logger("api.users")
    
    # Set request context
    set_request_context(
        request_id="req-12345",
        user_id="user-789",
        trace_id="trace-abc123"
    )
    
    try:
        logger.info("Processing user registration request")
        
        # Simulate some work
        logger.debug("Validating user input")
        await asyncio.sleep(0.1)
        
        logger.debug("Checking if user already exists")
        await asyncio.sleep(0.1)
        
        # Simulate an error condition
        if True:  # Simulate error
            logger.warning("Email domain not in whitelist", extra={"domain": "example.com"})
        
        logger.info("User registration completed successfully", extra={
            "user_id": "user-789",
            "email": "john@example.com",
            "registration_source": "web"
        })
        
    except Exception as e:
        logger.exception("Failed to process registration")
        raise
    finally:
        clear_request_context()


async def simulate_background_task():
    """Simulate a background task."""
    logger = get_logger("tasks.cleanup")
    
    with LoggingContext(trace_id="background-task-001"):
        logger.info("Starting daily cleanup task")
        
        try:
            # Simulate cleanup work
            logger.debug("Cleaning up expired sessions")
            await asyncio.sleep(0.05)
            
            logger.debug("Removing old log files")
            await asyncio.sleep(0.05)
            
            logger.info("Cleanup task completed", extra={
                "sessions_cleaned": 42,
                "files_removed": 15,
                "duration_ms": 100
            })
            
        except Exception as e:
            logger.error("Cleanup task failed", extra={"error": str(e)})


def simulate_error_handling():
    """Demonstrate error logging."""
    logger = get_logger("services.payment")
    
    set_request_context(request_id="req-67890", user_id="user-456")
    
    try:
        logger.info("Processing payment")
        
        # Simulate nested function calls
        def validate_card():
            logger.debug("Validating credit card")
            raise ValueError("Invalid credit card number")
        
        def charge_card():
            logger.debug("Charging credit card")
            validate_card()  # This will raise an exception
            
        charge_card()
        
    except ValueError as e:
        logger.exception("Payment processing failed", extra={
            "payment_id": "pay-123",
            "amount": 99.99,
            "currency": "USD"
        })
    finally:
        clear_request_context()


def demonstrate_json_logging():
    """Demonstrate JSON structured logging."""
    print("1️⃣  JSON Structured Logging")
    print("-" * 40)
    
    # Configure JSON logging
    configure_logging(
        level=logging.DEBUG,
        format_type="json",
        include_extra=True
    )
    
    logger = get_logger("demo.json")
    
    # Basic logging
    logger.info("This is a JSON formatted log message")
    
    # With extra context
    logger.info("User action performed", extra={
        "action": "login",
        "user_id": "user-123",
        "ip_address": "192.168.1.100",
        "user_agent": "Mozilla/5.0..."
    })
    
    print()


def demonstrate_text_logging():
    """Demonstrate traditional text logging."""
    print("2️⃣  Traditional Text Logging")
    print("-" * 40)
    
    # Configure text logging
    configure_logging(
        level=logging.INFO,
        format_type="text"
    )
    
    logger = get_logger("demo.text")
    
    logger.info("This is a traditional text log message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    
    print()


def demonstrate_context_logging():
    """Demonstrate context-aware logging."""
    print("3️⃣  Context-Aware Logging")
    print("-" * 40)
    
    configure_logging(level=logging.INFO, format_type="json")
    
    logger = get_logger("demo.context")
    
    # Without context
    logger.info("Message without context")
    
    # With global context
    set_request_context(request_id="demo-123", user_id="demo-user")
    logger.info("Message with global context")
    clear_request_context()
    
    # With context manager
    with LoggingContext(request_id="ctx-456", trace_id="trace-789"):
        logger.info("Message with context manager")
        
        # Nested context
        with LoggingContext(user_id="nested-user"):
            logger.info("Message with nested context")
    
    # Context should be cleared
    logger.info("Message after context cleared")
    
    print()


async def demonstrate_async_logging():
    """Demonstrate logging in async context."""
    print("4️⃣  Async Context Logging")
    print("-" * 40)
    
    configure_logging(level=logging.INFO, format_type="json")
    
    # Run multiple async operations concurrently
    await asyncio.gather(
        simulate_api_request(),
        simulate_background_task(),
    )
    
    print()


def demonstrate_error_logging():
    """Demonstrate error and exception logging."""
    print("5️⃣  Error and Exception Logging")
    print("-" * 40)
    
    configure_logging(level=logging.DEBUG, format_type="json")
    
    simulate_error_handling()
    
    print()


def demonstrate_custom_logger_config():
    """Demonstrate custom logger configuration."""
    print("6️⃣  Custom Logger Configuration")
    print("-" * 40)
    
    # Custom configuration with multiple handlers
    custom_handlers = {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            "level": "INFO"
        },
        # In a real app, you might add file handlers:
        # "file": {
        #     "class": "logging.FileHandler",
        #     "filename": "app.log",
        #     "formatter": "json",
        #     "level": "DEBUG"
        # }
    }
    
    custom_loggers = {
        "services": {
            "level": "DEBUG",
            "handlers": ["console"],
            "propagate": False
        },
        "api": {
            "level": "INFO", 
            "handlers": ["console"],
            "propagate": False
        }
    }
    
    configure_logging(
        level=logging.INFO,
        format_type="json",
        handlers=custom_handlers,
        loggers=custom_loggers
    )
    
    # Test different loggers
    services_logger = get_logger("services.payment")
    api_logger = get_logger("api.users")
    other_logger = get_logger("other.module")
    
    services_logger.debug("This debug message should appear (services logger)")
    api_logger.debug("This debug message should NOT appear (api logger)")
    api_logger.info("This info message should appear (api logger)")
    other_logger.info("This uses root logger configuration")
    
    print()


async def main():
    """Run all logging examples."""
    print("📝 Logging System Examples")
    print("=" * 50)
    print()
    
    demonstrate_json_logging()
    demonstrate_text_logging()
    demonstrate_context_logging()
    await demonstrate_async_logging()
    demonstrate_error_logging()
    demonstrate_custom_logger_config()
    
    print("✨ All logging examples completed!")


if __name__ == "__main__":
    asyncio.run(main())