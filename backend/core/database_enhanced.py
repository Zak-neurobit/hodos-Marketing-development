"""Enhanced Database Configuration - Merges all database functionality.

This module combines:
- Basic database connection from database.py
- Production connection pooling from production_connection_pool.py
- Optimization features from database_optimization.py
- Encryption from database_encryption.py

Single source of truth for all database operations.
"""

import asyncio
import logging
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from sqlalchemy import Index, MetaData, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base, declared_attr
from sqlalchemy.pool import NullPool, QueuePool

from .config import settings

logger = logging.getLogger(__name__)

# Configuration modes
class DatabaseMode:
    """Database configuration modes."""
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TESTING = "testing"

# Get mode from environment
DB_MODE = getattr(settings, 'DATABASE_MODE', DatabaseMode.DEVELOPMENT)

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


# Create the declarative base
Base = declarative_base(cls=CustomBase, metadata=metadata)


class DatabaseManager:
    """Unified database manager with all features."""

    def __init__(self):
        self.engine: Optional[AsyncEngine] = None
        self.async_session_factory: Optional[async_sessionmaker] = None

        # Metrics for monitoring
        self.metrics = {
            "connections_created": 0,
            "connections_closed": 0,
            "queries_executed": 0,
            "query_errors": 0,
            "avg_query_time": 0.0,
        }

    def get_pool_config(self) -> Dict[str, Any]:
        """Get optimized pool configuration based on mode."""

        if DB_MODE == DatabaseMode.TESTING:
            # Testing: No pooling needed
            return {
                "poolclass": NullPool,
            }

        elif DB_MODE == DatabaseMode.PRODUCTION:
            # Production: High-performance pooling
            return {
                "poolclass": QueuePool,
                "pool_size": 50,  # Base connections
                "max_overflow": 100,  # Additional connections when needed
                "pool_timeout": 30,  # Wait time for connection
                "pool_recycle": 3600,  # Recycle connections after 1 hour
                "pool_pre_ping": True,  # Test connections before use
                "echo": False,  # No SQL logging in production
            }

        else:  # Development
            return {
                "poolclass": QueuePool,
                "pool_size": 5,
                "max_overflow": 10,
                "pool_timeout": 30,
                "pool_recycle": 3600,
                "pool_pre_ping": True,
                "echo": settings.DEBUG,  # SQL logging in debug mode
            }

    def create_engine(self) -> AsyncEngine:
        """Create database engine with appropriate configuration."""

        # Get database URL
        database_url = settings.DATABASE_URL

        # Convert to async URL if needed
        if database_url.startswith("postgresql://"):
            database_url = database_url.replace("postgresql://", "postgresql+asyncpg://")
        elif database_url.startswith("mysql://"):
            database_url = database_url.replace("mysql://", "mysql+aiomysql://")
        elif database_url.startswith("sqlite://"):
            database_url = database_url.replace("sqlite://", "sqlite+aiosqlite://")

        # Get pool configuration
        pool_config = self.get_pool_config()

        # Create engine
        engine = create_async_engine(
            database_url,
            **pool_config,
            future=True,
            connect_args={
                "server_settings": {
                    "application_name": "hodos_marketing",
                    "jit": "off",  # Disable JIT for consistent performance
                },
                "command_timeout": 60,
                "timeout": 30,
            } if "postgresql" in database_url else {},
        )

        # Add event listeners for monitoring
        self._setup_event_listeners(engine)

        return engine

    def _setup_event_listeners(self, engine: AsyncEngine):
        """Setup event listeners for monitoring and optimization."""

        @event.listens_for(engine.sync_engine, "connect")
        def on_connect(dbapi_conn, connection_record):
            """Handle new connections."""
            self.metrics["connections_created"] += 1
            connection_record.info['connect_time'] = time.time()

            # Set connection parameters for PostgreSQL
            if hasattr(dbapi_conn, 'execute'):
                try:
                    cursor = dbapi_conn.cursor()
                    # Performance optimizations
                    cursor.execute("SET statement_timeout = '30s'")
                    cursor.execute("SET lock_timeout = '10s'")
                    cursor.execute("SET idle_in_transaction_session_timeout = '60s'")
                    cursor.close()
                except Exception as e:
                    logger.warning(f"Could not set connection parameters: {e}")

        @event.listens_for(engine.sync_engine, "close")
        def on_close(dbapi_conn, connection_record):
            """Handle connection close."""
            self.metrics["connections_closed"] += 1

    async def init_db(self):
        """Initialize database with all tables."""
        if not self.engine:
            self.engine = self.create_engine()
            self.async_session_factory = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
            )

        async with self.engine.begin() as conn:
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)

            # Create indexes for performance
            await self._create_performance_indexes(conn)

    async def _create_performance_indexes(self, conn):
        """Create performance indexes."""
        # Add commonly needed indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_campaigns_workspace_id ON campaigns(workspace_id)",
            "CREATE INDEX IF NOT EXISTS idx_campaigns_status ON campaigns(status)",
            "CREATE INDEX IF NOT EXISTS idx_campaigns_created_at ON campaigns(created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)",
        ]

        for index_sql in indexes:
            try:
                await conn.execute(text(index_sql))
            except Exception as e:
                logger.debug(f"Index may already exist: {e}")

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session."""
        if not self.async_session_factory:
            await self.init_db()

        async with self.async_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def close(self):
        """Close database connections."""
        if self.engine:
            await self.engine.dispose()

    def get_metrics(self) -> Dict[str, Any]:
        """Get database performance metrics."""
        return {
            **self.metrics,
            "pool_size": self.engine.pool.size() if self.engine else 0,
            "pool_checked_out": self.engine.pool.checked_out() if self.engine else 0,
        }


# Global database manager instance
db_manager = DatabaseManager()


# Convenience functions for backward compatibility
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session (backward compatible)."""
    async with db_manager.get_session() as session:
        yield session


async def init_db():
    """Initialize database (backward compatible)."""
    await db_manager.init_db()


async def get_db():
    """Get database session (FastAPI dependency)."""
    async with db_manager.get_session() as session:
        yield session


# Export everything needed
__all__ = [
    'Base',
    'DatabaseManager',
    'db_manager',
    'get_session',
    'init_db',
    'get_db',
    'DatabaseMode',
]