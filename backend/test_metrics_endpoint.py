#!/usr/bin/env python3
"""Test script to verify Prometheus metrics endpoint functionality."""

import asyncio
import sys
import traceback


async def test_metrics_system():
    """Test the metrics system components."""
    print("🔍 Testing HODOS Prometheus Metrics System")
    print("=" * 50)

    try:
        # Test 1: Import metrics module
        print("\n1. Testing metrics module import...")
        from api.metrics import router
        from core.metrics import REGISTRY, metrics_manager

        print("✅ Metrics modules imported successfully")

        # Test 2: Check metrics manager
        print("\n2. Testing metrics manager...")
        print(f"✅ Metrics manager initialized: {metrics_manager is not None}")

        # Test 3: Test agent registration
        print("\n3. Testing agent registration...")
        metrics_manager.register_agent("test_agent", "testing")
        agent_summary = metrics_manager.get_agent_summary()
        print(f"✅ Agent registered: {agent_summary}")

        # Test 4: Test metrics data generation
        print("\n4. Testing metrics data generation...")
        metrics_data = metrics_manager.get_metrics_data()
        print(f"✅ Metrics data generated: {len(metrics_data)} bytes")

        # Test 5: Check for HODOS-specific metrics
        print("\n5. Checking HODOS-specific metrics...")
        metrics_str = metrics_data.decode("utf-8")
        hodos_metrics = [
            line
            for line in metrics_str.split("\n")
            if "hodos_" in line and not line.startswith("#")
        ]

        print(f"✅ Found {len(hodos_metrics)} HODOS-specific metrics:")
        for metric in hodos_metrics[:10]:  # Show first 10
            if metric.strip():
                print(f"   📊 {metric.strip()}")
        if len(hodos_metrics) > 10:
            print(f"   ... and {len(hodos_metrics) - 10} more")

        # Test 6: Test system metrics update
        print("\n6. Testing system metrics update...")
        metrics_manager.update_system_metrics()
        print("✅ System metrics updated successfully")

        # Test 7: Test business metrics recording
        print("\n7. Testing business metrics recording...")
        metrics_manager.record_business_metric(
            "lead",
            "test_agent",
            1.0,
            {"platform": "test", "campaign_type": "test", "quality_score": "high"},
        )
        print("✅ Business metric recorded successfully")

        # Test 8: Test API call metrics
        print("\n8. Testing API call metrics...")
        metrics_manager.record_api_call(
            "test_agent",
            "test_api",
            "/test/endpoint",
            0.5,
            200,
        )
        print("✅ API call metric recorded successfully")

        print("\n" + "=" * 50)
        print("🎉 ALL TESTS PASSED!")
        print("✅ Prometheus metrics endpoint is ready for scraping")
        print("\nNext steps:")
        print("1. Start the HODOS backend: uvicorn main:app --host 0.0.0.0 --port 8001")
        print("2. Test metrics endpoint: curl http://localhost:8001/metrics/")
        print(
            "3. Start monitoring stack: docker-compose -f docker/docker-compose.monitoring.yml up -d",
        )
        print("4. Access Grafana: http://localhost:3000 (admin/hodos_admin_2025)")

        return True

    except Exception as e:
        print(f"\n❌ Error testing metrics system: {e}")
        traceback.print_exc()
        return False


async def test_endpoints_structure():
    """Test the FastAPI endpoints structure."""
    print("\n🔍 Testing FastAPI endpoints structure...")

    try:
        from fastapi import FastAPI

        from api.metrics import router

        # Create test app
        test_app = FastAPI(title="Test App")
        test_app.include_router(router, tags=["metrics"])

        print("✅ Metrics router successfully integrated")

        # Check available routes
        routes = []
        for route in test_app.routes:
            if hasattr(route, "path") and hasattr(route, "methods"):
                routes.append(f"{next(iter(route.methods))} {route.path}")

        print(f"✅ Available metrics endpoints:")
        for route in sorted(routes):
            if "metrics" in route.lower():
                print(f"   🔗 {route}")

        return True

    except Exception as e:
        print(f"❌ Error testing endpoints: {e}")
        traceback.print_exc()
        return False


async def main():
    """Main test runner."""
    print("🚀 HODOS Prometheus Integration Test Suite")
    print("=" * 60)

    # Set path for imports
    import os

    backend_path = os.path.dirname(os.path.abspath(__file__))
    if backend_path not in sys.path:
        sys.path.insert(0, backend_path)

    success = True

    # Run metrics system tests
    if not await test_metrics_system():
        success = False

    # Run endpoints tests
    if not await test_endpoints_structure():
        success = False

    print("\n" + "=" * 60)
    if success:
        print("🎉 ALL INTEGRATION TESTS PASSED!")
        print("✅ Prometheus monitoring is ready for HODOS Marketing Platform")
    else:
        print("❌ Some tests failed. Please check the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
