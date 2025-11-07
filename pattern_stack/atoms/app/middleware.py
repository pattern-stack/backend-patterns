"""Custom middleware for Pattern Stack FastAPI applications."""

import time
import uuid
from typing import Any

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for request/response logging and request ID tracking.

    This middleware:
    - Generates unique request ID for each request
    - Stores request ID in request state
    - Logs request start with method and path
    - Logs request completion with status code and duration
    - Adds request ID to response headers (X-Request-ID)
    """

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        """Process request and add logging."""
        # Generate unique request ID
        request_id = str(uuid.uuid4())

        # Store request ID in request state for use in logs
        request.state.request_id = request_id

        # Log the request
        start_time = time.time()
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={"request_id": request_id},
        )

        # Process the request
        response = await call_next(request)

        # Calculate request duration
        duration = time.time() - start_time

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        # Log the response
        logger.info(
            f"Request completed: {request.method} {request.url.path} - "
            f"Status: {response.status_code} - Duration: {duration:.3f}s",
            extra={"request_id": request_id},
        )

        return response
