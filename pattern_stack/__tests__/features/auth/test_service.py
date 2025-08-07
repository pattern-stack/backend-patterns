"""Tests for authentication service."""

import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.auth.models import AuthToken, LoginAttempt, RefreshToken, Session
from pattern_stack.features.auth.schemas import TokenPair
from pattern_stack.features.auth.service import AuthService
from pattern_stack.testing.base import BaseServiceTest


@pytest.mark.integration
class TestAuthService(BaseServiceTest):
    """Test AuthService operations."""

    # ============================================================
    # Token Operations Tests
    # ============================================================

    async def test_create_auth_tokens_success(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_id: uuid.UUID,
        user_email: str,
    ) -> None:
        """Test successful token pair creation."""
        tokens = await auth_service.create_auth_tokens(
            db=db,
            user_id=user_id,
            email=user_email,
            session_id="test-session",
            remember_me=False,
        )

        assert isinstance(tokens, TokenPair)
        assert tokens.access_token
        assert tokens.refresh_token
        assert tokens.access_expires_at > datetime.now(UTC)
        assert tokens.refresh_expires_at > datetime.now(UTC)

        # Verify tokens were saved to database
        auth_token = await self.assert_db_object_exists(
            db, AuthToken, user_id=user_id, token_type="access"
        )
        assert auth_token.expires_at == tokens.access_expires_at

        refresh_token = await self.assert_db_object_exists(
            db, RefreshToken, user_id=user_id
        )
        assert refresh_token.expires_at == tokens.refresh_expires_at

    async def test_create_auth_tokens_with_remember_me(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_id: uuid.UUID,
        user_email: str,
    ) -> None:
        """Test token creation with remember_me flag extends refresh token lifetime."""
        tokens = await auth_service.create_auth_tokens(
            db=db,
            user_id=user_id,
            email=user_email,
            remember_me=True,
        )

        # Remember me should give 30 days for refresh token
        expected_refresh_exp = datetime.now(UTC) + timedelta(days=29)  # Allow some margin
        assert tokens.refresh_expires_at > expected_refresh_exp

    async def test_validate_token_valid(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        valid_jwt_token: str,
        auth_token_in_db: AuthToken,
    ) -> None:
        """Test validation of a valid token."""
        payload = await auth_service.validate_token(db, valid_jwt_token)

        assert payload is not None
        assert payload.sub == str(auth_token_in_db.user_id)
        assert payload.type == "access"

    async def test_validate_token_blacklisted(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        valid_jwt_token: str,
        auth_token_in_db: AuthToken,
    ) -> None:
        """Test validation fails for blacklisted token."""
        # Revoke the token
        auth_token_in_db.revoked_at = datetime.now(UTC)
        await db.commit()

        payload = await auth_service.validate_token(db, valid_jwt_token)
        assert payload is None

    async def test_validate_token_not_in_db(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        valid_jwt_token: str,
    ) -> None:
        """Test validation of token not in database."""
        # Token is valid JWT but not in DB
        payload = await auth_service.validate_token(db, valid_jwt_token)
        
        # Should still return payload since token isn't blacklisted
        assert payload is not None

    @patch("pattern_stack.features.auth.service.jwt_utils.decode_token")
    async def test_validate_token_invalid_jwt(
        self,
        mock_decode: MagicMock,
        auth_service: AuthService,
        db: AsyncSession,
    ) -> None:
        """Test validation fails for invalid JWT."""
        mock_decode.return_value = None  # Invalid token
        
        payload = await auth_service.validate_token(db, "invalid.jwt.token")
        assert payload is None

    async def test_refresh_tokens_success(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        refresh_token_in_db: RefreshToken,
        valid_refresh_token: str,
    ) -> None:
        """Test successful token refresh."""
        new_tokens = await auth_service.refresh_tokens(db, valid_refresh_token)

        assert new_tokens is not None
        assert isinstance(new_tokens, TokenPair)
        assert new_tokens.access_token
        assert new_tokens.refresh_token
        
        # Old refresh token should be marked as used
        await db.refresh(refresh_token_in_db)
        assert refresh_token_in_db.used_at is not None

    async def test_refresh_tokens_already_used(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        refresh_token_in_db: RefreshToken,
        valid_refresh_token: str,
    ) -> None:
        """Test refresh fails for already used token."""
        # Mark token as used
        refresh_token_in_db.used_at = datetime.now(UTC)
        await db.commit()

        new_tokens = await auth_service.refresh_tokens(db, valid_refresh_token)
        assert new_tokens is None

    async def test_refresh_tokens_expired(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        refresh_token_in_db: RefreshToken,
        valid_refresh_token: str,
    ) -> None:
        """Test refresh fails for expired token."""
        # Set token as expired
        refresh_token_in_db.expires_at = datetime.now(UTC) - timedelta(days=1)
        await db.commit()

        new_tokens = await auth_service.refresh_tokens(db, valid_refresh_token)
        assert new_tokens is None

    async def test_revoke_token_success(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        auth_token_in_db: AuthToken,
    ) -> None:
        """Test successful token revocation."""
        success = await auth_service.revoke_token(db, auth_token_in_db.token_jti)

        assert success is True
        
        # Verify token is revoked
        await db.refresh(auth_token_in_db)
        assert auth_token_in_db.revoked_at is not None

    async def test_revoke_token_not_found(
        self,
        auth_service: AuthService,
        db: AsyncSession,
    ) -> None:
        """Test revocation fails for non-existent token."""
        success = await auth_service.revoke_token(db, "non-existent-jti")
        assert success is False

    async def test_revoke_all_user_tokens(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> None:
        """Test revoking all tokens for a user."""
        # Create multiple tokens
        for i in range(3):
            token = AuthToken(
                token_jti=f"jti-{i}",
                user_id=user_id,
                token_type="access",
                expires_at=datetime.now(UTC) + timedelta(hours=1),
            )
            db.add(token)
        await db.commit()

        count = await auth_service.revoke_all_user_tokens(db, user_id)
        assert count == 3

    # ============================================================
    # Session Management Tests
    # ============================================================

    async def test_create_session_success(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> None:
        """Test successful session creation."""
        session = await auth_service.create_session(
            db=db,
            user_id=user_id,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            device_name="Test Device",
        )

        assert session.session_id
        assert session.user_id == user_id
        assert session.ip_address == "192.168.1.1"
        assert session.user_agent == "Mozilla/5.0"
        assert session.device_name == "Test Device"
        assert session.expires_at > datetime.now(UTC)

        # Verify saved to database
        await self.assert_db_object_exists(
            db, Session, session_id=session.session_id
        )

    async def test_validate_session_valid(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        session_in_db: Session,
    ) -> None:
        """Test validation of a valid session."""
        validated = await auth_service.validate_session(db, session_in_db.session_id)

        assert validated is not None
        assert validated.session_id == session_in_db.session_id
        
        # Last activity should be updated
        await db.refresh(session_in_db)
        assert session_in_db.last_activity > session_in_db.created_at

    async def test_validate_session_expired(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        session_in_db: Session,
    ) -> None:
        """Test validation fails for expired session."""
        # Set session as expired
        session_in_db.expires_at = datetime.now(UTC) - timedelta(hours=1)
        await db.commit()

        validated = await auth_service.validate_session(db, session_in_db.session_id)
        assert validated is None

    async def test_validate_session_not_found(
        self,
        auth_service: AuthService,
        db: AsyncSession,
    ) -> None:
        """Test validation fails for non-existent session."""
        validated = await auth_service.validate_session(db, "non-existent-session")
        assert validated is None

    async def test_terminate_session_success(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        session_in_db: Session,
    ) -> None:
        """Test successful session termination."""
        success = await auth_service.terminate_session(db, session_in_db.session_id)

        assert success is True
        
        # Session should be soft deleted
        await db.refresh(session_in_db)
        assert session_in_db.deleted_at is not None

    async def test_terminate_all_user_sessions(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> None:
        """Test terminating all sessions for a user."""
        # Create multiple sessions
        for i in range(3):
            session = Session(
                session_id=f"session-{i}",
                user_id=user_id,
                expires_at=datetime.now(UTC) + timedelta(hours=24),
                last_activity=datetime.now(UTC),
                ip_address="127.0.0.1",
            )
            db.add(session)
        await db.commit()

        count = await auth_service.terminate_all_user_sessions(db, user_id)
        assert count == 3

    async def test_terminate_all_user_sessions_except_current(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> None:
        """Test terminating all sessions except current one."""
        # Create multiple sessions
        sessions = []
        for i in range(3):
            session = Session(
                session_id=f"session-{i}",
                user_id=user_id,
                expires_at=datetime.now(UTC) + timedelta(hours=24),
                last_activity=datetime.now(UTC),
                ip_address="127.0.0.1",
            )
            db.add(session)
            sessions.append(session)
        await db.commit()

        # Keep the first session
        count = await auth_service.terminate_all_user_sessions(
            db, user_id, except_session_id="session-0"
        )
        assert count == 2

        # First session should still be active
        await db.refresh(sessions[0])
        assert sessions[0].deleted_at is None

    # ============================================================
    # Login Tracking Tests
    # ============================================================

    async def test_track_login_attempt_success(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_email: str,
    ) -> None:
        """Test tracking a successful login attempt."""
        attempt = await auth_service.track_login_attempt(
            db=db,
            email=user_email,
            success=True,
            ip_address="192.168.1.1",
            user_agent="Test Browser",
        )

        assert attempt.email == user_email.lower()
        assert attempt.success is True
        assert attempt.ip_address == "192.168.1.1"
        assert attempt.user_agent == "Test Browser"
        assert attempt.failure_reason is None

        # Verify saved to database
        await self.assert_db_object_exists(
            db, LoginAttempt, email=user_email.lower(), success=True
        )

    async def test_track_login_attempt_failure(
        self,
        auth_service: AuthService,
        db: AsyncSession,
        user_email: str,
    ) -> None:
        """Test tracking a failed login attempt."""
        attempt = await auth_service.track_login_attempt(
            db=db,
            email=user_email,
            success=False,
            ip_address="192.168.1.1",
            failure_reason="Invalid password",
        )

        assert attempt.success is False
        assert attempt.failure_reason == "Invalid password"

        # Verify saved to database
        await self.assert_db_object_exists(
            db, LoginAttempt, email=user_email.lower(), success=False
        )