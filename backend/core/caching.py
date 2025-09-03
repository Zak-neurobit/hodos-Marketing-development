"""
Advanced Multi-Level Caching System for HODOS Platform

Features:
- L1: In-memory LRU cache (fast, limited size)
- L2: Redis cache (distributed, larger)  
- L3: Database cache (persistent)
- Smart decorators for easy integration
- Multiple cache strategies (write-through, write-behind, cache-aside)
- TTL and event-based invalidation
- Performance monitoring
- Thread-safe implementation with Redis failover
"""

import asyncio
import hashlib
import json
import logging
import threading
import time
import weakref
from collections import OrderedDict
from contextlib import asynccontextmanager
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Callable, Pattern
from urllib.parse import urlparse
import re

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .database import db_manager

logger = logging.getLogger(__name__)

# Try to import Redis with graceful fallback
try:
    import redis.asyncio as aioredis
    from redis.exceptions import ConnectionError as RedisConnectionError, TimeoutError as RedisTimeoutError
    REDIS_AVAILABLE = True
except ImportError:
    # Redis not available - use mock exceptions for graceful fallback
    aioredis = None
    RedisConnectionError = Exception
    RedisTimeoutError = Exception
    REDIS_AVAILABLE = False
    logger.warning("Redis not available - L2 cache will be disabled")


class CacheLevel(Enum):
    """Cache levels for multi-tier architecture."""
    L1 = "l1"  # In-memory LRU
    L2 = "l2"  # Redis
    L3 = "l3"  # Database


class CacheStrategy(Enum):
    """Cache strategies for different use cases."""
    CACHE_ASIDE = "cache_aside"      # Read: Check cache, fallback to DB
    WRITE_THROUGH = "write_through"   # Write: Update cache and DB together
    WRITE_BEHIND = "write_behind"     # Write: Update cache, async DB write


class InvalidationPattern(Enum):
    """Cache invalidation patterns."""
    TTL = "ttl"                      # Time-based expiration
    EVENT = "event"                  # Event-based invalidation
    MANUAL = "manual"                # Manual cache clearing


@dataclass
class CacheMetrics:
    """Cache performance metrics."""
    hits: int = 0
    misses: int = 0
    writes: int = 0
    deletes: int = 0
    errors: int = 0
    total_size: int = 0
    avg_response_time: float = 0.0
    last_updated: datetime = None

    @property
    def hit_ratio(self) -> float:
        """Calculate cache hit ratio."""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0


@dataclass  
class CacheItem:
    """Represents a cached item with metadata."""
    value: Any
    created_at: datetime
    expires_at: Optional[datetime] = None
    access_count: int = 0
    last_accessed: datetime = None
    size_bytes: int = 0
    tags: Set[str] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = set()
        if self.last_accessed is None:
            self.last_accessed = self.created_at

    def is_expired(self) -> bool:
        """Check if item has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at

    def touch(self):
        """Update access information."""
        self.access_count += 1
        self.last_accessed = datetime.utcnow()


class ThreadSafeLRUCache:
    """Thread-safe LRU cache implementation."""
    
    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self._cache: OrderedDict[str, CacheItem] = OrderedDict()
        self._lock = threading.RLock()
        self._metrics = CacheMetrics()

    def get(self, key: str) -> Optional[CacheItem]:
        """Get item from cache."""
        with self._lock:
            if key not in self._cache:
                self._metrics.misses += 1
                return None
                
            item = self._cache[key]
            
            # Check expiration
            if item.is_expired():
                del self._cache[key]
                self._metrics.misses += 1
                return None
                
            # Move to end (most recently used)
            self._cache.move_to_end(key)
            item.touch()
            self._metrics.hits += 1
            return item

    def set(self, key: str, item: CacheItem) -> None:
        """Set item in cache."""
        with self._lock:
            # Remove oldest items if at capacity
            while len(self._cache) >= self.capacity:
                self._cache.popitem(last=False)
                
            self._cache[key] = item
            self._cache.move_to_end(key)
            self._metrics.writes += 1
            self._update_metrics()

    def delete(self, key: str) -> bool:
        """Delete item from cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                self._metrics.deletes += 1
                self._update_metrics()
                return True
            return False

    def clear(self) -> None:
        """Clear all items from cache."""
        with self._lock:
            self._cache.clear()
            self._update_metrics()

    def get_metrics(self) -> CacheMetrics:
        """Get cache metrics."""
        with self._lock:
            self._update_metrics()
            return self._metrics

    def _update_metrics(self) -> None:
        """Update internal metrics."""
        self._metrics.total_size = len(self._cache)
        self._metrics.last_updated = datetime.utcnow()


