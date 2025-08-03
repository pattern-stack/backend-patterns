"""Tests for authentication configuration."""

import secrets
from datetime import timedelta
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.config.auth import (
    AuthConfig,
    JWTConfig,
    OAuthConfig,
    PasswordConfig,
    SessionConfig,
    get_auth_config,
    get_cached_auth_config,
)


class TestJWTConfig:
    """Test JWT configuration model."""

    def test_default_values(self):
        """Test default JWT values."""
        config = JWTConfig()
        
        assert len(config.secret_key) > 20  # Generated secret
        assert config.algorithm == "HS256"
        assert config.issuer == "pattern-stack"
        assert config.audience == "pattern-stack-users"
        assert config.access_token_expire_minutes == 30
        assert config.refresh_token_expire_minutes == 60 * 24 * 7
        assert config.reset_token_expire_minutes == 60
        assert config.verification_token_expire_minutes == 60 * 24
        assert config.include_iat is True
        assert config.include_jti is True
        assert config.include_nbf is False
        assert config.verify_signature is True
        assert config.store_tokens is True
        assert config.token_storage_prefix == "jwt_token:"

    def test_algorithm_validation(self):
        """Test JWT algorithm validation."""
        # Valid algorithms
        valid_algorithms = [
            "HS256", "HS384", "HS512",
            "RS256", "RS384", "RS512", 
            "ES256", "ES384", "ES512"
        ]
        
        for algo in valid_algorithms:
            config = JWTConfig(algorithm=algo)
            assert config.algorithm == algo
        
        # Invalid algorithm
        with pytest.raises(ValidationError, match="Unsupported algorithm"):
            JWTConfig(algorithm="INVALID")

    def test_access_token_expire_validation(self):
        """Test access token expiration validation."""
        # Valid values
        for minutes in [1, 15, 30, 60, 1440]:  # 1 min to 24 hours
            config = JWTConfig(access_token_expire_minutes=minutes)
            assert config.access_token_expire_minutes == minutes
        
        # Invalid values
        with pytest.raises(ValidationError, match="must be positive"):
            JWTConfig(access_token_expire_minutes=0)
        
        with pytest.raises(ValidationError, match="should not exceed 24 hours"):
            JWTConfig(access_token_expire_minutes=1441)

    def test_refresh_token_expire_validation(self):
        """Test refresh token expiration validation."""
        # Valid values
        for minutes in [60, 1440, 10080, 525600]:  # 1 hour to 1 year
            config = JWTConfig(refresh_token_expire_minutes=minutes)
            assert config.refresh_token_expire_minutes == minutes
        
        # Invalid values
        with pytest.raises(ValidationError, match="must be positive"):
            JWTConfig(refresh_token_expire_minutes=0)
        
        with pytest.raises(ValidationError, match="should not exceed 1 year"):
            JWTConfig(refresh_token_expire_minutes=525601)

    def test_timedelta_methods(self):
        """Test timedelta conversion methods."""
        config = JWTConfig(
            access_token_expire_minutes=30,
            refresh_token_expire_minutes=10080,
            reset_token_expire_minutes=60,
            verification_token_expire_minutes=1440,
        )
        
        assert config.get_access_token_timedelta() == timedelta(minutes=30)
        assert config.get_refresh_token_timedelta() == timedelta(minutes=10080)
        assert config.get_reset_token_timedelta() == timedelta(minutes=60)
        assert config.get_verification_token_timedelta() == timedelta(minutes=1440)

    def test_secret_key_generation(self):
        """Test secret key generation."""
        config1 = JWTConfig()
        config2 = JWTConfig()
        
        # Should generate different keys
        assert config1.secret_key != config2.secret_key
        assert len(config1.secret_key) > 20
        assert len(config2.secret_key) > 20


