"""
Enterprise Security Configuration for Law Firm Marketing Platform
Comprehensive security settings tailored for legal industry requirements.
"""

import secrets
from datetime import timedelta
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class SecurityLevel(str, Enum):
    """Security enforcement levels"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class ComplianceFramework(str, Enum):
    """Legal compliance frameworks"""
    ATTORNEY_CLIENT_PRIVILEGE = "attorney_client_privilege"
    ETHICAL_WALLS = "ethical_walls"
    GDPR = "gdpr"
    CCPA = "ccpa"
    PIPEDA = "pipeda"  # Canada
    SOX = "sox"
    HIPAA = "hipaa"  # For healthcare-related legal work


class AuditLevel(str, Enum):
    """Audit logging levels"""
    MINIMAL = "minimal"          # Basic access logs
    STANDARD = "standard"        # User actions and data access
    COMPREHENSIVE = "comprehensive"  # All operations including data views
    FORENSIC = "forensic"        # Maximum detail for legal investigations


class PasswordPolicy(BaseModel):
    """Password policy configuration"""
    min_length: int = Field(default=14, ge=12)
    max_length: int = Field(default=128, le=256)
    require_uppercase: bool = True
    require_lowercase: bool = True
    require_numbers: bool = True
    require_special_chars: bool = True
    require_unique_chars: int = Field(default=8, ge=4)  # Minimum unique characters
    prevent_reuse: int = Field(default=12, ge=5)  # Previous passwords to check
    max_age_days: int = Field(default=90, ge=30)  # Force password change
    lockout_attempts: int = Field(default=5, ge=3)  # Account lockout threshold
    lockout_duration_minutes: int = Field(default=30, ge=15)
    
    # Legal industry specific
    prevent_client_names: bool = True  # Prevent using client names in passwords
    prevent_case_numbers: bool = True  # Prevent using case numbers


class SessionConfig(BaseModel):
    """Session management configuration"""
    access_token_expire_minutes: int = Field(default=60, ge=15)  # Shorter for law firms
    refresh_token_expire_days: int = Field(default=7, ge=1)
    max_concurrent_sessions: int = Field(default=3, ge=1)  # Limit concurrent access
    session_timeout_minutes: int = Field(default=30, ge=5)  # Idle timeout
    
    # Security features
    enforce_ip_binding: bool = True  # Bind session to IP address
    enforce_device_fingerprinting: bool = True  # Device-based security
    require_mfa_for_privileged: bool = True  # MFA for admin actions
    log_all_sessions: bool = True  # Complete session logging
    
    # Legal industry specific
    attorney_session_expire_minutes: int = Field(default=120, ge=60)  # Longer for attorneys
    paralegal_session_expire_minutes: int = Field(default=60, ge=30)
    admin_session_expire_minutes: int = Field(default=45, ge=15)  # Shortest for admins


class RateLimitConfig(BaseModel):
    """Rate limiting configuration"""
    # Base limits
    requests_per_minute: int = Field(default=60, ge=10)
    requests_per_hour: int = Field(default=1000, ge=100)
    requests_per_day: int = Field(default=10000, ge=1000)
    
    # Endpoint-specific limits
    auth_attempts_per_minute: int = Field(default=5, ge=3)
    auth_attempts_per_hour: int = Field(default=20, ge=10)
    password_reset_per_hour: int = Field(default=3, ge=1)
    
    # API endpoint limits
    ai_requests_per_minute: int = Field(default=20, ge=5)
    bulk_operations_per_hour: int = Field(default=50, ge=10)
    search_requests_per_minute: int = Field(default=30, ge=10)
    
    # Progressive penalties
    progressive_delay_seconds: List[int] = Field(default=[1, 2, 5, 10, 30])
    ban_threshold_violations: int = Field(default=10, ge=5)
    ban_duration_hours: int = Field(default=24, ge=1)


class EncryptionConfig(BaseModel):
    """Encryption and cryptographic configuration"""
    # JWT Configuration
    jwt_algorithm: str = "RS256"  # RSA for better security than HMAC
    jwt_issuer: str = "hodos-law-marketing"
    jwt_audience: str = "hodos-law-clients"
    
    # Database encryption
    database_encryption_at_rest: bool = True
    field_level_encryption: bool = True  # For sensitive client data
    
    # Communication encryption
    min_tls_version: str = "1.2"
    preferred_tls_version: str = "1.3"
    cipher_suites: List[str] = Field(default=[
        "TLS_AES_256_GCM_SHA384",
        "TLS_CHACHA20_POLY1305_SHA256",
        "TLS_AES_128_GCM_SHA256",
        "ECDHE-RSA-AES256-GCM-SHA384",
        "ECDHE-RSA-AES128-GCM-SHA256"
    ])
    
    # Key management
    key_rotation_days: int = Field(default=90, ge=30)
    backup_key_count: int = Field(default=3, ge=2)


class AuditConfig(BaseModel):
    """Audit logging configuration"""
    audit_level: AuditLevel = AuditLevel.COMPREHENSIVE
    log_retention_days: int = Field(default=2555, ge=365)  # 7 years for legal
    
    # What to audit
    log_authentication: bool = True
    log_authorization_failures: bool = True
    log_data_access: bool = True
    log_data_modifications: bool = True
    log_administrative_actions: bool = True
    log_system_configuration_changes: bool = True
    log_file_uploads_downloads: bool = True
    
    # Legal industry specific
    log_client_data_access: bool = True
    log_attorney_client_communications: bool = True
    log_billing_information_access: bool = True
    log_case_document_access: bool = True
    
    # Audit trail protection
    audit_log_signing: bool = True  # Digital signature for tamper detection
    audit_log_encryption: bool = True
    audit_log_immutability: bool = True  # Blockchain or immutable storage


class ComplianceConfig(BaseModel):
    """Legal compliance configuration"""
    enabled_frameworks: List[ComplianceFramework] = Field(default=[
        ComplianceFramework.ATTORNEY_CLIENT_PRIVILEGE,
        ComplianceFramework.ETHICAL_WALLS,
        ComplianceFramework.GDPR
    ])
    
    # Data handling
    data_retention_years: int = Field(default=7, ge=5)  # Legal requirement
    data_destruction_after_retention: bool = True
    automatic_data_classification: bool = True
    
    # Access controls
    attorney_client_privilege_enforcement: bool = True
    ethical_wall_enforcement: bool = True
    need_to_know_basis: bool = True
    
    # Reporting
    compliance_reporting_frequency_days: int = Field(default=30, ge=7)
    breach_notification_window_hours: int = Field(default=24, ge=1)
    
    # International compliance
    cross_border_data_restrictions: bool = True
    data_sovereignty_enforcement: bool = True


class SecurityHeaders(BaseModel):
    """Security headers configuration"""
    # HSTS
    hsts_max_age_seconds: int = Field(default=31536000, ge=86400)  # 1 year minimum
    hsts_include_subdomains: bool = True
    hsts_preload: bool = False  # Enable when ready for preload list
    
    # CSP
    content_security_policy: Dict[str, str] = Field(default={
        "default-src": "'self'",
        "script-src": "'self' 'unsafe-inline' https://cdn.jsdelivr.net",
        "style-src": "'self' 'unsafe-inline' https://fonts.googleapis.com",
        "font-src": "'self' https://fonts.gstatic.com data:",
        "img-src": "'self' data: https: blob:",
        "connect-src": "'self' wss: ws: https:",
        "media-src": "'self' https: blob:",
        "object-src": "'none'",
        "frame-ancestors": "'none'",
        "base-uri": "'self'",
        "form-action": "'self'",
        "upgrade-insecure-requests": ""
    })
    
    # Additional headers
    additional_headers: Dict[str, str] = Field(default={
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "geolocation=(), microphone=(), camera=(), payment=()",
        "X-Permitted-Cross-Domain-Policies": "none",
        "X-Download-Options": "noopen",
        "X-DNS-Prefetch-Control": "off",
        "X-Robots-Tag": "noindex, nofollow"  # Prevent search engine indexing
    })


class LawFirmSecuritySettings(BaseSettings):
    """Comprehensive security settings for law firm marketing platform"""
    
    # Basic application settings
    app_name: str = "HODOS Law Marketing Platform"
    version: str = "2.0.0"
    environment: SecurityLevel = SecurityLevel.DEVELOPMENT
    
    # Core security
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(64))
    encryption_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    signing_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    
    # Feature configuration
    password_policy: PasswordPolicy = Field(default_factory=PasswordPolicy)
    session_config: SessionConfig = Field(default_factory=SessionConfig)
    rate_limit_config: RateLimitConfig = Field(default_factory=RateLimitConfig)
    encryption_config: EncryptionConfig = Field(default_factory=EncryptionConfig)
    audit_config: AuditConfig = Field(default_factory=AuditConfig)
    compliance_config: ComplianceConfig = Field(default_factory=ComplianceConfig)
    security_headers: SecurityHeaders = Field(default_factory=SecurityHeaders)
    
    # External service configuration
    redis_url: str = "redis://localhost:6379/0"
    redis_ssl: bool = False
    redis_password: Optional[str] = None
    
    database_url: str = "postgresql://user:pass@localhost/hodos_law"
    database_ssl_mode: str = "require"  # Always require SSL for law firms
    
    # Monitoring and alerting
    security_monitoring_enabled: bool = True
    real_time_threat_detection: bool = True
    automated_incident_response: bool = True
    
    # CORS for law firm websites
    cors_origins: List[str] = Field(default=[])  # Must be explicitly configured
    cors_allow_credentials: bool = True
    cors_max_age: int = 86400  # 24 hours
    
    class Config:
        env_file = ".env.security"
        env_file_encoding = "utf-8"
        case_sensitive = True
        validate_assignment = True
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._validate_production_settings()
    
    def _validate_production_settings(self):
        """Validate settings for production deployment"""
        if self.environment == SecurityLevel.PRODUCTION:
            if len(self.secret_key) < 64:
                raise ValueError("Production secret key must be at least 64 characters")
            
            if "localhost" in self.database_url:
                raise ValueError("Production database cannot use localhost")
            
            if self.database_ssl_mode != "require":
                raise ValueError("Production database must require SSL")
            
            if not self.cors_origins:
                raise ValueError("CORS origins must be configured for production")
            
            if "*" in self.cors_origins:
                raise ValueError("CORS cannot allow all origins in production")
    
    @property
    def is_production(self) -> bool:
        return self.environment == SecurityLevel.PRODUCTION
    
    @property
    def is_development(self) -> bool:
        return self.environment == SecurityLevel.DEVELOPMENT
    
    def get_session_expire_minutes(self, role: str) -> int:
        """Get session expiration based on role"""
        role_timeouts = {
            "attorney": self.session_config.attorney_session_expire_minutes,
            "paralegal": self.session_config.paralegal_session_expire_minutes,
            "admin": self.session_config.admin_session_expire_minutes,
            "user": self.session_config.access_token_expire_minutes
        }
        return role_timeouts.get(role.lower(), self.session_config.access_token_expire_minutes)


# Global security settings instance
security_settings = LawFirmSecuritySettings()