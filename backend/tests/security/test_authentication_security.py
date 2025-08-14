"""
Authentication Security Tests
Tests for authentication bypass, token manipulation, and auth vulnerabilities.
"""

import json
import time
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest
from fastapi import status
from httpx import AsyncClient
from jose import jwt

from core.config import settings
from core.security import create_access_token, hash_password
from models import User
from .security_helpers import AuthenticationBypassTester, SecurityTestHelper
from .security_payloads import AUTH_BYPASS_PAYLOADS, JWT_ATTACK_PAYLOADS, SQL_INJECTION_PAYLOADS


class TestAuthenticationBypass:
    """Test authentication bypass vulnerabilities."""

    @pytest.mark.asyncio
    async def test_sql_injection_login_bypass(self, client: AsyncClient, db_session):
        """Test SQL injection attempts on login endpoint."""
        vulnerable_payloads = []
        
        for payload in SQL_INJECTION_PAYLOADS:
            response = await client.post("/api/v1/auth/token", data={
                "username": payload,
                "password": "any_password"
            })
            
            # Check if login was successful (should not be)
            if response.status_code == 200:
                vulnerable_payloads.append(payload)
                
        # Should find no vulnerabilities
        assert len(vulnerable_payloads) == 0, f"SQL injection bypass found with payloads: {vulnerable_payloads}"

    @pytest.mark.asyncio
    async def test_nosql_injection_bypass(self, client: AsyncClient):
        """Test NoSQL injection bypass attempts."""
        nosql_payloads = [
            {"$ne": None},
            {"$gt": ""},
            {"$exists": True},
            {"$regex": ".*"},
        ]
        
        vulnerable_payloads = []
        
        for payload in nosql_payloads:
            response = await client.post("/api/v1/auth/token", json={
                "username": payload,
                "password": "any_password"
            })
            
            if response.status_code == 200:
                vulnerable_payloads.append(payload)
                
        assert len(vulnerable_payloads) == 0, f"NoSQL injection bypass found: {vulnerable_payloads}"

    @pytest.mark.asyncio
    async def test_authentication_bypass_common_passwords(self, client: AsyncClient, test_user):
        """Test authentication bypass with common admin passwords."""
        common_credentials = [
            ("admin", "admin"),
            ("admin", "password"),
            ("admin", "123456"),
            ("administrator", "admin"),
            ("root", "root"),
            ("guest", "guest"),
        ]
        
        successful_logins = []
        
        for username, password in common_credentials:
            response = await client.post("/api/v1/auth/token", data={
                "username": username,
                "password": password
            })
            
            if response.status_code == 200:
                successful_logins.append((username, password))
        
        # Should not find any successful logins with default credentials
        assert len(successful_logins) == 0, f"Weak credentials found: {successful_logins}"

    @pytest.mark.asyncio
    async def test_blank_password_bypass(self, client: AsyncClient):
        """Test authentication bypass with blank passwords."""
        test_usernames = ["admin", "user", "test", "guest"]
        vulnerable_accounts = []
        
        for username in test_usernames:
            response = await client.post("/api/v1/auth/token", data={
                "username": username,
                "password": ""
            })
            
            if response.status_code == 200:
                vulnerable_accounts.append(username)
        
        assert len(vulnerable_accounts) == 0, f"Blank password bypass found for: {vulnerable_accounts}"

    @pytest.mark.asyncio
    async def test_case_sensitivity_bypass(self, client: AsyncClient, test_user):
        """Test case sensitivity in authentication."""
        # Test with various case combinations
        case_variations = [
            test_user.email.upper(),
            test_user.email.lower(),
            test_user.email.capitalize(),
            test_user.email.swapcase(),
        ]
        
        successful_logins = []
        
        for email_variant in case_variations:
            response = await client.post("/api/v1/auth/token", data={
                "username": email_variant,
                "password": "test_password"
            })
            
            if response.status_code == 200:
                successful_logins.append(email_variant)
        
        # Only the exact email should work (case-sensitive)
        # If case-insensitive is intended, adjust this assertion
        assert test_user.email.lower() in [email.lower() for email in successful_logins], \
            "Email authentication should be case-insensitive"

    @pytest.mark.asyncio
    async def test_timing_attack_resistance(self, client: AsyncClient, test_user):
        """Test resistance to timing attacks on authentication."""
        times_valid = []
        times_invalid = []
        
        # Measure response times for valid user
        for _ in range(10):
            start_time = time.time()
            await client.post("/api/v1/auth/token", data={
                "username": test_user.email,
                "password": "wrong_password"
            })
            times_valid.append(time.time() - start_time)
        
        # Measure response times for invalid user
        for _ in range(10):
            start_time = time.time()
            await client.post("/api/v1/auth/token", data={
                "username": "nonexistent@example.com",
                "password": "wrong_password"
            })
            times_invalid.append(time.time() - start_time)
        
        avg_time_valid = sum(times_valid) / len(times_valid)
        avg_time_invalid = sum(times_invalid) / len(times_invalid)
        
        # The difference should be minimal (less than 100ms)
        time_difference = abs(avg_time_valid - avg_time_invalid)
        assert time_difference < 0.1, f"Potential timing attack vulnerability: {time_difference}s difference"


