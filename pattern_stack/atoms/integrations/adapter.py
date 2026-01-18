"""Integration adapter base class with typed configuration.

Provides the IntegrationAdapter ABC that all provider adapters must implement.
Adapters MUST define a typed config dataclass, enforced at class definition time.

Example:
    >>> from dataclasses import dataclass
    >>> from pattern_stack.atoms.integrations.adapter import IntegrationAdapter, DiscoveredState
    >>>
    >>> @dataclass(frozen=True)
    ... class LinearAdapterConfig:
    ...     api_key: str
    ...     base_url: str = "https://api.linear.app"
    ...
    >>> class LinearAdapter(IntegrationAdapter[LinearAdapterConfig]):
    ...     config_class = LinearAdapterConfig
    ...
    ...     async def push(self, entity_type, entity_id, data) -> PushResult:
    ...         # Push to Linear API, return result with data
    ...         return PushResult(external_id="TASK-123", data={"title": "...", "status": "..."})
    ...
    ...     async def pull(self, external_id: str) -> dict:
    ...         # Pull from Linear API
    ...         return {"id": external_id}
    ...
    ...     async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
    ...         return [DiscoveredState(remote_id="1", remote_name="Done")]
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Generic, TypeVar

if TYPE_CHECKING:
    from uuid import UUID

TConfig = TypeVar("TConfig")


@dataclass(frozen=True)
class DiscoveredState:
    """State discovered from a provider.

    Represents a workflow state/status that exists in an external provider.
    Used by discover_states() to return available states for mapping.

    Attributes:
        remote_id: Provider's internal ID for the state
        remote_name: Human-readable name (e.g., "In Progress", "Done")
        remote_type: Provider's category/type for the state (optional)
    """

    remote_id: str
    remote_name: str
    remote_type: str | None = None


@dataclass
class PushResult:
    """Result of a push operation.

    Contains both the external ID and the full entity data as returned
    by the provider. This avoids needing a separate pull() after push().

    Attributes:
        external_id: Provider's ID for the entity (e.g., "TASK-123")
        data: Full entity data mapped to local field names. None if
              the provider doesn't return data on create/update.
    """

    external_id: str
    data: dict[str, Any] | None = None


class IntegrationAdapter(ABC, Generic[TConfig]):
    """Base class for all integration adapters.

    Adapters MUST define a typed config dataclass. This is enforced
    at class definition time via __init_subclass__.

    The typed config pattern provides:
    - Full type safety (mypy checks config fields)
    - Clean syntax (no lambdas or **kwargs)
    - Self-documenting API (config class shows required fields)

    Example:
        @dataclass(frozen=True)
        class JiraAdapterConfig:
            api_token: str
            base_url: str
            project_key: str

        class JiraAdapter(IntegrationAdapter[JiraAdapterConfig]):
            config_class = JiraAdapterConfig

            async def push(self, entity_type, entity_id, data) -> str:
                # Use self.config.api_token, self.config.base_url, etc.
                ...
    """

    config_class: type[TConfig]  # REQUIRED - set by subclass

    def __init__(self, config: TConfig) -> None:
        """Initialize adapter with typed config.

        Args:
            config: Instance of the adapter's config_class
        """
        self.config = config

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Enforce that concrete subclasses define config_class.

        This runs when a class inherits from IntegrationAdapter.
        Abstract subclasses are skipped (they have __abstractmethods__).
        """
        super().__init_subclass__(**kwargs)

        # Skip check for abstract subclasses
        if getattr(cls, "__abstractmethods__", None):
            return

        if not hasattr(cls, "config_class") or cls.config_class is None:
            raise TypeError(
                f"{cls.__name__} must define 'config_class' with a typed config dataclass. "
                f"Example: config_class = {cls.__name__}Config"
            )

    @property
    def provider_name(self) -> str:
        """Provider name derived from class name.

        Converts class name to lowercase provider name:
        - LinearAdapter -> linear
        - JiraAdapter -> jira
        - SalesforceAdapter -> salesforce

        Override this property if you need a custom name.
        """
        name = self.__class__.__name__
        if name.endswith("Adapter"):
            name = name[:-7]
        return name.lower()

    @abstractmethod
    async def push(
        self,
        entity_type: str,
        entity_id: UUID,
        data: dict[str, Any],
    ) -> PushResult:
        """Push entity data to the external provider.

        Called when a local entity changes and needs to sync outbound.
        Creates or updates the entity in the external system.

        Args:
            entity_type: Local entity type name (e.g., "Task", "Contact")
            entity_id: Local entity's UUID
            data: Entity data to push (field values)

        Returns:
            PushResult containing:
            - external_id: ID assigned by the provider
            - data: Full entity data mapped to local field names (if available)

        Raises:
            Any provider-specific exceptions (will be caught by sync service)
        """
        ...

    @abstractmethod
    async def pull(self, external_id: str) -> dict[str, Any]:
        """Pull entity data from the external provider.

        Called to fetch the current state of an entity from the provider.
        Used for inbound sync and conflict resolution.

        Args:
            external_id: Provider's ID for the entity

        Returns:
            Dict of entity data from the provider

        Raises:
            KeyError: If entity not found in provider
            Any provider-specific exceptions
        """
        ...

    @abstractmethod
    async def discover_states(self, entity_type: str) -> list[DiscoveredState]:
        """Discover available workflow states for an entity type.

        Called periodically to refresh the list of states available
        in the provider. Used for automatic state mapping.

        Args:
            entity_type: Remote entity type (e.g., "Issue", "Contact")

        Returns:
            List of states available in the provider for this entity type
        """
        ...

    def validate_webhook(self, payload: bytes, signature: str) -> bool:
        """Validate webhook signature.

        Default implementation returns False (webhooks not supported).
        Override in subclass to implement provider-specific validation
        (e.g., HMAC-SHA256 for most providers).

        Args:
            payload: Raw webhook payload bytes
            signature: Signature header value from the webhook request

        Returns:
            True if signature is valid, False otherwise
        """
        return False

    @abstractmethod
    def extract_webhook_id(self, payload: dict[str, Any]) -> str:
        """Extract unique webhook ID from payload for idempotency.

        Each provider has different conventions for webhook identification.
        This method MUST be implemented by each adapter to enable webhook
        deduplication. The returned ID should be unique per webhook delivery,
        allowing the router to detect and skip duplicate deliveries.

        Provider-Specific Examples:

            **Linear**::

                def extract_webhook_id(self, payload: dict) -> str:
                    # Linear includes webhookId in most events
                    if "webhookId" in payload:
                        return payload["webhookId"]
                    # Fallback: hash action + data.id for idempotency
                    action = payload.get("action", "unknown")
                    data_id = payload.get("data", {}).get("id", "")
                    return f"{action}:{data_id}"

            **Jira**::

                def extract_webhook_id(self, payload: dict) -> str:
                    # Jira uses webhookEvent + issue.id + timestamp
                    event = payload.get("webhookEvent", "unknown")
                    issue_id = payload.get("issue", {}).get("id", "")
                    timestamp = payload.get("timestamp", "")
                    return f"{event}:{issue_id}:{timestamp}"

            **GitHub**::

                def extract_webhook_id(self, payload: dict) -> str:
                    # GitHub includes delivery GUID in headers (passed to payload)
                    # If not available, use action + repo + id
                    if "delivery_id" in payload:
                        return payload["delivery_id"]
                    action = payload.get("action", "")
                    repo = payload.get("repository", {}).get("id", "")
                    return f"{action}:{repo}:{payload.get('id', '')}"

            **Salesforce**::

                def extract_webhook_id(self, payload: dict) -> str:
                    # Salesforce Platform Events use replayId
                    return str(payload.get("replayId", payload.get("Id", "")))

        Args:
            payload: Parsed webhook payload (JSON dict)

        Returns:
            Unique string identifier for this webhook delivery.
            Should be stable - same payload should return same ID.
            Recommended max length: 200 characters.

        Raises:
            KeyError: If required fields are missing from payload
            ValueError: If payload format is invalid
        """
        ...
