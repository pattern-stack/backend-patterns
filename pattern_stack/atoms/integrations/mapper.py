"""Entity mapper for applying sync configuration to data transformations."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pattern_stack.atoms.integrations.config import EntitySyncConfig


class EntityMapper:
    """Applies EntitySyncConfig to transform data between local and remote formats.

    Handles:
    - Field name mapping (local_field <-> remote_field)
    - Value transforms via FieldValueMapping
    - Nested field access via dot notation (e.g., "state.name")
    - Default values when fields missing

    Example:
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "title": "title",
                "state.name": "status",
                "priority": "priority",
            },
            value_mapping={
                "status": FieldValueMapping(
                    to_local={"Done": "done", "In Progress": "in_progress"},
                    default_local="todo",
                ),
            },
        )

        mapper = EntityMapper(config)

        # Remote -> Local (pull from provider)
        local_data = mapper.to_local({
            "title": "Fix bug",
            "state": {"name": "In Progress"},
            "priority": 2,
        })
        # Returns: {"title": "Fix bug", "status": "in_progress", "priority": 2}
    """

    def __init__(self, config: EntitySyncConfig) -> None:
        self.config = config
        self._reverse_field_mapping = {v: k for k, v in config.field_mapping.items()}

    def to_local(self, remote_data: dict[str, Any]) -> dict[str, Any]:
        """Transform remote (provider) data to local (domain) format."""
        result: dict[str, Any] = {}

        for remote_path, local_field in self.config.field_mapping.items():
            value = self._get_nested(remote_data, remote_path)

            if value is not None:
                # Apply value mapping if defined
                if local_field in self.config.value_mapping:
                    value = self.config.value_mapping[local_field].map_to_local(value)
                result[local_field] = value
            else:
                # Use default from value mapping if available
                if local_field in self.config.value_mapping:
                    default = self.config.value_mapping[local_field].default_local
                    if default is not None:
                        result[local_field] = default

        return result

    def to_remote(self, local_data: dict[str, Any]) -> dict[str, Any]:
        """Transform local (domain) data to remote (provider) format."""
        result: dict[str, Any] = {}

        for local_field, remote_path in self._reverse_field_mapping.items():
            if local_field not in local_data:
                continue

            value = local_data[local_field]

            # Apply value mapping if defined
            if local_field in self.config.value_mapping:
                value = self.config.value_mapping[local_field].map_to_remote(value)

            result[remote_path] = value

        return result

    def _get_nested(self, data: dict[str, Any], path: str) -> Any:
        """Get nested value by dot-separated path."""
        keys = path.split(".")
        value: Any = data

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None

        return value


def create_mapper(config: EntitySyncConfig) -> EntityMapper:
    """Factory function to create an EntityMapper from config."""
    return EntityMapper(config)
