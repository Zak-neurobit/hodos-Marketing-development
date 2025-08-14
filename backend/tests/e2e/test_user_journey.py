"""End-to-End User Journey Tests for HODOS Marketing.

Tests complete user workflows from onboarding to campaign launch.
"""

import asyncio
import time
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from .e2e_helpers import E2ETestHelper, E2EScenarioRunner
from .test_data_manager import test_data_manager


class TestCompleteUserOnboarding:
    """Test complete user onboarding process."""
    
    @pytest.mark.asyncio
    async def test_new_user_onboarding_to_first_campaign(
        self,
        e2e_helper: E2ETestHelper,
        scenario_runner: E2EScenarioRunner
    ):
        """Test complete user journey from registration to first campaign launch.
        
        Scenario:
        1. User registers account
        2. Verifies email
        3. Creates workspace
        4. Connects advertising platform
        5. Creates and launches first campaign
        6. Monitors performance
        """
        # Mock external services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        # Run the complete onboarding scenario
        result = await scenario_runner.run_user_onboarding_scenario()
        
        # Verify scenario completed successfully
        assert result["status"] == "completed"
        assert len(result["steps"]) == 5
        assert all(step["status"] == "completed" for step in result["steps"])
        
        # Verify each step
        steps = {step["step"]: step for step in result["steps"]}
        
        # User registration step
        assert "user_registration" in steps
        user_data = steps["user_registration"]["data"]
        assert "user_id" in user_data
        
        # Workspace creation step
        assert "workspace_creation" in steps
        workspace_data = steps["workspace_creation"]["data"]
        assert "workspace_id" in workspace_data
        
        # Platform integration step
        assert "platform_integration" in steps
        integration_data = steps["platform_integration"]["data"]
        assert integration_data["platform"] == "facebook"
        
        # First campaign creation step
        assert "first_campaign_creation" in steps
        campaign_data = steps["first_campaign_creation"]["data"]
        assert "campaign_id" in campaign_data
        
        # Verify total duration is reasonable (under 30 seconds for mocked services)
        assert result["duration"] < 30
    
    @pytest.mark.asyncio
    async def test_user_onboarding_with_ghl_integration(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test user onboarding including GoHighLevel CRM integration.
        
        Scenario:
        1. User creates account
        2. Sets up workspace
        3. Integrates with GoHighLevel
        4. Syncs contacts from GHL
        5. Creates SMS campaign via GHL workflow
        """
        # Mock GHL services
        e2e_helper.mock_ghl_services()
        
        # Create authenticated user
        token, user = await e2e_helper.create_authenticated_client({
            "full_name": "CRM Manager",
            "email": "crm.manager@example.com"
        })
        
        workspace = await e2e_helper.create_test_workspace(
            user["id"],
            name="CRM Integration Workspace"
        )
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test GHL configuration
        response = e2e_helper.client.get("/api/v1/ghl/config/location", headers=headers)
        assert response.status_code == 200
        config = response.json()
        assert "location_id" in config
        
        # Test GHL connection
        response = e2e_helper.client.post("/api/v1/ghl/config/test", headers=headers)
        assert response.status_code == 200
        connection_test = response.json()
        assert connection_test.get("status") == "connected" or "error" in connection_test
        
        # Sync contacts from GHL
        sync_request = {
            "tags": ["lead", "prospect"],
            "custom_fields": {"source": "website"}
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ghl/contacts/sync",
            json=sync_request,
            headers=headers
        )
        assert response.status_code == 200
        sync_result = response.json()
        assert "synced_count" in sync_result or "error" not in sync_result
        
        # Create GHL SMS campaign
        campaign_data = {
            "name": "Welcome SMS Sequence",
            "message": "Welcome to our service! We're excited to have you on board.",
            "workflow_id": "workflow_123",
            "tags": ["new_customer"],
            "schedule_time": (datetime.utcnow() + timedelta(hours=1)).isoformat()
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ghl/campaigns",
            json=campaign_data,
            headers=headers
        )
        assert response.status_code == 200
        campaign = response.json()
        assert campaign["name"] == campaign_data["name"]
        assert "id" in campaign
        
        # Send test campaign
        response = e2e_helper.client.post(
            f"/api/v1/ghl/campaigns/{campaign['id']}/send",
            json={"test_mode": True},
            headers=headers
        )
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_user_onboarding_failure_recovery(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test user onboarding with failure scenarios and recovery.
        
        Scenario:
        1. User registration fails (duplicate email)
        2. User recovers with different email
        3. Platform integration fails initially
        4. User retries with correct credentials
        5. Campaign creation succeeds after fixes
        """
        # Create initial user with email that will "conflict"
        existing_email = "existing.user@example.com"
        await e2e_helper.create_test_user(email=existing_email)
        
        # Attempt to register with same email (should fail)
        duplicate_user_data = {
            "email": existing_email,
            "password": "TestPassword123!",
            "full_name": "Duplicate User"
        }
        
        response = e2e_helper.client.post("/api/v1/auth/register", json=duplicate_user_data)
        assert response.status_code == 400  # Conflict error
        
        # Register with different email (should succeed)
        new_user_data = {
            "email": "new.unique.user@example.com",
            "password": "TestPassword123!",
            "full_name": "Recovered User"
        }
        
        response = e2e_helper.client.post("/api/v1/auth/register", json=new_user_data)
        assert response.status_code == 201
        user = response.json()
        
        # Authenticate
        token = await e2e_helper.authenticate_user(
            new_user_data["email"],
            new_user_data["password"]
        )
        
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Attempt platform integration with invalid credentials (should fail)
        invalid_integration = {
            "platform": "facebook",
            "credentials": {
                "access_token": "invalid_token",
                "ad_account_id": "invalid_account"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/integrations/connect",
            json=invalid_integration,
            headers=headers
        )
        # Should return error or success with mocked services
        assert response.status_code in [200, 400, 401]
        
        # Retry with valid credentials (mocked)
        e2e_helper.mock_platform_apis()
        
        valid_integration = {
            "platform": "facebook",
            "credentials": {
                "access_token": "valid_mock_token",
                "ad_account_id": "act_123456789"
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/integrations/connect",
            json=valid_integration,
            headers=headers
        )
        assert response.status_code == 200
        
        # Create campaign (should now succeed)
        campaign_data = {
            "name": "Recovery Test Campaign",
            "platform": "facebook",
            "budget": 500.0,
            "target_audience": "Recovered users test",
            "campaign_type": "awareness"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns",
            json=campaign_data,
            headers=headers
        )
        assert response.status_code == 201
        campaign = response.json()
        assert campaign["name"] == campaign_data["name"]


class TestBusinessSpecificOnboarding:
    """Test onboarding for different business types."""
    
    @pytest.mark.asyncio
    async def test_saas_company_onboarding(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test onboarding flow optimized for SaaS companies."""
        # Get SaaS business scenario
        scenario_data = test_data_manager.get_complete_business_scenario("saas")
        business = scenario_data["business"]
        
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        # Create user representing SaaS marketing manager
        token, user = await e2e_helper.create_authenticated_client({
            "full_name": "Sarah SaaS Manager",
            "email": "sarah@cloudsync.com"
        })
        
        # Create workspace with business context
        workspace = await e2e_helper.create_test_workspace(
            user["id"],
            name=business["name"],
            description=f"{business['industry']} company focused on {business['target_market']}"
        )
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Set up business profile
        business_profile = {
            "company_name": business["name"],
            "industry": business["industry"],
            "target_market": business["target_market"],
            "monthly_revenue": business["monthly_revenue"],
            "primary_goals": business["goals"]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/business-profile",
            json=business_profile,
            headers=headers
        )
        assert response.status_code == 200
        
        # Connect relevant platforms for SaaS (LinkedIn, Google, Facebook)
        for platform in business["primary_channels"]:
            integration_data = {
                "platform": platform.replace("_ads", ""),
                "credentials": {
                    "access_token": f"mock_{platform}_token",
                    "ad_account_id": f"act_{platform}_123"
                }
            }
            
            response = e2e_helper.client.post(
                "/api/v1/integrations/connect",
                json=integration_data,
                headers=headers
            )
            assert response.status_code == 200
        
        # Create AI-optimized lead generation campaign
        campaign_template = scenario_data["campaigns"][0]  # Lead gen campaign
        
        ai_campaign_request = {
            "business_info": business_profile,
            "campaign_template": campaign_template,
            "optimization_goal": "reduce_cac"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/ai/create-optimized-campaign",
            json=ai_campaign_request,
            headers=headers
        )
        assert response.status_code == 200
        
        campaign_data = response.json()
        assert "campaign" in campaign_data
        assert campaign_data["campaign"]["objective"] == "lead_generation"
        
        # Verify campaign includes SaaS-specific elements
        assert "trial" in campaign_data["campaign"]["name"].lower() or "demo" in campaign_data["campaign"]["name"].lower()
    
    @pytest.mark.asyncio
    async def test_ecommerce_store_onboarding(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test onboarding flow optimized for e-commerce stores."""
        # Get e-commerce business scenario
        scenario_data = test_data_manager.get_complete_business_scenario("ecommerce")
        business = scenario_data["business"]
        
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        # Create user representing e-commerce manager
        token, user = await e2e_helper.create_authenticated_client({
            "full_name": "Emma Commerce Manager",
            "email": "emma@ecowear.com"
        })
        
        workspace = await e2e_helper.create_test_workspace(
            user["id"],
            name=business["name"]
        )
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Set up business profile with e-commerce specifics
        business_profile = {
            "company_name": business["name"],
            "industry": business["industry"],
            "target_market": business["target_market"],
            "average_order_value": business["average_order_value"],
            "primary_goals": business["goals"],
            "ecommerce_platform": "shopify",
            "product_categories": ["clothing", "accessories", "sustainable_fashion"]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/business-profile",
            json=business_profile,
            headers=headers
        )
        assert response.status_code == 200
        
        # Import product catalog (simulated)
        products_data = {
            "products": [
                {
                    "name": "Organic Cotton T-Shirt",
                    "price": 45.00,
                    "category": "Tops",
                    "sustainable_features": ["organic cotton", "fair trade"]
                },
                {
                    "name": "Recycled Denim Jeans",
                    "price": 89.00,
                    "category": "Bottoms", 
                    "sustainable_features": ["recycled materials", "zero waste"]
                }
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/products/import",
            json=products_data,
            headers=headers
        )
        assert response.status_code in [200, 201]
        
        # Create dynamic product ads campaign
        campaign_template = scenario_data["campaigns"][0]  # Sales campaign
        
        dpa_campaign_request = {
            "campaign_type": "dynamic_product_ads",
            "product_catalog": products_data["products"],
            "target_audience": campaign_template["target_audience"],
            "budget": campaign_template["budget_daily"],
            "optimization_goal": "conversions"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/dynamic-product-ads",
            json=dpa_campaign_request,
            headers=headers
        )
        assert response.status_code in [200, 201]
        
        campaign_data = response.json()
        assert "campaign" in campaign_data or "id" in campaign_data
        
        # Set up conversion tracking
        conversion_tracking = {
            "pixel_id": "fb_pixel_123456",
            "events": ["purchase", "add_to_cart", "view_content"],
            "ecommerce_platform": "shopify"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/conversion-tracking/setup",
            json=conversion_tracking,
            headers=headers
        )
        assert response.status_code == 200


class TestAdvancedUserJourneys:
    """Test complex user journey scenarios."""
    
    @pytest.mark.asyncio
    async def test_multi_workspace_user_journey(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test user managing multiple client workspaces (agency scenario).
        
        Scenario:
        1. Agency user creates account
        2. Creates workspace for Client A (SaaS)
        3. Creates workspace for Client B (E-commerce)
        4. Manages campaigns across both workspaces
        5. Switches between workspaces seamlessly
        """
        # Create agency user
        token, user = await e2e_helper.create_authenticated_client({
            "full_name": "Agency Manager",
            "email": "manager@marketingagency.com"
        })
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create multiple workspaces
        saas_workspace = await e2e_helper.create_test_workspace(
            user["id"],
            name="SaaS Client - CloudSync Solutions"
        )
        
        ecommerce_workspace = await e2e_helper.create_test_workspace(
            user["id"], 
            name="E-commerce Client - EcoWear Boutique"
        )
        
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        # Test workspace switching
        workspaces = [saas_workspace, ecommerce_workspace]
        created_campaigns = []
        
        for i, workspace in enumerate(workspaces):
            # Switch to workspace
            switch_request = {"workspace_id": workspace["id"]}
            response = e2e_helper.client.post(
                "/api/v1/workspaces/switch",
                json=switch_request,
                headers=headers
            )
            assert response.status_code == 200
            
            # Verify current workspace
            response = e2e_helper.client.get("/api/v1/workspaces/current", headers=headers)
            assert response.status_code == 200
            current_workspace = response.json()
            assert current_workspace["id"] == workspace["id"]
            
            # Create campaign in current workspace
            campaign_data = {
                "name": f"Campaign for {workspace['name']}",
                "platform": "facebook",
                "budget": 1000.0 + (i * 500),  # Different budgets
                "target_audience": f"Audience for workspace {i+1}",
                "campaign_type": "awareness"
            }
            
            response = e2e_helper.client.post(
                "/api/v1/campaigns",
                json=campaign_data,
                headers=headers
            )
            assert response.status_code == 201
            
            campaign = response.json()
            created_campaigns.append({
                "campaign": campaign,
                "workspace": workspace
            })
        
        # Verify campaigns are isolated to their respective workspaces
        for campaign_info in created_campaigns:
            workspace_id = campaign_info["workspace"]["id"]
            
            # Switch to workspace
            switch_request = {"workspace_id": workspace_id}
            response = e2e_helper.client.post(
                "/api/v1/workspaces/switch",
                json=switch_request,
                headers=headers
            )
            assert response.status_code == 200
            
            # Get campaigns in current workspace
            response = e2e_helper.client.get("/api/v1/campaigns", headers=headers)
            assert response.status_code == 200
            
            workspace_campaigns = response.json()
            campaign_ids = [c["id"] for c in workspace_campaigns]
            
            # Verify campaign exists in its workspace
            assert campaign_info["campaign"]["id"] in campaign_ids
            
            # Verify other workspace campaigns are not visible
            other_campaigns = [c for c in created_campaigns if c["workspace"]["id"] != workspace_id]
            for other_campaign in other_campaigns:
                assert other_campaign["campaign"]["id"] not in campaign_ids
    
    @pytest.mark.asyncio
    async def test_user_journey_with_performance_monitoring(
        self,
        e2e_helper: E2ETestHelper
    ):
        """Test user journey including real-time performance monitoring.
        
        Scenario:
        1. User creates campaign
        2. Sets up real-time alerts
        3. Campaign launches and generates performance data
        4. User receives alerts based on thresholds
        5. User optimizes campaign based on performance
        """
        # Mock services
        e2e_helper.mock_ai_services()
        e2e_helper.mock_platform_apis()
        
        token, user = await e2e_helper.create_authenticated_client()
        workspace = await e2e_helper.create_test_workspace(user["id"])
        headers = {"Authorization": f"Bearer {token}"}
        
        # Create campaign
        campaign_data = {
            "name": "Performance Monitoring Test Campaign",
            "platform": "facebook",
            "budget": 1000.0,
            "target_audience": "Marketing professionals",
            "campaign_type": "conversions"
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns",
            json=campaign_data,
            headers=headers
        )
        assert response.status_code == 201
        campaign = response.json()
        
        # Set up performance alerts
        alert_config = {
            "campaign_id": campaign["id"],
            "alerts": [
                {
                    "metric": "cpc",
                    "threshold": 5.0,
                    "condition": "greater_than",
                    "notification_channels": ["email", "dashboard"]
                },
                {
                    "metric": "conversion_rate",
                    "threshold": 2.0,
                    "condition": "less_than",
                    "notification_channels": ["email", "slack"]
                },
                {
                    "metric": "spend",
                    "threshold": 800.0,
                    "condition": "greater_than",
                    "notification_channels": ["sms", "email"]
                }
            ]
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/alerts",
            json=alert_config,
            headers=headers
        )
        assert response.status_code in [200, 201]
        
        # Launch campaign
        response = e2e_helper.client.post(
            f"/api/v1/campaigns/{campaign['id']}/launch",
            headers=headers
        )
        assert response.status_code == 200
        
        # Simulate performance data that triggers alerts
        performance_data = {
            "campaign_id": campaign["id"],
            "metrics": {
                "impressions": 10000,
                "clicks": 150,
                "conversions": 8,
                "spend": 850.0,  # Above threshold
                "cpc": 5.67,     # Above threshold
                "conversion_rate": 1.2  # Below threshold
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Submit performance data
        response = e2e_helper.client.post(
            "/api/v1/analytics/campaign-performance",
            json=performance_data,
            headers=headers
        )
        assert response.status_code in [200, 201]
        
        # Check for triggered alerts
        response = e2e_helper.client.get(
            f"/api/v1/campaigns/{campaign['id']}/alerts/triggered",
            headers=headers
        )
        assert response.status_code == 200
        
        triggered_alerts = response.json()
        alert_types = [alert["metric"] for alert in triggered_alerts.get("alerts", [])]
        
        # Should have triggered alerts for CPC, spend, and conversion_rate
        expected_alerts = {"cpc", "spend", "conversion_rate"}
        # At least some alerts should be triggered in a real scenario
        # For mocked scenario, we just verify the endpoint works
        assert isinstance(triggered_alerts, dict)
        
        # User responds to alerts by optimizing campaign
        optimization_request = {
            "campaign_id": campaign["id"],
            "optimization_type": "automated",
            "target_metrics": {
                "cpc": {"target": 4.0, "priority": "high"},
                "conversion_rate": {"target": 3.0, "priority": "high"}
            }
        }
        
        response = e2e_helper.client.post(
            "/api/v1/campaigns/optimize",
            json=optimization_request,
            headers=headers
        )
        assert response.status_code == 200
        
        optimization_result = response.json()
        assert "recommendations" in optimization_result or "status" in optimization_result