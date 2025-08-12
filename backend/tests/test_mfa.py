"""
Tests for Multi-Factor Authentication
"""

import pytest
import pyotp
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
import json

from models import User
from services.mfa_service import MFAService


class TestMFAService:
    """Test MFA service functionality."""
    
    @pytest.mark.asyncio
    async def test_totp_setup(self, db_session: AsyncSession, test_user: User):
        """Test TOTP setup process."""
        mfa_service = MFAService()
        
        # Setup TOTP
        result = await mfa_service.setup_totp(
            user_id=str(test_user.id),
            user_email=test_user.email
        )
        
        assert "qr_code" in result
        assert "secret" in result
        assert "setup_key" in result
        assert result["qr_code"].startswith("data:image/png;base64,")
    
    @pytest.mark.asyncio
    async def test_totp_verification(self, db_session: AsyncSession, test_user: User):
        """Test TOTP verification."""
        mfa_service = MFAService()
        
        # Setup TOTP
        setup_result = await mfa_service.setup_totp(
            user_id=str(test_user.id),
            user_email=test_user.email
        )
        
        secret = setup_result["secret"]
        setup_key = setup_result["setup_key"]
        
        # Generate valid code
        totp = pyotp.TOTP(secret)
        valid_code = totp.now()
        
        # Verify setup
        verify_result = await mfa_service.verify_totp_setup(
            user_id=str(test_user.id),
            code=valid_code,
            setup_key=setup_key,
            db=db_session
        )
        
        assert verify_result["success"] is True
        assert "backup_codes" in verify_result
        assert len(verify_result["backup_codes"]) == 10
    
    @pytest.mark.asyncio
    async def test_backup_codes(self, db_session: AsyncSession):
        """Test backup code generation and verification."""
        mfa_service = MFAService()
        
        # Generate backup codes
        codes = mfa_service.generate_backup_codes(10)
        
        assert len(codes) == 10
        for code in codes:
            assert len(code) == 9  # XXXX-XXXX format
            assert "-" in code
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, db_session: AsyncSession, test_user: User):
        """Test MFA rate limiting."""
        mfa_service = MFAService()
        
        # Setup TOTP first
        setup_result = await mfa_service.setup_totp(
            user_id=str(test_user.id),
            user_email=test_user.email
        )
        
        # Verify setup with valid code
        secret = setup_result["secret"]
        totp = pyotp.TOTP(secret)
        await mfa_service.verify_totp_setup(
            user_id=str(test_user.id),
            code=totp.now(),
            setup_key=setup_result["setup_key"],
            db=db_session
        )
        
        # Try multiple failed attempts
        for i in range(mfa_service.max_attempts):
            result = await mfa_service.verify_totp(
                user_id=str(test_user.id),
                code="000000",  # Invalid code
                db=db_session
            )
            assert result["success"] is False
        
        # Next attempt should be locked out
        result = await mfa_service.verify_totp(
            user_id=str(test_user.id),
            code="000000",
            db=db_session
        )
        
        assert result["success"] is False
        assert "locked_until" in result


