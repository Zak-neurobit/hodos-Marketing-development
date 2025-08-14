"""Security tests for API endpoints."""
import pytest
import json
import jwt
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.base import APITestBase
from tests.factories import UserFactory, CampaignFactory


class TestAPISecurity(APITestBase):
    """Test API security measures."""
    
    @pytest.mark.security
    async def test_authentication_required(self, client):
        """Test that all protected endpoints require authentication."""
        protected_endpoints = [
            ("/api/campaigns/", "GET"),
            ("/api/campaigns/", "POST"),
            ("/api/analytics/summary", "GET"),
            ("/api/ai/content/generate", "POST"),
            ("/api/platforms/", "GET"),
            ("/api/billing/subscriptions", "GET"),
            ("/api/workspaces/", "GET"),
            ("/api/users/me", "GET"),
            ("/api/reports/generate", "POST")
        ]
        
        for endpoint, method in protected_endpoints:
            response = await client.request(method, endpoint)
            self.assert_error_response(response, 401, "Not authenticated")
    
    @pytest.mark.security
    async def test_invalid_token_formats(self, client):
        """Test various invalid token formats are rejected."""
        invalid_tokens = [
            "invalid_token",
            "Bearer",
            "Bearer ",
            "Bearer invalid.token.here",
            "Basic dXNlcjpwYXNz",  # Basic auth instead of Bearer
            "",
            "null",
            "undefined"
        ]
        
        for token in invalid_tokens:
            headers = {"Authorization": token} if token else {}
            response = await client.get("/api/users/me", headers=headers)
            assert response.status_code == 401
    
    @pytest.mark.security
    async def test_expired_token(self, client, test_user):
        """Test expired tokens are rejected."""
        # Create an expired token
        expired_token = jwt.encode(
            {
                "sub": test_user.email,
                "exp": datetime.utcnow() - timedelta(hours=1)
            },
            "secret_key",  # This should match your app's secret
            algorithm="HS256"
        )
        
        headers = {"Authorization": f"Bearer {expired_token}"}
        response = await client.get("/api/users/me", headers=headers)
        self.assert_error_response(response, 401)
    
    @pytest.mark.security
    async def test_sql_injection_prevention(self, auth_headers, test_workspace):
        """Test SQL injection prevention in various endpoints."""
        sql_injection_payloads = [
            "'; DROP TABLE campaigns; --",
            "1' OR '1'='1",
            "1'; UPDATE users SET is_superuser=true WHERE email='test@example.com'; --",
            "' UNION SELECT * FROM users --",
            "1' AND SLEEP(5) --"
        ]
        
        for payload in sql_injection_payloads:
            # Test in search parameters
            response = await self.client.get(
                f"/api/campaigns/search?q={payload}",
                headers=auth_headers
            )
            # Should return empty results or bad request, not error
            assert response.status_code in [200, 400]
            
            # Test in campaign creation
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=str(test_workspace.id),
                name=payload
            )
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            # Should either create with escaped name or reject
            assert response.status_code in [201, 422]
    
    @pytest.mark.security
    async def test_xss_prevention(self, auth_headers, test_workspace):
        """Test XSS prevention in user inputs."""
        xss_payloads = [
            "<script>alert('XSS')</script>",
            "<img src=x onerror=alert('XSS')>",
            "javascript:alert('XSS')",
            "<iframe src='javascript:alert(\"XSS\")'></iframe>",
            "<svg onload=alert('XSS')>",
            "';alert('XSS');//"
        ]
        
        for payload in xss_payloads:
            # Create campaign with XSS payload
            campaign_data = CampaignFactory.create_campaign_data(
                workspace_id=str(test_workspace.id),
                name=payload,
                description=payload
            )
            
            response = await self.client.post(
                "/api/campaigns/",
                json=campaign_data,
                headers=auth_headers
            )
            
            if response.status_code == 201:
                # If created, verify the content is escaped when retrieved
                created = response.json()
                response = await self.client.get(
                    f"/api/campaigns/{created['id']}",
                    headers=auth_headers
                )
                campaign = self.assert_response_ok(response)
                
                # Verify script tags are escaped or stripped
                assert "<script>" not in campaign["name"]
                assert "javascript:" not in campaign["description"]
    
    @pytest.mark.security
    async def test_path_traversal_prevention(self, auth_headers):
        """Test path traversal attack prevention."""
        path_traversal_payloads = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32\\config\\sam",
            "%2e%2e%2f%2e%2e%2f%2e%2e%2fetc%2fpasswd",
            "....//....//....//etc/passwd",
            "..%252f..%252f..%252fetc%252fpasswd"
        ]
        
        for payload in path_traversal_payloads:
            # Test in file upload endpoints
            response = await self.client.post(
                "/api/uploads/campaign-assets",
                headers=auth_headers,
                files={"file": (payload, b"test content", "text/plain")}
            )
            # Should reject or sanitize the filename
            assert response.status_code in [400, 422]
    
    @pytest.mark.security
    async def test_rate_limiting_enforcement(self, client):
        """Test rate limiting is enforced."""
        # Test login endpoint rate limiting (stricter)
        login_attempts = 0
        for i in range(10):
            response = await client.post(
                "/api/v1/auth/token",
                data={
                    "username": f"attacker{i}@example.com",
                    "password": "wrong_password"
                }
            )
            login_attempts += 1
            if response.status_code == 429:
                break
        
        assert login_attempts < 10, "Login rate limiting not enforced"
        
        # Verify rate limit headers
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers
    
    @pytest.mark.security
    async def test_authorization_boundaries(self, authenticated_clients, test_workspace):
        """Test authorization boundaries between users."""
        user1_headers = authenticated_clients["user"]["headers"]
        user1 = authenticated_clients["user"]["user"]
        
        # Create another user
        user2_data = UserFactory.create_user_data()
        response = await self.client.post(
            "/api/v1/auth/register",
            json=user2_data
        )
        user2_creds = self.assert_response_ok(response, 201)
        
        # Login as user2
        response = await self.client.post(
            "/api/v1/auth/token",
            data={
                "username": user2_data["email"],
                "password": user2_data["password"]
            }
        )
        user2_token = self.assert_response_ok(response)
        user2_headers = {"Authorization": f"Bearer {user2_token['access_token']}"}
        
        # User1 creates a campaign
        campaign_data = CampaignFactory.create_campaign_data(
            workspace_id=str(test_workspace.id)
        )
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers=user1_headers
        )
        user1_campaign = self.assert_response_ok(response, 201)
        
        # User2 should not be able to access user1's campaign
        response = await self.client.get(
            f"/api/campaigns/{user1_campaign['id']}",
            headers=user2_headers
        )
        self.assert_error_response(response, 403, "Forbidden")
        
        # User2 should not be able to modify user1's campaign
        response = await self.client.patch(
            f"/api/campaigns/{user1_campaign['id']}",
            json={"name": "Hacked Campaign"},
            headers=user2_headers
        )
        self.assert_error_response(response, 403, "Forbidden")
        
        # User2 should not be able to delete user1's campaign
        response = await self.client.delete(
            f"/api/campaigns/{user1_campaign['id']}",
            headers=user2_headers
        )
        self.assert_error_response(response, 403, "Forbidden")
    
    @pytest.mark.security
    async def test_admin_endpoints_protection(self, auth_headers, admin_headers):
        """Test admin-only endpoints are protected."""
        admin_endpoints = [
            ("/api/admin/users", "GET"),
            ("/api/admin/system/config", "GET"),
            ("/api/admin/analytics/global", "GET"),
            ("/api/white-label/clients", "POST"),
            ("/api/admin/audit-logs", "GET")
        ]
        
        for endpoint, method in admin_endpoints:
            # Regular user should be forbidden
            response = await self.client.request(method, endpoint, headers=auth_headers)
            self.assert_error_response(response, 403, "Forbidden")
            
            # Admin should have access
            response = await self.client.request(method, endpoint, headers=admin_headers)
            assert response.status_code != 403
    
    @pytest.mark.security
    async def test_password_security_requirements(self, client):
        """Test password security requirements are enforced."""
        weak_passwords = [
            "password",          # Too common
            "12345678",         # No letters
            "abcdefgh",         # No numbers
            "Aa1!",             # Too short
            "Password123",      # Common pattern
            "qwerty123!",       # Keyboard pattern
            " Aa1!Aa1! ",       # Leading/trailing spaces
        ]
        
        for weak_password in weak_passwords:
            user_data = UserFactory.create_user_data(password=weak_password)
            response = await client.post(
                "/api/v1/auth/register",
                json=user_data
            )
            # Should reject weak passwords
            assert response.status_code == 422
            self.assert_validation_error(response, "password")
    
    @pytest.mark.security
    async def test_sensitive_data_exposure(self, auth_headers, test_user):
        """Test that sensitive data is not exposed in responses."""
        # Get user profile
        response = await self.client.get("/api/users/me", headers=auth_headers)
        user_data = self.assert_response_ok(response)
        
        # Sensitive fields should not be present
        assert "password" not in user_data
        assert "password_hash" not in user_data
        assert "reset_token" not in user_data
        assert "api_key" not in user_data
        assert "stripe_customer_id" not in user_data
        
        # List users (if available)
        response = await self.client.get("/api/users/", headers=auth_headers)
        if response.status_code == 200:
            users = response.json()
            for user in users.get("items", []):
                assert "password" not in user
                assert "password_hash" not in user
    
    @pytest.mark.security
    async def test_cors_headers(self, client):
        """Test CORS headers are properly configured."""
        # OPTIONS request
        response = await client.options(
            "/api/campaigns/",
            headers={"Origin": "https://example.com"}
        )
        
        # Check CORS headers
        assert "Access-Control-Allow-Origin" in response.headers
        assert "Access-Control-Allow-Methods" in response.headers
        assert "Access-Control-Allow-Headers" in response.headers
        
        # Verify specific origins are allowed (not wildcard in production)
        allowed_origin = response.headers.get("Access-Control-Allow-Origin")
        assert allowed_origin != "*"  # Should not allow all origins in production
    
    @pytest.mark.security
    async def test_csrf_protection(self, auth_headers):
        """Test CSRF protection for state-changing operations."""
        # Test that state-changing operations require proper headers
        campaign_data = {"name": "CSRF Test Campaign"}
        
        # Request without CSRF token should fail for state-changing operations
        response = await self.client.post(
            "/api/campaigns/",
            json=campaign_data,
            headers={
                **auth_headers,
                "Origin": "https://evil-site.com"
            }
        )
        
        # Should either require CSRF token or validate origin
        if "X-CSRF-Token" in response.headers:
            assert response.status_code in [403, 422]
    
    @pytest.mark.security
    async def test_api_key_security(self, client, test_user, db_session):
        """Test API key authentication security."""
        # Generate API key
        response = await client.post(
            "/api/users/api-keys",
            headers={"Authorization": f"Bearer {test_user.token}"},
            json={"name": "Test API Key", "scopes": ["read", "write"]}
        )
        
        if response.status_code == 201:
            api_key_data = response.json()
            api_key = api_key_data.get("key")
            
            # Test API key format
            assert len(api_key) >= 32  # Should be sufficiently long
            assert api_key.isalnum()  # Should be alphanumeric
            
            # Test using API key
            response = await client.get(
                "/api/users/me",
                headers={"X-API-Key": api_key}
            )
            assert response.status_code == 200
            
            # Test invalid API key
            response = await client.get(
                "/api/users/me",
                headers={"X-API-Key": "invalid_api_key"}
            )
            assert response.status_code == 401
    
    @pytest.mark.security
    async def test_request_size_limits(self, auth_headers):
        """Test request size limits are enforced."""
        # Create very large payload
        large_data = {
            "name": "Large Campaign",
            "description": "x" * 1000000,  # 1MB of data
            "custom_data": {"key": "value"} * 10000
        }
        
        response = await self.client.post(
            "/api/campaigns/",
            json=large_data,
            headers=auth_headers
        )
        
        # Should reject overly large requests
        assert response.status_code in [413, 422]  # Payload too large or validation error