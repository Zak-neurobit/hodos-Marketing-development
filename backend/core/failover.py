"""Failover System for HODOS Marketing.

Provides automatic database failover, Redis sentinel configuration,
circuit breakers for external services, and graceful degradation patterns.
"""

import asyncio
import contextlib
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Optional

import aiohttp
import redis.asyncio as redis
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import create_async_engine

from .config import settings

logger = logging.getLogger(__name__)


class ServiceState(str, Enum):
    """Service state enumeration."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CIRCUIT_OPEN = "circuit_open"
    RECOVERY = "recovery"


class FailoverConfig(BaseModel):
    """Failover system configuration."""

    # Circuit breaker settings
    failure_threshold: int = Field(
        default=5,
        description="Failures before opening circuit",
    )
    recovery_timeout: int = Field(default=60, description="Recovery timeout in seconds")
    success_threshold: int = Field(
        default=3,
        description="Successes needed to close circuit",
    )

    # Database failover
    enable_db_failover: bool = Field(
        default=True,
        description="Enable database failover",
    )
    db_replica_urls: list[str] = Field(
        default_factory=list, description="Database replica URLs"
    )
    db_health_check_interval: int = Field(
        default=30,
        description="DB health check interval",
    )

    # Redis failover
    enable_redis_failover: bool = Field(
        default=True,
        description="Enable Redis failover",
    )
    redis_sentinel_hosts: list[dict[str, Any]] = Field(
        default_factory=list, description="Redis sentinel hosts"
    )
    redis_master_name: str = Field(default="mymaster", description="Redis master name")

    # External service settings
    external_service_timeout: int = Field(
        default=30,
        description="External service timeout",
    )
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    retry_delay: float = Field(default=1.0, description="Retry delay in seconds")


class CircuitBreaker:
    """Circuit breaker implementation for external services."""

    def __init__(self, name: str, config: FailoverConfig):
        self.name = name
        self.config = config
        self.failure_count = 0
        self.success_count = 0
        self.state = ServiceState.HEALTHY
        self.last_failure_time: datetime | None = None
        self.last_success_time: Optional[datetime] = None

    async def call(self, func: Callable, *args, **kwargs):
        """Execute function through circuit breaker."""
        if self.state == ServiceState.CIRCUIT_OPEN:
            if await self._should_attempt_reset():
                self.state = ServiceState.RECOVERY
                logger.info(f"Circuit breaker {self.name}: Attempting recovery")
            else:
                raise CircuitBreakerOpenError(f"Circuit breaker {self.name} is open")

        try:
            result = await func(*args, **kwargs)
            await self._record_success()
            return result

        except Exception:
            await self._record_failure()
            raise

    async def _should_attempt_reset(self) -> bool:
        """Check if circuit should attempt recovery."""
        if not self.last_failure_time:
            return True

        time_since_failure = datetime.now(UTC) - self.last_failure_time
        return time_since_failure.total_seconds() > self.config.recovery_timeout

    async def _record_success(self):
        """Record successful operation."""
        self.last_success_time = datetime.now(UTC)
        self.failure_count = 0

        if self.state == ServiceState.RECOVERY:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self.state = ServiceState.HEALTHY
                self.success_count = 0
                logger.info(f"Circuit breaker {self.name}: Recovered to healthy state")

        elif self.state == ServiceState.DEGRADED:
            self.success_count += 1
            if self.success_count >= self.config.success_threshold:
                self.state = ServiceState.HEALTHY
                self.success_count = 0
                logger.info(
                    f"Circuit breaker {self.name}: Recovered from degraded state",
                )

    async def _record_failure(self):
        """Record failed operation."""
        self.last_failure_time = datetime.now(UTC)
        self.failure_count += 1
        self.success_count = 0

        if self.failure_count >= self.config.failure_threshold:
            if self.state != ServiceState.CIRCUIT_OPEN:
                self.state = ServiceState.CIRCUIT_OPEN
                logger.error(
                    f"Circuit breaker {self.name}: Opened due to {self.failure_count} failures",
                )
        elif self.failure_count >= self.config.failure_threshold // 2:
            if self.state == ServiceState.HEALTHY:
                self.state = ServiceState.DEGRADED
                logger.warning(
                    f"Circuit breaker {self.name}: Degraded due to {self.failure_count} failures",
                )

    def get_status(self) -> dict[str, Any]:
        """Get circuit breaker status."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure": self.last_failure_time.isoformat()
            if self.last_failure_time
            else None,
            "last_success": self.last_success_time.isoformat()
            if self.last_success_time
            else None,
        }


