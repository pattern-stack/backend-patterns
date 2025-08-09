"""Authentication service for data operations.

Handles all auth-related data operations including token management,
session tracking, and login monitoring. This service only handles data;
actual authentication logic (password verification) is in atoms/security.
"""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.config.auth import get_cached_auth_config
from pattern_stack.atoms.security import jwt as jwt_utils
from pattern_stack.features.auth.models import (
    AuthToken,
    LoginAttempt,
    RefreshToken,
    Session,
)
from pattern_stack.features.auth.schemas import TokenPair, TokenPayload


class AuthService:
    """Service for authentication data operations.

    This service handles data operations only. Password verification
    and other security operations are handled by atoms/security.
    """

    def __init__(self) -> None:
        """Initialize the auth service."""
        self._config = get_cached_auth_config()

    @staticmethod
    def _hash_token(token: str) -> str:
        """Hash a token using SHA-256 for secure storage.

        Args:
            token: Plain text token to hash

        Returns:
            Hex-encoded SHA-256 hash of the token
        """
        return hashlib.sha256(token.encode()).hexdigest()

    # ============================================================
    # Token Operations
    # ============================================================

    async def create_auth_tokens(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        email: str,
        session_id: str | None = None,
        remember_me: bool = False,
    ) -> TokenPair:
        """Create a new access/refresh token pair.

        Args:
            db: Database session
            user_id: User UUID
            email: User email
            session_id: Optional session ID to associate
            remember_me: Whether to extend token lifetime

        Returns:
            TokenPair with access and refresh tokens

        Performance target: <10ms
        """
        # Calculate expiration times
        access_expires_delta = self._config.jwt.get_access_token_timedelta()
        refresh_expires_delta = (
            timedelta(days=30)
            if remember_me
            else self._config.jwt.get_refresh_token_timedelta()
        )

        # Create tokens using atoms/security
        access_token = jwt_utils.create_access_token(
            subject=str(user_id),
            claims={"email": email, "session_id": session_id},
            expires_delta=access_expires_delta,
        )

        refresh_token = jwt_utils.create_refresh_token(
            subject=str(user_id), expires_delta=refresh_expires_delta
        )

        # Decode tokens to get JTI and expiration
        access_payload = jwt_utils.decode_token(access_token)
        refresh_payload = jwt_utils.decode_token(refresh_token)

        if not access_payload:
            raise ValueError("Failed to decode access token")
        if not refresh_payload:
            raise ValueError("Failed to decode refresh token")

        # Store token records for blacklisting
        auth_token = AuthToken(
            token_jti=access_payload["jti"],
            user_id=user_id,
            token_type="access",
            expires_at=datetime.fromtimestamp(access_payload["exp"], UTC),
        )
        db.add(auth_token)

        refresh_record = RefreshToken(
            token_hash=self._hash_token(
                refresh_token
            ),  # Store hash instead of plaintext
            user_id=user_id,
            expires_at=datetime.fromtimestamp(refresh_payload["exp"], UTC),
            family_id=secrets.token_urlsafe(16),
            generation=0,  # First token in family
        )
        db.add(refresh_record)

        await db.commit()

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_at=auth_token.expires_at,
            refresh_expires_at=refresh_record.expires_at,
        )

    async def validate_token(self, db: AsyncSession, token: str) -> TokenPayload | None:
        """Validate a token and check blacklist.

        Args:
            db: Database session
            token: JWT token to validate

        Returns:
            TokenPayload if valid, None otherwise

        Performance target: <20ms
        """
        # Decode and validate token structure
        payload = jwt_utils.decode_token(token)
        if not payload:
            return None

        # Check if token is blacklisted using ORM
        result = await db.execute(
            select(AuthToken).where(
                and_(
                    AuthToken.token_jti == payload.get("jti"),
                    AuthToken.deleted_at.is_(None),
                )
            )
        )
        token_record = result.scalar_one_or_none()

        if token_record and token_record.revoked_at:
            return None

        # Return validated payload
        return TokenPayload(
            sub=payload["sub"],
            exp=datetime.fromtimestamp(payload["exp"], UTC),
            iat=datetime.fromtimestamp(payload["iat"], UTC),
            jti=payload["jti"],
            type=payload.get("type", "access"),
        )

    async def refresh_tokens(
        self, db: AsyncSession, refresh_token: str
    ) -> TokenPair | None:
        """Generate new token pair from refresh token.

        Args:
            db: Database session
            refresh_token: Valid refresh token

        Returns:
            New TokenPair if successful, None otherwise

        Performance target: <50ms
        """
        # Get refresh token record using ORM (lookup by hash)
        token_hash = self._hash_token(refresh_token)
        result = await db.execute(
            select(RefreshToken).where(
                and_(
                    RefreshToken.token_hash == token_hash,
                    RefreshToken.deleted_at.is_(None),
                )
            )
        )
        token_record = result.scalar_one_or_none()

        if not token_record:
            return None

        # Check if token is valid
        now = datetime.now(UTC)
        if (
            token_record.revoked_at
            or token_record.expires_at < now
            or token_record.used_at
        ):
            return None

        # Mark refresh token as used (one-time use)
        token_record.used_at = now
        await db.commit()

        # Decode to get user info
        payload = jwt_utils.decode_token(refresh_token)
        if not payload:
            return None

        # Create new token pair with same family ID for rotation tracking
        new_tokens = await self.create_auth_tokens(
            db,
            user_id=token_record.user_id,
            email=payload.get("email", ""),
            session_id=payload.get("session_id"),
        )

        # Update family ID and generation for rotation tracking using ORM (lookup by hash)
        new_token_hash = self._hash_token(new_tokens.refresh_token)
        result = await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == new_token_hash)
        )
        new_refresh = result.scalar_one_or_none()
        if new_refresh:
            new_refresh.family_id = token_record.family_id
            new_refresh.generation = token_record.generation + 1  # Increment generation
            await db.commit()

        return new_tokens

    async def revoke_token(self, db: AsyncSession, token_jti: str) -> bool:
        """Revoke a specific token by JTI.

        Args:
            db: Database session
            token_jti: JWT ID to revoke

        Returns:
            True if token was revoked, False if not found
        """
        # Get token using ORM
        result = await db.execute(
            select(AuthToken).where(
                and_(AuthToken.token_jti == token_jti, AuthToken.deleted_at.is_(None))
            )
        )
        token = result.scalar_one_or_none()

        if not token or token.revoked_at:
            return False

        token.revoked_at = datetime.now(UTC)
        await db.commit()
        return True

    async def revoke_all_user_tokens(self, db: AsyncSession, user_id: uuid.UUID) -> int:
        """Revoke all tokens for a user.

        Args:
            db: Database session
            user_id: User UUID

        Returns:
            Number of tokens revoked
        """
        now = datetime.now(UTC)

        # Use ORM update with returning to count affected rows
        result = await db.execute(
            update(AuthToken)
            .where(
                and_(
                    AuthToken.user_id == user_id,
                    AuthToken.revoked_at.is_(None),
                    AuthToken.expires_at > now,
                    AuthToken.deleted_at.is_(None),
                )
            )
            .values(revoked_at=now)
            .returning(AuthToken.id)
        )
        await db.commit()
        return len(result.all())

    # ============================================================
    # Session Management
    # ============================================================

    async def create_session(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        ip_address: str,
        user_agent: str | None = None,
        device_name: str | None = None,
    ) -> Session:
        """Create a new user session.

        Args:
            db: Database session
            user_id: User UUID
            ip_address: Client IP address
            user_agent: Optional user agent string
            device_name: Optional friendly device name

        Returns:
            Created session record
        """
        session_id = secrets.token_urlsafe(32)
        expires_at = datetime.now(UTC) + self._config.session.get_session_timedelta()

        session = Session(
            session_id=session_id,
            user_id=user_id,
            expires_at=expires_at,
            last_activity=datetime.now(UTC),
            ip_address=ip_address,
            user_agent=user_agent,
            device_name=device_name,
        )

        db.add(session)
        await db.commit()
        await db.refresh(session)

        return session

    async def regenerate_session_id(
        self,
        db: AsyncSession,
        session_id: str,
        reason: str = "privilege_change",
    ) -> str | None:
        """Regenerate session ID for security (prevents session fixation).

        Should be called when:
        - User privileges change (role/permission updates)
        - After successful authentication
        - After password change

        Args:
            db: Database session
            session_id: Current session ID
            reason: Reason for regeneration (for audit logging)

        Returns:
            New session ID if successful, None if session not found
        """
        # Find existing session
        result = await db.execute(
            select(Session).where(
                and_(
                    Session.session_id == session_id,
                    Session.deleted_at.is_(None),
                )
            )
        )
        session = result.scalar_one_or_none()

        if not session:
            return None

        # Generate new session ID
        new_session_id = secrets.token_urlsafe(32)

        # Update session with new ID
        session.session_id = new_session_id
        session.last_activity = datetime.now(UTC)

        await db.commit()

        return new_session_id

    async def validate_session(
        self, db: AsyncSession, session_id: str
    ) -> Session | None:
        """Validate and return a session if active.

        Args:
            db: Database session
            session_id: Session identifier

        Returns:
            Session if valid and active, None otherwise

        Performance target: <20ms
        """
        # Get session using ORM
        result = await db.execute(
            select(Session).where(
                and_(Session.session_id == session_id, Session.deleted_at.is_(None))
            )
        )
        session = result.scalar_one_or_none()

        if not session:
            return None

        # Check if session is expired
        now = datetime.now(UTC)
        if session.expires_at < now:
            return None

        # Update last activity
        session.last_activity = now
        await db.commit()

        return session

    async def terminate_session(self, db: AsyncSession, session_id: str) -> bool:
        """Terminate a specific session.

        Args:
            db: Database session
            session_id: Session to terminate

        Returns:
            True if terminated, False if not found
        """
        # Get session using ORM
        result = await db.execute(
            select(Session).where(
                and_(Session.session_id == session_id, Session.deleted_at.is_(None))
            )
        )
        session = result.scalar_one_or_none()

        if not session:
            return False

        session.soft_delete()
        await db.commit()
        return True

    async def terminate_all_user_sessions(
        self, db: AsyncSession, user_id: uuid.UUID, except_session_id: str | None = None
    ) -> int:
        """Terminate all sessions for a user.

        Args:
            db: Database session
            user_id: User UUID
            except_session_id: Optional session to keep active

        Returns:
            Number of sessions terminated
        """
        now = datetime.now(UTC)

        conditions = [
            Session.user_id == user_id,
            Session.deleted_at.is_(None),
            Session.expires_at > now,
        ]

        if except_session_id:
            conditions.append(Session.session_id != except_session_id)

        # Use ORM update with returning
        result = await db.execute(
            update(Session)
            .where(and_(*conditions))
            .values(deleted_at=now)
            .returning(Session.id)
        )
        await db.commit()
        return len(result.all())

    # ============================================================
    # Login Tracking & Lockout
    # ============================================================

    async def track_login_attempt(
        self,
        db: AsyncSession,
        email: str,
        success: bool,
        ip_address: str,
        user_agent: str | None = None,
        failure_reason: str | None = None,
    ) -> LoginAttempt:
        """Record a login attempt.

        Args:
            db: Database session
            email: Email used for login
            success: Whether login was successful
            ip_address: Client IP address
            user_agent: Optional user agent
            failure_reason: Optional reason for failure

        Returns:
            Created login attempt record
        """
        attempt = LoginAttempt(
            email=email.lower(),
            ip_address=ip_address,
            success=success,
            attempted_at=datetime.now(UTC),
            user_agent=user_agent,
            failure_reason=failure_reason if not success else None,
        )

        db.add(attempt)
        await db.commit()
        await db.refresh(attempt)

        return attempt

    async def is_account_locked(
        self,
        db: AsyncSession,
        email: str,
        lockout_threshold: int = 5,
        lockout_window_minutes: int = 15,
    ) -> tuple[bool, int, datetime | None]:
        """Check if account is locked due to failed login attempts.

        Uses optimized single query to get both count and last attempt time.

        Args:
            db: Database session
            email: Email to check
            lockout_threshold: Number of failures to trigger lockout
            lockout_window_minutes: Time window to count failures

        Returns:
            Tuple of (is_locked, failure_count, last_attempt_time)
        """
        from sqlalchemy import func

        # Calculate cutoff time
        cutoff_time = datetime.now(UTC) - timedelta(minutes=lockout_window_minutes)

        # Single query to get failure count and last attempt time
        result = await db.execute(
            select(
                func.count(LoginAttempt.id).label("failure_count"),
                func.max(LoginAttempt.attempted_at).label("last_attempt"),
            ).where(
                and_(
                    LoginAttempt.email == email.lower(),
                    LoginAttempt.attempted_at > cutoff_time,
                    LoginAttempt.success == False,  # noqa: E712
                )
            )
        )

        row = result.one()
        failure_count = row.failure_count or 0
        last_attempt = row.last_attempt

        is_locked = failure_count >= lockout_threshold

        return is_locked, failure_count, last_attempt
