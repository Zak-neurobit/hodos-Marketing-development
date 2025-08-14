"""Comprehensive integration test scenarios for HODOS Marketing Platform."""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.base import APITestBase
from tests.factories import (
    UserFactory, WorkspaceFactory, CampaignFactory, 
    ContentFactory, AnalyticsFactory, BillingFactory, PlatformFactory
)
from tests.test_utils import PerformanceTimer, APILoadTester
from tests.test_validation_helpers import ValidationTestHelper, SecurityTestHelper


class TestCompleteUserJourney(APITestBase):
    """Test complete user journey from signup to campaign launch."""
    
    @pytest.mark.integration
    @pytest.mark.slow
    async def test_full_user_journey(self, client: AsyncClient, db_session: AsyncSession):
        """Test complete user journey through the platform."""
        journey_data = {}
        
        # Step 1: User Registration
        with PerformanceTimer("User Registration"):
            user_data = UserFactory.create_user_data()
            response = await client.post("/api/v1/auth/register", json=user_data)
            data = self.assert_response_ok(response, 201)
            journey_data["user"] = data
            
        # Step 2: Email Verification (simulate)
        with PerformanceTimer("Email Verification"):
            # In real scenario, user would click email link
            # Here we'll simulate verification
            response = await client.post(
                "/api/v1/auth/verify-email",
                json={"token": "simulated_verification_token", "user_id": journey_data["user"]["id"]}
            )
            self.assert_response_ok(response)
        
        # Step 3: Login
        with PerformanceTimer("User Login"):
            login_data = {
                "username": user_data["email"],
                "password": user_data["password"]
            }
            response = await client.post("/api/v1/auth/token", data=login_data)
            token_data = self.assert_response_ok(response)
            auth_headers = {"Authorization": f"Bearer {token_data['access_token']}"}
            journey_data["auth"] = auth_headers
        
        # Step 4: Create Workspace
        with PerformanceTimer("Workspace Creation"):
            workspace_data = WorkspaceFactory.create_workspace_data()
            response = await client.post(
                "/api/workspaces/",
                json=workspace_data,
                headers=auth_headers
            )
            workspace = self.assert_response_ok(response, 201)
            journey_data["workspace"] = workspace
        
        # Step 5: Connect Platform (Facebook)
        with PerformanceTimer("Platform Connection"):
            platform_data = PlatformFactory.create_platform_account(
                platform="facebook",
                workspace_id=workspace["id"]
            )
            response = await client.post(
                "/api/platforms/connect",
                json=platform_data,
                headers=auth_headers
            )
            platform = self.assert_response_ok(response, 201)
            journey_data["platform"] = platform
        
        # Step 6: Set up Billing
        with PerformanceTimer("Billing Setup"):
            billing_data = BillingFactory.create_subscription_data(
                plan="professional",
                workspace_id=workspace["id"]
            )
            # Add payment method
            payment_data = {
                "workspace_id": workspace["id"],
                **BillingFactory.create_invoice_data()["payment_method"]
            }
            response = await client.post(
                "/api/billing/payment-methods",
                json=payment_data,
                headers=auth_headers
            )
            payment_method = self.assert_response_ok(response, 201)
            
            # Create subscription
            billing_data["payment_method_id"] = payment_method["id"]
            response = await client.post(
                "/api/billing/subscriptions",
                json=billing_data,
                headers=auth_headers
            )
            subscription = self.assert_response_ok(response, 201)
            journey_data["subscription"] = subscription
        
        # Step 7: Generate AI Content
        with PerformanceTimer("AI Content Generation"):
            content_request = ContentFactory.create_content_request(
                content_type="social_post",
                workspace_id=workspace["id"]
            )
            response = await client.post(
                "/api/ai/content/generate",
                json=content_request,
                headers=auth_headers
            )
            ai_content = self.assert_response_ok(response)
            journey_data["ai_content"] = ai_content
        
        # Step 8: Create Campaign
        with PerformanceTimer("Campaign Creation"):
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=workspace["id"],
                platforms=["facebook"],
                creative={
                    "ad_format": "image",
                    "primary_text": ai_content["content"],
                    "headline": "Amazing Product Launch",
                    "call_to_action": "LEARN_MORE"
                }
            )
            response = await client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            campaign = self.assert_response_ok(response, 201)
            journey_data["campaign"] = campaign
        
        # Step 9: Launch Campaign
        with PerformanceTimer("Campaign Launch"):
            response = await client.post(
                f"/api/campaigns/{campaign['id']}/activate",
                headers=auth_headers
            )
            activated_campaign = self.assert_response_ok(response)
            assert activated_campaign["status"] == "active"
        
        # Step 10: Check Analytics
        with PerformanceTimer("Analytics Check"):
            # Wait a bit for data to populate (in real scenario)
            await asyncio.sleep(0.5)
            
            response = await client.get(
                f"/api/analytics/campaigns/{campaign['id']}/performance",
                headers=auth_headers
            )
            analytics = self.assert_response_ok(response)
            journey_data["analytics"] = analytics
        
        # Validate complete journey
        assert journey_data["user"]["email"] == user_data["email"]
        assert journey_data["workspace"]["name"] == workspace_data["name"]
        assert journey_data["platform"]["status"] == "connected"
        assert journey_data["subscription"]["status"] == "active"
        assert len(journey_data["ai_content"]["content"]) > 0
        assert journey_data["campaign"]["status"] == "draft"  # Before activation
        assert "impressions" in journey_data["analytics"]
        
        return journey_data