class DatabaseFailover:
    """Database failover manager."""

    def __init__(self, config: FailoverConfig):
        self.config = config
        self.primary_url = settings.DATABASE_URL
        self.replica_urls = config.db_replica_urls
        self.current_url = self.primary_url
        self.engines: dict[str, Any] = {}
        self.circuit_breakers: dict[str, CircuitBreaker] = {}
        self.health_check_task: asyncio.Task | None = None
        self._running = False

        # Initialize circuit breakers for all database URLs
        for i, url in enumerate([self.primary_url, *self.replica_urls]):
            db_name = "primary" if i == 0 else f"replica_{i}"
            self.circuit_breakers[url] = CircuitBreaker(f"database_{db_name}", config)

    async def initialize(self):
        """Initialize database failover system."""
        if not self.config.enable_db_failover:
            logger.info("Database failover disabled")
            return

        # Create engines for all databases
        for url in [self.primary_url, *self.replica_urls]:
            try:
                engine = create_async_engine(
                    url,
                    pool_size=5,
                    max_overflow=10,
                    pool_pre_ping=True,
                    pool_recycle=3600,
                    echo=False,
                )
                self.engines[url] = engine
                logger.info(f"Database engine created for: {url[:20]}...")
            except Exception as e:
                logger.error(f"Failed to create engine for {url}: {e}")

        # Start health check task
        self._running = True
        self.health_check_task = asyncio.create_task(self._health_check_loop())
        logger.info("Database failover system initialized")

    async def shutdown(self):
        """Shutdown database failover system."""
        self._running = False

        if self.health_check_task:
            self.health_check_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self.health_check_task

        # Close all engines
        for url, engine in self.engines.items():
            try:
                await engine.dispose()
                logger.info(f"Database engine closed for: {url[:20]}...")
            except Exception as e:
                logger.error(f"Error closing engine for {url}: {e}")

        self.engines.clear()
        logger.info("Database failover system shutdown")

    async def get_engine(self):
        """Get the current healthy database engine."""
        if not self.config.enable_db_failover:
            return self.engines.get(self.primary_url)

        # Try current URL first
        current_breaker = self.circuit_breakers.get(self.current_url)
        if current_breaker and current_breaker.state != ServiceState.CIRCUIT_OPEN:
            engine = self.engines.get(self.current_url)
            if engine:
                return engine

        # Try other available databases
        for url, engine in self.engines.items():
            if url != self.current_url:
                breaker = self.circuit_breakers.get(url)
                if breaker and breaker.state != ServiceState.CIRCUIT_OPEN:
                    logger.warning(f"Failed over to database: {url[:20]}...")
                    self.current_url = url
                    return engine

        # Fallback to primary even if circuit is open
        logger.error("All databases unavailable, using primary with open circuit")
        return self.engines.get(self.primary_url)

    async def _health_check_loop(self):
        """Continuously check database health."""
        while self._running:
            try:
                await self._check_database_health()
            except Exception as e:
                logger.error(f"Database health check error: {e}")

            await asyncio.sleep(self.config.db_health_check_interval)

    async def _check_database_health(self):
        """Check health of all database instances."""
        for url, engine in self.engines.items():
            breaker = self.circuit_breakers.get(url)
            if not breaker:
                continue

            try:
                async with breaker.call(self._test_database_connection, engine):
                    pass
            except Exception as e:
                logger.error(f"Database health check failed for {url}: {e}")

    async def _test_database_connection(self, engine):
        """Test database connection."""
        from sqlalchemy import text

        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))

    def get_status(self) -> dict[str, Any]:
        """Get database failover status."""
        return {
            "enabled": self.config.enable_db_failover,
            "current_url": self.current_url[:20] + "..." if self.current_url else None,
            "available_databases": len(self.engines),
            "circuit_breakers": {
                url[:20] + "...": breaker.get_status()
                for url, breaker in self.circuit_breakers.items()
            },
        }