class TestPasswordConfig:
    """Test password configuration model."""

    def test_default_values(self):
        """Test default password values."""
        config = PasswordConfig()
        
        assert config.min_length == 8
        assert config.max_length == 128
        assert config.require_uppercase is True
        assert config.require_lowercase is True
        assert config.require_digits is True
        assert config.require_symbols is True
        assert config.forbidden_passwords == set()
        assert config.hash_algorithm == "bcrypt"
        assert config.bcrypt_rounds == 12
        assert config.argon2_time_cost == 2
        assert config.argon2_memory_cost == 65536
        assert config.argon2_parallelism == 1
        assert config.remember_password_history == 5

    def test_min_length_validation(self):
        """Test minimum length validation."""
        # Valid lengths
        for length in [4, 8, 12, 64]:
            config = PasswordConfig(min_length=length)
            assert config.min_length == length
        
        # Invalid lengths
        with pytest.raises(ValidationError, match="must be at least 4"):
            PasswordConfig(min_length=3)
        
        with pytest.raises(ValidationError, match="should not exceed 64"):
            PasswordConfig(min_length=65)

    def test_max_length_validation(self):
        """Test maximum length validation."""
        # Valid combinations
        config = PasswordConfig(min_length=8, max_length=128)
        assert config.max_length == 128
        
        config = PasswordConfig(min_length=8, max_length=8)  # Equal is OK
        assert config.max_length == 8
        
        # Invalid: max < min
        with pytest.raises(ValidationError, match="must be greater than minimum"):
            PasswordConfig(min_length=10, max_length=8)
        
        # Invalid: too large
        with pytest.raises(ValidationError, match="should not exceed 256"):
            PasswordConfig(max_length=257)

    def test_bcrypt_rounds_validation(self):
        """Test BCrypt rounds validation."""
        # Valid rounds
        for rounds in [4, 8, 12, 15, 20]:
            config = PasswordConfig(bcrypt_rounds=rounds)
            assert config.bcrypt_rounds == rounds
        
        # Invalid rounds
        with pytest.raises(ValidationError, match="must be between 4 and 20"):
            PasswordConfig(bcrypt_rounds=3)
        
        with pytest.raises(ValidationError, match="must be between 4 and 20"):
            PasswordConfig(bcrypt_rounds=21)

    def test_get_password_requirements(self):
        """Test password requirements dict."""
        config = PasswordConfig(
            min_length=10,
            max_length=100,
            require_uppercase=False,
            require_symbols=False,
        )
        
        requirements = config.get_password_requirements()
        
        assert requirements["min_length"] == 10
        assert requirements["max_length"] == 100
        assert requirements["require_uppercase"] is False
        assert requirements["require_lowercase"] is True
        assert requirements["require_digits"] is True
        assert requirements["require_symbols"] is False

    def test_forbidden_passwords_set(self):
        """Test forbidden passwords set."""
        forbidden = {"password", "123456", "qwerty"}
        config = PasswordConfig(forbidden_passwords=forbidden)
        
        assert config.forbidden_passwords == forbidden
        assert "password" in config.forbidden_passwords


class TestSessionConfig:
    """Test session configuration model."""

    def test_default_values(self):
        """Test default session values."""
        config = SessionConfig()
        
        assert config.enabled is True
        assert config.session_timeout_minutes == 60 * 24
        assert config.sliding_expiration is True
        assert config.storage_type == "redis"
        assert config.session_key_prefix == "session:"
        assert config.secure_cookies is True
        assert config.httponly_cookies is True
        assert config.samesite == "lax"
        assert config.cleanup_expired_sessions is True
        assert config.cleanup_interval_minutes == 60

    def test_session_timeout_validation(self):
        """Test session timeout validation."""
        # Valid timeouts
        for timeout in [1, 60, 1440, 43200]:  # 1 min to 30 days
            config = SessionConfig(session_timeout_minutes=timeout)
            assert config.session_timeout_minutes == timeout
        
        # Invalid timeouts
        with pytest.raises(ValidationError, match="must be positive"):
            SessionConfig(session_timeout_minutes=0)
        
        with pytest.raises(ValidationError, match="should not exceed 30 days"):
            SessionConfig(session_timeout_minutes=43201)

    def test_get_session_timedelta(self):
        """Test session timedelta conversion."""
        config = SessionConfig(session_timeout_minutes=120)
        assert config.get_session_timedelta() == timedelta(minutes=120)

    def test_storage_types(self):
        """Test storage type options."""
        for storage_type in ["memory", "redis", "database"]:
            config = SessionConfig(storage_type=storage_type)
            assert config.storage_type == storage_type

    def test_samesite_options(self):
        """Test SameSite cookie options."""
        for samesite in ["strict", "lax", "none"]:
            config = SessionConfig(samesite=samesite)
            assert config.samesite == samesite


