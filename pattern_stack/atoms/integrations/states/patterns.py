"""Auto-mapping patterns for state resolution.

Provides pattern-based automatic mapping from common provider state names
to canonical local state values. This enables zero-configuration state
mapping for standard workflow states.

The AUTO_MAP_PATTERNS dictionary maps local states to lists of common
provider state names that should map to them. Pattern matching is
case-insensitive and strips whitespace.
"""

# Canonical local states mapped to common provider state names
# These patterns are matched case-insensitively against provider state names
AUTO_MAP_PATTERNS: dict[str, list[str]] = {
    "draft": [
        "backlog",
        "todo",
        "open",
        "new",
        "triage",
        "unstarted",
        "not started",
        "pending",
    ],
    "active": [
        "in progress",
        "doing",
        "active",
        "started",
        "in development",
        "working",
        "wip",
    ],
    "in_review": [
        "in review",
        "review",
        "code review",
        "qa",
        "testing",
        "validation",
        "awaiting review",
    ],
    "done": [
        "done",
        "completed",
        "closed",
        "resolved",
        "finished",
        "shipped",
        "deployed",
    ],
    "cancelled": [
        "cancelled",
        "canceled",
        "won't do",
        "wontfix",
        "duplicate",
        "invalid",
        "won't fix",
    ],
}


def auto_map_state_name(remote_name: str) -> str | None:
    """Attempt to auto-map a remote state name to a local state.

    Performs case-insensitive matching against the AUTO_MAP_PATTERNS
    dictionary. Returns the matching local state or None if no match
    is found.

    Args:
        remote_name: The provider's state name (e.g., "In Progress")

    Returns:
        The matching local state (e.g., "active") or None if no match

    Example:
        >>> auto_map_state_name("In Progress")
        'active'
        >>> auto_map_state_name("Done")
        'done'
        >>> auto_map_state_name("Custom State")
        None
    """
    normalized = remote_name.lower().strip()

    for local_state, patterns in AUTO_MAP_PATTERNS.items():
        if normalized in patterns:
            return local_state

    return None


def get_local_states() -> list[str]:
    """Get all canonical local state values.

    Returns:
        List of local state names defined in AUTO_MAP_PATTERNS

    Example:
        >>> get_local_states()
        ['draft', 'active', 'in_review', 'done', 'cancelled']
    """
    return list(AUTO_MAP_PATTERNS.keys())


def get_patterns_for_state(local_state: str) -> list[str]:
    """Get all patterns that map to a given local state.

    Args:
        local_state: The local state to get patterns for

    Returns:
        List of patterns that map to the state, or empty list if unknown

    Example:
        >>> get_patterns_for_state("active")
        ['in progress', 'doing', 'active', 'started', ...]
    """
    return AUTO_MAP_PATTERNS.get(local_state, [])
