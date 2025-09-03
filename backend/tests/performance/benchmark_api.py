#!/usr/bin/env python3
"""Comprehensive API Performance Benchmarking Suite for HODOS Marketing.

Tests all API endpoints with detailed response time analysis and concurrent load testing.
"""

import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pytest
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


@dataclass
class BenchmarkResult:
    """Container for individual benchmark results."""

    endpoint: str
    method: str
    status_code: int
    response_time: float
    timestamp: float
    user_tier: str = "free"
    error: str | None = None


@dataclass
class EndpointMetrics:
    """Aggregated metrics for an endpoint."""

    endpoint: str
    method: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    failure_rate: float
    avg_response_time: float
    median_response_time: float
    p50_response_time: float
    p95_response_time: float
    p99_response_time: float
    min_response_time: float
    max_response_time: float
    requests_per_second: float
    total_duration: float


class APIBenchmark:
    """Comprehensive API benchmarking utility."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.session = self._create_session()
        self.results: list[BenchmarkResult] = []

        # API endpoint configurations
        self.endpoints = {
            # Core API endpoints
            "health": {"method": "GET", "path": "/health", "auth": False},
            "auth_login": {
                "method": "POST",
                "path": "/auth/login",
                "auth": False,
                "payload": {"email": "test@example.com", "password": "testpass123"},
            },
            "auth_refresh": {"method": "POST", "path": "/auth/refresh", "auth": True},
            # Campaign management
            "campaigns_list": {"method": "GET", "path": "/api/campaigns", "auth": True},
            "campaigns_create": {
                "method": "POST",
                "path": "/api/campaigns",
                "auth": True,
                "payload": {
                    "name": "Test Campaign",
                    "type": "google_ads",
                    "budget": 1000,
                },
            },
            "campaigns_get": {
                "method": "GET",
                "path": "/api/campaigns/1",
                "auth": True,
            },
            "campaigns_update": {
                "method": "PUT",
                "path": "/api/campaigns/1",
                "auth": True,
                "payload": {"name": "Updated Campaign", "budget": 1500},
            },
            "campaigns_delete": {
                "method": "DELETE",
                "path": "/api/campaigns/1",
                "auth": True,
            },
            # AI content generation
            "ai_generate_content": {
                "method": "POST",
                "path": "/api/ai/generate-content",
                "auth": True,
                "payload": {
                    "type": "blog_post",
                    "topic": "Performance Testing",
                    "length": "medium",
                },
            },
            "ai_optimize_content": {
                "method": "POST",
                "path": "/api/ai/optimize-content",
                "auth": True,
                "payload": {
                    "content": "Test content for optimization",
                    "target": "seo",
                },
            },
            "ai_generate_images": {
                "method": "POST",
                "path": "/api/ai/generate-images",
                "auth": True,
                "payload": {
                    "prompt": "Professional marketing banner",
                    "style": "modern",
                },
            },
            # Analytics and reporting
            "analytics_dashboard": {
                "method": "GET",
                "path": "/api/analytics/dashboard",
                "auth": True,
            },
            "analytics_performance": {
                "method": "GET",
                "path": "/api/analytics/performance",
                "auth": True,
                "params": {"period": "7d"},
            },
            "analytics_export": {
                "method": "GET",
                "path": "/api/analytics/export",
                "auth": True,
                "params": {"format": "csv", "date_range": "last_month"},
            },
            # Social media management
            "social_posts_list": {
                "method": "GET",
                "path": "/api/social/posts",
                "auth": True,
            },
            "social_posts_create": {
                "method": "POST",
                "path": "/api/social/posts",
                "auth": True,
                "payload": {
                    "platform": "twitter",
                    "content": "Test post",
                    "scheduled_time": "2024-12-15T10:00:00Z",
                },
            },
            "social_schedule": {
                "method": "POST",
                "path": "/api/social/schedule",
                "auth": True,
                "payload": {
                    "posts": [{"platform": "facebook", "content": "Scheduled post"}],
                },
            },
            # Email marketing
            "email_campaigns_list": {
                "method": "GET",
                "path": "/api/email/campaigns",
                "auth": True,
            },
            "email_campaigns_create": {
                "method": "POST",
                "path": "/api/email/campaigns",
                "auth": True,
                "payload": {
                    "name": "Test Email Campaign",
                    "subject": "Test Subject",
                    "content": "Test content",
                },
            },
            "email_send": {
                "method": "POST",
                "path": "/api/email/send",
                "auth": True,
                "payload": {"campaign_id": 1, "recipients": ["test@example.com"]},
            },
            # Platform integrations
            "integrations_list": {
                "method": "GET",
                "path": "/api/integrations",
                "auth": True,
            },
            "integrations_connect": {
                "method": "POST",
                "path": "/api/integrations/google-ads/connect",
                "auth": True,
                "payload": {
                    "credentials": {
                        "client_id": "test_id",
                        "client_secret": "test_secret",
                    },
                },
            },
            "integrations_sync": {
                "method": "POST",
                "path": "/api/integrations/sync",
                "auth": True,
                "payload": {"platform": "facebook_ads"},
            },
            # User management
            "users_profile": {
                "method": "GET",
                "path": "/api/users/profile",
                "auth": True,
            },
            "users_update": {
                "method": "PUT",
                "path": "/api/users/profile",
                "auth": True,
                "payload": {"name": "Updated User", "preferences": {"theme": "dark"}},
            },
            "users_billing": {
                "method": "GET",
                "path": "/api/users/billing",
                "auth": True,
            },
            # Advanced analytics
            "reports_generate": {
                "method": "POST",
                "path": "/api/reports/generate",
                "auth": True,
                "payload": {
                    "type": "performance",
                    "metrics": ["impressions", "clicks", "conversions"],
                    "date_range": {"start": "2024-12-01", "end": "2024-12-15"},
                },
            },
            "reports_download": {
                "method": "GET",
                "path": "/api/reports/1/download",
                "auth": True,
            },
            # GoHighLevel integration
            "ghl_contacts": {
                "method": "GET",
                "path": "/api/ghl/contacts",
                "auth": True,
            },
            "ghl_campaigns": {
                "method": "GET",
                "path": "/api/ghl/campaigns",
                "auth": True,
            },
            "ghl_sync": {
                "method": "POST",
                "path": "/api/ghl/sync",
                "auth": True,
                "payload": {"type": "contacts"},
            },
        }

        # Performance baselines (in milliseconds)
        self.performance_baselines = {
            "health": {"p95": 50, "p99": 100},
            "auth_login": {"p95": 200, "p99": 500},
            "campaigns_list": {"p95": 300, "p99": 800},
            "ai_generate_content": {
                "p95": 15000,
                "p99": 30000,
            },  # AI endpoints are slower
            "analytics_dashboard": {"p95": 1000, "p99": 2000},
            "reports_generate": {"p95": 5000, "p99": 10000},
        }

    def _create_session(self) -> requests.Session:
        """Create HTTP session with retry strategy and connection pooling."""
        session = requests.Session()

        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            backoff_factor=0.1,
        )

        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=20,
            pool_maxsize=20,
            pool_block=False,
        )

        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def authenticate(self, user_tier: str = "pro") -> str | None:
        """Authenticate and return access token"""
        # Mock authentication for testing
        test_credentials = {
            "free": {"email": "free@test.com", "password": "testpass123"},
            "pro": {"email": "pro@test.com", "password": "testpass123"},
            "enterprise": {"email": "enterprise@test.com", "password": "testpass123"},
        }

        creds = test_credentials.get(user_tier, test_credentials["free"])

        try:
            response = self.session.post(
                f"{self.base_url}/auth/login",
                json=creds,
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("access_token")
            else:
                print(
                    f"Authentication failed: {response.status_code} - {response.text}",
                )
                return None

        except requests.RequestException as e:
            print(f"Authentication error: {e}")
            return None

    def benchmark_endpoint(
        self,
        endpoint_name: str,
        access_token: str | None = None,
        user_tier: str = "free",
    ) -> BenchmarkResult:
        """Benchmark a single API endpoint"""
        config = self.endpoints.get(endpoint_name)
        if not config:
            raise ValueError(f"Unknown endpoint: {endpoint_name}")

        url = f"{self.base_url}{config['path']}"
        method = config["method"]

        # Prepare headers
        headers = {"Content-Type": "application/json"}
        if config.get("auth", False) and access_token:
            headers["Authorization"] = f"Bearer {access_token}"

        # Prepare request data
        kwargs = {"headers": headers, "timeout": 30}

        if config.get("payload"):
            kwargs["json"] = config["payload"]

        if config.get("params"):
            kwargs["params"] = config["params"]

        # Execute request and measure time
        start_time = time.time()
        timestamp = start_time
        error = None
        status_code = 0

        try:
            response = getattr(self.session, method.lower())(url, **kwargs)
            status_code = response.status_code

            # Consider 4xx client errors as successful for benchmarking purposes
            # (we're testing performance, not correctness)
            if status_code >= 500:
                error = f"Server error: {status_code}"

        except requests.RequestException as e:
            error = str(e)
            status_code = 0

        response_time = (time.time() - start_time) * 1000  # Convert to milliseconds

        return BenchmarkResult(
            endpoint=endpoint_name,
            method=method,
            status_code=status_code,
            response_time=response_time,
            timestamp=timestamp,
            user_tier=user_tier,
            error=error,
        )

    def concurrent_load_test(
        self,
        endpoint_name: str,
        concurrent_users: int = 10,
        requests_per_user: int = 5,
        user_distribution: Dict[str, float] | None = None,
    ) -> List[BenchmarkResult]:
        """Run concurrent load test on an endpoint"""
        if user_distribution is None:
            user_distribution = {"free": 0.6, "pro": 0.3, "enterprise": 0.1}

        # Authenticate users for different tiers
        tokens = {}
        for tier in user_distribution:
            token = self.authenticate(tier)
            if token:
                tokens[tier] = token
            else:
                print(f"Warning: Could not authenticate {tier} user")

        # Prepare tasks
        tasks = []
        user_tiers = list(user_distribution.keys())
        user_weights = list(user_distribution.values())

        for _i in range(concurrent_users):
            # Select user tier based on distribution
            tier = np.random.choice(user_tiers, p=user_weights)
            token = tokens.get(tier)

            for _ in range(requests_per_user):
                tasks.append((endpoint_name, token, tier))

        # Execute concurrent requests
        results = []
        with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            future_to_task = {
                executor.submit(self.benchmark_endpoint, endpoint_name, token, tier): (
                    endpoint_name,
                    tier,
                )
                for endpoint_name, token, tier in tasks
            }

            for future in as_completed(future_to_task):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    endpoint_name, tier = future_to_task[future]
                    results.append(
                        BenchmarkResult(
                            endpoint=endpoint_name,
                            method="UNKNOWN",
                            status_code=0,
                            response_time=0,
                            timestamp=time.time(),
                            user_tier=tier,
                            error=str(e),
                        ),
                    )

        return results

    def calculate_metrics(
        self, results: list[BenchmarkResult]
    ) -> Dict[str, EndpointMetrics]:
        """Calculate aggregated metrics from benchmark results"""
        # Group results by endpoint
        endpoint_results = {}
        for result in results:
            if result.endpoint not in endpoint_results:
                endpoint_results[result.endpoint] = []
            endpoint_results[result.endpoint].append(result)

        metrics = {}
        for endpoint_name, endpoint_results_list in endpoint_results.items():
            successful_results = [
                r
                for r in endpoint_results_list
                if r.error is None and r.status_code < 500
            ]
            failed_results = [
                r
                for r in endpoint_results_list
                if r.error is not None or r.status_code >= 500
            ]

            if not endpoint_results_list:
                continue

            # Calculate response time metrics
            response_times = [r.response_time for r in successful_results]
            if response_times:
                avg_response_time = statistics.mean(response_times)
                median_response_time = statistics.median(response_times)
                p50 = np.percentile(response_times, 50)
                p95 = np.percentile(response_times, 95)
                p99 = np.percentile(response_times, 99)
                min_time = min(response_times)
                max_time = max(response_times)
            else:
                avg_response_time = median_response_time = p50 = p95 = p99 = (
                    min_time
                ) = max_time = 0

            # Calculate throughput
            timestamps = [r.timestamp for r in endpoint_results_list]
            total_duration = (
                max(timestamps) - min(timestamps) if len(timestamps) > 1 else 1
            )
            requests_per_second = len(successful_results) / max(total_duration, 1)

            # Get method from first result
            method = endpoint_results_list[0].method

            metrics[endpoint_name] = EndpointMetrics(
                endpoint=endpoint_name,
                method=method,
                total_requests=len(endpoint_results_list),
                successful_requests=len(successful_results),
                failed_requests=len(failed_results),
                failure_rate=(len(failed_results) / len(endpoint_results_list)) * 100,
                avg_response_time=avg_response_time,
                median_response_time=median_response_time,
                p50_response_time=p50,
                p95_response_time=p95,
                p99_response_time=p99,
                min_response_time=min_time,
                max_response_time=max_time,
                requests_per_second=requests_per_second,
                total_duration=total_duration,
            )

        return metrics

    def check_performance_regression(
        self, metrics: dict[str, EndpointMetrics]
    ) -> Dict[str, Dict[str, bool]]:
        """Check for performance regression against baselines"""
        regression_results = {}

        for endpoint_name, metric in metrics.items():
            baseline = self.performance_baselines.get(endpoint_name, {})
            if not baseline:
                continue

            results = {}

            # Check P95 performance
            if "p95" in baseline:
                results["p95_within_baseline"] = (
                    metric.p95_response_time <= baseline["p95"]
                )

            # Check P99 performance
            if "p99" in baseline:
                results["p99_within_baseline"] = (
                    metric.p99_response_time <= baseline["p99"]
                )

            # Check failure rate (should be < 5%)
            results["low_failure_rate"] = metric.failure_rate < 5.0

            regression_results[endpoint_name] = results

        return regression_results

    def generate_performance_report(
        self,
        metrics: dict[str, EndpointMetrics],
        regression_results: Dict[str, Dict[str, bool]],
    ) -> str:
        """Generate comprehensive performance report"""
        report = ["# API Performance Benchmark Report", ""]
        report.append(f"**Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**Base URL:** {self.base_url}")
        report.append("")

        # Summary statistics
        total_requests = sum(m.total_requests for m in metrics.values())
        total_failures = sum(m.failed_requests for m in metrics.values())
        overall_failure_rate = (
            (total_failures / total_requests * 100) if total_requests > 0 else 0
        )

        report.append("## Summary")
        report.append(f"- **Total Endpoints Tested:** {len(metrics)}")
        report.append(f"- **Total Requests:** {total_requests}")
        report.append(f"- **Total Failures:** {total_failures}")
        report.append(f"- **Overall Failure Rate:** {overall_failure_rate:.2f}%")
        report.append("")

        # Detailed endpoint metrics
        report.append("## Detailed Endpoint Metrics")
        report.append("")

        for endpoint_name, metric in sorted(metrics.items()):
            report.append(f"### {endpoint_name} ({metric.method})")
            report.append("")
            report.append("| Metric | Value |")
            report.append("|--------|-------|")
            report.append(f"| Total Requests | {metric.total_requests} |")
            report.append(f"| Successful Requests | {metric.successful_requests} |")
            report.append(f"| Failed Requests | {metric.failed_requests} |")
            report.append(f"| Failure Rate | {metric.failure_rate:.2f}% |")
            report.append(f"| Avg Response Time | {metric.avg_response_time:.2f}ms |")
            report.append(
                f"| Median Response Time | {metric.median_response_time:.2f}ms |",
            )
            report.append(f"| P50 Response Time | {metric.p50_response_time:.2f}ms |")
            report.append(f"| P95 Response Time | {metric.p95_response_time:.2f}ms |")
            report.append(f"| P99 Response Time | {metric.p99_response_time:.2f}ms |")
            report.append(f"| Min Response Time | {metric.min_response_time:.2f}ms |")
            report.append(f"| Max Response Time | {metric.max_response_time:.2f}ms |")
            report.append(f"| Requests/Second | {metric.requests_per_second:.2f} |")
            report.append("")

            # Performance regression check
            if endpoint_name in regression_results:
                regression = regression_results[endpoint_name]
                report.append("**Performance Assessment:**")

                for check, passed in regression.items():
                    status = "✅ PASS" if passed else "❌ FAIL"
                    report.append(f"- {check}: {status}")
                report.append("")

        return "\n".join(report)


# Pytest benchmark integration
@pytest.fixture
def api_benchmark():
    """Pytest fixture for API benchmark instance."""
    return APIBenchmark()


class TestAPIPerformance:
    """Pytest test class for API performance benchmarks."""

    @pytest.mark.benchmark
    def test_health_endpoint_performance(self, benchmark, api_benchmark):
        """Benchmark health endpoint performance."""
        result = benchmark(api_benchmark.benchmark_endpoint, "health")
        assert result.status_code == 200
        assert result.response_time < 100  # Less than 100ms

    @pytest.mark.benchmark
    @pytest.mark.parametrize(
        "endpoint",
        ["campaigns_list", "analytics_dashboard", "users_profile"],
    )
    def test_authenticated_endpoints_performance(
        self, benchmark, api_benchmark, endpoint
    ):
        """Benchmark authenticated endpoints."""
        token = api_benchmark.authenticate("pro")
        if not token:
            pytest.skip("Authentication failed")

        result = benchmark(api_benchmark.benchmark_endpoint, endpoint, token, "pro")
        assert result.error is None
        assert result.response_time < 2000  # Less than 2 seconds

    @pytest.mark.benchmark
    @pytest.mark.slow
    def test_ai_content_generation_performance(self, benchmark, api_benchmark):
        """Benchmark AI content generation performance."""
        token = api_benchmark.authenticate("pro")
        if not token:
            pytest.skip("Authentication failed")

        result = benchmark(
            api_benchmark.benchmark_endpoint,
            "ai_generate_content",
            token,
            "pro",
        )
        # AI endpoints can be slower but should complete within 30 seconds
        assert result.response_time < 30000


def main():
    """Main function for running comprehensive API benchmarks."""
    benchmark = APIBenchmark()

    print("🚀 Starting Comprehensive API Performance Benchmark")
    print("=" * 60)

    # Test basic connectivity
    print("🔍 Testing API connectivity...")
    health_result = benchmark.benchmark_endpoint("health")
    if health_result.status_code != 200:
        print("❌ API health check failed. Please ensure the API is running.")
        return

    print("✅ API is healthy")

    # Run load tests on key endpoints
    key_endpoints = [
        "health",
        "campaigns_list",
        "analytics_dashboard",
        "social_posts_list",
        "email_campaigns_list",
        "users_profile",
    ]

    all_results = []

    print(f"\n📊 Running load tests on {len(key_endpoints)} key endpoints...")

    for endpoint in key_endpoints:
        print(f"Testing {endpoint}...")
        try:
            results = benchmark.concurrent_load_test(
                endpoint,
                concurrent_users=10,
                requests_per_user=3,
                user_distribution={"free": 0.6, "pro": 0.3, "enterprise": 0.1},
            )
            all_results.extend(results)
            print(f"✅ Completed {endpoint} ({len(results)} requests)")
        except Exception as e:
            print(f"❌ Failed {endpoint}: {e}")

    # Calculate metrics
    print("\n📈 Calculating performance metrics...")
    metrics = benchmark.calculate_metrics(all_results)

    # Check for regressions
    regression_results = benchmark.check_performance_regression(metrics)

    # Generate and save report
    report = benchmark.generate_performance_report(metrics, regression_results)

    # Save report to file
    results_dir = Path(__file__).parent / "results"
    results_dir.mkdir(exist_ok=True)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    report_file = results_dir / f"api_benchmark_report_{timestamp}.md"

    with open(report_file, "w") as f:
        f.write(report)

    print(f"📊 Report saved to: {report_file}")

    # Print summary to console
    print("\n" + "=" * 60)
    print("📊 BENCHMARK SUMMARY")
    print("=" * 60)

    total_requests = sum(m.total_requests for m in metrics.values())
    total_failures = sum(m.failed_requests for m in metrics.values())
    overall_failure_rate = (
        (total_failures / total_requests * 100) if total_requests > 0 else 0
    )

    print(f"Total Requests: {total_requests}")
    print(f"Total Failures: {total_failures}")
    print(f"Overall Failure Rate: {overall_failure_rate:.2f}%")

    # Show top performing and problematic endpoints
    sorted_by_p95 = sorted(metrics.items(), key=lambda x: x[1].p95_response_time)

    print("\n🏆 Top 3 Fastest Endpoints (P95):")
    for endpoint, metric in sorted_by_p95[:3]:
        print(f"  {endpoint}: {metric.p95_response_time:.2f}ms")

    print("\n⚠️  Top 3 Slowest Endpoints (P95):")
    for endpoint, metric in sorted_by_p95[-3:]:
        print(f"  {endpoint}: {metric.p95_response_time:.2f}ms")

    # Check for any regression failures
    regression_failures = []
    for endpoint, checks in regression_results.items():
        for check, passed in checks.items():
            if not passed:
                regression_failures.append(f"{endpoint}: {check}")

    if regression_failures:
        print(f"\n❌ Performance Regressions Detected ({len(regression_failures)}):")
        for failure in regression_failures:
            print(f"  - {failure}")
    else:
        print("\n✅ No Performance Regressions Detected")

    print(f"\nDetailed report available at: {report_file}")


if __name__ == "__main__":
    main()
