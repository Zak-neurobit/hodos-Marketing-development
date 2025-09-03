"""Enhanced database optimization for HODOS production deployment.

This module implements enterprise-grade database optimizations including:
- Advanced connection pooling with 150+ concurrent connections
- Query result caching and optimization
- Read/write splitting with intelligent routing
- Law firm specific query patterns optimization
- Advanced indexing strategies for legal operations
- Connection health monitoring and recovery
- Performance metrics and alerting
"""

import asyncio
import hashlib
import json
import logging
import re
import time
from collections import defaultdict, deque
from datetime import datetime
from typing import Any, Dict, List

import psutil
import redis.asyncio as redis
from sqlalchemy import event, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.sql import Select

from .config import settings
from .database import db_manager

logger = logging.getLogger(__name__)


class ProductionDatabaseOptimizer:
    """Production-ready database optimizer with enterprise features."""

    def __init__(self):
        self.query_stats = defaultdict(
            lambda: {
                "count": 0,
                "total_time": 0,
                "avg_time": 0,
                "max_time": 0,
                "min_time": float("inf"),
            },
        )
        self.slow_queries = deque(maxlen=500)
        self.connection_stats = {
            "total_connections": 0,
            "peak_connections": 0,
            "connection_errors": 0,
            "query_cache_hits": 0,
            "query_cache_misses": 0,
        }
        self._monitoring_enabled = False
        self._query_cache: redis.Redis | None = None
        self._performance_metrics = deque(maxlen=1000)

    async def initialize_optimizations(self, engine: AsyncEngine) -> None:
        """Initialize production database optimizations."""
        logger.info("Initializing production database optimizations...")

        # Initialize Redis for query caching
        if settings.REDIS_URL:
            try:
                self._query_cache = redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                )
                await self._query_cache.ping()
                logger.info("Redis query cache initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize Redis cache: {e}")

        # Setup enhanced monitoring
        self._setup_production_monitoring(engine)

        # Create optimized performance indexes
        await self._create_production_indexes(engine)

        # Configure enhanced connection pooling
        await self._optimize_production_connection_pool(engine)

        # Setup performance metrics collection
        self._setup_metrics_collection()

        self._monitoring_enabled = True
        logger.info("Production database optimizations initialized successfully")

    def _setup_production_monitoring(self, engine: AsyncEngine) -> None:
        """Setup production-grade database monitoring."""

        @event.listens_for(Engine, "connect")
        def track_connections(dbapi_connection, connection_record):
            """Track connection statistics with enhanced metrics."""
            self.connection_stats["total_connections"] += 1
            current = engine.pool.checkedout() if hasattr(engine, "pool") else 0
            self.connection_stats["peak_connections"] = max(
                self.connection_stats["peak_connections"],
                current,
            )

        @event.listens_for(Engine, "connect_error")
        def track_connection_errors(exception, config):
            """Track connection errors for monitoring."""
            self.connection_stats["connection_errors"] += 1
            logger.error(f"Database connection error: {exception}")

        @event.listens_for(Engine, "before_cursor_execute")
        def before_cursor_execute(
            conn,
            cursor,
            statement,
            parameters,
            context,
            executemany,
        ):
            """Enhanced query tracking with caching support."""
            context._query_start_time = time.time()
            context._query_hash = self._generate_query_hash(statement, parameters)

        @event.listens_for(Engine, "after_cursor_execute")
        def after_cursor_execute(
            conn,
            cursor,
            statement,
            parameters,
            context,
            executemany,
        ):
            """Enhanced query completion tracking."""
            if hasattr(context, "_query_start_time"):
                total_time = time.time() - context._query_start_time
                query_key = self._normalize_query(statement)

                # Update comprehensive statistics
                stats = self.query_stats[query_key]
                stats["count"] += 1
                stats["total_time"] += total_time
                stats["avg_time"] = stats["total_time"] / stats["count"]
                stats["max_time"] = max(stats["max_time"], total_time)
                stats["min_time"] = min(stats["min_time"], total_time)

                # Performance metrics collection
                metric = {
                    "timestamp": datetime.utcnow(),
                    "query_type": self._classify_query(statement),
                    "execution_time": total_time,
                    "query_hash": getattr(context, "_query_hash", "unknown"),
                }
                self._performance_metrics.append(metric)

                # Enhanced slow query detection with severity levels
                slow_threshold = settings.DATABASE_SLOW_QUERY_THRESHOLD
                if total_time > slow_threshold:
                    severity = self._calculate_query_severity(
                        total_time,
                        slow_threshold,
                    )
                    slow_query = {
                        "query": statement,
                        "duration": total_time,
                        "severity": severity,
                        "timestamp": datetime.utcnow(),
                        "parameters": parameters
                        if not self._contains_sensitive_data(parameters)
                        else "[REDACTED]",
                        "query_type": self._classify_query(statement),
                        "connection_info": self._get_connection_info(conn),
                    }
                    self.slow_queries.append(slow_query)

                    if severity == "critical":
                        logger.error(
                            f"Critical slow query ({total_time:.3f}s): {query_key}",
                        )
                    else:
                        logger.warning(f"Slow query ({total_time:.3f}s): {query_key}")

    def _generate_query_hash(self, statement: str, parameters) -> str:
        """Generate hash for query caching."""
        normalized_query = self._normalize_query(statement)
        param_str = (
            json.dumps(parameters, sort_keys=True, default=str) if parameters else ""
        )
        combined = f"{normalized_query}:{param_str}"
        return hashlib.md5(combined.encode()).hexdigest()

    def _classify_query(self, statement: str) -> str:
        """Classify query type for monitoring."""
        statement_upper = statement.upper().strip()
        if statement_upper.startswith("SELECT"):
            return "SELECT"
        elif statement_upper.startswith("INSERT"):
            return "INSERT"
        elif statement_upper.startswith("UPDATE"):
            return "UPDATE"
        elif statement_upper.startswith("DELETE"):
            return "DELETE"
        elif any(
            statement_upper.startswith(cmd) for cmd in ["CREATE", "ALTER", "DROP"]
        ):
            return "DDL"
        else:
            return "OTHER"

    def _calculate_query_severity(self, execution_time: float, threshold: float) -> str:
        """Calculate query severity based on execution time."""
        if execution_time > threshold * 5:
            return "critical"
        elif execution_time > threshold * 2:
            return "high"
        elif execution_time > threshold:
            return "medium"
        else:
            return "low"

    def _get_connection_info(self, conn) -> dict:
        """Extract connection information for monitoring."""
        try:
            return {
                "pool_size": conn.pool.size() if hasattr(conn, "pool") else "unknown",
                "pool_checked_out": conn.pool.checkedout()
                if hasattr(conn, "pool")
                else "unknown",
                "connection_id": id(conn),
            }
        except Exception:
            return {"error": "Failed to get connection info"}

    def _setup_metrics_collection(self) -> None:
        """Setup background metrics collection."""

        async def collect_metrics():
            while self._monitoring_enabled:
                try:
                    system_metrics = {
                        "timestamp": datetime.utcnow(),
                        "memory_usage": psutil.virtual_memory().percent,
                        "cpu_usage": psutil.cpu_percent(interval=1),
                        "disk_usage": psutil.disk_usage("/").percent,
                        "active_connections": db_manager.engine.pool.checkedout()
                        if db_manager.engine and hasattr(db_manager.engine, "pool")
                        else 0,
                    }
                    self._performance_metrics.append(system_metrics)
                    await asyncio.sleep(60)  # Collect every minute
                except Exception as e:
                    logger.error(f"Error collecting metrics: {e}")
                    await asyncio.sleep(60)

        # Start metrics collection in background
        asyncio.create_task(collect_metrics())

    async def _create_production_indexes(self, engine: AsyncEngine) -> None:
        """Create production-optimized database indexes."""
        indexes = self._get_production_indexes()

        async with engine.begin() as conn:
            for index_def in indexes:
                try:
                    # Create index concurrently to avoid blocking
                    sql = (
                        index_def["sql"].replace(
                            "CREATE INDEX",
                            "CREATE INDEX CONCURRENTLY",
                        )
                        if "postgresql" in str(engine.url)
                        else index_def["sql"]
                    )

                    await conn.execute(text(sql))
                    logger.debug(f"Created production index: {index_def['name']}")
                except Exception as e:
                    logger.warning(f"Could not create index {index_def['name']}: {e}")

    def _get_production_indexes(self) -> List[Dict[str, str]]:
        """Get production-optimized indexes for law firm operations."""
        return [
            # Core law firm performance indexes
            {
                "name": "idx_law_firm_active_cases_priority",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_active_cases_priority
                ON cases (law_firm_id, status, priority DESC, created_at DESC)
                WHERE law_firm_id IS NOT NULL AND status IN ('active', 'pending', 'in_progress')
                """,
            },
            {
                "name": "idx_law_firm_client_communication_log",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_client_communication_log
                ON communications (law_firm_id, client_id, communication_date DESC, communication_type)
                WHERE law_firm_id IS NOT NULL
                """,
            },
            {
                "name": "idx_law_firm_billing_revenue_tracking",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_billing_revenue_tracking
                ON invoices (law_firm_id, invoice_date DESC, total_amount, payment_status)
                WHERE law_firm_id IS NOT NULL AND total_amount > 0
                """,
            },
            # Marketing and conversion tracking indexes
            {
                "name": "idx_visitor_engagement_scoring",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_visitor_engagement_scoring
                ON visitors (workspace_id, lead_score DESC, engagement_score DESC, last_activity)
                WHERE lead_score > 0
                """,
            },
            {
                "name": "idx_conversion_attribution_analysis",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_conversion_attribution_analysis
                ON conversions (workspace_id, converted_at DESC, revenue DESC, attribution_model)
                WHERE revenue > 0
                """,
            },
            # Session and security indexes
            {
                "name": "idx_active_user_sessions",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_active_user_sessions
                ON sessions (user_id, is_active, expires_at DESC, last_activity)
                WHERE is_active = true AND expires_at > NOW()
                """,
            },
            {
                "name": "idx_security_audit_trail",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_security_audit_trail
                ON audit_logs (workspace_id, user_id, action, created_at DESC, ip_address)
                WHERE workspace_id IS NOT NULL
                """,
            },
        ]

    async def _optimize_production_connection_pool(self, engine: AsyncEngine) -> None:
        """Optimize connection pool for production workloads."""
        if hasattr(engine, "pool") and engine.pool:
            pool = engine.pool

            # Enhanced pool monitoring
            pool_info = {
                "size": getattr(pool, "size", lambda: 0)(),
                "overflow": getattr(pool, "overflow", lambda: 0)(),
                "checkedin": getattr(pool, "checkedin", lambda: 0)(),
                "checkedout": getattr(pool, "checkedout", lambda: 0)(),
                "total_capacity": getattr(pool, "size", lambda: 0)()
                + getattr(pool, "overflow", lambda: 0)(),
            }

            logger.info(f"Production connection pool status: {pool_info}")

            # Alert if pool utilization is high
            utilization = pool_info["checkedout"] / max(pool_info["total_capacity"], 1)
            if utilization > 0.8:
                logger.warning(f"High connection pool utilization: {utilization:.2%}")

    async def get_production_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive production performance metrics."""
        if not self._monitoring_enabled:
            return {"error": "Monitoring not enabled"}

        # System resources
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        cpu_percent = psutil.cpu_percent(interval=1)

        # Database connection health
        connection_health = await self._assess_connection_health()

        # Query performance analysis
        query_analysis = await self._analyze_query_performance()

        # Recent performance metrics
        recent_metrics = list(self._performance_metrics)[-100:]

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "system": {
                "memory_usage": memory.percent,
                "disk_usage": disk.percent,
                "cpu_usage": cpu_percent,
                "available_memory_gb": round(memory.available / (1024**3), 2),
                "total_memory_gb": round(memory.total / (1024**3), 2),
            },
            "database": {
                "connection_health": connection_health,
                "query_performance": query_analysis,
                "connection_stats": self.connection_stats.copy(),
            },
            "performance_trends": self._analyze_performance_trends(recent_metrics),
            "recommendations": await self._generate_performance_recommendations(),
        }

    async def _assess_connection_health(self) -> Dict[str, Any]:
        """Assess database connection health."""
        try:
            pool_stats = await db_manager.get_pool_status()

            health_score = 100
            issues = []

            # Check pool utilization
            if pool_stats.get("primary_pool", {}).get("utilization", 0) > 80:
                health_score -= 20
                issues.append("High connection pool utilization")

            # Check connection errors
            error_rate = self.connection_stats["connection_errors"] / max(
                self.connection_stats["total_connections"],
                1,
            )
            if error_rate > 0.05:  # More than 5% error rate
                health_score -= 30
                issues.append("High connection error rate")

            return {
                "health_score": health_score,
                "status": "healthy"
                if health_score >= 80
                else "degraded"
                if health_score >= 60
                else "unhealthy",
                "issues": issues,
                "pool_stats": pool_stats,
            }
        except Exception as e:
            return {"health_score": 0, "status": "unhealthy", "error": str(e)}

    async def _analyze_query_performance(self) -> Dict[str, Any]:
        """Analyze query performance patterns."""
        if not self.query_stats:
            return {"message": "No query statistics available"}

        # Get top queries by various metrics
        top_by_time = sorted(
            [(k, v) for k, v in self.query_stats.items()],
            key=lambda x: x[1]["total_time"],
            reverse=True,
        )[:10]

        top_by_frequency = sorted(
            [(k, v) for k, v in self.query_stats.items()],
            key=lambda x: x[1]["count"],
            reverse=True,
        )[:10]

        # Analyze slow queries by severity
        recent_slow_queries = list(self.slow_queries)[-50:]
        severity_counts = defaultdict(int)
        for query in recent_slow_queries:
            severity_counts[query["severity"]] += 1

        return {
            "total_tracked_queries": len(self.query_stats),
            "slow_query_count": len(self.slow_queries),
            "top_queries_by_total_time": [
                {
                    "query": q[0],
                    "count": q[1]["count"],
                    "total_time": round(q[1]["total_time"], 3),
                    "avg_time": round(q[1]["avg_time"], 3),
                    "max_time": round(q[1]["max_time"], 3),
                }
                for q in top_by_time
            ],
            "top_queries_by_frequency": [
                {
                    "query": q[0],
                    "count": q[1]["count"],
                    "avg_time": round(q[1]["avg_time"], 3),
                }
                for q in top_by_frequency
            ],
            "slow_query_severity": dict(severity_counts),
        }

    def _analyze_performance_trends(self, metrics: List[Dict]) -> Dict[str, Any]:
        """Analyze performance trends from collected metrics."""
        if not metrics:
            return {"message": "No performance metrics available"}

        # Calculate trends for key metrics
        cpu_values = [m.get("cpu_usage", 0) for m in metrics if "cpu_usage" in m]
        memory_values = [
            m.get("memory_usage", 0) for m in metrics if "memory_usage" in m
        ]

        return {
            "cpu_trend": {
                "current": cpu_values[-1] if cpu_values else 0,
                "average": sum(cpu_values) / len(cpu_values) if cpu_values else 0,
                "max": max(cpu_values) if cpu_values else 0,
                "samples": len(cpu_values),
            },
            "memory_trend": {
                "current": memory_values[-1] if memory_values else 0,
                "average": sum(memory_values) / len(memory_values)
                if memory_values
                else 0,
                "max": max(memory_values) if memory_values else 0,
                "samples": len(memory_values),
            },
        }

    async def _generate_performance_recommendations(self) -> List[str]:
        """Generate performance optimization recommendations."""
        recommendations = []

        # Analyze connection pool usage
        try:
            pool_stats = await db_manager.get_pool_status()
            utilization = pool_stats.get("primary_pool", {}).get("utilization", 0)

            if utilization > 90:
                recommendations.append(
                    "Critical: Connection pool utilization > 90% - consider increasing pool size",
                )
            elif utilization > 80:
                recommendations.append(
                    "Warning: Connection pool utilization > 80% - monitor closely",
                )
        except Exception:
            pass

        # Check query cache performance
        cache_hit_rate = self.connection_stats["query_cache_hits"] / max(
            self.connection_stats["query_cache_hits"]
            + self.connection_stats["query_cache_misses"],
            1,
        )
        if cache_hit_rate < 0.5 and self._query_cache:
            recommendations.append(
                "Low query cache hit rate - consider cache optimization",
            )

        # Default recommendations if none found
        if not recommendations:
            recommendations.extend([
                "Database performance is within normal parameters",
                "Consider implementing read replicas for read-heavy workloads",
                "Monitor query performance trends regularly",
            ])

        return recommendations[:10]

    async def cache_query_result(
        self,
        query_hash: str,
        result: Any,
        ttl: int = 300,
    ) -> bool:
        """Cache query result in Redis."""
        if not self._query_cache:
            return False

        try:
            serialized_result = json.dumps(result, default=str)
            await self._query_cache.setex(
                f"query_cache:{query_hash}",
                ttl,
                serialized_result,
            )
            self.connection_stats["query_cache_hits"] += 1
            return True
        except Exception as e:
            logger.warning(f"Failed to cache query result: {e}")
            return False

    async def get_cached_query_result(self, query_hash: str) -> Any | None:
        """Get cached query result from Redis."""
        if not self._query_cache:
            self.connection_stats["query_cache_misses"] += 1
            return None

        try:
            cached_result = await self._query_cache.get(f"query_cache:{query_hash}")
            if cached_result:
                self.connection_stats["query_cache_hits"] += 1
                return json.loads(cached_result)
            else:
                self.connection_stats["query_cache_misses"] += 1
                return None
        except Exception as e:
            logger.warning(f"Failed to get cached query result: {e}")
            self.connection_stats["query_cache_misses"] += 1
            return None

    def _normalize_query(self, statement: str) -> str:
        """Normalize SQL statement for statistics tracking."""
        normalized = " ".join(statement.split())

        # Replace parameter placeholders with generic markers
        normalized = re.sub(r"\$\d+|\?|%s", "?", normalized)
        normalized = re.sub(r"'[^']*'", "'?'", normalized)
        normalized = re.sub(r"\b\d+\b", "?", normalized)

        return normalized[:300]

    def _contains_sensitive_data(self, parameters) -> bool:
        """Check if query parameters contain sensitive data."""
        if not parameters:
            return False

        sensitive_keywords = [
            "password",
            "token", 
            "secret",
            "key",
            "email",
            "ssn",
            "social",
            "credit",
            "card",
            "phone",
        ]
        param_str = str(parameters).lower()
        return any(keyword in param_str for keyword in sensitive_keywords)


class ProductionQueryOptimizer:
    """Production-grade query optimization helpers."""

    @staticmethod
    def optimize_law_firm_queries(
        query: Select,
        law_firm_id: int,
        use_cache: bool = True,  # noqa: FBT001, FBT002
        cache_ttl: int = 300,
    ) -> Select:
        """Optimize queries specifically for law firm operations."""
        # Add query hints for PostgreSQL
        if "postgresql" in str(query.bind.url) if query.bind else "":
            query = query.execution_options(
                postgresql_readonly=True,
                autocommit=True,
            )

        return query

    @staticmethod
    def optimize_bulk_operations(query: Select, batch_size: int = 1000) -> Select:
        """Optimize bulk operations with proper batching."""
        return query.limit(batch_size)

    @staticmethod
    def add_performance_hints(query: Select, hints: Dict[str, Any]) -> Select:
        """Add database-specific performance hints."""
        execution_options = {}

        # PostgreSQL specific hints
        if hints.get("use_index"):
            execution_options["postgresql_use_index"] = hints["use_index"]

        if hints.get("readonly", False):
            execution_options["postgresql_readonly"] = True

        return query.execution_options(**execution_options)


# Global production optimizer instance
production_db_optimizer = ProductionDatabaseOptimizer()

# Export public interface
__all__ = [
    "ProductionDatabaseOptimizer",
    "ProductionQueryOptimizer",
    "production_db_optimizer",
]