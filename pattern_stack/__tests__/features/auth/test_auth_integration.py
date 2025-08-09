"""Integration tests for complete authentication flow."""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.auth.models import LoginAttempt, RefreshToken
from pattern_stack.features.auth.service import AuthService


@pytest.mark.asyncio
@pytest.mark.integration
class TestAuthenticationFlow:
    """Test complete authentication flow including token rotation."""

    async def test_complete_auth_flow(self, db: AsyncSession) -> None:
        """Test full authentication flow from login to token refresh."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440000")
        email = "test@example.com"

        # Step 1: Create initial auth tokens
        tokens = await service.create_auth_tokens(
            db,
            user_id=user_id,
            email=email,
            session_id="test-session",
            remember_me=False,
        )

        assert tokens.access_token
        assert tokens.refresh_token
        assert tokens.access_expires_at > datetime.now(UTC)
        assert tokens.refresh_expires_at > datetime.now(UTC)

        # Step 2: Verify tokens are stored with hash
        token_hash = hashlib.sha256(tokens.refresh_token.encode()).hexdigest()
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        refresh_record = result.scalar_one()
        assert refresh_record.user_id == user_id
        assert refresh_record.generation == 0
        assert refresh_record.family_id

        # Step 3: Validate access token
        payload = await service.validate_token(db, tokens.access_token)
        assert payload
        assert payload.sub == str(user_id)
        assert payload.type == "access"

        # Step 4: Refresh tokens
        new_tokens = await service.refresh_tokens(db, tokens.refresh_token)
        assert new_tokens
        assert new_tokens.access_token != tokens.access_token
        assert new_tokens.refresh_token != tokens.refresh_token

        # Step 5: Verify old refresh token is marked as used
        await db.refresh(refresh_record)
        assert refresh_record.used_at is not None

        # Step 6: Verify new refresh token has incremented generation
        new_token_hash = hashlib.sha256(new_tokens.refresh_token.encode()).hexdigest()
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == new_token_hash)
        )
        new_refresh = result.scalar_one()
        assert new_refresh.generation == 1
        assert new_refresh.family_id == refresh_record.family_id

        # Step 7: Attempt to reuse old refresh token (should fail)
        reused = await service.refresh_tokens(db, tokens.refresh_token)
        assert reused is None

    async def test_token_rotation_tracking(self, db: AsyncSession) -> None:
        """Test that token family tracking works correctly through multiple rotations."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440001")

        # Create initial tokens
        tokens = await service.create_auth_tokens(
            db, user_id=user_id, email="rotate@example.com"
        )

        # Get initial family ID
        token_hash = hashlib.sha256(tokens.refresh_token.encode()).hexdigest()
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        initial_record = result.scalar_one()
        family_id = initial_record.family_id

        # Rotate tokens 5 times
        current_token = tokens.refresh_token
        for i in range(5):
            new_tokens = await service.refresh_tokens(db, current_token)
            assert new_tokens

            # Verify family ID is preserved
            new_hash = hashlib.sha256(new_tokens.refresh_token.encode()).hexdigest()
            result = await db.execute(
                select(RefreshToken).where(RefreshToken.token_hash == new_hash)
            )
            refresh = result.scalar_one()
            assert refresh.family_id == family_id
            assert refresh.generation == i + 1

            current_token = new_tokens.refresh_token

    async def test_concurrent_refresh_handling(self, db: AsyncSession) -> None:
        """Test that concurrent refresh attempts are handled properly."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440002")

        # Create initial tokens
        tokens = await service.create_auth_tokens(
            db, user_id=user_id, email="concurrent@example.com"
        )

        # First refresh should succeed
        new_tokens_1 = await service.refresh_tokens(db, tokens.refresh_token)
        assert new_tokens_1

        # Second refresh with same token should fail (already used)
        new_tokens_2 = await service.refresh_tokens(db, tokens.refresh_token)
        assert new_tokens_2 is None

        # But refreshing with the new token should work
        new_tokens_3 = await service.refresh_tokens(db, new_tokens_1.refresh_token)
        assert new_tokens_3


@pytest.mark.asyncio
@pytest.mark.integration
class TestSessionManagement:
    """Test session management including fixation protection."""

    async def test_session_creation_and_validation(self, db: AsyncSession) -> None:
        """Test basic session creation and validation."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440003")

        # Create session
        session = await service.create_session(
            db,
            user_id=user_id,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            device_name="Test Device",
        )

        assert session.session_id
        assert session.user_id == user_id
        assert session.expires_at > datetime.now(UTC)

        # Validate session
        validated = await service.validate_session(db, session.session_id)
        assert validated
        assert validated.id == session.id

    async def test_session_fixation_protection(self, db: AsyncSession) -> None:
        """Test session ID regeneration for fixation protection."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440004")

        # Create initial session
        session = await service.create_session(
            db,
            user_id=user_id,
            ip_address="192.168.1.1",
        )
        old_session_id = session.session_id

        # Regenerate session ID (e.g., after privilege change)
        new_session_id = await service.regenerate_session_id(
            db,
            old_session_id,
            reason="privilege_escalation",
        )

        assert new_session_id
        assert new_session_id != old_session_id

        # Old session ID should no longer work
        old_session = await service.validate_session(db, old_session_id)
        assert old_session is None

        # New session ID should work
        new_session = await service.validate_session(db, new_session_id)
        assert new_session
        assert new_session.session_id == new_session_id

    async def test_session_revocation(self, db: AsyncSession) -> None:
        """Test session revocation."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440005")

        # Create session
        session = await service.create_session(
            db,
            user_id=user_id,
            ip_address="192.168.1.1",
        )

        # Terminate session
        terminated = await service.terminate_session(db, session.session_id)
        assert terminated

        # Session should no longer be valid
        validated = await service.validate_session(db, session.session_id)
        assert validated is None


