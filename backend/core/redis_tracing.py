"""Redis tracing integration with OpenTelemetry.

Provides automatic tracing for Redis operations and cache interactions.
"""

import time
from collections.abc import Callable
from functools import wraps
from typing import Any, Optional

import redis.asyncio as redis
from opentelemetry import trace
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.trace.status import Status, StatusCode

from backend.core.tracing import add_business_context, get_tracer, set_span_attributes


class TracedRedisClient:
    """Redis client wrapper with automatic tracing."""

    def __init__(
        self,
        redis_client: redis.Redis,
        service_name: str = "hodos-cache",
        record_values: bool = False,
        max_value_length: int = 100,
    ):
        self.redis = redis_client
        self.service_name = service_name
        self.record_values = record_values
        self.max_value_length = max_value_length
        self.tracer = get_tracer(f"hodos.redis.{service_name}")

    async def get(
        self, key: str, business_context: Dict[str, str] | None = None
    ) -> Any:
        """Traced Redis GET operation."""
        with self.tracer.start_as_current_span("redis.get") as span:
            try:
                # Set Redis operation attributes
                span.set_attribute("redis.operation", "GET")
                span.set_attribute("redis.key", key)
                span.set_attribute("db.system", "redis")
                span.set_attribute("db.redis.database_index", 0)

                # Add business context
                if business_context:
                    add_business_context(span, **business_context)

                # Execute Redis operation
                start_time = time.time()
                result = await self.redis.get(key)
                duration_ms = (time.time() - start_time) * 1000

                # Record operation details
                span.set_attribute("redis.duration_ms", duration_ms)
                span.set_attribute("redis.hit", result is not None)

                if result is not None:
                    span.set_attribute(
                        "redis.value_size",
                        len(result) if isinstance(result, str | bytes) else 0,
                    )

                    # Record value if enabled and not too large
                    if self.record_values and isinstance(result, str | bytes):
                        value_str = str(result)
                        if len(value_str) <= self.max_value_length:
                            span.set_attribute("redis.value", value_str)

                # Performance warnings
                if duration_ms > 100:  # Slow Redis operation (>100ms)
                    span.set_attribute("redis.slow_operation", True)

                span.set_status(Status(StatusCode.OK))
                return result

            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute("redis.error", str(e))
                raise

    async def set(
        self,
        key: str,
        value: Any,
        ex: int | None = None,
        px: Optional[int] = None,
        nx: bool = False,
        xx: bool = False,
        business_context: Dict[str, str] | None = None,
    ) -> bool:
        """Traced Redis SET operation."""
        with self.tracer.start_as_current_span("redis.set") as span:
            try:
                # Set Redis operation attributes
                span.set_attribute("redis.operation", "SET")
                span.set_attribute("redis.key", key)
                span.set_attribute("db.system", "redis")

                if ex:
                    span.set_attribute("redis.expiration_seconds", ex)
                if px:
                    span.set_attribute("redis.expiration_milliseconds", px)
                if nx:
                    span.set_attribute("redis.set_if_not_exists", True)
                if xx:
                    span.set_attribute("redis.set_if_exists", True)

                # Add business context
                if business_context:
                    add_business_context(span, **business_context)

                # Record value size
                value_size = len(str(value)) if value else 0
                span.set_attribute("redis.value_size", value_size)

                # Record value if enabled and not too large
                if self.record_values and value_size <= self.max_value_length:
                    span.set_attribute("redis.value", str(value))

                # Execute Redis operation
                start_time = time.time()
                result = await self.redis.set(key, value, ex=ex, px=px, nx=nx, xx=xx)
                duration_ms = (time.time() - start_time) * 1000

                # Record operation details
                span.set_attribute("redis.duration_ms", duration_ms)
                span.set_attribute("redis.success", bool(result))

                # Performance warnings
                if duration_ms > 100:
                    span.set_attribute("redis.slow_operation", True)

                span.set_status(Status(StatusCode.OK))
                return result

            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute("redis.error", str(e))
                raise

    async def delete(
        self, *keys: str, business_context: Dict[str, str] | None = None
    ) -> int:
        """Traced Redis DELETE operation."""
        with self.tracer.start_as_current_span("redis.delete") as span:
            try:
                # Set Redis operation attributes
                span.set_attribute("redis.operation", "DELETE")
                span.set_attribute("redis.keys", ", ".join(keys))
                span.set_attribute("redis.key_count", len(keys))
                span.set_attribute("db.system", "redis")

                # Add business context
                if business_context:
                    add_business_context(span, **business_context)

                # Execute Redis operation
                start_time = time.time()
                result = await self.redis.delete(*keys)
                duration_ms = (time.time() - start_time) * 1000

                # Record operation details
                span.set_attribute("redis.duration_ms", duration_ms)
                span.set_attribute("redis.deleted_count", result)

                span.set_status(Status(StatusCode.OK))
                return result

            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute("redis.error", str(e))
                raise

    async def exists(
        self, *keys: str, business_context: Dict[str, str] | None = None
    ) -> int:
        """Traced Redis EXISTS operation."""
        with self.tracer.start_as_current_span("redis.exists") as span:
            try:
                # Set Redis operation attributes
                span.set_attribute("redis.operation", "EXISTS")
                span.set_attribute("redis.keys", ", ".join(keys))
                span.set_attribute("redis.key_count", len(keys))
                span.set_attribute("db.system", "redis")

                # Add business context
                if business_context:
                    add_business_context(span, **business_context)

                # Execute Redis operation
                start_time = time.time()
                result = await self.redis.exists(*keys)
                duration_ms = (time.time() - start_time) * 1000

                # Record operation details
                span.set_attribute("redis.duration_ms", duration_ms)
                span.set_attribute("redis.existing_count", result)

                span.set_status(Status(StatusCode.OK))
                return result

            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute("redis.error", str(e))
                raise

    async def ttl(
        self, key: str, business_context: Dict[str, str] | None = None
    ) -> int:
        """Traced Redis TTL operation."""
        with self.tracer.start_as_current_span("redis.ttl") as span:
            try:
                # Set Redis operation attributes
                span.set_attribute("redis.operation", "TTL")
                span.set_attribute("redis.key", key)
                span.set_attribute("db.system", "redis")

                # Add business context
                if business_context:
                    add_business_context(span, **business_context)

                # Execute Redis operation
                start_time = time.time()
                result = await self.redis.ttl(key)
                duration_ms = (time.time() - start_time) * 1000

                # Record operation details
                span.set_attribute("redis.duration_ms", duration_ms)
                span.set_attribute("redis.ttl_seconds", result)

                if result == -1:
                    span.set_attribute("redis.no_expiration", True)
                elif result == -2:
                    span.set_attribute("redis.key_not_exists", True)

                span.set_status(Status(StatusCode.OK))
                return result

            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.set_attribute("redis.error", str(e))
                raise

    def __getattr__(self, name):
        """Delegate other operations to the wrapped Redis client."""
        return getattr(self.redis, name)


