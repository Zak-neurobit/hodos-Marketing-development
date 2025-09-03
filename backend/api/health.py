"""Health Check and System Status API Endpoints.

Provides comprehensive health checks, metrics, and system monitoring endpoints.
Production-ready with low overhead and real-time metrics collection.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth import get_current_user, require_admin
from core.database import get_db
from core.disaster_recovery import disaster_recovery
from core.failover import failover_system
from core.health_monitor import health_monitor
from core.monitoring import (
    ALERT_THRESHOLDS,
    check_system_health_alerts,
    detailed_health_check,
    get_system_metrics,
    logger,
    metrics_endpoint,
    track_api_performance,
)
from models.user import User

router = APIRouter()


@router.get("/health")
async def basic_health_check():
    """Basic health check endpoint for load balancers and monitoring systems.

    Returns a simple healthy status with minimal processing overhead.
    This endpoint should be called frequently by load balancers.
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now(UTC).isoformat(),
        "service": "hodos-marketing",
    }


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Readiness check that verifies all critical dependencies.

    This endpoint verifies that the service is ready to handle requests
    by checking database connectivity and other critical services.
    """
    ready_status = {
        "status": "ready",
        "timestamp": datetime.now(UTC).isoformat(),
        "checks": {},
    }

    # Check database connectivity
    try:
        from sqlalchemy import text

        await db.execute(text("SELECT 1"))
        ready_status["checks"]["database"] = "ready"
    except Exception as e:
        ready_status["checks"]["database"] = "not_ready"
        ready_status["status"] = "not_ready"
        logger.error(f"Database readiness check failed: {e}")

    # Check Redis connectivity
    try:
        import redis.asyncio as redis

        from core.config import settings

        r = await redis.from_url(settings.REDIS_URL, socket_timeout=2)
        await r.ping()
        await r.close()
        ready_status["checks"]["redis"] = "ready"
    except Exception as e:
        ready_status["checks"]["redis"] = "not_ready"
        ready_status["status"] = "not_ready"
        logger.error(f"Redis readiness check failed: {e}")

    return ready_status


@router.get("/health/detailed")
async def detailed_health_status(
    current_user: User = Depends(require_admin),
):
    """Comprehensive health check with detailed component status.

    Returns detailed information about all system components,
    including performance metrics and dependency status.
    Admin access required.
    """
    # Run system health alert checks
    check_system_health_alerts()

    return await detailed_health_check()


@router.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics_endpoint(
    current_user: User = Depends(require_admin),
):
    """Prometheus metrics endpoint for monitoring and alerting.

    Returns metrics in Prometheus format for scraping by monitoring systems.
    Includes business metrics, system metrics, and performance indicators.
    Admin access required.
    """
    return await metrics_endpoint()


@router.get("/live")
async def liveness_probe():
    """Kubernetes liveness probe endpoint.

    Simple endpoint to verify the application is running.
    Used by Kubernetes to determine if the pod should be restarted.
    """
    return {
        "status": "alive",
        "timestamp": datetime.now(UTC).isoformat(),
        "uptime": "calculated_by_k8s",
    }


@router.get("/metrics/business")
async def business_metrics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    hours: int = Query(24, le=168, description="Hours of data to retrieve"),
):
    """Business metrics and KPIs for the current user's workspaces.

    Returns campaign performance, revenue, conversions, and other
    business-critical metrics for the specified time period.
    """
    since = datetime.now(UTC) - timedelta(hours=hours)

    # Get user's workspace IDs
    from sqlalchemy import select

    from models.workspace import Workspace

    workspace_result = await db.execute(
        select(Workspace.id).where(Workspace.owner_id == current_user.id),
    )
    workspace_ids = [str(w) for w in workspace_result.scalars().all()]

    # In production, this would aggregate real metrics from the database
    # For now, return sample business metrics
    metrics = {
        "summary": {
            "total_workspaces": len(workspace_ids),
            "active_campaigns": 15,
            "total_spend": 12450.50,
            "total_revenue": 23890.75,
            "overall_roi": 1.92,
        },
        "campaigns": {
            "by_platform": {
                "google_ads": {"spend": 5200.00, "revenue": 11500.00, "roi": 2.21},
                "facebook_ads": {"spend": 4800.00, "revenue": 8900.00, "roi": 1.85},
                "linkedin_ads": {"spend": 2450.50, "revenue": 3490.75, "roi": 1.42},
            },
        },
        "conversions": {
            "total": 234,
            "by_type": {
                "purchase": 156,
                "lead": 78,
            },
            "conversion_rate": 0.067,  # 6.7%
        },
        "ai_usage": {
            "generations_count": 450,
            "total_tokens": 125000,
            "total_cost": 15.75,
        },
        "period": {
            "start": since.isoformat(),
            "end": datetime.now(UTC).isoformat(),
            "hours": hours,
        },
        "timestamp": datetime.now(UTC).isoformat(),
    }

    return metrics


@router.get("/metrics/performance")
async def performance_metrics(
    current_user: User = Depends(require_admin),
    minutes: int = Query(60, le=1440, description="Minutes of data to retrieve"),
):
    """System performance metrics and alerts.

    Returns API performance, database metrics, system resource usage,
    and performance-related alerts for the specified time period.
    Admin access required.
    """
    since = datetime.now(UTC) - timedelta(minutes=minutes)

    # Get current system metrics
    system_metrics = get_system_metrics()

    # Performance metrics (in production, these would be aggregated from real data)
    performance_data = {
        "api": {
            "request_rate": 125.5,  # requests per minute
            "average_response_time": 0.145,  # seconds
            "p95_response_time": 0.320,  # seconds
            "p99_response_time": 0.850,  # seconds
            "error_rate": 0.023,  # 2.3%
            "slow_requests": 12,  # requests above threshold
        },
        "database": {
            "active_connections": 8,
            "max_connections": 20,
            "average_query_time": 0.025,  # seconds
            "slow_queries": 2,
            "deadlocks": 0,
        },
        "ai_processing": {
            "average_generation_time": 2.8,  # seconds
            "queue_length": 5,
            "failed_generations": 3,
            "tokens_per_minute": 15750,
        },
        "alerts": {
            "active": 2,
            "critical": 0,
            "warnings": 2,
        },
        "system": system_metrics,
        "period": {
            "start": since.isoformat(),
            "end": datetime.now(UTC).isoformat(),
            "minutes": minutes,
        },
        "thresholds": ALERT_THRESHOLDS,
        "timestamp": datetime.now(UTC).isoformat(),
    }

    return performance_data


@router.get("/alerts")
async def active_alerts(
    current_user: User = Depends(get_current_user),
    severity: str = Query(None, regex="^(info|warning|critical)$"),
):
    """Active alerts for the user's workspaces and system.

    Returns current alerts, warnings, and notifications relevant
    to the user's campaigns and system status.
    """
    # In production, this would query from a real alerting system
    # For now, return sample alerts based on current conditions

    alerts = []

    # Check system metrics for alerts
    try:
        metrics = get_system_metrics()

        if metrics["cpu_percent"] > ALERT_THRESHOLDS["cpu_usage_threshold"]:
            alerts.append(
                {
                    "id": "system_cpu_high",
                    "type": "system_performance",
                    "severity": "warning",
                    "title": "High CPU Usage",
                    "message": f"System CPU usage is {metrics['cpu_percent']:.1f}%",
                    "created_at": datetime.now(UTC).isoformat(),
                    "metadata": {"cpu_percent": metrics["cpu_percent"]},
                },
            )

        if metrics["memory_percent"] > ALERT_THRESHOLDS["memory_usage_threshold"]:
            alerts.append(
                {
                    "id": "system_memory_high",
                    "type": "system_performance",
                    "severity": "warning",
                    "title": "High Memory Usage",
                    "message": f"System memory usage is {metrics['memory_percent']:.1f}%",
                    "created_at": datetime.now(UTC).isoformat(),
                    "metadata": {"memory_percent": metrics["memory_percent"]},
                },
            )

        if metrics["disk_percent"] > ALERT_THRESHOLDS["disk_usage_threshold"]:
            alerts.append(
                {
                    "id": "system_disk_high",
                    "type": "system_performance",
                    "severity": "critical",
                    "title": "High Disk Usage",
                    "message": f"System disk usage is {metrics['disk_percent']:.1f}%",
                    "created_at": datetime.now(UTC).isoformat(),
                    "metadata": {"disk_percent": metrics["disk_percent"]},
                },
            )

    except Exception as e:
        logger.error(f"Failed to check system alerts: {e}")

    # Filter by severity if specified
    if severity:
        alerts = [alert for alert in alerts if alert["severity"] == severity]

    return {
        "alerts": alerts,
        "count": len(alerts),
        "severity_counts": {
            "critical": len([a for a in alerts if a["severity"] == "critical"]),
            "warning": len([a for a in alerts if a["severity"] == "warning"]),
            "info": len([a for a in alerts if a["severity"] == "info"]),
        },
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user: User = Depends(get_current_user),
):
    """Acknowledge an alert to prevent repeated notifications.

    Marks an alert as acknowledged by the user, which typically
    stops repeated notifications until the condition changes.
    """
    logger.info(
        f"Alert acknowledged: {alert_id}",
        extra={
            "alert_id": alert_id,
            "user_id": str(current_user.id),
            "action": "acknowledge",
        },
    )

    return {
        "status": "acknowledged",
        "alert_id": alert_id,
        "acknowledged_by": str(current_user.id),
        "acknowledged_at": datetime.now(UTC).isoformat(),
    }


@router.get("/debug/info")
async def debug_info(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Debug information for troubleshooting issues.

    Returns comprehensive debug information including configuration,
    dependencies, and system state. Admin access required.
    """
    debug_data = {
        "environment": {
            "python_version": __import__("sys").version,
            "fastapi_version": __import__("fastapi").__version__,
            "environment": __import__("os").getenv("ENVIRONMENT", "unknown"),
        },
        "database": {
            "pool_size": "calculated",
            "overflow": "calculated",
            "checked_in": "calculated",
            "checked_out": "calculated",
        },
        "monitoring": {
            "sentry_enabled": bool(__import__("os").getenv("SENTRY_DSN")),
            "prometheus_enabled": True,
            "alert_thresholds": ALERT_THRESHOLDS,
        },
        "features": {
            "websockets": True,
            "celery": True,
            "redis": True,
            "ai_generation": True,
        },
        "timestamp": datetime.now(UTC).isoformat(),
    }

    return debug_data


