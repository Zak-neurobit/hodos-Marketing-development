"""Monitoring and Observability Setup
Includes Sentry integration, structured logging, and metrics collection.
"""

import os
import sys
import time
from collections.abc import Callable
from contextlib import contextmanager
from datetime import UTC, datetime
from functools import wraps
from typing import Any

from loguru import logger

# Optional monitoring imports
try:
    import sentry_sdk
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration
    from sentry_sdk.integrations.redis import RedisIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
    SENTRY_AVAILABLE = True
except ImportError:
    SENTRY_AVAILABLE = False
    logger.warning("Sentry SDK not installed - error tracking will be limited")

try:
    from prometheus_client import Counter, Gauge, Histogram, generate_latest
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logger.warning("Prometheus client not installed - metrics will be limited")
    # Create dummy classes
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def inc(self, *args, **kwargs): pass
        def labels(self, *args, **kwargs): return self
    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def set(self, *args, **kwargs): pass
        def labels(self, *args, **kwargs): return self
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def observe(self, *args, **kwargs): pass
        def labels(self, *args, **kwargs): return self
    def generate_latest(): return b""

from core.config import settings

# Metrics
api_requests_total = Counter(
    "api_requests_total",
    "Total API requests",
    ["method", "endpoint", "status"],
)

api_request_duration = Histogram(
    "api_request_duration_seconds",
    "API request duration",
    ["method", "endpoint"],
)

active_campaigns = Gauge(
    "active_campaigns_total",
    "Total active campaigns",
    ["platform"],
)

ai_generation_duration = Histogram(
    "ai_generation_duration_seconds",
    "AI content generation duration",
    ["content_type"],
)

websocket_connections = Gauge(
    "websocket_connections_active",
    "Active WebSocket connections",
)

celery_task_duration = Histogram(
    "celery_task_duration_seconds",
    "Celery task execution duration",
    ["task_name"],
)

email_sent_total = Counter(
    "emails_sent_total",
    "Total emails sent",
    ["provider", "type", "status"],
)


def init_monitoring():
    """Initialize monitoring and logging systems."""
    # Configure structured logging
    configure_logging()

    # Initialize Sentry if DSN is provided
    if settings.SENTRY_DSN:
        init_sentry()

    logger.info("Monitoring initialized", extra={
        "sentry_enabled": bool(settings.SENTRY_DSN),
        "environment": os.getenv("ENVIRONMENT", "development"),
    })


def configure_logging():
    """Configure structured logging with Loguru."""
    # Remove default handler
    logger.remove()

    # Console logging with structured format
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level> | {extra}",
        level="INFO",
        serialize=False,
    )

    # File logging with JSON format for parsing
    logger.add(
        "logs/hodos_{time:YYYY-MM-DD}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message} | {extra}",
        level="DEBUG",
        rotation="00:00",
        retention="30 days",
        compression="zip",
        serialize=True,
    )

    # Error log file
    logger.add(
        "logs/errors_{time:YYYY-MM-DD}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message} | {extra}",
        level="ERROR",
        rotation="00:00",
        retention="90 days",
        compression="zip",
        serialize=True,
    )

    # Sentry logging integration
    if settings.SENTRY_DSN:
        logger.add(
            lambda msg: logger.error(msg) if not SENTRY_AVAILABLE else sentry_sdk.capture_message(msg, level="error"),
            level="ERROR",
        )


def init_sentry():
    """Initialize Sentry error tracking."""
    if not SENTRY_AVAILABLE:
        logger.warning("Sentry not available - skipping initialization")
        return
    
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=os.getenv("ENVIRONMENT", "development"),
        traces_sample_rate=0.1,  # 10% of transactions
        profiles_sample_rate=0.1,  # 10% profiling
        integrations=[
            FastApiIntegration(transaction_style="endpoint"),
            SqlalchemyIntegration(),
            CeleryIntegration(monitor_beat_tasks=True),
            RedisIntegration(),
            LoggingIntegration(
                level=None,  # Capture all levels
                event_level=None,  # Don't send logs as events
            ),
        ],
        before_send=before_send_filter,
        attach_stacktrace=True,
        send_default_pii=False,  # Don't send PII
        release=f"hodos-marketing@{settings.VERSION}",
    )

    # Set user context if available
    if SENTRY_AVAILABLE:
        sentry_sdk.set_context("app", {
        "name": "HODOS Marketing",
        "version": settings.VERSION,
        "environment": os.getenv("ENVIRONMENT", "development"),
    })