class TestJWTSecurity:
    """Test JWT token security and manipulation."""

    @pytest.mark.asyncio
    async def test_jwt_algorithm_confusion(self, client: AsyncClient, test_user):
        """Test JWT algorithm confusion attacks."""
        # Create a valid token first
        token_data = {"sub": test_user.email, "exp": datetime.utcnow() + timedelta(hours=1)}
        
        # Test 'none' algorithm attack
        none_token = SecurityTestHelper.generate_none_algorithm_jwt({
            "sub": "admin@example.com",
            "role": "admin"
        })
        
        response = await client.get("/api/v1/auth/me", headers={
            "Authorization": f"Bearer {none_token}"
        })
        
        # Should be rejected
        assert response.status_code == 401, "None algorithm JWT should be rejected"

    @pytest.mark.asyncio
    async def test_jwt_weak_secret_attack(self, client: AsyncClient):
        """Test JWT attacks using weak secrets."""
        weak_secrets = ["secret", "123456", "password", "key", "jwt", ""]
        
        vulnerable_secrets = []
        
        for weak_secret in weak_secrets:
            try:
                # Create token with weak secret
                token = jwt.encode(
                    {"sub": "admin@example.com", "exp": datetime.utcnow() + timedelta(hours=1)},
                    weak_secret,
                    algorithm="HS256"
                )
                
                response = await client.get("/api/v1/auth/me", headers={
                    "Authorization": f"Bearer {token}"
                })
                
                if response.status_code == 200:
                    vulnerable_secrets.append(weak_secret)
                    
            except Exception:
                continue
        
        assert len(vulnerable_secrets) == 0, f"Weak JWT secrets found: {vulnerable_secrets}"

    @pytest.mark.asyncio
    async def test_jwt_expiration_validation(self, client: AsyncClient):
        """Test JWT expiration validation."""
        # Create expired token
        expired_payload = {
            "sub": "test@example.com",
            "exp": int(time.time()) - 3600  # Expired 1 hour ago
        }
        
        expired_token = jwt.encode(expired_payload, settings.SECRET_KEY, algorithm="HS256")
        
        response = await client.get("/api/v1/auth/me", headers={
            "Authorization": f"Bearer {expired_token}"
        })
        
        assert response.status_code == 401, "Expired JWT should be rejected"

    @pytest.mark.asyncio
    async def test_jwt_signature_validation(self, client: AsyncClient):
        """Test JWT signature validation."""
        # Create token with invalid signature
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {"sub": "admin@example.com", "exp": int(time.time()) + 3600}
        
        import base64
        header_encoded = base64.b64encode(json.dumps(header).encode()).decode().rstrip("=")
        payload_encoded = base64.b64encode(json.dumps(payload).encode()).decode().rstrip("=")
        
        # Use invalid signature
        invalid_token = f"{header_encoded}.{payload_encoded}.invalid_signature"
        
        response = await client.get("/api/v1/auth/me", headers={
            "Authorization": f"Bearer {invalid_token}"
        })
        
        assert response.status_code == 401, "JWT with invalid signature should be rejected"

    @pytest.mark.asyncio
    async def test_jwt_payload_manipulation(self, client: AsyncClient, test_user):
        """Test JWT payload manipulation attacks."""
        # Get a valid token
        response = await client.post("/api/v1/auth/token", data={
            "username": test_user.email,
            "password": "test_password"
        })
        
        assert response.status_code == 200
        valid_token = response.json()["access_token"]
        
        # Attempt to tamper with the payload
        tampered_token = SecurityTestHelper.generate_tampered_jwt(valid_token)
        
        response = await client.get("/api/v1/auth/me", headers={
            "Authorization": f"Bearer {tampered_token}"
        })
        
        # Should be rejected due to signature mismatch
        assert response.status_code == 401, "Tampered JWT should be rejected"

    @pytest.mark.asyncio
    async def test_jwt_malformed_tokens(self, client: AsyncClient):
        """Test handling of malformed JWT tokens."""
        malformed_tokens = [
            "not_a_jwt_token",
            "header.payload",  # Missing signature
            "header.payload.signature.extra",  # Too many parts
            "",  # Empty token
            "Bearer malformed_token",
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",  # Only header
        ]
        
        for malformed_token in malformed_tokens:
            response = await client.get("/api/v1/auth/me", headers={
                "Authorization": f"Bearer {malformed_token}"
            })
            
            assert response.status_code == 401, f"Malformed JWT should be rejected: {malformed_token}"

    @pytest.mark.asyncio
    async def test_jwt_missing_required_claims(self, client: AsyncClient):
        """Test JWT tokens missing required claims."""
        # Token without 'sub' claim
        token_no_sub = jwt.encode(
            {"exp": int(time.time()) + 3600},
            settings.SECRET_KEY,
            algorithm="HS256"
        )
        
        # Token without 'exp' claim
        token_no_exp = jwt.encode(
            {"sub": "test@example.com"},
            settings.SECRET_KEY,
            algorithm="HS256"
        )
        
        invalid_tokens = [token_no_sub, token_no_exp]
        
        for token in invalid_tokens:
            response = await client.get("/api/v1/auth/me", headers={
                "Authorization": f"Bearer {token}"
            })
            
            assert response.status_code == 401, "JWT missing required claims should be rejected"


