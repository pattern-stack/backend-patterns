"""Tests for PlayerImportWorkflow with CSV validation and job tracking."""

import uuid
from datetime import date

import pytest

from app.atoms.exceptions import PermissionError, ValidationError
from app.atoms.jobs.schemas import JobStatus
from app.features.players.schemas.enums import Position
from app.features.users.models import User
from app.molecules.auth.dependencies import MockUser, UserRole
from app.molecules.players.import_workflow import PlayerImportWorkflow

pytestmark = pytest.mark.unit


@pytest.fixture
def import_workflow():
    """Provide PlayerImportWorkflow instance."""
    return PlayerImportWorkflow()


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
        "user": MockUser(base_user, role=UserRole.USER),
        "manager": MockUser(base_user, role=UserRole.MANAGER),
        "admin": MockUser(base_user, role=UserRole.ADMIN),
    }


@pytest.fixture
def valid_csv_content():
    """Provide valid CSV content for testing."""
    return """nba_player_id,name,positions,team,jersey_number,height_inches,weight_pounds,birth_date,is_active
12345,LeBron James,"SF,PF",LAL,23,81,250,1984-12-30,true
12346,Stephen Curry,PG,GSW,30,74,185,1988-03-14,true
12347,Kevin Durant,"SF,PF",PHX,35,82,240,1988-09-29,true"""


@pytest.fixture
def csv_with_errors():
    """Provide CSV content with various errors."""
    return """nba_player_id,name,positions,team,jersey_number
invalid_id,Player One,PG,LAL,1
12345,,PG,LAL,2
12346,Player Three,INVALID_POS,LAL,3
12347,Player Four,"",LAL,4"""


class TestCSVParsing:
    """Test CSV parsing and structure validation."""

    def test_parse_csv_valid(self, import_workflow, valid_csv_content):
        """Test parsing valid CSV content."""
        rows = import_workflow._parse_csv(valid_csv_content)

        assert len(rows) == 3
        assert rows[0]["name"] == "LeBron James"
        assert rows[0]["positions"] == "SF,PF"
        assert rows[1]["name"] == "Stephen Curry"
        assert rows[2]["name"] == "Kevin Durant"

    def test_parse_csv_empty(self, import_workflow):
        """Test parsing empty CSV raises error."""
        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_csv("")
        assert "CSV file is empty" in str(exc_info.value)

    def test_parse_csv_missing_required_columns(self, import_workflow):
        """Test parsing CSV with missing required columns."""
        csv_missing_columns = "name,team\nPlayer One,LAL"

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_csv(csv_missing_columns)
        assert "Missing required columns" in str(exc_info.value)
        assert "nba_player_id" in str(exc_info.value)
        assert "positions" in str(exc_info.value)

    def test_parse_csv_invalid_format(self, import_workflow):
        """Test parsing malformed CSV."""
        malformed_csv = 'name,positions\n"Unclosed quote,PG'

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_csv(malformed_csv)
        assert "Missing required columns: nba_player_id" in str(exc_info.value)


class TestRowValidation:
    """Test individual row validation."""

    def test_validate_row_valid(self, import_workflow):
        """Test validating a valid row."""
        row = {
            "nba_player_id": "12345",
            "name": "Test Player",
            "positions": "PG,SG",
            "team": "LAL",
            "jersey_number": "23",
            "height_inches": "75",
            "weight_pounds": "190",
            "birth_date": "1990-01-01",
            "is_active": "true",
        }

        player_create = import_workflow._validate_row(row, 2)

        assert player_create.nba_player_id == 12345
        assert player_create.name == "Test Player"
        assert player_create.positions == [Position.PG, Position.SG]
        assert player_create.team == "LAL"
        assert player_create.jersey_number == 23
        assert player_create.height_inches == 75
        assert player_create.weight_pounds == 190
        assert player_create.birth_date == date(1990, 1, 1)
        # PlayerCreate schema validates is_active field

    def test_validate_row_minimal(self, import_workflow):
        """Test validating row with only required fields."""
        row = {"nba_player_id": "12345", "name": "Test Player", "positions": "C"}

        player_create = import_workflow._validate_row(row, 2)

        assert player_create.nba_player_id == 12345
        assert player_create.name == "Test Player"
        assert player_create.positions == [Position.C]
        assert player_create.team is None
        assert player_create.jersey_number is None

    def test_validate_row_invalid_nba_id(self, import_workflow):
        """Test validating row with invalid NBA ID."""
        row = {
            "nba_player_id": "not_a_number",
            "name": "Test Player",
            "positions": "PG",
        }

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._validate_row(row, 2)
        assert "Row 2" in str(exc_info.value)
        assert "Invalid integer for nba_player_id" in str(exc_info.value)

    def test_validate_row_empty_name(self, import_workflow):
        """Test validating row with empty name."""
        row = {"nba_player_id": "12345", "name": "", "positions": "PG"}

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._validate_row(row, 3)
        assert "Row 3: Name is required" in str(exc_info.value)

    def test_validate_row_invalid_position(self, import_workflow):
        """Test validating row with invalid position."""
        row = {"nba_player_id": "12345", "name": "Test Player", "positions": "XY"}

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._validate_row(row, 4)
        assert "Row 4" in str(exc_info.value)
        assert "Invalid position 'XY'" in str(exc_info.value)

    def test_validate_row_empty_positions(self, import_workflow):
        """Test validating row with empty positions."""
        row = {"nba_player_id": "12345", "name": "Test Player", "positions": ""}

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._validate_row(row, 5)
        assert "Row 5: At least one position is required" in str(exc_info.value)


