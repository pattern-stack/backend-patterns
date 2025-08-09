"""Shared fixtures for auth feature tests."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.security import jwt as jwt_utils
from pattern_stack.features.auth.models import (
    AuthToken,
    LoginAttempt,
    RefreshToken,
    Session,
)
from pattern_stack.features.auth.service import AuthService

# Import database fixtures to make them available in this test module
from pattern_stack.testing.fixtures.database import (  # noqa: F401
    async_engine,
    database_url,
    db,
    postgres_container,
)


@pytest.fixture
def auth_service() -> AuthService:
    """Provide an AuthService instance."""
    return AuthService()


@pytest.fixture
def user_id() -> uuid.UUID:
    """Provide a test user UUID."""
    return uuid.uuid4()


@pytest.fixture
def user_email() -> str:
    """Provide a test user email."""
    return "test@example.com"


@pytest.fixture
def valid_jwt_token(user_id: uuid.UUID, user_email: str) -> str:
    """Create a valid JWT access token."""
    return jwt_utils.create_access_token(
        subject=str(user_id),
        claims={"email": user_email},
        expires_delta=timedelta(minutes=30),
    )


@pytest.fixture
def expired_jwt_token(user_id: uuid.UUID, user_email: str) -> str:
    """Create an expired JWT access token."""
    return jwt_utils.create_access_token(
        subject=str(user_id),
        claims={"email": user_email},
        expires_delta=timedelta(minutes=-30),  # Expired 30 minutes ago
    )


@pytest.fixture
def valid_refresh_token(user_id: uuid.UUID) -> str:
    """Create a valid refresh token."""
    return jwt_utils.create_refresh_token(
        subject=str(user_id),
        expires_delta=timedelta(days=7),
    )


@pytest.fixture
def session_id() -> str:
    """Provide a test session ID."""
    return secrets.token_urlsafe(32)


@pytest.fixture
async def auth_token_in_db(
    db: AsyncSession,  # noqa: F811
    user_id: uuid.UUID,
    valid_jwt_token: str,
) -> AuthToken:
    """Create an AuthToken record in the database."""
    payload = jwt_utils.decode_token(valid_jwt_token)
    if not payload:
        raise ValueError("Failed to decode token")

    token = AuthToken(
        token_jti=payload["jti"],
        user_id=user_id,
        token_type="access",
        expires_at=datetime.fromtimestamp(payload["exp"], UTC),
    )
    db.add(token)
    await db.commit()
    await db.refresh(token)
    return token


@pytest.fixture
async def refresh_token_in_db(
    db: AsyncSession,  # noqa: F811
    user_id: uuid.UUID,
    valid_refresh_token: str,
) -> RefreshToken:
    """Create a RefreshToken record in the database."""
    payload = jwt_utils.decode_token(valid_refresh_token)
    if not payload:
        raise ValueError("Failed to decode token")

    token = RefreshToken(
        token_hash=hashlib.sha256(valid_refresh_token.encode()).hexdigest(),
        user_id=user_id,
        expires_at=datetime.fromtimestamp(payload["exp"], UTC),
        family_id=secrets.token_urlsafe(16),
        generation=0,
    )
    db.add(token)
    await db.commit()
    await db.refresh(token)
    return token


@pytest.fixture
async def session_in_db(
    db: AsyncSession,  # noqa: F811
    user_id: uuid.UUID,
    session_id: str,
) -> Session:
    """Create a Session record in the database."""
    session = Session(
        session_id=session_id,
        user_id=user_id,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        last_activity=datetime.now(UTC),
        ip_address="127.0.0.1",
        user_agent="Test Browser",
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@pytest.fixture
async def login_attempt_in_db(db: AsyncSession, user_email: str) -> LoginAttempt:  # noqa: F811
    """Create a LoginAttempt record in the database."""
    attempt = LoginAttempt(
        email=user_email.lower(),
        ip_address="127.0.0.1",
        success=True,
        attempted_at=datetime.now(UTC),
        user_agent="Test Browser",
    )
    db.add(attempt)
    await db.commit()
    await db.refresh(attempt)
    return attempt
