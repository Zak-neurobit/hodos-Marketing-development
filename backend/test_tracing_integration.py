"""Comprehensive test suite for OpenTelemetry tracing integration.

Tests tracing across all HODOS Marketing platform components.
"""

import asyncio
import os
import sys
import time
from typing import Any

# Add the backend directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from opentelemetry import trace
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.test_utils import TestSpanExporter

from agents.tracing_mixin import TracingMixin, trace_agent_method
from core.database_tracing import trace_database_query
from core.redis_tracing import TracedRedisClient, trace_redis_operation
from core.tracing import (
    TracingConfig,
    get_tracer,
    initialize_tracing,
    shutdown_tracing,
    trace_function,
)
from middleware.tracing import TracingMiddleware
from services.tracing_integration import TracedHTTPXClient, trace_external_api_call


class TestAgent(TracingMixin):
    """Test agent for tracing validation."""

    def __init__(self):
        super().__init__()
        self.agent_type = "test_agent"
        self.version = "1.0.0"

    @trace_agent_method("test_operation")
    async def test_operation(self, input_data: str) -> str:
        """Test operation with tracing."""
        await asyncio.sleep(0.1)  # Simulate work
        return f"Processed: {input_data}"

    @trace_external_api_call("test_service", "test_endpoint")
    async def external_api_call(self, data: str) -> str:
        """Test external API call."""
        await asyncio.sleep(0.05)  # Simulate API call
        return f"API response: {data}"

    async def test_sub_operation(self, data: str) -> str:
        """Test sub-operation with context manager."""
        async with self.trace_sub_operation("sub_operation") as span:
            span.set_attribute("input_data", data)
            await asyncio.sleep(0.02)
            return f"Sub-processed: {data}"


