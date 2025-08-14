
from pydantic_settings import BaseSettings
from pydantic import Field, validator
import os
import warnings
from typing import Optional, List
from functools import lru_cache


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
        description="Secret key for JWT encoding - MUST be set in production"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./hodos_dev.db",
        description="Database connection URL"
    )
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 0
    DB_POOL_PRE_PING: bool = True

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # CORS
    CORS_ORIGINS: List[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:3001", "http://localhost:3002"],
        description="Allowed CORS origins"
    )

    # AI Services
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    OPENAI_MODEL: str = Field(default="gpt-4-turbo-preview", description="OpenAI model to use")

    # Platform APIs
    FACEBOOK_APP_ID: Optional[str] = Field(default=None, description="Facebook App ID")
    FACEBOOK_APP_SECRET: Optional[str] = Field(default=None, description="Facebook App Secret")
    GOOGLE_ADS_DEVELOPER_TOKEN: Optional[str] = Field(default=None, description="Google Ads Developer Token")
    GOOGLE_ADS_CLIENT_ID: Optional[str] = Field(default=None, description="Google Ads Client ID")
    GOOGLE_ADS_CLIENT_SECRET: Optional[str] = Field(default=None, description="Google Ads Client Secret")
    GOOGLE_ADS_REFRESH_TOKEN: Optional[str] = Field(default=None, description="Google Ads Refresh Token")
    TIKTOK_APP_ID: Optional[str] = Field(default=None, description="TikTok App ID")
    TIKTOK_APP_SECRET: Optional[str] = Field(default=None, description="TikTok App Secret")
    LINKEDIN_CLIENT_ID: Optional[str] = Field(default=None, description="LinkedIn Client ID")
    LINKEDIN_CLIENT_SECRET: Optional[str] = Field(default=None, description="LinkedIn Client Secret")

    # Storage
    AWS_ACCESS_KEY_ID: Optional[str] = Field(default=None, description="AWS Access Key")
    AWS_SECRET_ACCESS_KEY: Optional[str] = Field(default=None, description="AWS Secret Key")
    AWS_REGION: str = Field(default="us-east-1", description="AWS Region")
    S3_BUCKET_NAME: Optional[str] = Field(default=None, description="S3 Bucket Name")

    # Email
    SENDGRID_API_KEY: Optional[str] = Field(default=None, description="SendGrid API Key")
    DEFAULT_FROM_EMAIL: str = Field(default="noreply@hodos.ai", description="Default from email")
    DEFAULT_FROM_NAME: str = Field(default="HODOS Marketing", description="Default from name")
    SUPPORT_EMAIL: str = Field(default="support@hodos.ai", description="Support email")
    FRONTEND_URL: str = Field(default="https://app.hodos.ai", description="Frontend URL")

    # Monitoring
    SENTRY_DSN: Optional[str] = Field(default=None, description="Sentry DSN for error tracking")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FORMAT: str = Field(default="json", description="Log format (json or text)")

    # Stripe
    STRIPE_SECRET_KEY: str = Field(default="", description="Stripe Secret Key")
    STRIPE_PUBLISHABLE_KEY: str = Field(default="", description="Stripe Publishable Key")
    STRIPE_WEBHOOK_SECRET: str = Field(default="", description="Stripe Webhook Secret")

    # GoHighLevel Integration
    GHL_API_KEY: Optional[str] = Field(default=None, description="GoHighLevel API Key")
    GHL_LOCATION_ID: Optional[str] = Field(default=None, description="GoHighLevel Location ID")
    GHL_WEBHOOK_SECRET: Optional[str] = Field(default=None, description="GoHighLevel Webhook Secret")

    # SSO
    GOOGLE_CLIENT_ID: Optional[str] = Field(default=None, description="Google OAuth Client ID")
    GOOGLE_CLIENT_SECRET: Optional[str] = Field(default=None, description="Google OAuth Client Secret")
    MICROSOFT_CLIENT_ID: Optional[str] = Field(default=None, description="Microsoft OAuth Client ID")
    MICROSOFT_CLIENT_SECRET: Optional[str] = Field(default=None, description="Microsoft OAuth Client Secret")

    # Google Ads API (YouTube Ads) - Note: Duplicate fields removed
    GOOGLE_ADS_LOGIN_CUSTOMER_ID: Optional[str] = Field(default=None, description="Google Ads Login Customer ID")

    # Integration settings
    API_URL: str = Field(default="https://api.hodos.ai", description="API Base URL")
    SLACK_CLIENT_ID: str = Field(default="", description="Slack Client ID")
    SLACK_CLIENT_SECRET: str = Field(default="", description="Slack Client Secret")
    SLACK_SIGNING_SECRET: str = Field(default="", description="Slack Signing Secret")
    
    # Security Settings
    SECURITY_HEADERS_ENABLED: bool = Field(default=True, description="Enable security headers")
    HSTS_ENABLED: bool = Field(default=True, description="Enable HSTS")
    HSTS_MAX_AGE: int = Field(default=31536000, description="HSTS max age")
    SESSION_COOKIE_SECURE: bool = Field(default=True, description="Secure session cookies")
    SESSION_COOKIE_HTTPONLY: bool = Field(default=True, description="HTTP-only session cookies")
    SESSION_COOKIE_SAMESITE: str = Field(default="lax", description="SameSite cookie attribute")
    
    # Password Policy
    PASSWORD_MIN_LENGTH: int = Field(default=12, description="Minimum password length")
    PASSWORD_REQUIRE_UPPERCASE: bool = Field(default=True, description="Require uppercase in passwords")
    PASSWORD_REQUIRE_LOWERCASE: bool = Field(default=True, description="Require lowercase in passwords")
    PASSWORD_REQUIRE_DIGITS: bool = Field(default=True, description="Require digits in passwords")
    PASSWORD_REQUIRE_SPECIAL: bool = Field(default=True, description="Require special chars in passwords")
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = Field(default=True, description="Enable rate limiting")
    RATE_LIMIT_PER_MINUTE: int = Field(default=60, description="Rate limit per minute")
    
    # Feature Flags
    ENABLE_WEBSOCKETS: bool = Field(default=True, description="Enable WebSocket support")
    ENABLE_AI_AGENTS: bool = Field(default=True, description="Enable AI agents")
    ENABLE_EMAIL_MARKETING: bool = Field(default=True, description="Enable email marketing")
    ENABLE_SOCIAL_MEDIA: bool = Field(default=True, description="Enable social media features")
    ENABLE_ANALYTICS: bool = Field(default=True, description="Enable analytics")

    @validator("SECRET_KEY")
    def validate_secret_key(cls, v, values):
        """Validate SECRET_KEY is set properly for production"""
        if values.get("ENVIRONMENT") == "production":
            if not v or len(v) < 32:
                raise ValueError(
                    "SECRET_KEY must be set and at least 32 characters long in production. "
                    "Generate with: python -c 'import secrets; print(secrets.token_urlsafe(64))'"
                )
            
            # Check for common insecure patterns
            insecure_patterns = [
                "development", "secret", "key", "change", "your",
                "example", "default", "test", "demo"
            ]
            if any(pattern in v.lower() for pattern in insecure_patterns):
                raise ValueError(
                    "SECRET_KEY appears to be a placeholder. Please generate a secure key for production."
                )
        elif not v:
            # For development, generate a temporary key if not set
            import secrets
            v = secrets.token_urlsafe(32)
            warnings.warn(
                "SECRET_KEY not set. Generated temporary key for development. "
                "Set SECRET_KEY in .env for production.",
                UserWarning
            )
        return v
    
    @validator("DATABASE_URL")
    def validate_database_url(cls, v, values):
        """Validate database URL for production"""
        if values.get("ENVIRONMENT") == "production" and "sqlite" in v:
            warnings.warn(
                "SQLite detected in production. Consider using PostgreSQL for better performance and reliability.",
                UserWarning
            )
        return v
    
    @validator("OPENAI_API_KEY")
    def validate_openai_key(cls, v, values):
        """Validate OpenAI API key"""
        if values.get("ENABLE_AI_AGENTS", True) and not v:
            warnings.warn(
                "OPENAI_API_KEY not set. AI features will be disabled.",
                UserWarning
            )
        return v
    
    @validator("CORS_ORIGINS", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string or list"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    @validator("SESSION_COOKIE_SECURE")
    def validate_secure_cookies(cls, v, values):
        """Validate secure cookie settings"""
        if values.get("ENVIRONMENT") == "production" and not v:
            warnings.warn(
                "SESSION_COOKIE_SECURE should be True in production when using HTTPS.",
                UserWarning
            )
        return v
    
    def validate_production_config(self) -> List[str]:
        """Validate all production-critical settings"""
        issues = []
        
        if self.ENVIRONMENT == "production":
            # Check critical security settings
            if self.DEBUG:
                issues.append("DEBUG must be False in production")
            
            if not self.SECRET_KEY or len(self.SECRET_KEY) < 32:
                issues.append("SECRET_KEY must be set and secure")
            
            if "sqlite" in self.DATABASE_URL:
                issues.append("SQLite not recommended for production")
            
            if not self.SESSION_COOKIE_SECURE:
                issues.append("SESSION_COOKIE_SECURE should be True for HTTPS")
            
            # Check API keys for enabled features
            if self.ENABLE_EMAIL_MARKETING and not self.SENDGRID_API_KEY:
                issues.append("SENDGRID_API_KEY required when email marketing is enabled")
            
            if self.ENABLE_AI_AGENTS and not self.OPENAI_API_KEY:
                issues.append("OPENAI_API_KEY required when AI agents are enabled")
            
            # Check monitoring
            if not self.SENTRY_DSN:
                issues.append("SENTRY_DSN recommended for production error tracking")
        
        return issues
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        # Allow extra fields from environment
        extra = "allow"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    settings = Settings()
    
    # Validate production config on startup
    if settings.ENVIRONMENT == "production":
        issues = settings.validate_production_config()
        if issues:
            warnings.warn(
                f"Production configuration issues detected:\n" + "\n".join(f"- {issue}" for issue in issues),
                UserWarning
            )
    
    return settings


# Create settings instance
settings = get_settings()
