"""Entity layer for the molecules architecture level.

Entities compose services from the features layer to create domain objects
with business logic and behavior. They handle multi-service orchestration
and domain-specific operations.
"""

from pattern_stack.molecules.entities.user import UserEntity

__all__ = ["UserEntity"]
