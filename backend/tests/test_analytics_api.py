"""Tests for analytics API endpoints."""
import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient

from tests.base import APITestBase, TestDataFactory, MockResponseGenerator


class TestAnalyticsAPI(APITestBase):
    """Test analytics endpoints."""
    
    @pytest.fixture
    async def workspace(self, test_user):
        """Create a test workspace."""
        return await self.create_test_workspace(test_user)
    
    @pytest.fixture
    async def analytics_query(self, workspace):
        """Get analytics query test data."""
        return TestDataFactory.analytics_query_data(
            workspace_id=str(workspace.id)
        )
    
    async def test_get_analytics_summary(self, auth_headers, workspace):
        """Test getting analytics summary."""
        response = await self.client.get(
            f"/api/analytics/summary?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "total_impressions" in data
        assert "total_clicks" in data
        assert "total_conversions" in data
        assert "total_spend" in data
        assert "average_ctr" in data
        assert "average_cpc" in data
        assert "average_roas" in data
        assert "period_comparison" in data
    
    async def test_query_analytics(self, auth_headers, analytics_query):
        """Test querying analytics data."""
        response = await self.client.post(
            "/api/analytics/query",
            json=analytics_query,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "data" in data
        assert "summary" in data
        assert "charts" in data
        
        # Verify data structure
        if data["data"]:
            item = data["data"][0]
            for metric in analytics_query["metrics"]:
                assert metric in item
            for dimension in analytics_query["dimensions"]:
                assert dimension in item
    
    async def test_analytics_date_range_validation(self, auth_headers, analytics_query):
        """Test date range validation."""
        # Future date range
        invalid_query = analytics_query.copy()
        invalid_query["date_range"]["start"] = (datetime.utcnow() + timedelta(days=1)).isoformat()
        
        response = await self.client.post(
            "/api/analytics/query",
            json=invalid_query,
            headers=auth_headers
        )
        self.assert_validation_error(response, "date_range")
        
        # Invalid date range (end before start)
        invalid_query = analytics_query.copy()
        invalid_query["date_range"]["end"] = (datetime.utcnow() - timedelta(days=60)).isoformat()
        invalid_query["date_range"]["start"] = (datetime.utcnow() - timedelta(days=30)).isoformat()
        
        response = await self.client.post(
            "/api/analytics/query",
            json=invalid_query,
            headers=auth_headers
        )
        self.assert_validation_error(response, "date_range")
    
    async def test_real_time_analytics(self, auth_headers, workspace):
        """Test real-time analytics endpoint."""
        response = await self.client.get(
            f"/api/analytics/realtime?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "active_campaigns" in data
        assert "current_spend_rate" in data
        assert "live_impressions" in data
        assert "live_clicks" in data
        assert "recent_conversions" in data
        assert "timestamp" in data
    
    async def test_campaign_analytics(self, auth_headers, workspace):
        """Test campaign-specific analytics."""
        # Assuming we have a campaign ID
        campaign_id = "test-campaign-123"
        
        response = await self.client.get(
            f"/api/analytics/campaigns/{campaign_id}?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "campaign_id" in data
        assert "metrics" in data
        assert "trend_data" in data
        assert "platform_breakdown" in data
        assert "audience_insights" in data
    
    async def test_platform_analytics(self, auth_headers, workspace):
        """Test platform-specific analytics."""
        platforms = ["facebook", "google", "linkedin", "tiktok"]
        
        for platform in platforms:
            response = await self.client.get(
                f"/api/analytics/platforms/{platform}?workspace_id={workspace.id}",
                headers=auth_headers
            )
            
            data = self.assert_response_ok(response)
            assert data["platform"] == platform
            assert "metrics" in data
            assert "top_campaigns" in data
            assert "optimization_score" in data
    
    async def test_conversion_funnel_analytics(self, auth_headers, workspace):
        """Test conversion funnel analytics."""
        response = await self.client.get(
            f"/api/analytics/funnel?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "stages" in data
        assert len(data["stages"]) > 0
        
        # Verify funnel structure
        for stage in data["stages"]:
            assert "name" in stage
            assert "visitors" in stage
            assert "conversion_rate" in stage
            assert "drop_off_rate" in stage
    
    async def test_attribution_analytics(self, auth_headers, workspace):
        """Test attribution analytics."""
        response = await self.client.get(
            f"/api/analytics/attribution?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "attribution_models" in data
        assert "first_touch" in data["attribution_models"]
        assert "last_touch" in data["attribution_models"]
        assert "linear" in data["attribution_models"]
        assert "time_decay" in data["attribution_models"]
        assert "data_driven" in data["attribution_models"]
    
    async def test_cohort_analytics(self, auth_headers, analytics_query):
        """Test cohort analytics."""
        cohort_query = {
            "cohort_type": "acquisition_date",
            "metrics": ["retention", "revenue", "ltv"],
            "date_range": analytics_query["date_range"],
            "workspace_id": analytics_query["workspace_id"]
        }
        
        response = await self.client.post(
            "/api/analytics/cohorts",
            json=cohort_query,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "cohorts" in data
        assert "summary" in data
        
        if data["cohorts"]:
            cohort = data["cohorts"][0]
            assert "cohort_date" in cohort
            assert "users" in cohort
            assert "retention_curve" in cohort
    
    async def test_predictive_analytics(self, auth_headers, workspace):
        """Test predictive analytics."""
        response = await self.client.get(
            f"/api/analytics/predictions?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "predictions" in data
        assert "confidence_scores" in data
        
        predictions = data["predictions"]
        assert "next_month_spend" in predictions
        assert "expected_conversions" in predictions
        assert "recommended_budget_adjustment" in predictions
    
    async def test_export_analytics(self, auth_headers, analytics_query):
        """Test exporting analytics data."""
        export_formats = ["csv", "excel", "pdf"]
        
        for format in export_formats:
            response = await self.client.post(
                f"/api/analytics/export?format={format}",
                json=analytics_query,
                headers=auth_headers
            )
            
            data = self.assert_response_ok(response, 202)
            assert "export_id" in data
            assert "status" in data
            assert data["status"] == "processing"
            assert "download_url" in data or "estimated_time" in data
    
    async def test_custom_metrics(self, auth_headers, workspace):
        """Test custom metrics creation and retrieval."""
        # Create custom metric
        custom_metric = {
            "name": "Cost Per Quality Lead",
            "formula": "spend / quality_leads",
            "workspace_id": str(workspace.id),
            "description": "Cost per lead that meets quality criteria"
        }
        
        response = await self.client.post(
            "/api/analytics/metrics/custom",
            json=custom_metric,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        metric_id = data["id"]
        
        # Query with custom metric
        query = TestDataFactory.analytics_query_data(
            workspace_id=str(workspace.id),
            metrics=["impressions", "clicks", f"custom:{metric_id}"]
        )
        
        response = await self.client.post(
            "/api/analytics/query",
            json=query,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert f"custom:{metric_id}" in data["data"][0] if data["data"] else True
    
    async def test_analytics_alerts(self, auth_headers, workspace):
        """Test analytics alerts configuration."""
        alert_config = {
            "name": "High CPC Alert",
            "metric": "cpc",
            "condition": "greater_than",
            "threshold": 5.0,
            "workspace_id": str(workspace.id),
            "notification_channels": ["email", "webhook"],
            "frequency": "hourly"
        }
        
        # Create alert
        response = await self.client.post(
            "/api/analytics/alerts",
            json=alert_config,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert data["name"] == alert_config["name"]
        assert "id" in data
        assert data["status"] == "active"
        
        # List alerts
        response = await self.client.get(
            f"/api/analytics/alerts?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert len(data["items"]) >= 1
    
    async def test_analytics_benchmarks(self, auth_headers, workspace):
        """Test industry benchmarks comparison."""
        response = await self.client.get(
            f"/api/analytics/benchmarks?workspace_id={workspace.id}&industry=ecommerce",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "industry" in data
        assert "benchmarks" in data
        assert "your_performance" in data
        assert "comparison" in data
        
        benchmarks = data["benchmarks"]
        assert "average_ctr" in benchmarks
        assert "average_cpc" in benchmarks
        assert "average_conversion_rate" in benchmarks
    
    async def test_analytics_rate_limiting(self, auth_headers, analytics_query):
        """Test rate limiting on analytics endpoints."""
        # Analytics endpoints might have stricter limits
        await self.assert_rate_limited(
            "/api/analytics/query",
            auth_headers,
            limit=50
        )
    
    async def test_analytics_caching(self, auth_headers, analytics_query):
        """Test analytics response caching."""
        # First request
        response1 = await self.client.post(
            "/api/analytics/query",
            json=analytics_query,
            headers=auth_headers
        )
        data1 = self.assert_response_ok(response1)
        
        # Check cache headers
        assert "x-cache-status" in response1.headers
        assert response1.headers["x-cache-status"] == "MISS"
        
        # Second identical request should be cached
        response2 = await self.client.post(
            "/api/analytics/query",
            json=analytics_query,
            headers=auth_headers
        )
        data2 = self.assert_response_ok(response2)
        
        assert "x-cache-status" in response2.headers
        assert response2.headers["x-cache-status"] == "HIT"
        assert data1 == data2