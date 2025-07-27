"""Legacy database module for backward compatibility."""

# Re-export from new location
from app.atoms.data.base import Base

__all__ = ["Base"]