def before_send_filter(event: dict[str, Any], hint: dict[str, Any]) -> dict[str, Any] | None:
    """Filter sensitive data before sending to Sentry."""
    # Don't send events in development unless explicitly enabled
    if os.getenv("ENVIRONMENT") == "development" and not os.getenv("SENTRY_DEV_ENABLED"):
        return None

    # Remove sensitive data
    if "request" in event:
        headers = event["request"].get("headers", {})
        # Remove auth headers
        headers.pop("authorization", None)
        headers.pop("x-api-key", None)

        # Remove sensitive query params
        if "query_string" in event["request"]:
            event["request"]["query_string"] = sanitize_query_string(
                event["request"]["query_string"],
            )

    # Remove sensitive extra data
    if "extra" in event:
        sensitive_keys = ["password", "token", "secret", "api_key", "credit_card"]
        for key in list(event["extra"].keys()):
            if any(sensitive in key.lower() for sensitive in sensitive_keys):
                event["extra"][key] = "[REDACTED]"

    return event


def sanitize_query_string(query_string: str) -> str:
    """Remove sensitive parameters from query string."""
    sensitive_params = ["token", "api_key", "secret", "password"]

    params = query_string.split("&")
    sanitized = []

    for param in params:
        key = param.split("=")[0]
        if any(sensitive in key.lower() for sensitive in sensitive_params):
            sanitized.append(f"{key}=[REDACTED]")
        else:
            sanitized.append(param)

    return "&".join(sanitized)


# Decorators for monitoring

def monitor_endpoint(method: str, endpoint: str):
    """Decorator to monitor API endpoint performance."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"

            try:
                result = await func(*args, **kwargs)
                return result
            except Exception:
                status = "error"
                raise
            finally:
                duration = time.time() - start_time

                # Update metrics
                api_requests_total.labels(
                    method=method,
                    endpoint=endpoint,
                    status=status,
                ).inc()

                api_request_duration.labels(
                    method=method,
                    endpoint=endpoint,
                ).observe(duration)

                # Log request
                logger.info(
                    f"API Request: {method} {endpoint}",
                    extra={
                        "method": method,
                        "endpoint": endpoint,
                        "duration": duration,
                        "status": status,
                    },
                )

        return wrapper
    return decorator


def monitor_task(task_name: str):
    """Decorator to monitor Celery task performance."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()

            try:
                if SENTRY_AVAILABLE:
                    with sentry_sdk.start_transaction(op="celery.task", name=task_name):
                        result = await func(*args, **kwargs)
                else:
                    result = await func(*args, **kwargs)

                # Log success
                logger.info(
                    f"Task completed: {task_name}",
                    extra={
                        "task": task_name,
                        "duration": time.time() - start_time,
                        "status": "success",
                    },
                )

                return result

            except Exception as e:
                # Log error
                logger.error(
                    f"Task failed: {task_name}",
                    extra={
                        "task": task_name,
                        "duration": time.time() - start_time,
                        "status": "error",
                        "error": str(e),
                    },
                )

                # Send to Sentry
                if SENTRY_AVAILABLE:
                    sentry_sdk.capture_exception(e)
                raise
            
            finally:
                    # Update metrics
                    celery_task_duration.labels(
                        task_name=task_name,
                    ).observe(time.time() - start_time)

        return wrapper
    return decorator


@contextmanager
def monitor_operation(operation: str, **extra):
    """Context manager for monitoring operations."""
    start_time = time.time()

    # Start Sentry transaction
    if SENTRY_AVAILABLE:
        with sentry_sdk.start_transaction(op=operation, name=operation):
            try:
                logger.info(f"Starting operation: {operation}", extra=extra)
                yield

                # Log success
                logger.info(
                    f"Operation completed: {operation}",
                    extra={
                        **extra,
                        "duration": time.time() - start_time,
                        "status": "success",
                    },
                )
            except Exception as e:
                # Log error
                logger.error(
                    f"Operation failed: {operation}",
                    extra={
                        **extra,
                        "duration": time.time() - start_time,
                        "status": "error",
                        "error": str(e),
                    },
                )
                # Send to Sentry
                sentry_sdk.capture_exception(e)
                raise
    else:
        try:
            logger.info(f"Starting operation: {operation}", extra=extra)
            yield

            # Log success
            logger.info(
                f"Operation completed: {operation}",
                extra={
                    **extra,
                    "duration": time.time() - start_time,
                    "status": "success",
                },
            )
        except Exception as e:
            # Log error
            logger.error(
                f"Operation failed: {operation}",
                extra={
                    **extra,
                    "duration": time.time() - start_time,
                    "status": "error",
                    "error": str(e),
                },
            )

            # Send to Sentry
            if SENTRY_AVAILABLE:
                sentry_sdk.capture_exception(e)
            raise