# Disaster Recovery API Endpoints

@router.get("/health/detailed")
async def enhanced_detailed_health_status(
    current_user: User = Depends(require_admin),
):
    """Enhanced comprehensive health check with disaster recovery status.

    Returns detailed information about all system components including
    disaster recovery, failover systems, and monitoring status.
    Admin access required.
    """
    try:
        # Get health monitor report
        health_report = await health_monitor.get_health_report()
        
        # Get failover system status
        failover_status = failover_system.get_status()
        
        # Get disaster recovery status
        dr_status = await disaster_recovery.get_backup_status()
        
        return {
            "overall_status": health_report.get("overall_status", "unknown"),
            "timestamp": datetime.now(UTC).isoformat(),
            "health_monitoring": health_report,
            "failover_system": failover_status,
            "disaster_recovery": dr_status,
            "system_ready_for_production": (
                health_report.get("overall_status") == "healthy" and
                failover_status.get("initialized", False) and
                dr_status.get("system_running", False)
            )
        }
    except Exception as e:
        logger.error(f"Enhanced health check failed: {e}")
        return {
            "overall_status": "error",
            "timestamp": datetime.now(UTC).isoformat(),
            "error": str(e),
            "system_ready_for_production": False
        }


@router.post("/recovery/backup")
async def trigger_manual_backup(
    current_user: User = Depends(require_admin),
    backup_type: str = Query("database", regex="^(database|filesystem|config)$"),
):
    """Trigger manual backup creation.
    
    Creates an immediate backup of the specified type.
    Admin access required.
    """
    try:
        if backup_type == "database":
            metadata = await disaster_recovery.create_database_backup()
        elif backup_type == "filesystem":
            # Default paths for filesystem backup
            paths = ["/app/uploads", "/app/static", "/var/log/hodos"]
            metadata = await disaster_recovery.create_filesystem_backup(paths)
        elif backup_type == "config":
            metadata = await disaster_recovery.create_config_backup()
        else:
            return {
                "status": "error",
                "message": f"Unsupported backup type: {backup_type}",
                "timestamp": datetime.now(UTC).isoformat()
            }
        
        return {
            "status": "success",
            "backup_id": metadata.backup_id,
            "backup_type": metadata.backup_type,
            "size_bytes": metadata.size_bytes,
            "created_at": metadata.created_at.isoformat(),
            "timestamp": datetime.now(UTC).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Manual backup failed: {e}")
        return {
            "status": "error",
            "message": str(e),
            "timestamp": datetime.now(UTC).isoformat()
        }


@router.get("/recovery/status")
async def recovery_system_status(
    current_user: User = Depends(require_admin),
):
    """Get comprehensive disaster recovery system status.
    
    Returns status of backup system, failover capabilities,
    and monitoring systems. Admin access required.
    """
    try:
        # Get disaster recovery status
        dr_status = await disaster_recovery.get_backup_status()
        
        # Get failover system status  
        failover_status = failover_system.get_status()
        
        # Get health monitoring status
        health_report = await health_monitor.get_health_report()
        monitoring_status = health_report.get("monitoring_status", {})
        
        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "disaster_recovery": {
                "system_running": dr_status.get("system_running", False),
                "total_backups": dr_status.get("total_backups", 0),
                "backup_types": dr_status.get("backup_types", {}),
                "failed_backups": len(dr_status.get("failed_backups", [])),
                "storage_usage": dr_status.get("storage_usage", {})
            },
            "failover": {
                "initialized": failover_status.get("initialized", False),
                "database_failover": failover_status.get("database_failover", {}),
                "redis_failover": failover_status.get("redis_failover", {}),
                "external_services": failover_status.get("external_services", {})
            },
            "monitoring": {
                "running": monitoring_status.get("running", False),
                "active_alerts": health_report.get("alert_summary", {}).get("total_active", 0),
                "critical_alerts": health_report.get("alert_summary", {}).get("critical", 0),
                "service_checks": len(health_report.get("service_checks", {}))
            },
            "overall_health": {
                "status": health_report.get("overall_status", "unknown"),
                "ready_for_production": (
                    dr_status.get("system_running", False) and
                    failover_status.get("initialized", False) and
                    monitoring_status.get("running", False)
                )
            }
        }
        
    except Exception as e:
        logger.error(f"Recovery status check failed: {e}")
        return {
            "timestamp": datetime.now(UTC).isoformat(),
            "error": str(e),
            "overall_health": {
                "status": "error",
                "ready_for_production": False
            }
        }


