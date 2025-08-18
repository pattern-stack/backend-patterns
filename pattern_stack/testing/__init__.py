"""Pattern Stack Testing Framework.

This package provides comprehensive testing utilities for applications built with
the Pattern Stack framework. It includes base test classes, factories, fixtures,
and architecture validation tools.

Key Features:
- Base test classes for different layers (Service, API)
- Factory classes with async support
- Database fixtures with proper isolation
- Architecture validation tools
- Pytest plugins for seamless integration

Usage:
    from pattern_stack.testing import BaseServiceTest, BaseAPITest
    from pattern_stack.testing.factories import BaseFactory
    from pattern_stack.testing.fixtures import postgres_fixtures
    from pattern_stack.testing.architecture import assert_follows_atomic_architecture
"""

# Imports will be added as modules are implemented
from pattern_stack.testing.architecture import (
    AtomicArchitectureValidator,
    assert_follows_atomic_architecture,
)
from pattern_stack.testing.base import BaseAPITest, BaseServiceTest
from pattern_stack.testing.factories import (
    AsyncFactory,
    BaseFactory,
    TimestampedFactory,
)
from pattern_stack.testing.fixtures import db, shared_db
from pattern_stack.testing.patterns import TestPatternMixin, pattern_factory
from pattern_stack.testing.utils import configure_pytest_markers

__all__ = [
    "AsyncFactory",
    "AtomicArchitectureValidator",
    "BaseAPITest",
    "BaseFactory",
    "BaseServiceTest",
    "TestPatternMixin",
    "TimestampedFactory",
    "assert_follows_atomic_architecture",
    "configure_pytest_markers",
    "db",
    "pattern_factory",
    "shared_db",
]

__version__ = "0.1.0"

# Pytest plugin registration
pytest_plugins = ["pattern_stack.testing.pytest_plugin"]
