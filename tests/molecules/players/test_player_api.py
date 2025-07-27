"""Tests for PlayerAPI facade with permission-based access control."""

from datetime import UTC, datetime

import pytest

from app.atoms.exceptions import NotFoundError, PermissionError
from app.features.players.schemas.input import PlayerCreate, PlayerFilter, PlayerUpdate
from app.features.players.schemas.output import PlayerResponse
from app.features.users.models import User
from app.molecules.auth.dependencies import MockUser, UserRole
from app.molecules.players.player_api import PlayerAPI
from tests.features.players.factories import PlayerFactory

pytestmark = pytest.mark.unit


@pytest.fixture
def player_api_instance():
    """Provide PlayerAPI instance."""
    return PlayerAPI()


@pytest.fixture
def mock_users():
    """Create mock users with different roles."""
    base_user = User(
        id=1,
        email="user@example.com",
        username="user",
        hashed_password="hash",
        is_active=True,
    )

    return {
        "guest": MockUser(base_user, role=UserRole.GUEST),
        "user": MockUser(base_user, role=UserRole.USER),
        "manager": MockUser(base_user, role=UserRole.MANAGER),
        "admin": MockUser(base_user, role=UserRole.ADMIN),
    }


class TestPlayerAPIFieldFiltering:
    """Test field filtering based on user roles."""

    def test_filter_player_fields_guest(self, player_api_instance, mock_users):
        """Test that guests only see basic fields."""
        player = PlayerFactory.build()
        # Add timestamps for the response model
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        player_response = PlayerResponse.model_validate(player)

        filtered = player_api_instance._filter_player_fields(
            player_response, mock_users["guest"]
        )

        # Guest should only see these fields
        expected_fields = {
            "id",
            "name",
            "team",
            "positions",
            "jersey_number",
            "is_active",
        }
        assert set(filtered.keys()) == expected_fields

        # Should not see sensitive fields
        assert "created_at" not in filtered
        assert "updated_at" not in filtered
        assert "height_inches" not in filtered
        assert "weight_pounds" not in filtered
        assert "birth_date" not in filtered

    def test_filter_player_fields_user(self, player_api_instance, mock_users):
        """Test that regular users see most fields except timestamps."""
        player = PlayerFactory.build()
        # Add timestamps for the response model
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        player_response = PlayerResponse.model_validate(player)

        filtered = player_api_instance._filter_player_fields(
            player_response, mock_users["user"]
        )

        # User should not see timestamps
        assert "created_at" not in filtered
        assert "updated_at" not in filtered

        # But should see other fields
        assert "id" in filtered
        assert "name" in filtered
        assert "height_inches" in filtered
        assert "weight_pounds" in filtered
        assert "birth_date" in filtered

    def test_filter_player_fields_manager_admin(self, player_api_instance, mock_users):
        """Test that managers and admins see all fields."""
        player = PlayerFactory.build()
        # Add timestamps for the response model
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        player_response = PlayerResponse.model_validate(player)

        # Manager sees everything
        manager_filtered = player_api_instance._filter_player_fields(
            player_response, mock_users["manager"]
        )
        assert "created_at" in manager_filtered
        assert "updated_at" in manager_filtered
        assert len(manager_filtered) == len(player_response.model_dump())

        # Admin sees everything
        admin_filtered = player_api_instance._filter_player_fields(
            player_response, mock_users["admin"]
        )
        assert "created_at" in admin_filtered
        assert "updated_at" in admin_filtered
        assert len(admin_filtered) == len(player_response.model_dump())