class TestCrossFunctionalScenarios(APITestBase):
    """Test scenarios that span multiple features."""
    
    @pytest.mark.integration
    async def test_multi_platform_campaign_sync(
        self, auth_headers, test_workspace, mock_platform_service
    ):
        """Test creating and syncing campaigns across multiple platforms."""
        platforms = ["facebook", "google", "linkedin"]
        connected_platforms = []
        
        # Connect multiple platforms
        for platform in platforms:
            platform_data = PlatformFactory.create_platform_account(
                platform=platform,
                workspace_id=str(test_workspace.id)
            )
            response = await self.client.post(
                "/api/platforms/connect",
                json=platform_data,
                headers=auth_headers
            )
            connected = self.assert_response_ok(response, 201)
            connected_platforms.append(connected)
        
        # Create multi-platform campaign
        campaign_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id),
            platforms=platforms
        )
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(response, 201)
        
        # Activate campaign
        response = await self.client.post(
            f"/api/campaigns/{campaign['id']}/activate",
            headers=auth_headers
        )
        self.assert_response_ok(response)
        
        # Sync each platform
        sync_results = []
        for platform in connected_platforms:
            response = await self.client.post(
                f"/api/platforms/{platform['connection_id']}/sync",
                headers=auth_headers
            )
            sync_result = self.assert_response_ok(response, 202)
            sync_results.append(sync_result)
        
        # Get consolidated analytics
        response = await self.client.get(
            f"/api/analytics/campaigns/{campaign['id']}/cross-platform",
            headers=auth_headers
        )
        analytics = self.assert_response_ok(response)
        
        # Validate cross-platform data
        assert len(analytics["platforms"]) == len(platforms)
        for platform in platforms:
            assert platform in analytics["platforms"]
            assert "metrics" in analytics["platforms"][platform]
    
    @pytest.mark.integration
    async def test_ai_powered_campaign_optimization(
        self, auth_headers, test_workspace, test_campaign
    ):
        """Test AI-powered campaign optimization workflow."""
        
        # Generate initial content variations
        content_request = ContentFactory.create_content_request(
            content_type="ad_copy",
            workspace_id=str(test_workspace.id),
            variations=5
        )
        response = await self.client.post(
            "/api/ai/content/generate",
            json=content_request,
            headers=auth_headers
        )
        content_variations = self.assert_response_ok(response)
        
        # Create A/B test with variations
        ab_test_data = {
            "campaign_id": str(test_campaign.id),
            "name": "AI Content Test",
            "variations": [
                {
                    "name": f"Variation {i}",
                    "content": var["content"],
                    "weight": 20  # Equal split
                }
                for i, var in enumerate(content_variations["variations"])
            ]
        }
        response = await self.client.post(
            "/api/campaigns/ab-tests",
            json=ab_test_data,
            headers=auth_headers
        )
        ab_test = self.assert_response_ok(response, 201)
        
        # Simulate performance data collection
        await asyncio.sleep(0.5)
        
        # Get AI optimization recommendations
        response = await self.client.get(
            f"/api/ai/optimization/campaigns/{test_campaign.id}/recommendations",
            headers=auth_headers
        )
        recommendations = self.assert_response_ok(response)
        
        # Apply top recommendation
        if recommendations["recommendations"]:
            top_rec = recommendations["recommendations"][0]
            response = await self.client.post(
                f"/api/ai/optimization/apply",
                json={
                    "campaign_id": str(test_campaign.id),
                    "recommendation_id": top_rec["id"]
                },
                headers=auth_headers
            )
            applied = self.assert_response_ok(response)
            assert applied["status"] == "applied"
    
    @pytest.mark.integration
    async def test_budget_alert_workflow(
        self, auth_headers, test_workspace, test_campaign
    ):
        """Test budget monitoring and alert workflow."""
        
        # Set budget alert
        alert_data = {
            "workspace_id": str(test_workspace.id),
            "type": "budget_threshold",
            "config": {
                "threshold_percentage": 80,
                "notification_channels": ["email", "webhook"],
                "campaign_ids": [str(test_campaign.id)]
            }
        }
        response = await self.client.post(
            "/api/alerts/create",
            json=alert_data,
            headers=auth_headers
        )
        alert = self.assert_response_ok(response, 201)
        
        # Simulate spend approaching threshold
        spend_data = {
            "campaign_id": str(test_campaign.id),
            "amount": test_campaign.budget["total"] * 0.85,
            "timestamp": datetime.utcnow().isoformat()
        }
        response = await self.client.post(
            "/api/analytics/record-spend",
            json=spend_data,
            headers=auth_headers
        )
        self.assert_response_ok(response)
        
        # Check if alert was triggered
        response = await self.client.get(
            f"/api/alerts/{alert['id']}/history",
            headers=auth_headers
        )
        alert_history = self.assert_response_ok(response)
        
        assert len(alert_history["triggers"]) > 0
        assert alert_history["triggers"][0]["reason"] == "budget_threshold_exceeded"