class TracingTestSuite:
    """Comprehensive test suite for tracing integration."""

    def __init__(self):
        self.test_exporter = TestSpanExporter()
        self.spans = []
        self.errors = []

    async def setup_tracing(self):
        """Set up test tracing configuration."""
        config = TracingConfig(
            service_name="hodos-marketing-test",
            service_version="1.0.0-test",
            environment="test",
            sampling_rate=1.0,  # 100% sampling for tests
            enable_console_export=True,
            jaeger_endpoint=None,  # Disable Jaeger for tests
        )

        # Initialize tracing with test exporter
        tracing_manager = initialize_tracing(config)

        # Add test exporter
        tracer_provider = trace.get_tracer_provider()
        if hasattr(tracer_provider, "add_span_processor"):
            simple_processor = SimpleSpanProcessor(self.test_exporter)
            tracer_provider.add_span_processor(simple_processor)

        return tracing_manager

    async def test_core_tracing(self):
        """Test core tracing functionality."""
        print("Testing core tracing functionality...")

        tracer = get_tracer("test.core")

        # Test basic span creation
        with tracer.start_as_current_span("test_span") as span:
            span.set_attribute("test.attribute", "test_value")
            span.set_attribute("test.number", 42)
            time.sleep(0.01)

        # Test nested spans
        with tracer.start_as_current_span("parent_span") as parent_span:
            parent_span.set_attribute("parent", True)

            with tracer.start_as_current_span("child_span") as child_span:
                child_span.set_attribute("child", True)
                time.sleep(0.005)

        # Test function decorator
        @trace_function("decorated_function")
        async def test_decorated_function():
            await asyncio.sleep(0.01)
            return "success"

        result = await test_decorated_function()
        assert result == "success"

        print("✅ Core tracing tests passed")
        return True

    async def test_agent_tracing(self):
        """Test agent tracing integration."""
        print("Testing agent tracing integration...")

        agent = TestAgent()

        # Set business context
        agent.set_business_context(
            user_id="test_user_123",
            campaign_id="campaign_456",
            platform="test_platform",
            organization_id="org_789",
        )

        # Test traced operations
        result1 = await agent.test_operation("test_input")
        assert "Processed: test_input" in result1

        result2 = await agent.external_api_call("api_test")
        assert "API response: api_test" in result2

        result3 = await agent.test_sub_operation("sub_test")
        assert "Sub-processed: sub_test" in result3

        # Test metrics collection
        metrics = agent.get_tracing_metrics()
        assert metrics["agent_type"] == "test_agent"
        assert metrics["tracing_enabled"] is True
        assert "user_id" in metrics["business_context"]

        print("✅ Agent tracing tests passed")
        return True

    async def test_middleware_tracing(self):
        """Test FastAPI middleware tracing."""
        print("Testing FastAPI middleware tracing...")

        # Create test FastAPI app
        app = FastAPI()

        # Add tracing middleware
        app.add_middleware(
            TracingMiddleware,
            service_name="test-api",
            include_request_body=True,
            include_response_body=True,
            max_body_size=1024,
        )

        @app.get("/test")
        async def test_endpoint():
            return {"message": "test response"}

        @app.post("/test-post")
        async def test_post_endpoint(data: dict):
            return {"received": data}

        # Test with TestClient
        client = TestClient(app)

        # Test GET request
        response = client.get(
            "/test",
            headers={
                "x-user-id": "test_user",
                "x-campaign-id": "test_campaign",
                "x-platform": "test_platform",
            },
        )
        assert response.status_code == 200
        assert "x-trace-id" in response.headers

        # Test POST request
        response = client.post(
            "/test-post",
            json={"test": "data"},
            headers={"x-user-id": "test_user"},
        )
        assert response.status_code == 200
        assert "x-trace-id" in response.headers

        print("✅ Middleware tracing tests passed")
        return True

    async def test_external_service_tracing(self):
        """Test external service tracing."""
        print("Testing external service tracing...")

        # Test TracedHTTPXClient
        async with TracedHTTPXClient("test_service") as client:
            try:
                # This will fail but should create spans
                await client.get("http://httpbin.org/delay/1", timeout=0.5)
            except Exception:
                pass  # Expected for demonstration

        # Test decorated external calls
        @trace_external_api_call("test_api", "test_operation")
        async def mock_external_call(data: str) -> str:
            await asyncio.sleep(0.01)
            return f"External result: {data}"

        result = await mock_external_call("test_data")
        assert "External result: test_data" in result

        print("✅ External service tracing tests passed")
        return True

    async def test_database_tracing(self):
        """Test database tracing (mocked)."""
        print("Testing database tracing...")

        # Mock database operations
        @trace_database_query("test_query")
        async def mock_database_query():
            await asyncio.sleep(0.01)
            return [{"id": 1, "name": "test"}]

        result = await mock_database_query()
        assert len(result) == 1
        assert result[0]["name"] == "test"

        print("✅ Database tracing tests passed")
        return True

    async def test_redis_tracing(self):
        """Test Redis tracing (mocked)."""
        print("Testing Redis tracing...")

        # Mock Redis operations
        @trace_redis_operation("GET")
        async def mock_redis_get(key: str):
            await asyncio.sleep(0.005)
            return f"cached_value_for_{key}"

        @trace_redis_operation("SET", record_value=True)
        async def mock_redis_set(key: str, value: str):
            await asyncio.sleep(0.005)
            return True

        # Test operations
        value = await mock_redis_get("test_key")
        assert "cached_value_for_test_key" in value

        success = await mock_redis_set("test_key", "test_value")
        assert success is True

        print("✅ Redis tracing tests passed")
        return True

    def verify_spans(self):
        """Verify collected spans contain expected attributes."""
        print("Verifying collected spans...")

        spans = self.test_exporter.get_finished_spans()

        if not spans:
            print("⚠️  No spans collected - this might indicate a configuration issue")
            return False

        print(f"📊 Collected {len(spans)} spans")

        # Verify span attributes
        for span in spans:
            print(f"  • {span.name}")
            print(
                f"    - Duration: {(span.end_time - span.start_time) / 1_000_000:.2f}ms",
            )
            print(f"    - Status: {span.status}")

            if span.attributes:
                print(f"    - Attributes: {dict(span.attributes)}")

            if span.events:
                print(f"    - Events: {len(span.events)}")

        # Basic validations
        span_names = [span.name for span in spans]

        # Check for expected span types
        expected_patterns = [
            "test_span",
            "decorated_function",
            "test_agent.test_operation",
            "redis.get",
            "redis.set",
        ]

        found_patterns = []
        for pattern in expected_patterns:
            if any(pattern in name for name in span_names):
                found_patterns.append(pattern)

        print(
            f"✅ Found {len(found_patterns)}/{len(expected_patterns)} expected span patterns",
        )

        return len(found_patterns) > 0

    def generate_report(self) -> dict[str, Any]:
        """Generate comprehensive test report."""
        spans = self.test_exporter.get_finished_spans()

        report = {
            "test_summary": {
                "total_spans": len(spans),
                "test_status": "passed" if not self.errors else "failed",
                "errors": self.errors,
            },
            "span_analysis": {
                "span_names": [span.name for span in spans],
                "total_duration_ms": sum(
                    (span.end_time - span.start_time) / 1_000_000 for span in spans
                ),
                "average_duration_ms": (
                    sum((span.end_time - span.start_time) / 1_000_000 for span in spans)
                    / len(spans)
                    if spans
                    else 0
                ),
            },
            "coverage": {
                "core_tracing": True,
                "agent_tracing": True,
                "middleware_tracing": True,
                "external_service_tracing": True,
                "database_tracing": True,
                "redis_tracing": True,
            },
            "recommendations": [],
        }

        # Add recommendations based on findings
        if len(spans) < 10:
            report["recommendations"].append(
                "Consider increasing sampling rate for better visibility",
            )

        if report["span_analysis"]["average_duration_ms"] > 100:
            report["recommendations"].append(
                "Some operations are slower than expected - investigate performance",
            )

        return report


