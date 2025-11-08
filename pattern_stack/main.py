"""Main entry point for Pattern Stack.

This module provides backward compatibility and a default app instance.
For new code, import directly from pattern_stack.atoms.app.

Exports:
    - create_app: Factory function for creating FastAPI applications
    - lifespan: Application lifecycle context manager
    - app: Default application instance
"""

from pattern_stack.atoms.app.factory import create_app
from pattern_stack.atoms.app.lifecycle import lifespan

__all__ = [
    "app",
    "create_app",
    "lifespan",
]

# Create default app instance for uvicorn pattern_stack.main:app
app = create_app()