class TestErrorRecoveryScenarios(APITestBase):
    """Test error handling and recovery scenarios."""
    
    @pytest.mark.integration
    async def test_platform_connection_recovery(
        self, auth_headers, test_workspace
    ):
        """Test recovery from platform connection failures."""
        
        # Attempt connection with invalid credentials
        invalid_platform_data = PlatformFactory.create_platform_account(
            platform="facebook",
            workspace_id=str(test_workspace.id),
            credentials={
                "access_token": "invalid_token",
                "account_id": "invalid_account"
            }
        )
        
        response = await self.client.post(
            "/api/platforms/connect",
            json=invalid_platform_data,
            headers=auth_headers
        )
        self.assert_error_response(response, 400)
        
        # Check error was logged
        response = await self.client.get(
            f"/api/workspaces/{test_workspace.id}/activity-log",
            headers=auth_headers
        )
        activity_log = self.assert_response_ok(response)
        
        error_events = [
            event for event in activity_log["events"] 
            if event["type"] == "platform_connection_failed"
        ]
        assert len(error_events) > 0
        
        # Retry with valid credentials
        valid_platform_data = PlatformFactory.create_platform_account(
            platform="facebook",
            workspace_id=str(test_workspace.id)
        )
        
        response = await self.client.post(
            "/api/platforms/connect",
            json=valid_platform_data,
            headers=auth_headers
        )
        platform = self.assert_response_ok(response, 201)
        assert platform["status"] == "connected"
    
    @pytest.mark.integration
    async def test_payment_failure_recovery(
        self, auth_headers, test_workspace, mock_stripe
    ):
        """Test recovery from payment failures."""
        
        # Create subscription with payment that will fail
        payment_data = BillingFactory.create_invoice_data()["payment_method"]
        payment_data["card_number"] = "4000000000000002"  # Stripe test card that declines
        
        response = await self.client.post(
            "/api/billing/payment-methods",
            json={
                "workspace_id": str(test_workspace.id),
                **payment_data
            },
            headers=auth_headers
        )
        payment_method = self.assert_response_ok(response, 201)
        
        # Attempt subscription
        subscription_data = {
            "workspace_id": str(test_workspace.id),
            "plan": "professional",
            "billing_cycle": "monthly",
            "payment_method_id": payment_method["id"]
        }
        
        response = await self.client.post(
            "/api/billing/subscriptions",
            json=subscription_data,
            headers=auth_headers
        )
        self.assert_error_response(response, 402, "Payment failed")
        
        # Check workspace status
        response = await self.client.get(
            f"/api/workspaces/{test_workspace.id}",
            headers=auth_headers
        )
        workspace = self.assert_response_ok(response)
        assert workspace["billing_status"] == "payment_failed"
        
        # Update payment method
        new_payment_data = BillingFactory.create_invoice_data()["payment_method"]
        response = await self.client.put(
            f"/api/billing/payment-methods/{payment_method['id']}",
            json=new_payment_data,
            headers=auth_headers
        )
        updated_payment = self.assert_response_ok(response)
        
        # Retry subscription
        response = await self.client.post(
            "/api/billing/subscriptions/retry",
            json={"payment_method_id": updated_payment["id"]},
            headers=auth_headers
        )
        subscription = self.assert_response_ok(response, 201)
        assert subscription["status"] == "active"


