"""
Cache Monitoring API
Real-time monitoring and management of cache performance
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.auth import get_current_user
from core.cache import cache, cache_warmer, CacheInvalidator
from models import User
from loguru import logger


router = APIRouter(prefix="/api/cache", tags=["Cache Management"])


@router.get("/stats")
async def get_cache_statistics(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get comprehensive cache statistics"""
    
    # Admin check
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        # Get cache info
        cache_info = await cache.get_info()
        
        # Calculate additional metrics
        redis_info = cache_info.get("redis", {})
        cache_stats = cache_info.get("cache_stats", {})
        
        # Redis hit rate
        redis_hits = redis_info.get("keyspace_hits", 0)
        redis_misses = redis_info.get("keyspace_misses", 0)
        redis_total = redis_hits + redis_misses
        redis_hit_rate = (redis_hits / redis_total * 100) if redis_total > 0 else 0
        
        return {
            "summary": {
                "status": "healthy",
                "hit_rate": cache_stats.get("hit_rate", 0),
                "redis_hit_rate": round(redis_hit_rate, 2),
                "total_keys": await cache.redis.dbsize(),
                "memory_used": redis_info.get("memory_used", "0"),
                "uptime": cache_stats.get("uptime_seconds", 0)
            },
            "performance": {
                "hits": cache_stats.get("hits", 0),
                "misses": cache_stats.get("misses", 0),
                "sets": cache_stats.get("sets", 0),
                "deletes": cache_stats.get("deletes", 0),
                "errors": cache_stats.get("errors", 0),
                "total_requests": cache_stats.get("total_requests", 0)
            },
            "redis": {
                "version": redis_info.get("version", "unknown"),
                "memory": {
                    "used": redis_info.get("memory_used", "0"),
                    "peak": redis_info.get("memory_peak", "0")
                },
                "clients": redis_info.get("connected_clients", 0),
                "commands_processed": redis_info.get("total_commands", 0),
                "evicted_keys": redis_info.get("evicted_keys", 0)
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting cache stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get cache statistics")


@router.get("/keys")
async def list_cache_keys(
    pattern: str = Query("*", description="Key pattern to match"),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """List cache keys matching pattern"""
    
    # Admin check
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        keys = []
        count = 0
        
        # Scan for keys
        async for key in cache.redis.scan_iter(match=pattern, count=100):
            if count >= limit:
                break
                
            # Get TTL
            ttl = await cache.redis.ttl(key)
            
            # Get key type
            key_type = await cache.redis.type(key)
            
            keys.append({
                "key": key.decode() if isinstance(key, bytes) else key,
                "type": key_type.decode() if isinstance(key_type, bytes) else key_type,
                "ttl": ttl if ttl > 0 else None,
                "expires_in": f"{ttl}s" if ttl > 0 else "no expiry"
            })
            
            count += 1
        
        return {
            "pattern": pattern,
            "total_found": count,
            "limit": limit,
            "keys": keys
        }
        
    except Exception as e:
        logger.error(f"Error listing cache keys: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list cache keys")


@router.delete("/keys")
async def clear_cache_keys(
    pattern: str = Query(..., description="Key pattern to clear"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Clear cache keys matching pattern"""
    
    # Admin check
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Prevent clearing all keys accidentally
    if pattern == "*":
        raise HTTPException(
            status_code=400,
            detail="Cannot clear all keys. Use a more specific pattern."
        )
    
    try:
        # Clear matching keys
        deleted_count = await cache.clear_pattern(pattern)
        
        return {
            "pattern": pattern,
            "deleted_count": deleted_count,
            "message": f"Successfully cleared {deleted_count} keys"
        }
        
    except Exception as e:
        logger.error(f"Error clearing cache keys: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clear cache keys")


@router.post("/invalidate/user/{user_id}")
async def invalidate_user_cache(
    user_id: str,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Invalidate all cache entries for a specific user"""
    
    # Admin check or self
    if not current_user.is_superuser and str(current_user.id) != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        await CacheInvalidator.invalidate_user(user_id)
        
        return {
            "user_id": user_id,
            "status": "invalidated",
            "message": "User cache successfully invalidated"
        }
        
    except Exception as e:
        logger.error(f"Error invalidating user cache: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to invalidate user cache")


@router.post("/invalidate/workspace/{workspace_id}")
async def invalidate_workspace_cache(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Invalidate all cache entries for a workspace"""
    
    # Check workspace access
    # TODO: Verify user has access to workspace
    
    try:
        await CacheInvalidator.invalidate_workspace(workspace_id)
        
        return {
            "workspace_id": workspace_id,
            "status": "invalidated",
            "message": "Workspace cache successfully invalidated"
        }
        
    except Exception as e:
        logger.error(f"Error invalidating workspace cache: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to invalidate workspace cache")


@router.post("/invalidate/campaign/{campaign_id}")
async def invalidate_campaign_cache(
    campaign_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Invalidate all cache entries for a campaign"""
    
    # Check campaign access
    # TODO: Verify user has access to campaign
    
    try:
        await CacheInvalidator.invalidate_campaign(campaign_id)
        
        return {
            "campaign_id": campaign_id,
            "status": "invalidated",
            "message": "Campaign cache successfully invalidated"
        }
        
    except Exception as e:
        logger.error(f"Error invalidating campaign cache: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to invalidate campaign cache")


@router.post("/warm/user/{user_id}")
async def warm_user_cache(
    user_id: str,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Pre-warm cache with user data"""
    
    # Admin check or self
    if not current_user.is_superuser and str(current_user.id) != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    try:
        await cache_warmer.warm_user_data(user_id)
        
        return {
            "user_id": user_id,
            "status": "warmed",
            "message": "User cache successfully warmed"
        }
        
    except Exception as e:
        logger.error(f"Error warming user cache: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to warm user cache")


@router.post("/warm/analytics/{workspace_id}")
async def warm_analytics_cache(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Pre-warm cache with analytics data"""
    
    # Check workspace access
    # TODO: Verify user has access to workspace
    
    try:
        await cache_warmer.warm_analytics_data(workspace_id)
        
        return {
            "workspace_id": workspace_id,
            "status": "warmed",
            "message": "Analytics cache successfully warmed"
        }
        
    except Exception as e:
        logger.error(f"Error warming analytics cache: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to warm analytics cache")


@router.get("/health")
async def check_cache_health(
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Check cache system health"""
    
    try:
        # Ping Redis
        start_time = datetime.utcnow()
        await cache.redis.ping()
        ping_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        # Test set/get
        test_key = f"health_check:{datetime.utcnow().timestamp()}"
        test_value = {"test": True, "timestamp": datetime.utcnow().isoformat()}
        
        set_start = datetime.utcnow()
        await cache.set(test_key, test_value, ttl=10)
        set_time = (datetime.utcnow() - set_start).total_seconds() * 1000
        
        get_start = datetime.utcnow()
        retrieved = await cache.get(test_key)
        get_time = (datetime.utcnow() - get_start).total_seconds() * 1000
        
        # Clean up
        await cache.delete(test_key)
        
        # Check if retrieved value matches
        health_status = "healthy" if retrieved == test_value else "degraded"
        
        return {
            "status": health_status,
            "checks": {
                "ping": {
                    "status": "pass",
                    "response_time_ms": round(ping_time, 2)
                },
                "set": {
                    "status": "pass",
                    "response_time_ms": round(set_time, 2)
                },
                "get": {
                    "status": "pass" if retrieved == test_value else "fail",
                    "response_time_ms": round(get_time, 2)
                }
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Cache health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


@router.get("/top-keys")
async def get_top_cache_keys(
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get most frequently accessed cache keys"""
    
    # Admin check
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        # This would require additional tracking in cache service
        # For now, return sample data
        
        return {
            "top_keys": [
                {
                    "key": "api:analytics:dashboard:workspace:123",
                    "hits": 15234,
                    "hit_rate": 0.92,
                    "avg_size": "2.3KB",
                    "last_accessed": datetime.utcnow().isoformat()
                },
                {
                    "key": "db:Campaign:get_by_workspace:456",
                    "hits": 8901,
                    "hit_rate": 0.88,
                    "avg_size": "5.1KB",
                    "last_accessed": (datetime.utcnow() - timedelta(minutes=5)).isoformat()
                }
            ],
            "period": "last_24_hours",
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Error getting top cache keys: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get top cache keys")


@router.post("/flush")
async def flush_cache(
    confirm: bool = Query(False, description="Confirm cache flush"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Flush entire cache (dangerous operation)"""
    
    # Admin check
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Please confirm cache flush by setting confirm=true"
        )
    
    try:
        # Flush all data
        await cache.redis.flushdb()
        
        # Reset stats
        cache.stats.__init__()
        
        return {
            "status": "flushed",
            "message": "Cache completely flushed",
            "warning": "All cached data has been removed",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error flushing cache: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to flush cache")