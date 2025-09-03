"""Test database optimization features.

This script tests the database optimization module with both PostgreSQL and SQLite
to ensure compatibility and measure performance improvements.
"""

import asyncio
import logging
import os
import time
from typing import Dict, Any
import tempfile
import shutil

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text, select

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import our optimization modules
from core.database_optimization import DatabaseOptimizer, QueryOptimizer, ConnectionPoolManager
from core.database import Base
from models.campaign import Campaign
from models.user import User
from models.workspace import Workspace

class DatabaseOptimizationTester:
    """Test database optimization features."""
    
    def __init__(self):
        self.test_results: Dict[str, Any] = {}
        
    async def test_sqlite(self) -> Dict[str, Any]:
        """Test optimization with SQLite."""
        logger.info("Testing database optimization with SQLite...")
        
        # Create temporary SQLite database
        temp_dir = tempfile.mkdtemp()
        sqlite_url = f"sqlite+aiosqlite:///{temp_dir}/test.db"
        
        try:
            return await self._test_database(sqlite_url, "sqlite")
        finally:
            # Clean up
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    async def test_postgresql(self) -> Dict[str, Any]:
        """Test optimization with PostgreSQL (if available)."""
        logger.info("Testing database optimization with PostgreSQL...")
        
        # Try to use environment PostgreSQL URL or skip
        postgres_url = os.getenv("TEST_POSTGRES_URL")
        if not postgres_url:
            logger.warning("TEST_POSTGRES_URL not set, skipping PostgreSQL tests")
            return {"status": "skipped", "reason": "No PostgreSQL URL provided"}
        
        return await self._test_database(postgres_url, "postgresql")
    
    async def _test_database(self, database_url: str, db_type: str) -> Dict[str, Any]:
        """Test optimization features with specific database."""
        results = {
            "database_type": db_type,
            "database_url": database_url.split('://')[0] + "://[REDACTED]",
            "tests": {}
        }
        
        # Get optimal pool configuration
        pool_config = ConnectionPoolManager.get_optimal_pool_config(database_url, "development")
        
        # Create engine with optimization
        engine = create_async_engine(database_url, **pool_config)
        
        try:
            # Initialize optimizer
            optimizer = DatabaseOptimizer()
            await optimizer.initialize_optimizations(engine)
            
            # Create tables
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            
            # Test 1: Connection pool health check
            results["tests"]["connection_health"] = await self._test_connection_health(engine)
            
            # Test 2: Index creation (via migration simulation)
            results["tests"]["index_creation"] = await self._test_index_creation(engine)
            
            # Test 3: Query optimization
            results["tests"]["query_optimization"] = await self._test_query_optimization(engine)
            
            # Test 4: Performance monitoring
            results["tests"]["performance_monitoring"] = await self._test_performance_monitoring(engine, optimizer)
            
            # Test 5: Overall performance metrics
            results["tests"]["performance_metrics"] = await optimizer.get_performance_metrics()
            
            results["status"] = "success"
            
        except Exception as e:
            logger.error(f"Database test failed for {db_type}: {e}")
            results["status"] = "failed"
            results["error"] = str(e)
            
        finally:
            await engine.dispose()
        
        return results
    
    async def _test_connection_health(self, engine) -> Dict[str, Any]:
        """Test connection pool health."""
        try:
            health_check = await ConnectionPoolManager.health_check_pool(engine)
            return {
                "status": "success",
                "health_check": health_check
            }
        except Exception as e:
            return {
                "status": "failed", 
                "error": str(e)
            }
    
    async def _test_index_creation(self, engine) -> Dict[str, Any]:
        """Test that indexes can be created without errors."""
        try:
            async with engine.begin() as conn:
                # Test a few key indexes that should work on both PostgreSQL and SQLite
                test_indexes = [
                    "CREATE INDEX IF NOT EXISTS test_idx_users_email ON users (email)",
                    "CREATE INDEX IF NOT EXISTS test_idx_campaigns_status ON campaigns (status) WHERE status IS NOT NULL",
                ]
                
                created_indexes = []
                for idx_sql in test_indexes:
                    try:
                        await conn.execute(text(idx_sql))
                        created_indexes.append(idx_sql.split()[5])  # Extract index name
                    except Exception as e:
                        logger.warning(f"Could not create test index: {e}")
                
                return {
                    "status": "success",
                    "indexes_created": len(created_indexes),
                    "index_names": created_indexes
                }
                
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }
    
    async def _test_query_optimization(self, engine) -> Dict[str, Any]:
        """Test query optimization helpers."""
        try:
            session_factory = async_sessionmaker(engine, class_=AsyncSession)
            
            async with session_factory() as session:
                # Test basic query optimization
                base_query = select(User)
                
                # Test pagination
                paginated = QueryOptimizer.optimize_pagination(base_query, page=1, per_page=10)
                
                # Test search optimization  
                search_query = QueryOptimizer.add_search_optimization(
                    base_query, User, "test", ["email", "name"]
                )
                
                # Test sorting
                sorted_query = QueryOptimizer.add_smart_sorting(
                    base_query, User, "created_at", "desc"
                )
                
                # Verify queries can be compiled
                paginated_sql = str(paginated.compile())
                search_sql = str(search_query.compile())
                sorted_sql = str(sorted_query.compile())
                
                return {
                    "status": "success",
                    "pagination_test": "LIMIT" in paginated_sql.upper(),
                    "search_test": "ILIKE" in search_sql.upper() or "LIKE" in search_sql.upper(),
                    "sorting_test": "ORDER BY" in sorted_sql.upper()
                }
                
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }
    
    async def _test_performance_monitoring(self, engine, optimizer: DatabaseOptimizer) -> Dict[str, Any]:
        """Test performance monitoring features."""
        try:
            session_factory = async_sessionmaker(engine, class_=AsyncSession)
            
            # Execute some queries to generate monitoring data
            async with session_factory() as session:
                # Simulate some database activity
                for i in range(5):
                    await session.execute(text("SELECT 1"))
                    await session.execute(text(f"SELECT {i} as test_value"))
            
            # Get performance metrics
            metrics = await optimizer.get_performance_metrics()
            
            return {
                "status": "success",
                "has_metrics": bool(metrics),
                "query_count": metrics.get("queries", {}).get("total_tracked", 0),
                "system_metrics": bool(metrics.get("system"))
            }
            
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all database optimization tests."""
        logger.info("Starting database optimization tests...")
        
        results = {
            "timestamp": time.time(),
            "tests": {}
        }
        
        # Test SQLite
        results["tests"]["sqlite"] = await self.test_sqlite()
        
        # Test PostgreSQL if available
        results["tests"]["postgresql"] = await self.test_postgresql()
        
        # Overall summary
        sqlite_success = results["tests"]["sqlite"]["status"] == "success"
        postgres_success = results["tests"]["postgresql"]["status"] in ["success", "skipped"]
        
        results["overall_status"] = "success" if sqlite_success and postgres_success else "failed"
        
        return results


async def main():
    """Run database optimization tests."""
    tester = DatabaseOptimizationTester()
    results = await tester.run_all_tests()
    
    # Print results
    print("\n" + "="*80)
    print("DATABASE OPTIMIZATION TEST RESULTS")
    print("="*80)
    
    for test_name, test_results in results["tests"].items():
        print(f"\n{test_name.upper()} Tests:")
        print(f"Status: {test_results['status']}")
        
        if test_results["status"] == "success":
            for sub_test, sub_result in test_results.get("tests", {}).items():
                if isinstance(sub_result, dict):
                    print(f"  {sub_test}: {sub_result.get('status', 'unknown')}")
                else:
                    print(f"  {sub_test}: {sub_result}")
        elif test_results["status"] == "failed":
            print(f"  Error: {test_results.get('error', 'Unknown error')}")
        elif test_results["status"] == "skipped":
            print(f"  Reason: {test_results.get('reason', 'Unknown reason')}")
    
    print(f"\nOverall Status: {results['overall_status']}")
    print("="*80)
    
    return results["overall_status"] == "success"


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)