class TestPerformanceScenarios(APITestBase):
    """Test performance under various load conditions."""
    
    @pytest.mark.performance
    @pytest.mark.slow
    async def test_high_volume_campaign_creation(
        self, auth_headers, test_workspace, api_load_tester
    ):
        """Test system performance with high volume of campaigns."""
        
        # Generate campaign data
        campaign_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id)
        )
        
        # Run load test
        results = await api_load_tester.run_concurrent_requests(
            endpoint="/api/campaigns/",
            method="POST",
            headers=auth_headers,
            json_data=campaign_data,
            num_requests=100,
            max_concurrent=20
        )
        
        # Assert performance metrics
        assert results["success_rate"] >= 95  # At least 95% success
        assert results["avg_response_time"] < 0.5  # Under 500ms average
        assert results["p95_response_time"] < 1.0  # 95th percentile under 1s
    
    @pytest.mark.performance
    async def test_analytics_query_performance(
        self, auth_headers, test_workspace, test_campaign
    ):
        """Test analytics query performance with large datasets."""
        
        # Generate historical data
        metrics_data = AnalyticsFactory.create_metrics_data(days=365)
        
        # Bulk insert metrics (simulate)
        for metric in metrics_data[:30]:  # Insert sample data
            await self.client.post(
                "/api/analytics/metrics",
                json={
                    "campaign_id": str(test_campaign.id),
                    **metric
                },
                headers=auth_headers
            )
        
        # Test various query complexities
        queries = [
            {
                "name": "Simple daily query",
                "params": {
                    "campaign_id": str(test_campaign.id),
                    "date_range": "last_7_days",
                    "granularity": "daily"
                },
                "expected_time": 0.2
            },
            {
                "name": "Complex aggregation",
                "params": {
                    "workspace_id": str(test_workspace.id),
                    "date_range": "last_90_days",
                    "granularity": "daily",
                    "group_by": ["platform", "campaign"],
                    "metrics": ["impressions", "clicks", "spend", "conversions"]
                },
                "expected_time": 0.5
            },
            {
                "name": "Year-over-year comparison",
                "params": {
                    "workspace_id": str(test_workspace.id),
                    "date_range": "last_365_days",
                    "comparison": "year_over_year",
                    "granularity": "monthly"
                },
                "expected_time": 1.0
            }
        ]
        
        for query in queries:
            with PerformanceTimer(query["name"]) as timer:
                response = await self.client.get(
                    "/api/analytics/query",
                    params=query["params"],
                    headers=auth_headers
                )
                self.assert_response_ok(response)
            
            assert timer.elapsed_ms < query["expected_time"] * 1000


