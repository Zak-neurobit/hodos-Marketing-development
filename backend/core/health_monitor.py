"""Advanced Health Monitoring System for HODOS Marketing.

Provides real-time health monitoring, service checks, database monitoring,
external API availability checks, and automatic alerting capabilities.
"""

import asyncio
import contextlib
import logging
import time
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Optional

import aiohttp
import psutil
import redis.asyncio as redis
from pydantic import BaseModel, Field
from sqlalchemy import text

from .config import settings
from .database import db_manager

logger = logging.getLogger(__name__)


class HealthStatus(str, Enum):
    """Health status enumeration."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class AlertSeverity(str, Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class ServiceCheck(BaseModel):
    """Individual service health check result."""

    name: str
    status: HealthStatus
    response_time_ms: float | None = None
    error_message: Optional[str] = None
    last_check: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SystemMetrics(BaseModel):
    """System resource metrics."""

    cpu_percent: float
    memory_percent: float
    disk_percent: float
    disk_io_read_mb: float
    disk_io_write_mb: float
    network_sent_mb: float
    network_recv_mb: float
    load_average: list[float]
    uptime_seconds: float
    timestamp: datetime


class HealthAlert(BaseModel):
    """Health monitoring alert."""

    alert_id: str
    service: str
    severity: AlertSeverity
    message: str
    threshold: float | None = None
    current_value: Optional[float] = None
    triggered_at: datetime
    resolved_at: Optional[datetime] = None
    acknowledged: bool = False


class HealthMonitorConfig(BaseModel):
    """Health monitoring configuration."""

    # Check intervals
    service_check_interval: int = Field(
        default=30,
        description="Service check interval in seconds",
    )
    metrics_collection_interval: int = Field(
        default=60, description="Metrics collection interval in seconds"
    )
    external_api_check_interval: int = Field(
        default=300,
        description="External API check interval in seconds",
    )

    # Alert thresholds
    cpu_threshold: float = Field(
        default=80.0,
        description="CPU usage alert threshold (%)",
    )
    memory_threshold: float = Field(
        default=85.0, description="Memory usage alert threshold (%)"
    )
    disk_threshold: float = Field(
        default=90.0,
        description="Disk usage alert threshold (%)",
    )
    response_time_threshold: float = Field(
        default=5000.0, description="Response time alert threshold (ms)"
    )

    # Database monitoring
    db_connection_threshold: int = Field(
        default=18,
        description="Database connection count threshold",
    )
    db_slow_query_threshold: float = Field(
        default=1.0, description="Slow query threshold (seconds)"
    )

    # External services
    external_apis: list[Dict[str, str]] = Field(
        default_factory=lambda: [
            {
                "name": "OpenAI API",
                "url": "https://api.openai.com/v1/models",
                "method": "GET",
            },
            {
                "name": "SendGrid API",
                "url": "https://api.sendgrid.com/v3/user/profile",
                "method": "GET",
            },
        ],
        description="External APIs to monitor",
    )

    # Alerting
    alert_cooldown_minutes: int = Field(
        default=30,
        description="Alert cooldown period in minutes",
    )
    max_alerts_per_service: int = Field(
        default=5, description="Maximum alerts per service before suppression"
    )


class HealthMonitor:
    """Main health monitoring system."""

    def __init__(self, config: HealthMonitorConfig | None = None):
        self.config = config or HealthMonitorConfig()
        self.service_checks: Dict[str, ServiceCheck] = {}
        self.system_metrics: Optional[SystemMetrics] = None
        self.active_alerts: dict[str, HealthAlert] = {}
        self.alert_history: List[HealthAlert] = []
        self.monitoring_tasks: Dict[str, asyncio.Task] = {}
        self._running = False
        self._last_metrics_time = 0
        self._baseline_metrics: SystemMetrics | None = None

    async def start_monitoring(self):
        """Start all monitoring tasks."""
        if self._running:
            logger.warning("Health monitoring already running")
            return

        self._running = True
        logger.info("Starting health monitoring system")

        # Start monitoring tasks
        self.monitoring_tasks["services"] = asyncio.create_task(
            self._monitor_services(),
        )
        self.monitoring_tasks["metrics"] = asyncio.create_task(self._collect_metrics())
        self.monitoring_tasks["external_apis"] = asyncio.create_task(
            self._monitor_external_apis(),
        )
        self.monitoring_tasks["alerts"] = asyncio.create_task(self._process_alerts())

        # Collect baseline metrics
        await self._collect_system_metrics()
        self._baseline_metrics = self.system_metrics

        logger.info("Health monitoring system started")

    async def stop_monitoring(self):
        """Stop all monitoring tasks."""
        if not self._running:
            return

        self._running = False
        logger.info("Stopping health monitoring system")

        # Cancel all tasks
        for task_name, task in self.monitoring_tasks.items():
            if not task.done():
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
                logger.info(f"Stopped monitoring task: {task_name}")

        self.monitoring_tasks.clear()
        logger.info("Health monitoring system stopped")

    async def _monitor_services(self):
        """Monitor core services continuously."""
        while self._running:
            try:
                # Check database
                await self._check_database()

                # Check Redis
                await self._check_redis()

                # Check file system
                await self._check_filesystem()

                # Check application health
                await self._check_application()

                logger.debug("Service health checks completed")

            except Exception as e:
                logger.error(f"Service monitoring error: {e}")

            await asyncio.sleep(self.config.service_check_interval)

    async def _check_database(self):
        """Check database connectivity and performance."""
        start_time = time.time()

        try:
            async with db_manager.get_session() as session:
                # Test query
                result = await session.execute(text("SELECT 1"))
                result.scalar()

                # Check pool status if available
                pool_status = await db_manager.get_pool_status()

                response_time = (time.time() - start_time) * 1000

                # Check for issues
                status = HealthStatus.HEALTHY
                error_message = None

                if response_time > self.config.response_time_threshold:
                    status = HealthStatus.DEGRADED
                    error_message = f"Slow response time: {response_time:.2f}ms"

                if (
                    isinstance(pool_status, dict)
                    and pool_status.get("checked_out", 0)
                    > self.config.db_connection_threshold
                ):
                    status = HealthStatus.DEGRADED
                    error_message = f"High connection usage: {pool_status['checked_out']}/{pool_status.get('total', 'unknown')}"

                self.service_checks["database"] = ServiceCheck(
                    name="database",
                    status=status,
                    response_time_ms=response_time,
                    error_message=error_message,
                    last_check=datetime.now(UTC),
                    metadata={"pool_status": pool_status},
                )

        except Exception as e:
            self.service_checks["database"] = ServiceCheck(
                name="database",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                error_message=str(e),
                last_check=datetime.now(UTC),
            )

    async def _check_redis(self):
        """Check Redis connectivity and performance."""
        start_time = time.time()

        try:
            r = await redis.from_url(settings.REDIS_URL, socket_timeout=5)

            # Test ping
            await r.ping()

            # Get info
            info = await r.info()
            memory_usage_mb = info.get("used_memory", 0) / (1024 * 1024)
            connected_clients = info.get("connected_clients", 0)

            await r.close()

            response_time = (time.time() - start_time) * 1000

            # Check for issues
            status = HealthStatus.HEALTHY
            error_message = None

            if response_time > self.config.response_time_threshold:
                status = HealthStatus.DEGRADED
                error_message = f"Slow response time: {response_time:.2f}ms"

            self.service_checks["redis"] = ServiceCheck(
                name="redis",
                status=status,
                response_time_ms=response_time,
                error_message=error_message,
                last_check=datetime.now(UTC),
                metadata={
                    "memory_usage_mb": memory_usage_mb,
                    "connected_clients": connected_clients,
                },
            )

        except Exception as e:
            self.service_checks["redis"] = ServiceCheck(
                name="redis",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                error_message=str(e),
                last_check=datetime.now(UTC),
            )

    async def _check_filesystem(self):
        """Check filesystem health and disk space."""
        try:
            # Check critical paths
            paths_to_check = [
                "/var/log",
                "/tmp",
                "/var/backups/hodos"
                if hasattr(self.config, "backup_base_path")
                else "/tmp",
            ]

            filesystem_status = {}
            overall_status = HealthStatus.HEALTHY

            for path in paths_to_check:
                try:
                    usage = psutil.disk_usage(path)
                    usage_percent = (usage.used / usage.total) * 100

                    path_status = HealthStatus.HEALTHY
                    if usage_percent > self.config.disk_threshold:
                        path_status = HealthStatus.CRITICAL
                        overall_status = HealthStatus.UNHEALTHY
                    elif usage_percent > (self.config.disk_threshold - 10):
                        path_status = HealthStatus.DEGRADED
                        if overall_status == HealthStatus.HEALTHY:
                            overall_status = HealthStatus.DEGRADED

                    filesystem_status[path] = {
                        "usage_percent": usage_percent,
                        "free_gb": usage.free / (1024**3),
                        "total_gb": usage.total / (1024**3),
                        "status": path_status.value,
                    }

                except Exception as e:
                    filesystem_status[path] = {"error": str(e)}
                    overall_status = HealthStatus.DEGRADED

            error_message = None
            if overall_status != HealthStatus.HEALTHY:
                high_usage_paths = [
                    path
                    for path, info in filesystem_status.items()
                    if isinstance(info, dict)
                    and info.get("usage_percent", 0) > (self.config.disk_threshold - 10)
                ]
                if high_usage_paths:
                    error_message = (
                        f"High disk usage on paths: {', '.join(high_usage_paths)}"
                    )

            self.service_checks["filesystem"] = ServiceCheck(
                name="filesystem",
                status=overall_status,
                last_check=datetime.now(UTC),
                error_message=error_message,
                metadata={"paths": filesystem_status},
            )

        except Exception as e:
            self.service_checks["filesystem"] = ServiceCheck(
                name="filesystem",
                status=HealthStatus.UNHEALTHY,
                last_check=datetime.now(UTC),
                error_message=str(e),
            )

    async def _check_application(self):
        """Check application-specific health indicators."""
        try:
            # Check if critical modules are loaded
            modules_status = {}
            critical_modules = ["core.database", "core.config", "agents.marketing_crew"]

            for module_name in critical_modules:
                try:
                    __import__(module_name)
                    modules_status[module_name] = "loaded"
                except Exception as e:
                    modules_status[module_name] = f"error: {e!s}"

            # Check feature flags
            feature_status = {
                "websockets": settings.ENABLE_WEBSOCKETS,
                "ai_agents": settings.ENABLE_AI_AGENTS,
                "email_marketing": settings.ENABLE_EMAIL_MARKETING,
                "analytics": settings.ENABLE_ANALYTICS,
            }

            # Overall application status
            failed_modules = [m for m, s in modules_status.items() if s != "loaded"]
            status = (
                HealthStatus.HEALTHY if not failed_modules else HealthStatus.DEGRADED
            )
            error_message = (
                f"Failed modules: {', '.join(failed_modules)}"
                if failed_modules
                else None
            )

            self.service_checks["application"] = ServiceCheck(
                name="application",
                status=status,
                last_check=datetime.now(UTC),
                error_message=error_message,
                metadata={
                    "modules": modules_status,
                    "features": feature_status,
                    "environment": settings.ENVIRONMENT,
                },
            )

        except Exception as e:
            self.service_checks["application"] = ServiceCheck(
                name="application",
                status=HealthStatus.UNHEALTHY,
                last_check=datetime.now(UTC),
                error_message=str(e),
            )

    async def _collect_metrics(self):
        """Collect system metrics continuously."""
        while self._running:
            try:
                await self._collect_system_metrics()
                logger.debug("System metrics collected")
            except Exception as e:
                logger.error(f"Metrics collection error: {e}")

            await asyncio.sleep(self.config.metrics_collection_interval)

    async def _collect_system_metrics(self):
        """Collect current system metrics."""
        try:
            # CPU and memory
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()

            # Disk usage and I/O
            disk = psutil.disk_usage("/")
            disk_io = psutil.disk_io_counters()

            # Network I/O
            network = psutil.net_io_counters()

            # Load average and uptime
            load_avg = (
                psutil.getloadavg() if hasattr(psutil, "getloadavg") else [0, 0, 0]
            )
            uptime = time.time() - psutil.boot_time()

            # Convert bytes to MB for I/O metrics
            disk_read_mb = (
                (disk_io.read_bytes - getattr(self, "_last_disk_read", 0))
                / (1024 * 1024)
                if hasattr(self, "_last_disk_read")
                else 0
            )
            disk_write_mb = (
                (disk_io.write_bytes - getattr(self, "_last_disk_write", 0))
                / (1024 * 1024)
                if hasattr(self, "_last_disk_write")
                else 0
            )
            network_sent_mb = (
                (network.bytes_sent - getattr(self, "_last_network_sent", 0))
                / (1024 * 1024)
                if hasattr(self, "_last_network_sent")
                else 0
            )
            network_recv_mb = (
                (network.bytes_recv - getattr(self, "_last_network_recv", 0))
                / (1024 * 1024)
                if hasattr(self, "_last_network_recv")
                else 0
            )

            # Store for next calculation
            self._last_disk_read = disk_io.read_bytes
            self._last_disk_write = disk_io.write_bytes
            self._last_network_sent = network.bytes_sent
            self._last_network_recv = network.bytes_recv

            self.system_metrics = SystemMetrics(
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_percent=(disk.used / disk.total) * 100,
                disk_io_read_mb=disk_read_mb,
                disk_io_write_mb=disk_write_mb,
                network_sent_mb=network_sent_mb,
                network_recv_mb=network_recv_mb,
                load_average=list(load_avg),
                uptime_seconds=uptime,
                timestamp=datetime.now(UTC),
            )

        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")

    async def _monitor_external_apis(self):
        """Monitor external API availability."""
        while self._running:
            try:
                async with aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as session:
                    for api_config in self.config.external_apis:
                        await self._check_external_api(session, api_config)

                logger.debug("External API checks completed")

            except Exception as e:
                logger.error(f"External API monitoring error: {e}")

            await asyncio.sleep(self.config.external_api_check_interval)

    async def _check_external_api(
        self, session: aiohttp.ClientSession, api_config: dict[str, str]
    ):
        """Check individual external API."""
        start_time = time.time()
        api_name = api_config["name"]

        try:
            headers = {}

            # Add authentication headers based on API
            if "OpenAI" in api_name and settings.OPENAI_API_KEY:
                headers["Authorization"] = f"Bearer {settings.OPENAI_API_KEY}"
            elif "SendGrid" in api_name and settings.SENDGRID_API_KEY:
                headers["Authorization"] = f"Bearer {settings.SENDGRID_API_KEY}"

            # Make request
            method = api_config.get("method", "GET").upper()
            async with session.request(
                method,
                api_config["url"],
                headers=headers,
            ) as response:
                response_time = (time.time() - start_time) * 1000

                # Determine status
                if response.status < 400:
                    status = HealthStatus.HEALTHY
                    error_message = None
                elif response.status < 500:
                    status = HealthStatus.DEGRADED
                    error_message = f"Client error: {response.status}"
                else:
                    status = HealthStatus.UNHEALTHY
                    error_message = f"Server error: {response.status}"

                if response_time > self.config.response_time_threshold:
                    status = (
                        HealthStatus.DEGRADED
                        if status == HealthStatus.HEALTHY
                        else status
                    )
                    if not error_message:
                        error_message = f"Slow response: {response_time:.2f}ms"

                self.service_checks[
                    f"external_api_{api_name.lower().replace(' ', '_')}"
                ] = ServiceCheck(
                    name=f"external_api_{api_name.lower().replace(' ', '_')}",
                    status=status,
                    response_time_ms=response_time,
                    error_message=error_message,
                    last_check=datetime.now(UTC),
                    metadata={
                        "api_name": api_name,
                        "url": api_config["url"],
                        "status_code": response.status,
                        "method": method,
                    },
                )

        except Exception as e:
            self.service_checks[
                f"external_api_{api_name.lower().replace(' ', '_')}"
            ] = ServiceCheck(
                name=f"external_api_{api_name.lower().replace(' ', '_')}",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                error_message=str(e),
                last_check=datetime.now(UTC),
                metadata={"api_name": api_name, "url": api_config["url"]},
            )

    async def _process_alerts(self):
        """Process and manage health alerts."""
        while self._running:
            try:
                await self._check_for_alerts()
                await self._cleanup_resolved_alerts()
                logger.debug("Alert processing completed")
            except Exception as e:
                logger.error(f"Alert processing error: {e}")

            await asyncio.sleep(60)  # Check alerts every minute

    async def _check_for_alerts(self):
        """Check conditions and trigger alerts."""
        if not self.system_metrics:
            return

        datetime.now(UTC)

        # Check system metrics thresholds
        alert_conditions = [
            {
                "service": "cpu",
                "current": self.system_metrics.cpu_percent,
                "threshold": self.config.cpu_threshold,
                "message": f"High CPU usage: {self.system_metrics.cpu_percent:.1f}%",
                "severity": AlertSeverity.WARNING
                if self.system_metrics.cpu_percent < 95
                else AlertSeverity.CRITICAL,
            },
            {
                "service": "memory",
                "current": self.system_metrics.memory_percent,
                "threshold": self.config.memory_threshold,
                "message": f"High memory usage: {self.system_metrics.memory_percent:.1f}%",
                "severity": AlertSeverity.WARNING
                if self.system_metrics.memory_percent < 95
                else AlertSeverity.CRITICAL,
            },
            {
                "service": "disk",
                "current": self.system_metrics.disk_percent,
                "threshold": self.config.disk_threshold,
                "message": f"High disk usage: {self.system_metrics.disk_percent:.1f}%",
                "severity": AlertSeverity.CRITICAL,
            },
        ]

        for condition in alert_conditions:
            if condition["current"] > condition["threshold"]:
                await self._trigger_alert(
                    service=condition["service"],
                    severity=condition["severity"],
                    message=condition["message"],
                    threshold=condition["threshold"],
                    current_value=condition["current"],
                )

        # Check service health
        for service_name, check in self.service_checks.items():
            if check.status == HealthStatus.UNHEALTHY:
                await self._trigger_alert(
                    service=service_name,
                    severity=AlertSeverity.CRITICAL,
                    message=f"Service unhealthy: {check.error_message or 'Unknown error'}",
                    current_value=check.response_time_ms,
                )
            elif check.status == HealthStatus.DEGRADED:
                await self._trigger_alert(
                    service=service_name,
                    severity=AlertSeverity.WARNING,
                    message=f"Service degraded: {check.error_message or 'Performance issues'}",
                    current_value=check.response_time_ms,
                )

    async def _trigger_alert(
        self,
        service: str,
        severity: AlertSeverity,
        message: str,
        threshold: float | None = None,
        current_value: Optional[float] = None,
    ):
        """Trigger a new alert if conditions are met."""
        alert_key = f"{service}_{severity.value}"

        # Check if alert already exists and is within cooldown period
        if alert_key in self.active_alerts:
            existing_alert = self.active_alerts[alert_key]
            cooldown_period = timedelta(minutes=self.config.alert_cooldown_minutes)
            if datetime.now(UTC) - existing_alert.triggered_at < cooldown_period:
                return  # Skip duplicate alert within cooldown

        # Check alert suppression
        service_alert_count = len(
            [a for a in self.active_alerts.values() if a.service == service],
        )
        if service_alert_count >= self.config.max_alerts_per_service:
            logger.warning(
                f"Alert suppressed for service {service} - too many active alerts",
            )
            return

        # Create new alert
        alert = HealthAlert(
            alert_id=f"{service}_{int(time.time())}",
            service=service,
            severity=severity,
            message=message,
            threshold=threshold,
            current_value=current_value,
            triggered_at=datetime.now(UTC),
        )

        self.active_alerts[alert_key] = alert
        self.alert_history.append(alert)

        # Log alert
        log_level = (
            logging.CRITICAL if severity == AlertSeverity.CRITICAL else logging.WARNING
        )
        logger.log(log_level, f"ALERT [{severity.value.upper()}] {service}: {message}")

        # Here you would integrate with external alerting systems

    async def _cleanup_resolved_alerts(self):
        """Clean up resolved alerts."""
        if not self.system_metrics:
            return

        current_time = datetime.now(UTC)
        resolved_alerts = []

        for alert_key, alert in self.active_alerts.items():
            should_resolve = False

            # Check if conditions have resolved
            if (
                alert.service == "cpu"
                and self.system_metrics.cpu_percent < (alert.threshold or 0) - 5
            ) or (
                alert.service == "memory"
                and self.system_metrics.memory_percent < (alert.threshold or 0) - 5
            ):
                should_resolve = True
            elif (
                alert.service == "disk"
                and self.system_metrics.disk_percent < (alert.threshold or 0) - 5
            ):
                should_resolve = True
            elif alert.service in self.service_checks:
                service_check = self.service_checks[alert.service]
                if service_check.status == HealthStatus.HEALTHY:
                    should_resolve = True

            if should_resolve:
                alert.resolved_at = current_time
                resolved_alerts.append(alert_key)
                logger.info(f"Alert resolved: {alert.service} - {alert.message}")

        # Remove resolved alerts
        for alert_key in resolved_alerts:
            del self.active_alerts[alert_key]

    def get_overall_health_status(self) -> HealthStatus:
        """Get overall system health status."""
        if not self.service_checks:
            return HealthStatus.UNKNOWN

        # Check for any unhealthy services
        if any(
            check.status == HealthStatus.UNHEALTHY
            for check in self.service_checks.values()
        ):
            return HealthStatus.UNHEALTHY

        # Check for degraded services
        if any(
            check.status == HealthStatus.DEGRADED
            for check in self.service_checks.values()
        ):
            return HealthStatus.DEGRADED

        # Check critical alerts
        if any(
            alert.severity == AlertSeverity.CRITICAL
            for alert in self.active_alerts.values()
        ):
            return HealthStatus.UNHEALTHY

        # Check warning alerts
        if any(
            alert.severity == AlertSeverity.WARNING
            for alert in self.active_alerts.values()
        ):
            return HealthStatus.DEGRADED

        return HealthStatus.HEALTHY

    async def get_health_report(self) -> dict[str, Any]:
        """Get comprehensive health report."""
        overall_status = self.get_overall_health_status()

        return {
            "overall_status": overall_status.value,
            "timestamp": datetime.now(UTC).isoformat(),
            "system_metrics": self.system_metrics.model_dump()
            if self.system_metrics
            else None,
            "service_checks": {
                name: check.model_dump() for name, check in self.service_checks.items()
            },
            "active_alerts": {
                key: alert.model_dump() for key, alert in self.active_alerts.items()
            },
            "alert_summary": {
                "total_active": len(self.active_alerts),
                "critical": len(
                    [
                        a
                        for a in self.active_alerts.values()
                        if a.severity == AlertSeverity.CRITICAL
                    ],
                ),
                "warning": len(
                    [
                        a
                        for a in self.active_alerts.values()
                        if a.severity == AlertSeverity.WARNING
                    ],
                ),
                "info": len(
                    [
                        a
                        for a in self.active_alerts.values()
                        if a.severity == AlertSeverity.INFO
                    ],
                ),
            },
            "monitoring_status": {
                "running": self._running,
                "tasks": list(self.monitoring_tasks.keys()),
                "config": {
                    "service_check_interval": self.config.service_check_interval,
                    "metrics_interval": self.config.metrics_collection_interval,
                    "external_api_interval": self.config.external_api_check_interval,
                },
            },
        }

    async def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        for alert in self.active_alerts.values():
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                logger.info(f"Alert acknowledged: {alert_id}")
                return True
        return False


# Global health monitor instance
health_monitor = HealthMonitor()


async def initialize_health_monitoring():
    """Initialize health monitoring system."""
    try:
        await health_monitor.start_monitoring()
        logger.info("Health monitoring system initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize health monitoring: {e}")
        raise


async def shutdown_health_monitoring():
    """Shutdown health monitoring system."""
    try:
        await health_monitor.stop_monitoring()
        logger.info("Health monitoring system shutdown completed")
    except Exception as e:
        logger.error(f"Error during health monitoring shutdown: {e}")


# Export main components
__all__ = [
    "AlertSeverity",
    "HealthAlert",
    "HealthMonitor",
    "HealthMonitorConfig",
    "HealthStatus",
    "ServiceCheck",
    "SystemMetrics",
    "health_monitor",
    "initialize_health_monitoring",
    "shutdown_health_monitoring",
]
