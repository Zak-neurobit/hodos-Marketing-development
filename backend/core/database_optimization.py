"""Database optimization with indexes, connection pooling, and query optimization.

This module provides advanced database optimization features including:
- Intelligent index management for common query patterns
- Connection pooling with PgBouncer-like behavior
- Query optimization helpers and monitoring
- Database health checks and performance metrics
- Slow query detection and logging
"""

import asyncio
import logging
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union

import psutil
from sqlalchemy import Index, MetaData, event, func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool, QueuePool, StaticPool
from sqlalchemy.sql import Select

from .config import settings
from .database import Base, db_manager

logger = logging.getLogger(__name__)


class DatabaseOptimizer:
    """Advanced database optimization and monitoring."""

    def __init__(self):
        self.query_stats = defaultdict(
            lambda: {"count": 0, "total_time": 0, "avg_time": 0},
        )
        self.slow_queries = []
        self.connection_stats = {"total_connections": 0, "peak_connections": 0}
        self._monitoring_enabled = False

    async def initialize_optimizations(self, engine: AsyncEngine) -> None:
        """Initialize database optimizations."""
        logger.info("Initializing database optimizations...")

        # Setup event listeners for monitoring
        self._setup_monitoring(engine)

        # Create performance indexes
        await self._create_performance_indexes(engine)

        # Configure connection pooling
        await self._optimize_connection_pool(engine)

        self._monitoring_enabled = True
        logger.info("Database optimizations initialized successfully")

    def _setup_monitoring(self, engine: AsyncEngine) -> None:
        """Setup SQLAlchemy event listeners for performance monitoring."""

        @event.listens_for(Engine, "connect")
        def track_connections(dbapi_connection, connection_record):
            """Track connection statistics."""
            self.connection_stats["total_connections"] += 1
            current = engine.pool.checkedout() if hasattr(engine, "pool") else 0
            self.connection_stats["peak_connections"] = max(
                self.connection_stats["peak_connections"], current
            )

        @event.listens_for(Engine, "before_cursor_execute")
        def before_cursor_execute(
            conn,
            cursor,
            statement,
            parameters,
            context,
            executemany,
        ):
            """Track query start time."""
            context._query_start_time = time.time()

        @event.listens_for(Engine, "after_cursor_execute")
        def after_cursor_execute(
            conn,
            cursor,
            statement,
            parameters,
            context,
            executemany,
        ):
            """Track query completion and performance."""
            if hasattr(context, "_query_start_time"):
                total_time = time.time() - context._query_start_time

                # Update query statistics
                query_key = self._normalize_query(statement)
                stats = self.query_stats[query_key]
                stats["count"] += 1
                stats["total_time"] += total_time
                stats["avg_time"] = stats["total_time"] / stats["count"]

                # Log slow queries
                if total_time > settings.get("SLOW_QUERY_THRESHOLD", 1.0):
                    slow_query = {
                        "query": statement,
                        "duration": total_time,
                        "timestamp": datetime.utcnow(),
                        "parameters": parameters
                        if not self._contains_sensitive_data(parameters)
                        else "[REDACTED]",
                    }
                    self.slow_queries.append(slow_query)

                    # Keep only last 100 slow queries
                    if len(self.slow_queries) > 100:
                        self.slow_queries.pop(0)

                    logger.warning(
                        f"Slow query detected ({total_time:.3f}s): {query_key}",
                    )

    def _normalize_query(self, statement: str) -> str:
        """Normalize SQL statement for statistics tracking."""
        # Remove extra whitespace and parameters for grouping
        normalized = " ".join(statement.split())

        # Replace parameter placeholders with generic markers
        import re

        normalized = re.sub(r"\$\d+|\?|%s", "?", normalized)
        normalized = re.sub(r"'[^']*'", "'?'", normalized)
        normalized = re.sub(r"\b\d+\b", "?", normalized)

        return normalized[:200]  # Limit length for storage

    def _contains_sensitive_data(self, parameters) -> bool:
        """Check if query parameters contain sensitive data."""
        if not parameters:
            return False

        sensitive_keywords = ["password", "token", "secret", "key", "email"]
        param_str = str(parameters).lower()
        return any(keyword in param_str for keyword in sensitive_keywords)

    async def _create_performance_indexes(self, engine: AsyncEngine) -> None:
        """Create performance indexes for common query patterns."""
        indexes = self._get_performance_indexes()

        async with engine.begin() as conn:
            for index_def in indexes:
                try:
                    await conn.execute(text(index_def["sql"]))
                    logger.debug(f"Created index: {index_def['name']}")
                except Exception as e:
                    # Index might already exist, log warning but continue
                    logger.warning(f"Could not create index {index_def['name']}: {e}")

    def _get_performance_indexes(self) -> list[Dict[str, str]]:
        """Get list of performance indexes optimized for law firm operations."""
        return [
            # Law Firm Specific Indexes
            {
                "name": "idx_law_firm_cases_status_priority",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_cases_status_priority
                ON cases (law_firm_id, status, priority DESC, created_at DESC)
                WHERE law_firm_id IS NOT NULL
                """,
            },
            {
                "name": "idx_law_firm_clients_active",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_clients_active
                ON clients (law_firm_id, is_active, last_contact_date DESC)
                WHERE law_firm_id IS NOT NULL AND is_active = true
                """,
            },
            {
                "name": "idx_law_firm_documents_case",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_documents_case
                ON documents (case_id, document_type, upload_date DESC)
                WHERE case_id IS NOT NULL
                """,
            },
            {
                "name": "idx_law_firm_billable_hours",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_billable_hours
                ON time_entries (law_firm_id, attorney_id, date DESC, billable_hours)
                WHERE billable_hours > 0
                """,
            },
            {
                "name": "idx_law_firm_marketing_campaigns",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_marketing_campaigns
                ON campaigns (law_firm_id, practice_area, status, created_at DESC)
                WHERE law_firm_id IS NOT NULL
                """,
            },
            {
                "name": "idx_law_firm_leads_conversion",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_leads_conversion
                ON leads (law_firm_id, lead_source, status, created_at DESC)
                WHERE law_firm_id IS NOT NULL
                """,
            },
            {
                "name": "idx_law_firm_appointments_schedule",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_appointments_schedule
                ON appointments (law_firm_id, attorney_id, scheduled_date)
                WHERE scheduled_date >= NOW()
                """,
            },
            # Enhanced Campaign indexes for law firm marketing
            {
                "name": "idx_campaigns_status_created",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_campaigns_status_created
                ON campaigns (status, created_at) 
                WHERE status IS NOT NULL
                """,
            },
            {
                "name": "idx_campaigns_workspace_status",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_campaigns_workspace_status
                ON campaigns (workspace_id, status) 
                WHERE workspace_id IS NOT NULL AND status IS NOT NULL
                """,
            },
            {
                "name": "idx_campaigns_platform_status",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_campaigns_platform_status
                ON campaigns (platform, status) 
                WHERE platform IS NOT NULL AND status IS NOT NULL
                """,
            },
            # Visitor/Lead scoring indexes (for conversion tracking)
            {
                "name": "idx_visitors_score_workspace",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_visitors_score_workspace
                ON visitors (lead_score DESC, workspace_id) 
                WHERE lead_score > 0
                """,
            },
            {
                "name": "idx_visitors_engagement_score",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_visitors_engagement_score
                ON visitors (engagement_score DESC) 
                WHERE engagement_score > 0
                """,
            },
            # Conversion tracking indexes
            {
                "name": "idx_conversions_revenue_date",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_conversions_revenue_date
                ON conversions (converted_at, revenue DESC) 
                WHERE revenue > 0
                """,
            },
            {
                "name": "idx_conversions_workspace_date",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_conversions_workspace_date
                ON conversions (workspace_id, converted_at DESC)
                """,
            },
            # Touchpoint analysis indexes
            {
                "name": "idx_touchpoints_visitor_occurred",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_touchpoints_visitor_occurred
                ON touchpoints (visitor_id, occurred_at DESC)
                """,
            },
            {
                "name": "idx_touchpoints_channel_occurred",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_touchpoints_channel_occurred
                ON touchpoints (channel, occurred_at DESC) 
                WHERE channel IS NOT NULL
                """,
            },
            # User session and authentication indexes
            {
                "name": "idx_sessions_user_active",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_sessions_user_active
                ON sessions (user_id, is_active, expires_at) 
                WHERE is_active = true
                """,
            },
            {
                "name": "idx_sessions_expires_at",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_sessions_expires_at
                ON sessions (expires_at) 
                WHERE expires_at > NOW()
                """,
            },
            # Audit and monitoring indexes
            {
                "name": "idx_audit_logs_workspace_created",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_audit_logs_workspace_created
                ON audit_logs (workspace_id, created_at DESC) 
                WHERE workspace_id IS NOT NULL
                """,
            },
            {
                "name": "idx_audit_logs_user_action",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_audit_logs_user_action
                ON audit_logs (user_id, action, created_at DESC) 
                WHERE user_id IS NOT NULL
                """,
            },
            # Law Firm Business Intelligence Indexes
            {
                "name": "idx_law_firm_revenue_tracking",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_revenue_tracking
                ON invoices (law_firm_id, invoice_date DESC, total_amount)
                WHERE law_firm_id IS NOT NULL AND total_amount > 0
                """,
            },
            {
                "name": "idx_law_firm_client_acquisition",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_client_acquisition
                ON clients (law_firm_id, acquisition_source, created_at DESC)
                WHERE law_firm_id IS NOT NULL
                """,
            },
            {
                "name": "idx_law_firm_case_outcomes",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_law_firm_case_outcomes
                ON cases (law_firm_id, practice_area, outcome, closed_date DESC)
                WHERE outcome IS NOT NULL AND closed_date IS NOT NULL
                """,
            },
            # Performance monitoring indexes
            {
                "name": "idx_webhook_events_status_created",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_webhook_events_status_created
                ON webhook_events (status, created_at DESC) 
                WHERE status IS NOT NULL
                """,
            },
            {
                "name": "idx_platform_integrations_workspace",
                "sql": """
                CREATE INDEX IF NOT EXISTS idx_platform_integrations_workspace
                ON platform_integrations (workspace_id, platform, status) 
                WHERE workspace_id IS NOT NULL
                """,
            },
        ]

    async def _optimize_connection_pool(self, engine: AsyncEngine) -> None:
        """Optimize connection pool settings."""
        if hasattr(engine, "pool") and engine.pool:
            pool = engine.pool

            # Log current pool status
            pool_info = {
                "size": getattr(pool, "size", lambda: 0)(),
                "overflow": getattr(pool, "overflow", lambda: 0)(),
                "checkedin": getattr(pool, "checkedin", lambda: 0)(),
                "checkedout": getattr(pool, "checkedout", lambda: 0)(),
            }
            logger.info(f"Connection pool status: {pool_info}")

    async def get_performance_metrics(self) -> dict[str, Any]:
        """Get comprehensive database performance metrics."""
        if not self._monitoring_enabled:
            return {"error": "Monitoring not enabled"}

        # System resources
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        # Query statistics
        top_queries = sorted(
            [(k, v) for k, v in self.query_stats.items()],
            key=lambda x: x[1]["total_time"],
            reverse=True,
        )[:10]

        # Recent slow queries (last 24 hours)
        cutoff = datetime.utcnow() - timedelta(hours=24)
        recent_slow_queries = [q for q in self.slow_queries if q["timestamp"] > cutoff]

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "system": {
                "memory_usage": memory.percent,
                "disk_usage": disk.percent,
                "cpu_count": psutil.cpu_count(),
            },
            "connections": self.connection_stats.copy(),
            "queries": {
                "total_tracked": len(self.query_stats),
                "slow_queries_24h": len(recent_slow_queries),
                "top_queries_by_time": [
                    {
                        "query": q[0],
                        "count": q[1]["count"],
                        "total_time": q[1]["total_time"],
                        "avg_time": q[1]["avg_time"],
                    }
                    for q in top_queries
                ],
            },
            "recent_slow_queries": recent_slow_queries[-5:],  # Last 5 slow queries
        }

    async def analyze_query_performance(self, query: str | Select) -> Dict[str, Any]:
        """Analyze performance of a specific query."""
        if isinstance(query, Select):
            query_str = str(query.compile(compile_kwargs={"literal_binds": True}))
        else:
            query_str = query

        # Check if we have statistics for this query
        normalized = self._normalize_query(query_str)
        stats = self.query_stats.get(normalized, {})

        # Basic analysis
        analysis = {"query": query_str, "statistics": stats, "recommendations": []}

        # Add recommendations based on query patterns
        if "SELECT * FROM" in query_str.upper():
            analysis["recommendations"].append(
                "Avoid SELECT * - specify only needed columns",
            )

        if "ORDER BY" in query_str.upper() and "LIMIT" not in query_str.upper():
            analysis["recommendations"].append(
                "Consider adding LIMIT to ordered queries",
            )

        if stats and stats.get("avg_time", 0) > 0.5:
            analysis["recommendations"].append(
                "Query is slower than average - consider optimization",
            )

        return analysis

    async def suggest_indexes(self, table_name: str) -> list[Dict[str, str]]:
        """Suggest indexes for a table based on query patterns."""
        suggestions = []

        # Analyze query patterns for the table
        for query, stats in self.query_stats.items():
            if table_name.lower() in query.lower():
                # Simple pattern matching for common scenarios
                if "WHERE" in query.upper():
                    suggestions.append(
                        {
                            "type": "WHERE clause optimization",
                            "suggestion": f"Consider index on columns used in WHERE clauses for {table_name}",
                            "query_pattern": query,
                            "usage_count": stats["count"],
                        },
                    )

                if "ORDER BY" in query.upper():
                    suggestions.append(
                        {
                            "type": "ORDER BY optimization",
                            "suggestion": f"Consider index on columns used in ORDER BY for {table_name}",
                            "query_pattern": query,
                            "usage_count": stats["count"],
                        },
                    )

        return suggestions

    async def cleanup_performance_data(self, days_to_keep: int = 7) -> None:
        """Clean up old performance monitoring data."""
        cutoff = datetime.utcnow() - timedelta(days=days_to_keep)

        # Clean slow queries
        self.slow_queries = [q for q in self.slow_queries if q["timestamp"] > cutoff]

        # Reset connection stats
        self.connection_stats = {"total_connections": 0, "peak_connections": 0}

        logger.info(f"Cleaned up performance data older than {days_to_keep} days")
    
    async def get_law_firm_performance_metrics(self, law_firm_id: int) -> dict[str, Any]:
        """Get performance metrics specific to a law firm."""
        if not self._monitoring_enabled:
            return {"error": "Monitoring not enabled"}
        
        # Analyze law firm specific queries
        law_firm_queries = {
            k: v for k, v in self.query_stats.items()
            if any(keyword in k.lower() for keyword in ['law_firm', 'cases', 'clients', 'attorneys'])
        }
        
        # Get top queries by execution time
        top_queries = sorted(
            [(k, v) for k, v in law_firm_queries.items()],
            key=lambda x: x[1]["total_time"],
            reverse=True,
        )[:5]
        
        return {
            "law_firm_id": law_firm_id,
            "timestamp": datetime.utcnow().isoformat(),
            "law_firm_queries": {
                "total_tracked": len(law_firm_queries),
                "top_queries_by_time": [
                    {
                        "query": q[0],
                        "count": q[1]["count"],
                        "total_time": q[1]["total_time"],
                        "avg_time": q[1]["avg_time"],
                    }
                    for q in top_queries
                ],
            },
            "recommendations": await self._generate_law_firm_recommendations(law_firm_queries),
        }
    
    async def _generate_law_firm_recommendations(self, law_firm_queries: dict) -> list[str]:
        """Generate performance recommendations specific to law firm operations."""
        recommendations = []
        
        for query, stats in law_firm_queries.items():
            avg_time = stats.get("avg_time", 0)
            count = stats.get("count", 0)
            
            # High frequency, slow queries
            if avg_time > 1.0 and count > 100:
                if "clients" in query.lower():
                    recommendations.append(
                        "Consider optimizing client queries - add indexes on law_firm_id + is_active"
                    )
                elif "cases" in query.lower():
                    recommendations.append(
                        "Consider optimizing case queries - add composite indexes on status + priority"
                    )
                elif "documents" in query.lower():
                    recommendations.append(
                        "Consider optimizing document queries - add indexes on case_id + document_type"
                    )
            
            # Very slow queries regardless of frequency
            if avg_time > 5.0:
                recommendations.append(
                    f"Very slow query detected ({avg_time:.2f}s avg) - requires immediate optimization"
                )
        
        # General recommendations for law firm workloads
        if not recommendations:
            recommendations.extend([
                "Consider implementing read replicas for reporting queries",
                "Implement query result caching for frequently accessed data",
                "Consider partitioning large tables by law_firm_id",
            ])
        
        return recommendations[:5]  # Limit to top 5 recommendations