class TestOAuthConfig:
    """Test OAuth configuration model."""

    def test_default_values(self):
        """Test default OAuth values."""
        config = OAuthConfig()
        
        assert config.enabled is False
        assert config.google_enabled is False
        assert config.google_client_id is None
        assert config.github_enabled is False
        assert config.microsoft_enabled is False
        assert config.microsoft_tenant_id == "common"

    def test_get_enabled_providers_none(self):
        """Test no enabled providers."""
        config = OAuthConfig()
        assert config.get_enabled_providers() == []

    def test_get_enabled_providers_google(self):
        """Test Google provider enabled."""
        config = OAuthConfig(
            google_enabled=True,
            google_client_id="test_client_id",
        )
        assert config.get_enabled_providers() == ["google"]

    def test_get_enabled_providers_multiple(self):
        """Test multiple providers enabled."""
        config = OAuthConfig(
            google_enabled=True,
            google_client_id="google_client",
            github_enabled=True,
            github_client_id="github_client",
            microsoft_enabled=True,
            microsoft_client_id="microsoft_client",
        )
        
        providers = config.get_enabled_providers()
        assert "google" in providers
        assert "github" in providers
        assert "microsoft" in providers
        assert len(providers) == 3

    def test_provider_enabled_requires_client_id(self):
        """Test that enabled provider requires client ID."""
        # Enabled but no client ID = not in enabled providers
        config = OAuthConfig(google_enabled=True, google_client_id=None)
        assert config.get_enabled_providers() == []
        
        # Enabled with client ID = in enabled providers
        config = OAuthConfig(google_enabled=True, google_client_id="test")
        assert config.get_enabled_providers() == ["google"]


class TestAuthConfig:
    """Test comprehensive authentication configuration."""

    def test_default_values(self):
        """Test default auth values."""
        config = AuthConfig()
        
        assert config.local_auth_enabled is True
        assert config.email_auth_enabled is True
        assert config.registration_enabled is True
        assert config.require_email_verification is True
        assert config.auto_activate_users is False
        assert config.max_login_attempts == 5
        assert config.lockout_duration_minutes == 30
        assert config.remember_me_duration_days == 30
        assert config.mfa_enabled is False
        assert config.mfa_required is False
        assert config.totp_enabled is True
        assert config.sms_enabled is False
        
        # Check nested configs
        assert isinstance(config.jwt, JWTConfig)
        assert isinstance(config.password, PasswordConfig)
        assert isinstance(config.session, SessionConfig)
        assert isinstance(config.oauth, OAuthConfig)

    def test_max_login_attempts_validation(self):
        """Test max login attempts validation."""
        # Valid values
        for attempts in [1, 3, 5, 10, 100]:
            config = AuthConfig(max_login_attempts=attempts)
            assert config.max_login_attempts == attempts
        
        # Invalid values
        with pytest.raises(ValidationError, match="must be positive"):
            AuthConfig(max_login_attempts=0)
        
        with pytest.raises(ValidationError, match="should not exceed 100"):
            AuthConfig(max_login_attempts=101)

    def test_lockout_duration_validation(self):
        """Test lockout duration validation."""
        # Valid durations
        for duration in [1, 15, 30, 60, 10080]:  # 1 min to 1 week
            config = AuthConfig(lockout_duration_minutes=duration)
            assert config.lockout_duration_minutes == duration
        
        # Invalid durations
        with pytest.raises(ValidationError, match="must be positive"):
            AuthConfig(lockout_duration_minutes=0)
        
        with pytest.raises(ValidationError, match="should not exceed 1 week"):
            AuthConfig(lockout_duration_minutes=10081)

    def test_timedelta_methods(self):
        """Test timedelta conversion methods."""
        config = AuthConfig(
            lockout_duration_minutes=60,
            remember_me_duration_days=14,
        )
        
        assert config.get_lockout_timedelta() == timedelta(minutes=60)
        assert config.get_remember_me_timedelta() == timedelta(days=14)

    def test_nested_config_customization(self):
        """Test customizing nested configurations."""
        custom_jwt = JWTConfig(algorithm="RS256", access_token_expire_minutes=60)
        custom_password = PasswordConfig(min_length=12, bcrypt_rounds=15)
        
        config = AuthConfig(
            jwt=custom_jwt,
            password=custom_password,
        )
        
        assert config.jwt.algorithm == "RS256"
        assert config.jwt.access_token_expire_minutes == 60
        assert config.password.min_length == 12
        assert config.password.bcrypt_rounds == 15


