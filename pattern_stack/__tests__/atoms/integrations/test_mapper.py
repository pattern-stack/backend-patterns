"""Tests for EntityMapper class."""

import pytest

from pattern_stack.atoms.integrations.config import EntitySyncConfig, FieldValueMapping
from pattern_stack.atoms.integrations.mapper import EntityMapper, create_mapper


class TestEntityMapper:
    """Tests for EntityMapper class."""

    def test_to_local_simple_field_mapping(self) -> None:
        """Test basic field name mapping from remote to local."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "title": "title",
                "description": "body",
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_local({"title": "Fix bug", "description": "Details here"})

        assert result == {"title": "Fix bug", "body": "Details here"}

    def test_to_local_nested_field_access(self) -> None:
        """Test nested field access via dot notation."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "state.name": "status",
                "assignee.name": "assigned_to",
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_local(
            {
                "state": {"name": "In Progress", "id": "123"},
                "assignee": {"name": "John", "id": "456"},
            }
        )

        assert result == {"status": "In Progress", "assigned_to": "John"}

    def test_to_local_with_value_mapping(self) -> None:
        """Test value transformation during local mapping."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "priority": "priority",
                "state.name": "status",
            },
            value_mapping={
                "priority": FieldValueMapping(
                    to_local={0: "none", 1: "urgent", 2: "high"},
                    default_local="none",
                ),
                "status": FieldValueMapping(
                    to_local={"Done": "done", "In Progress": "in_progress"},
                    default_local="todo",
                ),
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_local(
            {
                "priority": 1,
                "state": {"name": "In Progress"},
            }
        )

        assert result == {"priority": "urgent", "status": "in_progress"}

    def test_to_local_missing_field_skipped(self) -> None:
        """Test that missing remote fields are skipped."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "title": "title",
                "description": "body",
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_local({"title": "Fix bug"})  # No description

        assert result == {"title": "Fix bug"}
        assert "body" not in result

    def test_to_local_missing_field_uses_default(self) -> None:
        """Test that missing fields use default from value mapping."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "priority": "priority",
            },
            value_mapping={
                "priority": FieldValueMapping(
                    to_local={1: "urgent"},
                    default_local="none",
                ),
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_local({})  # No priority

        assert result == {"priority": "none"}

    def test_to_local_nested_field_missing(self) -> None:
        """Test that missing nested fields are handled gracefully."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "state.name": "status",
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_local({})  # No state

        assert result == {}

    def test_to_remote_simple_field_mapping(self) -> None:
        """Test basic field name mapping from local to remote."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "title": "title",
                "description": "body",
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_remote({"title": "Fix bug", "body": "Details here"})

        assert result == {"title": "Fix bug", "description": "Details here"}

    def test_to_remote_with_value_mapping(self) -> None:
        """Test value transformation during remote mapping."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "priority": "priority",
            },
            value_mapping={
                "priority": FieldValueMapping(
                    to_local={0: "none", 1: "urgent", 2: "high"},
                    default_remote=0,
                ),
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_remote({"priority": "urgent"})

        assert result == {"priority": 1}

    def test_to_remote_missing_field_skipped(self) -> None:
        """Test that missing local fields are skipped."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "title": "title",
                "description": "body",
            },
        )
        mapper = EntityMapper(config)

        result = mapper.to_remote({"title": "Fix bug"})  # No body

        assert result == {"title": "Fix bug"}
        assert "description" not in result

    def test_to_remote_with_nested_path(self) -> None:
        """Test that nested paths in field_mapping work for remote output."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "state.name": "status",
            },
        )
        mapper = EntityMapper(config)

        # Note: to_remote produces flat keys for nested paths
        result = mapper.to_remote({"status": "done"})

        assert result == {"state.name": "done"}

    def test_roundtrip_mapping(self) -> None:
        """Test that data survives a round-trip transformation."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "title": "title",
                "priority": "priority",
            },
            value_mapping={
                "priority": FieldValueMapping(
                    to_local={0: "none", 1: "urgent", 2: "high"},
                ),
            },
        )
        mapper = EntityMapper(config)

        remote_data = {"title": "Fix bug", "priority": 1}
        local_data = mapper.to_local(remote_data)

        assert local_data == {"title": "Fix bug", "priority": "urgent"}

        # Round-trip back to remote
        result = mapper.to_remote(local_data)

        assert result == {"title": "Fix bug", "priority": 1}


class TestCreateMapper:
    """Tests for create_mapper factory function."""

    def test_creates_entity_mapper(self) -> None:
        """Test that create_mapper returns an EntityMapper instance."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={"title": "title"},
        )

        mapper = create_mapper(config)

        assert isinstance(mapper, EntityMapper)
        assert mapper.config is config

    def test_mapper_is_functional(self) -> None:
        """Test that created mapper works correctly."""
        config = EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={"title": "name"},
        )

        mapper = create_mapper(config)
        result = mapper.to_local({"title": "Test"})

        assert result == {"name": "Test"}


