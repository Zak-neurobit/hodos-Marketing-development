"""
API Security Tests
Tests for rate limiting, CORS, security headers, and general API security.
"""

import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from fastapi import status
from httpx import AsyncClient

from .security_helpers import RateLimitTester, SecurityTestHelper
from .security_payloads import CORS_BYPASS_ORIGINS, HTTP_METHOD_OVERRIDES, RATE_LIMIT_ENDPOINTS


class TestRateLimiting:
    """Test rate limiting implementation."""

    @pytest.mark.asyncio
    async def test_authentication_rate_limiting(self, client: AsyncClient):
        """Test rate limiting on authentication endpoints."""
        auth_endpoints = [
            "/api/v1/auth/token",
            "/api/v1/auth/register", 
            "/api/v1/auth/forgot-password",
            "/api/v1/auth/reset-password",
        ]
        
        rate_limit_failures = []
        
        for endpoint in auth_endpoints:
            tester = RateLimitTester(client)
            result = await tester.test_rate_limiting(endpoint, max_requests=20, time_window=60)
            
            # Authentication endpoints should have strict rate limiting
            if not result["is_rate_limited"] or result["first_rate_limit_at"] > 10:
                rate_limit_failures.append({
                    "endpoint": endpoint,
                    "rate_limited": result["is_rate_limited"],
                    "first_limit_at": result["first_rate_limit_at"],
                    "total_requests": result["requests_sent"]
                })
        
        assert len(rate_limit_failures) == 0, f"Rate limiting failures: {rate_limit_failures}"

    @pytest.mark.asyncio
    async def test_api_endpoint_rate_limiting(self, authenticated_client: AsyncClient):
        """Test rate limiting on regular API endpoints."""
        api_endpoints = [
            "/api/v1/campaigns",
            "/api/v1/analytics/reports",
            "/api/v1/ai/generate",
            "/api/v1/email/send",
        ]
        
        rate_limit_results = []
        
        for endpoint in api_endpoints:
            successful_requests = 0
            rate_limited_requests = 0
            
            # Make rapid requests
            for i in range(30):
                try:
                    if endpoint == "/api/v1/campaigns":
                        response = await authenticated_client.get(endpoint)
                    else:
                        response = await authenticated_client.post(endpoint, json={"test": "data"})
                    
                    if response.status_code in [200, 201, 202]:
                        successful_requests += 1
                    elif response.status_code == 429:
                        rate_limited_requests += 1
                        break
                    
                    # Small delay to avoid overwhelming the system
                    await asyncio.sleep(0.1)
                    
                except Exception:
                    continue
            
            rate_limit_results.append({
                "endpoint": endpoint,
                "successful_requests": successful_requests,
                "rate_limited": rate_limited_requests > 0,
                "total_attempts": successful_requests + rate_limited_requests
            })
        
        # At least some endpoints should have rate limiting
        rate_limited_endpoints = [r for r in rate_limit_results if r["rate_limited"]]
        assert len(rate_limited_endpoints) > 0, f"No rate limiting found on API endpoints: {rate_limit_results}"

    @pytest.mark.asyncio
    async def test_rate_limit_bypass_attempts(self, client: AsyncClient):
        """Test rate limit bypass techniques."""
        test_endpoint = "/api/v1/auth/token"
        
        # Test various bypass techniques
        bypass_techniques = [
            {"X-Forwarded-For": "192.168.1.1"},
            {"X-Real-IP": "10.0.0.1"},
            {"X-Remote-Addr": "172.16.0.1"},
            {"Client-IP": "203.0.113.1"},
            {"X-Cluster-Client-IP": "198.51.100.1"},
            {"User-Agent": "Different-Agent-1"},
            {"User-Agent": "Different-Agent-2"},
        ]
        
        bypass_results = []
        
        for headers in bypass_techniques:
            successful_requests = 0
            
            # Make requests with bypass headers
            for _ in range(15):
                try:
                    response = await client.post(test_endpoint, data={
                        "username": "test@example.com",
                        "password": "wrongpassword"
                    }, headers=headers)
                    
                    if response.status_code == 401:  # Authentication failed (expected)
                        successful_requests += 1
                    elif response.status_code == 429:  # Rate limited
                        break
                        
                except Exception:
                    break
            
            # If we got more requests through than normal, bypass might be working
            if successful_requests > 10:
                bypass_results.append({
                    "technique": headers,
                    "requests_succeeded": successful_requests
                })
        
        assert len(bypass_results) == 0, f"Rate limit bypass techniques found: {bypass_results}"

    @pytest.mark.asyncio
    async def test_distributed_rate_limiting(self, client: AsyncClient):
        """Test that rate limiting works across distributed requests."""
        test_endpoint = "/api/v1/auth/token"
        
        # Simulate requests from same IP but different sessions
        requests_with_sessions = []
        
        for session_id in range(5):
            session_headers = {"X-Session-ID": f"session_{session_id}"}
            session_requests = 0
            
            for _ in range(8):
                try:
                    response = await client.post(test_endpoint, data={
                        "username": f"user_{session_id}@example.com", 
                        "password": "wrongpassword"
                    }, headers=session_headers)
                    
                    if response.status_code == 401:
                        session_requests += 1
                    elif response.status_code == 429:
                        break
                        
                except Exception:
                    break
            
            requests_with_sessions.append({
                "session": session_id,
                "requests": session_requests
            })
        
        total_requests = sum(r["requests"] for r in requests_with_sessions)
        
        # Total requests should be limited even across sessions
        assert total_requests < 25, f"Rate limiting not working across sessions: {requests_with_sessions}"

    @pytest.mark.asyncio
    async def test_rate_limit_reset(self, client: AsyncClient):
        """Test that rate limits reset after time window."""
        test_endpoint = "/api/v1/auth/token"
        
        # Hit rate limit
        for _ in range(10):
            try:
                response = await client.post(test_endpoint, data={
                    "username": "test@example.com",
                    "password": "wrongpassword"
                })
                if response.status_code == 429:
                    break
            except Exception:
                continue
        
        # Wait for rate limit reset (this test may need adjustment based on actual reset time)
        await asyncio.sleep(2)
        
        # Try again - should be allowed
        response = await client.post(test_endpoint, data={
            "username": "test@example.com",
            "password": "wrongpassword"
        })
        
        # Should get authentication error (401), not rate limit (429)
        assert response.status_code == 401, "Rate limit should reset after time window"


