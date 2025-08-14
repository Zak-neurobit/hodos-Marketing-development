"""
HODOS Marketing API Performance Testing Suite

This package provides comprehensive load testing capabilities for the HODOS Marketing API
using Locust with realistic user behavior simulation and detailed performance monitoring.

Modules:
- locustfile: Main load testing scenarios with different user types
- locust_ai_load: AI endpoint focused testing
- locust_analytics_load: Analytics heavy load testing  
- locust_spike_test: Spike/burst testing scenarios
- monitoring: Real-time performance monitoring and metrics collection
- run_tests: Configuration-driven test runner

Usage:
    python run_tests.py baseline_test
    python run_tests.py --suite baseline_test stress_test
"""

__version__ = "1.0.0"
__author__ = "HODOS Marketing Performance Team"

# Import key classes for external usage
from .monitoring import PerformanceMonitor, CustomMetricsCollector, ReportGenerator

__all__ = [
    "PerformanceMonitor",
    "CustomMetricsCollector", 
    "ReportGenerator"
]