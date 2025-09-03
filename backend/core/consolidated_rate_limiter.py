"""Consolidated Production-Ready Rate Limiter.

Single, clean rate limiter combining the best features from multiple implementations:
- Redis primary storage with in-memory fallback
- Sliding window algorithm for accurate rate limiting
- User tier-based limits with endpoint multipliers
- Clear rate limit headers
- Simple, maintainable, and reliable

Consolidates:
- core/rate_limiter.py (tier-based limits, multiple strategies)
- core/enhanced_rate_limiter.py (Redis + memory fallback)
- middleware/rate_limit.py (middleware integration)
- agents/utils/rate_limiter.py (simple token bucket)
- core/adaptive_limiter.py (adaptive features - simplified)
- core/security_middleware.py (basic rate limiting)
"""

import asyncio
import time
from collections import defaultdict, deque
from enum import Enum
from functools import wraps

from fastapi import Request, status
from fastapi.responses import JSONResponse
from loguru import logger

from core.config import settings

try:
    import redis.asyncio as redis

    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None


class RateLimitTier(str, Enum):
    """User tiers for rate limiting."""

    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class ConsolidatedRateLimiter:
    """Production-ready rate limiter with Redis primary and memory fallback."""

    def __init__(self):
        self.redis_client: redis.Redis | None = None
        self.redis_available = False
        self.memory_fallback = InMemoryRateLimiter()

        # Tier-based limits (requests per time period)
        self.tier_limits = {
            RateLimitTier.FREE: {"per_minute": 60, "per_hour": 1000, "concurrent": 5},
            RateLimitTier.STARTER: {
                "per_minute": 120,
                "per_hour": 5000,
                "concurrent": 10,
            },
            RateLimitTier.PROFESSIONAL: {
                "per_minute": 300,
                "per_hour": 15000,
                "concurrent": 25,
            },
            RateLimitTier.ENTERPRISE: {
                "per_minute": 1000,
                "per_hour": 50000,
                "concurrent": 100,
            },
        }

        # Endpoint cost multipliers (some endpoints cost more)
        self.endpoint_costs = {
            "/api/v1/ai": 5,  # AI endpoints cost 5x
            "/api/v1/ml": 3,  # ML endpoints cost 3x
            "/api/v1/analytics": 2,  # Analytics cost 2x
            "/api/v1/admin": 2,  # Admin endpoints cost 2x
            "/health": 0,  # Health check is free
            "/metrics": 0,  # Metrics are free
        }

    async def initialize(self) -> None:
        """Initialize the rate limiter with Redis connection."""
        try:
            if not REDIS_AVAILABLE:
                logger.warning(
                    "Redis not available - using memory fallback for rate limiting",
                )
                self.redis_available = False
                return

            redis_url = getattr(settings, "REDIS_URL", None)
            if not redis_url:
                logger.warning("REDIS_URL not configured - using memory fallback")
                self.redis_available = False
                return

            self.redis_client = redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_keepalive=True,
                retry_on_timeout=True,
            )

            # Test connection
            await self.redis_client.ping()
            self.redis_available = True
            logger.info("✅ Consolidated rate limiter initialized with Redis")

        except Exception as e:
            logger.warning(f"Failed to connect to Redis for rate limiting: {e}")
            logger.info("Using in-memory fallback for rate limiting")
            self.redis_available = False

    async def check_rate_limit(
        self,
        client_id: str,
        tier: RateLimitTier = RateLimitTier.FREE,
        endpoint: str = "/",
        cost_override: int | None = None,
    ) -> tuple[bool, dict[str, str]]:
        """Check if request is within rate limits.

        Args:
            client_id: Unique identifier for the client
            tier: User's rate limit tier
            endpoint: The API endpoint being accessed
            cost_override: Override the calculated cost for this request

        Returns:
            Tuple of (allowed, headers_dict)

        """
        # Skip rate limiting for free endpoints
        if endpoint in ["/health", "/metrics", "/docs", "/redoc", "/openapi.json"]:
            return True, {}

        # Calculate request cost
        cost = (
            cost_override
            if cost_override is not None
            else self._calculate_cost(endpoint)
        )
        if cost == 0:
            return True, {}

        # Get tier limits
        limits = self.tier_limits.get(tier, self.tier_limits[RateLimitTier.FREE])

        try:
            if self.redis_available and self.redis_client:
                return await self._check_redis_rate_limit(client_id, limits, cost)
            else:
                return await self._check_memory_rate_limit(client_id, limits, cost)
        except Exception as e:
            logger.error(f"Rate limit check failed: {e}")
            # Fail open - allow request but log the error
            return True, {"X-RateLimit-Status": "error"}

    async def _check_redis_rate_limit(
        self,
        client_id: str,
        limits: dict[str, int],
        cost: int,
    ) -> tuple[bool, dict[str, str]]:
        """Check rate limit using Redis with sliding window."""
        current_time = int(time.time())

        # Check minute and hour limits
        for window_name, limit in [
            ("minute", limits["per_minute"]),
            ("hour", limits["per_hour"]),
        ]:
            window_seconds = 60 if window_name == "minute" else 3600
            key = f"rate_limit:{client_id}:{window_name}"

            try:
                # Use pipeline for atomic operations
                pipe = self.redis_client.pipeline()

                # Remove old entries (sliding window)
                pipe.zremrangebyscore(key, 0, current_time - window_seconds)

                # Count current requests
                pipe.zcard(key)

                # Execute pipeline to get current count
                results = await pipe.execute()
                current_count = results[1]

                if current_count + cost > limit:
                    # Rate limit exceeded
                    retry_after = window_seconds
                    remaining = max(0, limit - current_count)

                    headers = {
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": str(remaining),
                        "X-RateLimit-Reset": str(current_time + retry_after),
                        "X-RateLimit-Window": window_name,
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Cost": str(cost),
                    }

                    logger.warning(
                        f"Rate limit exceeded for {client_id}: {current_count + cost}/{limit} in {window_name}",
                    )
                    return False, headers

                # Add current request
                score = current_time + (
                    cost / 1000.0
                )  # Slight offset for multiple requests
                await self.redis_client.zadd(key, {str(score): score})
                await self.redis_client.expire(key, window_seconds + 60)

            except Exception as e:
                logger.error(f"Redis rate limit check failed: {e}")
                # Fall back to memory limiter
                self.redis_available = False
                return await self._check_memory_rate_limit(client_id, limits, cost)

        # Check concurrent requests
        concurrent_key = f"concurrent:{client_id}"
        try:
            current_concurrent = await self.redis_client.incr(concurrent_key)
            await self.redis_client.expire(concurrent_key, 300)  # 5 minute expiry

            if current_concurrent > limits["concurrent"]:
                await self.redis_client.decr(concurrent_key)  # Rollback
                headers = {
                    "X-RateLimit-Concurrent-Limit": str(limits["concurrent"]),
                    "X-RateLimit-Concurrent-Current": str(current_concurrent),
                    "Retry-After": "60",
                }
                return False, headers
        except Exception:
            pass  # Non-critical, continue

        # Success - return headers
        remaining_minute = max(
            0,
            limits["per_minute"] - (await self._get_current_count(client_id, "minute")),
        )
        headers = {
            "X-RateLimit-Limit": str(limits["per_minute"]),
            "X-RateLimit-Remaining": str(remaining_minute),
            "X-RateLimit-Reset": str(current_time + 60),
            "X-RateLimit-Window": "minute",
            "X-RateLimit-Cost": str(cost),
        }

        return True, headers

    async def _check_memory_rate_limit(
        self,
        client_id: str,
        limits: dict[str, int],
        cost: int,
    ) -> tuple[bool, dict[str, str]]:
        """Check rate limit using in-memory fallback."""
        return await self.memory_fallback.check_rate_limit(client_id, limits, cost)

    async def _get_current_count(self, client_id: str, window: str) -> int:
        """Get current request count for a window."""
        try:
            current_time = int(time.time())
            window_seconds = 60 if window == "minute" else 3600
            key = f"rate_limit:{client_id}:{window}"

            await self.redis_client.zremrangebyscore(
                key,
                0,
                current_time - window_seconds,
            )
            return await self.redis_client.zcard(key)
        except Exception:
            return 0

    async def release_concurrent(self, client_id: str) -> None:
        """Release a concurrent request slot."""
        if self.redis_available and self.redis_client:
            try:
                concurrent_key = f"concurrent:{client_id}"
                await self.redis_client.decr(concurrent_key)
            except Exception:
                pass  # Non-critical

    def _calculate_cost(self, endpoint: str) -> int:
        """Calculate the cost multiplier for an endpoint."""
        # Check exact matches first
        if endpoint in self.endpoint_costs:
            return self.endpoint_costs[endpoint]

        # Check prefix matches
        for prefix, cost in self.endpoint_costs.items():
            if endpoint.startswith(prefix):
                return cost

        return 1  # Default cost

    def get_tier_from_request(self, request: Request) -> RateLimitTier:
        """Determine user tier from request."""
        # Check for API key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            # TODO: Look up tier from database based on API key
            return RateLimitTier.PROFESSIONAL  # Default for API keys

        # Check for authenticated user
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            # TODO: Extract user from JWT and look up tier
            return RateLimitTier.STARTER  # Default for authenticated users

        return RateLimitTier.FREE  # Default for anonymous users

    def get_client_identifier(self, request: Request) -> str:
        """Get unique identifier for the client."""
        # Try authenticated user ID
        if hasattr(request.state, "user_id"):
            return f"user:{request.state.user_id}"

        # Try API key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"api:{api_key[:12]}"  # Use prefix for safety

        # Fall back to IP address
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        else:
            client_ip = request.client.host if request.client else "unknown"

        return f"ip:{client_ip}"