class LawFirmQueryOptimizer:
    """Law firm specific query optimization helpers."""
    
    @staticmethod
    def optimize_case_queries(query: Select, law_firm_id: int) -> Select:
        """Optimize queries for law firm case management."""
        # Add law firm filter early for better index usage
        from sqlalchemy import and_
        
        # Ensure law_firm_id filter is applied first for partition pruning
        if hasattr(query.column_descriptions[0]['type'], 'law_firm_id'):
            query = query.filter(
                query.column_descriptions[0]['type'].law_firm_id == law_firm_id
            )
        
        return query
    
    @staticmethod
    def optimize_client_search(query: Select, law_firm_id: int, search_term: str = None) -> Select:
        """Optimize client search queries for law firms."""
        from sqlalchemy import and_, or_, func
        
        # Start with law firm filter
        query = query.filter(
            query.column_descriptions[0]['type'].law_firm_id == law_firm_id
        )
        
        # Add full-text search if available
        if search_term:
            search_conditions = []
            # Use ILIKE for case-insensitive search with proper indexing
            for field in ['first_name', 'last_name', 'email', 'phone']:
                if hasattr(query.column_descriptions[0]['type'], field):
                    column = getattr(query.column_descriptions[0]['type'], field)
                    search_conditions.append(column.ilike(f'%{search_term}%'))
            
            if search_conditions:
                query = query.filter(or_(*search_conditions))
        
        return query
    
    @staticmethod
    def optimize_billing_queries(query: Select, law_firm_id: int, date_range: tuple = None) -> Select:
        """Optimize billing and time tracking queries."""
        from sqlalchemy import and_
        
        # Law firm filter first
        query = query.filter(
            query.column_descriptions[0]['type'].law_firm_id == law_firm_id
        )
        
        # Add date range filter for better performance
        if date_range and len(date_range) == 2:
            start_date, end_date = date_range
            date_field = getattr(query.column_descriptions[0]['type'], 'date', None)
            if date_field:
                query = query.filter(
                    and_(date_field >= start_date, date_field <= end_date)
                )
        
        return query


