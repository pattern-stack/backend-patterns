"""Tests for API configuration."""

from unittest.mock import patch

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.config.api import (
    APIConfig,
    CORSConfig,
    RateLimitConfig,
    SecurityConfig,
    get_api_config,
    get_cached_api_config,
)


class TestCORSConfig:
    """Test CORS configuration model."""

    def test_default_values(self):
        """Test default CORS values."""
        config = CORSConfig()
        
        assert config.allow_origins == ["*"]
        assert "GET" in config.allow_methods
        assert "POST" in config.allow_methods
        assert "OPTIONS" in config.allow_methods
        assert config.allow_headers == ["*"]
        assert config.allow_credentials is True
        assert config.expose_headers == []
        assert config.max_age == 600

    def test_origins_string_parsing(self):
        """Test parsing origins from comma-separated string."""
        # String input
        config = CORSConfig(allow_origins="http://localhost:3000,http://localhost:3001")
        assert config.allow_origins == ["http://localhost:3000", "http://localhost:3001"]
        
        # String with spaces
        config = CORSConfig(allow_origins="http://localhost:3000, http://localhost:3001 ")
        assert config.allow_origins == ["http://localhost:3000", "http://localhost:3001"]
        
        # Empty entries should be filtered
        config = CORSConfig(allow_origins="http://localhost:3000,,http://localhost:3001")
        assert config.allow_origins == ["http://localhost:3000", "http://localhost:3001"]

    def test_max_age_validation(self):
        """Test max age validation."""
        # Valid values
        for age in [0, 300, 3600, 86400]:
            config = CORSConfig(max_age=age)
            assert config.max_age == age
        
        # Invalid values
        with pytest.raises(ValidationError, match="max_age cannot be negative"):
            CORSConfig(max_age=-1)
        
        with pytest.raises(ValidationError, match="should not exceed 24 hours"):
            CORSConfig(max_age=86401)

    def test_to_fastapi_kwargs(self):
        """Test conversion to FastAPI kwargs."""
        config = CORSConfig(
            allow_origins=["http://localhost:3000"],
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization"],
            allow_credentials=False,
            expose_headers=["X-Custom-Header"],
            max_age=1200,
        )
        
        kwargs = config.to_fastapi_kwargs()
        
        assert kwargs["allow_origins"] == ["http://localhost:3000"]
        assert kwargs["allow_methods"] == ["GET", "POST"]
        assert kwargs["allow_headers"] == ["Authorization"]
        assert kwargs["allow_credentials"] is False
        assert kwargs["expose_headers"] == ["X-Custom-Header"]
        assert kwargs["max_age"] == 1200