class TestEntityMapperLinearIntegration:
    """Integration-style tests simulating Linear sync scenarios."""

    @pytest.fixture
    def linear_issue_config(self) -> EntitySyncConfig:
        """Create a realistic Linear issue sync configuration."""
        return EntitySyncConfig(
            remote_entity="Issue",
            field_mapping={
                "title": "title",
                "description": "description",
                "priority": "priority",
                "state.name": "status",
                "assignee.name": "assigned_to",
            },
            value_mapping={
                "priority": FieldValueMapping(
                    to_local={0: "none", 1: "urgent", 2: "high", 3: "medium", 4: "low"},
                    default_local="none",
                    default_remote=0,
                ),
                "status": FieldValueMapping(
                    to_local={
                        "Backlog": "todo",
                        "Todo": "todo",
                        "In Progress": "in_progress",
                        "In Review": "in_progress",
                        "Done": "done",
                        "Cancelled": "done",
                    },
                    to_remote={
                        "todo": "Backlog",
                        "in_progress": "In Progress",
                        "done": "Done",
                    },
                    default_local="todo",
                    default_remote="Backlog",
                ),
            },
        )

    def test_pull_linear_issue(self, linear_issue_config: EntitySyncConfig) -> None:
        """Test transforming a Linear issue to local format."""
        mapper = EntityMapper(linear_issue_config)

        linear_data = {
            "title": "Fix authentication bug",
            "description": "Users can't log in",
            "priority": 1,
            "state": {"name": "In Progress", "id": "state-123"},
            "assignee": {"name": "Alice", "id": "user-456"},
        }

        result = mapper.to_local(linear_data)

        assert result == {
            "title": "Fix authentication bug",
            "description": "Users can't log in",
            "priority": "urgent",
            "status": "in_progress",
            "assigned_to": "Alice",
        }

    def test_push_local_issue(self, linear_issue_config: EntitySyncConfig) -> None:
        """Test transforming a local issue to Linear format."""
        mapper = EntityMapper(linear_issue_config)

        local_data = {
            "title": "Add new feature",
            "description": "Implement dark mode",
            "priority": "high",
            "status": "todo",
        }

        result = mapper.to_remote(local_data)

        assert result == {
            "title": "Add new feature",
            "description": "Implement dark mode",
            "priority": 2,
            "state.name": "Backlog",
        }

    def test_pull_with_unknown_status(
        self, linear_issue_config: EntitySyncConfig
    ) -> None:
        """Test that unknown statuses fall back to default."""
        mapper = EntityMapper(linear_issue_config)

        linear_data = {
            "title": "Test",
            "state": {"name": "Unknown State"},
        }

        result = mapper.to_local(linear_data)

        assert result["status"] == "todo"  # default_local

    def test_push_with_unknown_priority(
        self, linear_issue_config: EntitySyncConfig
    ) -> None:
        """Test that unknown priorities fall back to default."""
        mapper = EntityMapper(linear_issue_config)

        local_data = {
            "title": "Test",
            "priority": "critical",  # Not in mapping
        }

        result = mapper.to_remote(local_data)

        assert result["priority"] == 0  # default_remote
