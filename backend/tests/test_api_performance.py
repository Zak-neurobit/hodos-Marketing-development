"""Performance tests for API endpoints."""
import pytest
import asyncio
from datetime import datetime, timedelta
from httpx import AsyncClient

from tests.base import APITestBase
from tests.test_utils import PerformanceTimer, APILoadTester, DataGenerator
from tests.factories import CampaignFactory, AnalyticsFactory


class TestAPIPerformance(APITestBase):
    """Test API performance and scalability."""
    
    @pytest.mark.performance
    @pytest.mark.slow
    async def test_campaign_list_performance(self, auth_headers, test_workspace, performance_timer):
        """Test campaign listing performance with large datasets."""
        # Create many campaigns
        campaign_count = 1000
        
        with performance_timer("Creating 1000 campaigns"):
            tasks = []
            for i in range(campaign_count):
                campaign_data = CampaignFactory.create_campaign_data(
                    workspace_id=str(test_workspace.id),
                    name=f"Performance Test Campaign {i}"
                )
                tasks.append(
                    self.client.post(
                        "/api/campaigns/",
                        json=campaign_data,
                        headers=auth_headers
                    )
                )
                
                # Batch requests to avoid overwhelming the server
                if len(tasks) >= 50:
                    await asyncio.gather(*tasks)
                    tasks = []
            
            if tasks:
                await asyncio.gather(*tasks)
        
        # Test pagination performance
        page_sizes = [10, 50, 100, 200]
        
        for page_size in page_sizes:
            with performance_timer(f"Fetching {page_size} campaigns") as timer:
                response = await self.client.get(
                    f"/api/campaigns/?workspace_id={test_workspace.id}&size={page_size}",
                    headers=auth_headers
                )
                data = self.assert_response_ok(response)
                assert len(data["items"]) == page_size
                
            # Performance assertion
            assert timer.elapsed_ms < 1000, f"Listing {page_size} campaigns took too long: {timer.elapsed_ms}ms"
    
    @pytest.mark.performance
    async def test_analytics_query_performance(self, auth_headers, test_workspace, performance_timer):
        """Test analytics query performance with complex queries."""
        # Create campaigns with metrics
        campaigns = []
        for i in range(10):
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=str(test_workspace.id),
                name=f"Analytics Test Campaign {i}"
            )
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            campaigns.append(self.assert_response_ok(response, 201))
        
        # Complex analytics query
        query = {
            "workspace_id": str(test_workspace.id),
            "campaign_ids": [c["id"] for c in campaigns],
            "metrics": ["impressions", "clicks", "conversions", "spend", "ctr", "cpc", "cpa", "roas"],
            "dimensions": ["date", "platform", "campaign", "ad_group"],
            "date_range": {
                "start": (datetime.utcnow() - timedelta(days=90)).isoformat(),
                "end": datetime.utcnow().isoformat()
            },
            "granularity": "daily",
            "filters": {
                "platforms": ["facebook", "google", "linkedin"]
            }
        }
        
        with performance_timer("Complex analytics query") as timer:
            response = await self.client.post(
                "/api/analytics/query",
                json=query,
                headers=auth_headers
            )
            data = self.assert_response_ok(response)
        
        # Performance assertions
        assert timer.elapsed_ms < 3000, f"Analytics query took too long: {timer.elapsed_ms}ms"
        assert "processing_time_ms" in data
        assert data["processing_time_ms"] < 2000
    
    @pytest.mark.performance
    async def test_ai_content_generation_performance(self, auth_headers, test_workspace, performance_timer):
        """Test AI content generation performance."""
        content_requests = [
            {
                "content_type": "social_post",
                "platform": "facebook",
                "prompt": "Create an engaging post about our summer sale",
                "variations": 5
            },
            {
                "content_type": "email_subject",
                "prompt": "Subject line for product launch announcement",
                "variations": 10
            },
            {
                "content_type": "ad_copy",
                "platform": "google",
                "prompt": "Create search ad copy for marketing software",
                "variations": 3
            }
        ]
        
        for request in content_requests:
            request["workspace_id"] = str(test_workspace.id)
            
            with performance_timer(f"AI generation: {request['content_type']} x{request.get('variations', 1)}") as timer:
                response = await self.client.post(
                    "/api/ai/content/generate",
                    json=request,
                    headers=auth_headers
                )
                data = self.assert_response_ok(response)
            
            # Performance assertion based on content type
            max_time = 5000 if request.get("variations", 1) > 5 else 3000
            assert timer.elapsed_ms < max_time, f"AI generation took too long: {timer.elapsed_ms}ms"
    
    @pytest.mark.performance
    @pytest.mark.slow
    async def test_concurrent_user_load(self, auth_headers, test_workspace, api_load_tester):
        """Test API behavior under concurrent user load."""
        # Test different endpoints
        endpoints = [
            ("/api/campaigns/", "GET"),
            ("/api/analytics/summary", "GET"),
            ("/api/platforms/", "GET"),
            ("/api/workspaces/", "GET")
        ]
        
        results = {}
        
        for endpoint, method in endpoints:
            # Add query params for GET requests
            if method == "GET" and "workspace_id" not in endpoint:
                endpoint += f"?workspace_id={test_workspace.id}"
            
            metrics = await api_load_tester.run_concurrent_requests(
                endpoint=endpoint,
                method=method,
                headers=auth_headers,
                num_requests=100,
                max_concurrent=20
            )
            
            results[endpoint] = metrics
            
            # Performance assertions
            assert metrics["success_rate"] >= 95, f"Low success rate for {endpoint}: {metrics['success_rate']}%"
            assert metrics["avg_response_time"] < 0.5, f"High avg response time for {endpoint}: {metrics['avg_response_time']}s"
            assert metrics["p95_response_time"] < 1.0, f"High p95 response time for {endpoint}: {metrics['p95_response_time']}s"
        
        return results
    
    @pytest.mark.performance
    async def test_bulk_operations_performance(self, auth_headers, test_workspace, performance_timer):
        """Test performance of bulk operations."""
        # Create campaigns for bulk operations
        campaign_ids = []
        for i in range(50):
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=str(test_workspace.id),
                name=f"Bulk Test Campaign {i}"
            )
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            campaign = self.assert_response_ok(response, 201)
            campaign_ids.append(campaign["id"])
        
        # Test bulk activation
        with performance_timer("Bulk activate 50 campaigns") as timer:
            response = await self.client.post(
                "/api/campaigns/bulk/activate",
                json={"campaign_ids": campaign_ids},
                headers=auth_headers
            )
            result = self.assert_response_ok(response)
            assert result["activated"] == 50
        
        assert timer.elapsed_ms < 5000, f"Bulk activation took too long: {timer.elapsed_ms}ms"
        
        # Test bulk metrics retrieval
        with performance_timer("Bulk metrics for 50 campaigns") as timer:
            response = await self.client.post(
                "/api/campaigns/bulk/metrics",
                json={"campaign_ids": campaign_ids},
                headers=auth_headers
            )
            metrics = self.assert_response_ok(response)
            assert len(metrics["campaigns"]) == 50
        
        assert timer.elapsed_ms < 3000, f"Bulk metrics retrieval took too long: {timer.elapsed_ms}ms"
    
    @pytest.mark.performance
    async def test_search_performance(self, auth_headers, test_workspace, performance_timer):
        """Test search functionality performance."""
        # Create searchable content
        search_terms = ["marketing", "digital", "campaign", "automation", "analytics"]
        
        for i in range(100):
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=str(test_workspace.id),
                name=f"{search_terms[i % len(search_terms)]} Campaign {i}",
                description=f"Description with {search_terms[(i + 1) % len(search_terms)]}"
            )
            await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
        
        # Test search performance
        for term in search_terms:
            with performance_timer(f"Search for '{term}'") as timer:
                response = await self.client.get(
                    f"/api/campaigns/search?q={term}&workspace_id={test_workspace.id}",
                    headers=auth_headers
                )
                results = self.assert_response_ok(response)
                assert len(results["items"]) > 0
            
            assert timer.elapsed_ms < 500, f"Search took too long: {timer.elapsed_ms}ms"
    
    @pytest.mark.performance
    async def test_report_generation_performance(self, auth_headers, test_workspace, performance_timer):
        """Test report generation performance."""
        # Create data for reporting
        campaign_ids = []
        for i in range(5):
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=str(test_workspace.id),
                name=f"Report Test Campaign {i}"
            )
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            campaign = self.assert_response_ok(response, 201)
            campaign_ids.append(campaign["id"])
        
        # Test different report types
        report_types = ["summary", "detailed", "executive"]
        
        for report_type in report_types:
            report_request = {
                "workspace_id": str(test_workspace.id),
                "campaign_ids": campaign_ids,
                "report_type": report_type,
                "date_range": {
                    "start": (datetime.utcnow() - timedelta(days=30)).isoformat(),
                    "end": datetime.utcnow().isoformat()
                },
                "format": "pdf"
            }
            
            with performance_timer(f"Generate {report_type} report") as timer:
                response = await self.client.post(
                    "/api/reports/generate",
                    json=report_request,
                    headers=auth_headers
                )
                result = self.assert_response_ok(response, 202)
                assert "report_id" in result
            
            # Async report generation should respond quickly
            assert timer.elapsed_ms < 1000, f"Report request took too long: {timer.elapsed_ms}ms"
    
    @pytest.mark.performance
    async def test_cache_effectiveness(self, auth_headers, test_workspace, performance_timer):
        """Test caching effectiveness for repeated requests."""
        endpoint = f"/api/analytics/summary?workspace_id={test_workspace.id}"
        
        # First request (cache miss)
        with performance_timer("First request (no cache)") as timer1:
            response = await self.client.get(endpoint, headers=auth_headers)
            data1 = self.assert_response_ok(response)
        
        # Second request (cache hit)
        with performance_timer("Second request (cached)") as timer2:
            response = await self.client.get(endpoint, headers=auth_headers)
            data2 = self.assert_response_ok(response)
        
        # Cache should make second request significantly faster
        assert timer2.elapsed_ms < timer1.elapsed_ms * 0.5, \
            f"Cache not effective: {timer2.elapsed_ms}ms vs {timer1.elapsed_ms}ms"
        
        # Data should be identical
        assert data1 == data2
    
    @pytest.mark.performance
    @pytest.mark.slow
    async def test_database_connection_pooling(self, auth_headers, test_workspace, api_load_tester):
        """Test database connection pooling under load."""
        # Endpoint that requires database access
        endpoint = f"/api/campaigns/?workspace_id={test_workspace.id}"
        
        # Run multiple concurrent requests to test connection pooling
        metrics = await api_load_tester.run_concurrent_requests(
            endpoint=endpoint,
            method="GET",
            headers=auth_headers,
            num_requests=200,
            max_concurrent=50
        )
        
        # With proper connection pooling, should handle high concurrency
        assert metrics["success_rate"] >= 98, f"Low success rate: {metrics['success_rate']}%"
        assert metrics["requests_per_second"] > 50, f"Low throughput: {metrics['requests_per_second']} RPS"
        
        # No request should take extremely long (connection timeout indicator)
        assert metrics["max_response_time"] < 5.0, f"Max response time too high: {metrics['max_response_time']}s"