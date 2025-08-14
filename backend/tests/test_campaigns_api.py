"""Tests for campaign management API endpoints."""
import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from models.campaign import Campaign
from tests.base import APITestBase, TestDataFactory


class TestCampaignsAPI(APITestBase):
    """Test campaign management endpoints."""
    
    @pytest.fixture
    async def workspace(self, test_user):
        """Create a test workspace."""
        return await self.create_test_workspace(test_user)
    
    @pytest.fixture
    async def campaign_data(self, workspace):
        """Get campaign test data."""
        return TestDataFactory.campaign_data(workspace_id=str(workspace.id))
    
    async def test_create_campaign(self, auth_headers, campaign_data):
        """Test creating a new campaign."""
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert data["name"] == campaign_data["name"]
        assert data["workspace_id"] == campaign_data["workspace_id"]
        assert data["platforms"] == campaign_data["platforms"]
        assert data["status"] == "draft"
        assert "id" in data
        assert "created_at" in data
    
    async def test_create_campaign_validation(self, auth_headers, campaign_data):
        """Test campaign creation validation."""
        # Missing required field
        invalid_data = campaign_data.copy()
        del invalid_data["name"]
        
        response = await self.client.post(
            "/api/campaigns/",
            json=invalid_data,
            headers=auth_headers
        )
        self.assert_validation_error(response, "name", "missing")
        
        # Invalid budget
        invalid_data = campaign_data.copy()
        invalid_data["budget"]["daily"] = -100
        
        response = await self.client.post(
            "/api/campaigns/",
            json=invalid_data,
            headers=auth_headers
        )
        self.assert_validation_error(response, "budget.daily")
        
        # Invalid date range
        invalid_data = campaign_data.copy()
        invalid_data["schedule"]["end_date"] = (datetime.utcnow() - timedelta(days=1)).isoformat()
        
        response = await self.client.post(
            "/api/campaigns/",
            json=invalid_data,
            headers=auth_headers
        )
        self.assert_validation_error(response, "schedule")
    
    async def test_list_campaigns(self, auth_headers, workspace, campaign_data):
        """Test listing campaigns with pagination."""
        # Create multiple campaigns
        for i in range(15):
            data = campaign_data.copy()
            data["name"] = f"Campaign {i}"
            await self.client.post(
                "/api/campaigns/",
                json=data,
                headers=auth_headers
            )
        
        # Test pagination
        response = await self.client.get(
            f"/api/campaigns/?workspace_id={workspace.id}&page=1&size=10",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        self.assert_paginated_response(data, expected_items=10)
        assert data["total"] == 15
        assert data["pages"] == 2
        
        # Test filtering by platform
        response = await self.client.get(
            f"/api/campaigns/?workspace_id={workspace.id}&platform=facebook",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert all("facebook" in campaign["platforms"] for campaign in data["items"])
    
    async def test_get_campaign(self, auth_headers, campaign_data):
        """Test getting a single campaign."""
        # Create campaign
        create_response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(create_response, 201)
        
        # Get campaign
        response = await self.client.get(
            f"/api/campaigns/{campaign['id']}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["id"] == campaign["id"]
        assert data["name"] == campaign["name"]
        assert "performance_metrics" in data
    
    async def test_update_campaign(self, auth_headers, campaign_data):
        """Test updating a campaign."""
        # Create campaign
        create_response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(create_response, 201)
        
        # Update campaign
        update_data = {
            "name": "Updated Campaign Name",
            "budget": {
                "total": 15000,
                "daily": 750,
                "currency": "USD"
            }
        }
        
        response = await self.client.patch(
            f"/api/campaigns/{campaign['id']}",
            json=update_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["name"] == update_data["name"]
        assert data["budget"]["total"] == update_data["budget"]["total"]
        assert data["budget"]["daily"] == update_data["budget"]["daily"]
    
    async def test_campaign_status_transitions(self, auth_headers, campaign_data):
        """Test campaign status transitions."""
        # Create campaign
        create_response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(create_response, 201)
        assert campaign["status"] == "draft"
        
        # Activate campaign
        response = await self.client.post(
            f"/api/campaigns/{campaign['id']}/activate",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["status"] == "active"
        
        # Pause campaign
        response = await self.client.post(
            f"/api/campaigns/{campaign['id']}/pause",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["status"] == "paused"
        
        # Resume campaign
        response = await self.client.post(
            f"/api/campaigns/{campaign['id']}/resume",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["status"] == "active"
    
    async def test_delete_campaign(self, auth_headers, campaign_data):
        """Test deleting a campaign."""
        # Create campaign
        create_response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(create_response, 201)
        
        # Delete campaign
        response = await self.client.delete(
            f"/api/campaigns/{campaign['id']}",
            headers=auth_headers
        )
        
        self.assert_response_ok(response, 204)
        
        # Verify campaign is deleted
        response = await self.client.get(
            f"/api/campaigns/{campaign['id']}",
            headers=auth_headers
        )
        
        self.assert_error_response(response, 404, "Campaign not found")
    
    async def test_campaign_performance_metrics(self, auth_headers, campaign_data):
        """Test getting campaign performance metrics."""
        # Create and activate campaign
        create_response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(create_response, 201)
        
        await self.client.post(
            f"/api/campaigns/{campaign['id']}/activate",
            headers=auth_headers
        )
        
        # Get performance metrics
        response = await self.client.get(
            f"/api/campaigns/{campaign['id']}/metrics",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "impressions" in data
        assert "clicks" in data
        assert "conversions" in data
        assert "spend" in data
        assert "ctr" in data
        assert "cpc" in data
        assert "roas" in data
    
    async def test_campaign_authorization(self, client, campaign_data):
        """Test campaign operations require authentication."""
        # Try to create campaign without auth
        response = await client.post(
            "/api/campaigns/",
            json=campaign_data
        )
        
        self.assert_error_response(response, 401, "Not authenticated")
    
    async def test_campaign_workspace_isolation(self, auth_headers, test_user, campaign_data):
        """Test campaigns are isolated by workspace."""
        # Create two workspaces
        workspace1 = await self.create_test_workspace(test_user, "Workspace 1")
        workspace2 = await self.create_test_workspace(test_user, "Workspace 2")
        
        # Create campaign in workspace1
        data1 = campaign_data.copy()
        data1["workspace_id"] = str(workspace1.id)
        response = await self.client.post(
            "/api/campaigns/",
            json=data1,
            headers=auth_headers
        )
        campaign1 = self.assert_response_ok(response, 201)
        
        # Create campaign in workspace2
        data2 = campaign_data.copy()
        data2["workspace_id"] = str(workspace2.id)
        response = await self.client.post(
            "/api/campaigns/",
            json=data2,
            headers=auth_headers
        )
        campaign2 = self.assert_response_ok(response, 201)
        
        # List campaigns for workspace1
        response = await self.client.get(
            f"/api/campaigns/?workspace_id={workspace1.id}",
            headers=auth_headers
        )
        data = self.assert_response_ok(response)
        assert data["total"] == 1
        assert data["items"][0]["id"] == campaign1["id"]
        
        # List campaigns for workspace2
        response = await self.client.get(
            f"/api/campaigns/?workspace_id={workspace2.id}",
            headers=auth_headers
        )
        data = self.assert_response_ok(response)
        assert data["total"] == 1
        assert data["items"][0]["id"] == campaign2["id"]
    
    async def test_campaign_bulk_operations(self, auth_headers, workspace, campaign_data):
        """Test bulk campaign operations."""
        # Create multiple campaigns
        campaign_ids = []
        for i in range(5):
            data = campaign_data.copy()
            data["name"] = f"Bulk Campaign {i}"
            response = await self.client.post(
                "/api/campaigns/",
                json=data,
                headers=auth_headers
            )
            campaign = self.assert_response_ok(response, 201)
            campaign_ids.append(campaign["id"])
        
        # Bulk activate
        response = await self.client.post(
            "/api/campaigns/bulk/activate",
            json={"campaign_ids": campaign_ids[:3]},
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["activated"] == 3
        assert len(data["results"]) == 3
        
        # Bulk pause
        response = await self.client.post(
            "/api/campaigns/bulk/pause",
            json={"campaign_ids": campaign_ids[:3]},
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["paused"] == 3
        
        # Bulk delete
        response = await self.client.post(
            "/api/campaigns/bulk/delete",
            json={"campaign_ids": campaign_ids[3:]},
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["deleted"] == 2
    
    @pytest.mark.slow
    async def test_campaign_rate_limiting(self, auth_headers, campaign_data):
        """Test rate limiting on campaign endpoints."""
        await self.assert_rate_limited(
            "/api/campaigns/",
            auth_headers,
            limit=100
        )