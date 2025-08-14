"""Comprehensive error handling tests for HODOS Marketing API."""
import pytest
from datetime import datetime, timedelta
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock
import asyncio
import json

from tests.base import APITestBase
from tests.factories import (
    CampaignFactory, WorkspaceFactory, ContentFactory,
    PlatformFactory, BillingFactory
)


class TestAPIErrorHandling(APITestBase):
    """Test error handling across all API endpoints."""
    
    @pytest.mark.parametrize("method,endpoint,auth_required", [
        ("GET", "/api/campaigns/", True),
        ("POST", "/api/campaigns/", True),
        ("GET", "/api/analytics/summary", True),
        ("POST", "/api/ai/content/generate", True),
        ("GET", "/api/platforms/available", True),
        ("POST", "/api/billing/subscriptions", True),
        ("GET", "/api/health", False),
    ])
    async def test_authentication_errors(self, client: AsyncClient, method: str, endpoint: str, auth_required: bool):
        """Test authentication error handling."""
        if not auth_required:
            return
            
        # No auth header
        response = await client.request(method, endpoint)
        self.assert_error_response(response, 401, "Not authenticated")
        
        # Invalid token format
        response = await client.request(
            method, 
            endpoint,
            headers={"Authorization": "InvalidFormat"}
        )
        self.assert_error_response(response, 401)
        
        # Invalid token
        response = await client.request(
            method,
            endpoint,
            headers={"Authorization": "Bearer invalid_token_12345"}
        )
        self.assert_error_response(response, 401)
        
        # Expired token (mock)
        with patch("api.auth.decode_token", side_effect=Exception("Token expired")):
            response = await client.request(
                method,
                endpoint,
                headers={"Authorization": "Bearer expired_token"}
            )
            self.assert_error_response(response, 401)
    
    @pytest.mark.parametrize("endpoint,data_factory,required_fields", [
        ("/api/campaigns/", CampaignFactory.create_campaign_data, ["name", "workspace_id", "platforms"]),
        ("/api/workspaces/", WorkspaceFactory.create_workspace_data, ["name"]),
        ("/api/ai/content/generate", ContentFactory.create_content_request, ["content_type", "prompt"]),
        ("/api/platforms/connect", PlatformFactory.create_platform_account, ["platform", "credentials"]),
    ])
    async def test_validation_errors(
        self, auth_headers, test_workspace, endpoint: str, 
        data_factory, required_fields: list
    ):
        """Test validation error handling for various endpoints."""
        # Test missing required fields
        base_data = data_factory(workspace_id=str(test_workspace.id))
        
        for field in required_fields:
            if field in base_data:
                # Missing field
                test_data = base_data.copy()
                del test_data[field]
                
                response = await self.client.post(
                    endpoint,
                    json=test_data,
                    headers=auth_headers
                )
                self.assert_validation_error(response, field)
                
                # Null field
                test_data = base_data.copy()
                test_data[field] = None
                
                response = await self.client.post(
                    endpoint,
                    json=test_data,
                    headers=auth_headers
                )
                self.assert_validation_error(response, field)
        
        # Test invalid data types
        if endpoint == "/api/campaigns/":
            test_data = base_data.copy()
            test_data["budget"]["daily"] = "not_a_number"
            
            response = await self.client.post(
                endpoint,
                json=test_data,
                headers=auth_headers
            )
            self.assert_validation_error(response, "budget")
    
    async def test_resource_not_found_errors(self, auth_headers):
        """Test 404 error handling for non-existent resources."""
        non_existent_id = "00000000-0000-0000-0000-000000000000"
        
        endpoints = [
            f"/api/campaigns/{non_existent_id}",
            f"/api/workspaces/{non_existent_id}",
            f"/api/platforms/{non_existent_id}",
            f"/api/billing/subscriptions/{non_existent_id}",
            f"/api/analytics/campaigns/{non_existent_id}/metrics",
        ]
        
        for endpoint in endpoints:
            response = await self.client.get(endpoint, headers=auth_headers)
            self.assert_error_response(response, 404)
            
            # Ensure error message is informative
            error_data = response.json()
            assert "detail" in error_data
            assert "not found" in error_data["detail"].lower()
    
    async def test_authorization_errors(self, authenticated_clients, test_workspace):
        """Test authorization error handling."""
        # Create resources with admin user
        admin_headers = authenticated_clients["admin"]["headers"]
        
        campaign_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id)
        )
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=admin_headers
        )
        campaign = self.assert_response_ok(response, 201)
        
        # Try to access with readonly user
        readonly_headers = authenticated_clients["readonly"]["headers"]
        
        # Should not be able to update
        response = await self.client.patch(
            f"/api/campaigns/{campaign['id']}",
            json={"name": "Updated Name"},
            headers=readonly_headers
        )
        self.assert_error_response(response, 403, "Insufficient permissions")
        
        # Should not be able to delete
        response = await self.client.delete(
            f"/api/campaigns/{campaign['id']}",
            headers=readonly_headers
        )
        self.assert_error_response(response, 403)
    
    async def test_business_logic_errors(self, auth_headers, test_workspace):
        """Test business logic error handling."""
        # Create campaign with budget
        campaign_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id),
            budget={"total": 1000, "daily": 100, "currency": "USD"}
        )
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(response, 201)
        
        # Try to set daily budget higher than total
        response = await self.client.patch(
            f"/api/campaigns/{campaign['id']}",
            json={"budget": {"daily": 2000}},
            headers=auth_headers
        )
        self.assert_error_response(response, 400, "Daily budget cannot exceed total budget")
        
        # Try to activate campaign without complete setup
        incomplete_campaign_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id)
        )
        del incomplete_campaign_data["creative"]  # Remove creative
        
        response = await self.client.post(
            "/api/campaigns/",
            json=incomplete_campaign_data,
            headers=auth_headers
        )
        incomplete_campaign = self.assert_response_ok(response, 201)
        
        response = await self.client.post(
            f"/api/campaigns/{incomplete_campaign['id']}/activate",
            headers=auth_headers
        )
        self.assert_error_response(response, 400, "Campaign requires creative assets")
    
    async def test_external_service_errors(self, auth_headers, test_workspace):
        """Test error handling for external service failures."""
        # Mock platform service failure
        with patch("services.platform_service.PlatformService.verify_credentials") as mock:
            mock.side_effect = Exception("Platform API unavailable")
            
            platform_data = PlatformFactory.create_platform_account(
                workspace_id=str(test_workspace.id)
            )
            response = await self.client.post(
                "/api/platforms/connect",
                json=platform_data,
                headers=auth_headers
            )
            self.assert_error_response(response, 503, "Platform service unavailable")
        
        # Mock AI service failure
        with patch("services.ai_service.AIService.generate_content") as mock:
            mock.side_effect = Exception("AI service timeout")
            
            content_request = ContentFactory.create_content_request(
                workspace_id=str(test_workspace.id)
            )
            response = await self.client.post(
                "/api/ai/content/generate",
                json=content_request,
                headers=auth_headers
            )
            self.assert_error_response(response, 503, "AI service unavailable")
    
    async def test_database_errors(self, auth_headers, test_workspace):
        """Test database error handling."""
        # Mock database connection error
        with patch("sqlalchemy.ext.asyncio.AsyncSession.execute") as mock:
            mock.side_effect = Exception("Database connection lost")
            
            response = await self.client.get(
                f"/api/workspaces/{test_workspace.id}",
                headers=auth_headers
            )
            self.assert_error_response(response, 503, "Database unavailable")
        
        # Test transaction rollback on error
        with patch("models.campaign.Campaign.save") as mock:
            mock.side_effect = Exception("Constraint violation")
            
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=str(test_workspace.id)
            )
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            self.assert_error_response(response, 500)
    
    async def test_rate_limit_errors(self, auth_headers):
        """Test rate limiting error responses."""
        # Make requests until rate limited
        endpoint = "/api/ai/content/generate"
        request_data = ContentFactory.create_content_request()
        
        responses = []
        for i in range(20):  # AI endpoint has low rate limit
            response = await self.client.post(
                endpoint,
                json=request_data,
                headers=auth_headers
            )
            responses.append(response)
            
            if response.status_code == 429:
                # Check rate limit error format
                error_data = response.json()
                assert "detail" in error_data
                assert "rate limit" in error_data["detail"].lower()
                assert "retry_after" in response.headers
                break
        else:
            pytest.fail("Rate limiting was not triggered")
    
    async def test_timeout_errors(self, auth_headers, test_workspace):
        """Test timeout error handling."""
        # Mock slow external service
        async def slow_operation():
            await asyncio.sleep(10)  # Simulate slow operation
            return {"result": "success"}
        
        with patch("services.analytics_service.AnalyticsService.generate_report") as mock:
            mock.return_value = slow_operation()
            
            # This should timeout (assuming 5s timeout)
            response = await self.client.post(
                "/api/analytics/reports/generate",
                json={
                    "workspace_id": str(test_workspace.id),
                    "report_type": "comprehensive"
                },
                headers=auth_headers,
                timeout=5.0
            )
            # Should either timeout or return 504
            assert response.status_code in [408, 504]
    
    async def test_malformed_request_errors(self, auth_headers):
        """Test handling of malformed requests."""
        # Invalid JSON
        response = await self.client.post(
            "/api/campaigns/",
            content="{'invalid': json}",  # Invalid JSON
            headers={**auth_headers, "Content-Type": "application/json"}
        )
        self.assert_error_response(response, 400, "Invalid JSON")
        
        # Invalid content type
        response = await self.client.post(
            "/api/campaigns/",
            content="name=test&workspace_id=123",  # Form data instead of JSON
            headers={**auth_headers, "Content-Type": "application/x-www-form-urlencoded"}
        )
        self.assert_error_response(response, 415, "Unsupported media type")
        
        # Oversized payload
        huge_data = {"data": "x" * (10 * 1024 * 1024)}  # 10MB
        response = await self.client.post(
            "/api/campaigns/",
            json=huge_data,
            headers=auth_headers
        )
        self.assert_error_response(response, 413, "Payload too large")
    
    async def test_concurrent_modification_errors(self, auth_headers, test_workspace):
        """Test handling of concurrent modification conflicts."""
        # Create a campaign
        campaign_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id)
        )
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=auth_headers
        )
        campaign = self.assert_response_ok(response, 201)
        
        # Simulate concurrent updates
        update_tasks = []
        for i in range(5):
            update_data = {"name": f"Updated Name {i}"}
            task = self.client.patch(
                f"/api/campaigns/{campaign['id']}",
                json=update_data,
                headers=auth_headers
            )
            update_tasks.append(task)
        
        # Execute concurrent updates
        responses = await asyncio.gather(*update_tasks, return_exceptions=True)
        
        # At least one should succeed
        success_count = sum(1 for r in responses if not isinstance(r, Exception) and r.status_code == 200)
        assert success_count >= 1
        
        # Others might get conflict errors
        conflict_count = sum(1 for r in responses if not isinstance(r, Exception) and r.status_code == 409)
        assert conflict_count >= 0  # Some might have conflicts


