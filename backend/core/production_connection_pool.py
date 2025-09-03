"""Enhanced connection pool optimization for HODOS production deployment.

This module implements production-grade connection pool management for handling
150+ concurrent connections with enterprise-grade reliability and monitoring.
"""

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

import psutil
from sqlalchemy import event, pool, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import QueuePool, StaticPool

from .config import settings

logger = logging.getLogger(__name__)


class ProductionConnectionPool:
    """Enhanced connection pool manager for high-concurrency production workloads."""

    def __init__(self):
        self.pool_metrics = {
            "connections_created": 0,
            "connections_closed": 0,
            "connection_errors": 0,
            "pool_overflows": 0,
            "checkout_timeouts": 0,
            "peak_connections": 0,
            "average_checkout_time": 0.0,
            "total_checkout_time": 0.0,
            "checkout_count": 0,
        }
        self.connection_lifecycle = {}
        self.pool_health_checks = []

    def get_optimized_pool_config(
        self,
        database_url: str,
        max_connections: int = 150,
    ) -> Dict[str, Any]:
        """Get optimized connection pool configuration for high concurrency."""
        if "sqlite" in database_url.lower():
            # SQLite doesn't support connection pooling
            return {
                "poolclass": StaticPool,
                "connect_args": {"check_same_thread": False},
                "echo": settings.DEBUG,
            }

        # Production PostgreSQL configuration for 150+ connections
        base_pool_size = min(50, max_connections // 3)  # Conservative base
        max_overflow = max_connections - base_pool_size  # Allow scaling to 150

        config = {
            "poolclass": QueuePool,
            "pool_size": base_pool_size,
            "max_overflow": max_overflow,
            "pool_timeout": 20,  # Reduced timeout for faster failover
            "pool_recycle": 1800,  # 30 minutes - prevent stale connections
            "pool_pre_ping": True,  # Validate connections before use
            "pool_reset_on_return": "rollback",  # Clean state on return
            "echo": False,  # Disable echo in production
            "connect_args": self._get_optimized_connect_args(),
        }

        logger.info(
            f"Configured connection pool: base_size={base_pool_size}, "
            f"max_overflow={max_overflow}, total_capacity={max_connections}"
        )

        return config

    def _get_optimized_connect_args(self) -> Dict[str, Any]:
        """Get optimized PostgreSQL connection arguments."""
        return {
            "server_settings": {
                "application_name": "HODOS_Production",
                "tcp_keepalives_idle": "600",  # 10 minutes
                "tcp_keepalives_interval": "30",  # 30 seconds
                "tcp_keepalives_count": "3",  # 3 retries
                "statement_timeout": "30000",  # 30 seconds
                "lock_timeout": "10000",  # 10 seconds
                "idle_in_transaction_session_timeout": "300000",  # 5 minutes
                "shared_preload_libraries": "pg_stat_statements",
                "track_io_timing": "on",
                "log_min_duration_statement": str(
                    int(settings.DATABASE_SLOW_QUERY_THRESHOLD * 1000)
                ),
            },
            "options": "-c default_transaction_isolation=read_committed",
            "command_timeout": 60,  # Connection timeout
            "prepared_statement_cache_size": 0,  # Disable to prevent memory leaks
        }

    async def create_optimized_engine(
        self,
        database_url: str,
        max_connections: int = 150,
        **kwargs,
    ) -> AsyncEngine:
        """Create an optimized async engine with enhanced connection pooling."""
        pool_config = self.get_optimized_pool_config(database_url, max_connections)
        pool_config.update(kwargs)

        engine = create_async_engine(database_url, **pool_config)

        # Setup connection pool monitoring
        self._setup_pool_monitoring(engine)

        # Perform initial health check
        await self._initial_health_check(engine)

        logger.info("Optimized database engine created successfully")
        return engine

    def _setup_pool_monitoring(self, engine: AsyncEngine) -> None:
        """Setup comprehensive connection pool monitoring."""

        @event.listens_for(engine.sync_engine, "connect")
        def on_connect(dbapi_connection, connection_record):
            """Track connection creation."""
            self.pool_metrics["connections_created"] += 1
            connection_id = id(dbapi_connection)
            self.connection_lifecycle[connection_id] = {
                "created_at": datetime.utcnow(),
                "checkouts": 0,
                "total_active_time": 0.0,
            }
            logger.debug(f"New connection created: {connection_id}")

        @event.listens_for(engine.sync_engine, "close")
        def on_close(dbapi_connection, connection_record):
            """Track connection closure."""
            self.pool_metrics["connections_closed"] += 1
            connection_id = id(dbapi_connection)
            if connection_id in self.connection_lifecycle:
                lifecycle = self.connection_lifecycle.pop(connection_id)
                logger.debug(
                    f"Connection closed: {connection_id}, "
                    f"checkouts: {lifecycle['checkouts']}, "
                    f"lifetime: {lifecycle['total_active_time']:.2f}s"
                )

        @event.listens_for(engine.sync_engine, "checkout")
        def on_checkout(dbapi_connection, connection_record, connection_proxy):
            """Track connection checkout."""
            connection_id = id(dbapi_connection)
            checkout_start = time.time()
            connection_proxy._checkout_start = checkout_start

            if connection_id in self.connection_lifecycle:
                self.connection_lifecycle[connection_id]["checkouts"] += 1
                self.connection_lifecycle[connection_id]["last_checkout"] = (
                    datetime.utcnow()
                )

            # Update peak connections
            current_pool = engine.pool
            if current_pool and hasattr(current_pool, "checkedout"):
                current_count = current_pool.checkedout()
                self.pool_metrics["peak_connections"] = max(
                    self.pool_metrics["peak_connections"], current_count
                )

        @event.listens_for(engine.sync_engine, "checkin")
        def on_checkin(dbapi_connection, connection_record):
            """Track connection checkin."""
            connection_id = id(dbapi_connection)
            if hasattr(connection_record.info, "_checkout_start"):
                checkout_time = time.time() - connection_record.info._checkout_start
                self.pool_metrics["total_checkout_time"] += checkout_time
                self.pool_metrics["checkout_count"] += 1
                self.pool_metrics["average_checkout_time"] = (
                    self.pool_metrics["total_checkout_time"]
                    / self.pool_metrics["checkout_count"]
                )

                if connection_id in self.connection_lifecycle:
                    self.connection_lifecycle[connection_id][
                        "total_active_time"
                    ] += checkout_time

        @event.listens_for(engine.sync_engine, "connect_error")
        def on_connect_error(exception, config):
            """Track connection errors."""
            self.pool_metrics["connection_errors"] += 1
            logger.error(f"Connection error: {exception}")

        @event.listens_for(engine.sync_engine, "soft_invalidate")
        def on_soft_invalidate(dbapi_connection, connection_record, exception):
            """Track connection invalidations."""
            logger.warning(f"Connection soft invalidated: {exception}")

    async def _initial_health_check(self, engine: AsyncEngine) -> None:
        """Perform initial health check on the connection pool."""
        try:
            async with engine.begin() as conn:
                # Test basic connectivity
                result = await conn.execute(text("SELECT 1"))
                assert result.scalar() == 1

                # Test connection pool
                if hasattr(engine, "pool"):
                    pool_info = self._get_pool_info(engine.pool)
                    logger.info(f"Initial pool health check passed: {pool_info}")

        except Exception as e:
            logger.error(f"Initial health check failed: {e}")
            raise

    def _get_pool_info(self, pool) -> Dict[str, Any]:
        """Get comprehensive pool information."""
        return {
            "size": getattr(pool, "size", lambda: 0)(),
            "checked_in": getattr(pool, "checkedin", lambda: 0)(),
            "checked_out": getattr(pool, "checkedout", lambda: 0)(),
            "overflow": getattr(pool, "overflow", lambda: 0)(),
            "invalidated": getattr(pool, "invalidated", lambda: 0)(),
        }

    async def get_pool_health_metrics(self, engine: AsyncEngine) -> Dict[str, Any]:
        """Get comprehensive pool health metrics."""
        pool_info = {}
        if hasattr(engine, "pool") and engine.pool:
            pool_info = self._get_pool_info(engine.pool)
            total_capacity = pool_info["size"] + pool_info["overflow"]
            utilization = (
                pool_info["checked_out"] / total_capacity if total_capacity > 0 else 0
            )
            pool_info["utilization_percent"] = round(utilization * 100, 2)

        # System resource metrics
        memory = psutil.virtual_memory()
        
        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "pool_info": pool_info,
            "pool_metrics": self.pool_metrics.copy(),
            "system_resources": {
                "memory_usage_percent": memory.percent,
                "available_memory_gb": round(memory.available / (1024**3), 2),
                "cpu_usage_percent": psutil.cpu_percent(interval=1),
            },
            "connection_lifecycle": {
                "active_connections": len(self.connection_lifecycle),
                "average_checkouts_per_connection": (
                    sum(conn["checkouts"] for conn in self.connection_lifecycle.values())
                    / len(self.connection_lifecycle)
                    if self.connection_lifecycle
                    else 0
                ),
            },
        }

        # Health assessment
        health_score = self._calculate_pool_health_score(metrics)
        metrics["health_score"] = health_score

        return metrics

    def _calculate_pool_health_score(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall pool health score."""
        score = 100
        issues = []

        pool_info = metrics.get("pool_info", {})
        utilization = pool_info.get("utilization_percent", 0)

        # Connection pool utilization
        if utilization > 90:
            score -= 30
            issues.append("Critical: Pool utilization > 90%")
        elif utilization > 80:
            score -= 20
            issues.append("Warning: Pool utilization > 80%")
        elif utilization > 70:
            score -= 10
            issues.append("High pool utilization > 70%")

        # Error rates
        total_connections = self.pool_metrics["connections_created"]
        if total_connections > 0:
            error_rate = self.pool_metrics["connection_errors"] / total_connections
            if error_rate > 0.05:  # More than 5% error rate
                score -= 25
                issues.append(f"High error rate: {error_rate:.2%}")
            elif error_rate > 0.01:  # More than 1% error rate
                score -= 10
                issues.append(f"Elevated error rate: {error_rate:.2%}")

        # System resources
        memory_usage = metrics.get("system_resources", {}).get("memory_usage_percent", 0)
        if memory_usage > 90:
            score -= 15
            issues.append("Critical: System memory usage > 90%")
        elif memory_usage > 80:
            score -= 10
            issues.append("High system memory usage > 80%")

        return {
            "score": max(0, score),
            "status": "healthy" if score >= 80 else "degraded" if score >= 60 else "unhealthy",
            "issues": issues,
        }

    async def optimize_pool_settings(self, engine: AsyncEngine) -> Dict[str, Any]:
        """Dynamically optimize pool settings based on current metrics."""
        metrics = await self.get_pool_health_metrics(engine)
        recommendations = []

        pool_info = metrics.get("pool_info", {})
        utilization = pool_info.get("utilization_percent", 0)

        # Dynamic pool size recommendations
        if utilization > 85:
            recommendations.append({
                "type": "pool_expansion",
                "current_utilization": utilization,
                "recommendation": "Consider increasing pool size or max_overflow",
                "urgency": "high" if utilization > 95 else "medium",
            })

        # Connection lifecycle analysis
        avg_checkout_time = self.pool_metrics.get("average_checkout_time", 0)
        if avg_checkout_time > 1.0:  # More than 1 second average
            recommendations.append({
                "type": "performance",
                "average_checkout_time": avg_checkout_time,
                "recommendation": "Long average checkout time - investigate query performance",
                "urgency": "medium",
            })

        # Error rate analysis
        total_connections = self.pool_metrics["connections_created"]
        if total_connections > 0:
            error_rate = self.pool_metrics["connection_errors"] / total_connections
            if error_rate > 0.02:  # More than 2% error rate
                recommendations.append({
                    "type": "reliability",
                    "error_rate": error_rate,
                    "recommendation": "High connection error rate - check network stability",
                    "urgency": "high" if error_rate > 0.05 else "medium",
                })

        return {
            "current_metrics": metrics,
            "recommendations": recommendations,
            "optimization_applied": len(recommendations) == 0,
        }

    @asynccontextmanager
    async def get_monitored_connection(self, engine: AsyncEngine):
        """Get a database connection with enhanced monitoring."""
        start_time = time.time()
        connection_acquired = False

        try:
            async with engine.begin() as conn:
                connection_acquired = True
                acquisition_time = time.time() - start_time
                
                if acquisition_time > 1.0:  # Log slow acquisitions
                    logger.warning(
                        f"Slow connection acquisition: {acquisition_time:.3f}s"
                    )

                yield conn

        except asyncio.TimeoutError:
            self.pool_metrics["checkout_timeouts"] += 1
            logger.error("Connection checkout timeout")
            raise
        except Exception as e:
            if not connection_acquired:
                self.pool_metrics["connection_errors"] += 1
            logger.error(f"Connection error: {e}")
            raise
        finally:
            total_time = time.time() - start_time
            logger.debug(f"Connection operation completed in {total_time:.3f}s")

    async def perform_maintenance(self, engine: AsyncEngine) -> Dict[str, Any]:
        """Perform connection pool maintenance tasks."""
        maintenance_results = {
            "timestamp": datetime.utcnow().isoformat(),
            "tasks_performed": [],
            "metrics_before": await self.get_pool_health_metrics(engine),
        }

        # Clean up old connection lifecycle data
        cutoff_time = datetime.utcnow() - timedelta(hours=1)
        cleaned_connections = 0
        
        for conn_id in list(self.connection_lifecycle.keys()):
            conn_info = self.connection_lifecycle[conn_id]
            if conn_info.get("created_at", datetime.utcnow()) < cutoff_time:
                self.connection_lifecycle.pop(conn_id, None)
                cleaned_connections += 1

        if cleaned_connections > 0:
            maintenance_results["tasks_performed"].append(
                f"Cleaned {cleaned_connections} old connection records"
            )

        # Reset metrics if they get too large
        if self.pool_metrics["checkout_count"] > 1000000:  # 1 million
            self.pool_metrics["total_checkout_time"] = 0.0
            self.pool_metrics["checkout_count"] = 0
            self.pool_metrics["average_checkout_time"] = 0.0
            maintenance_results["tasks_performed"].append("Reset checkout time metrics")

        # Perform health check
        try:
            async with self.get_monitored_connection(engine) as conn:
                await conn.execute(text("SELECT 1"))
            maintenance_results["tasks_performed"].append("Health check passed")
        except Exception as e:
            maintenance_results["tasks_performed"].append(f"Health check failed: {e}")

        maintenance_results["metrics_after"] = await self.get_pool_health_metrics(engine)

        return maintenance_results


# Global production connection pool manager
production_pool_manager = ProductionConnectionPool()

# Export public interface
__all__ = [
    "ProductionConnectionPool",
    "production_pool_manager",
]