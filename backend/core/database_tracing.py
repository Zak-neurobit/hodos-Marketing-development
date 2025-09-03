"""Database tracing integration with OpenTelemetry.

Provides automatic tracing for SQLAlchemy operations and database queries.
"""

import json
import logging
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from opentelemetry import trace
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.trace.status import Status, StatusCode
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine
from sqlalchemy.pool import Pool

from backend.core.tracing import get_tracer, add_business_context, set_span_attributes

logger = logging.getLogger(__name__)


class DatabaseTracingManager:
    """Manager for database tracing configuration."""
    
    def __init__(self, engine: AsyncEngine):
        self.engine = engine
        self.tracer = get_tracer("hodos.database")
        self._instrumented = False
    
    def setup_instrumentation(self):
        """Set up automatic database instrumentation."""
        if self._instrumented:
            return
        
        try:
            # Instrument SQLAlchemy
            SQLAlchemyInstrumentor().instrument(
                engine=self.engine.sync_engine if hasattr(self.engine, 'sync_engine') else None,
                tracer_provider=trace.get_tracer_provider(),
            )
            
            # Instrument Psycopg2 for PostgreSQL
            Psycopg2Instrumentor().instrument(
                tracer_provider=trace.get_tracer_provider(),
            )
            
            # Set up custom event listeners for enhanced tracing
            self._setup_custom_listeners()
            
            self._instrumented = True
            logger.info("Database tracing instrumentation set up successfully")
            
        except Exception as e:
            logger.error(f"Failed to set up database tracing: {e}")
    
    def _setup_custom_listeners(self):
        """Set up custom SQLAlchemy event listeners for enhanced tracing."""
        
        @event.listens_for(Engine, "before_cursor_execute")
        def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            """Enhanced tracing before query execution."""
            current_span = trace.get_current_span()
            if current_span and current_span.is_recording():
                # Add query details to span
                current_span.set_attribute("db.statement.type", self._get_statement_type(statement))
                current_span.set_attribute("db.statement.tables", self._extract_tables(statement))
                
                # Add query text (truncated for long queries)
                query_text = str(statement).strip()
                if len(query_text) <= 2000:
                    current_span.set_attribute("db.statement", query_text)
                else:
                    current_span.set_attribute("db.statement", query_text[:2000] + "...[TRUNCATED]")
                    current_span.set_attribute("db.statement.length", len(query_text))
                
                # Add parameters if not sensitive
                if parameters and not self._contains_sensitive_data(parameters):
                    try:
                        params_str = json.dumps(parameters, default=str)
                        if len(params_str) <= 500:
                            current_span.set_attribute("db.statement.parameters", params_str)
                    except Exception:
                        pass
                
                # Store start time for duration calculation
                conn.info.setdefault("otel_query_start_time", []).append(time.time())
        
        @event.listens_for(Engine, "after_cursor_execute")
        def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            """Enhanced tracing after query execution."""
            current_span = trace.get_current_span()
            if current_span and current_span.is_recording():
                # Calculate query duration
                start_times = conn.info.get("otel_query_start_time", [])
                if start_times:
                    start_time = start_times.pop(-1)
                    duration_ms = (time.time() - start_time) * 1000
                    current_span.set_attribute("db.query.duration_ms", duration_ms)
                    
                    # Mark slow queries
                    if duration_ms > 1000:  # 1 second
                        current_span.set_attribute("db.query.slow", True)
                    if duration_ms > 5000:  # 5 seconds
                        current_span.set_attribute("db.query.very_slow", True)
                
                # Add result information
                if hasattr(cursor, 'rowcount') and cursor.rowcount >= 0:
                    current_span.set_attribute("db.rows_affected", cursor.rowcount)
        
        @event.listens_for(Pool, "connect")
        def pool_connect(dbapi_conn, connection_record):
            """Track database connections."""
            current_span = trace.get_current_span()
            if current_span and current_span.is_recording():
                current_span.set_attribute("db.connection.new", True)
        
        @event.listens_for(Pool, "checkout")
        def pool_checkout(dbapi_conn, connection_record, connection_proxy):
            """Track connection checkouts from pool."""
            current_span = trace.get_current_span()
            if current_span and current_span.is_recording():
                current_span.set_attribute("db.connection.from_pool", True)
    
    def _get_statement_type(self, statement: str) -> str:
        """Extract SQL statement type (SELECT, INSERT, UPDATE, etc.)."""
        statement_str = str(statement).strip().upper()
        
        if statement_str.startswith("SELECT"):
            return "SELECT"
        elif statement_str.startswith("INSERT"):
            return "INSERT"
        elif statement_str.startswith("UPDATE"):
            return "UPDATE"
        elif statement_str.startswith("DELETE"):
            return "DELETE"
        elif statement_str.startswith("CREATE"):
            return "CREATE"
        elif statement_str.startswith("ALTER"):
            return "ALTER"
        elif statement_str.startswith("DROP"):
            return "DROP"
        else:
            return "OTHER"
    
    def _extract_tables(self, statement: str) -> str:
        """Extract table names from SQL statement (basic implementation)."""
        try:
            statement_str = str(statement).upper()
            tables = []
            
            # Simple regex-like extraction (could be enhanced with actual SQL parser)
            keywords = ["FROM", "JOIN", "UPDATE", "INSERT INTO", "DELETE FROM"]
            
            for keyword in keywords:
                if keyword in statement_str:
                    parts = statement_str.split(keyword)
                    if len(parts) > 1:
                        # Get the next word after the keyword
                        next_part = parts[1].strip().split()[0]
                        if next_part and not next_part.startswith("("):
                            # Clean table name (remove schema prefix if present)
                            table_name = next_part.split(".")[-1].strip('"').strip("'")
                            if table_name not in tables:
                                tables.append(table_name)
            
            return ", ".join(tables) if tables else "unknown"
        
        except Exception:
            return "unknown"
    
    def _contains_sensitive_data(self, parameters: Any) -> bool:
        """Check if parameters contain sensitive data that shouldn't be logged."""
        if not parameters:
            return False
        
        sensitive_keywords = [
            "password", "passwd", "pwd", "secret", "token", "key", "api_key",
            "access_token", "refresh_token", "auth", "authorization", "credit_card",
            "ssn", "social_security", "bank_account"
        ]
        
        params_str = json.dumps(parameters, default=str).lower()
        return any(keyword in params_str for keyword in sensitive_keywords)


