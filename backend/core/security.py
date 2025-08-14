"""Security utilities for HODOS Marketing Platform"""

import secrets
import string
from typing import Optional, Callable
import hashlib
import hmac
import os
from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

# Password hashing configuration
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Increased from default for better security
)


class SecretGenerator:
    """Utility class for generating secure secrets and tokens"""
    
    @staticmethod
    def generate_secret_key(length: int = 64) -> str:
        """
        Generate a cryptographically secure secret key.
        
        Args:
            length: Length of the secret key (default: 64)
            
        Returns:
            URL-safe secret key string
        """
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def generate_api_key(prefix: str = "hodos", length: int = 32) -> str:
        """
        Generate an API key with optional prefix.
        
        Args:
            prefix: Prefix for the API key (default: "hodos")
            length: Length of the random part (default: 32)
            
        Returns:
            API key in format: prefix_randomstring
        """
        random_part = secrets.token_urlsafe(length)
        return f"{prefix}_{random_part}"
    
    @staticmethod
    def generate_password(
        length: int = 16,
        include_uppercase: bool = True,
        include_lowercase: bool = True,
        include_digits: bool = True,
        include_special: bool = True,
        exclude_ambiguous: bool = True
    ) -> str:
        """
        Generate a secure password with customizable requirements.
        
        Args:
            length: Password length (default: 16)
            include_uppercase: Include uppercase letters
            include_lowercase: Include lowercase letters
            include_digits: Include digits
            include_special: Include special characters
            exclude_ambiguous: Exclude ambiguous characters (0, O, l, I, etc.)
            
        Returns:
            Secure password string
        """
        # Build character set
        chars = ""
        password = []
        
        if include_lowercase:
            lowercase = string.ascii_lowercase
            if exclude_ambiguous:
                lowercase = lowercase.translate(str.maketrans("", "", "l"))
            chars += lowercase
            password.append(secrets.choice(lowercase))
            
        if include_uppercase:
            uppercase = string.ascii_uppercase
            if exclude_ambiguous:
                uppercase = uppercase.translate(str.maketrans("", "", "OI"))
            chars += uppercase
            password.append(secrets.choice(uppercase))
            
        if include_digits:
            digits = string.digits
            if exclude_ambiguous:
                digits = digits.translate(str.maketrans("", "", "01"))
            chars += digits
            password.append(secrets.choice(digits))
            
        if include_special:
            special = "!@#$%^&*()_+-=[]{}|;:,.<>?"
            chars += special
            password.append(secrets.choice(special))
        
        # Fill rest of password
        for _ in range(length - len(password)):
            password.append(secrets.choice(chars))
        
        # Shuffle to avoid predictable patterns
        secrets.SystemRandom().shuffle(password)
        
        return "".join(password)
    
    @staticmethod
    def generate_webhook_secret(length: int = 32) -> str:
        """Generate a webhook secret for validating webhook signatures"""
        return secrets.token_hex(length)
    
    @staticmethod
    def generate_otp_secret() -> str:
        """Generate a secret for OTP/2FA"""
        return secrets.token_hex(20)
    
    @staticmethod
    def generate_session_id() -> str:
        """Generate a secure session ID"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def generate_csrf_token() -> str:
        """Generate a CSRF protection token"""
        return secrets.token_urlsafe(32)


class SecurityValidator:
    """Utility class for validating security requirements"""
    
    @staticmethod
    def validate_password_strength(
        password: str,
        min_length: int = 12,
        require_uppercase: bool = True,
        require_lowercase: bool = True,
        require_digits: bool = True,
        require_special: bool = True
    ) -> tuple[bool, list[str]]:
        """
        Validate password strength against requirements.
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if len(password) < min_length:
            errors.append(f"Password must be at least {min_length} characters long")
            
        if require_uppercase and not any(c.isupper() for c in password):
            errors.append("Password must contain at least one uppercase letter")
            
        if require_lowercase and not any(c.islower() for c in password):
            errors.append("Password must contain at least one lowercase letter")
            
        if require_digits and not any(c.isdigit() for c in password):
            errors.append("Password must contain at least one digit")
            
        if require_special and not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            errors.append("Password must contain at least one special character")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_api_key_format(api_key: str, prefix: str = "hodos") -> bool:
        """Validate API key format"""
        parts = api_key.split("_", 1)
        return len(parts) == 2 and parts[0] == prefix and len(parts[1]) > 20
    
    @staticmethod
    def is_production_ready_secret(secret: str, min_length: int = 32) -> bool:
        """
        Check if a secret is production-ready (not a placeholder).
        
        Args:
            secret: The secret to validate
            min_length: Minimum acceptable length
            
        Returns:
            True if the secret appears to be production-ready
        """
        if not secret or len(secret) < min_length:
            return False
            
        # Check for common placeholder patterns
        placeholders = [
            "changeme", "change-me", "change_me",
            "yoursecret", "your-secret", "your_secret",
            "secret", "password", "default",
            "example", "sample", "test", "demo",
            "xxx", "placeholder", "todo", "fixme",
            "development", "dev", "localhost"
        ]
        
        secret_lower = secret.lower()
        for placeholder in placeholders:
            if placeholder in secret_lower:
                return False
        
        # Check for low entropy (repeated characters)
        if len(set(secret)) < 10:
            return False
            
        return True