def trace_redis_operation(
    operation: str,
    record_key: bool = True,
    record_value: bool = False,
    max_value_length: int = 100,
):
    """Decorator to trace Redis operations.

    Args:
        operation: Redis operation name (e.g., "GET", "SET", "DELETE")
        record_key: Whether to record the Redis key
        record_value: Whether to record the Redis value
        max_value_length: Maximum value length to record

    """

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = get_tracer("hodos.redis.operations")

            with tracer.start_as_current_span(f"redis.{operation.lower()}") as span:
                try:
                    # Set basic Redis attributes
                    span.set_attribute("redis.operation", operation.upper())
                    span.set_attribute("db.system", "redis")

                    # Extract key from arguments
                    if record_key and len(args) > 1:  # Skip self
                        key = args[1] if isinstance(args[1], str) else str(args[1])
                        span.set_attribute("redis.key", key)

                    # Extract value from arguments for SET operations
                    if record_value and operation.upper() == "SET" and len(args) > 2:
                        value = str(args[2])
                        if len(value) <= max_value_length:
                            span.set_attribute("redis.value", value)
                        span.set_attribute("redis.value_size", len(value))

                    # Extract business context from kwargs
                    business_context = kwargs.pop("business_context", None)
                    if business_context:
                        add_business_context(span, **business_context)

                    # Execute Redis operation
                    start_time = time.time()
                    result = await func(*args, **kwargs)
                    duration_ms = (time.time() - start_time) * 1000

                    # Record timing and result
                    span.set_attribute("redis.duration_ms", duration_ms)

                    # Operation-specific result handling
                    if operation.upper() == "GET":
                        span.set_attribute("redis.hit", result is not None)
                    elif operation.upper() in ("SET", "DELETE"):
                        span.set_attribute("redis.success", bool(result))

                    # Performance warnings
                    if duration_ms > 100:
                        span.set_attribute("redis.slow_operation", True)

                    span.set_status(Status(StatusCode.OK))
                    return result

                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.set_attribute("redis.error", str(e))
                    raise

        return wrapper

    return decorator


class TracedCacheService:
    """Enhanced cache service with tracing integration."""

    def __init__(self, cache_service, tracer_name: str = "hodos.cache"):
        self.cache_service = cache_service
        self.tracer = get_tracer(tracer_name)

    @trace_redis_operation("GET", record_key=True)
    async def get(
        self,
        key: str,
        default: Any = None,
        config=None,
        business_context: Dict[str, str] | None = None,
    ):
        """Traced cache get operation."""
        return await self.cache_service.get(key, default, config)

    @trace_redis_operation("SET", record_key=True, record_value=True)
    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
        nx: bool = False,
        xx: bool = False,
        config=None,
        business_context: Dict[str, str] | None = None,
    ):
        """Traced cache set operation."""
        return await self.cache_service.set(key, value, ttl, nx, xx, config)

    @trace_redis_operation("DELETE", record_key=True)
    async def delete(self, key: str, business_context: Dict[str, str] | None = None):
        """Traced cache delete operation."""
        return await self.cache_service.delete(key)

    @trace_redis_operation("EXISTS", record_key=True)
    async def exists(self, key: str, business_context: Dict[str, str] | None = None):
        """Traced cache exists operation."""
        return await self.cache_service.exists(key)

    def __getattr__(self, name):
        """Delegate other operations to the wrapped cache service."""
        return getattr(self.cache_service, name)


def setup_redis_tracing():
    """Set up automatic Redis tracing instrumentation."""
    try:
        # Instrument Redis automatically
        RedisInstrumentor().instrument(
            tracer_provider=trace.get_tracer_provider(),
        )

        return True

    except Exception as e:
        import logging

        logger = logging.getLogger(__name__)
        logger.error(f"Failed to set up Redis tracing: {e}")
        return False


def get_redis_health_metrics(redis_client: redis.Redis) -> dict[str, Any]:
    """Get Redis health metrics for monitoring."""
    try:
        info = redis_client.info()

        return {
            "connected_clients": info.get("connected_clients", 0),
            "used_memory": info.get("used_memory", 0),
            "used_memory_human": info.get("used_memory_human", "0B"),
            "total_commands_processed": info.get("total_commands_processed", 0),
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "hit_rate": (
                info.get("keyspace_hits", 0)
                / max(info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0), 1)
                * 100
            ),
            "uptime_seconds": info.get("uptime_in_seconds", 0),
        }

    except Exception:
        return {"status": "error", "message": "Unable to retrieve Redis metrics"}