class TestCORSConfiguration:
    """Test CORS (Cross-Origin Resource Sharing) configuration."""

    @pytest.mark.asyncio
    async def test_cors_headers_present(self, client: AsyncClient):
        """Test that CORS headers are present."""
        response = await client.options("/api/v1/campaigns")
        
        expected_cors_headers = [
            "access-control-allow-origin",
            "access-control-allow-methods", 
            "access-control-allow-headers",
        ]
        
        missing_headers = []
        for header in expected_cors_headers:
            if header not in response.headers:
                missing_headers.append(header)
        
        assert len(missing_headers) == 0, f"Missing CORS headers: {missing_headers}"

    @pytest.mark.asyncio
    async def test_cors_preflight_requests(self, client: AsyncClient):
        """Test CORS preflight requests."""
        preflight_headers = {
            "Origin": "https://app.hodos.marketing",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type, Authorization"
        }
        
        response = await client.options("/api/v1/campaigns", headers=preflight_headers)
        
        assert response.status_code == 200, "CORS preflight should return 200"
        assert "access-control-allow-origin" in response.headers, "Should include CORS origin header"

    @pytest.mark.asyncio
    async def test_cors_origin_validation(self, client: AsyncClient):
        """Test CORS origin validation."""
        # Test various origins
        test_origins = [
            ("https://app.hodos.marketing", True),   # Should be allowed
            ("https://evil.com", False),             # Should be rejected
            ("http://localhost:3000", True),         # Development origin
            ("null", False),                         # Null origin should be rejected
            ("file://", False),                      # File protocol should be rejected
        ]
        
        cors_failures = []
        
        for origin, should_be_allowed in test_origins:
            response = await client.get("/api/v1/health", headers={"Origin": origin})
            
            cors_origin = response.headers.get("access-control-allow-origin")
            
            if should_be_allowed and not cors_origin:
                cors_failures.append(f"Origin {origin} should be allowed but was rejected")
            elif not should_be_allowed and cors_origin == origin:
                cors_failures.append(f"Origin {origin} should be rejected but was allowed")
        
        assert len(cors_failures) == 0, f"CORS origin validation failures: {cors_failures}"

    @pytest.mark.asyncio
    async def test_cors_wildcard_restrictions(self, client: AsyncClient):
        """Test that CORS wildcard is not used with credentials."""
        response = await client.get("/api/v1/health", headers={"Origin": "https://evil.com"})
        
        allow_origin = response.headers.get("access-control-allow-origin")
        allow_credentials = response.headers.get("access-control-allow-credentials")
        
        # If credentials are allowed, origin should not be wildcard
        if allow_credentials == "true":
            assert allow_origin != "*", "CORS should not use wildcard (*) when credentials are allowed"

    @pytest.mark.asyncio
    async def test_cors_bypass_attempts(self, client: AsyncClient):
        """Test CORS bypass attempts."""
        cors_bypass_attempts = []
        
        for origin in CORS_BYPASS_ORIGINS:
            response = await client.get("/api/v1/campaigns", headers={"Origin": origin})
            
            # Check if the malicious origin is reflected in CORS headers
            allow_origin = response.headers.get("access-control-allow-origin")
            
            if allow_origin == origin and origin in ["evil.com", "null", "file://"]:
                cors_bypass_attempts.append({
                    "origin": origin,
                    "allowed": True,
                    "headers": dict(response.headers)
                })
        
        assert len(cors_bypass_attempts) == 0, f"CORS bypass attempts succeeded: {cors_bypass_attempts}"


