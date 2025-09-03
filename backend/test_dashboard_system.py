"""Test script for the real-time analytics dashboard system.

This script tests:
1. WebSocket connections
2. API endpoints
3. Real-time data flow
4. Error handling
"""

import asyncio
import json
import logging
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import aiohttp
import websockets
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from core.analytics_engine import analytics_engine
from core.data_aggregator import data_aggregator
from core.realtime_analytics import realtime_service

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DashboardTester:
    """Comprehensive test suite for the analytics dashboard."""

    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.ws_url = "ws://localhost:8000"
        self.workspace_id = str(uuid4())
        self.campaign_id = str(uuid4())
        self.test_token = "test-token"

    async def run_all_tests(self):
        """Run all dashboard tests."""
        logger.info("Starting comprehensive dashboard tests...")

        test_results = {}

        # Test API endpoints
        test_results["api_endpoints"] = await self.test_api_endpoints()

        # Test analytics engine
        test_results["analytics_engine"] = await self.test_analytics_engine()

        # Test data aggregator
        test_results["data_aggregator"] = await self.test_data_aggregator()

        # Test real-time system
        test_results["realtime_system"] = await self.test_realtime_system()

        # Test WebSocket connections
        test_results["websocket"] = await self.test_websocket_connection()

        # Print results
        self.print_test_results(test_results)

        return test_results

    async def test_api_endpoints(self):
        """Test all dashboard API endpoints."""
        logger.info("Testing API endpoints...")

        endpoints = [
            f"/dashboard/overview?workspace_id={self.workspace_id}&period=7d",
            f"/dashboard/campaigns/{self.campaign_id}/realtime",
            f"/dashboard/funnel/demo-funnel?workspace_id={self.workspace_id}&period=7d",
            f"/dashboard/heatmap?workspace_id={self.workspace_id}&metric=clicks&period=7d",
            f"/dashboard/alerts?workspace_id={self.workspace_id}",
        ]

        results = {}

        async with aiohttp.ClientSession() as session:
            for endpoint in endpoints:
                try:
                    headers = {"Authorization": f"Bearer {self.test_token}"}
                    async with session.get(
                        f"{self.base_url}{endpoint}",
                        headers=headers,
                        timeout=aiohttp.ClientTimeout(total=10),
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            results[endpoint] = {
                                "status": "PASS",
                                "response_time": response.headers.get(
                                    "X-Response-Time",
                                    "N/A",
                                ),
                                "data_size": len(json.dumps(data)) if data else 0,
                            }
                            logger.info(f"✅ {endpoint} - Status: {response.status}")
                        else:
                            results[endpoint] = {
                                "status": "FAIL",
                                "error": f"HTTP {response.status}",
                            }
                            logger.error(f"❌ {endpoint} - Status: {response.status}")

                except TimeoutError:
                    results[endpoint] = {"status": "TIMEOUT"}
                    logger.error(f"⏰ {endpoint} - Timeout")
                except Exception as e:
                    results[endpoint] = {"status": "ERROR", "error": str(e)}
                    logger.error(f"💥 {endpoint} - Error: {e}")

        return results

    async def test_analytics_engine(self):
        """Test the analytics engine functionality."""
        logger.info("Testing analytics engine...")

        results = {}

        try:
            # Create a mock database session
            engine = create_async_engine("sqlite+aiosqlite:///:memory:")
            async_session = sessionmaker(engine, class_=AsyncSession)

            async with async_session() as db:
                # Test metric calculations
                start_date = datetime.now(UTC) - timedelta(days=7)
                end_date = datetime.now(UTC)

                # Test campaign metrics
                try:
                    campaign_metrics = (
                        await analytics_engine.calculate_campaign_metrics(
                            self.campaign_id,
                            start_date,
                            end_date,
                            db,
                        )
                    )
                    results["campaign_metrics"] = {
                        "status": "PASS",
                        "metrics": {
                            "impressions": campaign_metrics.impressions,
                            "clicks": campaign_metrics.clicks,
                            "conversions": campaign_metrics.conversions,
                            "roas": campaign_metrics.roas,
                        },
                    }
                    logger.info("✅ Campaign metrics calculation - PASS")
                except Exception as e:
                    results["campaign_metrics"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Campaign metrics calculation - FAIL: {e}")

                # Test workspace metrics
                try:
                    workspace_metrics = (
                        await analytics_engine.calculate_workspace_metrics(
                            self.workspace_id,
                            start_date,
                            end_date,
                            db,
                        )
                    )
                    results["workspace_metrics"] = {
                        "status": "PASS",
                        "total_spend": workspace_metrics.spend,
                        "total_conversions": workspace_metrics.conversions,
                    }
                    logger.info("✅ Workspace metrics calculation - PASS")
                except Exception as e:
                    results["workspace_metrics"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Workspace metrics calculation - FAIL: {e}")

                # Test funnel analysis
                try:
                    funnel_data = await analytics_engine.analyze_conversion_funnel(
                        self.workspace_id,
                        start_date,
                        end_date,
                        db,
                    )
                    results["funnel_analysis"] = {
                        "status": "PASS",
                        "stages_count": len(funnel_data),
                        "first_stage_users": funnel_data[0].users if funnel_data else 0,
                    }
                    logger.info("✅ Funnel analysis - PASS")
                except Exception as e:
                    results["funnel_analysis"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Funnel analysis - FAIL: {e}")

                # Test predictive metrics
                try:
                    predictions = await analytics_engine.generate_predictive_metrics(
                        self.campaign_id,
                        7,
                        db,
                    )
                    results["predictive_metrics"] = {
                        "status": "PASS",
                        "forecast_period": predictions.forecast_period,
                        "trend": predictions.trend,
                    }
                    logger.info("✅ Predictive metrics - PASS")
                except Exception as e:
                    results["predictive_metrics"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Predictive metrics - FAIL: {e}")

                # Test anomaly detection
                try:
                    anomalies = await analytics_engine.detect_performance_anomalies(
                        self.workspace_id,
                        "clicks",
                        30,
                        db,
                    )
                    results["anomaly_detection"] = {
                        "status": "PASS",
                        "anomalies_found": len(anomalies),
                    }
                    logger.info("✅ Anomaly detection - PASS")
                except Exception as e:
                    results["anomaly_detection"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Anomaly detection - FAIL: {e}")

        except Exception as e:
            results["database_setup"] = {"status": "FAIL", "error": str(e)}
            logger.error(f"❌ Database setup - FAIL: {e}")

        return results

    async def test_data_aggregator(self):
        """Test the data aggregation system."""
        logger.info("Testing data aggregation system...")

        results = {}

        try:
            # Create a mock database session
            engine = create_async_engine("sqlite+aiosqlite:///:memory:")
            async_session = sessionmaker(engine, class_=AsyncSession)

            async with async_session() as db:
                start_date = datetime.now(UTC) - timedelta(days=1)
                end_date = datetime.now(UTC)

                # Test hourly trends
                try:
                    hourly_trends = await data_aggregator.get_hourly_trends(
                        self.campaign_id,
                        start_date,
                        end_date,
                        db,
                    )
                    results["hourly_trends"] = {
                        "status": "PASS",
                        "data_points": len(hourly_trends),
                        "first_hour_impressions": hourly_trends[0]["impressions"]
                        if hourly_trends
                        else 0,
                    }
                    logger.info("✅ Hourly trends - PASS")
                except Exception as e:
                    results["hourly_trends"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Hourly trends - FAIL: {e}")

                # Test heatmap generation
                try:
                    heatmap_data = await data_aggregator.generate_activity_heatmap(
                        self.workspace_id,
                        "clicks",
                        "7d",
                        db,
                    )
                    results["heatmap_generation"] = {
                        "status": "PASS",
                        "time_periods": len(heatmap_data.time_periods),
                        "recommendations": len(heatmap_data.recommendations),
                    }
                    logger.info("✅ Heatmap generation - PASS")
                except Exception as e:
                    results["heatmap_generation"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Heatmap generation - FAIL: {e}")

                # Test export functionality
                try:
                    export_data = await data_aggregator.export_analytics_data(
                        self.workspace_id,
                        start_date,
                        end_date,
                        "json",
                        db,
                    )
                    results["data_export"] = {
                        "status": "PASS",
                        "content_type": export_data["content_type"],
                        "data_size": len(export_data["data"]),
                    }
                    logger.info("✅ Data export - PASS")
                except Exception as e:
                    results["data_export"] = {"status": "FAIL", "error": str(e)}
                    logger.error(f"❌ Data export - FAIL: {e}")

        except Exception as e:
            results["setup_error"] = {"status": "FAIL", "error": str(e)}
            logger.error(f"❌ Data aggregator setup - FAIL: {e}")

        return results

    async def test_realtime_system(self):
        """Test the real-time analytics system."""
        logger.info("Testing real-time analytics system...")

        results = {}

        try:
            # Initialize the real-time service (if not already initialized)
            if not realtime_service.is_initialized:
                await realtime_service.initialize()

            # Test metric publishing
            try:
                from core.realtime_analytics import RealtimeMetrics

                test_metric = RealtimeMetrics(
                    timestamp=datetime.now(UTC),
                    workspace_id=self.workspace_id,
                    campaign_id=self.campaign_id,
                    metric_type="clicks",
                    value=150.0,
                    metadata={"source": "test"},
                )

                await realtime_service.publish_metric_update(
                    self.workspace_id,
                    test_metric,
                )
                results["metric_publishing"] = {"status": "PASS"}
                logger.info("✅ Metric publishing - PASS")
            except Exception as e:
                results["metric_publishing"] = {"status": "FAIL", "error": str(e)}
                logger.error(f"❌ Metric publishing - FAIL: {e}")

            # Test alert publishing
            try:
                await realtime_service.publish_alert(
                    self.workspace_id,
                    "test_alert",
                    "Test alert message",
                    {"test": "data"},
                    "warning",
                )
                results["alert_publishing"] = {"status": "PASS"}
                logger.info("✅ Alert publishing - PASS")
            except Exception as e:
                results["alert_publishing"] = {"status": "FAIL", "error": str(e)}
                logger.error(f"❌ Alert publishing - FAIL: {e}")

            # Test connection stats
            try:
                stats = await realtime_service.get_connection_stats()
                results["connection_stats"] = {
                    "status": "PASS",
                    "is_initialized": stats.get("is_initialized", False),
                    "websocket_connections": stats.get(
                        "active_websocket_connections",
                        0,
                    ),
                }
                logger.info("✅ Connection stats - PASS")
            except Exception as e:
                results["connection_stats"] = {"status": "FAIL", "error": str(e)}
                logger.error(f"❌ Connection stats - FAIL: {e}")

        except Exception as e:
            results["initialization"] = {"status": "FAIL", "error": str(e)}
            logger.error(f"❌ Real-time system initialization - FAIL: {e}")

        return results

    async def test_websocket_connection(self):
        """Test WebSocket connection functionality."""
        logger.info("Testing WebSocket connections...")

        results = {}

        try:
            ws_url = f"{self.ws_url}/dashboard/ws?workspace_id={self.workspace_id}&token={self.test_token}"

            # Test connection establishment
            try:
                async with websockets.connect(ws_url, timeout=10) as websocket:
                    results["connection"] = {"status": "PASS"}
                    logger.info("✅ WebSocket connection - PASS")

                    # Test sending a message
                    try:
                        test_message = {
                            "type": "ping",
                            "timestamp": datetime.now(UTC).isoformat(),
                        }
                        await websocket.send(json.dumps(test_message))

                        # Wait for response
                        response = await asyncio.wait_for(websocket.recv(), timeout=5)
                        response_data = json.loads(response)

                        if response_data.get("type") == "pong":
                            results["message_exchange"] = {"status": "PASS"}
                            logger.info("✅ WebSocket message exchange - PASS")
                        else:
                            results["message_exchange"] = {
                                "status": "FAIL",
                                "error": f"Unexpected response: {response_data}",
                            }
                            logger.error("❌ WebSocket message exchange - FAIL")

                    except TimeoutError:
                        results["message_exchange"] = {"status": "TIMEOUT"}
                        logger.error("⏰ WebSocket message exchange - TIMEOUT")
                    except Exception as e:
                        results["message_exchange"] = {
                            "status": "FAIL",
                            "error": str(e),
                        }
                        logger.error(f"❌ WebSocket message exchange - FAIL: {e}")

            except (
                websockets.exceptions.ConnectionClosed,
                websockets.exceptions.InvalidURI,
                OSError,
            ) as e:
                results["connection"] = {"status": "FAIL", "error": str(e)}
                logger.error(f"❌ WebSocket connection - FAIL: {e}")
            except TimeoutError:
                results["connection"] = {"status": "TIMEOUT"}
                logger.error("⏰ WebSocket connection - TIMEOUT")

        except Exception as e:
            results["setup_error"] = {"status": "FAIL", "error": str(e)}
            logger.error(f"❌ WebSocket setup - FAIL: {e}")

        return results

    def print_test_results(self, results):
        """Print formatted test results."""
        logger.info("\n" + "=" * 60)
        logger.info("DASHBOARD TEST RESULTS SUMMARY")
        logger.info("=" * 60)

        total_tests = 0
        passed_tests = 0

        for category, tests in results.items():
            logger.info(f"\n📊 {category.upper().replace('_', ' ')}")
            logger.info("-" * 40)

            if isinstance(tests, dict):
                for test_name, result in tests.items():
                    total_tests += 1
                    status = result.get("status", "UNKNOWN")

                    if status == "PASS":
                        passed_tests += 1
                        logger.info(f"  ✅ {test_name}: {status}")
                    elif status == "FAIL":
                        logger.info(
                            f"  ❌ {test_name}: {status} - {result.get('error', 'No error details')}",
                        )
                    elif status == "TIMEOUT":
                        logger.info(f"  ⏰ {test_name}: {status}")
                    else:
                        logger.info(f"  ❓ {test_name}: {status}")

        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0

        logger.info("\n" + "=" * 60)
        logger.info(
            f"OVERALL RESULTS: {passed_tests}/{total_tests} tests passed ({success_rate:.1f}%)",
        )

        if success_rate >= 80:
            logger.info("🎉 DASHBOARD SYSTEM: HEALTHY")
        elif success_rate >= 60:
            logger.info("⚠️  DASHBOARD SYSTEM: NEEDS ATTENTION")
        else:
            logger.info("🚨 DASHBOARD SYSTEM: CRITICAL ISSUES")

        logger.info("=" * 60)


async def main():
    """Run the dashboard test suite."""
    tester = DashboardTester()

    try:
        results = await tester.run_all_tests()
        return results
    except KeyboardInterrupt:
        logger.info("\nTests interrupted by user")
    except Exception as e:
        logger.error(f"Test suite failed: {e}")
        raise


if __name__ == "__main__":
    # Run the test suite
    asyncio.run(main())