class RedisCache:
    """Redis-based distributed cache."""
    
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.redis: Optional[aioredis.Redis] = None
        self._connected = False
        self._metrics = CacheMetrics()
        self._connection_pool = None

    async def initialize(self) -> None:
        """Initialize Redis connection."""
        if not REDIS_AVAILABLE:
            logger.warning("Redis package not available - L2 cache disabled")
            self._connected = False
            return
            
        try:
            # Parse Redis URL for connection parameters
            parsed = urlparse(self.redis_url)
            
            self._connection_pool = aioredis.ConnectionPool(
                host=parsed.hostname or 'localhost',
                port=parsed.port or 6379,
                password=parsed.password,
                db=int(parsed.path.lstrip('/')) if parsed.path else 0,
                max_connections=20,
                retry_on_timeout=True,
                socket_keepalive=True,
                socket_keepalive_options={},
                health_check_interval=30
            )
            
            self.redis = aioredis.Redis(connection_pool=self._connection_pool)
            
            # Test connection
            await self.redis.ping()
            self._connected = True
            logger.info("Redis cache initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis cache: {e}")
            self._connected = False

    async def get(self, key: str) -> Optional[CacheItem]:
        """Get item from Redis cache."""
        if not self._connected:
            self._metrics.errors += 1
            return None
            
        try:
            start_time = time.time()
            data = await self.redis.get(f"cache:{key}")
            
            if data is None:
                self._metrics.misses += 1
                return None
                
            # Deserialize cache item
            item_data = json.loads(data)
            item = CacheItem(
                value=item_data['value'],
                created_at=datetime.fromisoformat(item_data['created_at']),
                expires_at=datetime.fromisoformat(item_data['expires_at']) if item_data.get('expires_at') else None,
                access_count=item_data.get('access_count', 0),
                last_accessed=datetime.fromisoformat(item_data['last_accessed']),
                tags=set(item_data.get('tags', []))
            )
            
            # Check expiration
            if item.is_expired():
                await self.delete(key)
                self._metrics.misses += 1
                return None
                
            item.touch()
            
            # Update access info in Redis asynchronously
            asyncio.create_task(self._update_access_info(key, item))
            
            self._metrics.hits += 1
            self._update_response_time(time.time() - start_time)
            return item
            
        except (RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(f"Redis connection error: {e}")
            self._connected = False
            self._metrics.errors += 1
            return None
        except Exception as e:
            logger.error(f"Redis get error: {e}")
            self._metrics.errors += 1
            return None

    async def set(self, key: str, item: CacheItem, ttl: Optional[int] = None) -> bool:
        """Set item in Redis cache."""
        if not self._connected:
            self._metrics.errors += 1
            return False
            
        try:
            start_time = time.time()
            
            # Serialize cache item
            item_data = {
                'value': item.value,
                'created_at': item.created_at.isoformat(),
                'expires_at': item.expires_at.isoformat() if item.expires_at else None,
                'access_count': item.access_count,
                'last_accessed': item.last_accessed.isoformat(),
                'tags': list(item.tags)
            }
            
            serialized = json.dumps(item_data)
            cache_key = f"cache:{key}"
            
            if ttl:
                await self.redis.setex(cache_key, ttl, serialized)
            else:
                await self.redis.set(cache_key, serialized)
                
            # Store tags for pattern-based invalidation
            if item.tags:
                for tag in item.tags:
                    await self.redis.sadd(f"tag:{tag}", key)
                    
            self._metrics.writes += 1
            self._update_response_time(time.time() - start_time)
            return True
            
        except (RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(f"Redis connection error: {e}")
            self._connected = False
            self._metrics.errors += 1
            return False
        except Exception as e:
            logger.error(f"Redis set error: {e}")
            self._metrics.errors += 1
            return False

    async def delete(self, key: str) -> bool:
        """Delete item from Redis cache."""
        if not self._connected:
            return False
            
        try:
            result = await self.redis.delete(f"cache:{key}")
            if result:
                self._metrics.deletes += 1
                return True
            return False
        except Exception as e:
            logger.error(f"Redis delete error: {e}")
            self._metrics.errors += 1
            return False

    async def delete_by_pattern(self, pattern: str) -> int:
        """Delete items matching pattern."""
        if not self._connected:
            return 0
            
        try:
            keys = await self.redis.keys(f"cache:{pattern}")
            if keys:
                deleted = await self.redis.delete(*keys)
                self._metrics.deletes += deleted
                return deleted
            return 0
        except Exception as e:
            logger.error(f"Redis pattern delete error: {e}")
            self._metrics.errors += 1
            return 0

    async def delete_by_tags(self, tags: List[str]) -> int:
        """Delete items with specified tags."""
        if not self._connected:
            return 0
            
        try:
            deleted_count = 0
            for tag in tags:
                keys = await self.redis.smembers(f"tag:{tag}")
                if keys:
                    cache_keys = [f"cache:{key.decode()}" for key in keys]
                    deleted = await self.redis.delete(*cache_keys)
                    deleted_count += deleted
                    
                    # Clean up tag set
                    await self.redis.delete(f"tag:{tag}")
                    
            self._metrics.deletes += deleted_count
            return deleted_count
        except Exception as e:
            logger.error(f"Redis tag delete error: {e}")
            self._metrics.errors += 1
            return 0

    async def clear(self) -> None:
        """Clear all cache items."""
        if not self._connected:
            return
            
        try:
            keys = await self.redis.keys("cache:*")
            tag_keys = await self.redis.keys("tag:*")
            all_keys = keys + tag_keys
            
            if all_keys:
                await self.redis.delete(*all_keys)
                
        except Exception as e:
            logger.error(f"Redis clear error: {e}")
            self._metrics.errors += 1

    async def _update_access_info(self, key: str, item: CacheItem) -> None:
        """Update access information in Redis."""
        try:
            await self.redis.hset(
                f"cache:{key}:meta",
                mapping={
                    'access_count': item.access_count,
                    'last_accessed': item.last_accessed.isoformat()
                }
            )
        except Exception as e:
            logger.debug(f"Failed to update access info: {e}")

    def _update_response_time(self, response_time: float) -> None:
        """Update average response time."""
        if self._metrics.avg_response_time == 0:
            self._metrics.avg_response_time = response_time
        else:
            self._metrics.avg_response_time = (self._metrics.avg_response_time + response_time) / 2

    def get_metrics(self) -> CacheMetrics:
        """Get Redis cache metrics."""
        self._metrics.last_updated = datetime.utcnow()
        return self._metrics

    async def close(self) -> None:
        """Close Redis connection."""
        if self.redis:
            await self.redis.close()
        if self._connection_pool:
            await self._connection_pool.disconnect()
        self._connected = False


class DatabaseCache:
    """Database-based persistent cache."""
    
    def __init__(self):
        self._metrics = CacheMetrics()
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize database cache tables."""
        if self._initialized:
            return
            
        try:
            async with db_manager.get_session() as session:
                # Create cache table if it doesn't exist
                await session.execute(text("""
                    CREATE TABLE IF NOT EXISTS cache_store (
                        key VARCHAR(255) PRIMARY KEY,
                        value TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        expires_at TIMESTAMP NULL,
                        access_count INTEGER DEFAULT 0,
                        last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        tags TEXT NULL,
                        size_bytes INTEGER DEFAULT 0
                    )
                """))
                
                # Create index for expiration cleanup
                await session.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_cache_expires_at 
                    ON cache_store(expires_at) 
                    WHERE expires_at IS NOT NULL
                """))
                
                await session.commit()
                
            self._initialized = True
            logger.info("Database cache initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database cache: {e}")

    async def get(self, key: str) -> Optional[CacheItem]:
        """Get item from database cache."""
        try:
            async with db_manager.get_session() as session:
                # Clean expired items first
                await self._cleanup_expired(session)
                
                result = await session.execute(text("""
                    SELECT value, created_at, expires_at, access_count, 
                           last_accessed, tags, size_bytes
                    FROM cache_store 
                    WHERE key = :key 
                    AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
                """), {'key': key})
                
                row = result.fetchone()
                if not row:
                    self._metrics.misses += 1
                    return None
                    
                item = CacheItem(
                    value=json.loads(row[0]),
                    created_at=row[1],
                    expires_at=row[2],
                    access_count=row[3],
                    last_accessed=row[4],
                    tags=set(json.loads(row[5])) if row[5] else set(),
                    size_bytes=row[6]
                )
                
                item.touch()
                
                # Update access info asynchronously
                asyncio.create_task(self._update_access_info(key, item))
                
                self._metrics.hits += 1
                return item
                
        except Exception as e:
            logger.error(f"Database cache get error: {e}")
            self._metrics.errors += 1
            return None

    async def set(self, key: str, item: CacheItem) -> bool:
        """Set item in database cache."""
        try:
            async with db_manager.get_session() as session:
                serialized_value = json.dumps(item.value)
                serialized_tags = json.dumps(list(item.tags))
                
                # Upsert cache item
                await session.execute(text("""
                    INSERT INTO cache_store 
                    (key, value, created_at, expires_at, access_count, 
                     last_accessed, tags, size_bytes)
                    VALUES (:key, :value, :created_at, :expires_at, :access_count,
                            :last_accessed, :tags, :size_bytes)
                    ON CONFLICT (key) DO UPDATE SET
                        value = EXCLUDED.value,
                        created_at = EXCLUDED.created_at,
                        expires_at = EXCLUDED.expires_at,
                        access_count = EXCLUDED.access_count,
                        last_accessed = EXCLUDED.last_accessed,
                        tags = EXCLUDED.tags,
                        size_bytes = EXCLUDED.size_bytes
                """), {
                    'key': key,
                    'value': serialized_value,
                    'created_at': item.created_at,
                    'expires_at': item.expires_at,
                    'access_count': item.access_count,
                    'last_accessed': item.last_accessed,
                    'tags': serialized_tags,
                    'size_bytes': len(serialized_value)
                })
                
                await session.commit()
                self._metrics.writes += 1
                return True
                
        except Exception as e:
            logger.error(f"Database cache set error: {e}")
            self._metrics.errors += 1
            return False

    async def delete(self, key: str) -> bool:
        """Delete item from database cache."""
        try:
            async with db_manager.get_session() as session:
                result = await session.execute(text("""
                    DELETE FROM cache_store WHERE key = :key
                """), {'key': key})
                
                deleted = result.rowcount > 0
                if deleted:
                    self._metrics.deletes += 1
                    
                await session.commit()
                return deleted
                
        except Exception as e:
            logger.error(f"Database cache delete error: {e}")
            self._metrics.errors += 1
            return False

    async def delete_by_pattern(self, pattern: str) -> int:
        """Delete items matching SQL pattern."""
        try:
            async with db_manager.get_session() as session:
                result = await session.execute(text("""
                    DELETE FROM cache_store WHERE key LIKE :pattern
                """), {'pattern': pattern})
                
                deleted = result.rowcount
                self._metrics.deletes += deleted
                
                await session.commit()
                return deleted
                
        except Exception as e:
            logger.error(f"Database cache pattern delete error: {e}")
            self._metrics.errors += 1
            return 0

    async def clear(self) -> None:
        """Clear all cache items."""
        try:
            async with db_manager.get_session() as session:
                await session.execute(text("DELETE FROM cache_store"))
                await session.commit()
        except Exception as e:
            logger.error(f"Database cache clear error: {e}")
            self._metrics.errors += 1

    async def _update_access_info(self, key: str, item: CacheItem) -> None:
        """Update access information."""
        try:
            async with db_manager.get_session() as session:
                await session.execute(text("""
                    UPDATE cache_store 
                    SET access_count = :access_count, 
                        last_accessed = :last_accessed
                    WHERE key = :key
                """), {
                    'key': key,
                    'access_count': item.access_count,
                    'last_accessed': item.last_accessed
                })
                await session.commit()
        except Exception as e:
            logger.debug(f"Failed to update database cache access info: {e}")

    async def _cleanup_expired(self, session: AsyncSession) -> None:
        """Clean up expired cache items."""
        try:
            await session.execute(text("""
                DELETE FROM cache_store 
                WHERE expires_at IS NOT NULL 
                AND expires_at <= CURRENT_TIMESTAMP
            """))
        except Exception as e:
            logger.debug(f"Cache cleanup error: {e}")

    def get_metrics(self) -> CacheMetrics:
        """Get database cache metrics."""
        self._metrics.last_updated = datetime.utcnow()
        return self._metrics