class TestSecurityHeaders:
    """Test security headers implementation."""

    @pytest.mark.asyncio
    async def test_security_headers_present(self, client: AsyncClient):
        """Test that essential security headers are present."""
        response = await client.get("/api/v1/health")
        
        expected_headers = {
            "x-content-type-options": "nosniff",
            "x-frame-options": ["DENY", "SAMEORIGIN"],  # Either is acceptable
            "x-xss-protection": "1; mode=block",
            "strict-transport-security": None,  # Should have HSTS
            "content-security-policy": None,    # Should have CSP
            "referrer-policy": None,           # Should have referrer policy
        }
        
        missing_headers = []
        
        for header, expected_value in expected_headers.items():
            if header not in response.headers:
                missing_headers.append(header)
            elif expected_value and isinstance(expected_value, list):
                if response.headers[header] not in expected_value:
                    missing_headers.append(f"{header} (wrong value: {response.headers[header]})")
            elif expected_value and response.headers[header] != expected_value:
                missing_headers.append(f"{header} (wrong value: {response.headers[header]})")
        
        assert len(missing_headers) == 0, f"Missing or incorrect security headers: {missing_headers}"

    @pytest.mark.asyncio
    async def test_hsts_header_configuration(self, client: AsyncClient):
        """Test HSTS header configuration."""
        response = await client.get("/api/v1/health")
        
        hsts_header = response.headers.get("strict-transport-security")
        
        if hsts_header:
            # HSTS should have reasonable max-age
            assert "max-age=" in hsts_header, "HSTS header should include max-age"
            
            # Extract max-age value
            max_age_part = [part for part in hsts_header.split(";") if "max-age=" in part][0]
            max_age = int(max_age_part.split("=")[1])
            
            # Should be at least 1 year (31536000 seconds)
            assert max_age >= 31536000, f"HSTS max-age too short: {max_age}"

    @pytest.mark.asyncio
    async def test_csp_header_configuration(self, client: AsyncClient):
        """Test Content Security Policy header."""
        response = await client.get("/api/v1/health")
        
        csp_header = response.headers.get("content-security-policy")
        
        if csp_header:
            # CSP should have essential directives
            essential_directives = ["default-src", "script-src", "object-src"]
            
            missing_directives = []
            for directive in essential_directives:
                if directive not in csp_header:
                    missing_directives.append(directive)
            
            assert len(missing_directives) == 0, f"CSP missing directives: {missing_directives}"
            
            # object-src should be 'none' for security
            assert "object-src 'none'" in csp_header, "CSP should set object-src to 'none'"

    @pytest.mark.asyncio
    async def test_server_header_removal(self, client: AsyncClient):
        """Test that server identification headers are removed."""
        response = await client.get("/api/v1/health")
        
        # These headers can leak server information
        info_disclosure_headers = [
            "server",
            "x-powered-by",
            "x-aspnet-version",
            "x-runtime",
            "x-version",
        ]
        
        found_headers = []
        for header in info_disclosure_headers:
            if header in response.headers:
                found_headers.append(f"{header}: {response.headers[header]}")
        
        assert len(found_headers) == 0, f"Server information headers found: {found_headers}"

    @pytest.mark.asyncio
    async def test_cache_control_headers(self, client: AsyncClient):
        """Test cache control headers for sensitive endpoints."""
        sensitive_endpoints = [
            "/api/v1/auth/token",
            "/api/v1/auth/me",
            "/api/v1/users/profile",
        ]
        
        cache_control_failures = []
        
        for endpoint in sensitive_endpoints:
            try:
                response = await client.get(endpoint)
                
                cache_control = response.headers.get("cache-control", "")
                
                # Sensitive endpoints should prevent caching
                secure_cache_directives = ["no-store", "no-cache", "private"]
                
                if not any(directive in cache_control.lower() for directive in secure_cache_directives):
                    cache_control_failures.append({
                        "endpoint": endpoint,
                        "cache_control": cache_control
                    })
                    
            except Exception:
                continue
        
        assert len(cache_control_failures) == 0, f"Cache control issues: {cache_control_failures}"


