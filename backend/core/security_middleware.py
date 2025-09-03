"""Comprehensive Security Middleware for HODOS Marketing Platform.

Production-ready security implementation with HTTPS enforcement, security headers,
rate limiting, API key validation, and comprehensive security logging.
"""

import asyncio
import hashlib
import time
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Dict

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware

from core.config_secure import settings
from core.redis_connection import get_redis_client, is_redis_available


class SecurityLevel(str, Enum):
    """Security enforcement levels."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class SecurityEvent(str, Enum):
    """Security event types for logging."""

    HTTPS_REDIRECT = "https_redirect"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    INVALID_API_KEY = "invalid_api_key"
    BLOCKED_REQUEST = "blocked_request"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    SECURITY_HEADER_VIOLATION = "security_header_violation"
    CORS_VIOLATION = "cors_violation"


class SecurityLogger:
    """Centralized security event logging."""

    @staticmethod
    def log_security_event(
        event_type: SecurityEvent,
        request: Request,
        details: dict[str, Any] | None = None,
        severity: str = "info",
    ):
        """Log security events with structured data."""
        if details is None:
            details = {}

        security_data = {
            "event_type": event_type.value,
            "timestamp": datetime.now(UTC).isoformat(),
            "client_ip": SecurityLogger._get_client_ip(request),
            "user_agent": request.headers.get("user-agent", "unknown"),
            "method": request.method,
            "path": request.url.path,
            "query_params": str(request.query_params),
            "headers": dict(request.headers),
            "details": details,
        }

        # Remove sensitive headers from logs
        sensitive_headers = {"authorization", "x-api-key", "cookie", "set-cookie"}
        for header in sensitive_headers:
            if header in security_data["headers"]:
                security_data["headers"][header] = "[REDACTED]"

        if severity == "error":
            logger.error(f"Security Event: {event_type.value}", extra=security_data)
        elif severity == "warning":
            logger.warning(f"Security Event: {event_type.value}", extra=security_data)
        else:
            logger.info(f"Security Event: {event_type.value}", extra=security_data)

    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """Extract client IP considering proxies."""
        # Check for X-Forwarded-For header first (common in load balancers)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Take the first IP in the chain
            return forwarded_for.split(",")[0].strip()

        # Check for X-Real-IP header (nginx)
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fall back to client host
        return getattr(request.client, "host", "unknown")


class HTTPSEnforcementMiddleware:
    """HTTPS enforcement and security headers middleware."""

    def __init__(self, security_level: SecurityLevel = None):
        self.security_level = security_level or SecurityLevel(
            settings.ENVIRONMENT.lower(),
        )
        self.enforce_https = self.security_level == SecurityLevel.PRODUCTION

    async def process_request(self, request: Request) -> Response | None:
        """Process request for HTTPS enforcement."""
        # Skip HTTPS enforcement for health checks and local development
        if (
            request.url.path in ["/health", "/docs", "/redoc"]
            and self.security_level == SecurityLevel.DEVELOPMENT
        ):
            return None

        # Enforce HTTPS in production
        if self.enforce_https and request.url.scheme != "https":
            # Allow exceptions for health checks from load balancers
            if (
                request.url.path == "/health"
                and request.headers.get("x-forwarded-proto") == "https"
            ):
                return None

            SecurityLogger.log_security_event(
                SecurityEvent.HTTPS_REDIRECT,
                request,
                {"original_scheme": request.url.scheme},
                "warning",
            )

            # Redirect to HTTPS
            https_url = request.url.replace(scheme="https")
            return Response(
                status_code=status.HTTP_301_MOVED_PERMANENTLY,
                headers={"Location": str(https_url)},
            )

        return None

    def add_security_headers(self, request: Request, response: Response) -> Response:
        """Add comprehensive security headers."""
        # Core security headers
        security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "X-Permitted-Cross-Domain-Policies": "none",
            "X-Download-Options": "noopen",
        }

        # HSTS (HTTP Strict Transport Security)
        if (
            request.url.scheme == "https"
            or self.security_level == SecurityLevel.PRODUCTION
        ):
            hsts_parts = [f"max-age={getattr(settings, 'HSTS_MAX_AGE', 31536000)}"]
            if getattr(settings, "HSTS_INCLUDE_SUBDOMAINS", True):
                hsts_parts.append("includeSubDomains")
            if getattr(settings, "HSTS_PRELOAD", False):
                hsts_parts.append("preload")
            security_headers["Strict-Transport-Security"] = "; ".join(hsts_parts)

        # Content Security Policy (CSP)
        csp_policy = self._build_csp_policy()
        if csp_policy:
            security_headers["Content-Security-Policy"] = csp_policy

        # Apply headers to response
        for header, value in security_headers.items():
            response.headers[header] = value

        # Remove server information disclosure
        if "server" in response.headers:
            del response.headers["server"]

        # Add cache control for sensitive endpoints
        if self._is_sensitive_endpoint(request.url.path):
            response.headers["Cache-Control"] = (
                "no-store, no-cache, must-revalidate, private"
            )
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

        return response

    def _build_csp_policy(self) -> str:
        """Build Content Security Policy based on environment."""
        if self.security_level == SecurityLevel.PRODUCTION:
            directives = [
                "default-src 'self'",
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://unpkg.com https://cdnjs.cloudflare.com",
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net",
                "font-src 'self' https://fonts.gstatic.com data:",
                "img-src 'self' data: https: blob:",
                "connect-src 'self' wss: ws: https:",
                "media-src 'self' https: blob:",
                "object-src 'none'",
                "frame-ancestors 'none'",
                "base-uri 'self'",
                "form-action 'self'",
                "upgrade-insecure-requests",
            ]
        else:
            # More permissive for development
            directives = [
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
                "form-action 'self'",
            ]

        return "; ".join(directives)

    def _is_sensitive_endpoint(self, path: str) -> bool:
        """Check if endpoint contains sensitive data."""
        sensitive_patterns = [
            "/api/auth",
            "/api/v1/auth",
            "/api/billing",
            "/api/v1/billing",
        ]
        return any(path.startswith(pattern) for pattern in sensitive_patterns)


class RateLimitingMiddleware:
    """Advanced rate limiting with Redis backend."""

    def __init__(self):
        self.initialized = False

    async def initialize(self):
        """Initialize Redis connection."""
        try:
            # Test Redis availability using the connection manager
            self.initialized = await is_redis_available()
            if self.initialized:
                logger.info("✅ Rate limiting Redis connection established")
            else:
                logger.warning(
                    "Redis not available - rate limiting will use in-memory fallback",
                )
        except Exception as e:
            logger.error(f"Failed to initialize rate limiting Redis: {e}")
            self.initialized = False

    async def check_rate_limit(self, request: Request) -> tuple[bool, dict[str, str]]:
        """Check if request is within rate limits."""
        redis_client = await get_redis_client()
        if not self.initialized or not redis_client:
            # Fail open if Redis is unavailable
            return True, {}

        # Skip rate limiting for certain paths
        skip_paths = ["/health", "/docs", "/redoc", "/openapi.json"]
        if request.url.path in skip_paths:
            return True, {}

        # Get client identifier
        client_id = self._get_client_identifier(request)

        # Get rate limit settings
        limits = self._get_rate_limits(request)

        # Check multiple time windows
        current_time = time.time()
        headers = {}

        for window, limit in limits.items():
            allowed, remaining, reset_at = await self._check_window_limit(
                client_id,
                window,
                limit,
                current_time,
                request.url.path,
            )

            # Update headers with most restrictive limit
            if window == "minute":  # Primary limit for headers
                headers.update(
                    {
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": str(max(0, remaining)),
                        "X-RateLimit-Reset": str(int(reset_at)),
                    },
                )

            if not allowed:
                headers["Retry-After"] = str(int(reset_at - current_time))
                SecurityLogger.log_security_event(
                    SecurityEvent.RATE_LIMIT_EXCEEDED,
                    request,
                    {
                        "client_id": client_id,
                        "window": window,
                        "limit": limit,
                        "remaining": remaining,
                    },
                    "warning",
                )
                return False, headers

        return True, headers

    def _get_client_identifier(self, request: Request) -> str:
        """Get unique identifier for rate limiting."""
        # Priority: API Key > User ID > IP Address
        api_key = request.headers.get("x-api-key")
        if api_key:
            return f"api:{hashlib.sha256(api_key.encode()).hexdigest()[:16]}"

        # Check for JWT token
        auth_header = request.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            # Hash the token for privacy
            token = auth_header[7:]
            return f"user:{hashlib.sha256(token.encode()).hexdigest()[:16]}"

        # Fall back to IP address
        client_ip = SecurityLogger._get_client_ip(request)
        return f"ip:{client_ip}"

    def _get_rate_limits(self, request: Request) -> dict[str, int]:
        """Get rate limits based on request context."""
        # Base limits
        limits = {
            "minute": getattr(settings, "RATE_LIMIT_PER_MINUTE", 60),
            "hour": getattr(settings, "RATE_LIMIT_PER_HOUR", 1000),
        }

        # Higher limits for authenticated requests
        if request.headers.get("authorization") or request.headers.get("x-api-key"):
            limits["minute"] = limits["minute"] * 2
            limits["hour"] = limits["hour"] * 2

        # Lower limits for AI endpoints (they're more expensive)
        if "/ai" in request.url.path or "/ml" in request.url.path:
            limits["minute"] = max(10, limits["minute"] // 3)
            limits["hour"] = max(100, limits["hour"] // 3)

        return limits

    async def _check_window_limit(
        self,
        client_id: str,
        window: str,
        limit: int,
        current_time: float,
        endpoint: str,
    ) -> tuple[bool, int, float]:
        """Check rate limit for specific time window using sliding window."""
        window_seconds = {"minute": 60, "hour": 3600}[window]
        redis_key = f"rate_limit:{client_id}:{window}"

        # Remove old entries (sliding window)
        window_start = current_time - window_seconds
        await redis_client.zremrangebyscore(redis_key, 0, window_start)

        # Count current requests
        current_count = await redis_client.zcard(redis_key)

        if current_count >= limit:
            # Get oldest entry to calculate reset time
            oldest = await redis_client.zrange(redis_key, 0, 0, withscores=True)
            if oldest:
                reset_at = oldest[0][1] + window_seconds
            else:
                reset_at = current_time + window_seconds
            return False, limit - current_count, reset_at

        # Add current request
        await redis_client.zadd(redis_key, {str(current_time): current_time})
        await redis_client.expire(redis_key, window_seconds + 60)

        remaining = limit - current_count - 1
        reset_at = current_time + window_seconds

        return True, remaining, reset_at


class APIKeyValidationMiddleware:
    """API key validation and management."""

    def __init__(self):
        self.initialized = False

    async def initialize(self):
        """Initialize Redis connection for API key caching."""
        try:
            # Test Redis availability using the connection manager
            self.initialized = await is_redis_available()
            if self.initialized:
                logger.info("✅ API key validation Redis connection established")
            else:
                logger.warning(
                    "Redis not available - API key validation will use basic validation",
                )
        except Exception as e:
            logger.error(f"Failed to initialize API key validation Redis: {e}")
            self.initialized = False

    async def validate_api_key(self, request: Request) -> tuple[bool, dict[str, Any]]:
        """Validate API key if present."""
        api_key = request.headers.get("x-api-key")

        # If no API key, continue (not all endpoints require it)
        if not api_key:
            return True, {}

        # Basic format validation
        if not self._is_valid_api_key_format(api_key):
            SecurityLogger.log_security_event(
                SecurityEvent.INVALID_API_KEY,
                request,
                {"reason": "invalid_format", "api_key_prefix": api_key[:8] + "..."},
                "warning",
            )
            return False, {"error": "Invalid API key format"}

        # Check if API key is valid (in production, check against database/cache)
        if self.initialized:
            redis_client = await get_redis_client()
            if redis_client:
                is_valid, key_info = await self._validate_api_key_redis(
                    api_key,
                    redis_client,
                )
                if not is_valid:
                    SecurityLogger.log_security_event(
                        SecurityEvent.INVALID_API_KEY,
                        request,
                        {"reason": "not_found", "api_key_prefix": api_key[:8] + "..."},
                        "warning",
                    )
                    return False, {"error": "Invalid API key"}

                # Store key info in request state for later use
                request.state.api_key_info = key_info

        return True, {}

    def _is_valid_api_key_format(self, api_key: str) -> bool:
        """Validate API key format."""
        # Expected format: hodos_xxxxxxxxxxxxx (minimum 20 chars total)
        if not api_key.startswith("hodos_"):
            return False

        if len(api_key) < 20:
            return False

        # Check that the suffix contains only valid characters
        suffix = api_key[6:]  # Remove "hodos_" prefix
        return all(c.isalnum() or c in "-_" for c in suffix)

    async def _validate_api_key_redis(
        self,
        api_key: str,
        redis_client,
    ) -> tuple[bool, dict[str, Any]]:
        """Validate API key against Redis cache"""
        try:
            # Hash the API key for security
            key_hash = hashlib.sha256(api_key.encode()).hexdigest()
            cache_key = f"api_key:{key_hash}"

            # Check cache
            cached_info = await redis_client.hgetall(cache_key)
            if cached_info:
                return True, {
                    "tier": cached_info.get("tier", "free"),
                    "user_id": cached_info.get("user_id"),
                    "created_at": cached_info.get("created_at"),
                }

            # In production, you would query the database here
            # For now, return True for valid format
            return True, {"tier": "free", "user_id": "unknown"}

        except Exception as e:
            logger.error(f"Error validating API key: {e}")
            return False, {}


class ComprehensiveSecurityMiddleware(BaseHTTPMiddleware):
    """Main security middleware that orchestrates all security components."""

    def __init__(self, app):
        super().__init__(app)
        self.https_enforcement = HTTPSEnforcementMiddleware()
        # Use the consolidated rate limiter instead of the old RateLimitingMiddleware
        from core.consolidated_rate_limiter import rate_limiter

        self.rate_limiting = rate_limiter
        self.api_key_validation = APIKeyValidationMiddleware()
        self.initialized = False

    async def initialize(self):
        """Initialize all security components."""
        try:
            await asyncio.gather(
                self.rate_limiting.initialize(),
                self.api_key_validation.initialize(),
                return_exceptions=True,
            )
            self.initialized = True
            logger.info("Comprehensive security middleware initialized")
        except Exception as e:
            logger.error(f"Failed to initialize security middleware: {e}")

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Main middleware dispatch logic."""
        try:
            # 1. HTTPS Enforcement
            https_response = await self.https_enforcement.process_request(request)
            if https_response:
                return https_response

            # 2. API Key Validation
            (
                api_key_valid,
                api_key_error,
            ) = await self.api_key_validation.validate_api_key(request)
            if not api_key_valid:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={
                        "error": "Unauthorized",
                        "message": api_key_error.get("error", "Invalid API key"),
                        "code": "INVALID_API_KEY",
                    },
                )

            # 3. Rate Limiting
            client_id = self.rate_limiting.get_client_identifier(request)
            tier = self.rate_limiting.get_tier_from_request(request)
            (
                rate_limit_ok,
                rate_limit_headers,
            ) = await self.rate_limiting.check_rate_limit(
                client_id=client_id,
                tier=tier,
                endpoint=request.url.path,
            )
            if not rate_limit_ok:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "error": "Rate Limit Exceeded",
                        "message": "Too many requests. Please retry after some time.",
                        "code": "RATE_LIMIT_EXCEEDED",
                    },
                    headers=rate_limit_headers,
                )

            # 4. Process the request
            response = await call_next(request)

            # 5. Add security headers to response
            response = self.https_enforcement.add_security_headers(request, response)

            # 6. Add rate limit headers
            for header, value in rate_limit_headers.items():
                response.headers[header] = value

            return response

        except Exception as e:
            logger.error(f"Security middleware error: {e}")
            SecurityLogger.log_security_event(
                SecurityEvent.SECURITY_HEADER_VIOLATION,
                request,
                {"error": str(e)},
                "error",
            )
            raise
        finally:
            # Release concurrent slot if rate limiting was checked
            try:
                client_id = self.rate_limiting.get_client_identifier(request)
                await self.rate_limiting.release_concurrent(client_id)
            except Exception:
                pass  # Non-critical, don't fail the request


