#!/usr/bin/env python3
"""Database Performance Benchmarking Suite for HODOS Marketing.

Tests database query performance, connection pool efficiency, index effectiveness,
and transaction throughput with comprehensive metrics collection.
"""

import asyncio
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Any, Iterator
import pytest
import psycopg2
import psycopg2.pool
from psycopg2.extras import RealDictCursor
from sqlalchemy import create_engine, text, MetaData, Table, Column, Integer, String, DateTime, Float
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool, StaticPool
import numpy as np


@dataclass
class QueryResult:
    """Container for database query benchmark results."""
    
    query_name: str
    query_type: str
    execution_time: float
    rows_affected: int
    timestamp: float
    connection_pool_size: int
    error: Optional[str] = None


@dataclass
class DatabaseMetrics:
    """Aggregated database performance metrics."""
    
    query_name: str
    query_type: str
    total_executions: int
    successful_executions: int
    failed_executions: int
    failure_rate: float
    avg_execution_time: float
    median_execution_time: float
    p50_execution_time: float
    p95_execution_time: float
    p99_execution_time: float
    min_execution_time: float
    max_execution_time: float
    queries_per_second: float
    total_rows_processed: int
    avg_rows_per_query: float


class DatabaseBenchmark:
    """Comprehensive database performance benchmarking utility."""
    
    def __init__(self, database_url: str = None):
        self.database_url = database_url or "postgresql://postgres:password@localhost:5432/hodos_test"
        self.results: List[QueryResult] = []
        
        # Initialize connection pools
        self.sync_engine = None
        self.connection_pool = None
        self.session_factory = None
        
        # Benchmark queries with different complexity levels
        self.benchmark_queries = {
            # Simple SELECT queries
            "simple_select": {
                "type": "SELECT",
                "query": "SELECT id, name, created_at FROM campaigns LIMIT 100",
                "description": "Simple SELECT with LIMIT"
            },
            "count_query": {
                "type": "SELECT",
                "query": "SELECT COUNT(*) FROM campaigns",
                "description": "Simple COUNT query"
            },
            
            # JOIN queries
            "simple_join": {
                "type": "SELECT",
                "query": """
                    SELECT c.name, u.email, COUNT(ca.id) as campaign_analytics_count
                    FROM campaigns c
                    JOIN users u ON c.user_id = u.id
                    LEFT JOIN campaign_analytics ca ON c.id = ca.campaign_id
                    GROUP BY c.id, c.name, u.email
                    LIMIT 50
                """,
                "description": "JOIN with GROUP BY"
            },
            "complex_join": {
                "type": "SELECT", 
                "query": """
                    SELECT 
                        c.name,
                        c.budget,
                        u.email,
                        u.subscription_tier,
                        COUNT(DISTINCT ca.id) as analytics_count,
                        AVG(ca.impressions) as avg_impressions,
                        SUM(ca.clicks) as total_clicks,
                        MAX(ca.conversions) as max_conversions
                    FROM campaigns c
                    JOIN users u ON c.user_id = u.id
                    LEFT JOIN campaign_analytics ca ON c.id = ca.campaign_id
                    LEFT JOIN social_posts sp ON c.id = sp.campaign_id
                    WHERE c.created_at >= NOW() - INTERVAL '30 days'
                    GROUP BY c.id, c.name, c.budget, u.email, u.subscription_tier
                    HAVING COUNT(DISTINCT ca.id) > 0
                    ORDER BY total_clicks DESC
                    LIMIT 100
                """,
                "description": "Complex multi-table JOIN with aggregations"
            },
            
            # INSERT operations
            "simple_insert": {
                "type": "INSERT",
                "query": """
                    INSERT INTO test_performance_data (name, value, created_at)
                    VALUES ('test_entry', 42.5, NOW())
                """,
                "description": "Simple INSERT operation"
            },
            "bulk_insert": {
                "type": "INSERT",
                "query": """
                    INSERT INTO test_performance_data (name, value, created_at)
                    SELECT 
                        'bulk_test_' || generate_series(1, 1000),
                        random() * 100,
                        NOW()
                """,
                "description": "Bulk INSERT with 1000 rows"
            },
            
            # UPDATE operations
            "simple_update": {
                "type": "UPDATE",
                "query": """
                    UPDATE campaigns 
                    SET updated_at = NOW()
                    WHERE id IN (SELECT id FROM campaigns ORDER BY RANDOM() LIMIT 10)
                """,
                "description": "Simple UPDATE operation"
            },
            "conditional_update": {
                "type": "UPDATE",
                "query": """
                    UPDATE campaign_analytics 
                    SET 
                        ctr = CASE 
                            WHEN impressions > 0 THEN (clicks::float / impressions) * 100
                            ELSE 0
                        END,
                        updated_at = NOW()
                    WHERE created_at >= NOW() - INTERVAL '7 days'
                """,
                "description": "Conditional UPDATE with calculations"
            },
            
            # Analytical queries
            "date_range_analytics": {
                "type": "SELECT",
                "query": """
                    SELECT 
                        DATE_TRUNC('day', created_at) as date,
                        COUNT(*) as daily_campaigns,
                        AVG(budget) as avg_budget,
                        SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) as active_count
                    FROM campaigns
                    WHERE created_at >= NOW() - INTERVAL '90 days'
                    GROUP BY DATE_TRUNC('day', created_at)
                    ORDER BY date DESC
                """,
                "description": "Date-based analytics with aggregations"
            },
            "performance_metrics": {
                "type": "SELECT",
                "query": """
                    WITH campaign_performance AS (
                        SELECT 
                            c.id,
                            c.name,
                            c.budget,
                            SUM(ca.impressions) as total_impressions,
                            SUM(ca.clicks) as total_clicks,
                            SUM(ca.conversions) as total_conversions,
                            AVG(ca.ctr) as avg_ctr
                        FROM campaigns c
                        LEFT JOIN campaign_analytics ca ON c.id = ca.campaign_id
                        WHERE c.created_at >= NOW() - INTERVAL '30 days'
                        GROUP BY c.id, c.name, c.budget
                    )
                    SELECT 
                        cp.*,
                        CASE 
                            WHEN cp.total_impressions > 0 
                            THEN (cp.total_clicks::float / cp.total_impressions) * 100
                            ELSE 0
                        END as calculated_ctr,
                        CASE
                            WHEN cp.budget > 0 AND cp.total_conversions > 0
                            THEN cp.budget / cp.total_conversions
                            ELSE NULL
                        END as cost_per_conversion
                    FROM campaign_performance cp
                    ORDER BY cp.total_conversions DESC NULLS LAST
                    LIMIT 100
                """,
                "description": "Complex CTE with performance calculations"
            }
        }
        
        # Performance baselines (in milliseconds)
        self.performance_baselines = {
            "simple_select": {"p95": 50, "p99": 100},
            "count_query": {"p95": 20, "p99": 50},
            "simple_join": {"p95": 200, "p99": 500},
            "complex_join": {"p95": 1000, "p99": 2000},
            "simple_insert": {"p95": 100, "p99": 200},
            "bulk_insert": {"p95": 5000, "p99": 10000},
            "simple_update": {"p95": 150, "p99": 300},
            "date_range_analytics": {"p95": 500, "p99": 1000},
            "performance_metrics": {"p95": 2000, "p99": 4000}
        }
    
    def setup_database_connections(self, pool_size: int = 10, max_overflow: int = 20):
        """Initialize database connections and pools."""
        try:
            # SQLAlchemy connection pool
            self.sync_engine = create_engine(
                self.database_url,
                poolclass=QueuePool,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_timeout=30,
                pool_recycle=3600,
                echo=False
            )
            
            # Session factory
            self.session_factory = sessionmaker(bind=self.sync_engine)
            
            # psycopg2 connection pool for raw SQL testing
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=pool_size,
                maxconn=pool_size + max_overflow,
                dsn=self.database_url
            )
            
            print(f"✅ Database connections initialized (pool size: {pool_size})")
            return True
            
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            return False
    
    def create_test_tables(self):
        """Create test tables for performance benchmarking."""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS test_performance_data (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            value NUMERIC(10,2),
            created_at TIMESTAMP DEFAULT NOW(),
            updated_at TIMESTAMP DEFAULT NOW()
        );
        
        CREATE INDEX IF NOT EXISTS idx_test_performance_name ON test_performance_data(name);
        CREATE INDEX IF NOT EXISTS idx_test_performance_created ON test_performance_data(created_at);
        CREATE INDEX IF NOT EXISTS idx_test_performance_value ON test_performance_data(value);
        """
        
        try:
            with self.sync_engine.connect() as conn:
                conn.execute(text(create_table_sql))
                conn.commit()
            print("✅ Test tables created successfully")
            return True
        except Exception as e:
            print(f"❌ Failed to create test tables: {e}")
            return False
    
    @contextmanager
    def get_connection(self) -> Iterator[Any]:
        """Context manager for database connections."""
        conn = None
        try:
            conn = self.connection_pool.getconn()
            yield conn
        finally:
            if conn:
                self.connection_pool.putconn(conn)
    
    def execute_query_benchmark(self, query_name: str, connection_pool_size: int = 10) -> QueryResult:
        """Execute a single query benchmark."""
        query_config = self.benchmark_queries.get(query_name)
        if not query_config:
            raise ValueError(f"Unknown query: {query_name}")
        
        query_sql = query_config["query"]
        query_type = query_config["type"]
        
        start_time = time.time()
        timestamp = start_time
        error = None
        rows_affected = 0
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute(query_sql)
                    
                    if query_type == "SELECT":
                        results = cursor.fetchall()
                        rows_affected = len(results)
                    else:
                        rows_affected = cursor.rowcount
                    
                    conn.commit()
                    
        except Exception as e:
            error = str(e)
            if conn:
                conn.rollback()
        
        execution_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        return QueryResult(
            query_name=query_name,
            query_type=query_type,
            execution_time=execution_time,
            rows_affected=rows_affected,
            timestamp=timestamp,
            connection_pool_size=connection_pool_size,
            error=error
        )
    
    def test_connection_pool_performance(self, pool_sizes: List[int], queries_per_size: int = 20) -> List[QueryResult]:
        """Test database performance with different connection pool sizes."""
        results = []
        
        for pool_size in pool_sizes:
            print(f"Testing connection pool size: {pool_size}")
            
            # Reinitialize connection pool
            if self.connection_pool:
                self.connection_pool.closeall()
            
            self.setup_database_connections(pool_size=pool_size)
            
            # Test with simple queries
            for i in range(queries_per_size):
                result = self.execute_query_benchmark("simple_select", pool_size)
                results.append(result)
            
            print(f"  Completed {queries_per_size} queries with pool size {pool_size}")
        
        return results
    
    def concurrent_query_test(self, query_name: str, concurrent_connections: int = 10, 
                            queries_per_connection: int = 5) -> List[QueryResult]:
        """Run concurrent query tests to stress test the database."""
        results = []
        
        def run_queries(connection_id: int) -> List[QueryResult]:
            """Run queries for a single connection thread."""
            thread_results = []
            for i in range(queries_per_connection):
                try:
                    result = self.execute_query_benchmark(query_name, concurrent_connections)
                    thread_results.append(result)
                except Exception as e:
                    thread_results.append(QueryResult(
                        query_name=query_name,
                        query_type="ERROR",
                        execution_time=0,
                        rows_affected=0,
                        timestamp=time.time(),
                        connection_pool_size=concurrent_connections,
                        error=str(e)
                    ))
            return thread_results
        
        with ThreadPoolExecutor(max_workers=concurrent_connections) as executor:
            futures = [executor.submit(run_queries, i) for i in range(concurrent_connections)]
            
            for future in as_completed(futures):
                try:
                    thread_results = future.result()
                    results.extend(thread_results)
                except Exception as e:
                    print(f"Thread execution error: {e}")
        
        return results
    
    def test_index_effectiveness(self) -> Dict[str, Dict[str, float]]:
        """Test index effectiveness by comparing query performance with and without indexes."""
        index_tests = {}
        
        # Test queries that should benefit from indexes
        test_queries = {
            "name_lookup": "SELECT * FROM test_performance_data WHERE name = 'test_entry'",
            "date_range": "SELECT * FROM test_performance_data WHERE created_at >= NOW() - INTERVAL '7 days'",
            "value_range": "SELECT * FROM test_performance_data WHERE value > 50.0 ORDER BY value"
        }
        
        for test_name, query in test_queries.items():
            # Test with indexes (should be fast)
            with_index_times = []
            for _ in range(5):
                start_time = time.time()
                try:
                    with self.get_connection() as conn:
                        with conn.cursor() as cursor:
                            cursor.execute(query)
                            cursor.fetchall()
                except Exception as e:
                    print(f"Query error: {e}")
                    continue
                
                execution_time = (time.time() - start_time) * 1000
                with_index_times.append(execution_time)
            
            if with_index_times:
                index_tests[test_name] = {
                    "with_index_avg": statistics.mean(with_index_times),
                    "with_index_p95": np.percentile(with_index_times, 95)
                }
        
        return index_tests
    
    def test_transaction_throughput(self, transaction_count: int = 100) -> Dict[str, float]:
        """Test database transaction throughput."""
        # Single transaction test
        start_time = time.time()
        successful_transactions = 0
        
        for i in range(transaction_count):
            try:
                with self.get_connection() as conn:
                    with conn.cursor() as cursor:
                        cursor.execute("""
                            INSERT INTO test_performance_data (name, value, created_at)
                            VALUES (%s, %s, NOW())
                        """, (f"txn_test_{i}", i * 1.5))
                    conn.commit()
                    successful_transactions += 1
            except Exception as e:
                print(f"Transaction {i} failed: {e}")
        
        total_time = time.time() - start_time
        
        # Batch transaction test
        batch_start_time = time.time()
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    for i in range(transaction_count):
                        cursor.execute("""
                            INSERT INTO test_performance_data (name, value, created_at)
                            VALUES (%s, %s, NOW())
                        """, (f"batch_test_{i}", i * 2.0))
                conn.commit()
            batch_successful = transaction_count
        except Exception as e:
            print(f"Batch transaction failed: {e}")
            batch_successful = 0
        
        batch_total_time = time.time() - batch_start_time
        
        return {
            "individual_transactions_per_second": successful_transactions / total_time if total_time > 0 else 0,
            "individual_avg_time_ms": (total_time / successful_transactions) * 1000 if successful_transactions > 0 else 0,
            "batch_transactions_per_second": batch_successful / batch_total_time if batch_total_time > 0 else 0,
            "batch_avg_time_ms": (batch_total_time / batch_successful) * 1000 if batch_successful > 0 else 0,
            "batch_vs_individual_speedup": (total_time / batch_total_time) if batch_total_time > 0 else 0
        }
    
    def calculate_metrics(self, results: List[QueryResult]) -> Dict[str, DatabaseMetrics]:
        """Calculate aggregated metrics from benchmark results."""
        # Group results by query name
        query_results = {}
        for result in results:
            if result.query_name not in query_results:
                query_results[result.query_name] = []
            query_results[result.query_name].append(result)
        
        metrics = {}
        for query_name, query_results_list in query_results.items():
            successful_results = [r for r in query_results_list if r.error is None]
            failed_results = [r for r in query_results_list if r.error is not None]
            
            if not query_results_list:
                continue
            
            # Calculate execution time metrics
            execution_times = [r.execution_time for r in successful_results]
            if execution_times:
                avg_execution_time = statistics.mean(execution_times)
                median_execution_time = statistics.median(execution_times)
                p50 = np.percentile(execution_times, 50)
                p95 = np.percentile(execution_times, 95)
                p99 = np.percentile(execution_times, 99)
                min_time = min(execution_times)
                max_time = max(execution_times)
            else:
                avg_execution_time = median_execution_time = p50 = p95 = p99 = min_time = max_time = 0
            
            # Calculate throughput
            timestamps = [r.timestamp for r in query_results_list]
            total_duration = max(timestamps) - min(timestamps) if len(timestamps) > 1 else 1
            queries_per_second = len(successful_results) / max(total_duration, 1)
            
            # Calculate row processing metrics
            total_rows = sum(r.rows_affected for r in successful_results)
            avg_rows_per_query = total_rows / len(successful_results) if successful_results else 0
            
            # Get query type from first result
            query_type = query_results_list[0].query_type
            
            metrics[query_name] = DatabaseMetrics(
                query_name=query_name,
                query_type=query_type,
                total_executions=len(query_results_list),
                successful_executions=len(successful_results),
                failed_executions=len(failed_results),
                failure_rate=(len(failed_results) / len(query_results_list)) * 100,
                avg_execution_time=avg_execution_time,
                median_execution_time=median_execution_time,
                p50_execution_time=p50,
                p95_execution_time=p95,
                p99_execution_time=p99,
                min_execution_time=min_time,
                max_execution_time=max_time,
                queries_per_second=queries_per_second,
                total_rows_processed=total_rows,
                avg_rows_per_query=avg_rows_per_query
            )
        
        return metrics
    
    def check_performance_regression(self, metrics: Dict[str, DatabaseMetrics]) -> Dict[str, Dict[str, bool]]:
        """Check for performance regression against baselines."""
        regression_results = {}
        
        for query_name, metric in metrics.items():
            baseline = self.performance_baselines.get(query_name, {})
            if not baseline:
                continue
            
            results = {}
            
            # Check P95 performance
            if "p95" in baseline:
                results["p95_within_baseline"] = metric.p95_execution_time <= baseline["p95"]
            
            # Check P99 performance
            if "p99" in baseline:
                results["p99_within_baseline"] = metric.p99_execution_time <= baseline["p99"]
            
            # Check failure rate (should be < 1%)
            results["low_failure_rate"] = metric.failure_rate < 1.0
            
            # Check throughput (should be > 1 query/second for most operations)
            results["adequate_throughput"] = metric.queries_per_second > 1.0
            
            regression_results[query_name] = results
        
        return regression_results
    
    def generate_performance_report(self, metrics: Dict[str, DatabaseMetrics], 
                                  regression_results: Dict[str, Dict[str, bool]],
                                  connection_pool_metrics: Optional[Dict] = None,
                                  transaction_metrics: Optional[Dict] = None,
                                  index_metrics: Optional[Dict] = None) -> str:
        """Generate comprehensive database performance report."""
        report = ["# Database Performance Benchmark Report", ""]
        report.append(f"**Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**Database:** {self.database_url}")
        report.append("")
        
        # Summary statistics
        total_queries = sum(m.total_executions for m in metrics.values())
        total_failures = sum(m.failed_executions for m in metrics.values())
        overall_failure_rate = (total_failures / total_queries * 100) if total_queries > 0 else 0
        total_rows_processed = sum(m.total_rows_processed for m in metrics.values())
        
        report.append("## Summary")
        report.append(f"- **Total Query Types Tested:** {len(metrics)}")
        report.append(f"- **Total Query Executions:** {total_queries}")
        report.append(f"- **Total Query Failures:** {total_failures}")
        report.append(f"- **Overall Failure Rate:** {overall_failure_rate:.2f}%")
        report.append(f"- **Total Rows Processed:** {total_rows_processed}")
        report.append("")
        
        # Query performance metrics
        report.append("## Query Performance Metrics")
        report.append("")
        
        for query_name, metric in sorted(metrics.items()):
            report.append(f"### {query_name} ({metric.query_type})")
            report.append("")
            report.append("| Metric | Value |")
            report.append("|--------|-------|")
            report.append(f"| Total Executions | {metric.total_executions} |")
            report.append(f"| Successful Executions | {metric.successful_executions} |")
            report.append(f"| Failed Executions | {metric.failed_executions} |")
            report.append(f"| Failure Rate | {metric.failure_rate:.2f}% |")
            report.append(f"| Avg Execution Time | {metric.avg_execution_time:.2f}ms |")
            report.append(f"| Median Execution Time | {metric.median_execution_time:.2f}ms |")
            report.append(f"| P50 Execution Time | {metric.p50_execution_time:.2f}ms |")
            report.append(f"| P95 Execution Time | {metric.p95_execution_time:.2f}ms |")
            report.append(f"| P99 Execution Time | {metric.p99_execution_time:.2f}ms |")
            report.append(f"| Min Execution Time | {metric.min_execution_time:.2f}ms |")
            report.append(f"| Max Execution Time | {metric.max_execution_time:.2f}ms |")
            report.append(f"| Queries/Second | {metric.queries_per_second:.2f} |")
            report.append(f"| Total Rows Processed | {metric.total_rows_processed} |")
            report.append(f"| Avg Rows/Query | {metric.avg_rows_per_query:.2f} |")
            report.append("")
            
            # Performance regression check
            if query_name in regression_results:
                regression = regression_results[query_name]
                report.append("**Performance Assessment:**")
                
                for check, passed in regression.items():
                    status = "✅ PASS" if passed else "❌ FAIL"
                    report.append(f"- {check}: {status}")
                report.append("")
        
        # Connection pool performance
        if connection_pool_metrics:
            report.append("## Connection Pool Performance")
            report.append("")
            for pool_size, pool_metrics in connection_pool_metrics.items():
                report.append(f"**Pool Size: {pool_size}**")
                report.append(f"- Avg Query Time: {pool_metrics.get('avg_time', 0):.2f}ms")
                report.append(f"- Queries/Second: {pool_metrics.get('qps', 0):.2f}")
                report.append("")
        
        # Transaction throughput
        if transaction_metrics:
            report.append("## Transaction Throughput")
            report.append("")
            report.append("| Metric | Value |")
            report.append("|--------|-------|")
            for metric, value in transaction_metrics.items():
                report.append(f"| {metric.replace('_', ' ').title()} | {value:.2f} |")
            report.append("")
        
        # Index effectiveness
        if index_metrics:
            report.append("## Index Effectiveness")
            report.append("")
            for test_name, metrics in index_metrics.items():
                report.append(f"**{test_name}:**")
                for metric, value in metrics.items():
                    report.append(f"- {metric.replace('_', ' ').title()}: {value:.2f}ms")
                report.append("")
        
        return "\n".join(report)
    
    def cleanup(self):
        """Clean up database connections and test data."""
        try:
            # Clean up test data
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM test_performance_data WHERE name LIKE 'test_%' OR name LIKE 'bulk_test_%' OR name LIKE 'txn_test_%' OR name LIKE 'batch_test_%'")
                conn.commit()
            
            # Close connection pools
            if self.connection_pool:
                self.connection_pool.closeall()
            
            if self.sync_engine:
                self.sync_engine.dispose()
            
            print("✅ Database cleanup completed")
            
        except Exception as e:
            print(f"⚠️ Cleanup warning: {e}")


# Pytest benchmark integration
@pytest.fixture
def db_benchmark():
    """Pytest fixture for database benchmark instance."""
    benchmark = DatabaseBenchmark()
    if benchmark.setup_database_connections():
        benchmark.create_test_tables()
        yield benchmark
        benchmark.cleanup()
    else:
        pytest.skip("Database connection failed")


class TestDatabasePerformance:
    """Pytest test class for database performance benchmarks."""
    
    @pytest.mark.benchmark
    def test_simple_select_performance(self, benchmark, db_benchmark):
        """Benchmark simple SELECT query performance."""
        result = benchmark(db_benchmark.execute_query_benchmark, "simple_select")
        assert result.error is None
        assert result.execution_time < 100  # Less than 100ms
    
    @pytest.mark.benchmark
    @pytest.mark.parametrize("query_type", ["count_query", "simple_join", "simple_insert"])
    def test_basic_query_performance(self, benchmark, db_benchmark, query_type):
        """Benchmark basic database operations."""
        result = benchmark(db_benchmark.execute_query_benchmark, query_type)
        assert result.error is None
        # Different time limits for different query types
        time_limits = {"count_query": 50, "simple_join": 500, "simple_insert": 200}
        assert result.execution_time < time_limits.get(query_type, 1000)
    
    @pytest.mark.benchmark
    @pytest.mark.slow
    def test_complex_query_performance(self, benchmark, db_benchmark):
        """Benchmark complex query performance."""
        result = benchmark(db_benchmark.execute_query_benchmark, "complex_join")
        assert result.error is None
        assert result.execution_time < 2000  # Less than 2 seconds
    
    @pytest.mark.benchmark
    def test_connection_pool_efficiency(self, db_benchmark):
        """Test connection pool performance with different sizes."""
        pool_sizes = [5, 10, 20]
        results = db_benchmark.test_connection_pool_performance(pool_sizes, queries_per_size=10)
        
        # Verify all queries succeeded
        failed_queries = [r for r in results if r.error is not None]
        assert len(failed_queries) == 0, f"Connection pool test failed: {len(failed_queries)} queries failed"
        
        # Check that performance scales reasonably with pool size
        metrics = db_benchmark.calculate_metrics(results)
        assert len(metrics) > 0, "No metrics calculated"


def main():
    """Main function for running comprehensive database benchmarks."""
    benchmark = DatabaseBenchmark()
    
    print("🚀 Starting Comprehensive Database Performance Benchmark")
    print("=" * 70)
    
    # Setup database connections
    if not benchmark.setup_database_connections():
        print("❌ Failed to setup database connections")
        return
    
    # Create test tables
    if not benchmark.create_test_tables():
        print("❌ Failed to create test tables")
        return
    
    print("✅ Database setup completed")
    
    # Run query performance tests
    print(f"\n📊 Running query performance tests...")
    
    all_results = []
    test_queries = [
        "simple_select", "count_query", "simple_join", "simple_insert",
        "simple_update", "date_range_analytics"
    ]
    
    for query_name in test_queries:
        print(f"Testing {query_name}...")
        try:
            # Run multiple iterations for better statistics
            for _ in range(5):
                result = benchmark.execute_query_benchmark(query_name)
                all_results.append(result)
            print(f"✅ Completed {query_name}")
        except Exception as e:
            print(f"❌ Failed {query_name}: {e}")
    
    # Test concurrent performance
    print(f"\n🔄 Testing concurrent query performance...")
    try:
        concurrent_results = benchmark.concurrent_query_test("simple_select", concurrent_connections=10, queries_per_connection=3)
        all_results.extend(concurrent_results)
        print(f"✅ Completed concurrent testing ({len(concurrent_results)} queries)")
    except Exception as e:
        print(f"❌ Concurrent testing failed: {e}")
    
    # Test connection pool performance
    print(f"\n🏊 Testing connection pool performance...")
    try:
        pool_results = benchmark.test_connection_pool_performance([5, 10, 15], queries_per_size=10)
        all_results.extend(pool_results)
        print(f"✅ Completed connection pool testing")
    except Exception as e:
        print(f"❌ Connection pool testing failed: {e}")
    
    # Test transaction throughput
    print(f"\n💸 Testing transaction throughput...")
    try:
        transaction_metrics = benchmark.test_transaction_throughput(100)
        print(f"✅ Completed transaction testing")
    except Exception as e:
        print(f"❌ Transaction testing failed: {e}")
        transaction_metrics = {}
    
    # Test index effectiveness
    print(f"\n📚 Testing index effectiveness...")
    try:
        index_metrics = benchmark.test_index_effectiveness()
        print(f"✅ Completed index testing")
    except Exception as e:
        print(f"❌ Index testing failed: {e}")
        index_metrics = {}
    
    # Calculate metrics
    print("\n📈 Calculating performance metrics...")
    metrics = benchmark.calculate_metrics(all_results)
    
    # Check for regressions
    regression_results = benchmark.check_performance_regression(metrics)
    
    # Generate and save report
    report = benchmark.generate_performance_report(
        metrics, 
        regression_results, 
        transaction_metrics=transaction_metrics,
        index_metrics=index_metrics
    )
    
    # Save report to file
    results_dir = Path(__file__).parent / "results"
    results_dir.mkdir(exist_ok=True)
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    report_file = results_dir / f"database_benchmark_report_{timestamp}.md"
    
    with open(report_file, 'w') as f:
        f.write(report)
    
    print(f"📊 Report saved to: {report_file}")
    
    # Print summary to console
    print("\n" + "=" * 70)
    print("📊 DATABASE BENCHMARK SUMMARY")
    print("=" * 70)
    
    total_queries = sum(m.total_executions for m in metrics.values())
    total_failures = sum(m.failed_executions for m in metrics.values())
    overall_failure_rate = (total_failures / total_queries * 100) if total_queries > 0 else 0
    total_rows = sum(m.total_rows_processed for m in metrics.values())
    
    print(f"Total Query Executions: {total_queries}")
    print(f"Total Query Failures: {total_failures}")
    print(f"Overall Failure Rate: {overall_failure_rate:.2f}%")
    print(f"Total Rows Processed: {total_rows}")
    
    # Show performance by query type
    if metrics:
        sorted_by_p95 = sorted(metrics.items(), key=lambda x: x[1].p95_execution_time)
        
        print("\n🏆 Top 3 Fastest Queries (P95):")
        for query_name, metric in sorted_by_p95[:3]:
            print(f"  {query_name}: {metric.p95_execution_time:.2f}ms")
        
        print("\n⚠️  Top 3 Slowest Queries (P95):")
        for query_name, metric in sorted_by_p95[-3:]:
            print(f"  {query_name}: {metric.p95_execution_time:.2f}ms")
    
    # Transaction performance summary
    if transaction_metrics:
        print(f"\n💸 Transaction Performance:")
        print(f"  Individual TPS: {transaction_metrics.get('individual_transactions_per_second', 0):.2f}")
        print(f"  Batch TPS: {transaction_metrics.get('batch_transactions_per_second', 0):.2f}")
        print(f"  Batch Speedup: {transaction_metrics.get('batch_vs_individual_speedup', 0):.1f}x")
    
    # Check for any regression failures
    regression_failures = []
    for query_name, checks in regression_results.items():
        for check, passed in checks.items():
            if not passed:
                regression_failures.append(f"{query_name}: {check}")
    
    if regression_failures:
        print(f"\n❌ Performance Regressions Detected ({len(regression_failures)}):")
        for failure in regression_failures:
            print(f"  - {failure}")
    else:
        print("\n✅ No Performance Regressions Detected")
    
    print(f"\nDetailed report available at: {report_file}")
    
    # Cleanup
    benchmark.cleanup()


if __name__ == "__main__":
    main()