"""Monitoring and Observability Setup.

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
from sqlalchemy import text

# Optional monitoring imports
try:
    import sentry_sdk
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration
    from sentry_sdk.integrations.redis import RedisIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
    from sentry_sdk.integrations.httpx import HttpxIntegration
    from sentry_sdk.integrations.aiohttp import AioHttpIntegration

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

    # Create dummy classes for when Prometheus is not available
    class Counter:
        """Dummy Counter class."""
        def __init__(self, *args, **kwargs):
            # No-op implementation when Prometheus unavailable
            pass

        def inc(self, *args, **kwargs):
            # No-op implementation when Prometheus unavailable
            pass

        def labels(self, *args, **kwargs):
            # Return self for method chaining
            return self

    class Gauge:
        """Dummy Gauge class."""
        def __init__(self, *args, **kwargs):
            # No-op implementation when Prometheus unavailable
            pass

        def set(self, *args, **kwargs):
            # No-op implementation when Prometheus unavailable
            pass

        def labels(self, *args, **kwargs):
            # Return self for method chaining
            return self

    class Histogram:
        """Dummy Histogram class."""
        def __init__(self, *args, **kwargs):
            # No-op implementation when Prometheus unavailable
            pass

        def observe(self, *args, **kwargs):
            # No-op implementation when Prometheus unavailable
            pass

        def labels(self, *args, **kwargs):
            # Return self for method chaining
            return self

    def generate_latest():
        """Return empty metrics when Prometheus unavailable."""
        return b""


from core.config_secure import settings

# Core API Metrics
api_requests_total = Counter(
    "api_requests_total",
    "Total API requests",
    ["method", "endpoint", "status"],
)

api_request_duration = Histogram(
    "api_request_duration_seconds",
    "API request duration",
    ["method", "endpoint"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, float("inf")),
)

api_errors_total = Counter(
    "api_errors_total",
    "Total API errors",
    ["endpoint", "error_type", "status_code"],
)

# System Metrics
active_users = Gauge(
    "active_users_total",
    "Total active users",
)

websocket_connections = Gauge(
    "websocket_connections_active",
    "Active WebSocket connections",
)

# Campaign & Marketing Metrics
active_campaigns = Gauge(
    "active_campaigns_total",
    "Total active campaigns",
    ["platform", "workspace_id"],
)

campaign_spend = Gauge(
    "campaign_spend_total",
    "Total campaign spend",
    ["platform", "workspace_id", "currency"],
)

campaign_conversions = Counter(
    "campaign_conversions_total",
    "Total campaign conversions",
    ["platform", "workspace_id", "conversion_type"],
)

campaign_roi = Gauge(
    "campaign_roi_current",
    "Current campaign ROI",
    ["platform", "workspace_id"],
)

# AI & Content Generation Metrics
ai_generation_duration = Histogram(
    "ai_generation_duration_seconds",
    "AI content generation duration",
    ["content_type", "model"],
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, float("inf")),
)

ai_generation_tokens = Histogram(
    "ai_generation_tokens_total",
    "Tokens used in AI generation",
    ["content_type", "model"],
    buckets=(100, 500, 1000, 2000, 5000, 10000, 20000, float("inf")),
)

ai_generation_cost = Histogram(
    "ai_generation_cost_usd",
    "Cost of AI generation in USD",
    ["content_type", "model"],
    buckets=(0.001, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0, float("inf")),
)

# Business Metrics
revenue_total = Counter(
    "revenue_total_usd",
    "Total revenue in USD",
    ["workspace_id", "source"],
)

subscription_active = Gauge(
    "subscriptions_active_total",
    "Total active subscriptions",
    ["plan_type"],
)

user_signups_total = Counter(
    "user_signups_total",
    "Total user signups",
    ["source", "plan_type"],
)

# Infrastructure Metrics
celery_task_duration = Histogram(
    "celery_task_duration_seconds",
    "Celery task execution duration",
    ["task_name", "status"],
    buckets=(0.1, 1.0, 5.0, 10.0, 30.0, 60.0, 300.0, float("inf")),
)

email_sent_total = Counter(
    "emails_sent_total",
    "Total emails sent",
    ["provider", "type", "status"],
)

database_query_duration = Histogram(
    "database_query_duration_seconds",
    "Database query duration",
    ["query_type"],
    buckets=(0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0, float("inf")),
)

# Legal Industry Specific Metrics
legal_compliance_violations = Counter(
    "legal_compliance_violations_total",
    "Legal compliance violations detected",
    ["violation_type", "severity", "jurisdiction"]
)

attorney_client_privilege_breaches = Counter(
    "attorney_client_privilege_breaches_total",
    "Attorney-client privilege potential breaches",
    ["breach_type", "data_type", "user_role"]
)

state_bar_compliance_checks = Counter(
    "state_bar_compliance_checks_total",
    "State bar compliance checks performed",
    ["state", "check_type", "result"]
)

audit_trail_integrity = Gauge(
    "audit_trail_integrity_score",
    "Audit trail integrity score (0-100)",
    ["trail_type"]
)

legal_document_access = Counter(
    "legal_document_access_total",
    "Legal document access events",
    ["document_type", "access_type", "user_role", "case_id"]
)

client_data_processing = Counter(
    "client_data_processing_total",
    "Client data processing events",
    ["processing_type", "data_classification", "purpose"]
)

# Alert Thresholds (configurable)
ALERT_THRESHOLDS = {
    "api_response_time_p95": 2.0,  # seconds
    "error_rate_threshold": 0.05,  # 5%
    "cpu_usage_threshold": 80.0,  # percent
    "memory_usage_threshold": 85.0,  # percent
    "disk_usage_threshold": 90.0,  # percent
    "campaign_budget_alert": 0.8,  # 80% of budget spent
    "roi_threshold_low": 1.5,  # ROI below 1.5x
    "active_users_drop": 0.2,  # 20% drop in active users
    # Legal Industry Specific Thresholds
    "privilege_breach_threshold": 1,  # Any breach triggers immediate alert
    "compliance_violation_threshold": 1,  # Any violation triggers alert
    "audit_integrity_threshold": 95.0,  # Below 95% integrity triggers alert
    "unauthorized_access_threshold": 3,  # 3+ failed access attempts
    "data_retention_violation_threshold": 1,  # Any retention violation
}


def init_monitoring():
    """Initialize monitoring and logging systems."""
    # Configure structured logging
    configure_logging()

    # Initialize Sentry if DSN is provided
    if settings.SENTRY_DSN:
        init_sentry()

    logger.info(
        "Monitoring initialized",
        extra={
            "sentry_enabled": bool(settings.SENTRY_DSN),
            "environment": os.getenv("ENVIRONMENT", "development"),
        },
    )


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
            lambda msg: logger.error(msg)
            if not SENTRY_AVAILABLE
            else sentry_sdk.capture_message(msg, level="error"),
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
        sentry_sdk.set_context(
            "app",
            {
                "name": "HODOS Marketing",
                "version": settings.VERSION,
                "environment": os.getenv("ENVIRONMENT", "development"),
            },
        )


def before_send_filter(
    event: dict[str, Any],
    hint: dict[str, Any],
) -> dict[str, Any] | None:
    """Filter sensitive data before sending to Sentry."""
    # Don't send events in development unless explicitly enabled
    if os.getenv("ENVIRONMENT") == "development" and not os.getenv(
        "SENTRY_DEV_ENABLED",
    ):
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
    model: str = "unknown",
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
            "model": model,
            **extra,
        },
    )

    # Update metrics
    ai_generation_duration.labels(
        content_type=content_type,
        model=model,
    ).observe(duration)
    
    ai_generation_tokens.labels(
        content_type=content_type,
        model=model,
    ).observe(tokens_used)
    
    ai_generation_cost.labels(
        content_type=content_type,
        model=model,
    ).observe(cost)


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
    
    try:
        # Get WebSocket connections safely
        ws_connections = 0
        if hasattr(websocket_connections, '_value'):
            ws_connections = websocket_connections._value.get()
    except Exception:
        ws_connections = 0

    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
        "active_connections": ws_connections,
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
            await conn.execute(text("SELECT 1"))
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


# Business Metrics Functions

def track_campaign_metrics(
    campaign_id: str,
    workspace_id: str,
    platform: str,
    spend: float = 0,
    revenue: float = 0,
    conversions: int = 0,
    conversion_type: str = "purchase",
    currency: str = "USD",
):
    """Track campaign performance metrics."""
    logger.info(
        f"Campaign metrics updated: {campaign_id}",
        extra={
            "campaign_id": campaign_id,
            "workspace_id": workspace_id,
            "platform": platform,
            "spend": spend,
            "revenue": revenue,
            "conversions": conversions,
            "roi": revenue / spend if spend > 0 else 0,
        },
    )
    
    # Update Prometheus metrics
    if spend > 0:
        campaign_spend.labels(
            platform=platform,
            workspace_id=workspace_id,
            currency=currency,
        ).set(spend)
    
    if conversions > 0:
        campaign_conversions.labels(
            platform=platform,
            workspace_id=workspace_id,
            conversion_type=conversion_type,
        ).inc(conversions)
    
    # Calculate and track ROI
    if spend > 0 and revenue > 0:
        roi = revenue / spend
        campaign_roi.labels(
            platform=platform,
            workspace_id=workspace_id,
        ).set(roi)
        
        # Check for low ROI alert
        if roi < ALERT_THRESHOLDS["roi_threshold_low"]:
            log_alert(
                alert_type="low_roi",
                message=f"Campaign {campaign_id} ROI is {roi:.2f}x (below {ALERT_THRESHOLDS['roi_threshold_low']:.2f}x threshold)",
                severity="warning",
                metadata={
                    "campaign_id": campaign_id,
                    "workspace_id": workspace_id,
                    "platform": platform,
                    "roi": roi,
                },
            )


def track_user_activity(user_id: str, activity: str, workspace_id: str = None, **extra):
    """Track user activity metrics."""
    logger.info(
        f"User activity: {activity}",
        extra={
            "user_id": user_id,
            "activity": activity,
            "workspace_id": workspace_id,
            **extra,
        },
    )


def track_revenue(amount: float, workspace_id: str, source: str = "subscription"):
    """Track revenue metrics."""
    logger.info(
        f"Revenue tracked: ${amount}",
        extra={
            "amount": amount,
            "workspace_id": workspace_id,
            "source": source,
        },
    )
    
    revenue_total.labels(
        workspace_id=workspace_id,
        source=source,
    ).inc(amount)


def track_user_signup(user_id: str, source: str = "direct", plan_type: str = "free"):
    """Track user signup metrics."""
    logger.info(
        f"New user signup: {user_id}",
        extra={
            "user_id": user_id,
            "source": source,
            "plan_type": plan_type,
        },
    )
    
    user_signups_total.labels(
        source=source,
        plan_type=plan_type,
    ).inc()


# Alert System Functions

def log_alert(
    alert_type: str,
    message: str,
    severity: str = "info",
    metadata: dict = None,
    **extra,
):
    """Log system alerts."""
    alert_data = {
        "alert_type": alert_type,
        "severity": severity,
        "message": message,
        "metadata": metadata or {},
        "timestamp": datetime.now(UTC).isoformat(),
        **extra,
    }
    
    # Log based on severity
    if severity == "critical":
        logger.critical(f"CRITICAL ALERT: {message}", extra=alert_data)
    elif severity == "warning":
        logger.warning(f"WARNING ALERT: {message}", extra=alert_data)
    else:
        logger.info(f"INFO ALERT: {message}", extra=alert_data)
    
    # Send to Sentry for critical alerts
    if severity == "critical" and SENTRY_AVAILABLE:
        sentry_sdk.capture_message(
            f"Critical Alert: {message}",
            level="error",
            extras=alert_data,
        )


def check_system_health_alerts():
    """Check system metrics against thresholds and generate alerts."""
    try:
        metrics = get_system_metrics()
        
        # Check CPU usage
        if metrics["cpu_percent"] > ALERT_THRESHOLDS["cpu_usage_threshold"]:
            log_alert(
                alert_type="high_cpu_usage",
                message=f"CPU usage is {metrics['cpu_percent']:.1f}% (threshold: {ALERT_THRESHOLDS['cpu_usage_threshold']:.1f}%)",
                severity="warning",
                metadata={"cpu_percent": metrics["cpu_percent"]},
            )
        
        # Check memory usage
        if metrics["memory_percent"] > ALERT_THRESHOLDS["memory_usage_threshold"]:
            log_alert(
                alert_type="high_memory_usage",
                message=f"Memory usage is {metrics['memory_percent']:.1f}% (threshold: {ALERT_THRESHOLDS['memory_usage_threshold']:.1f}%)",
                severity="warning",
                metadata={"memory_percent": metrics["memory_percent"]},
            )
        
        # Check disk usage
        if metrics["disk_percent"] > ALERT_THRESHOLDS["disk_usage_threshold"]:
            log_alert(
                alert_type="high_disk_usage",
                message=f"Disk usage is {metrics['disk_percent']:.1f}% (threshold: {ALERT_THRESHOLDS['disk_usage_threshold']:.1f}%)",
                severity="critical",
                metadata={"disk_percent": metrics["disk_percent"]},
            )
    
    except Exception as e:
        logger.error(f"Failed to check system health alerts: {e}")


def track_api_performance(method: str, endpoint: str, duration: float, status_code: int, error_type: str = None):
    """Track API performance and generate alerts if needed."""
    # Update metrics
    status = "success" if 200 <= status_code < 400 else "error"
    
    api_requests_total.labels(
        method=method,
        endpoint=endpoint,
        status=status,
    ).inc()
    
    api_request_duration.labels(
        method=method,
        endpoint=endpoint,
    ).observe(duration)
    
    # Track errors separately
    if status == "error":
        api_errors_total.labels(
            endpoint=endpoint,
            error_type=error_type or "unknown",
            status_code=str(status_code),
        ).inc()
    
    # Check for slow responses
    if duration > ALERT_THRESHOLDS["api_response_time_p95"]:
        log_alert(
            alert_type="slow_api_response",
            message=f"Slow API response: {method} {endpoint} took {duration:.3f}s (threshold: {ALERT_THRESHOLDS['api_response_time_p95']}s)",
            severity="warning",
            metadata={
                "method": method,
                "endpoint": endpoint,
                "duration": duration,
                "status_code": status_code,
            },
        )


# Enhanced context manager for database monitoring
@contextmanager
def monitor_database_query(query_type: str = "unknown"):
    """Monitor database query performance."""
    start_time = time.time()
    
    try:
        yield
        duration = time.time() - start_time
        
        # Update metrics
        database_query_duration.labels(
            query_type=query_type,
        ).observe(duration)
        
        # Log slow queries
        if duration > 1.0:  # 1 second threshold
            logger.warning(
                f"Slow database query: {query_type}",
                extra={
                    "query_type": query_type,
                    "duration": duration,
                },
            )
    
    except Exception as e:
        duration = time.time() - start_time
        
        # Update error metrics
        database_query_duration.labels(
            query_type=f"{query_type}_error",
        ).observe(duration)
        
        logger.error(
            f"Database query failed: {query_type}",
            extra={
                "query_type": query_type,
                "duration": duration,
                "error": str(e),
            },
        )
        
        raise


# Legal Industry Specific Monitoring Functions

def track_legal_compliance_event(
    event_type: str,
    violation_type: str = None,
    severity: str = "medium",
    jurisdiction: str = "federal",
    user_id: str = None,
    case_id: str = None,
    **extra,
):
    """Track legal compliance events and violations."""
    logger.info(
        f"Legal compliance event: {event_type}",
        extra={
            "event_type": event_type,
            "violation_type": violation_type,
            "severity": severity,
            "jurisdiction": jurisdiction,
            "user_id": user_id,
            "case_id": case_id,
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )
    
    # Track compliance violations
    if violation_type:
        legal_compliance_violations.labels(
            violation_type=violation_type,
            severity=severity,
            jurisdiction=jurisdiction,
        ).inc()
        
        # Immediate alert for any compliance violation
        log_alert(
            alert_type="legal_compliance_violation",
            message=f"Legal compliance violation detected: {violation_type} (Severity: {severity}, Jurisdiction: {jurisdiction})",
            severity="critical" if severity == "high" else "warning",
            metadata={
                "event_type": event_type,
                "violation_type": violation_type,
                "severity": severity,
                "jurisdiction": jurisdiction,
                "user_id": user_id,
                "case_id": case_id,
            },
        )
        
        # Send to Sentry for compliance violations
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_message(
                f"Legal Compliance Violation: {violation_type}",
                level="error" if severity == "high" else "warning",
                extras={
                    "violation_type": violation_type,
                    "severity": severity,
                    "jurisdiction": jurisdiction,
                    "compliance_framework": "legal_industry",
                },
            )


def track_attorney_client_privilege_access(
    access_type: str,
    data_type: str,
    user_role: str,
    user_id: str = None,
    case_id: str = None,
    authorized: bool = True,
    **extra,
):
    """Track attorney-client privileged data access."""
    logger.info(
        f"Attorney-client privilege access: {access_type}",
        extra={
            "access_type": access_type,
            "data_type": data_type,
            "user_role": user_role,
            "user_id": user_id,
            "case_id": case_id,
            "authorized": authorized,
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )
    
    # Track potential privilege breaches
    if not authorized:
        attorney_client_privilege_breaches.labels(
            breach_type=access_type,
            data_type=data_type,
            user_role=user_role,
        ).inc()
        
        # Critical alert for privilege breach
        log_alert(
            alert_type="attorney_client_privilege_breach",
            message=f"CRITICAL: Attorney-client privilege breach detected - {access_type} of {data_type} by {user_role}",
            severity="critical",
            metadata={
                "access_type": access_type,
                "data_type": data_type,
                "user_role": user_role,
                "user_id": user_id,
                "case_id": case_id,
                "authorized": authorized,
            },
        )
        
        # Immediate Sentry notification for privilege breach
        if SENTRY_AVAILABLE:
            sentry_sdk.capture_message(
                f"ATTORNEY-CLIENT PRIVILEGE BREACH: {access_type} of {data_type}",
                level="fatal",
                extras={
                    "breach_type": access_type,
                    "data_type": data_type,
                    "user_role": user_role,
                    "compliance_violation": "attorney_client_privilege",
                    "requires_immediate_action": True,
                },
            )


def track_state_bar_compliance(
    state: str,
    check_type: str,
    result: str,
    details: dict = None,
    **extra,
):
    """Track state bar compliance checks."""
    logger.info(
        f"State bar compliance check: {check_type}",
        extra={
            "state": state,
            "check_type": check_type,
            "result": result,
            "details": details or {},
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )
    
    state_bar_compliance_checks.labels(
        state=state,
        check_type=check_type,
        result=result,
    ).inc()
    
    # Alert for compliance failures
    if result == "failed":
        log_alert(
            alert_type="state_bar_compliance_failure",
            message=f"State bar compliance failure: {check_type} failed in {state}",
            severity="critical",
            metadata={
                "state": state,
                "check_type": check_type,
                "result": result,
                "details": details,
            },
        )


def track_audit_trail_integrity(
    trail_type: str,
    integrity_score: float,
    issues_detected: list = None,
    **extra,
):
    """Track audit trail integrity scores."""
    logger.info(
        f"Audit trail integrity check: {trail_type}",
        extra={
            "trail_type": trail_type,
            "integrity_score": integrity_score,
            "issues_detected": issues_detected or [],
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )
    
    audit_trail_integrity.labels(
        trail_type=trail_type,
    ).set(integrity_score)
    
    # Alert for low integrity scores
    if integrity_score < ALERT_THRESHOLDS["audit_integrity_threshold"]:
        log_alert(
            alert_type="audit_trail_integrity_low",
            message=f"Audit trail integrity below threshold: {integrity_score}% (threshold: {ALERT_THRESHOLDS['audit_integrity_threshold']}%)",
            severity="critical",
            metadata={
                "trail_type": trail_type,
                "integrity_score": integrity_score,
                "threshold": ALERT_THRESHOLDS["audit_integrity_threshold"],
                "issues_detected": issues_detected,
            },
        )


def track_legal_document_access(
    document_type: str,
    access_type: str,
    user_role: str,
    case_id: str = None,
    user_id: str = None,
    authorized: bool = True,
    **extra,
):
    """Track legal document access events."""
    logger.info(
        f"Legal document access: {document_type}",
        extra={
            "document_type": document_type,
            "access_type": access_type,
            "user_role": user_role,
            "case_id": case_id,
            "user_id": user_id,
            "authorized": authorized,
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )
    
    legal_document_access.labels(
        document_type=document_type,
        access_type=access_type,
        user_role=user_role,
        case_id=case_id or "unknown",
    ).inc()
    
    # Alert for unauthorized access
    if not authorized:
        log_alert(
            alert_type="unauthorized_document_access",
            message=f"Unauthorized access to {document_type} by {user_role}",
            severity="critical",
            metadata={
                "document_type": document_type,
                "access_type": access_type,
                "user_role": user_role,
                "case_id": case_id,
                "user_id": user_id,
            },
        )


def track_client_data_processing(
    processing_type: str,
    data_classification: str,
    purpose: str,
    user_id: str = None,
    client_id: str = None,
    authorized: bool = True,
    **extra,
):
    """Track client data processing events for GDPR/privacy compliance."""
    logger.info(
        f"Client data processing: {processing_type}",
        extra={
            "processing_type": processing_type,
            "data_classification": data_classification,
            "purpose": purpose,
            "user_id": user_id,
            "client_id": client_id,
            "authorized": authorized,
            "timestamp": datetime.now(UTC).isoformat(),
            **extra,
        },
    )
    
    client_data_processing.labels(
        processing_type=processing_type,
        data_classification=data_classification,
        purpose=purpose,
    ).inc()
    
    # Alert for unauthorized processing of sensitive data
    if not authorized and data_classification in ["confidential", "privileged", "pii"]:
        log_alert(
            alert_type="unauthorized_data_processing",
            message=f"Unauthorized processing of {data_classification} data: {processing_type} for {purpose}",
            severity="critical",
            metadata={
                "processing_type": processing_type,
                "data_classification": data_classification,
                "purpose": purpose,
                "user_id": user_id,
                "client_id": client_id,
            },
        )


# Export
__all__ = [
    "ALERT_THRESHOLDS",
    "check_system_health_alerts",
    "detailed_health_check",
    "get_system_metrics",
    "init_monitoring",
    "log_ai_generation",
    "log_alert",
    "log_campaign_event",
    "log_security_event",
    "logger",
    "metrics_endpoint",
    "monitor_database_query",
    "monitor_endpoint",
    "monitor_operation",
    "monitor_task",
    "track_api_performance",
    "track_campaign_metrics",
    "track_revenue",
    "track_user_activity",
    "track_user_signup",
    # Legal Industry Specific Functions
    "track_legal_compliance_event",
    "track_attorney_client_privilege_access",
    "track_state_bar_compliance",
    "track_audit_trail_integrity",
    "track_legal_document_access",
    "track_client_data_processing",
    # Legal Industry Metrics
    "legal_compliance_violations",
    "attorney_client_privilege_breaches",
    "state_bar_compliance_checks",
    "audit_trail_integrity",
    "legal_document_access",
    "client_data_processing",
]