class MultiLevelCache:
    """Multi-level cache manager orchestrating L1, L2, and L3 caches."""
    
    def __init__(self, 
                 l1_capacity: int = 1000,
                 redis_url: str = None,
                 enable_l3: bool = True):
        """
        Initialize multi-level cache.
        
        Args:
            l1_capacity: Maximum items in L1 cache
            redis_url: Redis connection URL
            enable_l3: Enable database cache layer
        """
        self.l1_cache = ThreadSafeLRUCache(capacity=l1_capacity)
        self.l2_cache = RedisCache(redis_url or settings.REDIS_URL)
        self.l3_cache = DatabaseCache() if enable_l3 else None
        
        self._enabled_levels = {CacheLevel.L1: True}
        self._global_metrics = CacheMetrics()
        self._invalidation_handlers: Dict[str, List[Callable]] = {}
        
        # Background tasks
        self._cleanup_task: Optional[asyncio.Task] = None

    async def initialize(self) -> None:
        """Initialize all cache levels."""
        logger.info("Initializing multi-level cache system")
        
        # Initialize L2 Redis cache
        try:
            await self.l2_cache.initialize()
            if self.l2_cache._connected:
                self._enabled_levels[CacheLevel.L2] = True
                logger.info("L2 Redis cache enabled")
            else:
                logger.warning("L2 Redis cache disabled due to connection failure")
        except Exception as e:
            logger.error(f"L2 cache initialization failed: {e}")
            
        # Initialize L3 database cache
        if self.l3_cache:
            try:
                await self.l3_cache.initialize()
                self._enabled_levels[CacheLevel.L3] = True
                logger.info("L3 Database cache enabled")
            except Exception as e:
                logger.error(f"L3 cache initialization failed: {e}")
                
        # Start background cleanup
        self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
        
        logger.info(f"Multi-level cache initialized with levels: {list(self._enabled_levels.keys())}")

    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache, checking L1 -> L2 -> L3 in order.
        Promotes values to higher levels on cache hits.
        """
        start_time = time.time()
        
        # Try L1 cache first
        item = self.l1_cache.get(key)
        if item and not item.is_expired():
            self._update_global_metrics('hit', time.time() - start_time)
            return item.value
            
        # Try L2 Redis cache
        if CacheLevel.L2 in self._enabled_levels:
            item = await self.l2_cache.get(key)
            if item and not item.is_expired():
                # Promote to L1
                self.l1_cache.set(key, item)
                self._update_global_metrics('hit', time.time() - start_time)
                return item.value
                
        # Try L3 database cache
        if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
            item = await self.l3_cache.get(key)
            if item and not item.is_expired():
                # Promote to L1 and L2
                self.l1_cache.set(key, item)
                if CacheLevel.L2 in self._enabled_levels:
                    await self.l2_cache.set(key, item)
                self._update_global_metrics('hit', time.time() - start_time)
                return item.value
                
        self._update_global_metrics('miss', time.time() - start_time)
        return None

    async def set(self, 
                  key: str, 
                  value: Any, 
                  ttl: Optional[int] = None,
                  tags: Optional[Set[str]] = None,
                  strategy: CacheStrategy = CacheStrategy.CACHE_ASIDE) -> bool:
        """
        Set value in cache using specified strategy.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
            tags: Tags for invalidation
            strategy: Caching strategy to use
        """
        start_time = time.time()
        now = datetime.utcnow()
        
        # Create cache item
        item = CacheItem(
            value=value,
            created_at=now,
            expires_at=now + timedelta(seconds=ttl) if ttl else None,
            tags=tags or set()
        )
        
        success = False
        
        try:
            if strategy == CacheStrategy.WRITE_THROUGH:
                # Write to all levels synchronously
                self.l1_cache.set(key, item)
                
                if CacheLevel.L2 in self._enabled_levels:
                    await self.l2_cache.set(key, item, ttl)
                    
                if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
                    await self.l3_cache.set(key, item)
                    
                success = True
                
            elif strategy == CacheStrategy.WRITE_BEHIND:
                # Write to L1 immediately, others asynchronously
                self.l1_cache.set(key, item)
                success = True
                
                # Async writes to L2 and L3
                if CacheLevel.L2 in self._enabled_levels:
                    asyncio.create_task(self.l2_cache.set(key, item, ttl))
                    
                if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
                    asyncio.create_task(self.l3_cache.set(key, item))
                    
            else:  # CACHE_ASIDE
                # Write to all available levels
                self.l1_cache.set(key, item)
                
                tasks = []
                if CacheLevel.L2 in self._enabled_levels:
                    tasks.append(self.l2_cache.set(key, item, ttl))
                    
                if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
                    tasks.append(self.l3_cache.set(key, item))
                    
                if tasks:
                    results = await asyncio.gather(*tasks, return_exceptions=True)
                    success = any(isinstance(r, bool) and r for r in results)
                else:
                    success = True
                    
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            success = False
            
        self._update_global_metrics('write' if success else 'error', time.time() - start_time)
        return success

    async def delete(self, key: str) -> bool:
        """Delete key from all cache levels."""
        success = False
        
        # Delete from L1
        success |= self.l1_cache.delete(key)
        
        # Delete from L2
        if CacheLevel.L2 in self._enabled_levels:
            success |= await self.l2_cache.delete(key)
            
        # Delete from L3
        if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
            success |= await self.l3_cache.delete(key)
            
        if success:
            self._global_metrics.deletes += 1
            
        return success

    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate cache keys matching pattern."""
        total_deleted = 0
        
        # Pattern matching for L1 requires iteration (not efficient, but thorough)
        if hasattr(self.l1_cache, '_cache'):
            l1_keys_to_delete = []
            with self.l1_cache._lock:
                for key in self.l1_cache._cache.keys():
                    if self._pattern_matches(pattern, key):
                        l1_keys_to_delete.append(key)
                        
            for key in l1_keys_to_delete:
                if self.l1_cache.delete(key):
                    total_deleted += 1
                    
        # L2 Redis pattern deletion
        if CacheLevel.L2 in self._enabled_levels:
            total_deleted += await self.l2_cache.delete_by_pattern(pattern)
            
        # L3 database pattern deletion
        if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
            # Convert glob pattern to SQL LIKE pattern
            sql_pattern = pattern.replace('*', '%').replace('?', '_')
            total_deleted += await self.l3_cache.delete_by_pattern(sql_pattern)
            
        return total_deleted

    async def invalidate_tags(self, tags: List[str]) -> int:
        """Invalidate cache items with specified tags."""
        total_deleted = 0
        
        # L1 tag invalidation
        l1_keys_to_delete = []
        if hasattr(self.l1_cache, '_cache'):
            with self.l1_cache._lock:
                for key, item in self.l1_cache._cache.items():
                    if item.tags and any(tag in item.tags for tag in tags):
                        l1_keys_to_delete.append(key)
                        
        for key in l1_keys_to_delete:
            if self.l1_cache.delete(key):
                total_deleted += 1
                
        # L2 tag invalidation
        if CacheLevel.L2 in self._enabled_levels:
            total_deleted += await self.l2_cache.delete_by_tags(tags)
            
        # L3 tag invalidation (would need JSON operations)
        # Implementation depends on database capabilities
        
        return total_deleted

    def _pattern_matches(self, pattern: str, key: str) -> bool:
        """Check if key matches glob pattern."""
        # Convert glob pattern to regex
        regex_pattern = pattern.replace('*', '.*').replace('?', '.')
        return re.match(f'^{regex_pattern}$', key) is not None

    async def clear_all(self) -> None:
        """Clear all cache levels."""
        self.l1_cache.clear()
        
        if CacheLevel.L2 in self._enabled_levels:
            await self.l2_cache.clear()
            
        if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
            await self.l3_cache.clear()

    def get_metrics(self) -> Dict[str, CacheMetrics]:
        """Get metrics for all cache levels."""
        metrics = {
            'global': self._global_metrics,
            'l1': self.l1_cache.get_metrics()
        }
        
        if CacheLevel.L2 in self._enabled_levels:
            metrics['l2'] = self.l2_cache.get_metrics()
            
        if CacheLevel.L3 in self._enabled_levels and self.l3_cache:
            metrics['l3'] = self.l3_cache.get_metrics()
            
        return metrics

    def _update_global_metrics(self, operation: str, response_time: float):
        """Update global cache metrics."""
        if operation == 'hit':
            self._global_metrics.hits += 1
        elif operation == 'miss':
            self._global_metrics.misses += 1
        elif operation == 'write':
            self._global_metrics.writes += 1
        elif operation == 'error':
            self._global_metrics.errors += 1
            
        # Update response time
        if self._global_metrics.avg_response_time == 0:
            self._global_metrics.avg_response_time = response_time
        else:
            self._global_metrics.avg_response_time = (
                self._global_metrics.avg_response_time + response_time
            ) / 2
            
        self._global_metrics.last_updated = datetime.utcnow()

    async def _periodic_cleanup(self):
        """Periodic cleanup of expired items."""
        while True:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                # Cleanup would normally remove expired items
                # L1 cleanup happens automatically on access
                # L2 Redis handles TTL automatically
                # L3 database cleanup handled in _cleanup_expired
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Periodic cleanup error: {e}")

    async def close(self):
        """Close all cache connections."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            
        if CacheLevel.L2 in self._enabled_levels:
            await self.l2_cache.close()


# Global cache instance
cache_manager: Optional[MultiLevelCache] = None


async def get_cache() -> MultiLevelCache:
    """Get or create global cache instance."""
    global cache_manager
    
    if cache_manager is None:
        cache_manager = MultiLevelCache()
        await cache_manager.initialize()
        
    return cache_manager


# Smart Caching Decorators

def cache_result(
    ttl: int = 300,
    key: Optional[str] = None,
    tags: Optional[Set[str]] = None,
    strategy: CacheStrategy = CacheStrategy.CACHE_ASIDE,
    enabled: bool = True
):
    """
    Decorator to cache function results.
    
    Args:
        ttl: Time to live in seconds
        key: Custom cache key template (supports {param} placeholders)
        tags: Tags for cache invalidation
        strategy: Caching strategy
        enabled: Enable/disable caching
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not enabled:
                return await func(*args, **kwargs)
                
            cache = await get_cache()
            
            # Generate cache key
            cache_key = key
            if cache_key is None:
                cache_key = f"{func.__module__}.{func.__name__}"
                
            # Replace placeholders in key
            if args:
                cache_key += f":args:{hashlib.md5(str(args).encode()).hexdigest()[:8]}"
            if kwargs:
                cache_key += f":kwargs:{hashlib.md5(str(sorted(kwargs.items())).encode()).hexdigest()[:8]}"
                
            # Try to get from cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                return cached_value
                
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await cache.set(cache_key, result, ttl=ttl, tags=tags, strategy=strategy)
            
            return result
            
        return wrapper
    return decorator


