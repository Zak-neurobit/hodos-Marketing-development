"""Simplified Admin API Endpoints.

Basic administrative endpoints for the consolidated rate limiter.
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from core.auth import get_current_user
from core.consolidated_rate_limiter import RateLimitTier, rate_limiter
from models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])


class RateLimitStatus(BaseModel):
    """Rate limit status response."""
    client_id: str
    tier: str
    current_limits: dict[str, Any]
    redis_available: bool


class SystemHealth(BaseModel):
    """System health response."""
    status: str
    rate_limiter_redis: bool
    tier_configs: dict[str, Any]


async def verify_admin_access(current_user: User = Depends(get_current_user)):
    """Verify admin access."""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


@router.get("/rate-limits/status")
async def get_rate_limit_status(
    client_id: str = Query(..., description="Client ID to check"),
    tier: str = Query("free", description="Rate limit tier"),
    current_user: User = Depends(verify_admin_access),
) -> RateLimitStatus:
    """Get rate limit status for a specific client."""
    try:
        # Validate tier
        try:
            rate_tier = RateLimitTier(tier)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid tier: {tier}. Must be one of: {[t.value for t in RateLimitTier]}",
            )
        
        # Get current limits from the consolidated rate limiter
        limits = rate_limiter.tier_limits[rate_tier]
        
        return RateLimitStatus(
            client_id=client_id,
            tier=tier,
            current_limits=limits,
            redis_available=rate_limiter.redis_available,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting rate limit status: {e}",
        )


@router.post("/rate-limits/test")
async def test_rate_limit(
    client_id: str = Query(..., description="Client ID to test"),
    tier: str = Query("free", description="Rate limit tier"),
    endpoint: str = Query("/api/test", description="Endpoint to test"),
    current_user: User = Depends(verify_admin_access),
):
    """Test rate limiting for a specific client."""
    try:
        # Validate tier
        try:
            rate_tier = RateLimitTier(tier)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid tier: {tier}",
            )
        
        # Test rate limit
        allowed, headers = await rate_limiter.check_rate_limit(
            client_id=client_id,
            tier=rate_tier,
            endpoint=endpoint,
        )
        
        return {
            "client_id": client_id,
            "tier": tier,
            "endpoint": endpoint,
            "allowed": allowed,
            "headers": headers,
            "test_timestamp": datetime.utcnow().isoformat(),
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error testing rate limit: {e}",
        )


@router.get("/rate-limits/config")
async def get_rate_limit_config(
    current_user: User = Depends(verify_admin_access),
):
    """Get current rate limit configuration."""
    try:
        return {
            "tier_limits": rate_limiter.tier_limits,
            "endpoint_costs": rate_limiter.endpoint_costs,
            "redis_available": rate_limiter.redis_available,
            "config_timestamp": datetime.utcnow().isoformat(),
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting configuration: {e}",
        )


@admin_required
@router.get("/system/health")
async def get_system_health(
    current_user: User = Depends(verify_admin_access),
) -> SystemHealth:
    """Get system health status."""
    try:
        # Test Redis connection if available
        redis_healthy = False
        if rate_limiter.redis_available and rate_limiter.redis_client:
            try:
                await rate_limiter.redis_client.ping()
                redis_healthy = True
            except Exception:
                redis_healthy = False
        
        return SystemHealth(
            status="healthy" if redis_healthy or not rate_limiter.redis_available else "degraded",
            rate_limiter_redis=redis_healthy,
            tier_configs=rate_limiter.tier_limits,
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting system health: {e}",
        )


@router.post("/rate-limits/reset")
async def reset_client_rate_limit(
    client_id: str = Query(..., description="Client ID to reset"),
    current_user: User = Depends(verify_admin_access),
):
    """Reset rate limits for a specific client (Redis only)."""
    try:
        if not rate_limiter.redis_available or not rate_limiter.redis_client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Redis not available - cannot reset client limits",
            )
        
        # Reset rate limiting keys for this client
        patterns = [
            f"rate_limit:{client_id}:*",
            f"concurrent:{client_id}",
        ]
        
        reset_count = 0
        for pattern in patterns:
            keys = await rate_limiter.redis_client.keys(pattern)
            if keys:
                await rate_limiter.redis_client.delete(*keys)
                reset_count += len(keys)
        
        return {
            "client_id": client_id,
            "keys_reset": reset_count,
            "reset_timestamp": datetime.utcnow().isoformat(),
            "message": f"Reset {reset_count} rate limit keys for client {client_id}",
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error resetting client limits: {e}",
        )