class QueryOptimizer:
    """Advanced query optimization helpers."""

    @staticmethod
    def optimize_pagination(query: Select, page: int = 1, per_page: int = 20) -> Select:
        """Add optimized pagination to query."""
        offset = (page - 1) * per_page
        return query.offset(offset).limit(per_page)

    @staticmethod
    def add_search_optimization(
        query: Select, model: Any, search_term: str, fields: list[str]
    ) -> Select:
        """Add optimized search to query using full-text search when possible."""
        if not search_term or not fields:
            return query

        from sqlalchemy import and_, or_

        conditions = []
        search_term = search_term.strip()

        # Handle quoted phrases
        if search_term.startswith('"') and search_term.endswith('"'):
            phrase = search_term[1:-1]
            for field in fields:
                if hasattr(model, field):
                    column = getattr(model, field)
                    conditions.append(column.ilike(f"%{phrase}%"))
        else:
            # Handle individual words (AND logic)
            words = search_term.split()
            for word in words:
                word_conditions = []
                for field in fields:
                    if hasattr(model, field):
                        column = getattr(model, field)
                        word_conditions.append(column.ilike(f"%{word}%"))
                if word_conditions:
                    conditions.append(or_(*word_conditions))

        if conditions:
            query = query.filter(and_(*conditions))

        return query

    @staticmethod
    def add_smart_sorting(
        query: Select,
        model: Any,
        sort_by: str,
        sort_order: str = "asc",
    ) -> Select:
        """Add intelligent sorting with performance considerations."""
        if not sort_by or not hasattr(model, sort_by):
            return query

        column = getattr(model, sort_by)

        # Add null handling for better UX
        if sort_order.lower() == "desc":
            query = query.order_by(column.desc().nulls_last())
        else:
            query = query.order_by(column.asc().nulls_first())

        return query

    @staticmethod
    def add_date_range_filter(
        query: Select,
        model: Any,
        date_field: str,
        start_date: datetime | None = None,
        end_date: Optional[datetime] = None,
    ) -> Select:
        """Add optimized date range filtering."""
        if not hasattr(model, date_field):
            return query

        column = getattr(model, date_field)

        if start_date:
            query = query.filter(column >= start_date)
        if end_date:
            query = query.filter(column <= end_date)

        return query


