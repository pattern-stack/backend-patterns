"""Legacy database module for backward compatibility."""

# Re-export from new location
from pattern_stack.atoms.data.base import Base

__all__ = ["Base"]