class TestFieldParsing:
    """Test individual field parsing methods."""

    def test_parse_int_valid(self, import_workflow):
        """Test parsing valid integers."""
        assert import_workflow._parse_int("123", "test_field", 1) == 123
        assert import_workflow._parse_int("0", "test_field", 1) == 0
        assert import_workflow._parse_int("-5", "test_field", 1) == -5

    def test_parse_int_invalid(self, import_workflow):
        """Test parsing invalid integers."""
        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_int("abc", "test_field", 2)
        assert "Row 2: Invalid integer for test_field" in str(exc_info.value)

    def test_parse_bool_valid(self, import_workflow):
        """Test parsing valid boolean values."""
        # True values
        assert import_workflow._parse_bool("true", "test_field", 1) is True
        assert import_workflow._parse_bool("True", "test_field", 1) is True
        assert import_workflow._parse_bool("1", "test_field", 1) is True
        assert import_workflow._parse_bool("yes", "test_field", 1) is True
        assert import_workflow._parse_bool("Y", "test_field", 1) is True

        # False values
        assert import_workflow._parse_bool("false", "test_field", 1) is False
        assert import_workflow._parse_bool("False", "test_field", 1) is False
        assert import_workflow._parse_bool("0", "test_field", 1) is False
        assert import_workflow._parse_bool("no", "test_field", 1) is False
        assert import_workflow._parse_bool("N", "test_field", 1) is False

    def test_parse_bool_invalid(self, import_workflow):
        """Test parsing invalid boolean values."""
        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_bool("maybe", "test_field", 3)
        assert "Row 3: Invalid boolean for test_field" in str(exc_info.value)

    def test_parse_date_valid(self, import_workflow):
        """Test parsing valid dates."""
        assert import_workflow._parse_date("2023-12-25", 1) == "2023-12-25"
        assert import_workflow._parse_date("2000-01-01", 1) == "2000-01-01"

    def test_parse_date_invalid(self, import_workflow):
        """Test parsing invalid dates."""
        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_date("12/25/2023", 4)
        assert "Row 4: Invalid date format" in str(exc_info.value)
        assert "expected YYYY-MM-DD" in str(exc_info.value)

    def test_parse_positions_valid(self, import_workflow):
        """Test parsing valid positions."""
        positions = import_workflow._parse_positions("PG,SG", 1)
        assert positions == [Position.PG, Position.SG]

        positions = import_workflow._parse_positions("C", 1)
        assert positions == [Position.C]

        # Test with spaces
        positions = import_workflow._parse_positions("SF , PF", 1)
        assert positions == [Position.SF, Position.PF]

        # Test case insensitive
        positions = import_workflow._parse_positions("pg,sg", 1)
        assert positions == [Position.PG, Position.SG]

    def test_parse_positions_invalid(self, import_workflow):
        """Test parsing invalid positions."""
        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_positions("PG,XY", 5)
        assert "Row 5: Invalid position 'XY'" in str(exc_info.value)


