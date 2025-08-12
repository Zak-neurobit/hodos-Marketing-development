"""
Enhanced Authentication Tests
Test suite for authentication, authorization, and security features
"""

import pytest
import pytest_asyncio
from unittest.mock import Mock, patch
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
import pyotp

from models.user import User
from core.security import (
    get_password_hash, verify_password,
    create_access_token, create_refresh_token,
    decode_token
)


class TestAuthentication:
    """Test authentication endpoints and flows."""
    
    @pytest.mark.asyncio
    async def test_user_registration(self, client: AsyncClient):
        """Test user registration flow."""
        registration_data = {
            "email": "newuser@hodos.marketing",
            "username": "newuser",
            "password": "SecurePassword123!",
            "full_name": "New User"
        }
        
        response = await client.post(
            "/api/v1/auth/register",
            json=registration_data
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == registration_data["email"]
        assert data["username"] == registration_data["username"]
        assert "id" in data
        assert "password" not in data
    
    @pytest.mark.asyncio
    async def test_user_login(self, client: AsyncClient, test_user: User):
        """Test user login with credentials."""
        login_data = {
            "username": test_user.email,
            "password": "testpassword123"
        }
        
        response = await client.post(
            "/api/v1/auth/login",
            data=login_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        
        # Verify token can be decoded
        payload = decode_token(data["access_token"])
        assert payload["sub"] == test_user.email
    
    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client: AsyncClient):
        """Test login with invalid credentials."""
        login_data = {
            "username": "invalid@example.com",
            "password": "wrongpassword"
        }
        
        response = await client.post(
            "/api/v1/auth/login",
            data=login_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        assert response.status_code == 401
        assert response.json()["detail"] == "Incorrect username or password"
    
    @pytest.mark.asyncio
    async def test_token_refresh(
        self,
        client: AsyncClient,
        test_user: User
    ):
        """Test token refresh flow."""
        # First login to get tokens
        login_response = await client.post(
            "/api/v1/auth/login",
            data={"username": test_user.email, "password": "testpassword123"},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        refresh_token = login_response.json()["refresh_token"]
        
        # Use refresh token
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        
        # New tokens should be different
        assert data["access_token"] != login_response.json()["access_token"]
    
    @pytest.mark.asyncio
    async def test_protected_endpoint(
        self,
        authenticated_client: AsyncClient,
        test_user: User
    ):
        """Test accessing protected endpoint with valid token."""
        response = await authenticated_client.get("/api/v1/auth/me")
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["id"] == str(test_user.id)
    
    @pytest.mark.asyncio
    async def test_protected_endpoint_no_token(self, client: AsyncClient):
        """Test accessing protected endpoint without token."""
        response = await client.get("/api/v1/auth/me")
        
        assert response.status_code == 401
        assert response.json()["detail"] == "Not authenticated"
    
    @pytest.mark.asyncio
    async def test_logout(self, authenticated_client: AsyncClient):
        """Test logout functionality."""
        response = await authenticated_client.post("/api/v1/auth/logout")
        
        assert response.status_code == 200
        assert response.json()["message"] == "Successfully logged out"


class TestPasswordSecurity:
    """Test password security features."""
    
    def test_password_hashing(self):
        """Test password hashing and verification."""
        password = "SecurePassword123!"
        hashed = get_password_hash(password)
        
        # Hash should be different from original
        assert hashed != password
        
        # Should verify correctly
        assert verify_password(password, hashed)
        
        # Wrong password should fail
        assert not verify_password("WrongPassword", hashed)
    
    @pytest.mark.asyncio
    async def test_password_reset_request(
        self,
        client: AsyncClient,
        test_user: User
    ):
        """Test password reset request."""
        with patch('api.auth.send_password_reset_email') as mock_send:
            response = await client.post(
                "/api/v1/auth/password-reset-request",
                json={"email": test_user.email}
            )
            
            assert response.status_code == 200
            assert mock_send.called
    
    @pytest.mark.asyncio
    async def test_password_reset_confirm(
        self,
        client: AsyncClient,
        test_user: User,
        db_session: AsyncSession
    ):
        """Test password reset confirmation."""
        # Create reset token
        reset_token = create_access_token(
            data={"sub": test_user.email, "type": "password_reset"},
            expires_delta=timedelta(hours=1)
        )
        
        new_password = "NewSecurePassword123!"
        
        response = await client.post(
            "/api/v1/auth/password-reset-confirm",
            json={
                "token": reset_token,
                "new_password": new_password
            }
        )
        
        assert response.status_code == 200
        
        # Verify password was changed
        await db_session.refresh(test_user)
        assert verify_password(new_password, test_user.hashed_password)


class TestTwoFactorAuth:
    """Test 2FA functionality."""
    
    @pytest.mark.asyncio
    async def test_enable_2fa(
        self,
        authenticated_client: AsyncClient,
        test_user: User,
        db_session: AsyncSession
    ):
        """Test enabling 2FA."""
        response = await authenticated_client.post(
            "/api/v1/auth-enhanced/2fa/enable"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "secret" in data
        assert "qr_code" in data
        assert "backup_codes" in data
        
        # User should have 2FA secret stored
        await db_session.refresh(test_user)
        assert test_user.totp_secret is not None
    
    @pytest.mark.asyncio
    async def test_verify_2fa(
        self,
        authenticated_client: AsyncClient,
        test_user: User,
        db_session: AsyncSession
    ):
        """Test verifying 2FA code."""
        # First enable 2FA
        enable_response = await authenticated_client.post(
            "/api/v1/auth-enhanced/2fa/enable"
        )
        secret = enable_response.json()["secret"]
        
        # Generate valid OTP
        totp = pyotp.TOTP(secret)
        code = totp.now()
        
        # Verify the code
        response = await authenticated_client.post(
            "/api/v1/auth-enhanced/2fa/verify",
            json={"code": code}
        )
        
        assert response.status_code == 200
        assert response.json()["verified"] == True
        
        # User should have 2FA enabled
        await db_session.refresh(test_user)
        assert test_user.two_factor_enabled == True
    
    @pytest.mark.asyncio
    async def test_login_with_2fa(
        self,
        client: AsyncClient,
        test_user: User,
        db_session: AsyncSession
    ):
        """Test login flow with 2FA enabled."""
        # Enable 2FA for user
        secret = pyotp.random_base32()
        test_user.totp_secret = secret
        test_user.two_factor_enabled = True
        await db_session.commit()
        
        # Initial login
        login_response = await client.post(
            "/api/v1/auth/login",
            data={"username": test_user.email, "password": "testpassword123"},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        assert login_response.status_code == 200
        data = login_response.json()
        assert data.get("requires_2fa") == True
        assert "temp_token" in data
        
        # Complete 2FA
        totp = pyotp.TOTP(secret)
        code = totp.now()
        
        twofa_response = await client.post(
            "/api/v1/auth-enhanced/2fa/login",
            json={
                "temp_token": data["temp_token"],
                "code": code
            }
        )
        
        assert twofa_response.status_code == 200
        twofa_data = twofa_response.json()
        assert "access_token" in twofa_data
        assert "refresh_token" in twofa_data


class TestOAuthIntegration:
    """Test OAuth/SSO integration."""
    
    @pytest.mark.asyncio
    async def test_google_oauth_url(self, client: AsyncClient):
        """Test Google OAuth URL generation."""
        response = await client.get("/api/v1/auth/google/login")
        
        assert response.status_code == 200
        data = response.json()
        assert "authorization_url" in data
        assert "state" in data
        assert "https://accounts.google.com/o/oauth2/v2/auth" in data["authorization_url"]
    
    @pytest.mark.asyncio
    async def test_google_oauth_callback(
        self,
        client: AsyncClient,
        db_session: AsyncSession
    ):
        """Test Google OAuth callback handling."""
        with patch('api.auth.oauth') as mock_oauth:
            # Mock Google user data
            mock_token = {"access_token": "mock_token"}
            mock_user_data = {
                "email": "google@example.com",
                "name": "Google User",
                "picture": "https://example.com/picture.jpg"
            }
            
            mock_google = Mock()
            mock_google.authorize_access_token.return_value = mock_token
            mock_google.get.return_value.json.return_value = mock_user_data
            mock_oauth.google = mock_google
            
            response = await client.get(
                "/api/v1/auth/google/callback",
                params={"code": "mock_code", "state": "mock_state"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "access_token" in data
            assert "refresh_token" in data
            
            # User should be created
            user = await db_session.execute(
                select(User).where(User.email == "google@example.com")
            )
            user_obj = user.scalar_one_or_none()
            assert user_obj is not None
            assert user_obj.oauth_provider == "google"


class TestRateLimiting:
    """Test rate limiting functionality."""
    
    @pytest.mark.asyncio
    async def test_login_rate_limiting(self, client: AsyncClient):
        """Test rate limiting on login endpoint."""
        # Make multiple rapid requests
        for i in range(5):
            await client.post(
                "/api/v1/auth/login",
                data={"username": "test@example.com", "password": "wrong"},
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
        
        # Next request should be rate limited
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "test@example.com", "password": "wrong"},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        assert response.status_code == 429
        assert "rate limit" in response.json()["detail"].lower()


class TestPermissions:
    """Test permission and role-based access control."""
    
    @pytest.mark.asyncio
    async def test_workspace_permissions(
        self,
        authenticated_client: AsyncClient,
        test_workspace,
        db_session: AsyncSession
    ):
        """Test workspace-level permissions."""
        # Create another user
        other_user = User(
            email="other@example.com",
            username="otheruser",
            hashed_password=get_password_hash("password123")
        )
        db_session.add(other_user)
        await db_session.commit()
        
        # Try to access workspace not owned by user
        response = await authenticated_client.get(
            f"/api/v1/workspaces/{test_workspace.id}"
        )
        
        assert response.status_code == 200  # Owner can access
        
        # Create client for other user
        other_token = create_access_token(
            data={"sub": other_user.email, "user_id": str(other_user.id)}
        )
        other_client = AsyncClient(app=app, base_url="http://test")
        other_client.headers.update({"Authorization": f"Bearer {other_token}"})
        
        # Other user shouldn't access
        response = await other_client.get(
            f"/api/v1/workspaces/{test_workspace.id}"
        )
        
        assert response.status_code == 403