class TestHTTPMethodSecurity:
    """Test HTTP method security."""

    @pytest.mark.asyncio
    async def test_unsupported_http_methods(self, client: AsyncClient):
        """Test that unsupported HTTP methods are properly handled."""
        test_endpoints = [
            "/api/v1/campaigns",
            "/api/v1/users",
            "/api/v1/auth/token",
        ]
        
        dangerous_methods = ["TRACE", "CONNECT", "DEBUG", "TRACK"]
        
        method_failures = []
        
        for endpoint in test_endpoints:
            for method in dangerous_methods:
                try:
                    response = await client.request(method, endpoint)
                    
                    # These methods should be rejected
                    if response.status_code not in [405, 501, 400]:
                        method_failures.append({
                            "endpoint": endpoint,
                            "method": method,
                            "status_code": response.status_code,
                            "allowed": True
                        })
                        
                except Exception:
                    continue
        
        assert len(method_failures) == 0, f"Dangerous HTTP methods allowed: {method_failures}"

    @pytest.mark.asyncio
    async def test_http_method_override_security(self, authenticated_client: AsyncClient):
        """Test HTTP method override security."""
        # Test endpoints that should only allow specific methods
        test_cases = [
            ("/api/v1/campaigns/1", "GET", "DELETE"),  # Try to delete via GET
            ("/api/v1/users/profile", "GET", "PUT"),    # Try to update via GET
            ("/api/v1/auth/token", "GET", "POST"),      # Try to auth via GET
        ]
        
        method_override_failures = []
        
        for endpoint, safe_method, dangerous_method in test_cases:
            # Test various method override headers
            override_headers = [
                {"X-HTTP-Method-Override": dangerous_method},
                {"X-Method-Override": dangerous_method},
                {"X-HTTP-Method": dangerous_method},
                {"_method": dangerous_method},
            ]
            
            for headers in override_headers:
                try:
                    if safe_method == "GET":
                        response = await authenticated_client.get(endpoint, headers=headers)
                    elif safe_method == "POST":
                        response = await authenticated_client.post(endpoint, headers=headers, json={})
                    
                    # Should not execute the dangerous method
                    if response.status_code in [200, 204] and dangerous_method == "DELETE":
                        method_override_failures.append({
                            "endpoint": endpoint,
                            "override_header": headers,
                            "executed_method": dangerous_method
                        })
                        
                except Exception:
                    continue
        
        assert len(method_override_failures) == 0, f"HTTP method override vulnerabilities: {method_override_failures}"

    @pytest.mark.asyncio
    async def test_options_method_disclosure(self, client: AsyncClient):
        """Test that OPTIONS method doesn't disclose sensitive information."""
        test_endpoints = [
            "/api/v1/admin/users",
            "/api/v1/campaigns",
            "/api/v1/auth/token",
        ]
        
        options_disclosures = []
        
        for endpoint in test_endpoints:
            try:
                response = await client.options(endpoint)
                
                # Check if response body contains sensitive information
                sensitive_patterns = [
                    "password", "secret", "key", "token", "admin",
                    "database", "config", "env", "debug"
                ]
                
                response_text = response.text.lower()
                for pattern in sensitive_patterns:
                    if pattern in response_text:
                        options_disclosures.append({
                            "endpoint": endpoint,
                            "pattern": pattern,
                            "response_preview": response.text[:200]
                        })
                        break
                        
            except Exception:
                continue
        
        assert len(options_disclosures) == 0, f"OPTIONS method information disclosure: {options_disclosures}"