class InMemoryRateLimiter:
    """In-memory rate limiter fallback when Redis is unavailable."""

    def __init__(self):
        self.request_history: dict[str, dict[str, deque]] = defaultdict(
            lambda: {"minute": deque(), "hour": deque()},
        )
        self.concurrent_requests: dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()

    async def check_rate_limit(
        self,
        client_id: str,
        limits: dict[str, int],
        cost: int,
    ) -> tuple[bool, dict[str, str]]:
        """Check rate limit using in-memory storage."""
        async with self._lock:
            current_time = time.time()

            # Clean old entries and check limits
            for window_name, limit in [
                ("minute", limits["per_minute"]),
                ("hour", limits["per_hour"]),
            ]:
                window_seconds = 60 if window_name == "minute" else 3600
                history = self.request_history[client_id][window_name]

                # Remove old entries
                cutoff_time = current_time - window_seconds
                while history and history[0] < cutoff_time:
                    history.popleft()

                # Check if adding cost would exceed limit
                current_count = sum(
                    1 for _ in history
                )  # Each entry represents 1 cost unit
                if current_count + cost > limit:
                    retry_after = int(window_seconds)
                    remaining = max(0, limit - current_count)

                    headers = {
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": str(remaining),
                        "X-RateLimit-Reset": str(int(current_time + retry_after)),
                        "X-RateLimit-Window": window_name,
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Type": "memory-fallback",
                        "X-RateLimit-Cost": str(cost),
                    }

                    logger.warning(
                        f"Memory rate limit exceeded for {client_id}: {current_count + cost}/{limit} in {window_name}",
                    )
                    return False, headers

            # Check concurrent requests
            if self.concurrent_requests[client_id] >= limits["concurrent"]:
                headers = {
                    "X-RateLimit-Concurrent-Limit": str(limits["concurrent"]),
                    "X-RateLimit-Concurrent-Current": str(
                        self.concurrent_requests[client_id],
                    ),
                    "X-RateLimit-Type": "memory-fallback",
                    "Retry-After": "60",
                }
                return False, headers

            # Success - record the request
            for window_name in ["minute", "hour"]:
                history = self.request_history[client_id][window_name]
                for _ in range(cost):  # Add cost number of entries
                    history.append(current_time)

            self.concurrent_requests[client_id] += 1

            # Schedule cleanup of concurrent counter
            asyncio.create_task(self._cleanup_concurrent(client_id))

            # Return success headers
            remaining_minute = max(
                0,
                limits["per_minute"] - len(self.request_history[client_id]["minute"]),
            )
            headers = {
                "X-RateLimit-Limit": str(limits["per_minute"]),
                "X-RateLimit-Remaining": str(remaining_minute),
                "X-RateLimit-Reset": str(int(current_time + 60)),
                "X-RateLimit-Window": "minute",
                "X-RateLimit-Type": "memory-fallback",
                "X-RateLimit-Cost": str(cost),
            }

            return True, headers

    async def _cleanup_concurrent(self, client_id: str):
        """Clean up concurrent request counter after a delay."""
        await asyncio.sleep(1)  # Short delay to simulate request processing
        if self.concurrent_requests[client_id] > 0:
            self.concurrent_requests[client_id] -= 1