class TestRateLimitConfig:
    """Test rate limiting configuration model."""

    def test_default_values(self):
        """Test default rate limit values."""
        config = RateLimitConfig()
        
        assert config.enabled is True
        assert config.per_minute == 60
        assert config.per_hour == 1000
        assert config.per_day == 10000
        assert config.burst == 100
        assert config.storage_url is None
        assert config.include_headers is True
        assert config.exempt_ips == set()
        assert config.exempt_user_agents == set()

    def test_positive_validation(self):
        """Test that rate limits must be positive."""
        # Test per_minute
        config = RateLimitConfig(per_minute=100, per_hour=6000, per_day=100000)
        assert config.per_minute == 100
        
        with pytest.raises(ValidationError, match="must be positive"):
            RateLimitConfig(per_minute=0)
        
        with pytest.raises(ValidationError, match="must be positive"):
            RateLimitConfig(per_minute=-1)
        
        # Test per_hour
        config = RateLimitConfig(per_hour=200, per_day=4800)
        assert config.per_hour == 200
        
        with pytest.raises(ValidationError, match="must be positive"):
            RateLimitConfig(per_hour=0)
        
        # Test per_day (must be >= per_hour default of 1000)
        config = RateLimitConfig(per_day=2000)
        assert config.per_day == 2000
        
        with pytest.raises(ValidationError, match="must be positive"):
            RateLimitConfig(per_day=0)
        
        # Test burst
        config = RateLimitConfig(burst=150)
        assert config.burst == 150
        
        with pytest.raises(ValidationError, match="must be positive"):
            RateLimitConfig(burst=0)

    def test_hour_vs_minute_validation(self):
        """Test hourly limit validation against per-minute."""
        # Valid: hourly >= per-minute
        config = RateLimitConfig(per_minute=60, per_hour=3600)
        assert config.per_hour == 3600
        
        config = RateLimitConfig(per_minute=60, per_hour=60)  # Equal is OK
        assert config.per_hour == 60
        
        # Invalid: hourly < per-minute
        with pytest.raises(ValidationError, match="should be greater than or equal to per-minute"):
            RateLimitConfig(per_minute=100, per_hour=50)

    def test_day_vs_hour_validation(self):
        """Test daily limit validation against hourly."""
        # Valid: daily >= hourly
        config = RateLimitConfig(per_hour=1000, per_day=24000)
        assert config.per_day == 24000
        
        config = RateLimitConfig(per_hour=1000, per_day=1000)  # Equal is OK
        assert config.per_day == 1000
        
        # Invalid: daily < hourly
        with pytest.raises(ValidationError, match="should be greater than or equal to hourly"):
            RateLimitConfig(per_hour=2000, per_day=1000)

    def test_exemption_sets(self):
        """Test IP and user agent exemption sets."""
        config = RateLimitConfig(
            exempt_ips={"127.0.0.1", "192.168.1.1"},
            exempt_user_agents={"bot", "crawler"},
        )
        
        assert "127.0.0.1" in config.exempt_ips
        assert "bot" in config.exempt_user_agents


class TestSecurityConfig:
    """Test security configuration model."""

    def test_default_values(self):
        """Test default security values."""
        config = SecurityConfig()
        
        assert config.force_https is False
        assert config.hsts_max_age == 31536000
        assert config.hsts_include_subdomains is True
        assert config.hsts_preload is False
        assert config.x_frame_options == "DENY"
        assert config.x_content_type_options == "nosniff"
        assert config.x_xss_protection == "1; mode=block"
        assert config.referrer_policy == "strict-origin-when-cross-origin"
        assert config.csp_default_src == ["'self'"]
        assert config.csp_script_src == ["'self'"]
        assert "'self'" in config.csp_style_src
        assert "'unsafe-inline'" in config.csp_style_src

    def test_hsts_max_age_validation(self):
        """Test HSTS max age validation."""
        # Valid values
        for age in [0, 3600, 31536000]:
            config = SecurityConfig(hsts_max_age=age)
            assert config.hsts_max_age == age
        
        # Invalid negative value
        with pytest.raises(ValidationError, match="cannot be negative"):
            SecurityConfig(hsts_max_age=-1)

    def test_get_security_headers_basic(self):
        """Test basic security headers."""
        config = SecurityConfig()
        headers = config.get_security_headers()
        
        assert headers["X-Frame-Options"] == "DENY"
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["X-XSS-Protection"] == "1; mode=block"
        assert headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "Content-Security-Policy" in headers

    def test_get_security_headers_with_hsts(self):
        """Test security headers with HSTS enabled."""
        config = SecurityConfig(
            force_https=True,
            hsts_max_age=31536000,
            hsts_include_subdomains=True,
            hsts_preload=True,
        )
        headers = config.get_security_headers()
        
        hsts_header = headers["Strict-Transport-Security"]
        assert "max-age=31536000" in hsts_header
        assert "includeSubDomains" in hsts_header
        assert "preload" in hsts_header

    def test_get_security_headers_csp(self):
        """Test Content Security Policy header generation."""
        config = SecurityConfig(
            csp_default_src=["'self'", "https:"],
            csp_script_src=["'self'", "'unsafe-inline'"],
            csp_style_src=["'self'"],
            csp_img_src=["'self'", "data:", "https:"],
        )
        headers = config.get_security_headers()
        
        csp = headers["Content-Security-Policy"]
        assert "default-src 'self' https:" in csp
        assert "script-src 'self' 'unsafe-inline'" in csp
        assert "style-src 'self'" in csp
        assert "img-src 'self' data: https:" in csp


