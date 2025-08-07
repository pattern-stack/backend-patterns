"""Performance benchmarks for authentication service."""

import asyncio
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.features.auth.models import AuthToken, RefreshToken, Session
from pattern_stack.features.auth.service import AuthService


@pytest.mark.benchmark(group="auth_critical_path")
class TestAuthCriticalPathBenchmarks:
    """Benchmark critical authentication operations."""

    @pytest.mark.asyncio
    async def test_validate_token_performance(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Token validation should complete in <20ms.
        
        This is the most critical operation as it's called on every
        authenticated request.
        """
        service = AuthService()
        user_id = uuid.uuid4()
        
        # Create a valid token
        from pattern_stack.atoms.security import jwt as jwt_utils
        
        token = jwt_utils.create_access_token(
            subject=str(user_id),
            claims={"email": "test@example.com"},
            expires_delta=timedelta(minutes=30),
        )
        
        # Store token in DB for blacklist check
        payload = jwt_utils.decode_token(token)
        if payload:
            auth_token = AuthToken(
                token_jti=payload["jti"],
                user_id=user_id,
                token_type="access",
                expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            )
            db.add(auth_token)
            await db.commit()
        
        async def validate_operation() -> Any:
            return await service.validate_token(db, token)
        
        result = await benchmark(validate_operation)
        assert result is not None
        assert result.sub == str(user_id)

    @pytest.mark.asyncio
    async def test_create_tokens_performance(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Token creation should complete in <10ms.
        
        This operation is called on every login and needs to be fast
        to provide good user experience.
        """
        service = AuthService()
        user_id = uuid.uuid4()
        
        async def create_tokens_operation() -> Any:
            return await service.create_auth_tokens(
                db=db,
                user_id=user_id,
                email="test@example.com",
                session_id="test-session",
                remember_me=False,
            )
        
        result = await benchmark(create_tokens_operation)
        assert result.access_token
        assert result.refresh_token

    @pytest.mark.asyncio
    async def test_refresh_tokens_performance(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Token refresh should complete in <50ms.
        
        This operation is less frequent but still needs to be
        responsive for seamless user experience.
        """
        service = AuthService()
        user_id = uuid.uuid4()
        
        # Create initial tokens
        from pattern_stack.atoms.security import jwt as jwt_utils
        
        refresh_token = jwt_utils.create_refresh_token(
            subject=str(user_id),
            expires_delta=timedelta(days=7),
        )
        
        # Store refresh token in DB
        payload = jwt_utils.decode_token(refresh_token)
        if payload:
            refresh_record = RefreshToken(
                token=refresh_token,
                user_id=user_id,
                expires_at=datetime.fromtimestamp(payload["exp"], UTC),
                family_id="family-test",
            )
            db.add(refresh_record)
            await db.commit()
        
        async def refresh_operation() -> Any:
            return await service.refresh_tokens(db, refresh_token)
        
        result = await benchmark(refresh_operation)
        # First refresh should succeed
        if result:
            assert result.access_token
            assert result.refresh_token


@pytest.mark.benchmark(group="auth_session_operations")
class TestAuthSessionBenchmarks:
    """Benchmark session management operations."""

    @pytest.mark.asyncio
    async def test_validate_session_performance(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Session validation should complete in <20ms.
        
        This is called frequently for session-based authentication
        and needs to be fast.
        """
        service = AuthService()
        user_id = uuid.uuid4()
        
        # Create a session
        session = Session(
            session_id="test-session-perf",
            user_id=user_id,
            expires_at=datetime.now(UTC) + timedelta(hours=24),
            last_activity=datetime.now(UTC),
            ip_address="127.0.0.1",
        )
        db.add(session)
        await db.commit()
        
        async def validate_session_operation() -> Any:
            return await service.validate_session(db, "test-session-perf")
        
        result = await benchmark(validate_session_operation)
        assert result is not None
        assert result.session_id == "test-session-perf"

    @pytest.mark.asyncio
    async def test_create_session_performance(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Session creation should be fast for good login experience."""
        service = AuthService()
        user_id = uuid.uuid4()
        
        async def create_session_operation() -> Any:
            return await service.create_session(
                db=db,
                user_id=user_id,
                ip_address="192.168.1.1",
                user_agent="Test Browser",
                device_name="Test Device",
            )
        
        result = await benchmark(create_session_operation)
        assert result.session_id
        assert result.user_id == user_id


@pytest.mark.benchmark(group="auth_concurrent")
class TestAuthConcurrentBenchmarks:
    """Benchmark concurrent authentication operations."""

    @pytest.mark.asyncio
    async def test_concurrent_token_validation(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Test performance of concurrent token validations.
        
        Simulates multiple simultaneous API requests with authentication.
        """
        service = AuthService()
        user_id = uuid.uuid4()
        
        # Create a valid token
        from pattern_stack.atoms.security import jwt as jwt_utils
        
        token = jwt_utils.create_access_token(
            subject=str(user_id),
            claims={"email": "test@example.com"},
            expires_delta=timedelta(minutes=30),
        )
        
        # Store token in DB
        payload = jwt_utils.decode_token(token)
        if payload:
            auth_token = AuthToken(
                token_jti=payload["jti"],
                user_id=user_id,
                token_type="access",
                expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            )
            db.add(auth_token)
            await db.commit()
        
        async def concurrent_validations() -> int:
            """Validate token 100 times concurrently."""
            tasks = [
                service.validate_token(db, token)
                for _ in range(100)
            ]
            results = await asyncio.gather(*tasks)
            return sum(1 for r in results if r is not None)
        
        result = await benchmark(concurrent_validations)
        assert result == 100  # All validations should succeed

    @pytest.mark.asyncio
    async def test_concurrent_session_validation(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Test performance of concurrent session validations."""
        service = AuthService()
        user_id = uuid.uuid4()
        
        # Create multiple sessions
        sessions = []
        for i in range(10):
            session = Session(
                session_id=f"concurrent-session-{i}",
                user_id=user_id,
                expires_at=datetime.now(UTC) + timedelta(hours=24),
                last_activity=datetime.now(UTC),
                ip_address="127.0.0.1",
            )
            db.add(session)
            sessions.append(session)
        await db.commit()
        
        async def concurrent_session_validations() -> int:
            """Validate multiple sessions concurrently."""
            tasks = []
            for i in range(10):
                # Each session validated 10 times
                for _ in range(10):
                    tasks.append(
                        service.validate_session(db, f"concurrent-session-{i}")
                    )
            results = await asyncio.gather(*tasks)
            return sum(1 for r in results if r is not None)
        
        result = await benchmark(concurrent_session_validations)
        assert result == 100  # All validations should succeed


class TestAuthPerformanceRegression:
    """Test for performance regressions against established baselines."""

    @pytest.mark.asyncio
    async def test_auth_critical_operations_meet_requirements(
        self, db: AsyncSession
    ) -> None:
        """Verify that critical auth operations meet performance requirements."""
        service = AuthService()
        user_id = uuid.uuid4()
        
        # Test token validation speed (<20ms requirement)
        from pattern_stack.atoms.security import jwt as jwt_utils
        
        token = jwt_utils.create_access_token(
            subject=str(user_id),
            claims={"email": "test@example.com"},
            expires_delta=timedelta(minutes=30),
        )
        
        start_time = time.time()
        result = await service.validate_token(db, token)
        validation_time = time.time() - start_time
        
        assert validation_time < 0.020, (
            f"Token validation took {validation_time:.3f}s, should be < 0.020s"
        )
        
        # Test token creation speed (<10ms requirement)
        start_time = time.time()
        tokens = await service.create_auth_tokens(
            db=db,
            user_id=user_id,
            email="test@example.com",
        )
        creation_time = time.time() - start_time
        
        assert creation_time < 0.010, (
            f"Token creation took {creation_time:.3f}s, should be < 0.010s"
        )
        assert tokens.access_token
        
        # Test session validation speed (<20ms requirement)
        session = await service.create_session(
            db=db,
            user_id=user_id,
            ip_address="127.0.0.1",
        )
        
        start_time = time.time()
        validated = await service.validate_session(db, session.session_id)
        session_validation_time = time.time() - start_time
        
        assert session_validation_time < 0.020, (
            f"Session validation took {session_validation_time:.3f}s, should be < 0.020s"
        )
        assert validated is not None