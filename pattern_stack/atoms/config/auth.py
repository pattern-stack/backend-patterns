"""Authentication configuration settings."""

from datetime import timedelta
from functools import lru_cache
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationInfo, field_validator

from pattern_stack.atoms.config.settings import settings


class JWTConfig(BaseModel):
    """JWT (JSON Web Token) configuration."""

    # JWT Core Settings
    # SECURITY FIX: Removed model_validator that auto-generated secrets
    # Secret is now properly loaded from settings via get_auth_config()
    secret_key: str = Field(
        default="",  # Empty default - loaded from settings in production
        description="JWT secret key - should be loaded from settings in production",
    )
    algorithm: str = Field(default="HS256", description="JWT signing algorithm")
    issuer: str = Field(default="pattern-stack", description="JWT issuer claim")
    audience: str = Field(
        default="pattern-stack-users", description="JWT audience claim"
    )

    # Token Expiration
    access_token_expire_minutes: int = Field(
        default=30, description="Access token expiration time"
    )
    refresh_token_expire_minutes: int = Field(
        default=60 * 24 * 7, description="Refresh token expiration (7 days)"
    )
    reset_token_expire_minutes: int = Field(
        default=60, description="Password reset token expiration"
    )
    verification_token_expire_minutes: int = Field(
        default=60 * 24, description="Email verification token expiration"
    )

    # JWT Claims
    include_iat: bool = Field(default=True, description="Include 'issued at' claim")
    include_jti: bool = Field(
        default=True, description="Include 'JWT ID' claim for tracking"
    )
    include_nbf: bool = Field(default=False, description="Include 'not before' claim")

    # Security Settings
    verify_signature: bool = Field(default=True, description="Verify JWT signature")
    verify_exp: bool = Field(default=True, description="Verify token expiration")
    verify_aud: bool = Field(default=True, description="Verify audience claim")
    verify_iss: bool = Field(default=True, description="Verify issuer claim")

    # Token Storage
    store_tokens: bool = Field(
        default=True, description="Store active tokens for revocation"
    )
    token_storage_prefix: str = Field(
        default="jwt_token:", description="Redis key prefix for token storage"
    )

    @field_validator("algorithm")
    @classmethod
    def validate_algorithm(cls, v: str) -> str:
        """Validate JWT algorithm."""
        supported_algorithms = [
            "HS256",
            "HS384",
            "HS512",  # HMAC
            "RS256",
            "RS384",
            "RS512",  # RSA
            "ES256",
            "ES384",
            "ES512",  # ECDSA
        ]
        if v not in supported_algorithms:
            raise ValueError(
                f"Unsupported algorithm. Supported: {', '.join(supported_algorithms)}"
            )
        return v

    @field_validator("access_token_expire_minutes")
    @classmethod
    def validate_access_token_expire(cls, v: int) -> int:
        """Validate access token expiration."""
        if v <= 0:
            raise ValueError("Access token expiration must be positive")
        if v > 60 * 24:  # 24 hours
            raise ValueError("Access token expiration should not exceed 24 hours")
        return v

    @field_validator("refresh_token_expire_minutes")
    @classmethod
    def validate_refresh_token_expire(cls, v: int) -> int:
        """Validate refresh token expiration."""
        if v <= 0:
            raise ValueError("Refresh token expiration must be positive")
        if v > 60 * 24 * 365:  # 1 year
            raise ValueError("Refresh token expiration should not exceed 1 year")
        return v

    def get_access_token_timedelta(self) -> timedelta:
        """Get access token expiration as timedelta."""
        return timedelta(minutes=self.access_token_expire_minutes)

    def get_refresh_token_timedelta(self) -> timedelta:
        """Get refresh token expiration as timedelta."""
        return timedelta(minutes=self.refresh_token_expire_minutes)

    def get_reset_token_timedelta(self) -> timedelta:
        """Get reset token expiration as timedelta."""
        return timedelta(minutes=self.reset_token_expire_minutes)

    def get_verification_token_timedelta(self) -> timedelta:
        """Get verification token expiration as timedelta."""
        return timedelta(minutes=self.verification_token_expire_minutes)