class RedisFailover:
    """Redis failover with Sentinel support."""

    def __init__(self, config: FailoverConfig):
        self.config = config
        self.master_name = config.redis_master_name
        self.sentinel_hosts = config.redis_sentinel_hosts
        self.sentinel: redis.Sentinel | None = None
        self.master_redis: Optional[redis.Redis] = None
        self.slave_redis: Optional[redis.Redis] = None
        self.circuit_breaker = CircuitBreaker("redis", config)

    async def initialize(self):
        """Initialize Redis failover system."""
        if not self.config.enable_redis_failover or not self.sentinel_hosts:
            logger.info("Redis failover disabled or no sentinels configured")
            return

        try:
            # Initialize Sentinel
            sentinel_list = [
                (host["host"], host["port"]) for host in self.sentinel_hosts
            ]
            self.sentinel = redis.Sentinel(sentinel_list, socket_timeout=0.5)

            # Get master and slave connections
            self.master_redis = self.sentinel.master_for(
                self.master_name,
                socket_timeout=0.5,
                password=settings.REDIS_URL.split("@")[0].split(":")[-1]
                if "@" in settings.REDIS_URL
                else None,
            )

            self.slave_redis = self.sentinel.slave_for(
                self.master_name,
                socket_timeout=0.5,
                password=settings.REDIS_URL.split("@")[0].split(":")[-1]
                if "@" in settings.REDIS_URL
                else None,
            )

            logger.info("Redis failover with Sentinel initialized")

        except Exception as e:
            logger.error(f"Failed to initialize Redis failover: {e}")
            # Fallback to direct connection
            self.master_redis = await redis.from_url(settings.REDIS_URL)

    async def get_redis(self, write_operation: bool = True):
        """Get Redis connection with failover support."""
        if not self.sentinel:
            return self.master_redis

        try:
            if write_operation:
                return await self.circuit_breaker.call(self._get_master_redis)
            else:
                # Try slave first for read operations
                try:
                    return await self.circuit_breaker.call(self._get_slave_redis)
                except Exception:
                    # Fallback to master
                    return await self.circuit_breaker.call(self._get_master_redis)
        except Exception as e:
            logger.error(f"Redis failover failed: {e}")
            return self.master_redis

    async def _get_master_redis(self):
        """Get master Redis connection with health check."""
        if self.master_redis:
            await self.master_redis.ping()
            return self.master_redis
        raise ConnectionError("Master Redis not available")

    async def _get_slave_redis(self):
        """Get slave Redis connection with health check."""
        if self.slave_redis:
            await self.slave_redis.ping()
            return self.slave_redis
        raise ConnectionError("Slave Redis not available")

    async def shutdown(self):
        """Shutdown Redis connections."""
        if self.master_redis:
            await self.master_redis.close()
        if self.slave_redis:
            await self.slave_redis.close()
        logger.info("Redis failover shutdown")

    def get_status(self) -> dict[str, Any]:
        """Get Redis failover status."""
        return {
            "enabled": self.config.enable_redis_failover,
            "sentinel_configured": bool(self.sentinel_hosts),
            "master_name": self.master_name,
            "circuit_breaker": self.circuit_breaker.get_status(),
        }


class ExternalServiceManager:
    """Manager for external service circuit breakers."""

    def __init__(self, config: FailoverConfig):
        self.config = config
        self.circuit_breakers: dict[str, CircuitBreaker] = {}

    def get_circuit_breaker(self, service_name: str) -> CircuitBreaker:
        """Get or create circuit breaker for service."""
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = CircuitBreaker(
                service_name,
                self.config,
            )
        return self.circuit_breakers[service_name]

    async def call_external_service(
        self,
        service_name: str,
        func: Callable,
        *args,
        **kwargs,
    ):
        """Call external service with circuit breaker protection."""
        breaker = self.get_circuit_breaker(service_name)

        for attempt in range(self.config.max_retries):
            try:
                return await breaker.call(func, *args, **kwargs)
            except CircuitBreakerOpenError:
                # Circuit is open, don't retry
                raise
            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    raise
                logger.warning(
                    f"External service {service_name} attempt {attempt + 1} failed: {e}",
                )
                await asyncio.sleep(
                    self.config.retry_delay * (2**attempt)
                )  # Exponential backoff

        raise Exception(
            f"All {self.config.max_retries} attempts failed for {service_name}",
        )

    async def http_request(
        self,
        service_name: str,
        method: str,
        url: str,
        **kwargs,
    ) -> aiohttp.ClientResponse:
        """Make HTTP request with circuit breaker protection."""

        async def make_request():
            timeout = aiohttp.ClientTimeout(total=self.config.external_service_timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.request(method, url, **kwargs) as response:
                    response.raise_for_status()
                    return response

        return await self.call_external_service(service_name, make_request)

    def get_status(self) -> dict[str, Any]:
        """Get status of all circuit breakers."""
        return {
            "services": {
                name: breaker.get_status()
                for name, breaker in self.circuit_breakers.items()
            },
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "recovery_timeout": self.config.recovery_timeout,
                "max_retries": self.config.max_retries,
            },
        }


