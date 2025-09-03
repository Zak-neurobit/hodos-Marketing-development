"""Optimized database configuration with connection pooling and monitoring."""

import logging
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import Index, MetaData, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base, declared_attr
from sqlalchemy.pool import NullPool

from .config import settings

logger = logging.getLogger(__name__)


# Custom naming convention for constraints
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=convention)


class CustomBase:
    """Custom base class with common columns and methods."""

    @declared_attr
    def __tablename__(self):
        """Generate table name from class name."""
        return self.__name__.lower()

    def dict(self):
        """Convert model to dictionary."""
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

    def update(self, **kwargs):
        """Update model attributes."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)


# Create declarative base
Base = declarative_base(cls=CustomBase, metadata=metadata)


class DatabaseManager:
    """Enhanced database connection manager with scaling and monitoring for 100+ law firms."""

    def __init__(self):
        self.engine: AsyncEngine | None = None
        self.read_engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker | None = None
        self.read_session_factory: async_sessionmaker | None = None
        self._initialized = False
        self._connection_retries = {}
        self._circuit_breaker_state = "closed"  # closed, open, half-open
        self._circuit_breaker_failures = 0
        self._circuit_breaker_last_failure = None

    async def initialize(self):
        """Initialize database connection."""
        if self._initialized:
            return

        # Enhanced production configuration for 100+ law firms
        if settings.ENVIRONMENT == "production":
            # Primary database engine with scaled connection pool
            self.engine = create_async_engine(
                settings.DATABASE_URL,
                echo=False,
                pool_size=settings.DATABASE_POOL_SIZE,  # Default: 50
                max_overflow=settings.DATABASE_MAX_OVERFLOW,  # Default: 100
                pool_timeout=settings.DATABASE_POOL_TIMEOUT,  # Default: 20
                pool_recycle=settings.DATABASE_POOL_RECYCLE,  # Default: 1800
                pool_pre_ping=settings.DATABASE_POOL_PRE_PING,
                connect_args={
                    "server_settings": {
                        "application_name": "HODOS_LAW_FIRM_PLATFORM",
                        "jit": "off",  # Disable JIT for consistent performance
                        "shared_preload_libraries": "pg_stat_statements",
                        "log_statement": "none",  # Reduce logging overhead
                        "log_min_duration_statement": str(int(settings.DATABASE_SLOW_QUERY_THRESHOLD * 1000)),
                    },
                    "command_timeout": settings.DATABASE_DOCUMENT_UPLOAD_TIMEOUT,
                    "prepared_statement_cache_size": 0,  # Prevent memory leaks
                    "options": "-c default_transaction_isolation=read_committed",
                },
            )
            
            # Read replica engine if configured
            if settings.DATABASE_READ_URL and settings.DATABASE_READ_SPLIT_ENABLED:
                self.read_engine = create_async_engine(
                    settings.DATABASE_READ_URL,
                    echo=False,
                    pool_size=settings.DATABASE_POOL_SIZE // 2,  # Smaller pool for reads
                    max_overflow=settings.DATABASE_MAX_OVERFLOW // 2,
                    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
                    pool_recycle=settings.DATABASE_POOL_RECYCLE,
                    pool_pre_ping=True,
                    connect_args={
                        "server_settings": {
                            "application_name": "HODOS_LAW_FIRM_READ_REPLICA",
                            "default_transaction_isolation": "read_committed",
                            "transaction_read_only": "on",  # Enforce read-only
                        },
                    },
                )
        # Development configuration
        elif "sqlite" in settings.DATABASE_URL:
            # SQLite configuration
            self.engine = create_async_engine(
                settings.DATABASE_URL,
                echo=settings.DEBUG,
                connect_args={"check_same_thread": False},
                poolclass=NullPool,  # No pooling for SQLite
            )
        else:
            # Development configuration
            pool_size = 5 if "sqlite" not in settings.DATABASE_URL else 1
            self.engine = create_async_engine(
                settings.DATABASE_URL,
                echo=settings.DEBUG,
                pool_size=pool_size,
                max_overflow=10 if pool_size > 1 else 0,
                pool_pre_ping=True,
                pool_recycle=3600,
                connect_args={
                    "server_settings": {
                        "application_name": "HODOS_DEV",
                    } if "postgresql" in settings.DATABASE_URL else {},
                },
            )

        # Create session factories
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
        
        if self.read_engine:
            self.read_session_factory = async_sessionmaker(
                self.read_engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False,
            )

        # Setup event listeners
        self._setup_listeners()

        self._initialized = True
        logger.info("Database initialized successfully")

        # Initialize optimizations
        try:
            from .database_optimization import db_optimizer

            await db_optimizer.initialize_optimizations(self.engine)
        except ImportError:
            logger.warning("Database optimization module not available")
        except Exception as e:
            logger.warning("Failed to initialize database optimizations: %s", e)

    def _setup_listeners(self):
        """Setup SQLAlchemy event listeners for monitoring."""

        @event.listens_for(Engine, "connect")
        def receive_connect(dbapi_conn, connection_record):
            """Log new connections."""
            logger.debug("New database connection established")

        @event.listens_for(Engine, "checkout")
        def receive_checkout(dbapi_conn, connection_record, connection_proxy):
            """Log connection checkouts from pool."""
            logger.debug("Connection checked out from pool")

        if settings.DEBUG:
            # Log slow queries in debug mode
            @event.listens_for(Engine, "before_cursor_execute")
            def before_cursor_execute(
                conn,
                cursor,
                statement,
                parameters,
                context,
                executemany,
            ):
                conn.info.setdefault("query_start_time", []).append(time.time())
                logger.debug(f"Query: {statement}")

            @event.listens_for(Engine, "after_cursor_execute")
            def after_cursor_execute(
                conn,
                cursor,
                statement,
                parameters,
                context,
                executemany,
            ):
                total = time.time() - conn.info["query_start_time"].pop(-1)
                if total > 0.5:  # Log queries taking more than 500ms
                    logger.warning(f"Slow query ({total:.3f}s): {statement}")

    async def create_tables(self):
        """Create all tables with indexes."""
        async with self.engine.begin() as conn:
            # Create tables
            await conn.run_sync(Base.metadata.create_all)

            # Create additional indexes
            await self._create_indexes(conn)

            logger.info("Database tables created successfully")

    async def _create_indexes(self, conn):
        """Create database indexes for optimization."""
        indexes = [
            # User indexes
            Index("idx_users_email", "users", "email"),
            Index("idx_users_created_at", "users", "created_at"),
            # Campaign indexes
            Index("idx_campaigns_workspace_id", "campaigns", "workspace_id"),
            Index("idx_campaigns_status", "campaigns", "status"),
            Index("idx_campaigns_created_at", "campaigns", "created_at"),
            Index("idx_campaigns_platform", "campaigns", "platform"),
            # Analytics indexes
            Index("idx_analytics_campaign_id", "campaign_analytics", "campaign_id"),
            Index("idx_analytics_date", "campaign_analytics", "date"),
            Index(
                "idx_analytics_campaign_date",
                "campaign_analytics",
                "campaign_id",
                "date",
            ),
            # Composite indexes for common queries
            Index(
                "idx_campaigns_workspace_status",
                "campaigns",
                "workspace_id",
                "status",
            ),
            Index(
                "idx_campaigns_workspace_platform",
                "campaigns",
                "workspace_id",
                "platform",
            ),
        ]

        for index in indexes:
            try:
                await conn.run_sync(index.create, checkfirst=True)
                logger.debug(f"Created index: {index.name}")
            except Exception as e:
                logger.warning(f"Failed to create index {index.name}: {e}")

    @asynccontextmanager
    async def get_session(self, read_only: bool = False) -> AsyncGenerator[AsyncSession, None]:
        """Get database session with automatic cleanup and read/write splitting."""
        if not self._initialized:
            await self.initialize()

        # Circuit breaker check
        if not await self._check_circuit_breaker():
            raise ConnectionError("Database circuit breaker is open")

        # Choose appropriate session factory
        session_factory = self._choose_session_factory(read_only)
        
        retry_count = 0
        max_retries = settings.DATABASE_MAX_RETRIES
        
        while retry_count <= max_retries:
            try:
                async with session_factory() as session:
                    try:
                        yield session
                        if not read_only:
                            await session.commit()
                        # Reset circuit breaker on success
                        await self._reset_circuit_breaker()
                        return
                    except Exception as e:
                        if not read_only:
                            await session.rollback()
                        await self._handle_connection_error(e)
                        raise
                    finally:
                        await session.close()
            except Exception as e:
                retry_count += 1
                if retry_count > max_retries:
                    await self._record_circuit_breaker_failure()
                    raise
                
                # Exponential backoff
                import asyncio
                wait_time = settings.DATABASE_RETRY_BACKOFF * (2 ** (retry_count - 1))
                await asyncio.sleep(min(wait_time, 10))  # Cap at 10 seconds
                logger.warning(f"Database connection retry {retry_count}/{max_retries} after {wait_time}s")

    async def close(self):
        """Close database connection."""
        if self.engine:
            await self.engine.dispose()
            self._initialized = False
            logger.info("Database connection closed")

    async def health_check(self) -> bool:
        """Check database health."""
        try:
            async with self.get_session() as session:
                result = await session.execute(text("SELECT 1"))
                return result.scalar() == 1
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    async def get_pool_status(self) -> dict:
        """Get comprehensive connection pool statistics for monitoring."""
        status = {
            "primary_pool": self._get_engine_pool_stats(self.engine),
            "circuit_breaker": {
                "state": self._circuit_breaker_state,
                "failures": self._circuit_breaker_failures,
                "last_failure": self._circuit_breaker_last_failure.isoformat() if self._circuit_breaker_last_failure else None,
            },
            "read_split_enabled": settings.DATABASE_READ_SPLIT_ENABLED,
        }
        
        if self.read_engine:
            status["read_replica_pool"] = self._get_engine_pool_stats(self.read_engine)
            
        return status
    
    def _get_engine_pool_stats(self, engine: AsyncEngine | None) -> dict:
        """Get pool statistics for a specific engine."""
        if not engine or not hasattr(engine.pool, "size"):
            return {"status": "No connection pool"}

        pool = engine.pool
        return {
            "size": pool.size(),
            "overflow": pool.overflow(),
            "total": pool.size() + pool.overflow(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "utilization": round((pool.checkedout() / (pool.size() + pool.overflow())) * 100, 2),
        }
    
    def _choose_session_factory(self, read_only: bool) -> async_sessionmaker:
        """Choose appropriate session factory based on read/write splitting."""
        if (
            read_only 
            and settings.DATABASE_READ_SPLIT_ENABLED 
            and self.read_session_factory
            and self._should_use_read_replica()
        ):
            return self.read_session_factory
        return self.session_factory
    
    def _should_use_read_replica(self) -> bool:
        """Determine if read replica should be used based on configured ratio."""
        import random
        return random.random() < settings.DATABASE_READ_SPLIT_RATIO
    
    async def _check_circuit_breaker(self) -> bool:
        """Check if circuit breaker allows connections."""
        if not settings.DATABASE_CIRCUIT_BREAKER_ENABLED:
            return True
            
        if self._circuit_breaker_state == "closed":
            return True
        elif self._circuit_breaker_state == "open":
            # Check if recovery timeout has passed
            if self._circuit_breaker_last_failure:
                from datetime import datetime, timedelta
                recovery_time = datetime.utcnow() - timedelta(seconds=settings.DATABASE_CIRCUIT_RECOVERY_TIMEOUT)
                if self._circuit_breaker_last_failure < recovery_time:
                    self._circuit_breaker_state = "half-open"
                    logger.info("Circuit breaker moving to half-open state")
                    return True
            return False
        else:  # half-open
            return True
    
    async def _record_circuit_breaker_failure(self) -> None:
        """Record a circuit breaker failure."""
        if not settings.DATABASE_CIRCUIT_BREAKER_ENABLED:
            return
            
        from datetime import datetime
        self._circuit_breaker_failures += 1
        self._circuit_breaker_last_failure = datetime.utcnow()
        
        if self._circuit_breaker_failures >= settings.DATABASE_CIRCUIT_FAILURE_THRESHOLD:
            self._circuit_breaker_state = "open"
            logger.error(f"Circuit breaker opened after {self._circuit_breaker_failures} failures")
    
    async def _reset_circuit_breaker(self) -> None:
        """Reset circuit breaker on successful operation."""
        if self._circuit_breaker_state == "half-open":
            self._circuit_breaker_state = "closed"
            self._circuit_breaker_failures = 0
            logger.info("Circuit breaker reset to closed state")
    
    async def _handle_connection_error(self, error: Exception) -> None:
        """Handle connection errors with intelligent retry logic."""
        error_message = str(error).lower()
        
        # Classify error types for better handling
        if any(keyword in error_message for keyword in ["timeout", "connection", "network"]):
            logger.warning(f"Connection error detected: {error}")
        elif any(keyword in error_message for keyword in ["deadlock", "lock"]):
            logger.warning(f"Database lock error: {error}")
        else:
            logger.error(f"Database error: {error}")
            
        # Update retry statistics
        error_key = type(error).__name__
        if error_key not in self._connection_retries:
            self._connection_retries[error_key] = 0
        self._connection_retries[error_key] += 1
    
    async def get_connection_health(self) -> dict:
        """Get detailed connection health information."""
        health_info = {
            "timestamp": datetime.utcnow().isoformat(),
            "primary_db": await self._check_engine_health(self.engine),
            "circuit_breaker": {
                "enabled": settings.DATABASE_CIRCUIT_BREAKER_ENABLED,
                "state": self._circuit_breaker_state,
                "failures": self._circuit_breaker_failures,
            },
            "retry_statistics": dict(self._connection_retries),
            "configuration": {
                "pool_size": settings.DATABASE_POOL_SIZE,
                "max_overflow": settings.DATABASE_MAX_OVERFLOW,
                "pool_timeout": settings.DATABASE_POOL_TIMEOUT,
                "read_split_enabled": settings.DATABASE_READ_SPLIT_ENABLED,
            },
        }
        
        if self.read_engine:
            health_info["read_replica_db"] = await self._check_engine_health(self.read_engine)
            
        return health_info
    
    async def _check_engine_health(self, engine: AsyncEngine) -> dict:
        """Check health of a specific database engine."""
        try:
            async with engine.begin() as conn:
                # Test basic connectivity
                result = await conn.execute(text("SELECT 1"))
                assert result.scalar() == 1
                
                # Test query performance
                import time
                start_time = time.time()
                await conn.execute(text("SELECT version()"))
                query_time = time.time() - start_time
                
                return {
                    "status": "healthy",
                    "query_time_ms": round(query_time * 1000, 2),
                    "pool_stats": self._get_engine_pool_stats(engine),
                }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "pool_stats": self._get_engine_pool_stats(engine),
            }


# Global database manager instance
db_manager = DatabaseManager()


# Legacy compatibility - maintain existing interface
engine = None
async_session_maker = None


async def init_db():
    """Initialize database (legacy compatibility)."""
    global engine, async_session_maker
    await db_manager.initialize()
    engine = db_manager.engine
    async_session_maker = db_manager.session_factory
    await db_manager.create_tables()


# FastAPI dependencies for database sessions
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency to get database session (read/write)."""
    async with db_manager.get_session() as session:
        yield session

async def get_read_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency to get read-only database session."""
    async with db_manager.get_session(read_only=True) as session:
        yield session


# Alias for backward compatibility
get_session = db_manager.get_session


# Helper functions for common queries
class QueryOptimizer:
    """Query optimization helpers."""

    @staticmethod
    def paginate(query, page: int = 1, per_page: int = 20):
        """Add pagination to query."""
        offset = (page - 1) * per_page
        return query.offset(offset).limit(per_page)

    @staticmethod
    def add_search(query, model, search_term: str, fields: list):
        """Add search functionality to query."""
        if not search_term:
            return query

        from sqlalchemy import or_

        conditions = []
        for field in fields:
            if hasattr(model, field):
                column = getattr(model, field)
                conditions.append(column.ilike(f"%{search_term}%"))

        if conditions:
            query = query.filter(or_(*conditions))

        return query

    @staticmethod
    def add_sorting(query, model, sort_by: str, sort_order: str = "asc"):
        """Add sorting to query."""
        if hasattr(model, sort_by):
            column = getattr(model, sort_by)
            if sort_order.lower() == "desc":
                query = query.order_by(column.desc())
            else:
                query = query.order_by(column.asc())

        return query
