"""API configuration settings."""

from functools import lru_cache
from typing import Any

from pydantic import BaseModel, Field, ValidationInfo, field_validator

from pattern_stack.atoms.config.settings import settings


class CORSConfig(BaseModel):
    """CORS (Cross-Origin Resource Sharing) configuration."""

    allow_origins: list[str] = Field(default_factory=lambda: ["*"])
    allow_methods: list[str] = Field(
        default_factory=lambda: [
            "GET",
            "POST",
            "PUT",
            "DELETE",
            "PATCH",
            "OPTIONS",
            "HEAD",
        ]
    )
    allow_headers: list[str] = Field(default_factory=lambda: ["*"])
    allow_credentials: bool = Field(default=True)
    expose_headers: list[str] = Field(default_factory=list)
    max_age: int = Field(default=600, description="Preflight cache time in seconds")

    @field_validator("allow_origins", mode="before")
    @classmethod
    def validate_origins(cls, v: Any) -> list[str]:
        """Parse and validate CORS origins."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        if isinstance(v, list):
            return v
        return [str(v)]  # Convert to string and wrap in list

    @field_validator("max_age")
    @classmethod
    def validate_max_age(cls, v: int) -> int:
        """Validate max age is reasonable."""
        if v < 0:
            raise ValueError("max_age cannot be negative")
        if v > 86400:  # 24 hours
            raise ValueError("max_age should not exceed 24 hours (86400 seconds)")
        return v

    def to_fastapi_kwargs(self) -> dict[str, Any]:
        """Convert to FastAPI CORS middleware kwargs."""
        return {
            "allow_origins": self.allow_origins,
            "allow_methods": self.allow_methods,
            "allow_headers": self.allow_headers,
            "allow_credentials": self.allow_credentials,
            "expose_headers": self.expose_headers,
            "max_age": self.max_age,
        }


class RateLimitConfig(BaseModel):
    """Rate limiting configuration."""

    enabled: bool = Field(default=True)
    per_minute: int = Field(default=60, description="Requests per minute")
    per_hour: int = Field(default=1000, description="Requests per hour")
    per_day: int = Field(default=10000, description="Requests per day")
    burst: int = Field(default=100, description="Burst capacity")

    # Rate limit storage backend
    storage_url: str | None = Field(
        default=None, description="Redis URL for rate limit storage"
    )

    # Rate limit headers
    include_headers: bool = Field(
        default=True, description="Include rate limit headers in response"
    )

    # Exemptions
    exempt_ips: set[str] = Field(
        default_factory=set, description="IP addresses exempt from rate limiting"
    )
    exempt_user_agents: set[str] = Field(
        default_factory=set, description="User agents exempt from rate limiting"
    )

    @field_validator("per_minute", "per_hour", "per_day", "burst")
    @classmethod
    def validate_positive(cls, v: int) -> int:
        """Ensure rate limits are positive."""
        if v <= 0:
            raise ValueError("Rate limits must be positive integers")
        return v

    @field_validator("per_hour")
    @classmethod
    def validate_hour_vs_minute(cls, v: int, info: ValidationInfo) -> int:
        """Ensure hourly limit is reasonable compared to per-minute."""
        per_minute = info.data.get("per_minute", 60)
        if v < per_minute:
            raise ValueError(
                "Hourly limit should be greater than or equal to per-minute limit"
            )
        return v

    @field_validator("per_day")
    @classmethod
    def validate_day_vs_hour(cls, v: int, info: ValidationInfo) -> int:
        """Ensure daily limit is reasonable compared to hourly."""
        per_hour = info.data.get("per_hour", 1000)
        if v < per_hour:
            raise ValueError(
                "Daily limit should be greater than or equal to hourly limit"
            )
        return v


class SecurityConfig(BaseModel):
    """API security configuration."""

    # HTTPS settings
    force_https: bool = Field(default=False, description="Force HTTPS redirects")
    hsts_max_age: int = Field(default=31536000, description="HSTS max age in seconds")
    hsts_include_subdomains: bool = Field(default=True)
    hsts_preload: bool = Field(default=False)

    # Security headers
    x_frame_options: str = Field(
        default="DENY", description="X-Frame-Options header value"
    )
    x_content_type_options: str = Field(default="nosniff")
    x_xss_protection: str = Field(default="1; mode=block")
    referrer_policy: str = Field(default="strict-origin-when-cross-origin")

    # Content Security Policy
    csp_default_src: list[str] = Field(default_factory=lambda: ["'self'"])
    csp_script_src: list[str] = Field(default_factory=lambda: ["'self'"])
    csp_style_src: list[str] = Field(
        default_factory=lambda: ["'self'", "'unsafe-inline'"]
    )
    csp_img_src: list[str] = Field(
        default_factory=lambda: ["'self'", "data:", "https:"]
    )

    @field_validator("hsts_max_age")
    @classmethod
    def validate_hsts_max_age(cls, v: int) -> int:
        """Validate HSTS max age."""
        if v < 0:
            raise ValueError("HSTS max age cannot be negative")
        return v

    def get_security_headers(self) -> dict[str, str]:
        """Get security headers dict."""
        headers = {
            "X-Frame-Options": self.x_frame_options,
            "X-Content-Type-Options": self.x_content_type_options,
            "X-XSS-Protection": self.x_xss_protection,
            "Referrer-Policy": self.referrer_policy,
        }

        # Add HSTS header if HTTPS is forced
        if self.force_https:
            hsts_value = f"max-age={self.hsts_max_age}"
            if self.hsts_include_subdomains:
                hsts_value += "; includeSubDomains"
            if self.hsts_preload:
                hsts_value += "; preload"
            headers["Strict-Transport-Security"] = hsts_value

        # Build CSP header
        csp_directives = [
            f"default-src {' '.join(self.csp_default_src)}",
            f"script-src {' '.join(self.csp_script_src)}",
            f"style-src {' '.join(self.csp_style_src)}",
            f"img-src {' '.join(self.csp_img_src)}",
        ]
        headers["Content-Security-Policy"] = "; ".join(csp_directives)

        return headers


class APIConfig(BaseModel):
    """Comprehensive API configuration."""

    # Basic API settings
    title: str = Field(default="Pattern Stack API")
    description: str = Field(default="A flexible, reusable API framework")
    version: str = Field(default="1.0.0")
    prefix: str = Field(default="/api/v1")

    # Server settings
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    workers: int = Field(default=1)
    reload: bool = Field(default=False, description="Enable auto-reload in development")

    # Request/Response settings
    max_request_size: int = Field(
        default=16 * 1024 * 1024, description="Max request size in bytes (16MB)"
    )
    request_timeout: int = Field(default=30, description="Request timeout in seconds")
    keep_alive_timeout: int = Field(
        default=5, description="Keep-alive timeout in seconds"
    )

    # Documentation settings
    docs_enabled: bool = Field(default=True, description="Enable API documentation")
    docs_url: str = Field(default="/docs", description="Swagger UI path")
    redoc_url: str = Field(default="/redoc", description="ReDoc documentation path")
    openapi_url: str = Field(default="/openapi.json", description="OpenAPI schema path")

    # Health check settings
    health_check_enabled: bool = Field(default=True)
    health_check_path: str = Field(default="/health")

    # Metrics settings
    metrics_enabled: bool = Field(default=False)
    metrics_path: str = Field(default="/metrics")

    # Middleware settings
    cors: CORSConfig = Field(default_factory=CORSConfig)
    rate_limit: RateLimitConfig = Field(default_factory=RateLimitConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)

    # Response settings
    include_request_id: bool = Field(
        default=True, description="Include X-Request-ID header"
    )
    include_response_time: bool = Field(
        default=True, description="Include X-Response-Time header"
    )

    @field_validator("port")
    @classmethod
    def validate_port(cls, v: int) -> int:
        """Validate port number."""
        if not 1 <= v <= 65535:
            raise ValueError("Port must be between 1 and 65535")
        return v

    @field_validator("workers")
    @classmethod
    def validate_workers(cls, v: int) -> int:
        """Validate worker count."""
        if v < 1:
            raise ValueError("Worker count must be at least 1")
        return v

    @field_validator("max_request_size")
    @classmethod
    def validate_max_request_size(cls, v: int) -> int:
        """Validate max request size."""
        if v <= 0:
            raise ValueError("Max request size must be positive")
        if v > 100 * 1024 * 1024:  # 100MB
            raise ValueError("Max request size should not exceed 100MB")
        return v

    @field_validator("prefix")
    @classmethod
    def validate_prefix(cls, v: str) -> str:
        """Validate API prefix format."""
        if not v.startswith("/"):
            v = "/" + v
        if v.endswith("/") and v != "/":
            v = v.rstrip("/")
        return v

    def get_fastapi_kwargs(self) -> dict[str, Any]:
        """Get FastAPI application configuration kwargs."""
        kwargs = {
            "title": self.title,
            "description": self.description,
            "version": self.version,
        }

        # Conditional documentation URLs
        if self.docs_enabled:
            kwargs.update(
                {
                    "docs_url": self.docs_url,
                    "redoc_url": self.redoc_url,
                    "openapi_url": self.openapi_url,
                }
            )
        else:
            kwargs.update(
                {
                    "docs_url": None,  # type: ignore[dict-item]
                    "redoc_url": None,  # type: ignore[dict-item]
                    "openapi_url": None,  # type: ignore[dict-item]
                }
            )

        return kwargs

    def get_uvicorn_kwargs(self) -> dict[str, Any]:
        """Get Uvicorn server configuration kwargs."""
        return {
            "host": self.host,
            "port": self.port,
            "workers": self.workers,
            "reload": self.reload,
            "timeout_keep_alive": self.keep_alive_timeout,
        }


def get_api_config() -> APIConfig:
    """Get API configuration from settings."""
    return APIConfig(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        prefix=settings.API_V1_PREFIX,
        host=settings.API_HOST,
        port=settings.API_PORT,
        workers=settings.API_WORKERS,
        reload=settings.DEBUG,
        docs_enabled=not settings.is_production(),
        health_check_path=settings.HEALTH_CHECK_PATH,
        metrics_enabled=settings.METRICS_ENABLED,
        metrics_path=settings.METRICS_PATH,
        cors=CORSConfig(
            allow_origins=settings.get_cors_allow_origins(),
            allow_methods=settings.CORS_ALLOW_METHODS,
            allow_headers=settings.CORS_ALLOW_HEADERS,
            allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        ),
        rate_limit=RateLimitConfig(
            enabled=settings.RATE_LIMIT_ENABLED,
            per_minute=settings.RATE_LIMIT_PER_MINUTE,
            burst=settings.RATE_LIMIT_BURST,
            storage_url=settings.REDIS_URL,
        ),
        security=SecurityConfig(
            force_https=settings.is_production(),
        ),
    )


@lru_cache
def get_cached_api_config() -> APIConfig:
    """Get cached API configuration."""
    return get_api_config()