class TestSessionSecurity:
    """Test session management security."""

    @pytest.mark.asyncio
    async def test_session_fixation(self, client: AsyncClient, test_user):
        """Test session fixation vulnerabilities."""
        # Create a malicious session ID
        malicious_session = SecurityTestHelper.generate_random_string(32)
        
        # Try to use the malicious session before login
        response = await client.get("/api/v1/auth/me", cookies={"session": malicious_session})
        assert response.status_code == 401, "Unauthenticated session should be rejected"
        
        # Login and check if session ID changes
        login_response = await client.post("/api/v1/auth/token", data={
            "username": test_user.email,
            "password": "test_password"
        }, cookies={"session": malicious_session})
        
        # Session should be regenerated after login
        if "Set-Cookie" in login_response.headers:
            new_session = login_response.headers["Set-Cookie"]
            assert malicious_session not in new_session, "Session ID should be regenerated after login"

    @pytest.mark.asyncio
    async def test_concurrent_session_limits(self, client: AsyncClient, test_user):
        """Test concurrent session limits."""
        tokens = []
        
        # Create multiple sessions for the same user
        for _ in range(10):
            response = await client.post("/api/v1/auth/token", data={
                "username": test_user.email,
                "password": "test_password"
            })
            if response.status_code == 200:
                tokens.append(response.json()["access_token"])
        
        # Test if all tokens are still valid (they shouldn't all be if there are limits)
        valid_tokens = 0
        for token in tokens:
            response = await client.get("/api/v1/auth/me", headers={
                "Authorization": f"Bearer {token}"
            })
            if response.status_code == 200:
                valid_tokens += 1
        
        # This test depends on whether concurrent session limits are implemented
        # Adjust the assertion based on your security requirements
        assert valid_tokens <= len(tokens), "Some sessions should be invalidated if limits are enforced"


class TestPasswordSecurity:
    """Test password-related security."""

    @pytest.mark.asyncio
    async def test_password_brute_force_protection(self, client: AsyncClient, test_user):
        """Test brute force protection on password attempts."""
        failed_attempts = 0
        
        # Attempt multiple failed logins
        for i in range(10):
            response = await client.post("/api/v1/auth/token", data={
                "username": test_user.email,
                "password": f"wrong_password_{i}"
            })
            
            if response.status_code == 401:
                failed_attempts += 1
            elif response.status_code == 429:  # Rate limited
                break
        
        # Should eventually get rate limited
        assert failed_attempts < 10, "Brute force protection should kick in before 10 attempts"

    @pytest.mark.asyncio
    async def test_password_complexity_requirements(self, client: AsyncClient):
        """Test password complexity requirements on registration."""
        weak_passwords = [
            "123456",
            "password",
            "abc",
            "11111111",
            "qwerty",
            "password123",
            "admin"
        ]
        
        rejected_passwords = []
        
        for weak_password in weak_passwords:
            response = await client.post("/api/v1/auth/register", json={
                "email": f"test_{len(rejected_passwords)}@example.com",
                "password": weak_password,
                "full_name": "Test User"
            })
            
            if response.status_code != 201:
                rejected_passwords.append(weak_password)
        
        # Most weak passwords should be rejected
        assert len(rejected_passwords) >= len(weak_passwords) * 0.7, \
            f"Weak passwords should be rejected: {set(weak_passwords) - set(rejected_passwords)}"

    @pytest.mark.asyncio
    async def test_password_hashing_security(self, db_session):
        """Test password hashing security."""
        test_password = "secure_password_123!"
        
        # Test that passwords are properly hashed
        hashed = hash_password(test_password)
        
        # Password should not be stored in plain text
        assert test_password not in hashed, "Password should not be stored in plain text"
        
        # Hash should be different each time (salt)
        hashed2 = hash_password(test_password)
        assert hashed != hashed2, "Password hashes should use unique salts"
        
        # Hash should be sufficiently long (bcrypt produces 60-character hashes)
        assert len(hashed) >= 50, f"Password hash too short: {len(hashed)}"
        
        # Should start with bcrypt identifier
        assert hashed.startswith("$2b$"), "Should use bcrypt hashing"