def invalidate_cache(pattern: Optional[str] = None, tags: Optional[List[str]] = None):
    """
    Decorator to invalidate cache after function execution.
    
    Args:
        pattern: Cache key pattern to invalidate
        tags: Cache tags to invalidate
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            
            # Invalidate cache
            cache = await get_cache()
            
            if pattern:
                await cache.invalidate_pattern(pattern)
            if tags:
                await cache.invalidate_tags(tags)
                
            return result
            
        return wrapper
    return decorator


def cache_aside(ttl: int = 300, key_prefix: str = ""):
    """
    Cache-aside decorator for read operations.
    
    Args:
        ttl: Time to live in seconds  
        key_prefix: Prefix for cache keys
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache = await get_cache()
            
            # Generate cache key
            key_parts = [key_prefix] if key_prefix else []
            key_parts.extend([func.__name__])
            
            if args:
                key_parts.append(hashlib.md5(str(args).encode()).hexdigest()[:8])
            if kwargs:
                key_parts.append(hashlib.md5(str(sorted(kwargs.items())).encode()).hexdigest()[:8])
                
            cache_key = ":".join(key_parts)
            
            # Try cache first
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                return cached_value
                
            # Execute function and cache
            result = await func(*args, **kwargs)
            await cache.set(
                cache_key, 
                result, 
                ttl=ttl, 
                strategy=CacheStrategy.CACHE_ASIDE
            )
            
            return result
            
        return wrapper
    return decorator