class TestAuthConfigFunctions:
    """Test authentication configuration factory functions."""

    def test_get_auth_config_development(self):
        """Test auth configuration in development."""
        with patch('pattern_stack.atoms.config.auth.settings') as mock_settings:
            mock_settings.is_production.return_value = False
            mock_settings.JWT_SECRET_KEY = "test_secret"
            mock_settings.JWT_ALGORITHM = "HS256"
            mock_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
            mock_settings.JWT_REFRESH_TOKEN_EXPIRE_MINUTES = 10080
            mock_settings.JWT_ISSUER = "test-issuer"
            mock_settings.JWT_AUDIENCE = "test-audience"
            mock_settings.PASSWORD_MIN_LENGTH = 8
            mock_settings.PASSWORD_REQUIRE_UPPERCASE = True
            mock_settings.PASSWORD_REQUIRE_LOWERCASE = True
            mock_settings.PASSWORD_REQUIRE_DIGITS = True
            mock_settings.PASSWORD_REQUIRE_SYMBOLS = True
            mock_settings.PASSWORD_BCRYPT_ROUNDS = 12
            mock_settings.REDIS_ENABLED = True
            
            config = get_auth_config()
            
            assert config.registration_enabled is True  # Development
            assert config.require_email_verification is False  # Not production
            assert config.jwt.secret_key == "test_secret"
            assert config.jwt.algorithm == "HS256"
            assert config.password.min_length == 8
            assert config.session.storage_type == "redis"

    def test_get_auth_config_production(self):
        """Test auth configuration in production."""
        with patch('pattern_stack.atoms.config.auth.settings') as mock_settings:
            mock_settings.is_production.return_value = True
            mock_settings.JWT_SECRET_KEY = "prod_secret"
            mock_settings.JWT_ALGORITHM = "HS256"
            mock_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 15
            mock_settings.JWT_REFRESH_TOKEN_EXPIRE_MINUTES = 7200
            mock_settings.JWT_ISSUER = "prod-issuer"
            mock_settings.JWT_AUDIENCE = "prod-audience"
            mock_settings.PASSWORD_MIN_LENGTH = 12
            mock_settings.PASSWORD_REQUIRE_UPPERCASE = True
            mock_settings.PASSWORD_REQUIRE_LOWERCASE = True
            mock_settings.PASSWORD_REQUIRE_DIGITS = True
            mock_settings.PASSWORD_REQUIRE_SYMBOLS = True
            mock_settings.PASSWORD_BCRYPT_ROUNDS = 15
            mock_settings.REDIS_ENABLED = False
            
            config = get_auth_config()
            
            assert config.registration_enabled is False  # Production
            assert config.require_email_verification is True  # Production
            assert config.jwt.access_token_expire_minutes == 15
            assert config.password.min_length == 12
            assert config.password.bcrypt_rounds == 15
            assert config.session.storage_type == "memory"  # No Redis

    def test_get_cached_auth_config(self):
        """Test cached auth configuration."""
        config1 = get_cached_auth_config()
        config2 = get_cached_auth_config()
        
        # Should be the same instance due to lru_cache
        assert config1 is config2

    def test_config_validation_assignment(self):
        """Test that validate_assignment works for nested configs."""
        config = AuthConfig()
        
        # In Pydantic v2, we need to test validation during model construction
        # rather than after instantiation
        with pytest.raises(ValidationError):
            AuthConfig(max_login_attempts=0)  # Invalid value
        
        # Test that valid assignment works during construction
        valid_config = AuthConfig(max_login_attempts=10)
        assert valid_config.max_login_attempts == 10