@asynccontextmanager
async def traced_database_session(
    session_factory,
    business_context: Optional[Dict[str, str]] = None,
    operation_name: str = "database_operation"
):
    """Context manager for traced database sessions.
    
    Args:
        session_factory: SQLAlchemy session factory
        business_context: Business context to add to traces
        operation_name: Name of the database operation
    """
    tracer = get_tracer("hodos.database.session")
    
    with tracer.start_as_current_span(f"db.session.{operation_name}") as span:
        try:
            # Set database attributes
            span.set_attribute("db.operation.name", operation_name)
            span.set_attribute("db.connection_string.database", "hodos_marketing")
            
            # Add business context if provided
            if business_context:
                add_business_context(
                    span,
                    user_id=business_context.get("user_id"),
                    campaign_id=business_context.get("campaign_id"),
                    platform=business_context.get("platform"),
                    organization_id=business_context.get("organization_id"),
                )
            
            # Create and yield session
            async with session_factory() as session:
                try:
                    yield session
                    
                    # Mark transaction as successful
                    span.set_attribute("db.transaction.committed", True)
                    span.set_status(Status(StatusCode.OK))
                    
                except Exception as e:
                    # Mark transaction as failed and rollback
                    span.set_attribute("db.transaction.rolled_back", True)
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    
                    await session.rollback()
                    raise
        
        except Exception as e:
            span.record_exception(e)
            span.set_status(Status(StatusCode.ERROR, str(e)))
            raise


class TracedAsyncSession:
    """Wrapper for AsyncSession with automatic tracing."""
    
    def __init__(self, session: AsyncSession, business_context: Optional[Dict[str, str]] = None):
        self.session = session
        self.business_context = business_context or {}
        self.tracer = get_tracer("hodos.database.operations")
    
    async def execute(self, statement, parameters=None, **kwargs):
        """Traced execute method."""
        with self.tracer.start_as_current_span("db.execute") as span:
            try:
                # Add context
                if self.business_context:
                    add_business_context(span, **self.business_context)
                
                span.set_attribute("db.operation", "execute")
                
                # Execute query
                result = await self.session.execute(statement, parameters, **kwargs)
                
                span.set_status(Status(StatusCode.OK))
                return result
            
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    async def commit(self):
        """Traced commit method."""
        with self.tracer.start_as_current_span("db.commit") as span:
            try:
                if self.business_context:
                    add_business_context(span, **self.business_context)
                
                span.set_attribute("db.operation", "commit")
                
                await self.session.commit()
                
                span.set_status(Status(StatusCode.OK))
            
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    async def rollback(self):
        """Traced rollback method."""
        with self.tracer.start_as_current_span("db.rollback") as span:
            try:
                if self.business_context:
                    add_business_context(span, **self.business_context)
                
                span.set_attribute("db.operation", "rollback")
                
                await self.session.rollback()
                
                span.set_status(Status(StatusCode.OK))
            
            except Exception as e:
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise
    
    def __getattr__(self, name):
        """Delegate other attributes to the wrapped session."""
        return getattr(self.session, name)


def trace_database_query(
    operation_name: str,
    business_context: Optional[Dict[str, str]] = None
):
    """Decorator to trace database queries.
    
    Args:
        operation_name: Name of the database operation
        business_context: Business context to add to traces
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            tracer = get_tracer("hodos.database.queries")
            
            with tracer.start_as_current_span(f"db.query.{operation_name}") as span:
                try:
                    # Set operation attributes
                    span.set_attribute("db.operation.name", operation_name)
                    span.set_attribute("db.operation.function", func.__name__)
                    
                    # Add business context
                    if business_context:
                        add_business_context(span, **business_context)
                    
                    # Execute function
                    start_time = time.time()
                    result = await func(*args, **kwargs)
                    duration_ms = (time.time() - start_time) * 1000
                    
                    # Add performance metrics
                    span.set_attribute("db.operation.duration_ms", duration_ms)
                    
                    if duration_ms > 1000:
                        span.set_attribute("db.operation.slow", True)
                    
                    span.set_status(Status(StatusCode.OK))
                    return result
                
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise
        
        return wrapper
    return decorator


def get_database_health_metrics(engine: AsyncEngine) -> Dict[str, Any]:
    """Get database health metrics for monitoring."""
    pool = engine.pool
    
    return {
        "pool_size": pool.size(),
        "checked_in": pool.checkedin(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "invalid": pool.invalid(),
    }