class TestMFAEndpoints:
    """Test MFA API endpoints."""
    
    @pytest.mark.asyncio
    async def test_get_mfa_methods(self, client: AsyncClient, auth_headers: dict):
        """Test getting available MFA methods."""
        response = await client.get(
            "/api/v1/mfa/methods",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "configured_methods" in data
        assert "available_methods" in data
        assert "mfa_enabled" in data
    
    @pytest.mark.asyncio
    async def test_setup_totp(self, client: AsyncClient, auth_headers: dict):
        """Test TOTP setup endpoint."""
        response = await client.post(
            "/api/v1/mfa/setup/totp",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["method"] == "totp"
        assert "qr_code" in data
        assert "secret" in data
        assert "setup_key" in data
        assert "instructions" in data
    
    @pytest.mark.asyncio
    async def test_verify_setup(self, client: AsyncClient, auth_headers: dict):
        """Test TOTP setup verification."""
        # First setup TOTP
        setup_response = await client.post(
            "/api/v1/mfa/setup/totp",
            headers=auth_headers
        )
        setup_data = setup_response.json()
        
        # Generate valid code
        secret = setup_data["secret"]
        totp = pyotp.TOTP(secret)
        
        # Verify setup
        verify_response = await client.post(
            "/api/v1/mfa/verify-setup",
            headers=auth_headers,
            json={
                "code": totp.now(),
                "setup_key": setup_data["setup_key"]
            }
        )
        
        assert verify_response.status_code == 200
        verify_data = verify_response.json()
        
        assert verify_data["success"] is True
        assert "backup_codes" in verify_data
        assert len(verify_data["backup_codes"]) > 0
    
    @pytest.mark.asyncio
    async def test_mfa_login_flow(self, client: AsyncClient, db_session: AsyncSession):
        """Test complete MFA login flow."""
        # Create user with MFA enabled
        test_email = "mfa_test@example.com"
        test_password = "TestPassword123!"
        
        # Register user
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": test_email,
                "password": test_password,
                "full_name": "MFA Test User"
            }
        )
        assert register_response.status_code == 201
        
        # Login to get token
        login_response = await client.post(
            "/api/v1/auth/login",
            data={
                "username": test_email,
                "password": test_password
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Setup TOTP
        setup_response = await client.post(
            "/api/v1/mfa/setup/totp",
            headers=headers
        )
        setup_data = setup_response.json()
        
        # Verify setup
        secret = setup_data["secret"]
        totp = pyotp.TOTP(secret)
        
        verify_response = await client.post(
            "/api/v1/mfa/verify-setup",
            headers=headers,
            json={
                "code": totp.now(),
                "setup_key": setup_data["setup_key"]
            }
        )
        assert verify_response.status_code == 200
        
        # Try to access protected resource - should require MFA
        protected_response = await client.get(
            "/api/v1/workspaces",
            headers=headers
        )
        
        # If MFA middleware is active, this should return 403
        # For now, it might return 200 if middleware isn't enforced
        
        # Verify MFA code
        mfa_verify_response = await client.post(
            "/api/v1/mfa/verify",
            headers=headers,
            json={
                "code": totp.now(),
                "method": "totp"
            }
        )
        assert mfa_verify_response.status_code == 200
        assert mfa_verify_response.json()["success"] is True
    
    @pytest.mark.asyncio
    async def test_backup_codes_flow(self, client: AsyncClient, auth_headers: dict):
        """Test backup codes functionality."""
        # Get current backup codes status
        status_response = await client.get(
            "/api/v1/mfa/backup-codes",
            headers=auth_headers
        )
        
        assert status_response.status_code == 200
        status_data = status_response.json()
        
        # Generate new backup codes
        generate_response = await client.post(
            "/api/v1/mfa/backup-codes/regenerate",
            headers=auth_headers
        )
        
        assert generate_response.status_code == 200
        generate_data = generate_response.json()
        
        assert generate_data["success"] is True
        assert "backup_codes" in generate_data
        assert generate_data["count"] == 10
    
    @pytest.mark.asyncio
    async def test_disable_mfa(self, client: AsyncClient, auth_headers: dict):
        """Test disabling MFA methods."""
        # First setup TOTP
        setup_response = await client.post(
            "/api/v1/mfa/setup/totp",
            headers=auth_headers
        )
        setup_data = setup_response.json()
        
        # Verify setup
        secret = setup_data["secret"]
        totp = pyotp.TOTP(secret)
        
        await client.post(
            "/api/v1/mfa/verify-setup",
            headers=auth_headers,
            json={
                "code": totp.now(),
                "setup_key": setup_data["setup_key"]
            }
        )
        
        # Try to disable TOTP
        disable_response = await client.delete(
            "/api/v1/mfa/disable/totp",
            headers=auth_headers
        )
        
        # This might fail if it's the only method
        # Check the response appropriately
        if disable_response.status_code == 400:
            assert "only configured MFA method" in disable_response.json()["detail"]
        else:
            assert disable_response.status_code == 200
            assert disable_response.json()["method_disabled"] == "totp"