class TestPlayerAPIPermissions:
    """Test permission checks for different operations."""

    @pytest.mark.asyncio
    async def test_create_player_requires_manager(
        self, async_session, player_api_instance, mock_users
    ):
        """Test that only managers and admins can create players."""
        player_data = PlayerCreate(
            nba_player_id=12345, name="Test Player", positions=["PG"]
        )

        # Guest and user should be denied
        for role in ["guest", "user"]:
            with pytest.raises(PermissionError) as exc_info:
                await player_api_instance.create_player(
                    async_session, player_data, mock_users[role]
                )
            assert "Only managers and administrators can create players" in str(
                exc_info.value
            )
            assert exc_info.value.status_code == 403

        # Manager should succeed
        result = await player_api_instance.create_player(
            async_session, player_data, mock_users["manager"]
        )
        assert result["name"] == "Test Player"
        assert result["nba_player_id"] == 12345

        # Admin should also succeed
        player_data2 = PlayerCreate(
            nba_player_id=12346, name="Test Player 2", positions=["SG"]
        )
        result = await player_api_instance.create_player(
            async_session, player_data2, mock_users["admin"]
        )
        assert result["name"] == "Test Player 2"

    @pytest.mark.asyncio
    async def test_get_player_all_roles_allowed(
        self, async_session, player_api_instance, mock_users
    ):
        """Test that all roles can view players with appropriate field filtering."""
        # Create a player using factory with session
        player = PlayerFactory.build()
        # Add timestamps and save to DB
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        await async_session.commit()
        await async_session.refresh(player)

        # All roles should be able to get player
        for role_name, user in mock_users.items():
            result = await player_api_instance.get_player(
                async_session, player.id, user
            )
            assert result["id"] == player.id
            assert result["name"] == player.name

            # Check field filtering
            if role_name == "guest":
                assert "height_inches" not in result
            elif role_name == "user":
                assert "created_at" not in result
            else:  # manager/admin
                assert "created_at" in result

    @pytest.mark.asyncio
    async def test_get_player_not_found(
        self, async_session, player_api_instance, mock_users
    ):
        """Test that get_player raises NotFoundError for non-existent player."""
        with pytest.raises(NotFoundError) as exc_info:
            await player_api_instance.get_player(
                async_session, 99999, mock_users["user"]
            )
        assert "Player not found" in str(exc_info.value)
        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_update_player_requires_manager(
        self, async_session, player_api_instance, mock_users
    ):
        """Test that only managers and admins can update players."""
        # Create a player using factory with session
        player = PlayerFactory.build()
        # Add timestamps and save to DB
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        await async_session.commit()
        await async_session.refresh(player)

        update_data = PlayerUpdate(team="LAL")

        # Guest and user should be denied
        for role in ["guest", "user"]:
            with pytest.raises(PermissionError) as exc_info:
                await player_api_instance.update_player(
                    async_session, player.id, update_data, mock_users[role]
                )
            assert "Only managers and administrators can update players" in str(
                exc_info.value
            )

        # Manager should succeed
        result = await player_api_instance.update_player(
            async_session, player.id, update_data, mock_users["manager"]
        )
        assert result["team"] == "LAL"

        # Admin should also succeed
        update_data2 = PlayerUpdate(jersey_number=23)
        result = await player_api_instance.update_player(
            async_session, player.id, update_data2, mock_users["admin"]
        )
        assert result["jersey_number"] == 23

    @pytest.mark.asyncio
    async def test_deactivate_player_requires_admin(
        self, async_session, player_api_instance, mock_users
    ):
        """Test that only admins can deactivate players."""
        # Create a player using factory with session
        player = PlayerFactory.build(is_active=True)
        # Add timestamps and save to DB
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        await async_session.commit()
        await async_session.refresh(player)

        # Everyone except admin should be denied
        for role in ["guest", "user", "manager"]:
            with pytest.raises(PermissionError) as exc_info:
                await player_api_instance.deactivate_player(
                    async_session, player.id, mock_users[role]
                )
            assert "Only administrators can deactivate players" in str(exc_info.value)

        # Admin should succeed
        result = await player_api_instance.deactivate_player(
            async_session, player.id, mock_users["admin"]
        )
        assert result["is_active"] is False

    @pytest.mark.asyncio
    async def test_bulk_import_requires_admin(
        self, async_session, player_api_instance, mock_users
    ):
        """Test that only admins can bulk import players."""
        players_data = [
            PlayerCreate(nba_player_id=10001, name="Player 1", positions=["PG"]),
            PlayerCreate(nba_player_id=10002, name="Player 2", positions=["SG"]),
        ]

        # Everyone except admin should be denied
        for role in ["guest", "user", "manager"]:
            with pytest.raises(PermissionError) as exc_info:
                await player_api_instance.bulk_import_players(
                    async_session, players_data, mock_users[role]
                )
            assert "Only administrators can bulk import players" in str(exc_info.value)

        # Admin should succeed
        results = await player_api_instance.bulk_import_players(
            async_session, players_data, mock_users["admin"]
        )
        assert len(results) == 2
        assert results[0]["name"] == "Player 1"
        assert results[1]["name"] == "Player 2"