# Utility functions

def log_campaign_event(
    event_type: str,
    campaign_id: str,
    workspace_id: str,
    **extra,
):
    """Log campaign-related events."""
    logger.info(
        f"Campaign event: {event_type}",
        extra={
            "event_type": event_type,
            "campaign_id": campaign_id,
            "workspace_id": workspace_id,
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )

    # Send to Sentry as breadcrumb
    if SENTRY_AVAILABLE:
        sentry_sdk.add_breadcrumb(
            category="campaign",
            message=event_type,
            level="info",
            data={
                "campaign_id": campaign_id,
                "workspace_id": workspace_id,
                **extra,
            },
        )


def capture_exception(exc: Exception) -> None:
    """Capture an exception for error tracking."""
    logger.error(f"Exception captured: {exc}")
    if SENTRY_AVAILABLE:
        sentry_sdk.capture_exception(exc)


def increment_counter(name: str, value: int = 1, **labels) -> None:
    """Increment a metric counter."""
    logger.debug(f"Incrementing counter {name} by {value} with labels {labels}")
    # This would increment actual metrics if Prometheus is set up
    if PROMETHEUS_AVAILABLE:
        # You would use the actual counter here
        pass


def log_ai_generation(
    content_type: str,
    duration: float,
    tokens_used: int,
    cost: float,
    **extra,
):
    """Log AI content generation events."""
    logger.info(
        f"AI generation completed: {content_type}",
        extra={
            "content_type": content_type,
            "duration": duration,
            "tokens_used": tokens_used,
            "cost": cost,
            **extra,
        },
    )

    # Update metrics
    ai_generation_duration.labels(
        content_type=content_type,
    ).observe(duration)


def log_security_event(
    event_type: str,
    user_id: str | None = None,
    ip_address: str | None = None,
    **extra,
):
    """Log security-related events."""
    logger.warning(
        f"Security event: {event_type}",
        extra={
            "event_type": event_type,
            "user_id": user_id,
            "ip_address": ip_address,
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )

    # Send to Sentry
    if SENTRY_AVAILABLE:
        sentry_sdk.capture_message(
            f"Security event: {event_type}",
            level="warning",
            extras={
                "user_id": user_id,
                "ip_address": ip_address,
                **extra,
            },
        )


def get_system_metrics() -> dict[str, Any]:
    """Get current system metrics."""
    import psutil

    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
        "active_connections": websocket_connections._value.get(),
        "timestamp": datetime.now(UTC).isoformat(),
    }


# Export Prometheus metrics endpoint
async def metrics_endpoint():
    """Endpoint to expose Prometheus metrics."""
    return generate_latest()


# Health check with detailed status
async def detailed_health_check() -> dict[str, Any]:
    """Detailed health check with component status."""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now(UTC).isoformat(),
        "version": settings.VERSION,
        "components": {},
    }

    # Check database
    try:
        from core.database import engine
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        health_status["components"]["database"] = "healthy"
    except Exception as e:
        health_status["components"]["database"] = "unhealthy"
        health_status["status"] = "degraded"
        logger.error(f"Database health check failed: {e}")

    # Check Redis
    try:
        import redis.asyncio as redis
        r = await redis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.close()
        health_status["components"]["redis"] = "healthy"
    except Exception as e:
        health_status["components"]["redis"] = "unhealthy"
        health_status["status"] = "degraded"
        logger.error(f"Redis health check failed: {e}")

    # Check Celery
    try:
        from core.celery_app import celery_app
        stats = celery_app.control.inspect().stats()
        if stats:
            health_status["components"]["celery"] = "healthy"
        else:
            health_status["components"]["celery"] = "unhealthy"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["components"]["celery"] = "unknown"
        logger.error(f"Celery health check failed: {e}")

    # Add system metrics
    health_status["metrics"] = get_system_metrics()

    return health_status


# Export
__all__ = [
    "detailed_health_check",
    "get_system_metrics",
    "init_monitoring",
    "log_ai_generation",
    "log_campaign_event",
    "log_security_event",
    "logger",
    "metrics_endpoint",
    "monitor_endpoint",
    "monitor_operation",
    "monitor_task",
]
