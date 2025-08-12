# Caching Strategy Documentation

## Overview

The HODOS Marketing platform implements a comprehensive caching strategy using Redis to improve performance, reduce database load, and provide a better user experience.

## Architecture

### Cache Layers

1. **API Response Cache**
   - Caches entire API responses
   - TTL: 1-5 minutes for dynamic content
   - TTL: 1 hour for static content
   - Invalidated on data changes

2. **Database Query Cache**
   - Caches expensive database queries
   - TTL: 5-10 minutes
   - Write-through strategy for consistency

3. **Computed Values Cache**
   - Analytics calculations
   - ML model predictions
   - TTL: Variable based on computation cost

4. **Session Cache**
   - User sessions
   - Authentication tokens
   - TTL: Based on session timeout

## Caching Strategies

### 1. Lazy Loading (Cache-Aside)
Most common pattern - load data on demand
```python
@cache_endpoint(ttl=300)
async def get_data():
    # Data loaded from DB if not in cache
    return data
```

### 2. Write-Through
Update cache when data is written
```python
@cache_query(model=Campaign, ttl=600)
async def update_campaign(campaign_id, data):
    # Updates both DB and cache
    return updated_campaign
```

### 3. Refresh-Ahead
Proactively refresh cache before expiration
```python
config = CacheConfig(
    strategy=CacheStrategy.REFRESH_AHEAD,
    refresh_threshold=0.8  # Refresh at 80% of TTL
)
```

### 4. Write-Behind
Asynchronous write to persistent storage
```python
config = CacheConfig(
    strategy=CacheStrategy.WRITE_BEHIND
)
```

## Implementation Examples

### Basic Caching
```python
from core.cache import cached, cache

# Simple function caching
@cached(ttl=300, key_prefix="user_profile")
async def get_user_profile(user_id: str):
    return await db.get_user(user_id)

# Manual caching
await cache.set("key", value, ttl=3600)
value = await cache.get("key")
```

### API Endpoint Caching
```python
from core.cache import cache_endpoint

@router.get("/analytics/dashboard")
@cache_endpoint(ttl=300, vary_by=["user", "query"])
async def get_dashboard(
    workspace_id: str,
    period: str = "7d",
    current_user: User = Depends(get_current_user)
):
    # Response cached per user and query params
    return dashboard_data
```

### Database Query Caching
```python
from core.cache import cache_query

@cache_query(model=Campaign, ttl=600)
async def get_active_campaigns(workspace_id: str):
    return await db.query(Campaign).filter(
        Campaign.workspace_id == workspace_id,
        Campaign.status == "active"
    ).all()
```

### Cache Invalidation
```python
from core.cache import CacheInvalidator

# Invalidate user cache
await CacheInvalidator.invalidate_user(user_id)

# Invalidate workspace cache
await CacheInvalidator.invalidate_workspace(workspace_id)

# Invalidate by pattern
await cache.clear_pattern("analytics:*")

# Invalidate by tags
await cache.invalidate_tags(["campaigns", "workspace_123"])
```

### Cache Warming
```python
from core.cache import cache_warmer

# Warm user data
await cache_warmer.warm_user_data(user_id)

# Warm analytics data
await cache_warmer.warm_analytics_data(workspace_id)

# Schedule periodic warming
await cache_warmer.schedule_warming(interval=3600)
```

## Cache Keys

### Naming Convention
```
{prefix}:{entity}:{id}:{attributes}
```

Examples:
- `user:123:profile`
- `workspace:456:campaigns:active`
- `analytics:789:dashboard:7d`
- `api:get_campaigns:user:123:query:a1b2c3`

### Key Generation
```python
from core.cache import CacheKey

# Automatic key generation
key = CacheKey.generate("user", user_id, "profile")

# Pattern matching
pattern = CacheKey.pattern("user", "*")
```

## Configuration

### Cache Configuration
```python
from core.cache import CacheConfig, CacheStrategy

config = CacheConfig(
    ttl=3600,  # 1 hour
    prefix="myapp",
    strategy=CacheStrategy.LAZY,
    compress=True,  # Compress large values
    compress_threshold=1024,  # 1KB
    serialize_method="json",  # or "pickle"
    max_size=10485760,  # 10MB max value size
    track_stats=True
)
```

### Environment Variables
```bash
REDIS_URL=redis://localhost:6379/0
REDIS_MAX_CONNECTIONS=50
CACHE_DEFAULT_TTL=3600
CACHE_KEY_PREFIX=hodos
```