class TestPlayerAPISearch:
    """Test search functionality with field filtering."""

    @pytest.mark.asyncio
    async def test_search_players_with_filters(
        self, async_session, player_api_instance, mock_users
    ):
        """Test searching players with various filters."""
        # Create test players
        players = [
            PlayerFactory.build(
                name="LeBron James",
                team="LAL",
                positions=["SF", "PF"],
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            ),
            PlayerFactory.build(
                name="Stephen Curry",
                team="GSW",
                positions=["PG"],
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            ),
            PlayerFactory.build(
                name="Kevin Durant",
                team="PHX",
                positions=["SF"],
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            ),
        ]
        for player in players:
            async_session.add(player)
        await async_session.commit()
        for player in players:
            await async_session.refresh(player)

        # Search by name
        filters = PlayerFilter(search="LeBron")
        results = await player_api_instance.search_players(
            async_session, filters, mock_users["user"]
        )
        assert len(results) == 1
        assert results[0]["name"] == "LeBron James"

        # Search by team
        filters = PlayerFilter(team="GSW")
        results = await player_api_instance.search_players(
            async_session, filters, mock_users["user"]
        )
        assert len(results) == 1
        assert results[0]["name"] == "Stephen Curry"

        # Skip position search test due to SQLite json_contains limitation
        # In production with PostgreSQL, this would work:
        # filters = PlayerFilter(positions=["SF"])
        # results = await player_api_instance.search_players(
        #     async_session, filters, mock_users["user"]
        # )
        # assert len(results) == 2  # LeBron and Durant

        # Test field filtering for guest
        filters = PlayerFilter(limit=10)
        results = await player_api_instance.search_players(
            async_session, filters, mock_users["guest"]
        )
        assert len(results) == 3
        for result in results:
            assert "height_inches" not in result  # Guests shouldn't see this


class TestPlayerAPIValidation:
    """Test access validation methods."""

    @pytest.mark.asyncio
    async def test_validate_player_access(
        self, async_session, player_api_instance, mock_users
    ):
        """Test the validate_player_access method."""
        # Create a player using factory with session
        player = PlayerFactory.build()
        # Add timestamps and save to DB
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        await async_session.commit()
        await async_session.refresh(player)

        # Test view access - everyone should have it
        for user in mock_users.values():
            assert await player_api_instance.validate_player_access(
                async_session, player.id, user, "view"
            )

        # Test update access - only manager and admin
        assert not await player_api_instance.validate_player_access(
            async_session, player.id, mock_users["guest"], "update"
        )
        assert not await player_api_instance.validate_player_access(
            async_session, player.id, mock_users["user"], "update"
        )
        assert await player_api_instance.validate_player_access(
            async_session, player.id, mock_users["manager"], "update"
        )
        assert await player_api_instance.validate_player_access(
            async_session, player.id, mock_users["admin"], "update"
        )

        # Test delete/deactivate access - only admin
        for action in ["delete", "deactivate"]:
            assert not await player_api_instance.validate_player_access(
                async_session, player.id, mock_users["manager"], action
            )
            assert await player_api_instance.validate_player_access(
                async_session, player.id, mock_users["admin"], action
            )

        # Non-existent player should return False
        assert not await player_api_instance.validate_player_access(
            async_session, 99999, mock_users["admin"], "view"
        )

        # Unknown action should return False
        assert not await player_api_instance.validate_player_access(
            async_session, player.id, mock_users["admin"], "unknown_action"
        )

    @pytest.mark.asyncio
    async def test_get_player_by_nba_id_not_found(
        self, async_session, player_api_instance, mock_users
    ):
        """Test get_player_by_nba_id when player doesn't exist."""
        # Try to get a non-existent player by NBA ID
        with pytest.raises(NotFoundError) as exc_info:
            await player_api_instance.get_player_by_nba_id(
                async_session, 99999, mock_users["user"]
            )

        assert exc_info.value.details["resource_type"] == "player"
        assert exc_info.value.details["resource_id"] == "nba_id:99999"

    @pytest.mark.asyncio
    async def test_get_player_by_nba_id_success(
        self, async_session, player_api_instance, mock_users
    ):
        """Test successful get_player_by_nba_id."""
        # Create a player with NBA ID
        player = PlayerFactory.build(nba_player_id=12345)
        player.created_at = datetime.now(UTC)
        player.updated_at = datetime.now(UTC)
        async_session.add(player)
        await async_session.commit()

        # Get player by NBA ID
        result = await player_api_instance.get_player_by_nba_id(
            async_session, 12345, mock_users["user"]
        )

        assert result["nba_player_id"] == 12345
        assert result["name"] == player.name

    @pytest.mark.asyncio
    async def test_update_player_not_found(
        self, async_session, player_api_instance, mock_users
    ):
        """Test update_player when player doesn't exist."""
        update_data = PlayerUpdate(name="Updated Name")

        with pytest.raises(NotFoundError) as exc_info:
            await player_api_instance.update_player(
                async_session, 99999, update_data, mock_users["manager"]
            )

        assert exc_info.value.details["resource_type"] == "player"
        assert exc_info.value.details["resource_id"] == "99999"

    @pytest.mark.asyncio
    async def test_deactivate_player_not_found(
        self, async_session, player_api_instance, mock_users
    ):
        """Test deactivate_player when player doesn't exist."""
        # Mock the service to raise ValueError with "not found"
        with pytest.raises(NotFoundError) as exc_info:
            await player_api_instance.deactivate_player(
                async_session, 99999, mock_users["admin"]
            )

        assert exc_info.value.details["resource_type"] == "player"
        assert exc_info.value.details["resource_id"] == "99999"