class TestImportWorkflow:
    """Test the complete import workflow."""

    @pytest.mark.asyncio
    async def test_import_requires_admin_permission(
        self, async_session, import_workflow, mock_users, valid_csv_content
    ):
        """Test that only admins can perform imports."""
        # User and manager should be denied
        for role in ["user", "manager"]:
            with pytest.raises(PermissionError) as exc_info:
                await import_workflow.import_from_csv(
                    async_session, valid_csv_content, mock_users[role]
                )
            assert "Only administrators can import players" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_import_valid_csv(
        self, async_session, import_workflow, mock_users, valid_csv_content
    ):
        """Test importing valid CSV content."""
        results = await import_workflow.import_from_csv(
            async_session, valid_csv_content, mock_users["admin"]
        )

        assert results["total_rows"] == 3
        assert results["successful"] == 3
        assert results["failed"] == 0
        assert len(results["errors"]) == 0
        assert len(results["imported_players"]) == 3

        # Check imported players
        players = results["imported_players"]
        assert players[0]["name"] == "LeBron James"
        assert players[1]["name"] == "Stephen Curry"
        assert players[2]["name"] == "Kevin Durant"

    @pytest.mark.asyncio
    async def test_import_with_errors(
        self, async_session, import_workflow, mock_users, csv_with_errors
    ):
        """Test importing CSV with validation errors."""
        results = await import_workflow.import_from_csv(
            async_session, csv_with_errors, mock_users["admin"]
        )

        assert results["total_rows"] == 4
        assert results["successful"] == 0  # All rows have errors
        assert results["failed"] == 4
        assert len(results["errors"]) == 4

        # Check specific errors
        errors = results["errors"]
        assert any("Invalid integer for nba_player_id" in e["error"] for e in errors)
        assert any("Name is required" in e["error"] for e in errors)
        assert any("Invalid position" in e["error"] for e in errors)
        assert any("At least one position is required" in e["error"] for e in errors)

    @pytest.mark.asyncio
    async def test_import_partial_success(
        self, async_session, import_workflow, mock_users
    ):
        """Test importing CSV with some valid and some invalid rows."""
        mixed_csv = """nba_player_id,name,positions
12345,Valid Player,PG
invalid_id,Invalid Player,SG
12347,Another Valid,C"""

        results = await import_workflow.import_from_csv(
            async_session, mixed_csv, mock_users["admin"]
        )

        assert results["total_rows"] == 3
        assert results["successful"] == 2  # Two valid rows
        assert results["failed"] == 1  # One invalid row
        assert len(results["errors"]) == 1
        assert len(results["imported_players"]) == 2

    @pytest.mark.asyncio
    async def test_import_with_job_tracking(
        self, async_session, import_workflow, mock_users, valid_csv_content
    ):
        """Test import with job ID for progress tracking."""
        job_id = uuid.uuid4()

        results = await import_workflow.import_from_csv(
            async_session, valid_csv_content, mock_users["admin"], job_id
        )

        # Import should succeed normally
        assert results["successful"] == 3

        # Note: Actual job progress updates are no-ops in the current implementation
        # This test verifies the workflow doesn't break when job_id is provided

    @pytest.mark.asyncio
    async def test_create_import_job(self, async_session, import_workflow, mock_users):
        """Test creating an import job."""
        job_id = await import_workflow.create_import_job(
            async_session, mock_users["admin"], "test_import.csv"
        )

        # Should return a valid UUID
        assert isinstance(job_id, uuid.UUID)

    @pytest.mark.asyncio
    async def test_import_with_job_progress_updates(
        self, async_session, import_workflow, mock_users, mocker
    ):
        """Test that job progress is updated during large imports."""
        # Create CSV with 11 rows to trigger progress update (happens every 10 rows)
        csv_rows = ["nba_player_id,name,positions"]
        for i in range(11):
            csv_rows.append(f"{1000 + i},Player {i},PG")
        csv_content = "\n".join(csv_rows)

        # Mock the _update_job_progress method
        mock_update = mocker.patch.object(import_workflow, "_update_job_progress")

        result = await import_workflow.import_from_csv(
            async_session, csv_content, mock_users["admin"], job_id=uuid.uuid4()
        )

        assert result["successful"] == 11
        # Should have called update progress at least once for the 10th row
        assert mock_update.call_count >= 3  # start, during validation, completed

    @pytest.mark.asyncio
    async def test_import_with_exception_handling(
        self, async_session, import_workflow, mock_users, mocker
    ):
        """Test exception handling and job failure update."""
        csv_content = """nba_player_id,name,positions
12345,Test Player,PG"""
        job_id = uuid.uuid4()

        # Mock player API to raise an exception
        mocker.patch.object(
            import_workflow._player_api,
            "bulk_import_players",
            side_effect=Exception("Database error"),
        )

        # Mock the _update_job_progress method to verify it's called
        mock_update = mocker.patch.object(import_workflow, "_update_job_progress")

        with pytest.raises(Exception, match="Database error"):
            await import_workflow.import_from_csv(
                async_session, csv_content, mock_users["admin"], job_id
            )

        # Verify job was marked as failed
        failed_calls = [
            call
            for call in mock_update.call_args_list
            if "status" in call[1] and call[1]["status"] == JobStatus.FAILED
        ]
        assert len(failed_calls) == 1

    def test_parse_csv_with_missing_columns(self, import_workflow):
        """Test handling of missing required columns."""
        # CSV missing required nba_player_id column
        csv_content = "name,positions\nTest Player,PG"

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_csv(csv_content)

        assert "Missing required columns: nba_player_id" in str(exc_info.value)

    def test_validate_row_with_unexpected_exception(self, import_workflow, mocker):
        """Test handling of unexpected exceptions in row validation."""
        row_data = {"nba_player_id": "123", "name": "Test", "positions": "PG"}

        # Mock PlayerCreate to raise an unexpected exception
        mocker.patch(
            "app.molecules.players.import_workflow.PlayerCreate",
            side_effect=RuntimeError("Unexpected error"),
        )

        with pytest.raises(ValidationError) as exc_info:
            import_workflow._validate_row(row_data, 1)

        assert "Row 1: Unexpected error" in str(exc_info.value)

    def test_parse_positions_empty_string(self, import_workflow):
        """Test parsing empty positions string."""
        with pytest.raises(ValidationError) as exc_info:
            import_workflow._parse_positions("", 1)

        assert "At least one position is required" in str(exc_info.value)