class GracefulDegradation:
    """Graceful degradation patterns."""

    @staticmethod
    async def with_fallback(
        primary_func: Callable,
        fallback_func: Callable,
        *args,
        **kwargs,
    ):
        """Execute primary function with fallback on failure."""
        try:
            return await primary_func(*args, **kwargs)
        except Exception as e:
            logger.warning(f"Primary function failed, using fallback: {e}")
            return await fallback_func(*args, **kwargs)

    @staticmethod
    async def with_timeout_fallback(
        func: Callable,
        timeout: float,
        fallback_result: Any = None,
        *args,
        **kwargs,
    ):
        """Execute function with timeout and fallback."""
        try:
            return await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
        except TimeoutError:
            logger.warning(f"Function timed out after {timeout}s, using fallback")
            return fallback_result
        except Exception as e:
            logger.warning(f"Function failed: {e}, using fallback")
            return fallback_result

    @staticmethod
    async def cache_with_stale_fallback(
        cache_get: Callable,
        cache_set: Callable,
        data_fetch: Callable,
        cache_key: str,
        ttl: int = 3600,
        stale_ttl: int = 86400,
        *args,
        **kwargs,
    ):
        """Get data from cache with stale fallback if fresh data unavailable."""
        try:
            # Try to get fresh data from cache
            cached_data = await cache_get(cache_key)
            if cached_data:
                return cached_data

            # Fetch fresh data
            fresh_data = await data_fetch(*args, **kwargs)

            # Store in cache
            await cache_set(cache_key, fresh_data, ttl)

            return fresh_data

        except Exception as e:
            logger.warning(f"Failed to fetch fresh data: {e}, trying stale cache")

            try:
                # Try to get stale data
                stale_data = await cache_get(f"{cache_key}:stale")
                if stale_data:
                    return stale_data
            except Exception:
                pass

            # Last resort: return empty/default result
            logger.error(f"All fallback options failed for {cache_key}")
            return None


class FailoverSystem:
    """Main failover system orchestrator."""

    def __init__(self, config: FailoverConfig | None = None):
        self.config = config or FailoverConfig()
        self.database_failover = DatabaseFailover(self.config)
        self.redis_failover = RedisFailover(self.config)
        self.external_service_manager = ExternalServiceManager(self.config)
        self._initialized = False

    async def initialize(self):
        """Initialize all failover systems."""
        if self._initialized:
            return

        logger.info("Initializing failover systems")

        try:
            await self.database_failover.initialize()
            await self.redis_failover.initialize()
            self._initialized = True
            logger.info("Failover systems initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize failover systems: {e}")
            raise

    async def shutdown(self):
        """Shutdown all failover systems."""
        if not self._initialized:
            return

        logger.info("Shutting down failover systems")

        try:
            await self.database_failover.shutdown()
            await self.redis_failover.shutdown()
            self._initialized = False
            logger.info("Failover systems shutdown completed")
        except Exception as e:
            logger.error(f"Error during failover shutdown: {e}")

    async def get_database_engine(self):
        """Get healthy database engine."""
        return await self.database_failover.get_engine()

    async def get_redis(self, write_operation: bool = True):
        """Get Redis connection with failover."""
        return await self.redis_failover.get_redis(write_operation)

    async def call_external_service(
        self,
        service_name: str,
        func: Callable,
        *args,
        **kwargs,
    ):
        """Call external service with circuit breaker protection."""
        return await self.external_service_manager.call_external_service(
            service_name,
            func,
            *args,
            **kwargs,
        )

    async def http_request(self, service_name: str, method: str, url: str, **kwargs):
        """Make HTTP request with failover protection."""
        return await self.external_service_manager.http_request(
            service_name,
            method,
            url,
            **kwargs,
        )

    def get_status(self) -> dict[str, Any]:
        """Get comprehensive failover status."""
        return {
            "initialized": self._initialized,
            "timestamp": datetime.now(UTC).isoformat(),
            "database_failover": self.database_failover.get_status(),
            "redis_failover": self.redis_failover.get_status(),
            "external_services": self.external_service_manager.get_status(),
            "config": {
                "failure_threshold": self.config.failure_threshold,
                "recovery_timeout": self.config.recovery_timeout,
                "external_service_timeout": self.config.external_service_timeout,
            },
        }


class CircuitBreakerOpenError(Exception):
    """Exception raised when circuit breaker is open."""


# Global failover system instance
failover_system = FailoverSystem()


async def initialize_failover():
    """Initialize the failover system."""
    try:
        await failover_system.initialize()
        logger.info("Failover system initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize failover system: {e}")
        raise


async def shutdown_failover():
    """Shutdown the failover system."""
    try:
        await failover_system.shutdown()
        logger.info("Failover system shutdown completed")
    except Exception as e:
        logger.error(f"Error during failover shutdown: {e}")


# Export main components
__all__ = [
    "CircuitBreaker",
    "CircuitBreakerOpenError",
    "DatabaseFailover",
    "ExternalServiceManager",
    "FailoverConfig",
    "FailoverSystem",
    "GracefulDegradation",
    "RedisFailover",
    "ServiceState",
    "failover_system",
    "initialize_failover",
    "shutdown_failover",
]
