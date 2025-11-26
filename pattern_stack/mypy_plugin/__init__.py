"""Pattern Stack mypy plugin for Field type inference.

This plugin enables proper type checking for Pattern Stack's Field abstraction,
transforming Field[T] class attributes to T instance attributes and
InstrumentedAttribute[T] for class-level access.

Usage:
    Add to pyproject.toml:

    [tool.mypy]
    plugins = ["pattern_stack.mypy_plugin"]
"""

from mypy.plugin import Plugin

from pattern_stack.mypy_plugin.plugin import PatternStackPlugin


def plugin(version: str) -> type[Plugin]:
    """Entry point for mypy plugin system.

    Args:
        version: mypy version string (ignored for compatibility)

    Returns:
        PatternStackPlugin class for mypy to instantiate
    """
    return PatternStackPlugin


__all__ = ["PatternStackPlugin", "plugin"]
