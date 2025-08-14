"""Optimized database configuration with connection pooling and monitoring.
"""

import logging
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import Index, MetaData, event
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
    def __tablename__(cls):
        """Generate table name from class name."""
        return cls.__name__.lower()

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
    """Database connection manager with monitoring."""

    def __init__(self):
        self.engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker | None = None
        self._initialized = False

    async def initialize(self):
        """Initialize database connection."""
        if self._initialized:
            return

        # Configure engine based on environment
        if hasattr(settings, "is_production") and settings.is_production:
            # Production configuration with connection pooling
            pool_size = getattr(settings, "DATABASE_POOL_SIZE", 20)
            max_overflow = getattr(settings, "DATABASE_MAX_OVERFLOW", 40)
            pool_timeout = getattr(settings, "DATABASE_POOL_TIMEOUT", 30)
            pool_recycle = getattr(settings, "DATABASE_POOL_RECYCLE", 3600)

            self.engine = create_async_engine(
                settings.DATABASE_URL,
                echo=False,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_timeout=pool_timeout,
                pool_recycle=pool_recycle,
                pool_pre_ping=True,  # Verify connections before use
                connect_args={
                    "server_settings": {
                        "application_name": getattr(settings, "APP_NAME", "HODOS"),
                        "jit": "off",
                    },
                    "command_timeout": 60,
                    "prepared_statement_cache_size": 0,  # Disable to prevent memory leaks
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
            # PostgreSQL development
            self.engine = create_async_engine(
                settings.DATABASE_URL,
                echo=settings.DEBUG,
                pool_size=5,
                max_overflow=10,
                pool_pre_ping=True,
                pool_recycle=3600,
            )

        # Create session factory
        self.session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        # Setup event listeners
        self._setup_listeners()

        self._initialized = True
        logger.info("Database initialized successfully")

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
            def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
                conn.info.setdefault("query_start_time", []).append(time.time())
                logger.debug(f"Query: {statement}")

            @event.listens_for(Engine, "after_cursor_execute")
            def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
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
            Index("idx_analytics_campaign_date", "campaign_analytics", "campaign_id", "date"),

            # Composite indexes for common queries
            Index("idx_campaigns_workspace_status", "campaigns", "workspace_id", "status"),
            Index("idx_campaigns_workspace_platform", "campaigns", "workspace_id", "platform"),
        ]

        for index in indexes:
            try:
                await conn.run_sync(index.create, checkfirst=True)
                logger.debug(f"Created index: {index.name}")
            except Exception as e:
                logger.warning(f"Failed to create index {index.name}: {e}")

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session with automatic cleanup."""
        if not self._initialized:
            await self.initialize()

        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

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
                result = await session.execute("SELECT 1")
                return result.scalar() == 1
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    async def get_pool_status(self) -> dict:
        """Get connection pool statistics."""
        if not self.engine or not hasattr(self.engine.pool, "size"):
            return {"status": "No connection pool"}

        pool = self.engine.pool
        return {
            "size": pool.size(),
            "overflow": pool.overflow(),
            "total": pool.size() + pool.overflow(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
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


# Dependency to get database session
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency to get database session."""
    async with db_manager.get_session() as session:
        yield session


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
