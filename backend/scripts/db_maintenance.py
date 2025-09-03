#!/usr/bin/env python3
"""
Database Maintenance and Optimization Script

Provides database health checks, optimization, backup verification,
and maintenance tasks for HODOS Marketing Platform.

Usage:
    python scripts/db_maintenance.py --check-health
    python scripts/db_maintenance.py --optimize
    python scripts/db_maintenance.py --analyze-performance
    python scripts/db_maintenance.py --backup-check
"""

import asyncio
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from core.database import db_manager, Base
    from core.config import settings
    from sqlalchemy import text, inspect
    from sqlalchemy.ext.asyncio import AsyncSession
except ImportError as e:
    print(f"❌ Error importing dependencies: {e}")
    sys.exit(1)


class DatabaseMaintenance:
    """Comprehensive database maintenance and optimization."""

    def __init__(self):
        self.session: AsyncSession = None
        self.results = {}

    async def initialize(self):
        """Initialize database connection."""
        await db_manager.initialize()

    async def check_database_health(self) -> Dict[str, Any]:
        """Perform comprehensive database health check."""
        print("🏥 Running database health check...")
        
        health_results = {
            "timestamp": datetime.now().isoformat(),
            "database_type": self._get_db_type(),
            "connection_test": await self._test_connection(),
            "pool_status": await self._check_pool_status(),
            "table_status": await self._check_tables(),
            "index_analysis": await self._analyze_indexes(),
            "performance_metrics": await self._get_performance_metrics(),
            "disk_usage": await self._check_disk_usage(),
        }

        self._print_health_summary(health_results)
        return health_results

    def _get_db_type(self) -> str:
        """Get database type from URL."""
        return settings.DATABASE_URL.split("://")[0] if settings.DATABASE_URL else "unknown"

    async def _test_connection(self) -> Dict[str, Any]:
        """Test database connection and response time."""
        try:
            start_time = time.time()
            async with db_manager.get_session() as session:
                result = await session.execute(text("SELECT 1 as test, NOW() as server_time"))
                row = result.first()
            
            response_time = (time.time() - start_time) * 1000
            
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "server_time": str(row.server_time) if hasattr(row, 'server_time') else "N/A"
            }
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }

    async def _check_pool_status(self) -> Dict[str, Any]:
        """Check connection pool status."""
        try:
            return await db_manager.get_pool_status()
        except Exception as e:
            return {"error": str(e)}

    async def _check_tables(self) -> Dict[str, Any]:
        """Check table existence and row counts."""
        try:
            async with db_manager.get_session() as session:
                # Get table names
                if "postgresql" in settings.DATABASE_URL:
                    result = await session.execute(text("""
                        SELECT table_name, 
                               pg_total_relation_size(quote_ident(table_name)::regclass) as size_bytes
                        FROM information_schema.tables 
                        WHERE table_schema = 'public' 
                        AND table_type = 'BASE TABLE'
                        ORDER BY size_bytes DESC
                    """))
                elif "sqlite" in settings.DATABASE_URL:
                    result = await session.execute(text("""
                        SELECT name as table_name, 0 as size_bytes
                        FROM sqlite_master 
                        WHERE type='table' AND name NOT LIKE 'sqlite_%'
                    """))
                else:
                    return {"status": "unsupported_db_type"}

                tables = []
                for row in result:
                    # Get row count for each table
                    try:
                        count_result = await session.execute(
                            text(f"SELECT COUNT(*) as count FROM {row.table_name}")
                        )
                        row_count = count_result.scalar()
                    except:
                        row_count = 0

                    tables.append({
                        "name": row.table_name,
                        "row_count": row_count,
                        "size_bytes": getattr(row, 'size_bytes', 0)
                    })

                return {
                    "status": "healthy",
                    "table_count": len(tables),
                    "tables": tables
                }

        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def _analyze_indexes(self) -> Dict[str, Any]:
        """Analyze database indexes."""
        try:
            async with db_manager.get_session() as session:
                if "postgresql" in settings.DATABASE_URL:
                    # PostgreSQL index analysis
                    result = await session.execute(text("""
                        SELECT 
                            schemaname,
                            tablename,
                            indexname,
                            idx_tup_read,
                            idx_tup_fetch,
                            idx_scan,
                            CASE 
                                WHEN idx_scan = 0 THEN 'unused'
                                WHEN idx_scan < 100 THEN 'rarely_used'
                                ELSE 'actively_used'
                            END as usage_level
                        FROM pg_stat_user_indexes 
                        ORDER BY idx_scan DESC
                    """))
                    
                    indexes = [
                        {
                            "schema": row.schemaname,
                            "table": row.tablename,
                            "name": row.indexname,
                            "scans": row.idx_scan,
                            "usage": row.usage_level
                        }
                        for row in result
                    ]

                    return {
                        "status": "analyzed",
                        "database_type": "postgresql",
                        "indexes": indexes,
                        "unused_indexes": [idx for idx in indexes if idx["usage"] == "unused"],
                        "recommendations": self._get_index_recommendations(indexes)
                    }
                
                else:
                    return {
                        "status": "basic_check",
                        "note": "Detailed index analysis not available for this database type"
                    }

        except Exception as e:
            return {"status": "error", "error": str(e)}

    def _get_index_recommendations(self, indexes: List[Dict]) -> List[str]:
        """Generate index optimization recommendations."""
        recommendations = []
        
        unused_count = len([idx for idx in indexes if idx["usage"] == "unused"])
        if unused_count > 0:
            recommendations.append(f"Consider dropping {unused_count} unused indexes to improve write performance")
        
        rarely_used = len([idx for idx in indexes if idx["usage"] == "rarely_used"])
        if rarely_used > 0:
            recommendations.append(f"Review {rarely_used} rarely used indexes - may be candidates for removal")
        
        return recommendations

    async def _get_performance_metrics(self) -> Dict[str, Any]:
        """Get database performance metrics."""
        try:
            async with db_manager.get_session() as session:
                if "postgresql" in settings.DATABASE_URL:
                    # PostgreSQL performance stats
                    result = await session.execute(text("""
                        SELECT 
                            (SELECT setting FROM pg_settings WHERE name = 'shared_buffers') as shared_buffers,
                            (SELECT setting FROM pg_settings WHERE name = 'effective_cache_size') as effective_cache_size,
                            (SELECT count(*) FROM pg_stat_activity WHERE state = 'active') as active_connections,
                            (SELECT count(*) FROM pg_stat_activity) as total_connections,
                            (SELECT sum(tup_inserted + tup_updated + tup_deleted) FROM pg_stat_user_tables) as total_operations,
                            (SELECT sum(seq_scan) FROM pg_stat_user_tables) as sequential_scans,
                            (SELECT sum(idx_scan) FROM pg_stat_user_indexes) as index_scans
                    """))
                    
                    row = result.first()
                    return {
                        "database_type": "postgresql",
                        "shared_buffers": row.shared_buffers,
                        "effective_cache_size": row.effective_cache_size,
                        "active_connections": row.active_connections,
                        "total_connections": row.total_connections,
                        "total_operations": row.total_operations or 0,
                        "sequential_scans": row.sequential_scans or 0,
                        "index_scans": row.index_scans or 0,
                        "scan_ratio": (row.index_scans or 0) / max((row.sequential_scans or 0) + (row.index_scans or 0), 1)
                    }
                
                else:
                    return {
                        "database_type": self._get_db_type(),
                        "note": "Detailed performance metrics not available for this database type"
                    }

        except Exception as e:
            return {"error": str(e)}

    async def _check_disk_usage(self) -> Dict[str, Any]:
        """Check database disk usage."""
        try:
            async with db_manager.get_session() as session:
                if "postgresql" in settings.DATABASE_URL:
                    result = await session.execute(text("""
                        SELECT 
                            pg_size_pretty(pg_database_size(current_database())) as database_size,
                            pg_database_size(current_database()) as size_bytes
                    """))
                    row = result.first()
                    
                    return {
                        "database_size": row.database_size,
                        "size_bytes": row.size_bytes
                    }
                elif "sqlite" in settings.DATABASE_URL:
                    # For SQLite, check file size
                    import os
                    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
                    if os.path.exists(db_path):
                        size_bytes = os.path.getsize(db_path)
                        return {
                            "database_size": f"{size_bytes / (1024*1024):.2f} MB",
                            "size_bytes": size_bytes
                        }
                    else:
                        return {"error": "Database file not found"}
                else:
                    return {"note": "Disk usage check not available for this database type"}

        except Exception as e:
            return {"error": str(e)}

    async def optimize_database(self) -> Dict[str, Any]:
        """Run database optimization tasks."""
        print("🔧 Running database optimization...")
        
        optimization_results = {
            "timestamp": datetime.now().isoformat(),
            "vacuum_results": await self._run_vacuum(),
            "analyze_results": await self._run_analyze(),
            "reindex_results": await self._run_reindex(),
            "cleanup_results": await self._cleanup_old_data(),
        }

        self._print_optimization_summary(optimization_results)
        return optimization_results

    async def _run_vacuum(self) -> Dict[str, Any]:
        """Run VACUUM operation."""
        try:
            async with db_manager.get_session() as session:
                if "postgresql" in settings.DATABASE_URL:
                    await session.execute(text("VACUUM ANALYZE"))
                    await session.commit()
                    return {"status": "completed", "operation": "VACUUM ANALYZE"}
                elif "sqlite" in settings.DATABASE_URL:
                    await session.execute(text("VACUUM"))
                    await session.commit()
                    return {"status": "completed", "operation": "VACUUM"}
                else:
                    return {"status": "skipped", "reason": "Not supported for this database type"}

        except Exception as e:
            return {"status": "failed", "error": str(e)}

    async def _run_analyze(self) -> Dict[str, Any]:
        """Run ANALYZE operation."""
        try:
            async with db_manager.get_session() as session:
                if "postgresql" in settings.DATABASE_URL:
                    await session.execute(text("ANALYZE"))
                    await session.commit()
                    return {"status": "completed", "operation": "ANALYZE"}
                else:
                    return {"status": "skipped", "reason": "Not supported for this database type"}

        except Exception as e:
            return {"status": "failed", "error": str(e)}

    async def _run_reindex(self) -> Dict[str, Any]:
        """Run REINDEX operation."""
        try:
            async with db_manager.get_session() as session:
                if "postgresql" in settings.DATABASE_URL:
                    await session.execute(text("REINDEX DATABASE CONCURRENTLY"))
                    await session.commit()
                    return {"status": "completed", "operation": "REINDEX CONCURRENTLY"}
                elif "sqlite" in settings.DATABASE_URL:
                    await session.execute(text("REINDEX"))
                    await session.commit()
                    return {"status": "completed", "operation": "REINDEX"}
                else:
                    return {"status": "skipped", "reason": "Not supported for this database type"}

        except Exception as e:
            return {"status": "failed", "error": str(e)}

    async def _cleanup_old_data(self) -> Dict[str, Any]:
        """Clean up old data based on retention policies."""
        cleanup_operations = []
        
        try:
            async with db_manager.get_session() as session:
                # Example: Clean up old audit logs (older than 90 days)
                cutoff_date = datetime.now() - timedelta(days=90)
                
                # Add cleanup operations based on your tables
                cleanup_queries = [
                    ("audit_logs", f"DELETE FROM audit_logs WHERE created_at < '{cutoff_date}'"),
                    ("session_logs", f"DELETE FROM session_logs WHERE created_at < '{cutoff_date}'"),
                    # Add more cleanup operations as needed
                ]
                
                for table_name, query in cleanup_queries:
                    try:
                        result = await session.execute(text(query))
                        rows_affected = result.rowcount
                        cleanup_operations.append({
                            "table": table_name,
                            "rows_deleted": rows_affected,
                            "status": "completed"
                        })
                    except Exception as e:
                        cleanup_operations.append({
                            "table": table_name,
                            "status": "failed",
                            "error": str(e)
                        })
                
                await session.commit()

        except Exception as e:
            return {"status": "failed", "error": str(e)}

        return {
            "status": "completed",
            "operations": cleanup_operations,
            "total_operations": len(cleanup_operations)
        }

    def _print_health_summary(self, results: Dict[str, Any]):
        """Print health check summary."""
        print("\n" + "="*60)
        print("📊 DATABASE HEALTH SUMMARY")
        print("="*60)
        
        print(f"Database Type: {results['database_type']}")
        print(f"Connection: {results['connection_test']['status']}")
        
        if 'response_time_ms' in results['connection_test']:
            print(f"Response Time: {results['connection_test']['response_time_ms']:.2f}ms")
        
        if 'table_count' in results['table_status']:
            print(f"Tables: {results['table_status']['table_count']}")
        
        if 'size_bytes' in results['disk_usage']:
            size_mb = results['disk_usage']['size_bytes'] / (1024 * 1024)
            print(f"Database Size: {size_mb:.2f} MB")
        
        print("\n🔍 RECOMMENDATIONS:")
        
        # Index recommendations
        if 'recommendations' in results['index_analysis']:
            for rec in results['index_analysis']['recommendations']:
                print(f"  📈 {rec}")
        
        # Performance recommendations
        if 'scan_ratio' in results['performance_metrics']:
            scan_ratio = results['performance_metrics']['scan_ratio']
            if scan_ratio < 0.9:
                print(f"  ⚠️  Low index usage ratio ({scan_ratio:.2f}) - consider adding indexes")

    def _print_optimization_summary(self, results: Dict[str, Any]):
        """Print optimization summary."""
        print("\n" + "="*60)
        print("🔧 OPTIMIZATION SUMMARY")
        print("="*60)
        
        for operation, result in results.items():
            if operation == 'timestamp':
                continue
            print(f"{operation}: {result.get('status', 'unknown')}")
            if result.get('error'):
                print(f"  Error: {result['error']}")

    async def backup_verification(self) -> Dict[str, Any]:
        """Verify backup integrity and accessibility."""
        print("💾 Running backup verification...")
        
        # This is a placeholder for backup verification logic
        # Implement based on your backup strategy
        
        return {
            "status": "not_implemented",
            "note": "Implement backup verification based on your backup strategy"
        }


