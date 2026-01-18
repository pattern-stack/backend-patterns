"""Constants and defaults for the integrations subsystem.

All configurable values are defined here to avoid magic numbers.
Import DEFAULTS for access to default values.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class IntegrationDefaults:
    """Default values for integration configuration.

    This dataclass provides centralized constants for the entire
    integrations subsystem. Use DEFAULTS singleton for access.

    Example:
        >>> from pattern_stack.atoms.integrations.constants import DEFAULTS
        >>> job_type = DEFAULTS.JOB_TYPE_SYNC_OUTBOUND
    """

    # Job type prefixes (namespaced to avoid collision with app jobs)
    JOB_TYPE_SYNC_OUTBOUND: str = "integration.sync_outbound"
    JOB_TYPE_SYNC_INBOUND: str = "integration.sync_inbound"
    JOB_TYPE_DISCOVER_STATES: str = "integration.discover_states"
    JOB_TYPE_REFRESH_STATES: str = "integration.refresh_states"
    JOB_TYPE_CLEANUP_WEBHOOKS: str = "integration.cleanup_webhooks"

    # Timing defaults
    STATE_DISCOVERY_INTERVAL_HOURS: int = 24
    STATE_TTL_DAYS: int = 30  # Mark states inactive after this period without seeing
    WEBHOOK_EVENT_TTL_DAYS: int = 7  # Cleanup old webhook events

    # Retry defaults (can be overridden per-provider via RetryConfig)
    DEFAULT_MAX_RETRIES: int = 3
    DEFAULT_RETRY_BACKOFF: float = 2.0
    DEFAULT_INITIAL_DELAY_SECONDS: float = 1.0

    # Concurrency
    DEFAULT_SYNC_CONCURRENCY: int = 5  # Max concurrent sync jobs per provider

    # Event categories
    EVENT_CATEGORY_SYNC: str = "SYNC"


# Singleton instance for easy access
DEFAULTS = IntegrationDefaults()