class PasswordConfig(BaseModel):
    """Password policy and hashing configuration."""

    # Password Policy
    min_length: int = Field(default=8, description="Minimum password length")
    max_length: int = Field(default=128, description="Maximum password length")
    require_uppercase: bool = Field(
        default=True, description="Require uppercase letters"
    )
    require_lowercase: bool = Field(
        default=True, description="Require lowercase letters"
    )
    require_digits: bool = Field(default=True, description="Require numeric digits")
    require_symbols: bool = Field(default=True, description="Require special symbols")
    forbidden_passwords: set[str] = Field(
        default_factory=set, description="Forbidden passwords"
    )

    # Password Hashing
    hash_algorithm: Literal["bcrypt", "argon2", "scrypt"] = Field(default="bcrypt")
    bcrypt_rounds: int = Field(default=12, description="BCrypt hashing rounds")

    # Argon2 settings (if using argon2)
    argon2_time_cost: int = Field(default=2, description="Argon2 time cost parameter")
    argon2_memory_cost: int = Field(
        default=65536, description="Argon2 memory cost parameter"
    )
    argon2_parallelism: int = Field(
        default=1, description="Argon2 parallelism parameter"
    )

    # Scrypt settings (if using scrypt)
    scrypt_n: int = Field(
        default=2**14,
        description="Scrypt CPU/memory cost parameter (must be power of 2)",
    )
    scrypt_r: int = Field(default=8, description="Scrypt block size parameter")
    scrypt_p: int = Field(default=1, description="Scrypt parallelization parameter")
    scrypt_dklen: int = Field(
        default=64, description="Scrypt derived key length in bytes"
    )

    # Password History
    remember_password_history: int = Field(
        default=5, description="Number of previous passwords to remember"
    )

    @field_validator("min_length")
    @classmethod
    def validate_min_length(cls, v: int) -> int:
        """Validate minimum password length."""
        if v < 4:
            raise ValueError("Minimum password length must be at least 4")
        if v > 64:
            raise ValueError("Minimum password length should not exceed 64")
        return v

    @field_validator("max_length")
    @classmethod
    def validate_max_length(cls, v: int, info: ValidationInfo) -> int:
        """Validate maximum password length."""
        min_length = info.data.get("min_length", 8)
        if v < min_length:
            raise ValueError("Maximum password length must be greater than minimum")
        if v > 256:
            raise ValueError("Maximum password length should not exceed 256")
        return v

    @field_validator("bcrypt_rounds")
    @classmethod
    def validate_bcrypt_rounds(cls, v: int) -> int:
        """Validate BCrypt rounds."""
        if not 4 <= v <= 20:
            raise ValueError("BCrypt rounds must be between 4 and 20")
        return v

    @field_validator("scrypt_n")
    @classmethod
    def validate_scrypt_n(cls, v: int) -> int:
        """Validate scrypt N parameter (must be power of 2)."""
        if v < 2:
            raise ValueError("Scrypt N must be at least 2")
        if v > 2**20:
            raise ValueError("Scrypt N should not exceed 2^20")
        # Check if power of 2: (n & (n-1)) == 0
        if (v & (v - 1)) != 0:
            raise ValueError("Scrypt N must be a power of 2")
        return v

    def get_password_requirements(self) -> dict[str, Any]:
        """Get password requirements as dict."""
        return {
            "min_length": self.min_length,
            "max_length": self.max_length,
            "require_uppercase": self.require_uppercase,
            "require_lowercase": self.require_lowercase,
            "require_digits": self.require_digits,
            "require_symbols": self.require_symbols,
        }


class SessionConfig(BaseModel):
    """Session management configuration."""

    # Session Settings
    enabled: bool = Field(default=True, description="Enable session management")
    session_timeout_minutes: int = Field(
        default=60 * 24, description="Session timeout (24 hours)"
    )
    sliding_expiration: bool = Field(
        default=True, description="Extend session on activity"
    )

    # Session Storage
    storage_type: Literal["memory", "redis", "database"] = Field(default="redis")
    session_key_prefix: str = Field(
        default="session:", description="Session key prefix"
    )

    # Security
    secure_cookies: bool = Field(
        default=True, description="Use secure cookies in production"
    )
    httponly_cookies: bool = Field(default=True, description="Use HTTP-only cookies")
    samesite: Literal["strict", "lax", "none"] = Field(
        default="lax", description="SameSite cookie attribute"
    )

    # Cleanup
    cleanup_expired_sessions: bool = Field(
        default=True, description="Automatically cleanup expired sessions"
    )
    cleanup_interval_minutes: int = Field(
        default=60, description="Session cleanup interval"
    )

    @field_validator("session_timeout_minutes")
    @classmethod
    def validate_session_timeout(cls, v: int) -> int:
        """Validate session timeout."""
        if v <= 0:
            raise ValueError("Session timeout must be positive")
        if v > 60 * 24 * 30:  # 30 days
            raise ValueError("Session timeout should not exceed 30 days")
        return v

    def get_session_timedelta(self) -> timedelta:
        """Get session timeout as timedelta."""
        return timedelta(minutes=self.session_timeout_minutes)


