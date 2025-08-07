"""Tests for authentication models."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.auth.models import AuthToken, LoginAttempt, RefreshToken, Session
from pattern_stack.testing.base import BaseServiceTest


@pytest.mark.integration
class TestAuthToken(BaseServiceTest):
    """Test AuthToken model."""

    async def test_create_auth_token(self, db: AsyncSession) -> None:
        """Test creating an AuthToken."""
        user_id = uuid.uuid4()
        token = AuthToken(
            token_jti="test-jti-123",
            user_id=user_id,
            token_type="access",
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        
        db.add(token)
        await db.commit()
        await db.refresh(token)

        assert token.id is not None
        assert token.token_jti == "test-jti-123"
        assert token.user_id == user_id
        assert token.token_type == "access"
        assert token.expires_at > datetime.now(UTC)
        assert token.revoked_at is None
        assert token.created_at is not None
        assert token.updated_at is not None

    async def test_auth_token_soft_delete(self, db: AsyncSession) -> None:
        """Test soft deleting an AuthToken."""
        token = AuthToken(
            token_jti="test-jti-456",
            user_id=uuid.uuid4(),
            token_type="access",
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        
        db.add(token)
        await db.commit()

        # Soft delete
        token.soft_delete()
        await db.commit()
        await db.refresh(token)

        assert token.deleted_at is not None
        assert token.deleted_at <= datetime.now(UTC)

    async def test_auth_token_revocation(self, db: AsyncSession) -> None:
        """Test revoking an AuthToken."""
        token = AuthToken(
            token_jti="test-jti-789",
            user_id=uuid.uuid4(),
            token_type="refresh",
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        
        db.add(token)
        await db.commit()

        # Revoke token
        token.revoked_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(token)

        assert token.revoked_at is not None
        assert token.revoked_at <= datetime.now(UTC)


@pytest.mark.integration
class TestSession(BaseServiceTest):
    """Test Session model."""

    async def test_create_session(self, db: AsyncSession) -> None:
        """Test creating a Session."""
        user_id = uuid.uuid4()
        session = Session(
            session_id="test-session-123",
            user_id=user_id,
            expires_at=datetime.now(UTC) + timedelta(hours=24),
            last_activity=datetime.now(UTC),
            ip_address="192.168.1.1",
            user_agent="Test Browser/1.0",
            device_name="Test Device",
        )
        
        db.add(session)
        await db.commit()
        await db.refresh(session)

        assert session.id is not None
        assert session.session_id == "test-session-123"
        assert session.user_id == user_id
        assert session.expires_at > datetime.now(UTC)
        assert session.ip_address == "192.168.1.1"
        assert session.user_agent == "Test Browser/1.0"
        assert session.device_name == "Test Device"

    async def test_session_activity_update(self, db: AsyncSession) -> None:
        """Test updating session last activity."""
        session = Session(
            session_id="test-session-456",
            user_id=uuid.uuid4(),
            expires_at=datetime.now(UTC) + timedelta(hours=24),
            last_activity=datetime.now(UTC) - timedelta(minutes=30),
            ip_address="127.0.0.1",
        )
        
        db.add(session)
        await db.commit()

        # Update last activity
        new_activity = datetime.now(UTC)
        session.last_activity = new_activity
        await db.commit()
        await db.refresh(session)

        assert session.last_activity >= new_activity

    async def test_session_soft_delete(self, db: AsyncSession) -> None:
        """Test soft deleting a Session."""
        session = Session(
            session_id="test-session-789",
            user_id=uuid.uuid4(),
            expires_at=datetime.now(UTC) + timedelta(hours=24),
            last_activity=datetime.now(UTC),
            ip_address="127.0.0.1",
        )
        
        db.add(session)
        await db.commit()

        # Soft delete
        session.soft_delete()
        await db.commit()
        await db.refresh(session)

        assert session.deleted_at is not None


@pytest.mark.integration
class TestLoginAttempt(BaseServiceTest):
    """Test LoginAttempt model."""

    async def test_create_successful_login_attempt(self, db: AsyncSession) -> None:
        """Test creating a successful login attempt."""
        attempt = LoginAttempt(
            email="test@example.com",
            ip_address="192.168.1.1",
            success=True,
            attempted_at=datetime.now(UTC),
            user_agent="Test Browser",
        )
        
        db.add(attempt)
        await db.commit()
        await db.refresh(attempt)

        assert attempt.id is not None
        assert attempt.email == "test@example.com"
        assert attempt.ip_address == "192.168.1.1"
        assert attempt.success is True
        assert attempt.failure_reason is None
        assert attempt.user_agent == "Test Browser"

    async def test_create_failed_login_attempt(self, db: AsyncSession) -> None:
        """Test creating a failed login attempt."""
        attempt = LoginAttempt(
            email="test@example.com",
            ip_address="192.168.1.1",
            success=False,
            attempted_at=datetime.now(UTC),
            failure_reason="Invalid password",
        )
        
        db.add(attempt)
        await db.commit()
        await db.refresh(attempt)

        assert attempt.success is False
        assert attempt.failure_reason == "Invalid password"

    async def test_login_attempt_soft_delete(self, db: AsyncSession) -> None:
        """Test soft deleting a LoginAttempt."""
        attempt = LoginAttempt(
            email="test@example.com",
            ip_address="127.0.0.1",
            success=True,
            attempted_at=datetime.now(UTC),
        )
        
        db.add(attempt)
        await db.commit()

        # Soft delete
        attempt.soft_delete()
        await db.commit()
        await db.refresh(attempt)

        assert attempt.deleted_at is not None


@pytest.mark.integration
class TestRefreshToken(BaseServiceTest):
    """Test RefreshToken model."""

    async def test_create_refresh_token(self, db: AsyncSession) -> None:
        """Test creating a RefreshToken."""
        user_id = uuid.uuid4()
        token = RefreshToken(
            token="refresh.jwt.token",
            user_id=user_id,
            expires_at=datetime.now(UTC) + timedelta(days=7),
            family_id="family-123",
        )
        
        db.add(token)
        await db.commit()
        await db.refresh(token)

        assert token.id is not None
        assert token.token == "refresh.jwt.token"
        assert token.user_id == user_id
        assert token.expires_at > datetime.now(UTC)
        assert token.family_id == "family-123"
        assert token.used_at is None
        assert token.revoked_at is None

    async def test_refresh_token_mark_used(self, db: AsyncSession) -> None:
        """Test marking a RefreshToken as used."""
        token = RefreshToken(
            token="refresh.jwt.token.2",
            user_id=uuid.uuid4(),
            expires_at=datetime.now(UTC) + timedelta(days=7),
            family_id="family-456",
        )
        
        db.add(token)
        await db.commit()

        # Mark as used
        token.used_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(token)

        assert token.used_at is not None
        assert token.used_at <= datetime.now(UTC)

    async def test_refresh_token_revocation(self, db: AsyncSession) -> None:
        """Test revoking a RefreshToken."""
        token = RefreshToken(
            token="refresh.jwt.token.3",
            user_id=uuid.uuid4(),
            expires_at=datetime.now(UTC) + timedelta(days=7),
            family_id="family-789",
        )
        
        db.add(token)
        await db.commit()

        # Revoke token
        token.revoked_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(token)

        assert token.revoked_at is not None

    async def test_refresh_token_soft_delete(self, db: AsyncSession) -> None:
        """Test soft deleting a RefreshToken."""
        token = RefreshToken(
            token="refresh.jwt.token.4",
            user_id=uuid.uuid4(),
            expires_at=datetime.now(UTC) + timedelta(days=7),
            family_id="family-000",
        )
        
        db.add(token)
        await db.commit()

        # Soft delete
        token.soft_delete()
        await db.commit()
        await db.refresh(token)

        assert token.deleted_at is not None