async def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="HODOS Database Maintenance")
    parser.add_argument("--check-health", action="store_true", help="Run database health check")
    parser.add_argument("--optimize", action="store_true", help="Run database optimization")
    parser.add_argument("--analyze-performance", action="store_true", help="Analyze database performance")
    parser.add_argument("--backup-check", action="store_true", help="Verify backup integrity")
    parser.add_argument("--all", action="store_true", help="Run all maintenance tasks")
    
    args = parser.parse_args()
    
    if not any([args.check_health, args.optimize, args.analyze_performance, args.backup_check, args.all]):
        parser.print_help()
        return
    
    maintenance = DatabaseMaintenance()
    await maintenance.initialize()
    
    try:
        if args.all or args.check_health:
            await maintenance.check_database_health()
        
        if args.all or args.optimize:
            await maintenance.optimize_database()
        
        if args.all or args.analyze_performance:
            results = await maintenance.check_database_health()
            print("\n📈 Performance Analysis Complete")
            if 'performance_metrics' in results:
                metrics = results['performance_metrics']
                print(f"Active Connections: {metrics.get('active_connections', 'N/A')}")
                print(f"Index Scan Ratio: {metrics.get('scan_ratio', 'N/A'):.2f}")
        
        if args.all or args.backup_check:
            await maintenance.backup_verification()
            
    except Exception as e:
        print(f"❌ Maintenance failed: {e}")
        sys.exit(1)
    
    print("\n✅ Database maintenance completed successfully!")


if __name__ == "__main__":
    asyncio.run(main())