class TestSecurityScenarios(APITestBase):
    """Test security-focused scenarios."""
    
    @pytest.mark.security
    async def test_injection_attack_prevention(
        self, auth_headers, test_workspace
    ):
        """Test prevention of various injection attacks."""
        
        # Get malicious payloads
        security_helper = SecurityTestHelper()
        malicious_inputs = security_helper.generate_malicious_inputs()
        
        vulnerable_endpoints = [
            {
                "endpoint": "/api/campaigns/",
                "method": "POST",
                "inject_field": "name",
                "base_data": CampaignFactory.create_campaign_data(
                    workspace_id=str(test_workspace.id)
                )
            },
            {
                "endpoint": "/api/workspaces/search",
                "method": "GET",
                "inject_param": "query",
                "base_params": {}
            },
            {
                "endpoint": "/api/ai/content/generate",
                "method": "POST",
                "inject_field": "prompt",
                "base_data": ContentFactory.create_content_request(
                    workspace_id=str(test_workspace.id)
                )
            }
        ]
        
        for endpoint_config in vulnerable_endpoints:
            for malicious_input in malicious_inputs[:5]:  # Test subset
                if endpoint_config["method"] == "POST":
                    test_data = endpoint_config["base_data"].copy()
                    test_data[endpoint_config["inject_field"]] = malicious_input["payload"]
                    
                    response = await self.client.post(
                        endpoint_config["endpoint"],
                        json=test_data,
                        headers=auth_headers
                    )
                else:
                    params = endpoint_config["base_params"].copy()
                    params[endpoint_config["inject_param"]] = malicious_input["payload"]
                    
                    response = await self.client.get(
                        endpoint_config["endpoint"],
                        params=params,
                        headers=auth_headers
                    )
                
                # Should either validate and reject or safely handle
                assert response.status_code in [400, 422]  # Bad request or validation error
                
                # Ensure no sensitive data in error
                if response.status_code != 204:
                    error_data = response.json()
                    assert "stack" not in str(error_data).lower()
                    assert "traceback" not in str(error_data).lower()
    
    @pytest.mark.security
    async def test_rate_limiting_enforcement(
        self, auth_headers, test_workspace
    ):
        """Test rate limiting is properly enforced."""
        
        rate_limited_endpoints = [
            ("/api/ai/content/generate", 10),  # 10 requests per minute
            ("/api/campaigns/", 100),  # 100 requests per minute
            ("/api/auth/token", 5),  # 5 login attempts per minute
        ]
        
        for endpoint, limit in rate_limited_endpoints:
            # Make requests up to limit
            for i in range(limit + 5):  # Go over limit
                if endpoint == "/api/auth/token":
                    response = await self.client.post(
                        endpoint,
                        data={"username": "test@example.com", "password": "test"}
                    )
                else:
                    response = await self.client.get(
                        endpoint,
                        headers=auth_headers
                    )
                
                if response.status_code == 429:
                    # Rate limited
                    data = response.json()
                    assert "rate limit" in data["detail"].lower()
                    assert i >= limit  # Should happen after limit
                    break
            else:
                # Should have been rate limited
                pytest.fail(f"Endpoint {endpoint} was not rate limited after {limit} requests")
    
    @pytest.mark.security
    async def test_authorization_boundaries(
        self, authenticated_clients, db_session
    ):
        """Test authorization boundaries between users and workspaces."""
        
        # Create resources for user1
        user1_client = authenticated_clients["user"]
        user1_headers = user1_client["headers"]
        
        # Create workspace for user1
        workspace1_data = WorkspaceFactory.create_workspace_data(name="User1 Workspace")
        response = await self.client.post(
            "/api/workspaces/",
            json=workspace1_data,
            headers=user1_headers
        )
        workspace1 = self.assert_response_ok(response, 201)
        
        # Create campaign for user1
        campaign1_data = CampaignFactory.create_campaign_data(
            workspace_id=workspace1["id"]
        )
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign1_data,
            headers=user1_headers
        )
        campaign1 = self.assert_response_ok(response, 201)
        
        # Try to access user1's resources as readonly user
        readonly_headers = authenticated_clients["readonly"]["headers"]
        
        # Should not be able to view workspace
        response = await self.client.get(
            f"/api/workspaces/{workspace1['id']}",
            headers=readonly_headers
        )
        self.assert_error_response(response, 403, "Forbidden")
        
        # Should not be able to view campaign
        response = await self.client.get(
            f"/api/campaigns/{campaign1['id']}",
            headers=readonly_headers
        )
        self.assert_error_response(response, 403, "Forbidden")
        
        # Should not be able to modify even with valid data
        response = await self.client.patch(
            f"/api/campaigns/{campaign1['id']}",
            json={"name": "Hacked Campaign"},
            headers=readonly_headers
        )
        self.assert_error_response(response, 403, "Forbidden")