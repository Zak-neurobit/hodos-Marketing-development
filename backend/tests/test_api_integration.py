"""Integration tests for complete API workflows."""
import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.base import APITestBase, TestDataFactory


class TestAPIIntegration(APITestBase):
    """Test complete API workflows across multiple endpoints."""
    
    @pytest.mark.integration
    async def test_complete_campaign_workflow(self, auth_headers, test_user):
        """Test complete campaign creation to performance tracking workflow."""
        # Step 1: Create workspace
        workspace = await self.create_test_workspace(test_user, "Integration Test Workspace")
        
        # Step 2: Connect platform accounts
        platforms = ["facebook", "google"]
        platform_ids = {}
        
        for platform in platforms:
            platform_data = TestDataFactory.platform_integration_data(
                platform=platform,
                workspace_id=str(workspace.id)
            )
            
            response = await self.client.post(
                "/api/platforms/connect",
                json=platform_data,
                headers=auth_headers
            )
            result = self.assert_response_ok(response, 201)
            platform_ids[platform] = result["id"]
        
        # Step 3: Generate AI content for campaign
        content_request = TestDataFactory.ai_content_data(
            workspace_id=str(workspace.id),
            content_type="ad_copy",
            prompt="Create engaging ad copy for a summer sale campaign"
        )
        
        response = await self.client.post(
            "/api/ai/content/generate",
            json=content_request,
            headers=auth_headers
        )
        ai_content = self.assert_response_ok(response)
        
        # Step 4: Create campaign with AI-generated content
        campaign_data = TestDataFactory.campaign_data(
            workspace_id=str(workspace.id),
            name="Summer Sale Campaign",
            platforms=platforms
        )
        campaign_data["creative"]["primary_text"] = ai_content["content"]
        
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(response, 201)
        
        # Step 5: Activate campaign
        response = await self.client.post(
            f"/api/campaigns/{campaign['id']}/activate",
            headers=auth_headers
        )
        activated_campaign = self.assert_response_ok(response)
        assert activated_campaign["status"] == "active"
        
        # Step 6: Retrieve analytics
        response = await self.client.get(
            f"/api/campaigns/{campaign['id']}/metrics",
            headers=auth_headers
        )
        metrics = self.assert_response_ok(response)
        assert "impressions" in metrics
        assert "spend" in metrics
        
        # Step 7: Generate performance report
        report_request = {
            "campaign_ids": [campaign["id"]],
            "date_range": {
                "start": datetime.utcnow().isoformat(),
                "end": (datetime.utcnow() + timedelta(days=1)).isoformat()
            },
            "format": "pdf"
        }
        
        response = await self.client.post(
            "/api/reports/generate",
            json=report_request,
            headers=auth_headers
        )
        report = self.assert_response_ok(response, 202)
        assert "report_id" in report
    
    @pytest.mark.integration
    async def test_multi_channel_campaign_optimization(self, auth_headers, test_user):
        """Test multi-channel campaign with AI optimization."""
        workspace = await self.create_test_workspace(test_user)
        
        # Create campaigns across multiple platforms
        campaigns = []
        platforms = ["facebook", "google", "linkedin", "tiktok"]
        
        for platform in platforms:
            campaign_data = TestDataFactory.campaign_data(
                workspace_id=str(workspace.id),
                name=f"{platform.title()} Campaign",
                platforms=[platform],
                budget={"total": 5000, "daily": 250, "currency": "USD"}
            )
            
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            campaigns.append(self.assert_response_ok(response, 201))
        
        # Activate all campaigns
        campaign_ids = [c["id"] for c in campaigns]
        response = await self.client.post(
            "/api/campaigns/bulk/activate",
            json={"campaign_ids": campaign_ids},
            headers=auth_headers
        )
        self.assert_response_ok(response)
        
        # Request AI optimization suggestions
        response = await self.client.post(
            "/api/ai/optimization/analyze",
            json={
                "workspace_id": str(workspace.id),
                "campaign_ids": campaign_ids,
                "optimization_goals": ["maximize_conversions", "minimize_cpa"]
            },
            headers=auth_headers
        )
        
        suggestions = self.assert_response_ok(response)
        assert "recommendations" in suggestions
        assert len(suggestions["recommendations"]) > 0
        
        # Apply optimization to best performing campaign
        best_campaign_id = suggestions["recommendations"][0]["campaign_id"]
        response = await self.client.post(
            f"/api/campaigns/{best_campaign_id}/optimize",
            json=suggestions["recommendations"][0]["actions"],
            headers=auth_headers
        )
        
        optimized = self.assert_response_ok(response)
        assert optimized["optimization_applied"] == True
    
    @pytest.mark.integration
    async def test_billing_subscription_workflow(self, auth_headers, test_user, mock_stripe):
        """Test complete billing and subscription workflow."""
        # Step 1: Get available plans
        response = await self.client.get(
            "/api/billing/plans",
            headers=auth_headers
        )
        plans = self.assert_response_ok(response)
        assert len(plans) > 0
        
        # Step 2: Add payment method
        payment_data = TestDataFactory.billing_data()["payment_method"]
        response = await self.client.post(
            "/api/billing/payment-methods",
            json=payment_data,
            headers=auth_headers
        )
        payment_method = self.assert_response_ok(response, 201)
        
        # Step 3: Create subscription
        subscription_data = {
            "plan_id": plans[1]["id"],  # Professional plan
            "payment_method_id": payment_method["id"],
            "billing_cycle": "monthly"
        }
        
        response = await self.client.post(
            "/api/billing/subscriptions",
            json=subscription_data,
            headers=auth_headers
        )
        subscription = self.assert_response_ok(response, 201)
        assert subscription["status"] == "active"
        
        # Step 4: Check usage
        response = await self.client.get(
            "/api/billing/usage",
            headers=auth_headers
        )
        usage = self.assert_response_ok(response)
        assert "campaigns_used" in usage
        assert "campaigns_limit" in usage
        
        # Step 5: Download invoice
        response = await self.client.get(
            "/api/billing/invoices",
            headers=auth_headers
        )
        invoices = self.assert_response_ok(response)
        assert len(invoices) > 0
    
    @pytest.mark.integration
    async def test_white_label_client_workflow(self, auth_headers, admin_headers, test_user):
        """Test white label client creation and management."""
        # Step 1: Create white label configuration (admin only)
        white_label_config = {
            "client_name": "Test Agency",
            "domain": "agency.example.com",
            "branding": {
                "logo_url": "https://example.com/logo.png",
                "primary_color": "#007bff",
                "secondary_color": "#6c757d"
            },
            "features": {
                "campaigns": True,
                "analytics": True,
                "ai_content": True,
                "custom_reports": True
            }
        }
        
        response = await self.client.post(
            "/api/white-label/clients",
            json=white_label_config,
            headers=admin_headers
        )
        white_label = self.assert_response_ok(response, 201)
        
        # Step 2: Create client users
        client_users = []
        for i in range(3):
            user_data = {
                "email": f"user{i}@agency.example.com",
                "password": "SecurePass123!",
                "full_name": f"Client User {i}",
                "white_label_id": white_label["id"],
                "role": "user" if i < 2 else "admin"
            }
            
            response = await self.client.post(
                "/api/white-label/users",
                json=user_data,
                headers=admin_headers
            )
            client_users.append(self.assert_response_ok(response, 201))
        
        # Step 3: Login as client user
        client_login = await self.client.post(
            "/api/v1/auth/token",
            data={
                "username": client_users[0]["email"],
                "password": "SecurePass123!"
            }
        )
        client_token = self.assert_response_ok(client_login)
        client_headers = {"Authorization": f"Bearer {client_token['access_token']}"}
        
        # Step 4: Verify white label branding in response
        response = await self.client.get(
            "/api/white-label/branding",
            headers=client_headers
        )
        branding = self.assert_response_ok(response)
        assert branding["client_name"] == white_label_config["client_name"]
        assert branding["branding"] == white_label_config["branding"]
    
    @pytest.mark.integration
    @pytest.mark.slow
    async def test_high_volume_analytics_processing(self, auth_headers, test_user):
        """Test analytics processing with high volume of data."""
        workspace = await self.create_test_workspace(test_user)
        
        # Create multiple campaigns
        campaign_ids = []
        for i in range(10):
            campaign_data = TestDataFactory.campaign_data(
                workspace_id=str(workspace.id),
                name=f"High Volume Campaign {i}"
            )
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            campaign = self.assert_response_ok(response, 201)
            campaign_ids.append(campaign["id"])
        
        # Simulate high volume analytics query
        analytics_query = {
            "workspace_id": str(workspace.id),
            "campaign_ids": campaign_ids,
            "metrics": ["impressions", "clicks", "conversions", "spend", "ctr", "cpc", "roas"],
            "dimensions": ["date", "platform", "campaign", "ad_group", "creative"],
            "date_range": {
                "start": (datetime.utcnow() - timedelta(days=90)).isoformat(),
                "end": datetime.utcnow().isoformat()
            },
            "granularity": "hourly",
            "filters": {
                "min_impressions": 1000,
                "platforms": ["facebook", "google"]
            }
        }
        
        response = await self.client.post(
            "/api/analytics/query",
            json=analytics_query,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "data" in data
        assert "summary" in data
        assert "processing_time_ms" in data
        assert data["processing_time_ms"] < 5000  # Should process within 5 seconds
    
    @pytest.mark.integration
    async def test_competitor_analysis_workflow(self, auth_headers, test_user):
        """Test competitor analysis feature workflow."""
        workspace = await self.create_test_workspace(test_user)
        
        # Step 1: Add competitors to track
        competitors = [
            {"name": "Competitor A", "domain": "competitora.com", "industry": "ecommerce"},
            {"name": "Competitor B", "domain": "competitorb.com", "industry": "ecommerce"},
            {"name": "Competitor C", "domain": "competitorc.com", "industry": "ecommerce"}
        ]
        
        competitor_ids = []
        for competitor in competitors:
            response = await self.client.post(
                f"/api/competitor-analysis/competitors?workspace_id={workspace.id}",
                json=competitor,
                headers=auth_headers
            )
            result = self.assert_response_ok(response, 201)
            competitor_ids.append(result["id"])
        
        # Step 2: Request competitive analysis
        response = await self.client.post(
            "/api/competitor-analysis/analyze",
            json={
                "workspace_id": str(workspace.id),
                "competitor_ids": competitor_ids,
                "analysis_types": ["ad_spend", "creative_trends", "audience_overlap", "keyword_gaps"]
            },
            headers=auth_headers
        )
        
        analysis = self.assert_response_ok(response, 202)
        assert "analysis_id" in analysis
        
        # Step 3: Get analysis results
        response = await self.client.get(
            f"/api/competitor-analysis/results/{analysis['analysis_id']}",
            headers=auth_headers
        )
        
        results = self.assert_response_ok(response)
        assert "competitors" in results
        assert "insights" in results
        assert "recommendations" in results
    
    @pytest.mark.integration
    async def test_api_error_recovery(self, auth_headers, test_user):
        """Test API error handling and recovery scenarios."""
        workspace = await self.create_test_workspace(test_user)
        
        # Test 1: Invalid campaign creation with recovery
        invalid_campaign = {
            "name": "",  # Invalid empty name
            "workspace_id": str(workspace.id),
            "platforms": ["invalid_platform"],  # Invalid platform
            "budget": {"daily": -100}  # Invalid negative budget
        }
        
        response = await self.client.post(
            "/api/campaigns/",
            json=invalid_campaign,
            headers=auth_headers
        )
        assert response.status_code == 422
        errors = response.json()["detail"]
        assert len(errors) >= 3  # Multiple validation errors
        
        # Fix errors and retry
        valid_campaign = TestDataFactory.campaign_data(workspace_id=str(workspace.id))
        response = await self.client.post(
            "/api/campaigns/",
            json=valid_campaign,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(response, 201)
        
        # Test 2: Handle non-existent resource gracefully
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = await self.client.get(
            f"/api/campaigns/{fake_id}",
            headers=auth_headers
        )
        self.assert_error_response(response, 404, "not found")
        
        # Test 3: Concurrent modification handling
        # Get campaign
        response = await self.client.get(
            f"/api/campaigns/{campaign['id']}",
            headers=auth_headers
        )
        original = self.assert_response_ok(response)
        
        # Simulate concurrent updates
        update1 = {"name": "Updated by User 1"}
        update2 = {"name": "Updated by User 2"}
        
        # Both updates should succeed with proper versioning
        response1 = await self.client.patch(
            f"/api/campaigns/{campaign['id']}",
            json=update1,
            headers=auth_headers
        )
        self.assert_response_ok(response1)
        
        response2 = await self.client.patch(
            f"/api/campaigns/{campaign['id']}",
            json=update2,
            headers=auth_headers
        )
        final = self.assert_response_ok(response2)
        
        # Last update wins
        assert final["name"] == update2["name"]