"""Redis connection management with robust error handling and fallbacks."""

import asyncio

from loguru import logger

from core.config_secure import settings

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    redis = None
    REDIS_AVAILABLE = False


class RedisConnectionManager:
    """Manages Redis connections with automatic reconnection and fallback."""

    def __init__(self):
        self.redis_client: redis.Redis | None = None
        self.connection_healthy = False
        self._connection_lock = asyncio.Lock()

    async def get_client(self, timeout: int = 5) -> redis.Redis | None:
        """Get Redis client with automatic connection and health checking."""
        if not REDIS_AVAILABLE:
            logger.warning("Redis library not available")
            return None

        # Return existing healthy connection
        if self.connection_healthy and self.redis_client:
            try:
                # Quick health check
                await asyncio.wait_for(self.redis_client.ping(), timeout=1)
                return self.redis_client
            except Exception:
                logger.warning("Redis connection became unhealthy, reconnecting...")
                self.connection_healthy = False

        # Create new connection if needed
        async with self._connection_lock:
            if not self.connection_healthy:
                await self._create_connection(timeout)

        return self.redis_client if self.connection_healthy else None

    async def _create_connection(self, timeout: int = 5) -> None:
        """Create a new Redis connection with proper error handling."""
        try:
            # Close existing connection if any
            if self.redis_client:
                try:
                    await self.redis_client.close()
                except Exception:
                    pass

            # Create connection from URL or individual settings
            if hasattr(settings, "REDIS_URL") and settings.REDIS_URL:
                self.redis_client = redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=timeout,
                    socket_timeout=timeout,
                    socket_keepalive=True,
                    retry_on_timeout=True,
                    health_check_interval=30,
                )
            else:
                # Fallback to individual settings
                self.redis_client = redis.Redis(
                    host=getattr(settings, "REDIS_HOST", "localhost"),
                    port=getattr(settings, "REDIS_PORT", 6379),
                    password=getattr(settings, "REDIS_PASSWORD", None),
                    decode_responses=True,
                    socket_connect_timeout=timeout,
                    socket_timeout=timeout,
                    socket_keepalive=True,
                    retry_on_timeout=True,
                    health_check_interval=30,
                )

            # Test connection
            await asyncio.wait_for(self.redis_client.ping(), timeout=timeout)
            self.connection_healthy = True
            logger.info("✅ Redis connection established successfully")

        except TimeoutError:
            logger.error(f"Redis connection timed out after {timeout}s")
            self.connection_healthy = False
            self.redis_client = None
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.connection_healthy = False
            self.redis_client = None

    async def close(self) -> None:
        """Close Redis connection gracefully."""
        if self.redis_client:
            try:
                await self.redis_client.close()
                logger.info("Redis connection closed")
            except Exception as e:
                logger.warning(f"Error closing Redis connection: {e}")
            finally:
                self.redis_client = None
                self.connection_healthy = False

    async def is_healthy(self) -> bool:
        """Check if Redis connection is healthy."""
        client = await self.get_client(timeout=2)
        return client is not None and self.connection_healthy


# Global Redis connection manager
redis_manager = RedisConnectionManager()


# Convenience functions for backward compatibility
async def get_redis_client() -> redis.Redis | None:
    """Get Redis client instance."""
    return await redis_manager.get_client()


async def is_redis_available() -> bool:
    """Check if Redis is available and connected."""
    return await redis_manager.is_healthy()


# Context manager for Redis operations with automatic error handling
class RedisContext:
    """Context manager for Redis operations with fallback handling."""

    def __init__(self, timeout: int = 5):
        self.timeout = timeout
        self.client = None

    async def __aenter__(self):
        self.client = await redis_manager.get_client(self.timeout)
        return self.client

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Connection is managed by the manager, no need to close here
        pass


# Decorator for Redis-dependent functions
def redis_fallback(fallback_value=None):
    """Decorator that provides fallback when Redis is unavailable."""

    def decorator(func):
        async def wrapper(*args, **kwargs):
            try:
                client = await get_redis_client()
                if client is None:
                    logger.warning(
                        f"Redis unavailable, using fallback for {func.__name__}",
                    )
                    return fallback_value
                return await func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Redis operation failed in {func.__name__}: {e}")
                return fallback_value

        return wrapper

    return decorator