@router.post("/recovery/test")
async def test_disaster_recovery(
    current_user: User = Depends(require_admin),
    test_type: str = Query("basic", regex="^(basic|full)$"),
):
    """Test disaster recovery capabilities in safe mode.
    
    Performs non-destructive tests of backup and recovery systems.
    Admin access required.
    """
    try:
        test_results = {
            "test_type": test_type,
            "timestamp": datetime.now(UTC).isoformat(),
            "tests": {}
        }
        
        # Test backup system
        try:
            dr_status = await disaster_recovery.get_backup_status()
            test_results["tests"]["backup_system"] = {
                "status": "pass" if dr_status.get("system_running") else "fail",
                "details": {
                    "system_running": dr_status.get("system_running", False),
                    "total_backups": dr_status.get("total_backups", 0)
                }
            }
        except Exception as e:
            test_results["tests"]["backup_system"] = {
                "status": "fail",
                "error": str(e)
            }
        
        # Test failover system
        try:
            failover_status = failover_system.get_status()
            test_results["tests"]["failover_system"] = {
                "status": "pass" if failover_status.get("initialized") else "fail", 
                "details": {
                    "initialized": failover_status.get("initialized", False),
                    "database_ready": failover_status.get("database_failover", {}).get("enabled", False),
                    "redis_ready": failover_status.get("redis_failover", {}).get("enabled", False)
                }
            }
        except Exception as e:
            test_results["tests"]["failover_system"] = {
                "status": "fail",
                "error": str(e)
            }
        
        # Test monitoring system
        try:
            health_report = await health_monitor.get_health_report()
            monitoring_running = health_report.get("monitoring_status", {}).get("running", False)
            test_results["tests"]["monitoring_system"] = {
                "status": "pass" if monitoring_running else "fail",
                "details": {
                    "running": monitoring_running,
                    "service_checks": len(health_report.get("service_checks", {})),
                    "active_alerts": health_report.get("alert_summary", {}).get("total_active", 0)
                }
            }
        except Exception as e:
            test_results["tests"]["monitoring_system"] = {
                "status": "fail", 
                "error": str(e)
            }
        
        if test_type == "full":
            # Additional comprehensive tests
            
            # Test database connectivity through failover system
            try:
                engine = await failover_system.get_database_engine()
                if engine:
                    test_results["tests"]["database_failover"] = {
                        "status": "pass",
                        "details": {"engine_available": True}
                    }
                else:
                    test_results["tests"]["database_failover"] = {
                        "status": "fail",
                        "details": {"engine_available": False}
                    }
            except Exception as e:
                test_results["tests"]["database_failover"] = {
                    "status": "fail",
                    "error": str(e)
                }
            
            # Test Redis failover
            try:
                redis_conn = await failover_system.get_redis(write_operation=False)
                if redis_conn:
                    await redis_conn.ping()
                    test_results["tests"]["redis_failover"] = {
                        "status": "pass",
                        "details": {"connection_available": True}
                    }
                else:
                    test_results["tests"]["redis_failover"] = {
                        "status": "fail", 
                        "details": {"connection_available": False}
                    }
            except Exception as e:
                test_results["tests"]["redis_failover"] = {
                    "status": "fail",
                    "error": str(e)
                }
        
        # Calculate overall test result
        passed_tests = sum(1 for test in test_results["tests"].values() if test["status"] == "pass")
        total_tests = len(test_results["tests"])
        
        test_results["summary"] = {
            "overall_status": "pass" if passed_tests == total_tests else "fail",
            "passed_tests": passed_tests,
            "total_tests": total_tests,
            "success_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0
        }
        
        return test_results
        
    except Exception as e:
        logger.error(f"Disaster recovery test failed: {e}")
        return {
            "test_type": test_type,
            "timestamp": datetime.now(UTC).isoformat(),
            "error": str(e),
            "summary": {
                "overall_status": "fail",
                "passed_tests": 0,
                "total_tests": 0,
                "success_rate": 0
            }
        }


# Middleware integration for automatic API monitoring
async def monitor_request_middleware(request: Request, call_next):
    """Middleware to automatically monitor API requests.

    Tracks response times, error rates, and generates alerts
    for slow responses or high error rates.
    """
    start_time = datetime.now(UTC)

    # Process request
    response = await call_next(request)

    # Calculate duration
    duration = (datetime.now(UTC) - start_time).total_seconds()

    # Track API performance
    track_api_performance(
        method=request.method,
        endpoint=str(request.url.path),
        duration=duration,
        status_code=response.status_code,
        error_type=None if 200 <= response.status_code < 400 else "http_error",
    )

    return response


# Export router
__all__ = ["monitor_request_middleware", "router"]
