"""Tests for platform integration API endpoints."""
import pytest
from httpx import AsyncClient

from tests.base import APITestBase, TestDataFactory, MockResponseGenerator


class TestPlatformsAPI(APITestBase):
    """Test platform integration endpoints."""
    
    @pytest.fixture
    async def workspace(self, test_user):
        """Create a test workspace."""
        return await self.create_test_workspace(test_user)
    
    @pytest.fixture
    async def platform_data(self, workspace):
        """Get platform integration test data."""
        return TestDataFactory.platform_integration_data(
            workspace_id=str(workspace.id)
        )
    
    async def test_list_available_platforms(self, auth_headers):
        """Test listing available platforms."""
        response = await self.client.get(
            "/api/platforms/available",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "platforms" in data
        assert len(data["platforms"]) > 0
        
        # Check platform structure
        platform = data["platforms"][0]
        assert "id" in platform
        assert "name" in platform
        assert "category" in platform
        assert "features" in platform
        assert "required_credentials" in platform
        assert "documentation_url" in platform
    
    async def test_connect_platform(self, auth_headers, platform_data):
        """Test connecting a platform."""
        response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert data["platform"] == platform_data["platform"]
        assert data["status"] == "connected"
        assert "connection_id" in data
        assert "account_info" in data
    
    async def test_oauth_platform_connection(self, auth_headers, workspace):
        """Test OAuth-based platform connection."""
        # Initiate OAuth
        oauth_request = {
            "platform": "google",
            "workspace_id": str(workspace.id),
            "redirect_uri": "https://app.hodos.com/integrations/callback"
        }
        
        response = await self.client.post(
            "/api/platforms/oauth/initiate",
            json=oauth_request,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "authorization_url" in data
        assert "state" in data
        assert data["platform"] == "google"
    
    async def test_platform_connection_validation(self, auth_headers, platform_data):
        """Test platform credential validation."""
        # Invalid credentials
        invalid_data = platform_data.copy()
        invalid_data["credentials"]["access_token"] = "invalid_token"
        
        response = await self.client.post(
            "/api/platforms/connect",
            json=invalid_data,
            headers=auth_headers
        )
        
        self.assert_error_response(response, 400, "Invalid credentials")
        
        # Missing required fields
        invalid_data = platform_data.copy()
        del invalid_data["credentials"]["account_id"]
        
        response = await self.client.post(
            "/api/platforms/connect",
            json=invalid_data,
            headers=auth_headers
        )
        
        self.assert_validation_error(response, "credentials.account_id")
    
    async def test_list_connected_platforms(self, auth_headers, workspace):
        """Test listing connected platforms."""
        response = await self.client.get(
            f"/api/platforms/connected?workspace_id={workspace.id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "platforms" in data
        
        if data["platforms"]:
            platform = data["platforms"][0]
            assert "connection_id" in platform
            assert "platform" in platform
            assert "account_name" in platform
            assert "status" in platform
            assert "last_sync" in platform
            assert "metrics_summary" in platform
    
    async def test_platform_sync(self, auth_headers, platform_data):
        """Test platform data synchronization."""
        # First connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Trigger sync
        response = await self.client.post(
            f"/api/platforms/{connection['connection_id']}/sync",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 202)
        assert "sync_id" in data
        assert "status" in data
        assert data["status"] in ["in_progress", "queued"]
    
    async def test_platform_settings(self, auth_headers, platform_data):
        """Test updating platform settings."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Update settings
        settings_update = {
            "sync_frequency": "daily",
            "auto_optimization": False,
            "budget_alerts": {
                "enabled": True,
                "threshold_percentage": 80
            }
        }
        
        response = await self.client.patch(
            f"/api/platforms/{connection['connection_id']}/settings",
            json=settings_update,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert data["settings"]["sync_frequency"] == "daily"
        assert data["settings"]["auto_optimization"] == False
    
    async def test_disconnect_platform(self, auth_headers, platform_data):
        """Test disconnecting a platform."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Disconnect
        response = await self.client.delete(
            f"/api/platforms/{connection['connection_id']}",
            headers=auth_headers
        )
        
        self.assert_response_ok(response, 204)
        
        # Verify disconnected
        response = await self.client.get(
            f"/api/platforms/{connection['connection_id']}",
            headers=auth_headers
        )
        
        self.assert_error_response(response, 404)
    
    async def test_platform_webhooks(self, auth_headers, platform_data):
        """Test platform webhook configuration."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Configure webhook
        webhook_config = {
            "events": ["campaign.created", "campaign.updated", "ad.performance"],
            "url": "https://app.hodos.com/webhooks/platform-events",
            "secret": "webhook_secret_123"
        }
        
        response = await self.client.post(
            f"/api/platforms/{connection['connection_id']}/webhooks",
            json=webhook_config,
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 201)
        assert "webhook_id" in data
        assert data["events"] == webhook_config["events"]
        assert data["status"] == "active"
    
    async def test_platform_accounts(self, auth_headers, platform_data):
        """Test managing multiple accounts per platform."""
        workspace_id = platform_data["workspace_id"]
        
        # Connect multiple accounts
        accounts = []
        for i in range(3):
            data = platform_data.copy()
            data["account_name"] = f"Account {i}"
            data["credentials"]["account_id"] = f"account_{i}"
            
            response = await self.client.post(
                "/api/platforms/connect",
                json=data,
                headers=auth_headers
            )
            account = self.assert_response_ok(response, 201)
            accounts.append(account)
        
        # List accounts for platform
        response = await self.client.get(
            f"/api/platforms/facebook/accounts?workspace_id={workspace_id}",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert len(data["accounts"]) >= 3
    
    async def test_platform_permissions(self, auth_headers, platform_data):
        """Test platform permission checks."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Check permissions
        response = await self.client.get(
            f"/api/platforms/{connection['connection_id']}/permissions",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "permissions" in data
        assert "missing_permissions" in data
        
        permissions = data["permissions"]
        assert "read_insights" in permissions
        assert "manage_campaigns" in permissions
        assert "manage_ads" in permissions
    
    async def test_platform_diagnostics(self, auth_headers, platform_data):
        """Test platform connection diagnostics."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Run diagnostics
        response = await self.client.post(
            f"/api/platforms/{connection['connection_id']}/diagnostics",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "status" in data
        assert "checks" in data
        
        checks = data["checks"]
        assert "api_connectivity" in checks
        assert "authentication" in checks
        assert "rate_limits" in checks
        assert "data_access" in checks
    
    async def test_platform_rate_limits(self, auth_headers, platform_data):
        """Test platform API rate limit tracking."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Get rate limit status
        response = await self.client.get(
            f"/api/platforms/{connection['connection_id']}/rate-limits",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert "limits" in data
        assert "current_usage" in data
        assert "reset_time" in data
    
    async def test_platform_backup_restore(self, auth_headers, platform_data):
        """Test platform configuration backup and restore."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Create backup
        response = await self.client.post(
            f"/api/platforms/{connection['connection_id']}/backup",
            headers=auth_headers
        )
        
        backup_data = self.assert_response_ok(response, 201)
        assert "backup_id" in backup_data
        assert "created_at" in backup_data
        
        # List backups
        response = await self.client.get(
            f"/api/platforms/{connection['connection_id']}/backups",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        assert len(data["backups"]) >= 1
    
    async def test_platform_bulk_operations(self, auth_headers, workspace):
        """Test bulk platform operations."""
        # Prepare multiple platform connections
        platforms_to_connect = [
            {
                "platform": "facebook",
                "account_name": "FB Account",
                "workspace_id": str(workspace.id),
                "credentials": {
                    "access_token": "fb_token",
                    "account_id": "fb_account"
                }
            },
            {
                "platform": "google",
                "account_name": "Google Account",
                "workspace_id": str(workspace.id),
                "credentials": {
                    "access_token": "google_token",
                    "account_id": "google_account"
                }
            }
        ]
        
        # Bulk connect
        response = await self.client.post(
            "/api/platforms/bulk/connect",
            json={"connections": platforms_to_connect},
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response, 207)  # Multi-status
        assert "results" in data
        assert len(data["results"]) == 2
        
        for result in data["results"]:
            assert "platform" in result
            assert "status" in result
            assert result["status"] in ["success", "error"]
    
    async def test_platform_activity_log(self, auth_headers, platform_data):
        """Test platform activity logging."""
        # Connect platform
        connect_response = await self.client.post(
            "/api/platforms/connect",
            json=platform_data,
            headers=auth_headers
        )
        connection = self.assert_response_ok(connect_response, 201)
        
        # Get activity log
        response = await self.client.get(
            f"/api/platforms/{connection['connection_id']}/activity",
            headers=auth_headers
        )
        
        data = self.assert_response_ok(response)
        self.assert_paginated_response(data)
        
        if data["items"]:
            activity = data["items"][0]
            assert "timestamp" in activity
            assert "action" in activity
            assert "details" in activity
            assert "user_id" in activity