# Cache monitoring utilities

class CacheMonitor:
    """Cache monitoring and alerting."""
    
    def __init__(self):
        self.alert_thresholds = {
            'hit_ratio_min': 0.7,       # Alert if hit ratio drops below 70%
            'error_rate_max': 0.1,      # Alert if error rate exceeds 10%
            'response_time_max': 1.0    # Alert if avg response time > 1s
        }

    async def check_health(self) -> Dict[str, Any]:
        """Check cache system health."""
        cache = await get_cache()
        metrics = cache.get_metrics()
        
        health_status = {
            'status': 'healthy',
            'levels_enabled': list(cache._enabled_levels.keys()),
            'alerts': [],
            'metrics': {}
        }
        
        for level, level_metrics in metrics.items():
            health_status['metrics'][level] = asdict(level_metrics)
            
            # Check thresholds
            if level_metrics.hit_ratio < self.alert_thresholds['hit_ratio_min']:
                health_status['alerts'].append({
                    'level': level,
                    'type': 'low_hit_ratio',
                    'value': level_metrics.hit_ratio,
                    'threshold': self.alert_thresholds['hit_ratio_min']
                })
                
            total_ops = level_metrics.hits + level_metrics.misses + level_metrics.writes
            if total_ops > 0:
                error_rate = level_metrics.errors / total_ops
                if error_rate > self.alert_thresholds['error_rate_max']:
                    health_status['alerts'].append({
                        'level': level,
                        'type': 'high_error_rate',
                        'value': error_rate,
                        'threshold': self.alert_thresholds['error_rate_max']
                    })
                    
            if level_metrics.avg_response_time > self.alert_thresholds['response_time_max']:
                health_status['alerts'].append({
                    'level': level,
                    'type': 'high_response_time',
                    'value': level_metrics.avg_response_time,
                    'threshold': self.alert_thresholds['response_time_max']
                })
                
        if health_status['alerts']:
            health_status['status'] = 'degraded' if len(health_status['alerts']) < 3 else 'unhealthy'
            
        return health_status


# Global monitor instance
cache_monitor = CacheMonitor()


# Utility functions for cache management

async def warm_cache(keys_and_loaders: Dict[str, Callable], ttl: int = 300):
    """
    Warm cache with pre-computed values.
    
    Args:
        keys_and_loaders: Dict mapping cache keys to loader functions
        ttl: Time to live for cached values
    """
    cache = await get_cache()
    
    for cache_key, loader_func in keys_and_loaders.items():
        try:
            value = await loader_func() if asyncio.iscoroutinefunction(loader_func) else loader_func()
            await cache.set(cache_key, value, ttl=ttl)
            logger.info(f"Warmed cache key: {cache_key}")
        except Exception as e:
            logger.error(f"Failed to warm cache key {cache_key}: {e}")


async def export_cache_stats() -> Dict[str, Any]:
    """Export comprehensive cache statistics."""
    cache = await get_cache()
    health_status = await cache_monitor.check_health()
    
    return {
        'timestamp': datetime.utcnow().isoformat(),
        'health': health_status,
        'configuration': {
            'enabled_levels': list(cache._enabled_levels.keys()),
            'l1_capacity': cache.l1_cache.capacity if hasattr(cache.l1_cache, 'capacity') else 'unknown'
        }
    }