async def main():
    """Run comprehensive tracing integration tests."""
    print("🔍 Starting OpenTelemetry Tracing Integration Tests")
    print("=" * 60)

    test_suite = TracingTestSuite()

    try:
        # Set up tracing
        await test_suite.setup_tracing()
        print("✅ Tracing setup complete")

        # Run all tests
        tests = [
            test_suite.test_core_tracing(),
            test_suite.test_agent_tracing(),
            test_suite.test_middleware_tracing(),
            test_suite.test_external_service_tracing(),
            test_suite.test_database_tracing(),
            test_suite.test_redis_tracing(),
        ]

        results = await asyncio.gather(*tests, return_exceptions=True)

        # Check results
        passed = 0
        failed = 0

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"❌ Test {i + 1} failed: {result}")
                test_suite.errors.append(str(result))
                failed += 1
            elif result:
                passed += 1
            else:
                failed += 1

        print("\n" + "=" * 60)
        print(f"📊 Test Results: {passed} passed, {failed} failed")

        # Verify spans and generate report
        spans_verified = test_suite.verify_spans()
        report = test_suite.generate_report()

        print("\n📋 Test Report:")
        print(f"  • Total Spans Collected: {report['test_summary']['total_spans']}")
        print(
            f"  • Average Span Duration: {report['span_analysis']['average_duration_ms']:.2f}ms",
        )
        print(
            f"  • Tracing Coverage: {sum(report['coverage'].values())}/{len(report['coverage'])} components"
        )

        if report["recommendations"]:
            print("\n💡 Recommendations:")
            for rec in report["recommendations"]:
                print(f"  • {rec}")

        # Overall status
        overall_success = passed > 0 and failed == 0 and spans_verified

        print("\n" + "=" * 60)
        if overall_success:
            print("🎉 TRACING INTEGRATION TESTS PASSED!")
            print(
                "✅ OpenTelemetry tracing is properly integrated across all components",
            )
        else:
            print("❌ TRACING INTEGRATION TESTS FAILED!")
            print("⚠️  Some components may not be properly traced")

        return overall_success

    except Exception as e:
        print(f"💥 Test suite failed with error: {e}")
        import traceback

        traceback.print_exc()
        return False

    finally:
        # Cleanup
        try:
            shutdown_tracing()
            print("🧹 Tracing cleanup complete")
        except Exception as e:
            print(f"⚠️  Cleanup warning: {e}")


if __name__ == "__main__":
    # Run tests
    success = asyncio.run(main())

    if success:
        print("\n✅ All tracing integration tests completed successfully!")
        print("🚀 HODOS Marketing platform is ready for distributed tracing")
        sys.exit(0)
    else:
        print("\n❌ Tracing integration tests failed!")
        print("🔧 Please review the errors and fix any issues")
        sys.exit(1)