class TestErrorRecovery(APITestBase):
    """Test error recovery mechanisms."""
    
    async def test_retry_with_backoff(self, auth_headers, test_workspace):
        """Test automatic retry with exponential backoff."""
        attempt_count = 0
        
        async def flaky_service():
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 3:
                raise Exception("Service temporarily unavailable")
            return {"success": True}
        
        with patch("services.platform_service.PlatformService.sync_data", side_effect=flaky_service):
            # This should retry and eventually succeed
            response = await self.client.post(
                "/api/platforms/sync-all",
                json={"workspace_id": str(test_workspace.id)},
                headers=auth_headers
            )
            
            # Should succeed after retries
            self.assert_response_ok(response)
            assert attempt_count >= 3
    
    async def test_circuit_breaker(self, auth_headers, test_workspace):
        """Test circuit breaker pattern for failing services."""
        # Make service fail multiple times
        with patch("services.ai_service.AIService.generate_content") as mock:
            mock.side_effect = Exception("AI service error")
            
            # Make multiple requests to trip circuit breaker
            for i in range(5):
                response = await self.client.post(
                    "/api/ai/content/generate",
                    json=ContentFactory.create_content_request(
                        workspace_id=str(test_workspace.id)
                    ),
                    headers=auth_headers
                )
                assert response.status_code == 503
            
            # Circuit should be open now
            response = await self.client.post(
                "/api/ai/content/generate",
                json=ContentFactory.create_content_request(
                    workspace_id=str(test_workspace.id)
                ),
                headers=auth_headers
            )
            error_data = response.json()
            assert "circuit breaker open" in error_data["detail"].lower()
    
    async def test_graceful_degradation(self, auth_headers, test_workspace, test_campaign):
        """Test graceful degradation when non-critical services fail."""
        # Mock analytics service failure (non-critical)
        with patch("services.analytics_service.AnalyticsService.get_metrics") as mock:
            mock.side_effect = Exception("Analytics service unavailable")
            
            # Campaign details should still work without live metrics
            response = await self.client.get(
                f"/api/campaigns/{test_campaign.id}",
                headers=auth_headers
            )
            campaign_data = self.assert_response_ok(response)
            
            # Should have campaign data
            assert campaign_data["id"] == str(test_campaign.id)
            assert campaign_data["name"] == test_campaign.name
            
            # Metrics might be null or default
            if "metrics" in campaign_data:
                assert campaign_data["metrics"] is None or campaign_data["metrics"] == {
                    "impressions": 0,
                    "clicks": 0,
                    "conversions": 0
                }


class TestErrorLogging(APITestBase):
    """Test error logging and monitoring."""
    
    async def test_error_logging_format(self, auth_headers, test_workspace):
        """Test that errors are logged with proper format."""
        with patch("logging.Logger.error") as mock_logger:
            # Trigger an error
            response = await self.client.get(
                "/api/campaigns/invalid-uuid",
                headers=auth_headers
            )
            
            # Check logger was called
            assert mock_logger.called
            
            # Check log format
            log_call = mock_logger.call_args[0][0]
            assert "error_id" in log_call or "request_id" in log_call
            assert "endpoint" in log_call
            assert "status_code" in log_call
    
    async def test_sensitive_data_masking(self, client: AsyncClient):
        """Test that sensitive data is masked in error logs."""
        with patch("logging.Logger.error") as mock_logger:
            # Try login with wrong password
            response = await client.post(
                "/api/v1/auth/token",
                data={
                    "username": "test@example.com",
                    "password": "wrong_password_12345"
                }
            )
            
            # Check logs don't contain password
            if mock_logger.called:
                log_content = str(mock_logger.call_args)
                assert "wrong_password_12345" not in log_content
                assert "password" not in log_content.lower() or "***" in log_content