## Monitoring

### Cache Statistics
```python
# Get cache stats
stats = await cache.get_info()

# Returns:
{
    "redis": {
        "version": "7.0.5",
        "memory_used": "125MB",
        "keyspace_hits": 15234,
        "keyspace_misses": 1823,
        "evicted_keys": 0
    },
    "cache_stats": {
        "hits": 12543,
        "misses": 1456,
        "hit_rate": 89.6,
        "sets": 13999,
        "deletes": 234,
        "errors": 5
    }
}
```

### Cache Monitoring API
```bash
# Get cache statistics
GET /api/cache/stats

# List cache keys
GET /api/cache/keys?pattern=user:*&limit=100

# Check cache health
GET /api/cache/health

# Clear specific patterns
DELETE /api/cache/keys?pattern=analytics:*
```

## Best Practices

### 1. TTL Strategy
- User-specific data: 5-15 minutes
- Analytics data: 5-30 minutes  
- Configuration data: 1-24 hours
- Static content: 1-7 days

### 2. Cache Key Design
- Use consistent naming patterns
- Include version in keys when needed
- Keep keys reasonably short
- Use hashing for long keys

### 3. Cache Invalidation
- Invalidate on write operations
- Use tags for group invalidation
- Set up cascading invalidation
- Monitor for stale data

### 4. Error Handling
```python
@cached(ttl=300)
async def get_data():
    try:
        return await fetch_data()
    except CacheError:
        # Fallback to direct DB access
        return await fetch_from_db()
```

### 5. Compression
- Enable for values > 1KB
- Use zlib compression
- Monitor compression ratio
- Balance CPU vs network

### 6. Memory Management
- Set max memory policy
- Monitor memory usage
- Use eviction policies (LRU)
- Regular cache cleanup

## Performance Optimization

### 1. Batch Operations
```python
# Get multiple keys
values = await cache.get_many(["key1", "key2", "key3"])

# Set multiple keys
await cache.set_many({
    "key1": value1,
    "key2": value2,
    "key3": value3
}, ttl=300)
```

### 2. Pipeline Operations
```python
async with cache.pipeline() as pipe:
    pipe.set("key1", value1)
    pipe.set("key2", value2)
    pipe.expire("key3", 300)
    await pipe.execute()
```

### 3. Connection Pooling
- Configured automatically
- Max connections: 50
- Connection timeout: 5s
- Idle timeout: 300s

## Security Considerations

### 1. Data Sensitivity
- Don't cache sensitive data (passwords, tokens)
- Encrypt sensitive cached data
- Use short TTLs for user data
- Implement access controls

### 2. Cache Poisoning Prevention
- Validate data before caching
- Use authenticated Redis
- Monitor for anomalies
- Regular security audits

### 3. Network Security
- Use Redis AUTH
- Enable TLS/SSL
- Restrict network access
- Use VPC/private networks

## Troubleshooting

### Common Issues

1. **High Miss Rate**
   - Check TTL settings
   - Verify key generation
   - Monitor evictions
   - Check memory limits

2. **Slow Performance**
   - Check network latency
   - Monitor Redis CPU
   - Review key patterns
   - Check serialization

3. **Memory Issues**
   - Set maxmemory policy
   - Monitor key sizes
   - Implement cleanup
   - Use compression

4. **Stale Data**
   - Review invalidation
   - Check TTL values
   - Monitor updates
   - Implement versioning

### Debug Tools

```python
# Enable debug logging
import logging
logging.getLogger("cache").setLevel(logging.DEBUG)

# Cache key inspection
key_info = await cache.debug_key("user:123:profile")

# Performance profiling
with cache.profile() as prof:
    await cache.get("key")
print(prof.stats)
```

## Migration Guide

### Adding Caching to Existing Endpoints

1. Identify cacheable endpoints
2. Determine appropriate TTL
3. Add cache decorator
4. Implement invalidation
5. Monitor performance

### Example Migration
```python
# Before
@router.get("/data")
async def get_data():
    return await expensive_query()

# After
@router.get("/data")
@cache_endpoint(ttl=300, vary_by=["user"])
async def get_data():
    return await expensive_query()

# With invalidation
@router.post("/data")
async def update_data(data):
    result = await save_data(data)
    await cache.clear_pattern("api:get_data:*")
    return result
```