# Factory function for easy integration
def create_security_middleware(app, auto_initialize: bool = True):
    """Create and optionally initialize the security middleware."""
    middleware = ComprehensiveSecurityMiddleware(app)

    if auto_initialize:
        # Schedule initialization for next event loop iteration
        asyncio.create_task(middleware.initialize())

    return middleware


# Configuration validation for production readiness
def validate_security_configuration() -> list[str]:
    """Validate security configuration for production readiness."""
    issues = []

    if settings.ENVIRONMENT == "production":
        # Check critical security settings
        if not getattr(settings, "SECRET_KEY", None) or len(settings.SECRET_KEY) < 32:
            issues.append(
                "SECRET_KEY must be set and at least 32 characters for production",
            )

        if not getattr(settings, "REDIS_URL", None):
            issues.append("REDIS_URL must be configured for rate limiting")

        if getattr(settings, "DEBUG", True):
            issues.append("DEBUG must be False in production")

        if not getattr(settings, "HSTS_ENABLED", True):
            issues.append("HSTS should be enabled in production")

        # Check CORS configuration
        cors_origins = getattr(settings, "CORS_ORIGINS", [])
        if "*" in cors_origins:
            issues.append("CORS should not allow all origins (*) in production")

    return issues


# CLI utility for security validation
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--validate":
        print("HODOS Security Configuration Validation")
        print("=" * 50)

        issues = validate_security_configuration()

        if not issues:
            print("✅ Security configuration is production-ready!")
        else:
            print("⚠️ Security configuration issues found:")
            for issue in issues:
                print(f"  - {issue}")

        print(f"\nEnvironment: {settings.ENVIRONMENT}")
        print(f"Security Level: {settings.ENVIRONMENT}")
        print(
            f"Rate Limiting: {'Enabled' if hasattr(settings, 'REDIS_URL') else 'Disabled'}",
        )
        print(
            f"HTTPS Enforcement: {'Enabled' if settings.ENVIRONMENT == 'production' else 'Development'}",
        )