class TestAPIConfig:
    """Test comprehensive API configuration model."""

    def test_default_values(self):
        """Test default API configuration values."""
        config = APIConfig()
        
        assert config.title == "Pattern Stack API"
        assert config.description == "A flexible, reusable API framework"
        assert config.version == "1.0.0"
        assert config.prefix == "/api/v1"
        assert config.host == "0.0.0.0"
        assert config.port == 8000
        assert config.workers == 1
        assert config.reload is False
        assert config.max_request_size == 16 * 1024 * 1024
        assert config.request_timeout == 30
        assert config.docs_enabled is True
        assert config.docs_url == "/docs"
        assert config.health_check_enabled is True
        assert config.metrics_enabled is False

    def test_port_validation(self):
        """Test port number validation."""
        # Valid ports
        for port in [1, 80, 443, 8000, 65535]:
            config = APIConfig(port=port)
            assert config.port == port
        
        # Invalid ports
        for port in [0, -1, 65536, 100000]:
            with pytest.raises(ValidationError, match="must be between 1 and 65535"):
                APIConfig(port=port)

    def test_workers_validation(self):
        """Test worker count validation."""
        # Valid worker counts
        for workers in [1, 2, 4, 8]:
            config = APIConfig(workers=workers)
            assert config.workers == workers
        
        # Invalid worker counts
        with pytest.raises(ValidationError, match="must be at least 1"):
            APIConfig(workers=0)

    def test_max_request_size_validation(self):
        """Test max request size validation."""
        # Valid sizes
        for size in [1024, 16 * 1024 * 1024, 50 * 1024 * 1024]:
            config = APIConfig(max_request_size=size)
            assert config.max_request_size == size
        
        # Invalid sizes
        with pytest.raises(ValidationError, match="must be positive"):
            APIConfig(max_request_size=0)
        
        with pytest.raises(ValidationError, match="should not exceed 100MB"):
            APIConfig(max_request_size=101 * 1024 * 1024)

    def test_prefix_validation(self):
        """Test API prefix validation and normalization."""
        # Should add leading slash
        config = APIConfig(prefix="api/v1")
        assert config.prefix == "/api/v1"
        
        # Should remove trailing slash
        config = APIConfig(prefix="/api/v1/")
        assert config.prefix == "/api/v1"
        
        # Root should remain as is
        config = APIConfig(prefix="/")
        assert config.prefix == "/"
        
        # Already correct format
        config = APIConfig(prefix="/api/v1")
        assert config.prefix == "/api/v1"

    def test_get_fastapi_kwargs_docs_enabled(self):
        """Test FastAPI kwargs with docs enabled."""
        config = APIConfig(
            title="Test API",
            description="Test Description",
            version="2.0.0",
            docs_enabled=True,
            docs_url="/swagger",
            redoc_url="/redoc",
            openapi_url="/openapi.json",
        )
        
        kwargs = config.get_fastapi_kwargs()
        
        assert kwargs["title"] == "Test API"
        assert kwargs["description"] == "Test Description"
        assert kwargs["version"] == "2.0.0"
        assert kwargs["docs_url"] == "/swagger"
        assert kwargs["redoc_url"] == "/redoc"
        assert kwargs["openapi_url"] == "/openapi.json"

    def test_get_fastapi_kwargs_docs_disabled(self):
        """Test FastAPI kwargs with docs disabled."""
        config = APIConfig(docs_enabled=False)
        kwargs = config.get_fastapi_kwargs()
        
        assert kwargs["docs_url"] is None
        assert kwargs["redoc_url"] is None
        assert kwargs["openapi_url"] is None

    def test_get_uvicorn_kwargs(self):
        """Test Uvicorn server configuration kwargs."""
        config = APIConfig(
            host="127.0.0.1",
            port=9000,
            workers=4,
            reload=True,
            keep_alive_timeout=10,
        )
        
        kwargs = config.get_uvicorn_kwargs()
        
        assert kwargs["host"] == "127.0.0.1"
        assert kwargs["port"] == 9000
        assert kwargs["workers"] == 4
        assert kwargs["reload"] is True
        assert kwargs["timeout_keep_alive"] == 10

    def test_nested_configurations(self):
        """Test nested configuration objects."""
        config = APIConfig()
        
        assert isinstance(config.cors, CORSConfig)
        assert isinstance(config.rate_limit, RateLimitConfig)
        assert isinstance(config.security, SecurityConfig)
        
        # Test custom nested configs
        custom_cors = CORSConfig(allow_origins=["http://example.com"])
        custom_config = APIConfig(cors=custom_cors)
        assert custom_config.cors.allow_origins == ["http://example.com"]


