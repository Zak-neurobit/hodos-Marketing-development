import warnings
from functools import lru_cache

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "HODOS Marketing"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False
    APP_DOMAIN: str = "hodos.ai"

    # Environment
    ENVIRONMENT: str = Field(default="development", description="Current environment")

    # Security
    SECRET_KEY: str = Field(
        default="",
        description="Secret key for JWT encoding - MUST be set in production",
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database - Scaled for 100+ Law Firms
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./hodos_dev.db",
        description="Primary database connection URL",
    )
    DATABASE_READ_URL: str = Field(
        default="",
        description="Read replica database URL (optional for load balancing)",
    )

    # Production Connection Pool Settings (100+ Law Firms)
    DATABASE_POOL_SIZE: int = Field(
        default=50,
        description="Base connection pool size for high concurrency",
    )
    DATABASE_MAX_OVERFLOW: int = Field(
        default=100,
        description="Max overflow connections (150 total max)",
    )
    DATABASE_POOL_TIMEOUT: int = Field(
        default=20,
        description="Reduced pool timeout for faster failover",
    )
    DATABASE_POOL_RECYCLE: int = Field(
        default=1800,
        description="Shorter recycle time for connection freshness (30 min)",
    )
    DATABASE_POOL_PRE_PING: bool = Field(
        default=True,
        description="Validate connections before use",
    )

    # Advanced Pool Settings
    DATABASE_MAX_RETRIES: int = Field(
        default=3,
        description="Max connection retry attempts",
    )
    DATABASE_RETRY_BACKOFF: float = Field(
        default=0.5,
        description="Retry backoff multiplier (exponential)",
    )
    DATABASE_HEALTH_CHECK_INTERVAL: int = Field(
        default=30,
        description="Health check interval in seconds",
    )
    DATABASE_SLOW_QUERY_THRESHOLD: float = Field(
        default=2.0,
        description="Slow query threshold in seconds",
    )

    # Read/Write Splitting
    DATABASE_READ_SPLIT_ENABLED: bool = Field(
        default=False,
        description="Enable read/write query splitting",
    )
    DATABASE_READ_SPLIT_RATIO: float = Field(
        default=0.7,
        description="Ratio of read queries to route to read replica (0.0-1.0)",
    )

    # Law Firm Optimizations
    DATABASE_LAW_FIRM_BATCH_SIZE: int = Field(
        default=100,
        description="Batch size for law firm bulk operations",
    )
    DATABASE_CASE_DATA_CACHE_TTL: int = Field(
        default=300,
        description="Case data cache TTL in seconds",
    )
    DATABASE_DOCUMENT_UPLOAD_TIMEOUT: int = Field(
        default=300,
        description="Document upload timeout in seconds",
    )

    # Circuit Breaker Settings
    DATABASE_CIRCUIT_BREAKER_ENABLED: bool = Field(
        default=True,
        description="Enable database circuit breaker",
    )
    DATABASE_CIRCUIT_FAILURE_THRESHOLD: int = Field(
        default=5,
        description="Failures before opening circuit breaker",
    )
    DATABASE_CIRCUIT_RECOVERY_TIMEOUT: int = Field(
        default=60,
        description="Circuit breaker recovery timeout in seconds",
    )
    DATABASE_CIRCUIT_EXPECTED_RECOVERY_TIME: int = Field(
        default=30,
        description="Expected recovery time for half-open state",
    )

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # CORS
    CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:3001",
            "http://localhost:3002",
        ],
        description="Allowed CORS origins",
    )

    # AI Services
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    ELEVENLABS_API_KEY: str = Field(
        default="",
        description="ElevenLabs API key for audio generation",
    )
    OPENAI_MODEL: str = Field(
        default="gpt-4-turbo-preview",
        description="OpenAI model to use",
    )

    # AWS Settings
    AWS_ACCESS_KEY: str = Field(default="", description="AWS access key")
    AWS_ACCESS_KEY_ID: str = Field(default="", description="AWS access key ID")
    AWS_SECRET_KEY: str = Field(default="", description="AWS secret key")
    AWS_SECRET_ACCESS_KEY: str = Field(default="", description="AWS secret access key")
    AWS_REGION: str = Field(default="us-east-2", description="AWS region")

    # Platform APIs
    FACEBOOK_APP_ID: str | None = Field(default=None, description="Facebook App ID")
    FACEBOOK_APP_SECRET: str | None = Field(
        default=None,
        description="Facebook App Secret",
    )
    GOOGLE_ADS_DEVELOPER_TOKEN: str | None = Field(
        default=None,
        description="Google Ads Developer Token",
    )
    GOOGLE_ADS_CLIENT_ID: str | None = Field(
        default=None,
        description="Google Ads Client ID",
    )
    GOOGLE_ADS_CLIENT_SECRET: str | None = Field(
        default=None,
        description="Google Ads Client Secret",
    )
    GOOGLE_ADS_REFRESH_TOKEN: str | None = Field(
        default=None,
        description="Google Ads Refresh Token",
    )
    TIKTOK_APP_ID: str | None = Field(default=None, description="TikTok App ID")
    TIKTOK_APP_SECRET: str | None = Field(default=None, description="TikTok App Secret")
    LINKEDIN_CLIENT_ID: str | None = Field(
        default=None,
        description="LinkedIn Client ID",
    )
    LINKEDIN_CLIENT_SECRET: str | None = Field(
        default=None,
        description="LinkedIn Client Secret",
    )

    # Storage
    S3_BUCKET_NAME: str | None = Field(default=None, description="S3 Bucket Name")

    # Email
    SENDGRID_API_KEY: str | None = Field(default=None, description="SendGrid API Key")
    DEFAULT_FROM_EMAIL: str = Field(
        default="noreply@hodos.ai",
        description="Default from email",
    )
    DEFAULT_FROM_NAME: str = Field(
        default="HODOS Marketing",
        description="Default from name",
    )
    SUPPORT_EMAIL: str = Field(default="support@hodos.ai", description="Support email")
    FRONTEND_URL: str = Field(
        default="https://app.hodos.ai",
        description="Frontend URL",
    )

    # Monitoring
    SENTRY_DSN: str | None = Field(
        default=None,
        description="Sentry DSN for error tracking",
    )
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FORMAT: str = Field(default="json", description="Log format (json or text)")

    # OpenTelemetry Tracing
    TRACING_ENABLED: bool = Field(
        default=True,
        description="Enable OpenTelemetry tracing",
    )
    JAEGER_ENDPOINT: str = Field(
        default="http://localhost:14268/api/traces",
        description="Jaeger collector endpoint",
    )
    OTLP_ENDPOINT: str | None = Field(
        default=None,
        description="OTLP endpoint for trace export",
    )
    TRACING_SERVICE_NAME: str = Field(
        default="hodos-marketing",
        description="Service name for tracing",
    )
    TRACING_SERVICE_VERSION: str = Field(
        default="1.0.0",
        description="Service version for tracing",
    )
    TRACING_SAMPLING_RATE: float = Field(
        default=0.01,
        description="Trace sampling rate (0.0-1.0)",
    )
    TRACING_CONSOLE_EXPORT: bool = Field(
        default=False,
        description="Export traces to console",
    )
    TRACING_BATCH_TIMEOUT: int = Field(
        default=30000,
        description="Batch export timeout in milliseconds",
    )
    TRACING_MAX_EXPORT_BATCH_SIZE: int = Field(
        default=512,
        description="Maximum batch size for export",
    )
    TRACING_EXPORT_TIMEOUT: int = Field(
        default=30000,
        description="Export timeout in milliseconds",
    )
    TRACING_SCHEDULE_DELAY: int = Field(
        default=5000,
        description="Schedule delay in milliseconds",
    )
    TRACING_MAX_QUEUE_SIZE: int = Field(
        default=2048,
        description="Maximum queue size for spans",
    )

    # Stripe
    STRIPE_SECRET_KEY: str = Field(default="", description="Stripe Secret Key")
    STRIPE_PUBLISHABLE_KEY: str = Field(
        default="",
        description="Stripe Publishable Key",
    )
    STRIPE_WEBHOOK_SECRET: str = Field(default="", description="Stripe Webhook Secret")

    # GoHighLevel Integration
    GHL_API_KEY: str | None = Field(default=None, description="GoHighLevel API Key")
    GHL_LOCATION_ID: str | None = Field(
        default=None,
        description="GoHighLevel Location ID",
    )
    GHL_WEBHOOK_SECRET: str | None = Field(
        default=None,
        description="GoHighLevel Webhook Secret",
    )

    # SSO
    GOOGLE_CLIENT_ID: str | None = Field(
        default=None,
        description="Google OAuth Client ID",
    )
    GOOGLE_CLIENT_SECRET: str | None = Field(
        default=None,
        description="Google OAuth Client Secret",
    )
    MICROSOFT_CLIENT_ID: str | None = Field(
        default=None,
        description="Microsoft OAuth Client ID",
    )
    MICROSOFT_CLIENT_SECRET: str | None = Field(
        default=None,
        description="Microsoft OAuth Client Secret",
    )

    # Google Ads API (YouTube Ads) - Note: Duplicate fields removed
    GOOGLE_ADS_LOGIN_CUSTOMER_ID: str | None = Field(
        default=None,
        description="Google Ads Login Customer ID",
    )

    # Integration settings
    API_URL: str = Field(default="https://api.hodos.ai", description="API Base URL")
    SLACK_CLIENT_ID: str = Field(default="", description="Slack Client ID")
    SLACK_CLIENT_SECRET: str = Field(default="", description="Slack Client Secret")
    SLACK_SIGNING_SECRET: str = Field(default="", description="Slack Signing Secret")

    # Security Settings
    SECURITY_HEADERS_ENABLED: bool = Field(
        default=True,
        description="Enable security headers",
    )
    HSTS_ENABLED: bool = Field(default=True, description="Enable HSTS")
    HSTS_MAX_AGE: int = Field(default=31536000, description="HSTS max age")
    SESSION_COOKIE_SECURE: bool = Field(
        default=True,
        description="Secure session cookies",
    )
    SESSION_COOKIE_HTTPONLY: bool = Field(
        default=True,
        description="HTTP-only session cookies",
    )
    SESSION_COOKIE_SAMESITE: str = Field(
        default="lax",
        description="SameSite cookie attribute",
    )

    # Password Policy
    PASSWORD_MIN_LENGTH: int = Field(default=12, description="Minimum password length")
    PASSWORD_REQUIRE_UPPERCASE: bool = Field(
        default=True,
        description="Require uppercase in passwords",
    )
    PASSWORD_REQUIRE_LOWERCASE: bool = Field(
        default=True,
        description="Require lowercase in passwords",
    )
    PASSWORD_REQUIRE_DIGITS: bool = Field(
        default=True,
        description="Require digits in passwords",
    )
    PASSWORD_REQUIRE_SPECIAL: bool = Field(
        default=True,
        description="Require special chars in passwords",
    )

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = Field(default=True, description="Enable rate limiting")
    RATE_LIMIT_PER_MINUTE: int = Field(default=60, description="Rate limit per minute")

    # Feature Flags
    ENABLE_WEBSOCKETS: bool = Field(
        default=True,
        description="Enable WebSocket support",
    )
    ENABLE_AI_AGENTS: bool = Field(default=True, description="Enable AI agents")
    ENABLE_EMAIL_MARKETING: bool = Field(
        default=True,
        description="Enable email marketing",
    )
    ENABLE_SOCIAL_MEDIA: bool = Field(
        default=True,
        description="Enable social media features",
    )
    ENABLE_ANALYTICS: bool = Field(default=True, description="Enable analytics")

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v, info: ValidationInfo):
        """Validate SECRET_KEY is set properly for production."""
        MIN_SECRET_KEY_LENGTH = 32
        if info.data.get("ENVIRONMENT") == "production":
            if not v or len(v) < MIN_SECRET_KEY_LENGTH:
                raise ValueError(
                    f"SECRET_KEY must be set and at least {MIN_SECRET_KEY_LENGTH} characters long in production. "
                    "Generate with: python -c 'import secrets; print(secrets.token_urlsafe(64))'",
                )

            # Check for common insecure patterns
            insecure_patterns = [
                "development",
                "secret",
                "key",
                "change",
                "your",
                "example",
                "default",
                "test",
                "demo",
            ]
            if any(pattern in v.lower() for pattern in insecure_patterns):
                raise ValueError(
                    "SECRET_KEY appears to be a placeholder. Please generate a secure key for production.",
                )
        elif not v:
            # For development, generate a temporary key if not set
            import secrets

            v = secrets.token_urlsafe(32)
            warnings.warn(
                "SECRET_KEY not set. Generated temporary key for development. "
                "Set SECRET_KEY in .env for production.",
                UserWarning,
                stacklevel=2,
            )
        return v

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v, info: ValidationInfo):
        """Validate database URL for production."""
        if info.data.get("ENVIRONMENT") == "production" and "sqlite" in v:
            warnings.warn(
                "SQLite detected in production. Consider using PostgreSQL for better performance and reliability.",
                UserWarning,
                stacklevel=2,
            )
        return v

    @field_validator("OPENAI_API_KEY")
    @classmethod
    def validate_openai_key(cls, v, info: ValidationInfo):
        """Validate OpenAI API key."""
        if info.data.get("ENABLE_AI_AGENTS", True) and not v:
            warnings.warn(
                "OPENAI_API_KEY not set. AI features will be disabled.",
                UserWarning,
                stacklevel=2,
            )
        return v

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("SESSION_COOKIE_SECURE")
    @classmethod
    def validate_secure_cookies(cls, v, info: ValidationInfo):
        """Validate secure cookie settings."""
        if info.data.get("ENVIRONMENT") == "production" and not v:
            warnings.warn(
                "SESSION_COOKIE_SECURE should be True in production when using HTTPS.",
                UserWarning,
                stacklevel=2,
            )
        return v

    def validate_production_config(self) -> list[str]:
        """Validate all production-critical settings."""
        issues = []

        if self.ENVIRONMENT == "production":
            # Check critical security settings
            if self.DEBUG:
                issues.append("DEBUG must be False in production")

            MIN_SECRET_KEY_LENGTH = 32
            if not self.SECRET_KEY or len(self.SECRET_KEY) < MIN_SECRET_KEY_LENGTH:
                issues.append("SECRET_KEY must be set and secure")

            if "sqlite" in self.DATABASE_URL:
                issues.append("SQLite not recommended for production")

            if not self.SESSION_COOKIE_SECURE:
                issues.append("SESSION_COOKIE_SECURE should be True for HTTPS")

            # Check API keys for enabled features
            if self.ENABLE_EMAIL_MARKETING and not self.SENDGRID_API_KEY:
                issues.append(
                    "SENDGRID_API_KEY required when email marketing is enabled",
                )

            if self.ENABLE_AI_AGENTS and not self.OPENAI_API_KEY:
                issues.append(
                    "OPENAI_API_KEY required when AI agents are enabled"
                )

            # Check monitoring
            if not self.SENTRY_DSN:
                issues.append(
                    "SENTRY_DSN recommended for production error tracking"
                )

        return issues

    class Config:
        env_file = ".env"
        case_sensitive = True
        # Allow extra fields from environment
        extra = "allow"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    settings = Settings()

    # Validate production config on startup
    if settings.ENVIRONMENT == "production":
        issues = settings.validate_production_config()
        if issues:
            warnings.warn(
                "Production configuration issues detected:\n"
                + "\n".join(f"- {issue}" for issue in issues),
                UserWarning,
                stacklevel=2,
            )

    return settings


# Create settings instance
settings = get_settings()
