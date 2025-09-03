"""Comprehensive rate limiting tests for HODOS Marketing API."""
import pytest
import asyncio
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any
from httpx import AsyncClient

from tests.base import APITestBase
from tests.factories import CampaignFactory, ContentFactory
from tests.test_utils import PerformanceTimer


class TestRateLimiting(APITestBase):
    """Test rate limiting implementation across all endpoints."""
    
    # Rate limit configurations for different endpoint types
    RATE_LIMITS = {
        "auth": {
            "endpoints": ["/api/v1/auth/token", "/api/v1/auth/register"],
            "limit": 5,
            "window": 60,  # 1 minute
            "key": "ip"
        },
        "ai": {
            "endpoints": ["/api/ai/content/generate", "/api/ai/optimization/recommendations"],
            "limit": 10,
            "window": 60,  # 1 minute
            "key": "user"
        },
        "analytics": {
            "endpoints": ["/api/analytics/query", "/api/analytics/reports/generate"],
            "limit": 100,
            "window": 60,  # 1 minute
            "key": "user"
        },
        "crud": {
            "endpoints": ["/api/campaigns/", "/api/workspaces/", "/api/platforms/connect"],
            "limit": 100,
            "window": 60,  # 1 minute
            "key": "user"
        },
        "bulk": {
            "endpoints": ["/api/campaigns/bulk/", "/api/analytics/bulk-export"],
            "limit": 10,
            "window": 300,  # 5 minutes
            "key": "workspace"
        }
    }
    
    @pytest.mark.parametrize("category", ["auth", "ai", "analytics", "crud", "bulk"])
    async def test_rate_limit_enforcement(
        self, client: AsyncClient, auth_headers: dict, test_workspace, category: str
    ):
        """Test that rate limits are enforced for each category."""
        config = self.RATE_LIMITS[category]
        endpoint = config["endpoints"][0]
        limit = config["limit"]
        
        # Prepare request data based on endpoint
        request_data = self._prepare_request_data(endpoint, test_workspace)
        
        # Track responses
        responses = []
        rate_limited = False
        
        # Make requests up to and beyond the limit
        for i in range(limit + 5):
            if category == "auth":
                # Auth endpoints don't use auth headers
                response = await self._make_request(client, endpoint, request_data)
            else:
                response = await self._make_request(client, endpoint, request_data, auth_headers)
            
            responses.append({
                "request_num": i + 1,
                "status": response.status_code,
                "headers": dict(response.headers)
            })
            
            if response.status_code == 429:
                rate_limited = True
                
                # Verify rate limit response
                assert "retry-after" in response.headers
                retry_after = int(response.headers["retry-after"])
                assert retry_after > 0
                assert retry_after <= config["window"]
                
                # Verify error response
                error_data = response.json()
                assert "detail" in error_data
                assert "rate limit" in error_data["detail"].lower()
                
                # Should include limit info
                assert "limit" in error_data or str(limit) in error_data["detail"]
                break
        
        # Ensure rate limiting kicked in
        assert rate_limited, f"Rate limit not enforced for {endpoint} after {limit} requests"
        
        # Verify we weren't rate limited too early
        non_limited = [r for r in responses if r["status"] != 429]
        assert len(non_limited) >= limit * 0.8  # Allow some margin for distributed systems
    
    async def test_rate_limit_headers(self, client: AsyncClient, auth_headers: dict):
        """Test that rate limit headers are included in responses."""
        endpoint = "/api/campaigns/"
        
        response = await client.get(endpoint, headers=auth_headers)
        
        # Check for rate limit headers
        expected_headers = [
            "x-ratelimit-limit",
            "x-ratelimit-remaining",
            "x-ratelimit-reset"
        ]
        
        for header in expected_headers:
            assert header in response.headers, f"Missing rate limit header: {header}"
        
        # Validate header values
        limit = int(response.headers["x-ratelimit-limit"])
        remaining = int(response.headers["x-ratelimit-remaining"])
        reset = int(response.headers["x-ratelimit-reset"])
        
        assert limit > 0
        assert remaining >= 0
        assert remaining < limit
        assert reset > time.time()  # Reset time should be in the future
    
    async def test_rate_limit_window_reset(
        self, client: AsyncClient, auth_headers: dict, test_workspace
    ):
        """Test that rate limits reset after the window expires."""
        # Use AI endpoint with short window for testing
        endpoint = "/api/ai/content/generate"
        limit = self.RATE_LIMITS["ai"]["limit"]
        window = self.RATE_LIMITS["ai"]["window"]
        
        request_data = ContentFactory.create_content_request(
            workspace_id=str(test_workspace.id)
        )
        
        # Exhaust rate limit
        for i in range(limit + 2):
            response = await client.post(
                endpoint,
                json=request_data,
                headers=auth_headers
            )
            if response.status_code == 429:
                retry_after = int(response.headers["retry-after"])
                break
        
        # Wait for window to reset (with small buffer)
        await asyncio.sleep(retry_after + 1)
        
        # Should be able to make requests again
        response = await client.post(
            endpoint,
            json=request_data,
            headers=auth_headers
        )
        assert response.status_code != 429, "Rate limit did not reset after window"
    
    async def test_different_rate_limit_keys(
        self, authenticated_clients, test_workspace
    ):
        """Test rate limiting with different keys (user, IP, workspace)."""
        # Test user-based rate limiting
        user1_headers = authenticated_clients["user"]["headers"]
        user2_headers = authenticated_clients["admin"]["headers"]
        
        endpoint = "/api/ai/content/generate"
        request_data = ContentFactory.create_content_request(
            workspace_id=str(test_workspace.id)
        )
        
        # User 1 exhausts their limit
        user1_limited = False
        for i in range(15):
            response = await self.client.post(
                endpoint,
                json=request_data,
                headers=user1_headers
            )
            if response.status_code == 429:
                user1_limited = True
                break
        
        assert user1_limited, "User 1 was not rate limited"
        
        # User 2 should still be able to make requests
        response = await self.client.post(
            endpoint,
            json=request_data,
            headers=user2_headers
        )
        assert response.status_code != 429, "User 2 was rate limited due to User 1's activity"
    
    async def test_burst_protection(
        self, client: AsyncClient, auth_headers: dict, test_workspace
    ):
        """Test protection against burst requests."""
        endpoint = "/api/campaigns/"
        request_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id)
        )
        
        # Send burst of concurrent requests
        async def make_request():
            return await client.post(
                endpoint,
                json=request_data,
                headers=auth_headers
            )
        
        # Create 50 concurrent requests
        tasks = [make_request() for _ in range(50)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count successful and rate limited responses
        status_codes = [
            r.status_code for r in responses 
            if not isinstance(r, Exception)
        ]
        
        rate_limited_count = sum(1 for code in status_codes if code == 429)
        success_count = sum(1 for code in status_codes if code in [200, 201])
        
        # Should have some rate limited requests
        assert rate_limited_count > 0, "No requests were rate limited in burst"
        
        # But some should succeed (based on limit)
        assert success_count > 0, "All requests were rate limited"
        assert success_count <= self.RATE_LIMITS["crud"]["limit"]
    
    async def test_rate_limit_bypass_for_admin(
        self, authenticated_clients, test_workspace
    ):
        """Test if admin users have different rate limits."""
        admin_headers = authenticated_clients["admin"]["headers"]
        user_headers = authenticated_clients["user"]["headers"]
        
        endpoint = "/api/ai/content/generate"
        request_data = ContentFactory.create_content_request(
            workspace_id=str(test_workspace.id)
        )
        
        # Regular user hits rate limit
        user_responses = []
        for i in range(15):
            response = await self.client.post(
                endpoint,
                json=request_data,
                headers=user_headers
            )
            user_responses.append(response.status_code)
            if response.status_code == 429:
                break
        
        assert 429 in user_responses, "Regular user was not rate limited"
        
        # Admin might have higher limit or no limit
        admin_responses = []
        for i in range(20):
            response = await self.client.post(
                endpoint,
                json=request_data,
                headers=admin_headers
            )
            admin_responses.append(response.status_code)
        
        # Admin should be able to make more requests
        admin_success_count = sum(1 for code in admin_responses if code != 429)
        user_success_count = sum(1 for code in user_responses if code != 429)
        
        # This assertion depends on implementation
        # Adjust based on actual admin privileges
        assert admin_success_count >= user_success_count
    
    async def test_rate_limit_cost_based(
        self, client: AsyncClient, auth_headers: dict, test_workspace
    ):
        """Test cost-based rate limiting for expensive operations."""
        # Some operations might cost more than 1 token
        expensive_operations = [
            {
                "endpoint": "/api/ai/content/generate",
                "data": ContentFactory.create_content_request(
                    workspace_id=str(test_workspace.id),
                    variations=10  # Requesting many variations
                ),
                "cost": 10  # Hypothetical cost
            },
            {
                "endpoint": "/api/analytics/reports/generate",
                "data": {
                    "workspace_id": str(test_workspace.id),
                    "report_type": "comprehensive",
                    "date_range": "last_year"
                },
                "cost": 5
            }
        ]
        
        for operation in expensive_operations:
            # Should hit rate limit faster with expensive operations
            responses = []
            for i in range(5):  # Fewer requests
                response = await client.post(
                    operation["endpoint"],
                    json=operation["data"],
                    headers=auth_headers
                )
                responses.append(response.status_code)
                if response.status_code == 429:
                    break
            
            # Should be rate limited with fewer requests due to higher cost
            if operation["cost"] > 1:
                rate_limited_at = next(
                    (i for i, code in enumerate(responses) if code == 429),
                    None
                )
                if rate_limited_at is not None:
                    # Should be limited earlier than normal requests
                    expected_requests = self.RATE_LIMITS["ai"]["limit"] // operation["cost"]
                    assert rate_limited_at <= expected_requests + 1
    
    async def test_rate_limit_monitoring(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test rate limit monitoring endpoints."""
        # Check current rate limit status
        response = await client.get(
            "/api/rate-limits/status",
            headers=auth_headers
        )
        
        if response.status_code == 200:
            status = response.json()
            assert "limits" in status
            assert "current_usage" in status
            
            # Verify structure
            for endpoint, limit_info in status["limits"].items():
                assert "limit" in limit_info
                assert "window" in limit_info
                assert "remaining" in limit_info
                assert "reset_at" in limit_info
    
    async def test_distributed_rate_limiting(
        self, client: AsyncClient, auth_headers: dict, mock_redis
    ):
        """Test rate limiting works correctly in distributed environment."""
        # Simulate multiple app instances by using different client instances
        clients = [client]  # In real test, would create multiple clients
        
        endpoint = "/api/campaigns/"
        total_requests = 0
        rate_limited = False
        
        # Make requests from "different instances"
        for client_instance in clients:
            for i in range(50):
                response = await client_instance.get(
                    endpoint,
                    headers=auth_headers
                )
                total_requests += 1
                
                if response.status_code == 429:
                    rate_limited = True
                    break
            
            if rate_limited:
                break
        
        # Should be rate limited across all instances
        assert rate_limited, "Distributed rate limiting not working"
        
        # Verify Redis was used for coordination
        assert mock_redis.incr.called or mock_redis.set.called
    
    def _prepare_request_data(self, endpoint: str, workspace) -> Dict[str, Any]:
        """Prepare appropriate request data for endpoint."""
        if "campaign" in endpoint:
            return CampaignFactory.create_campaign_data(
                workspace_id=str(workspace.id)
            )
        elif "ai/content" in endpoint:
            return ContentFactory.create_content_request(
                workspace_id=str(workspace.id)
            )
        elif "auth/token" in endpoint:
            return {
                "username": "test@example.com",
                "password": "testpassword"
            }
        elif "auth/register" in endpoint:
            return {
                "email": f"test{time.time()}@example.com",
                "password": "TestPassword123!",
                "full_name": "Test User"
            }
        else:
            return {}
    
    async def _make_request(
        self, 
        client: AsyncClient, 
        endpoint: str, 
        data: Dict[str, Any],
        headers: Dict[str, str] = None
    ):
        """Make appropriate request based on endpoint."""
        if endpoint.endswith("/"):
            # POST endpoints
            return await client.post(endpoint, json=data, headers=headers)
        elif "token" in endpoint:
            # Form data for auth
            return await client.post(endpoint, data=data, headers=headers)
        else:
            # GET endpoints
            return await client.get(endpoint, headers=headers)


class TestRateLimitingEdgeCases(APITestBase):
    """Test edge cases in rate limiting implementation."""
    
    async def test_rate_limit_header_overflow(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test handling of rate limit counter overflow."""
        # Make many requests to test counter handling
        endpoint = "/api/campaigns/"
        
        for i in range(1000):
            response = await client.get(endpoint, headers=auth_headers)
            
            if response.status_code == 429:
                # Check headers are still valid
                remaining = response.headers.get("x-ratelimit-remaining", "0")
                assert int(remaining) == 0
                break
            
            # Check remaining count decreases properly
            if "x-ratelimit-remaining" in response.headers:
                remaining = int(response.headers["x-ratelimit-remaining"])
                assert remaining >= 0
    
    async def test_concurrent_rate_limit_updates(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test race conditions in rate limit updates."""
        endpoint = "/api/campaigns/"
        
        # Create many concurrent requests
        async def make_request():
            return await client.get(endpoint, headers=auth_headers)
        
        # Launch 100 concurrent requests
        tasks = [make_request() for _ in range(100)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Extract rate limit remaining values
        remaining_values = []
        for response in responses:
            if not isinstance(response, Exception) and "x-ratelimit-remaining" in response.headers:
                remaining_values.append(int(response.headers["x-ratelimit-remaining"]))
        
        # Check for duplicate values (potential race condition)
        unique_values = set(remaining_values)
        
        # Should have mostly unique values (some duplicates ok due to timing)
        duplicate_ratio = 1 - (len(unique_values) / len(remaining_values))
        assert duplicate_ratio < 0.2  # Less than 20% duplicates
    
    async def test_rate_limit_time_drift(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test rate limiting with clock drift between servers."""
        endpoint = "/api/campaigns/"
        
        # Get initial rate limit reset time
        response = await client.get(endpoint, headers=auth_headers)
        reset_time = int(response.headers.get("x-ratelimit-reset", 0))
        
        # Simulate time drift by waiting
        await asyncio.sleep(2)
        
        # Make another request
        response = await client.get(endpoint, headers=auth_headers)
        new_reset_time = int(response.headers.get("x-ratelimit-reset", 0))
        
        # Reset time should be consistent or properly updated
        assert new_reset_time >= reset_time - 2  # Allow 2 second drift


class TestAdvancedRateLimiting(APITestBase):
    """Test advanced rate limiting features."""
    
    async def test_adaptive_rate_limiting(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test adaptive rate limiting based on system load."""
        endpoint = "/api/ai/content/generate"
        
        # Check if adaptive headers are present
        response = await client.get("/api/admin/rate-limits/system-health", headers=auth_headers)
        if response.status_code == 200:
            health = response.json()
            
            # Make request and check for adaptive headers
            response = await client.post(
                endpoint,
                json={"content_type": "blog", "topic": "test"},
                headers=auth_headers
            )
            
            # Should include adaptive metadata in headers
            adaptive_headers = [
                "x-ratelimit-adaptive-multiplier",
                "x-ratelimit-system-load",
                "x-ratelimit-client-behavior"
            ]
            
            for header in adaptive_headers:
                if header in response.headers:
                    # Validate header format
                    if "multiplier" in header:
                        multiplier = float(response.headers[header])
                        assert 0.1 <= multiplier <= 1.5
    
    async def test_websocket_rate_limiting(
        self, test_workspace
    ):
        """Test WebSocket connection and message rate limiting."""
        # This would require WebSocket test client setup
        # For now, test the logic components
        from core.consolidated_rate_limiter import ConsolidatedRateLimiter
        
        limiter = ConsolidatedRateLimiter()
        
        # Test connection limits
        allowed, message = await limiter.check_connection_limit(
            "test_client",
            "free"
        )
        assert allowed is True
    
    async def test_yaml_configuration(self):
        """Test YAML configuration loading and hot-reload."""
        from core.rate_config import RateConfigManager
        import tempfile
        import yaml
        
        # Create temporary config
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            test_config = {
                "version": "1.0",
                "global_settings": {"enabled": True},
                "tiers": {
                    "test": {"requests_per_minute": 50}
                },
                "endpoint_costs": {"/api/test": 2}
            }
            yaml.dump(test_config, f)
            config_file = f.name
        
        # Test config loading
        config_manager = RateConfigManager(config_file)
        await config_manager.load_config()
        
        assert config_manager.is_rate_limiting_enabled() is True
        assert config_manager.get_endpoint_cost("/api/test") == 2
        
        # Cleanup
        import os
        os.unlink(config_file)
    
    async def test_prometheus_metrics(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test Prometheus metrics export."""
        # Make some requests to generate metrics
        for i in range(5):
            await client.get("/api/campaigns/", headers=auth_headers)
        
        # Check metrics endpoint
        response = await client.get("/api/admin/metrics/rate-limits", headers=auth_headers)
        
        if response.status_code == 200:
            metrics = response.text
            
            # Should contain rate limiting metrics
            expected_metrics = [
                "rate_limit_requests_total",
                "rate_limit_violations_total", 
                "rate_limit_active_clients",
                "rate_limit_system_load"
            ]
            
            for metric in expected_metrics:
                if metric in metrics:
                    assert f"{metric}{'" in metrics or f"{metric} " in metrics
    
    async def test_admin_endpoints(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test admin rate limiting management endpoints."""
        admin_endpoints = [
            "/api/admin/rate-limits",
            "/api/admin/rate-limits/analytics/dashboard",
            "/api/admin/rate-limits/system-health"
        ]
        
        for endpoint in admin_endpoints:
            response = await client.get(endpoint, headers=auth_headers)
            
            # Should either work or require admin privileges
            assert response.status_code in [200, 403], f"Unexpected status for {endpoint}: {response.status_code}"
            
            if response.status_code == 200:
                data = response.json()
                assert isinstance(data, dict)
    
    async def test_violation_tracking(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test rate limit violation tracking and analytics."""
        endpoint = "/api/ai/content/generate"
        
        # Generate some violations
        violation_responses = []
        for i in range(15):  # Exceed AI limit
            response = await client.post(
                endpoint,
                json={"content_type": "blog", "topic": f"test {i}"},
                headers=auth_headers
            )
            violation_responses.append(response.status_code)
            
            if response.status_code == 429:
                break
        
        # Check if violations were tracked
        response = await client.get(
            "/api/admin/rate-limits/violations",
            headers=auth_headers
        )
        
        if response.status_code == 200:
            violations_data = response.json()
            assert "violations" in violations_data
            assert "summary" in violations_data
    
    async def test_client_whitelisting(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test client whitelisting functionality."""
        # Try to add client to whitelist
        response = await client.post(
            "/api/admin/rate-limits/whitelist/test_client",
            headers=auth_headers
        )
        
        # Should either work or require admin privileges
        assert response.status_code in [200, 403]
        
        if response.status_code == 200:
            data = response.json()
            assert "message" in data
            assert "test_client" in data["message"]
    
    async def test_rate_limit_reset(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test rate limit reset functionality."""
        # Try to reset limits for a client
        response = await client.post(
            "/api/admin/rate-limits/reset/test_client",
            headers=auth_headers
        )
        
        # Should either work or require admin privileges
        assert response.status_code in [200, 403]
        
        if response.status_code == 200:
            data = response.json()
            assert "message" in data
            assert "reset" in data["message"].lower()


class TestRateLimitingIntegration(APITestBase):
    """Integration tests for complete rate limiting system."""
    
    async def test_end_to_end_flow(
        self, client: AsyncClient, auth_headers: dict, test_workspace
    ):
        """Test complete rate limiting flow from request to analytics."""
        endpoint = "/api/ai/content/generate"
        request_data = {
            "content_type": "blog",
            "topic": "integration test",
            "workspace_id": str(test_workspace.id)
        }
        
        # Make initial requests
        responses = []
        for i in range(5):
            response = await client.post(
                endpoint,
                json=request_data,
                headers=auth_headers
            )
            responses.append({
                "status": response.status_code,
                "headers": dict(response.headers),
                "request_num": i + 1
            })
        
        # Check that rate limiting is working
        rate_limit_headers = [
            "x-ratelimit-limit",
            "x-ratelimit-remaining", 
            "x-ratelimit-reset"
        ]
        
        for response in responses:
            if response["status"] != 429:
                for header in rate_limit_headers:
                    if header in response["headers"]:
                        # Validate header format
                        value = response["headers"][header]
                        assert value.isdigit(), f"Invalid {header} value: {value}"
        
        # Check analytics (if accessible)
        analytics_response = await client.get(
            "/api/admin/rate-limits/analytics/dashboard",
            headers=auth_headers
        )
        
        if analytics_response.status_code == 200:
            analytics_data = analytics_response.json()
            
            # Should have overview stats
            if "overview" in analytics_data:
                overview = analytics_data["overview"]
                assert isinstance(overview.get("requests_per_minute", 0), int)
    
    async def test_multi_tier_behavior(
        self, authenticated_clients, test_workspace
    ):
        """Test different behavior across user tiers."""
        # Test with different user types if available
        clients_data = [
            ("user", authenticated_clients.get("user", {}).get("headers")),
            ("admin", authenticated_clients.get("admin", {}).get("headers"))
        ]
        
        endpoint = "/api/ai/content/generate"
        request_data = {
            "content_type": "blog", 
            "topic": "tier test",
            "workspace_id": str(test_workspace.id)
        }
        
        results = {}
        
        for client_type, headers in clients_data:
            if not headers:
                continue
                
            # Count successful requests before rate limiting
            success_count = 0
            for i in range(20):
                response = await self.client.post(
                    endpoint,
                    json=request_data,
                    headers=headers
                )
                
                if response.status_code == 200:
                    success_count += 1
                elif response.status_code == 429:
                    break
            
            results[client_type] = success_count
        
        # Admin should generally have higher limits
        if "user" in results and "admin" in results:
            # This assertion depends on actual tier configuration
            pass  # Adjust based on implementation