@pytest.mark.asyncio
@pytest.mark.integration
class TestAccountLockout:
    """Test account lockout mechanism."""

    async def test_lockout_after_failed_attempts(self, db: AsyncSession) -> None:
        """Test account gets locked after threshold failures."""
        service = AuthService()
        email = "lockout@example.com"

        # Track 4 failed attempts (below threshold)
        for i in range(4):
            await service.track_login_attempt(
                db,
                email=email,
                success=False,
                ip_address=f"192.168.1.{i + 1}",
                failure_reason="invalid_password",
            )

        # Should not be locked yet
        is_locked, count, _ = await service.is_account_locked(
            db, email, lockout_threshold=5
        )
        assert not is_locked
        assert count == 4

        # One more failure should trigger lockout
        await service.track_login_attempt(
            db,
            email=email,
            success=False,
            ip_address="192.168.1.5",
            failure_reason="invalid_password",
        )

        # Should now be locked
        is_locked, count, last_attempt = await service.is_account_locked(
            db, email, lockout_threshold=5
        )
        assert is_locked
        assert count == 5
        assert last_attempt

    async def test_lockout_window_expiry(self, db: AsyncSession) -> None:
        """Test that old failures outside window don't count."""
        service = AuthService()
        email = "window@example.com"

        # Create an old failure (outside window)
        old_attempt = LoginAttempt(
            email=email,
            ip_address="192.168.1.1",
            success=False,
            attempted_at=datetime.now(UTC) - timedelta(minutes=20),
            failure_reason="invalid_password",
        )
        db.add(old_attempt)

        # Create recent failures
        for i in range(3):
            await service.track_login_attempt(
                db,
                email=email,
                success=False,
                ip_address=f"192.168.1.{i + 2}",
                failure_reason="invalid_password",
            )

        # Check lockout with 15-minute window
        is_locked, count, _ = await service.is_account_locked(
            db, email, lockout_threshold=5, lockout_window_minutes=15
        )

        # Should only count the 3 recent failures
        assert not is_locked
        assert count == 3

    async def test_successful_login_doesnt_count(self, db: AsyncSession) -> None:
        """Test that successful logins don't count toward lockout."""
        service = AuthService()
        email = "mixed@example.com"

        # Mix of successful and failed attempts
        await service.track_login_attempt(
            db, email=email, success=False, ip_address="192.168.1.1"
        )
        await service.track_login_attempt(
            db, email=email, success=True, ip_address="192.168.1.2"
        )
        await service.track_login_attempt(
            db, email=email, success=False, ip_address="192.168.1.3"
        )
        await service.track_login_attempt(
            db, email=email, success=True, ip_address="192.168.1.4"
        )
        await service.track_login_attempt(
            db, email=email, success=False, ip_address="192.168.1.5"
        )

        # Should only count the failures
        is_locked, count, _ = await service.is_account_locked(
            db, email, lockout_threshold=5
        )
        assert not is_locked
        assert count == 3


@pytest.mark.asyncio
@pytest.mark.integration
class TestTokenRevocation:
    """Test token revocation mechanisms."""

    async def test_revoke_specific_token(self, db: AsyncSession) -> None:
        """Test revoking a specific token by JTI."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440006")

        # Create tokens
        tokens = await service.create_auth_tokens(
            db, user_id=user_id, email="revoke@example.com"
        )

        # Token should be valid initially
        payload = await service.validate_token(db, tokens.access_token)
        assert payload

        # Revoke the token
        revoked = await service.revoke_token(db, payload.jti)
        assert revoked

        # Token should no longer be valid
        payload = await service.validate_token(db, tokens.access_token)
        assert payload is None

    async def test_revoke_all_user_tokens(self, db: AsyncSession) -> None:
        """Test revoking all tokens for a user."""
        service = AuthService()
        user_id = uuid.UUID("550e8400-e29b-41d4-a716-446655440007")

        # Create multiple token pairs
        tokens1 = await service.create_auth_tokens(
            db, user_id=user_id, email="multi1@example.com"
        )
        tokens2 = await service.create_auth_tokens(
            db, user_id=user_id, email="multi2@example.com"
        )

        # Both should be valid
        assert await service.validate_token(db, tokens1.access_token)
        assert await service.validate_token(db, tokens2.access_token)

        # Revoke all user tokens
        count = await service.revoke_all_user_tokens(db, user_id)
        assert count == 2

        # Neither should be valid now
        assert not await service.validate_token(db, tokens1.access_token)
        assert not await service.validate_token(db, tokens2.access_token)