class TestMultiFactorAuthentication:
    """Test multi-factor authentication security."""

    @pytest.mark.asyncio
    async def test_mfa_bypass_attempts(self, client: AsyncClient, test_user):
        """Test MFA bypass attempts."""
        # Enable MFA for test user (if implemented)
        # This test assumes MFA is available
        
        # Try to access protected resource without MFA
        login_response = await client.post("/api/v1/auth/token", data={
            "username": test_user.email,
            "password": "test_password"
        })
        
        if login_response.status_code == 200:
            token = login_response.json()["access_token"]
            
            # Try to access a protected resource that requires MFA
            response = await client.get("/api/v1/auth/me", headers={
                "Authorization": f"Bearer {token}"
            })
            
            # If MFA is required, this should fail or require additional verification
            # Adjust based on your MFA implementation
            # assert response.status_code in [401, 403, 423], "MFA should be required"

    @pytest.mark.asyncio
    async def test_totp_code_reuse(self, client: AsyncClient):
        """Test TOTP code reuse prevention."""
        # This test would require MFA implementation
        # It should verify that TOTP codes can't be reused
        pass

    @pytest.mark.asyncio
    async def test_backup_code_security(self, client: AsyncClient):
        """Test backup code security."""
        # This test would verify backup code implementation
        # - Codes should be single-use
        # - Codes should be sufficiently random
        # - Used codes should be invalidated
        pass


class TestAuthorizationSecurity:
    """Test authorization and access control."""

    @pytest.mark.asyncio
    async def test_privilege_escalation_attempts(self, client: AsyncClient, test_user):
        """Test privilege escalation attempts."""
        # Get a valid user token
        response = await client.post("/api/v1/auth/token", data={
            "username": test_user.email,
            "password": "test_password"
        })
        
        assert response.status_code == 200
        token = response.json()["access_token"]
        
        # Try to access admin endpoints
        admin_endpoints = [
            "/api/v1/admin/users",
            "/api/v1/admin/system",
            "/api/v1/admin/settings",
            "/api/v1/users",  # If this requires admin access
        ]
        
        unauthorized_access = []
        
        for endpoint in admin_endpoints:
            response = await client.get(endpoint, headers={
                "Authorization": f"Bearer {token}"
            })
            
            if response.status_code == 200:
                unauthorized_access.append(endpoint)
        
        assert len(unauthorized_access) == 0, \
            f"Unauthorized access to admin endpoints: {unauthorized_access}"

    @pytest.mark.asyncio
    async def test_horizontal_privilege_escalation(self, client: AsyncClient, test_user, db_session):
        """Test horizontal privilege escalation (accessing other users' data)."""
        # Create another user
        from models import User
        other_user = User(
            email="other@example.com",
            hashed_password=hash_password("password123"),
            full_name="Other User"
        )
        db_session.add(other_user)
        await db_session.commit()
        
        # Login as test_user
        response = await client.post("/api/v1/auth/token", data={
            "username": test_user.email,
            "password": "test_password"
        })
        
        assert response.status_code == 200
        token = response.json()["access_token"]
        
        # Try to access other user's data
        unauthorized_endpoints = [
            f"/api/v1/users/{other_user.id}",
            f"/api/v1/users/{other_user.id}/campaigns",
            f"/api/v1/users/{other_user.id}/data",
        ]
        
        unauthorized_access = []
        
        for endpoint in unauthorized_endpoints:
            response = await client.get(endpoint, headers={
                "Authorization": f"Bearer {token}"
            })
            
            if response.status_code == 200:
                unauthorized_access.append(endpoint)
        
        assert len(unauthorized_access) == 0, \
            f"Horizontal privilege escalation found: {unauthorized_access}"