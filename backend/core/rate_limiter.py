"""
Rate Limiter
Advanced API rate limiting with multiple strategies and usage analytics
"""

import time
import asyncio
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timedelta
from enum import Enum
import redis.asyncio as redis
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from loguru import logger
import json
from collections import defaultdict

from core.config import settings


class RateLimitStrategy(str, Enum):
    """Rate limiting strategies"""
    FIXED_WINDOW = "fixed_window"
    SLIDING_WINDOW = "sliding_window"
    TOKEN_BUCKET = "token_bucket"
    LEAKY_BUCKET = "leaky_bucket"
    ADAPTIVE = "adaptive"


class RateLimitTier(str, Enum):
    """User tiers for rate limiting"""
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    CUSTOM = "custom"


class RateLimitConfig:
    """Rate limit configuration by tier"""
    
    LIMITS = {
        RateLimitTier.FREE: {
            "requests_per_minute": 60,
            "requests_per_hour": 1000,
            "requests_per_day": 10000,
            "burst_size": 10,
            "concurrent_requests": 5,
            "ai_requests_per_hour": 50,
            "webhook_deliveries_per_hour": 100
        },
        RateLimitTier.STARTER: {
            "requests_per_minute": 120,
            "requests_per_hour": 5000,
            "requests_per_day": 50000,
            "burst_size": 20,
            "concurrent_requests": 10,
            "ai_requests_per_hour": 200,
            "webhook_deliveries_per_hour": 500
        },
        RateLimitTier.PROFESSIONAL: {
            "requests_per_minute": 300,
            "requests_per_hour": 15000,
            "requests_per_day": 150000,
            "burst_size": 50,
            "concurrent_requests": 25,
            "ai_requests_per_hour": 1000,
            "webhook_deliveries_per_hour": 2000
        },
        RateLimitTier.ENTERPRISE: {
            "requests_per_minute": 1000,
            "requests_per_hour": 50000,
            "requests_per_day": 500000,
            "burst_size": 100,
            "concurrent_requests": 100,
            "ai_requests_per_hour": 5000,
            "webhook_deliveries_per_hour": 10000
        },
        RateLimitTier.CUSTOM: {
            # Custom limits loaded from database
        }
    }
    
    # Endpoint-specific multipliers (some endpoints cost more)
    ENDPOINT_COSTS = {
        "/api/v1/ai": 5,  # AI endpoints cost 5x
        "/api/v1/ml": 3,  # ML endpoints cost 3x
        "/api/v1/analytics": 2,  # Analytics endpoints cost 2x
        "/api/v1/webhooks/test": 0,  # Free endpoint
    }