class SecurityLimitsConfig(BaseModel):
    """Centralized security limits and thresholds configuration."""

    # Rate Limiting
    rate_limit_max_attempts: int = Field(
        default=5, description="Maximum attempts allowed in rate limit window"
    )
    rate_limit_window_seconds: int = Field(
        default=60, description="Rate limit time window in seconds"
    )
    rate_limit_storage_max_size: int = Field(
        default=10000, description="Maximum size of in-memory rate limit storage"
    )

    # Password Verification
    password_history_check_limit: int = Field(
        default=5, description="Number of previous passwords to check"
    )
    password_verification_timeout_ms: int = Field(
        default=200,
        description="Maximum time for password verification in milliseconds",
    )

    # Token Management
    token_blacklist_ttl_seconds: int = Field(
        default=86400, description="Token blacklist entry TTL in seconds (24 hours)"
    )
    token_jti_storage_limit: int = Field(
        default=100000, description="Maximum number of JTI tokens to store"
    )

    # Input Sanitization
    max_input_length_default: int = Field(
        default=10000, description="Default maximum input length"
    )
    max_html_input_length: int = Field(
        default=50000, description="Maximum HTML input length"
    )

    # Client IP Validation
    max_proxy_chain_length: int = Field(
        default=5, description="Maximum allowed proxy chain length"
    )
    trusted_proxy_networks: list[str] = Field(
        default_factory=list, description="List of trusted proxy network CIDR blocks"
    )

    @field_validator("rate_limit_max_attempts")
    @classmethod
    def validate_rate_limit_attempts(cls, v: int) -> int:
        """Validate rate limit max attempts."""
        if v <= 0:
            raise ValueError("Rate limit max attempts must be positive")
        if v > 1000:
            raise ValueError("Rate limit max attempts should not exceed 1000")
        return v

    @field_validator("rate_limit_window_seconds")
    @classmethod
    def validate_rate_limit_window(cls, v: int) -> int:
        """Validate rate limit window."""
        if v <= 0:
            raise ValueError("Rate limit window must be positive")
        if v > 3600:  # 1 hour
            raise ValueError("Rate limit window should not exceed 1 hour")
        return v

    @field_validator("password_history_check_limit")
    @classmethod
    def validate_password_history_limit(cls, v: int) -> int:
        """Validate password history check limit."""
        if v < 0:
            raise ValueError("Password history check limit must be non-negative")
        if v > 20:
            raise ValueError("Password history check limit should not exceed 20")
        return v


class OAuthConfig(BaseModel):
    """OAuth provider configuration."""

    enabled: bool = Field(default=False, description="Enable OAuth authentication")

    # Google OAuth
    google_enabled: bool = Field(default=False)
    google_client_id: str | None = Field(default=None)
    google_client_secret: str | None = Field(default=None)
    google_redirect_uri: str | None = Field(default=None)

    # GitHub OAuth
    github_enabled: bool = Field(default=False)
    github_client_id: str | None = Field(default=None)
    github_client_secret: str | None = Field(default=None)
    github_redirect_uri: str | None = Field(default=None)

    # Microsoft OAuth
    microsoft_enabled: bool = Field(default=False)
    microsoft_client_id: str | None = Field(default=None)
    microsoft_client_secret: str | None = Field(default=None)
    microsoft_tenant_id: str | None = Field(default="common")
    microsoft_redirect_uri: str | None = Field(default=None)

    def get_enabled_providers(self) -> list[str]:
        """Get list of enabled OAuth providers."""
        providers = []
        if self.google_enabled and self.google_client_id:
            providers.append("google")
        if self.github_enabled and self.github_client_id:
            providers.append("github")
        if self.microsoft_enabled and self.microsoft_client_id:
            providers.append("microsoft")
        return providers