class ConnectionPoolManager:
    """Advanced connection pool management with PgBouncer-like features."""

    @staticmethod
    def get_optimal_pool_config(
        database_url: str,
        environment: str = "development",
    ) -> Dict[str, Any]:
        """Get optimal connection pool configuration."""
        if "sqlite" in database_url.lower():
            return {"poolclass": NullPool, "connect_args": {"check_same_thread": False}}

        if environment == "production":
            return {
                "poolclass": QueuePool,
                "pool_size": 20,
                "max_overflow": 40,
                "pool_timeout": 30,
                "pool_recycle": 3600,
                "pool_pre_ping": True,
                "connect_args": {
                    "server_settings": {
                        "application_name": "HODOS_Marketing",
                        "jit": "off",  # Disable JIT for consistent performance
                    },
                    "command_timeout": 60,
                    "prepared_statement_cache_size": 0,  # Avoid memory leaks
                },
            }
        else:
            return {
                "poolclass": QueuePool,
                "pool_size": 5,
                "max_overflow": 10,
                "pool_timeout": 30,
                "pool_recycle": 3600,
                "pool_pre_ping": True,
            }

    @staticmethod
    async def health_check_pool(engine: AsyncEngine) -> dict[str, Any]:
        """Perform comprehensive connection pool health check."""
        try:
            # Test basic connection
            async with engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                assert result.scalar() == 1

            # Get pool statistics
            pool_info = {}
            if hasattr(engine, "pool") and engine.pool:
                pool = engine.pool
                pool_info = {
                    "size": getattr(pool, "size", lambda: 0)(),
                    "overflow": getattr(pool, "overflow", lambda: 0)(),
                    "checkedin": getattr(pool, "checkedin", lambda: 0)(),
                    "checkedout": getattr(pool, "checkedout", lambda: 0)(),
                    "invalidated": getattr(pool, "invalidated", lambda: 0)(),
                }

            return {
                "status": "healthy",
                "pool_info": pool_info,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }


# Global optimizer instance
db_optimizer = DatabaseOptimizer()

# Export public interface
__all__ = [
    "ConnectionPoolManager",
    "DatabaseOptimizer",
    "QueryOptimizer",
    "db_optimizer",
]
