"""API Gateway middleware for centralized security, rate limiting."""

import hashlib
import hmac
import json
import secrets
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import redis.asyncio as redis
from fastapi import HTTPException, Request, Response, status
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings
from .consolidated_rate_limiter import RateLimitTier, rate_limiter
from .session_middleware import get_current_session

# Rate limit tier thresholds
ENTERPRISE_RATE_THRESHOLD = 1000
PROFESSIONAL_RATE_THRESHOLD = 300
STARTER_RATE_THRESHOLD = 120


class APIKey(BaseModel):
    """API Key model."""

    key_id: str
    key_hash: str
    name: str
    user_id: str
    permissions: list[str] = []
    rate_limit_per_minute: int = 1000
    is_active: bool = True
    created_at: datetime
    last_used: datetime | None = None
    expires_at: datetime | None = None


class APIGatewayMiddleware(BaseHTTPMiddleware):
    """Centralized API gateway for security, authentication, and API management."""

    def __init__(self, app, redis_url: str | None = None):
        super().__init__(app)
        self.redis_url = redis_url or settings.REDIS_URL
        self.redis_client: redis.Redis | None = None
        # Use the global consolidated rate limiter
        self.rate_limiter = rate_limiter

    async def get_redis_client(self) -> redis.Redis:
        """Get Redis client for API key storage."""
        if not self.redis_client:
            self.redis_client = redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
                max_connections=20,
                retry_on_timeout=True,
            )
        return self.redis_client

    async def dispatch(self, request: Request, call_next):
        """Process request through API gateway."""
        start_time = time.time()

        try:
            # Skip gateway for health check and static files
            if self._should_skip_gateway(request):
                return await call_next(request)

            # Rate limiting (global)
            await self._check_global_rate_limit(request)

            # API key authentication
            api_key_data = await self._authenticate_api_key(request)

            # Session authentication (if no API key)
            if not api_key_data:
                session_data = get_current_session(request)
                if not session_data and self._requires_authentication(request):
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Authentication required",
                    )

            # API versioning check
            self._validate_api_version(request)

            # Request signing validation (for sensitive endpoints)
            if self._requires_request_signing(request):
                await self._validate_request_signature(request, api_key_data)

            # Add security headers to request context
            request.state.api_key_data = api_key_data
            request.state.gateway_start_time = start_time

            # Process request
            response = await call_next(request)

            # Add security headers to response
            self._add_security_headers(response)

            # Log API usage
            await self._log_api_usage(request, response, time.time() - start_time)

            return response

        except HTTPException:
            raise
        except Exception as e:
            # Log error and return generic error response
            await self._log_error(request, e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error",
            ) from e

    def _should_skip_gateway(self, request: Request) -> bool:
        """Check if request should bypass gateway processing."""
        skip_paths = [
            "/health",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/static",
        ]
        return any(request.url.path.startswith(path) for path in skip_paths)

    async def _check_global_rate_limit(self, request: Request) -> None:
        """Check global rate limiting."""
        client_ip = self._get_client_ip(request)
        client_id = f"global:{client_ip}"

        # Global rate limit using enterprise tier (highest limits)
        allowed, headers = await self.rate_limiter.check_rate_limit(
            client_id=client_id,
            tier=RateLimitTier.ENTERPRISE,  # High limits for API gateway
            endpoint=request.url.path,
        )

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers=headers,
            )

    async def _authenticate_api_key(self, request: Request) -> APIKey | None:
        """Authenticate request using API key."""
        # Check for API key in headers
        api_key = request.headers.get("x-api-key") or request.headers.get(
            "authorization",
        )

        if api_key and api_key.startswith("Bearer "):
            api_key = api_key[7:]  # Remove "Bearer " prefix

        if not api_key:
            return None

        # Validate API key
        api_key_data = await self._get_api_key(api_key)
        if not api_key_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key",
            )

        # Check if API key is active
        if not api_key_data.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key is disabled",
            )

        # Check expiration
        if api_key_data.expires_at and api_key_data.expires_at < datetime.now(UTC):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key has expired",
            )

        # API key specific rate limiting
        client_id = f"api_key:{api_key_data.key_id}"

        # Map API key rate limits to tiers (simplified approach)
        if api_key_data.rate_limit_per_minute >= ENTERPRISE_RATE_THRESHOLD:
            tier = RateLimitTier.ENTERPRISE
        elif api_key_data.rate_limit_per_minute >= PROFESSIONAL_RATE_THRESHOLD:
            tier = RateLimitTier.PROFESSIONAL
        elif api_key_data.rate_limit_per_minute >= STARTER_RATE_THRESHOLD:
            tier = RateLimitTier.STARTER
        else:
            tier = RateLimitTier.FREE

        allowed, headers = await self.rate_limiter.check_rate_limit(
            client_id=client_id,
            tier=tier,
            endpoint=request.url.path,
        )

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="API key rate limit exceeded",
                headers=headers,
            )

        # Update last used timestamp
        await self._update_api_key_last_used(api_key_data.key_id)

        return api_key_data

    async def _get_api_key(self, key: str) -> APIKey | None:
        """Get API key data from Redis."""
        redis_client = await self.get_redis_client()

        # Hash the key to find the stored data
        key_hash = self._hash_api_key(key)

        # Look up by hash
        key_data = await redis_client.get(f"api_key_hash:{key_hash}")
        if not key_data:
            return None

        try:
            data = json.loads(key_data)
            return APIKey(**data)
        except Exception:
            return None

    async def _update_api_key_last_used(self, key_id: str) -> None:
        """Update API key last used timestamp."""
        redis_client = await self.get_redis_client()

        # Update last used in the key data
        key_data = await redis_client.get(f"api_key:{key_id}")
        if key_data:
            try:
                data = json.loads(key_data)
                data["last_used"] = datetime.now(UTC).isoformat()
                await redis_client.set(f"api_key:{key_id}", json.dumps(data))

                # Also update in hash lookup
                api_key = APIKey(**data)
                await redis_client.set(
                    f"api_key_hash:{api_key.key_hash}",
                    json.dumps(data),
                )
            except Exception:
                pass

    def _requires_authentication(self, request: Request) -> bool:
        """Check if endpoint requires authentication."""
        # Public endpoints that don't require authentication
        public_paths = [
            "/api/v1/auth/register",
            "/api/v1/auth/token",
            "/api/v1/auth/forgot-password",
            "/health",
            "/docs",
            "/redoc",
        ]
        return not any(request.url.path.startswith(path) for path in public_paths)

    def _validate_api_version(self, request: Request) -> None:
        """Validate API version from headers or path."""
        api_version = request.headers.get("api-version")

        # Extract version from path if not in headers
        if not api_version and request.url.path.startswith("/api/v"):
            path_parts = request.url.path.split("/")
            if len(path_parts) >= 3 and path_parts[2].startswith("v"):
                api_version = path_parts[2]

        # For now, we support v1 and v2
        supported_versions = ["v1", "v2"]

        if api_version and api_version not in supported_versions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported API version: {api_version}",
            )

    def _requires_request_signing(self, request: Request) -> bool:
        """Check if endpoint requires request signing."""
        # Sensitive endpoints that require request signing
        sensitive_endpoints = [
            "/api/v1/billing",
            "/api/v1/admin",
            "/api/v1/users/delete",
            "/api/v1/integrations/oauth",
        ]
        return any(request.url.path.startswith(path) for path in sensitive_endpoints)

    async def _validate_request_signature(
        self,
        request: Request,
        api_key_data: APIKey | None,
    ) -> None:
        """Validate HMAC request signature for sensitive endpoints."""
        if not api_key_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key required for signed requests",
            )

        # Get signature from headers
        signature = request.headers.get("x-signature")
        timestamp = request.headers.get("x-timestamp")

        if not signature or not timestamp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing signature or timestamp headers",
            )

        # Check timestamp (prevent replay attacks)
        try:
            request_time = int(timestamp)
            current_time = int(time.time())
            if abs(current_time - request_time) > 300:  # 5 minutes tolerance
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Request timestamp too old",
                )
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid timestamp format",
            )

        # Get request body for signature validation
        body = await request.body()

        # Create signature string
        string_to_sign = f"{request.method}{request.url.path}{timestamp}{body.decode()}"

        # Calculate expected signature using API key as secret
        expected_signature = hmac.new(
            api_key_data.key_hash.encode(),
            string_to_sign.encode(),
            hashlib.sha256,
        ).hexdigest()

        # Compare signatures
        if not hmac.compare_digest(signature, expected_signature):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid request signature",
            )

    def _add_security_headers(self, response: Response) -> None:
        """Add security headers to response."""
        if settings.SECURITY_HEADERS_ENABLED:
            # HSTS
            if settings.HSTS_ENABLED:
                response.headers["Strict-Transport-Security"] = (
                    f"max-age={settings.HSTS_MAX_AGE}; includeSubDomains; preload"
                )

            # Content Security Policy
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' https:; "
                "connect-src 'self' https:; "
                "frame-ancestors 'none'"
            )

            # Other security headers
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-XSS-Protection"] = "1; mode=block"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            response.headers["Permissions-Policy"] = (
                "geolocation=(), microphone=(), camera=(), "
                "fullscreen=(self), payment=()"
            )

    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address."""
        # Check for forwarded headers (when behind proxy/load balancer)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        return request.client.host if request.client else "unknown"

    async def _log_api_usage(
        self,
        request: Request,
        response: Response,
        duration: float,
    ) -> None:
        """Log API usage for monitoring and analytics."""
        redis_client = await self.get_redis_client()

        # Create usage log entry
        log_entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": round(duration * 1000, 2),
            "client_ip": self._get_client_ip(request),
            "user_agent": request.headers.get("user-agent", ""),
            "api_key_id": getattr(request.state, "api_key_data", {}).get("key_id"),
            "user_id": getattr(request.state, "session_data", {}).get("user_id"),
        }

        # Store in Redis list (keep last 10000 entries)
        await redis_client.lpush("api_usage_logs", json.dumps(log_entry))
        await redis_client.ltrim("api_usage_logs", 0, 9999)

        # Update usage statistics
        date_key = datetime.now(UTC).strftime("%Y-%m-%d")
        hour_key = datetime.now(UTC).strftime("%Y-%m-%d-%H")

        pipe = redis_client.pipeline()
        pipe.hincrby(f"api_stats:{date_key}", "total_requests", 1)
        pipe.hincrby(f"api_stats:{date_key}", f"status_{response.status_code}", 1)
        pipe.hincrby(f"api_stats:{hour_key}", "total_requests", 1)
        pipe.expire(f"api_stats:{date_key}", 86400 * 30)  # Keep 30 days
        pipe.expire(f"api_stats:{hour_key}", 86400 * 7)  # Keep 7 days
        await pipe.execute()

    async def _log_error(self, request: Request, error: Exception) -> None:
        """Log errors for monitoring."""
        redis_client = await self.get_redis_client()

        error_log = {
            "timestamp": datetime.now(UTC).isoformat(),
            "method": request.method,
            "path": request.url.path,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "client_ip": self._get_client_ip(request),
            "user_agent": request.headers.get("user-agent", ""),
        }

        await redis_client.lpush("api_error_logs", json.dumps(error_log))
        await redis_client.ltrim("api_error_logs", 0, 999)

    @staticmethod
    def _hash_api_key(key: str) -> str:
        """Hash API key for secure storage."""
        return hashlib.sha256(key.encode()).hexdigest()


class APIKeyManager:
    """Manage API keys for users."""

    def __init__(self, redis_url: str | None = None):
        self.redis_url = redis_url or settings.REDIS_URL
        self.redis_client: redis.Redis | None = None

    async def get_redis_client(self) -> redis.Redis:
        """Get Redis client."""
        if not self.redis_client:
            self.redis_client = redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
        return self.redis_client

    async def create_api_key(
        self,
        user_id: str,
        name: str,
        permissions: list[str] | None = None,
        rate_limit_per_minute: int = 1000,
        expires_in_days: int | None = None,
    ) -> tuple[str, APIKey]:
        """Create new API key for user."""
        # Generate secure API key
        api_key = f"hk_{secrets.token_urlsafe(32)}"
        key_hash = APIGatewayMiddleware._hash_api_key(api_key)
        key_id = secrets.token_urlsafe(16)

        # Calculate expiration
        expires_at = None
        if expires_in_days:
            expires_at = datetime.now(UTC) + timedelta(days=expires_in_days)

        # Create API key object
        api_key_data = APIKey(
            key_id=key_id,
            key_hash=key_hash,
            name=name,
            user_id=user_id,
            permissions=permissions or [],
            rate_limit_per_minute=rate_limit_per_minute,
            created_at=datetime.now(UTC),
            expires_at=expires_at,
        )

        # Store in Redis
        redis_client = await self.get_redis_client()
        key_json = api_key_data.model_dump_json()

        pipe = redis_client.pipeline()
        # Store by key_id for management
        pipe.set(f"api_key:{key_id}", key_json)
        # Store by hash for authentication
        pipe.set(f"api_key_hash:{key_hash}", key_json)
        # Add to user's key list
        pipe.sadd(f"user_api_keys:{user_id}", key_id)

        # Set expiration if specified
        if expires_at:
            expiry_seconds = int((expires_at - datetime.now(UTC)).total_seconds())
            pipe.expire(f"api_key:{key_id}", expiry_seconds)
            pipe.expire(f"api_key_hash:{key_hash}", expiry_seconds)

        await pipe.execute()

        return api_key, api_key_data

    async def revoke_api_key(self, key_id: str, user_id: str) -> bool:
        """Revoke API key."""
        redis_client = await self.get_redis_client()

        # Get key data first
        key_data = await redis_client.get(f"api_key:{key_id}")
        if not key_data:
            return False

        try:
            api_key = APIKey.model_validate_json(key_data)
            if api_key.user_id != user_id:
                return False  # User doesn't own this key

            # Delete from Redis
            pipe = redis_client.pipeline()
            pipe.delete(f"api_key:{key_id}")
            pipe.delete(f"api_key_hash:{api_key.key_hash}")
            pipe.srem(f"user_api_keys:{user_id}", key_id)
            await pipe.execute()

            return True
        except Exception:
            return False

    async def list_user_api_keys(self, user_id: str) -> list[APIKey]:
        """List all API keys for user."""
        redis_client = await self.get_redis_client()

        key_ids = await redis_client.smembers(f"user_api_keys:{user_id}")
        api_keys = []

        for key_id in key_ids:
            key_data = await redis_client.get(f"api_key:{key_id}")
            if key_data:
                try:
                    api_key = APIKey.model_validate_json(key_data)
                    api_keys.append(api_key)
                except Exception:
                    # Clean up invalid key
                    await redis_client.srem(f"user_api_keys:{user_id}", key_id)

        return api_keys

    async def get_api_usage_stats(self, days: int = 7) -> dict[str, Any]:
        """Get API usage statistics."""
        redis_client = await self.get_redis_client()
        stats = {}

        for i in range(days):
            date = (datetime.now(UTC) - timedelta(days=i)).strftime("%Y-%m-%d")
            day_stats = await redis_client.hgetall(f"api_stats:{date}")
            if day_stats:
                stats[date] = {k: int(v) for k, v in day_stats.items()}

        return stats

    def generate_api_key(self) -> str:
        """Generate a new API key."""
        return f"hk_{secrets.token_urlsafe(32)}"

    def validate_api_key(self, api_key: str) -> bool:
        """Validate an API key synchronously for testing."""
        try:
            # In production, this would check Redis
            # For testing, validate format
            if not api_key or not api_key.startswith("hk_"):
                return False

            # Check if it's in our test keys
            if hasattr(self, "api_keys"):
                key_hash = hashlib.sha256(api_key.encode()).hexdigest()
                return key_hash in self.api_keys and self.api_keys[key_hash].get(
                    "active",
                    False,
                )

            # Valid format
            return len(api_key) > 10
        except Exception:
            return False


# Global API key manager instance
api_key_manager = APIKeyManager()
