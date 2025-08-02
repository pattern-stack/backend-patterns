"""Type definitions for ID safety and domain types.

This module provides NewType definitions for entity IDs to prevent ID mix-ups
and ensure type safety throughout the application.

Example usage:
    >>> from uuid import uuid4
    >>> from pattern_stack.atoms.models.types import UserId, PlayerId

    >>> user_id = UserId(uuid4())
    >>> player_id = PlayerId(uuid4())

    # This would be caught by type checkers:
    # some_function_expecting_user_id(player_id)  # Type error!

    # This is correct:
    # some_function_expecting_user_id(user_id)  # OK
"""

from typing import NewType
from uuid import UUID

# Internal entity IDs (all UUIDs)
UserId = NewType("UserId", UUID)
"""Unique identifier for a user in the system.

Example:
    >>> from uuid import uuid4
    >>> user_id = UserId(uuid4())
"""

PlayerId = NewType("PlayerId", UUID)
"""Unique identifier for a player in the system.

Example:
    >>> from uuid import uuid4
    >>> player_id = PlayerId(uuid4())
"""

TeamId = NewType("TeamId", UUID)
"""Unique identifier for a team in the system.

Example:
    >>> from uuid import uuid4
    >>> team_id = TeamId(uuid4())
"""

LeagueId = NewType("LeagueId", UUID)
"""Unique identifier for a league in the system.

Example:
    >>> from uuid import uuid4
    >>> league_id = LeagueId(uuid4())
"""

GameId = NewType("GameId", UUID)
"""Unique identifier for a game in the system.

Example:
    >>> from uuid import uuid4
    >>> game_id = GameId(uuid4())
"""

RosterSlotId = NewType("RosterSlotId", UUID)
"""Unique identifier for a roster slot in the system.

Example:
    >>> from uuid import uuid4
    >>> roster_slot_id = RosterSlotId(uuid4())
"""

SeasonId = NewType("SeasonId", UUID)
"""Unique identifier for a season in the system.

Example:
    >>> from uuid import uuid4
    >>> season_id = SeasonId(uuid4())
"""

ContestId = NewType("ContestId", UUID)
"""Unique identifier for a contest in the system.

Example:
    >>> from uuid import uuid4
    >>> contest_id = ContestId(uuid4())
"""

EntryId = NewType("EntryId", UUID)
"""Unique identifier for a contest entry in the system.

Example:
    >>> from uuid import uuid4
    >>> entry_id = EntryId(uuid4())
"""

RosterId = NewType("RosterId", UUID)
"""Unique identifier for a roster in the system.

Example:
    >>> from uuid import uuid4
    >>> roster_id = RosterId(uuid4())
"""

TransactionId = NewType("TransactionId", UUID)
"""Unique identifier for a transaction in the system.

Example:
    >>> from uuid import uuid4
    >>> transaction_id = TransactionId(uuid4())
"""

# External system IDs (different types)
NBAPlayerId = NewType("NBAPlayerId", int)
"""NBA's official player ID (integer format).

Example:
    >>> nba_player_id = NBAPlayerId(2544)  # LeBron James
"""

NBAGameId = NewType("NBAGameId", str)
"""NBA's official game ID (string format).

Example:
    >>> nba_game_id = NBAGameId("0022300001")
"""

NBATeamId = NewType("NBATeamId", int)
"""NBA's official team ID (integer format).

Example:
    >>> nba_team_id = NBATeamId(1610612747)  # Los Angeles Lakers
"""

# Event/stats types
EventId = NewType("EventId", UUID)
"""Unique identifier for a game event in the system.

Example:
    >>> from uuid import uuid4
    >>> event_id = EventId(uuid4())
"""

StatId = NewType("StatId", UUID)
"""Unique identifier for a stat record in the system.

Example:
    >>> from uuid import uuid4
    >>> stat_id = StatId(uuid4())
"""