class TestAPIConfigFunctions:
    """Test API configuration factory functions."""

    def test_get_api_config(self):
        """Test getting API configuration from settings."""
        with patch('pattern_stack.atoms.config.api.settings') as mock_settings:
            mock_settings.APP_NAME = "Test App"
            mock_settings.APP_VERSION = "2.0.0"
            mock_settings.API_V1_PREFIX = "/api/v2"
            mock_settings.API_HOST = "127.0.0.1"
            mock_settings.API_PORT = 9000
            mock_settings.API_WORKERS = 4
            mock_settings.DEBUG = True
            mock_settings.is_production.return_value = False
            mock_settings.HEALTH_CHECK_PATH = "/health"
            mock_settings.METRICS_ENABLED = True
            mock_settings.METRICS_PATH = "/metrics"
            mock_settings.get_cors_allow_origins.return_value = ["http://localhost:3000"]
            mock_settings.CORS_ALLOW_METHODS = ["GET", "POST"]
            mock_settings.CORS_ALLOW_HEADERS = ["*"]
            mock_settings.CORS_ALLOW_CREDENTIALS = True
            mock_settings.RATE_LIMIT_ENABLED = True
            mock_settings.RATE_LIMIT_PER_MINUTE = 120
            mock_settings.RATE_LIMIT_BURST = 200
            mock_settings.REDIS_URL = "redis://localhost:6379"
            
            config = get_api_config()
            
            assert config.title == "Test App"
            assert config.version == "2.0.0"
            assert config.prefix == "/api/v2"
            assert config.host == "127.0.0.1"
            assert config.port == 9000
            assert config.workers == 4
            assert config.reload is True  # From DEBUG
            assert config.docs_enabled is True  # Not production
            assert config.metrics_enabled is True
            assert config.cors.allow_origins == ["http://localhost:3000"]
            assert config.rate_limit.per_minute == 120

    def test_get_api_config_production(self):
        """Test API configuration in production."""
        with patch('pattern_stack.atoms.config.api.settings') as mock_settings:
            mock_settings.APP_NAME = "Prod App"
            mock_settings.APP_VERSION = "1.0.0"
            mock_settings.API_V1_PREFIX = "/api/v1"
            mock_settings.API_HOST = "0.0.0.0"
            mock_settings.API_PORT = 8000
            mock_settings.API_WORKERS = 1
            mock_settings.DEBUG = False
            mock_settings.is_production.return_value = True
            mock_settings.HEALTH_CHECK_PATH = "/health"
            mock_settings.METRICS_ENABLED = False
            mock_settings.METRICS_PATH = "/metrics"
            mock_settings.get_cors_allow_origins.return_value = ["https://example.com"]
            mock_settings.CORS_ALLOW_METHODS = ["GET", "POST"]
            mock_settings.CORS_ALLOW_HEADERS = ["*"]
            mock_settings.CORS_ALLOW_CREDENTIALS = True
            mock_settings.RATE_LIMIT_ENABLED = True
            mock_settings.RATE_LIMIT_PER_MINUTE = 60
            mock_settings.RATE_LIMIT_BURST = 100
            mock_settings.REDIS_URL = None
            
            config = get_api_config()
            
            assert config.docs_enabled is False  # Production
            assert config.security.force_https is True  # Production
            assert config.reload is False  # Not DEBUG

    def test_get_cached_api_config(self):
        """Test cached API configuration."""
        config1 = get_cached_api_config()
        config2 = get_cached_api_config()
        
        # Should be the same instance due to lru_cache
        assert config1 is config2