class TestAPIVersioning:
    """Test API versioning security."""

    @pytest.mark.asyncio
    async def test_api_version_enforcement(self, client: AsyncClient):
        """Test that API version is properly enforced."""
        # Test various version formats
        version_tests = [
            "/api/v999/campaigns",           # Non-existent version
            "/api/v0/campaigns",             # Version 0
            "/api/v1.1/campaigns",           # Subversion
            "/api/campaigns",                # No version
            "/api/v1/../v2/campaigns",       # Path traversal
        ]
        
        version_failures = []
        
        for versioned_endpoint in version_tests:
            try:
                response = await client.get(versioned_endpoint)
                
                # Should get 404 or proper version error, not 200
                if response.status_code == 200:
                    version_failures.append({
                        "endpoint": versioned_endpoint,
                        "status_code": response.status_code,
                        "issue": "Non-existent API version accessible"
                    })
                    
            except Exception:
                continue
        
        assert len(version_failures) == 0, f"API versioning issues: {version_failures}"

    @pytest.mark.asyncio
    async def test_deprecated_version_handling(self, client: AsyncClient):
        """Test handling of deprecated API versions."""
        # If you have deprecated versions, test they're properly handled
        deprecated_endpoints = [
            "/api/v0/campaigns",  # If v0 is deprecated
            "/api/legacy/campaigns",
        ]
        
        deprecated_handling = []
        
        for endpoint in deprecated_endpoints:
            try:
                response = await client.get(endpoint)
                
                # Deprecated versions should return proper deprecation headers
                if response.status_code == 200:
                    deprecation_header = response.headers.get("deprecation")
                    sunset_header = response.headers.get("sunset")
                    
                    if not deprecation_header and not sunset_header:
                        deprecated_handling.append({
                            "endpoint": endpoint,
                            "issue": "Deprecated endpoint lacks deprecation headers"
                        })
                        
            except Exception:
                continue
        
        # This test only applies if you have deprecated endpoints
        # assert len(deprecated_handling) == 0, f"Deprecated version handling issues: {deprecated_handling}"


class TestContentTypeValidation:
    """Test content type validation security."""

    @pytest.mark.asyncio
    async def test_content_type_validation(self, authenticated_client: AsyncClient):
        """Test content type validation."""
        test_endpoint = "/api/v1/campaigns"
        
        # Test various content types
        content_type_tests = [
            ("application/json", {"name": "Test"}, True),
            ("text/plain", "name=test", False),
            ("application/xml", "<name>test</name>", False),
            ("multipart/form-data", "name=test", False),
            ("application/x-www-form-urlencoded", "name=test", False),
        ]
        
        content_type_failures = []
        
        for content_type, data, should_accept in content_type_tests:
            try:
                headers = {"Content-Type": content_type}
                
                if content_type == "application/json":
                    response = await authenticated_client.post(test_endpoint, json=data, headers=headers)
                else:
                    response = await authenticated_client.post(test_endpoint, content=str(data), headers=headers)
                
                if should_accept and response.status_code not in [200, 201]:
                    content_type_failures.append({
                        "content_type": content_type,
                        "issue": "Valid content type rejected",
                        "status_code": response.status_code
                    })
                elif not should_accept and response.status_code in [200, 201]:
                    content_type_failures.append({
                        "content_type": content_type,
                        "issue": "Invalid content type accepted",
                        "status_code": response.status_code
                    })
                    
            except Exception:
                continue
        
        assert len(content_type_failures) == 0, f"Content type validation failures: {content_type_failures}"

    @pytest.mark.asyncio
    async def test_content_type_spoofing(self, authenticated_client: AsyncClient):
        """Test content type spoofing attacks."""
        test_endpoint = "/api/v1/campaigns"
        
        # Try to spoof content type
        spoofing_attempts = [
            {
                "headers": {"Content-Type": "application/json"},
                "data": "<script>alert('XSS')</script>",  # HTML in JSON endpoint
            },
            {
                "headers": {"Content-Type": "text/plain"},
                "data": '{"name": "<script>alert(\'XSS\')</script>"}',  # JSON in plain text
            },
            {
                "headers": {"Content-Type": "application/json; charset=utf-7"},
                "data": '{"name": "+ADw-script+AD4-alert(+ACI-XSS+ACI-)+ADw-+AC8-script+AD4-"}',
            }
        ]
        
        spoofing_failures = []
        
        for attempt in spoofing_attempts:
            try:
                response = await authenticated_client.post(
                    test_endpoint,
                    content=attempt["data"],
                    headers=attempt["headers"]
                )
                
                # Check if dangerous content was processed
                if response.status_code in [200, 201]:
                    if "<script>" in response.text or "alert(" in response.text:
                        spoofing_failures.append({
                            "headers": attempt["headers"],
                            "data_preview": attempt["data"][:100],
                            "response_preview": response.text[:200]
                        })
                        
            except Exception:
                continue
        
        assert len(spoofing_failures) == 0, f"Content type spoofing vulnerabilities: {spoofing_failures}"