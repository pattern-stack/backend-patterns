"""Domain enumerations for FantasyHoops.

This module provides base enumerations for basketball positions, roster slots,
game statuses, and event types using StrEnum for database compatibility.

Example usage:
    >>> from pattern_stack.atoms.models.enums import BasePosition, GameStatus

    >>> position = BasePosition.PG
    >>> print(position)  # "PG"
    >>> print(position.value)  # "PG"

    >>> status = GameStatus.IN_PROGRESS
    >>> print(status)  # "in_progress"
"""

from enum import StrEnum


class BasePosition(StrEnum):
    """Base basketball positions.

    These are the five traditional basketball positions used
    throughout the NBA and fantasy basketball.
    """

    PG = "PG"  # Point Guard
    SG = "SG"  # Shooting Guard
    SF = "SF"  # Small Forward
    PF = "PF"  # Power Forward
    C = "C"  # Center


class BaseRosterSlot(StrEnum):
    """Roster slot types for fantasy lineups.

    Includes both single positions and flexible slot types
    that allow multiple position eligibility.
    """

    # Single positions
    PG = "PG"  # Point Guard
    SG = "SG"  # Shooting Guard
    SF = "SF"  # Small Forward
    PF = "PF"  # Power Forward
    C = "C"  # Center

    # Flex positions
    G = "G"  # Guard (PG/SG eligible)
    F = "F"  # Forward (SF/PF eligible)
    UTIL = "UTIL"  # Utility (any position eligible)
    BENCH = "BENCH"  # Bench slot (not in starting lineup)


class GameStatus(StrEnum):
    """Status values for NBA games.

    Tracks the current state of a game from scheduling
    through completion.
    """

    SCHEDULED = "scheduled"  # Game is scheduled but not started
    IN_PROGRESS = "in_progress"  # Game is currently being played
    FINAL = "final"  # Game has ended normally
    POSTPONED = "postponed"  # Game has been postponed


class EventType(StrEnum):
    """Types of basketball events that can occur during a game.

    Used for tracking play-by-play data and calculating
    fantasy points based on player actions.
    """

    SHOT_MADE = "shot.made"  # Successful field goal attempt
    SHOT_MISSED = "shot.missed"  # Missed field goal attempt
    REBOUND = "rebound"  # Defensive or offensive rebound
    ASSIST = "assist"  # Assist on a made shot
    STEAL = "steal"  # Defensive steal
    BLOCK = "block"  # Blocked shot
    TURNOVER = "turnover"  # Turnover (lost possession)
    FOUL = "foul"  # Personal or technical foul


class ContestType(StrEnum):
    """Types of fantasy contests available.

    Defines the different contest formats that users
    can participate in.
    """

    DAILY = "daily"  # Single-day contest
    WEEKLY = "weekly"  # Week-long contest
    SEASON_LONG = "season_long"  # Full season contest
    TOURNAMENT = "tournament"  # Multi-round elimination


class TransactionType(StrEnum):
    """Types of roster transactions.

    Tracks the different ways a user can modify
    their fantasy roster.
    """

    ADD = "add"  # Add a player to roster
    DROP = "drop"  # Remove a player from roster
    TRADE = "trade"  # Trade players with another user
    WAIVER = "waiver"  # Claim player off waivers


class SeasonType(StrEnum):
    """NBA season types.

    Distinguishes between different parts of the
    NBA calendar year.
    """

    PRESEASON = "preseason"  # Pre-season games
    REGULAR = "regular"  # Regular season games
    PLAYOFFS = "playoffs"  # Playoff games
    SUMMER_LEAGUE = "summer_league"  # Summer league games


class UserRole(StrEnum):
    """User roles for access control.

    Defines the different permission levels that users
    can have in the system.
    """

    PUBLIC = "public"  # Unauthenticated users
    AUTHENTICATED = "authenticated"  # Logged-in users
    PREMIUM = "premium"  # Users with premium subscription
    ADMIN = "admin"  # System administrators