class RateLimiter:
    """Advanced rate limiter with multiple strategies"""
    
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self.strategy = RateLimitStrategy.SLIDING_WINDOW
        self.usage_buffer: Dict[str, List[Dict]] = defaultdict(list)
        self.flush_interval = 60  # Flush usage data every minute
        
    async def initialize(self):
        """Initialize the rate limiter"""
        self.redis = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            decode_responses=True
        )
        
        # Start usage data flusher
        asyncio.create_task(self._usage_flusher())
        
        logger.info("Rate limiter initialized")
        
    async def check_rate_limit(
        self,
        key: str,
        tier: RateLimitTier,
        endpoint: str,
        cost: Optional[int] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """Check if request is within rate limits"""
        
        limits = RateLimitConfig.LIMITS.get(tier, RateLimitConfig.LIMITS[RateLimitTier.FREE])
        
        # Calculate endpoint cost
        if cost is None:
            cost = self._get_endpoint_cost(endpoint)
            
        # Check different time windows
        checks = [
            ("minute", limits["requests_per_minute"], 60),
            ("hour", limits["requests_per_hour"], 3600),
            ("day", limits["requests_per_day"], 86400)
        ]
        
        current_time = time.time()
        headers = {}
        
        for window_name, limit, window_seconds in checks:
            if self.strategy == RateLimitStrategy.SLIDING_WINDOW:
                allowed, remaining, reset_at = await self._check_sliding_window(
                    key, window_name, limit, window_seconds, cost, current_time
                )
            elif self.strategy == RateLimitStrategy.TOKEN_BUCKET:
                allowed, remaining, reset_at = await self._check_token_bucket(
                    key, window_name, limit, window_seconds, cost, current_time
                )
            else:  # FIXED_WINDOW
                allowed, remaining, reset_at = await self._check_fixed_window(
                    key, window_name, limit, window_seconds, cost, current_time
                )
                
            # Update headers with the most restrictive limit
            if window_name == "hour":  # Primary limit for headers
                headers.update({
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": str(max(0, remaining)),
                    "X-RateLimit-Reset": str(int(reset_at)),
                    "X-RateLimit-Cost": str(cost)
                })
                
            if not allowed:
                headers["Retry-After"] = str(int(reset_at - current_time))
                return False, headers
                
        # Check concurrent requests
        concurrent_key = f"concurrent:{key}"
        current_concurrent = await self.redis.incr(concurrent_key)
        await self.redis.expire(concurrent_key, 300)  # 5 minute expiry
        
        if current_concurrent > limits["concurrent_requests"]:
            await self.redis.decr(concurrent_key)
            headers["X-RateLimit-Concurrent-Limit"] = str(limits["concurrent_requests"])
            headers["X-RateLimit-Concurrent-Current"] = str(current_concurrent)
            return False, headers
            
        # Track usage for analytics
        await self._track_usage(key, endpoint, cost, tier)
        
        return True, headers
        
    async def release_concurrent(self, key: str):
        """Release a concurrent request slot"""
        concurrent_key = f"concurrent:{key}"
        await self.redis.decr(concurrent_key)
        
    async def _check_sliding_window(
        self,
        key: str,
        window: str,
        limit: int,
        window_seconds: int,
        cost: int,
        current_time: float
    ) -> Tuple[bool, int, float]:
        """Sliding window rate limiting"""
        
        redis_key = f"rate_limit:sliding:{key}:{window}"
        window_start = current_time - window_seconds
        
        # Remove old entries
        await self.redis.zremrangebyscore(redis_key, 0, window_start)
        
        # Count current requests
        current_count = await self.redis.zcard(redis_key)
        
        if current_count + cost > limit:
            # Get oldest entry to calculate reset time
            oldest = await self.redis.zrange(redis_key, 0, 0, withscores=True)
            if oldest:
                reset_at = oldest[0][1] + window_seconds
            else:
                reset_at = current_time + window_seconds
            return False, limit - current_count, reset_at
            
        # Add current request
        for _ in range(cost):
            await self.redis.zadd(redis_key, {str(current_time + _): current_time + _})
        await self.redis.expire(redis_key, window_seconds + 60)
        
        remaining = limit - current_count - cost
        reset_at = current_time + window_seconds
        
        return True, remaining, reset_at
        
    async def _check_token_bucket(
        self,
        key: str,
        window: str,
        limit: int,
        window_seconds: int,
        cost: int,
        current_time: float
    ) -> Tuple[bool, int, float]:
        """Token bucket rate limiting"""
        
        bucket_key = f"rate_limit:bucket:{key}:{window}"
        last_update_key = f"{bucket_key}:last_update"
        
        # Get current tokens and last update time
        tokens = await self.redis.get(bucket_key)
        last_update = await self.redis.get(last_update_key)
        
        if tokens is None:
            tokens = limit
            last_update = current_time
        else:
            tokens = float(tokens)
            last_update = float(last_update) if last_update else current_time
            
        # Calculate tokens to add based on time passed
        time_passed = current_time - last_update
        refill_rate = limit / window_seconds
        tokens_to_add = time_passed * refill_rate
        tokens = min(limit, tokens + tokens_to_add)
        
        if tokens < cost:
            # Calculate when enough tokens will be available
            tokens_needed = cost - tokens
            seconds_until_refill = tokens_needed / refill_rate
            reset_at = current_time + seconds_until_refill
            return False, int(tokens), reset_at
            
        # Consume tokens
        tokens -= cost
        await self.redis.set(bucket_key, tokens, ex=window_seconds + 60)
        await self.redis.set(last_update_key, current_time, ex=window_seconds + 60)
        
        reset_at = current_time + window_seconds
        return True, int(tokens), reset_at
        
    async def _check_fixed_window(
        self,
        key: str,
        window: str,
        limit: int,
        window_seconds: int,
        cost: int,
        current_time: float
    ) -> Tuple[bool, int, float]:
        """Fixed window rate limiting"""
        
        window_start = int(current_time / window_seconds) * window_seconds
        redis_key = f"rate_limit:fixed:{key}:{window}:{window_start}"
        
        # Increment counter
        current_count = await self.redis.incrby(redis_key, cost)
        
        # Set expiry on first request
        if current_count == cost:
            await self.redis.expire(redis_key, window_seconds + 60)
            
        if current_count > limit:
            # Rollback
            await self.redis.decrby(redis_key, cost)
            remaining = limit - (current_count - cost)
            reset_at = window_start + window_seconds
            return False, max(0, remaining), reset_at
            
        remaining = limit - current_count
        reset_at = window_start + window_seconds
        
        return True, remaining, reset_at
        
    def _get_endpoint_cost(self, endpoint: str) -> int:
        """Get the cost multiplier for an endpoint"""
        
        # Check exact matches first
        if endpoint in RateLimitConfig.ENDPOINT_COSTS:
            return RateLimitConfig.ENDPOINT_COSTS[endpoint]
            
        # Check prefix matches
        for prefix, cost in RateLimitConfig.ENDPOINT_COSTS.items():
            if endpoint.startswith(prefix):
                return cost
                
        return 1  # Default cost
        
    async def _track_usage(
        self,
        key: str,
        endpoint: str,
        cost: int,
        tier: RateLimitTier
    ):
        """Track API usage for analytics"""
        
        usage_data = {
            "key": key,
            "endpoint": endpoint,
            "cost": cost,
            "tier": tier.value,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Buffer usage data
        self.usage_buffer[key].append(usage_data)
        
        # Also track in Redis for real-time analytics
        hour_key = f"usage:hourly:{key}:{datetime.utcnow().strftime('%Y%m%d%H')}"
        await self.redis.hincrby(hour_key, endpoint, cost)
        await self.redis.expire(hour_key, 86400)  # 24 hour expiry
        
    async def _usage_flusher(self):
        """Periodically flush usage data to persistent storage"""
        
        while True:
            try:
                await asyncio.sleep(self.flush_interval)
                
                if self.usage_buffer:
                    # Aggregate usage data
                    aggregated = self._aggregate_usage_data()
                    
                    # Store in Redis for analytics service
                    for user_key, data in aggregated.items():
                        usage_key = f"usage:analytics:{user_key}:{datetime.utcnow().strftime('%Y%m%d')}"
                        await self.redis.hset(
                            usage_key,
                            mapping={
                                "total_requests": data["total_requests"],
                                "total_cost": data["total_cost"],
                                "endpoints": json.dumps(data["endpoints"]),
                                "tier": data["tier"]
                            }
                        )
                        await self.redis.expire(usage_key, 86400 * 30)  # 30 days
                        
                    # Clear buffer
                    self.usage_buffer.clear()
                    
                    logger.debug(f"Flushed usage data for {len(aggregated)} users")
                    
            except Exception as e:
                logger.error(f"Error flushing usage data: {str(e)}")
                
    def _aggregate_usage_data(self) -> Dict[str, Any]:
        """Aggregate buffered usage data"""
        
        aggregated = {}
        
        for user_key, usage_list in self.usage_buffer.items():
            if user_key not in aggregated:
                aggregated[user_key] = {
                    "total_requests": 0,
                    "total_cost": 0,
                    "endpoints": defaultdict(int),
                    "tier": None
                }
                
            for usage in usage_list:
                aggregated[user_key]["total_requests"] += 1
                aggregated[user_key]["total_cost"] += usage["cost"]
                aggregated[user_key]["endpoints"][usage["endpoint"]] += usage["cost"]
                aggregated[user_key]["tier"] = usage["tier"]
                
        return aggregated
        
    async def get_usage_analytics(
        self,
        key: str,
        period: str = "day"
    ) -> Dict[str, Any]:
        """Get usage analytics for a user"""
        
        analytics = {
            "period": period,
            "usage": {},
            "endpoints": {},
            "trends": {}
        }
        
        if period == "day":
            days = 1
        elif period == "week":
            days = 7
        elif period == "month":
            days = 30
        else:
            days = 1
            
        total_requests = 0
        total_cost = 0
        endpoint_usage = defaultdict(int)
        
        # Collect usage data
        for i in range(days):
            date = (datetime.utcnow() - timedelta(days=i)).strftime('%Y%m%d')
            usage_key = f"usage:analytics:{key}:{date}"
            
            data = await self.redis.hgetall(usage_key)
            if data:
                day_requests = int(data.get("total_requests", 0))
                day_cost = int(data.get("total_cost", 0))
                
                total_requests += day_requests
                total_cost += day_cost
                
                if "endpoints" in data:
                    endpoints = json.loads(data["endpoints"])
                    for endpoint, count in endpoints.items():
                        endpoint_usage[endpoint] += count
                        
        analytics["usage"] = {
            "total_requests": total_requests,
            "total_cost": total_cost,
            "average_requests_per_day": total_requests / days,
            "average_cost_per_day": total_cost / days
        }
        
        # Sort endpoints by usage
        sorted_endpoints = sorted(
            endpoint_usage.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]  # Top 10
        
        analytics["endpoints"] = dict(sorted_endpoints)
        
        # Calculate trends
        if days > 1:
            first_half_requests = 0
            second_half_requests = 0
            
            for i in range(days):
                date = (datetime.utcnow() - timedelta(days=i)).strftime('%Y%m%d')
                usage_key = f"usage:analytics:{key}:{date}"
                data = await self.redis.hgetall(usage_key)
                
                if data:
                    requests = int(data.get("total_requests", 0))
                    if i < days / 2:
                        second_half_requests += requests
                    else:
                        first_half_requests += requests
                        
            if first_half_requests > 0:
                trend_percentage = ((second_half_requests - first_half_requests) / first_half_requests) * 100
            else:
                trend_percentage = 100 if second_half_requests > 0 else 0
                
            analytics["trends"] = {
                "direction": "up" if trend_percentage > 0 else "down",
                "percentage": abs(trend_percentage)
            }
            
        return analytics
        
    async def get_current_limits(
        self,
        key: str,
        tier: RateLimitTier
    ) -> Dict[str, Any]:
        """Get current rate limit status for a user"""
        
        limits = RateLimitConfig.LIMITS.get(tier, RateLimitConfig.LIMITS[RateLimitTier.FREE])
        current_time = time.time()
        
        status = {
            "tier": tier.value,
            "limits": limits,
            "current_usage": {}
        }
        
        # Check each window
        windows = [
            ("minute", 60),
            ("hour", 3600),
            ("day", 86400)
        ]
        
        for window_name, window_seconds in windows:
            if self.strategy == RateLimitStrategy.SLIDING_WINDOW:
                redis_key = f"rate_limit:sliding:{key}:{window_name}"
                window_start = current_time - window_seconds
                await self.redis.zremrangebyscore(redis_key, 0, window_start)
                current_count = await self.redis.zcard(redis_key)
            else:
                window_start = int(current_time / window_seconds) * window_seconds
                redis_key = f"rate_limit:fixed:{key}:{window_name}:{window_start}"
                current_count = int(await self.redis.get(redis_key) or 0)
                
            limit_key = f"requests_per_{window_name}"
            if limit_key in limits:
                status["current_usage"][window_name] = {
                    "used": current_count,
                    "limit": limits[limit_key],
                    "remaining": max(0, limits[limit_key] - current_count),
                    "reset_at": int(current_time + window_seconds)
                }
                
        # Get concurrent requests
        concurrent_key = f"concurrent:{key}"
        current_concurrent = int(await self.redis.get(concurrent_key) or 0)
        status["current_usage"]["concurrent"] = {
            "current": current_concurrent,
            "limit": limits["concurrent_requests"]
        }
        
        return status


# Global rate limiter instance
rate_limiter = RateLimiter()


async def rate_limit_middleware(request: Request, call_next):
    """FastAPI middleware for rate limiting"""
    
    # Skip rate limiting for certain paths
    skip_paths = ["/health", "/docs", "/redoc", "/openapi.json"]
    if request.url.path in skip_paths:
        return await call_next(request)
        
    # Get user identifier (API key, user ID, or IP)
    user_key = None
    tier = RateLimitTier.FREE
    
    # Check for API key
    api_key = request.headers.get("X-API-Key")
    if api_key:
        # TODO: Look up tier from API key
        user_key = f"api_key:{api_key}"
        tier = RateLimitTier.STARTER  # Default for API keys
    else:
        # Check for authenticated user
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            # TODO: Extract user ID from JWT and look up tier
            user_key = f"user:authenticated"
            tier = RateLimitTier.FREE
        else:
            # Use IP address for anonymous users
            client_ip = request.client.host
            user_key = f"ip:{client_ip}"
            tier = RateLimitTier.FREE
            
    # Check rate limit
    allowed, headers = await rate_limiter.check_rate_limit(
        user_key,
        tier,
        request.url.path
    )
    
    if not allowed:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": "Rate limit exceeded",
                "message": "Too many requests. Please retry after some time.",
                "headers": headers
            },
            headers=headers
        )
        
    try:
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers to response
        for header, value in headers.items():
            response.headers[header] = value
            
        return response
        
    finally:
        # Release concurrent request slot
        await rate_limiter.release_concurrent(user_key)