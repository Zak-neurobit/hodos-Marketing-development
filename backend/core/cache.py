"""
Caching service for API responses and data
"""

import json
import pickle
import hashlib
import asyncio
import zlib
from typing import Any, Optional, Union, Callable, Dict, List, Type
from datetime import datetime, timedelta
from functools import wraps
from enum import Enum
from dataclasses import dataclass
import time

import redis.asyncio as redis
from fastapi import Request
from pydantic import BaseModel
from loguru import logger

from core.config import settings


class CacheStrategy(Enum):
    """Different caching strategies"""
    SIMPLE = "simple"  # Basic key-value caching
    LAZY = "lazy"  # Cache on first request
    EAGER = "eager"  # Pre-cache before request
    WRITE_THROUGH = "write_through"  # Update cache on write
    WRITE_BEHIND = "write_behind"  # Update cache asynchronously
    REFRESH_AHEAD = "refresh_ahead"  # Refresh before expiration
    LRU = "lru"  # Least Recently Used eviction
    LFU = "lfu"  # Least Frequently Used eviction


@dataclass
class CacheConfig:
    """Cache configuration"""
    ttl: int = 3600  # Default 1 hour
    prefix: str = "cache"
    strategy: CacheStrategy = CacheStrategy.LAZY
    compress: bool = False
    compress_threshold: int = 1024  # Compress if larger than 1KB
    serialize_method: str = "json"  # json or pickle
    max_size: Optional[int] = None  # Max cache size in bytes
    refresh_threshold: float = 0.8  # Refresh when 80% of TTL reached
    track_stats: bool = True


class CacheStats:
    """Track cache statistics"""
    
    def __init__(self):
        self.hits = 0
        self.misses = 0
        self.sets = 0
        self.deletes = 0
        self.errors = 0
        self.start_time = time.time()
        
    def record_hit(self):
        self.hits += 1
        
    def record_miss(self):
        self.misses += 1
        
    def record_set(self):
        self.sets += 1
        
    def record_delete(self):
        self.deletes += 1
        
    def record_error(self):
        self.errors += 1
        
    def get_stats(self) -> Dict[str, Any]:
        total_requests = self.hits + self.misses
        hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0
        uptime = time.time() - self.start_time
        
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(hit_rate, 2),
            "sets": self.sets,
            "deletes": self.deletes,
            "errors": self.errors,
            "total_requests": total_requests,
            "uptime_seconds": round(uptime, 2)
        }