def rate_limit(tier: str = "free"):
    """Decorator for applying rate limits to FastAPI endpoints.
    
    Args:
        tier: The rate limit tier to apply ("free", "starter", "professional", "enterprise")
        
    Usage:
        @rate_limit(tier="premium")  # Maps to "professional" tier
        async def my_endpoint():
            pass
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # The rate limiting is handled by the middleware
            # This decorator is just for marking endpoints with their tier requirements
            # The actual rate limiting happens in rate_limit_middleware
            return await func(*args, **kwargs)
        
        # Store the tier requirement on the function for middleware to access
        # Map "premium" to "professional" for backwards compatibility
        tier_mapping = {
            "premium": "professional",
            "standard": "starter"
        }
        wrapper._rate_limit_tier = tier_mapping.get(tier, tier)
        return wrapper
    return decorator


# Global rate limiter instance
rate_limiter = ConsolidatedRateLimiter()


async def rate_limit_middleware(request: Request, call_next):
    """FastAPI middleware for rate limiting."""
    # Get client info
    client_id = rate_limiter.get_client_identifier(request)
    tier = rate_limiter.get_tier_from_request(request)
    
    # Try to get the endpoint's specific tier requirement from the decorator
    endpoint_tier = None
    try:
        # Get the route handler function
        for route in request.app.routes:
            if hasattr(route, 'path_regex') and route.path_regex.match(request.url.path):
                if hasattr(route, 'endpoint') and hasattr(route.endpoint, '_rate_limit_tier'):
                    endpoint_tier = route.endpoint._rate_limit_tier
                    break
    except Exception:
        pass  # If we can't determine endpoint tier, use default
    
    # Use the more restrictive tier (endpoint requirement vs user tier)
    if endpoint_tier:
        tier_hierarchy = {
            "free": 0,
            "starter": 1,
            "professional": 2,
            "enterprise": 3
        }
        user_level = tier_hierarchy.get(tier.value if hasattr(tier, 'value') else str(tier), 0)
        required_level = tier_hierarchy.get(endpoint_tier, 0)
        
        # Use the endpoint's required tier if user tier is sufficient
        if user_level >= required_level:
            if endpoint_tier in ["free", "starter", "professional", "enterprise"]:
                tier = RateLimitTier(endpoint_tier)

    # Check rate limit
    allowed, headers = await rate_limiter.check_rate_limit(
        client_id=client_id,
        tier=tier,
        endpoint=request.url.path,
    )

    if not allowed:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": "Rate limit exceeded",
                "message": "Too many requests. Please retry after the specified time.",
                "retry_after": headers.get("Retry-After"),
                "documentation": f"{settings.API_URL}/docs#rate-limiting"
                if hasattr(settings, "API_URL")
                else None,
            },
            headers=headers,
        )

    try:
        # Process request
        response = await call_next(request)

        # Add rate limit headers
        for header, value in headers.items():
            response.headers[header] = value

        return response
    finally:
        # Release concurrent slot
        await rate_limiter.release_concurrent(client_id)


# For backwards compatibility
async def initialize_rate_limiter():
    """Initialize the global rate limiter."""
    await rate_limiter.initialize()