class WebhookSecurity:
    """Handle webhook signature validation"""
    
    @staticmethod
    def generate_signature(payload: bytes, secret: str) -> str:
        """Generate HMAC signature for webhook payload"""
        return hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
    
    @staticmethod
    def verify_signature(
        payload: bytes,
        signature: str,
        secret: str,
        time_tolerance: Optional[int] = 300
    ) -> bool:
        """
        Verify webhook signature.
        
        Args:
            payload: The webhook payload
            signature: The signature to verify
            secret: The webhook secret
            time_tolerance: Time tolerance in seconds (optional)
            
        Returns:
            True if signature is valid
        """
        expected_signature = WebhookSecurity.generate_signature(payload, secret)
        return hmac.compare_digest(signature, expected_signature)


# Convenience functions
def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, secret_key: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, secret_key, algorithm="HS256")
    return encoded_jwt


def verify_token(token: str, secret_key: str) -> Optional[dict]:
    """Verify and decode a JWT token"""
    try:
        payload = jwt.decode(token, secret_key, algorithms=["HS256"])
        return payload
    except JWTError:
        return None


class SecurityHeaders(BaseHTTPMiddleware):
    """Middleware to add security headers to all responses."""
    
    def __init__(self, app, settings=None):
        super().__init__(app)
        # Import settings here to avoid circular import
        if settings is None:
            from core.config_secure import settings
        self.settings = settings
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Skip if security headers are disabled
        if not self.settings.SECURITY_HEADERS_ENABLED:
            return response
        
        # Apply configured security headers
        for header, value in self.settings.SECURITY_HEADERS.items():
            response.headers[header] = value
        
        # HSTS - only add on HTTPS connections or in production
        if request.url.scheme == "https" or self.settings.ENVIRONMENT == "production":
            hsts_parts = [f"max-age={self.settings.SECURITY_HSTS_MAX_AGE}"]
            if self.settings.SECURITY_HSTS_INCLUDE_SUBDOMAINS:
                hsts_parts.append("includeSubDomains")
            if self.settings.SECURITY_HSTS_PRELOAD:
                hsts_parts.append("preload")
            response.headers["Strict-Transport-Security"] = "; ".join(hsts_parts)
        
        # Content Security Policy - Enhanced for production use
        csp_directives = [
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com https://cdnjs.cloudflare.com",
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net",
            "font-src 'self' https://fonts.gstatic.com data:",
            "img-src 'self' data: https: blob:",
            "connect-src 'self' wss: ws: https: http://localhost:* http://127.0.0.1:*",
            "media-src 'self' https: blob:",
            "object-src 'none'",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            "upgrade-insecure-requests"
        ]
        
        # In development, be more permissive with CSP
        if self.settings.ENVIRONMENT == "development":
            csp_directives = [
                "default-src 'self'",
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' *",
                "style-src 'self' 'unsafe-inline' *",
                "font-src 'self' data: *",
                "img-src 'self' data: blob: *",
                "connect-src 'self' ws: wss: http: https: *",
                "media-src 'self' blob: *",
                "object-src 'none'",
                "frame-ancestors 'self'",
                "base-uri 'self'",
                "form-action 'self'"
            ]
        
        # Add CSP report URI if configured
        if self.settings.SECURITY_CSP_REPORT_URI:
            csp_directives.append(f"report-uri {self.settings.SECURITY_CSP_REPORT_URI}")
        
        response.headers["Content-Security-Policy"] = "; ".join(csp_directives)
        
        # Remove server header if present (prevents information disclosure)
        if "server" in response.headers:
            del response.headers["server"]
        
        # Add cache control for sensitive endpoints
        if request.url.path.startswith("/api/auth") or request.url.path.startswith("/api/v1/auth"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        
        return response
    
    @staticmethod
    def add_security_headers(app):
        """Static method to add security headers middleware to an app."""
        return SecurityHeaders(app)


async def apply_rate_limit(
    request: Request,
    max_requests: int = 100,
    window: int = 60,
    key_prefix: str = "api"
) -> None:
    """
    Apply rate limiting to a request.
    
    Args:
        request: The incoming request
        max_requests: Maximum number of requests allowed
        window: Time window in seconds
        key_prefix: Prefix for the rate limit key
        
    Raises:
        HTTPException: If rate limit is exceeded
    """
    # This is a placeholder - actual implementation would use Redis or similar
    # to track request counts per IP/user
    pass


# CLI utility for generating secrets
if __name__ == "__main__":
    import sys
    
    print("HODOS Marketing Security Utility")
    print("=" * 50)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--generate-all":
        print("\n# Generated Secrets for .env file:")
        print(f"SECRET_KEY={SecretGenerator.generate_secret_key()}")
        print(f"STRIPE_WEBHOOK_SECRET={SecretGenerator.generate_webhook_secret()}")
        print(f"GHL_WEBHOOK_SECRET={SecretGenerator.generate_webhook_secret()}")
        print(f"SLACK_SIGNING_SECRET={SecretGenerator.generate_webhook_secret()}")
        print(f"\n# Example API Keys:")
        print(f"Example API Key: {SecretGenerator.generate_api_key()}")
        print(f"\n# Example Strong Password:")
        print(f"Password: {SecretGenerator.generate_password()}")
    else:
        print("\nUsage:")
        print("  python -m backend.core.security --generate-all")
        print("\nOr use in Python:")
        print("  from backend.core.security import SecretGenerator")
        print("  secret = SecretGenerator.generate_secret_key()")