class CacheService:
    """Advanced Redis-based caching service"""
    
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self._initialized = False
        self.stats = CacheStats()
        self.default_config = CacheConfig()
        self._warm_tasks = set()
        self._locks = {}  # For preventing cache stampedes
    
    async def initialize(self):
        """Initialize Redis connection"""
        if self._initialized:
            return
        
        self.redis = redis.from_url(
            settings.REDIS_URL,
            decode_responses=False,  # We'll handle encoding/decoding
            socket_keepalive=True,
            socket_keepalive_options={
                1: 1,  # TCP_KEEPIDLE
                2: 1,  # TCP_KEEPINTVL
                3: 5,  # TCP_KEEPCNT
            }
        )
        
        # Test connection
        await self.redis.ping()
        self._initialized = True
    
    async def get(
        self,
        key: str,
        default: Any = None,
        config: Optional[CacheConfig] = None
    ) -> Optional[Any]:
        """Get value from cache with advanced features"""
        if not self.redis:
            await self.initialize()
            
        config = config or self.default_config
        
        try:
            # Get from Redis
            value = await self.redis.get(key)
            
            if value is None:
                self.stats.record_miss()
                return default
                
            self.stats.record_hit()
            
            # Check if refresh-ahead is needed
            if config.strategy == CacheStrategy.REFRESH_AHEAD:
                ttl = await self.redis.ttl(key)
                if ttl > 0 and ttl < config.ttl * (1 - config.refresh_threshold):
                    # Trigger async refresh
                    asyncio.create_task(self._refresh_cache(key, config))
            
            # Deserialize based on flags
            if value.startswith(b"COMPRESSED:"):
                value = zlib.decompress(value[11:])
                
            if config.serialize_method == "json":
                return json.loads(value)
            else:
                return pickle.loads(value)
                
        except Exception as e:
            self.stats.record_error()
            logger.error(f"Cache get error for key {key}: {str(e)}")
            return default
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        nx: bool = False,
        xx: bool = False,
        config: Optional[CacheConfig] = None
    ) -> bool:
        """Set value in cache with advanced features"""
        if not self.redis:
            await self.initialize()
            
        config = config or self.default_config
        ttl = ttl or config.ttl
        
        try:
            # Serialize value
            if config.serialize_method == "json":
                if isinstance(value, BaseModel):
                    value = value.dict()
                serialized = json.dumps(value, default=str).encode()
            else:
                serialized = pickle.dumps(value)
            
            # Compress if needed
            if config.compress and len(serialized) > config.compress_threshold:
                serialized = b"COMPRESSED:" + zlib.compress(serialized)
            
            # Check size limit
            if config.max_size and len(serialized) > config.max_size:
                logger.warning(f"Cache value too large for key {key}: {len(serialized)} bytes")
                return False
            
            # Set in Redis
            result = await self.redis.set(key, serialized, ex=ttl, nx=nx, xx=xx)
            
            if result:
                self.stats.record_set()
                
                # Handle write-behind strategy
                if config.strategy == CacheStrategy.WRITE_BEHIND:
                    asyncio.create_task(self._write_behind(key, value))
                    
            return bool(result)
            
        except Exception as e:
            self.stats.record_error()
            logger.error(f"Cache set error for key {key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.redis:
            await self.initialize()
        
        return await self.redis.delete(key) > 0
    
    async def exists(self, key: str) -> bool:
        """Check if key exists"""
        if not self.redis:
            await self.initialize()
        
        return await self.redis.exists(key) > 0
    
    async def expire(self, key: str, ttl: int) -> bool:
        """Set expiration on key"""
        if not self.redis:
            await self.initialize()
        
        return await self.redis.expire(key, ttl)
    
    async def clear_pattern(self, pattern: str, batch_size: int = 1000) -> int:
        """Clear all keys matching pattern in batches"""
        if not self.redis:
            await self.initialize()
        
        total_deleted = 0
        batch = []
        
        try:
            async for key in self.redis.scan_iter(match=pattern, count=100):
                batch.append(key)
                
                if len(batch) >= batch_size:
                    deleted = await self.redis.delete(*batch)
                    total_deleted += deleted
                    self.stats.deletes += deleted
                    batch = []
            
            # Delete remaining keys
            if batch:
                deleted = await self.redis.delete(*batch)
                total_deleted += deleted
                self.stats.deletes += deleted
                
            return total_deleted
            
        except Exception as e:
            self.stats.record_error()
            logger.error(f"Cache clear pattern error for {pattern}: {str(e)}")
            return 0
    
    async def get_or_set(
        self,
        key: str,
        factory: Callable,
        ttl: Optional[int] = None,
        config: Optional[CacheConfig] = None
    ) -> Any:
        """Get from cache or compute and set"""
        # Try to get from cache first
        value = await self.get(key, config=config)
        if value is not None:
            return value
            
        # Prevent cache stampede with locking
        lock_key = f"lock:{key}"
        
        # Try to acquire lock
        lock_acquired = await self.redis.set(
            lock_key, "1", nx=True, ex=30  # 30 second lock timeout
        )
        
        if not lock_acquired:
            # Another process is computing, wait and retry
            await asyncio.sleep(0.1)
            value = await self.get(key, config=config)
            if value is not None:
                return value
                
        try:
            # Compute value
            if asyncio.iscoroutinefunction(factory):
                value = await factory()
            else:
                value = factory()
                
            # Cache the result
            await self.set(key, value, ttl=ttl, config=config)
            
            return value
            
        finally:
            # Release lock
            if lock_acquired:
                await self.redis.delete(lock_key)
    
    async def invalidate_tags(self, tags: Union[str, List[str]]):
        """Invalidate cache by tags"""
        if isinstance(tags, str):
            tags = [tags]
            
        for tag in tags:
            pattern = f"tag:{tag}:*"
            await self.clear_pattern(pattern)
    
    async def warm(
        self,
        key_patterns: List[str],
        factory: Callable,
        config: Optional[CacheConfig] = None
    ):
        """Pre-warm cache with data"""
        config = config or self.default_config
        
        try:
            for pattern in key_patterns:
                # Generate data
                if asyncio.iscoroutinefunction(factory):
                    data = await factory(pattern)
                else:
                    data = factory(pattern)
                    
                # Cache data
                await self.set(pattern, data, config=config)
                
            logger.info(f"Cache warmed with {len(key_patterns)} keys")
            
        except Exception as e:
            logger.error(f"Cache warming error: {str(e)}")
    
    async def get_info(self) -> Dict[str, Any]:
        """Get Redis server info and cache stats"""
        if not self.redis:
            await self.initialize()
            
        try:
            # Get Redis info
            info = await self.redis.info()
            
            # Get our stats
            stats = self.stats.get_stats()
            
            return {
                "redis": {
                    "version": info.get("redis_version", "unknown"),
                    "memory_used": info.get("used_memory_human", "0"),
                    "memory_peak": info.get("used_memory_peak_human", "0"),
                    "connected_clients": info.get("connected_clients", 0),
                    "total_commands": info.get("total_commands_processed", 0),
                    "keyspace_hits": info.get("keyspace_hits", 0),
                    "keyspace_misses": info.get("keyspace_misses", 0),
                    "evicted_keys": info.get("evicted_keys", 0)
                },
                "cache_stats": stats
            }
            
        except Exception as e:
            logger.error(f"Error getting cache info: {str(e)}")
            return {"error": str(e)}
    
    async def _refresh_cache(self, key: str, config: CacheConfig):
        """Refresh cache entry before expiration"""
        # This would need the original data fetcher
        # For now, just log
        logger.info(f"Refresh-ahead triggered for key: {key}")
    
    async def _write_behind(self, key: str, value: Any):
        """Handle write-behind caching"""
        # This would write to persistent storage
        # For now, just log
        logger.info(f"Write-behind triggered for key: {key}")
    
    async def get_many(self, keys: list) -> dict:
        """Get multiple values at once"""
        if not self.redis:
            await self.initialize()
        
        values = await self.redis.mget(keys)
        result = {}
        
        for key, value in zip(keys, values):
            if value is not None:
                try:
                    result[key] = json.loads(value)
                except:
                    try:
                        result[key] = pickle.loads(value)
                    except:
                        result[key] = value.decode() if isinstance(value, bytes) else value
        
        return result
    
    async def set_many(self, mapping: dict, ttl: Optional[int] = None) -> bool:
        """Set multiple values at once"""
        if not self.redis:
            await self.initialize()
        
        # Serialize values
        serialized = {}
        for key, value in mapping.items():
            if isinstance(value, (dict, list, BaseModel)):
                if isinstance(value, BaseModel):
                    value = value.dict()
                serialized[key] = json.dumps(value)
            else:
                serialized[key] = pickle.dumps(value)
        
        # Use pipeline for atomic operation
        pipe = self.redis.pipeline()
        
        for key, value in serialized.items():
            if ttl:
                pipe.set(key, value, ex=ttl)
            else:
                pipe.set(key, value)
        
        results = await pipe.execute()
        return all(results)
    
    async def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter"""
        if not self.redis:
            await self.initialize()
        
        return await self.redis.incr(key, amount)
    
    async def decrement(self, key: str, amount: int = 1) -> int:
        """Decrement counter"""
        if not self.redis:
            await self.initialize()
        
        return await self.redis.decr(key, amount)
    
    @staticmethod
    def generate_key(*args, **kwargs) -> str:
        """Generate cache key from arguments"""
        key_parts = [str(arg) for arg in args]
        key_parts.extend([f"{k}:{v}" for k, v in sorted(kwargs.items())])
        key_string = ":".join(key_parts)
        
        # Hash long keys
        if len(key_string) > 200:
            return hashlib.md5(key_string.encode()).hexdigest()
        
        return key_string


# Global cache instance
cache = CacheService()


# Advanced cache decorators
def cached(
    ttl: Union[int, timedelta] = 300,
    key_prefix: str = "",
    key_func: Optional[Callable] = None,
    tags: Optional[List[str]] = None,
    strategy: CacheStrategy = CacheStrategy.LAZY,
    compress: bool = False
):
    """
    Cache decorator for async functions
    
    Args:
        ttl: Time to live in seconds or timedelta
        key_prefix: Prefix for cache keys
        key_func: Custom function to generate cache key
    """
    if isinstance(ttl, timedelta):
        ttl = int(ttl.total_seconds())
    
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                # Default key generation
                key_parts = [key_prefix or func.__name__]
                
                # Add function arguments to key
                for arg in args:
                    if isinstance(arg, (str, int, float, bool)):
                        key_parts.append(str(arg))
                    elif isinstance(arg, BaseModel):
                        key_parts.append(arg.json())
                    elif not isinstance(arg, Request):  # Skip Request objects
                        key_parts.append(str(hash(str(arg))))
                
                # Add keyword arguments
                for k, v in sorted(kwargs.items()):
                    if isinstance(v, (str, int, float, bool)):
                        key_parts.append(f"{k}:{v}")
                
                cache_key = ":".join(key_parts)
            
            # Configure cache
            config = CacheConfig(
                ttl=ttl,
                strategy=strategy,
                compress=compress
            )
            
            # Try to get from cache or compute
            result = await cache.get_or_set(
                cache_key,
                lambda: func(*args, **kwargs),
                ttl=ttl,
                config=config
            )
            
            # Tag for invalidation if specified
            if tags:
                for tag in tags:
                    tag_key = f"tag:{tag}:{cache_key}"
                    await cache.set(tag_key, "1", ttl=ttl)
            
            return result
        
        # Add cache management methods
        wrapper.clear_cache = lambda: cache.clear_pattern(f"{key_prefix or func.__name__}:*")
        wrapper.invalidate_tags = lambda tags: cache.invalidate_tags(tags)
        wrapper.get_stats = lambda: cache.stats.get_stats()
        
        return wrapper
    
    return decorator


def cache_endpoint(ttl: int = 300, vary_by: List[str] = None):
    """Cache API endpoint responses"""
    def decorator(func):
        prefix = f"api:{func.__module__}.{func.__name__}"
        
        def key_generator(*args, **kwargs):
            # Extract request object
            request = None
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
                    
            key_parts = [prefix]
            
            # Add vary-by parameters
            if vary_by and request:
                for param in vary_by:
                    if param == "user":
                        if hasattr(request.state, "user_id"):
                            key_parts.append(f"user:{request.state.user_id}")
                    elif param == "query":
                        if request.query_params:
                            query_hash = hashlib.md5(
                                str(dict(sorted(request.query_params.items()))).encode()
                            ).hexdigest()[:8]
                            key_parts.append(f"query:{query_hash}")
                    elif param == "path":
                        key_parts.append(f"path:{request.url.path}")
                        
            return ":".join(key_parts)
            
        return cached(
            ttl=ttl,
            key_func=key_generator,
            strategy=CacheStrategy.LAZY,
            tags=["api"]
        )(func)
    return decorator


def cache_query(model: Type, ttl: int = 600):
    """Cache database query results"""
    def decorator(func):
        prefix = f"db:{model.__name__}:{func.__name__}"
        return cached(
            ttl=ttl,
            key_prefix=prefix,
            strategy=CacheStrategy.WRITE_THROUGH,
            tags=["db", model.__name__]
        )(func)
    return decorator


# Cache invalidation helpers
class CacheInvalidator:
    """Helper class for cache invalidation patterns"""
    
    @staticmethod
    async def invalidate_user(user_id: str):
        """Invalidate all user-related caches"""
        patterns = [
            f"user:{user_id}:*",
            f"auth:token:{user_id}:*",
            f"workspace:*:user:{user_id}",
        ]
        
        for pattern in patterns:
            await cache.clear_pattern(pattern)
    
    @staticmethod
    async def invalidate_workspace(workspace_id: str):
        """Invalidate all workspace-related caches"""
        patterns = [
            f"workspace:{workspace_id}:*",
            f"campaigns:workspace:{workspace_id}:*",
            f"analytics:workspace:{workspace_id}:*",
        ]
        
        for pattern in patterns:
            await cache.clear_pattern(pattern)
    
    @staticmethod
    async def invalidate_campaign(campaign_id: str):
        """Invalidate all campaign-related caches"""
        patterns = [
            f"campaign:{campaign_id}:*",
            f"analytics:campaign:{campaign_id}:*",
            f"optimization:campaign:{campaign_id}:*",
        ]
        
        for pattern in patterns:
            await cache.clear_pattern(pattern)


# Cache warming strategies
class CacheWarmer:
    """Pre-warms cache with frequently accessed data"""
    
    def __init__(self):
        self.warming_tasks = []
        self.schedule = {}
        
    async def warm_user_data(self, user_id: str):
        """Warm cache with user data"""
        patterns = [
            f"user:{user_id}:profile",
            f"user:{user_id}:preferences",
            f"user:{user_id}:workspaces"
        ]
        
        # This would fetch and cache user data
        logger.info(f"Warming cache for user {user_id}")
        
    async def warm_analytics_data(self, workspace_id: str):
        """Warm cache with analytics data"""
        # Pre-calculate common analytics queries
        time_periods = ["today", "week", "month"]
        metrics = ["impressions", "clicks", "conversions", "spend"]
        
        patterns = []
        for period in time_periods:
            for metric in metrics:
                patterns.append(f"analytics:{workspace_id}:{period}:{metric}")
                
        logger.info(f"Warming analytics cache for workspace {workspace_id}")
        
    async def warm_campaign_data(self, campaign_ids: List[str]):
        """Warm cache with campaign data"""
        for campaign_id in campaign_ids:
            patterns = [
                f"campaign:{campaign_id}:config",
                f"campaign:{campaign_id}:performance",
                f"campaign:{campaign_id}:optimization"
            ]
            
        logger.info(f"Warming cache for {len(campaign_ids)} campaigns")
        
    async def schedule_warming(self, interval: int = 3600):
        """Schedule periodic cache warming"""
        while True:
            try:
                # Run all warming tasks
                for task in self.warming_tasks:
                    await task()
                    
                # Wait for next cycle
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"Cache warming error: {str(e)}")
                await asyncio.sleep(60)  # Retry after 1 minute


# Initialize services
cache_warmer = CacheWarmer()


# Request-based caching for API endpoints
async def get_cached_or_compute(
    request: Request,
    key: str,
    compute_func: Callable,
    ttl: int = 300,
    vary_by_user: bool = True,
    compress: bool = False
) -> Any:
    """
    Get cached value or compute it with advanced features
    
    Args:
        request: FastAPI request object
        key: Base cache key
        compute_func: Async function to compute value if not cached
        ttl: Time to live in seconds
        vary_by_user: Include user ID in cache key
        compress: Compress large values
    """
    # Build cache key
    cache_parts = [key]
    
    if vary_by_user and hasattr(request.state, "user_id"):
        cache_parts.append(f"user:{request.state.user_id}")
    
    # Add query parameters to key
    if request.query_params:
        query_str = str(dict(sorted(request.query_params.items())))
        cache_parts.append(f"query:{hashlib.md5(query_str.encode()).hexdigest()[:8]}")
    
    cache_key = ":".join(cache_parts)
    
    # Configure cache
    config = CacheConfig(
        ttl=ttl,
        compress=compress,
        strategy=CacheStrategy.LAZY
    )
    
    # Get or compute
    return await cache.get_or_set(
        cache_key,
        compute_func,
        ttl=ttl,
        config=config
    )