class AuthConfig(BaseModel):
    """Comprehensive authentication configuration."""

    # Authentication Methods
    local_auth_enabled: bool = Field(
        default=True, description="Enable local username/password auth"
    )
    email_auth_enabled: bool = Field(
        default=True, description="Enable email-based authentication"
    )

    # Registration Settings
    registration_enabled: bool = Field(
        default=True, description="Allow new user registration"
    )
    require_email_verification: bool = Field(
        default=True, description="Require email verification"
    )
    auto_activate_users: bool = Field(
        default=False, description="Auto-activate new users"
    )

    # Login Settings
    max_login_attempts: int = Field(
        default=5, description="Maximum failed login attempts"
    )
    lockout_duration_minutes: int = Field(
        default=30, description="Account lockout duration"
    )
    remember_me_duration_days: int = Field(
        default=30, description="Remember me token duration"
    )

    # Multi-factor Authentication
    mfa_enabled: bool = Field(
        default=False, description="Enable multi-factor authentication"
    )
    mfa_required: bool = Field(default=False, description="Require MFA for all users")
    totp_enabled: bool = Field(
        default=True, description="Enable TOTP (Google Authenticator)"
    )
    sms_enabled: bool = Field(default=False, description="Enable SMS-based MFA")

    # Configuration Components
    jwt: JWTConfig = Field(default_factory=JWTConfig)
    password: PasswordConfig = Field(default_factory=PasswordConfig)
    session: SessionConfig = Field(default_factory=SessionConfig)
    oauth: OAuthConfig = Field(default_factory=OAuthConfig)
    limits: SecurityLimitsConfig = Field(default_factory=SecurityLimitsConfig)

    @field_validator("max_login_attempts")
    @classmethod
    def validate_max_login_attempts(cls, v: int) -> int:
        """Validate max login attempts."""
        if v <= 0:
            raise ValueError("Max login attempts must be positive")
        if v > 100:
            raise ValueError("Max login attempts should not exceed 100")
        return v

    @field_validator("lockout_duration_minutes")
    @classmethod
    def validate_lockout_duration(cls, v: int) -> int:
        """Validate lockout duration."""
        if v <= 0:
            raise ValueError("Lockout duration must be positive")
        if v > 60 * 24 * 7:  # 1 week
            raise ValueError("Lockout duration should not exceed 1 week")
        return v

    def get_lockout_timedelta(self) -> timedelta:
        """Get lockout duration as timedelta."""
        return timedelta(minutes=self.lockout_duration_minutes)

    def get_remember_me_timedelta(self) -> timedelta:
        """Get remember me duration as timedelta."""
        return timedelta(days=self.remember_me_duration_days)


def get_auth_config() -> AuthConfig:
    """Get authentication configuration from settings."""
    return AuthConfig(
        registration_enabled=not settings.is_production(),  # Disable registration in production by default
        require_email_verification=settings.is_production(),
        jwt=JWTConfig(
            secret_key=settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
            access_token_expire_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
            refresh_token_expire_minutes=settings.JWT_REFRESH_TOKEN_EXPIRE_MINUTES,
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
        ),
        password=PasswordConfig(
            min_length=settings.PASSWORD_MIN_LENGTH,
            require_uppercase=settings.PASSWORD_REQUIRE_UPPERCASE,
            require_lowercase=settings.PASSWORD_REQUIRE_LOWERCASE,
            require_digits=settings.PASSWORD_REQUIRE_DIGITS,
            require_symbols=settings.PASSWORD_REQUIRE_SYMBOLS,
            bcrypt_rounds=settings.PASSWORD_BCRYPT_ROUNDS,
        ),
        session=SessionConfig(
            storage_type="redis" if settings.REDIS_ENABLED else "memory",
        ),
        limits=SecurityLimitsConfig(
            rate_limit_max_attempts=settings.RATE_LIMIT_MAX_ATTEMPTS,
            rate_limit_window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
            rate_limit_storage_max_size=settings.RATE_LIMIT_STORAGE_MAX_SIZE,
            password_history_check_limit=settings.PASSWORD_HISTORY_CHECK_LIMIT,
            password_verification_timeout_ms=settings.PASSWORD_VERIFICATION_TIMEOUT_MS,
            token_blacklist_ttl_seconds=settings.TOKEN_BLACKLIST_TTL_SECONDS,
            token_jti_storage_limit=settings.TOKEN_JTI_STORAGE_LIMIT,
            max_input_length_default=settings.MAX_INPUT_LENGTH_DEFAULT,
            max_html_input_length=settings.MAX_HTML_INPUT_LENGTH,
            max_proxy_chain_length=settings.MAX_PROXY_CHAIN_LENGTH,
            trusted_proxy_networks=settings.TRUSTED_PROXY_NETWORKS,
        ),
    )


@lru_cache
def get_cached_auth_config() -> AuthConfig:
    """Get cached authentication configuration."""
    return get_auth_config()
