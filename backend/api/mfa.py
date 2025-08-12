"""
Multi-Factor Authentication API Endpoints
Comprehensive 2FA/MFA implementation with multiple authentication methods
"""

from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, EmailStr

from core.database import get_db
from core.security import get_current_active_user
from models import User
from services.mfa_service import MFAService

router = APIRouter()


# Request/Response Models

class MFASetupRequest(BaseModel):
    """Request to setup MFA method"""
    method: str = Field(..., regex="^(totp|sms|email|webauthn)$")
    phone_number: Optional[str] = None  # For SMS
    
class MFAVerifySetupRequest(BaseModel):
    """Verify MFA setup with code"""
    code: str = Field(..., min_length=6, max_length=6)
    setup_key: str
    
class MFALoginRequest(BaseModel):
    """MFA verification during login"""
    code: str = Field(..., min_length=6, max_length=8)
    method: str = Field(..., regex="^(totp|sms|email|backup_code|webauthn)$")
    
class MFASendCodeRequest(BaseModel):
    """Request to send verification code"""
    method: str = Field(..., regex="^(sms|email)$")
    
class MFAWebAuthnSetupRequest(BaseModel):
    """WebAuthn registration data"""
    credential_id: str
    public_key: str
    attestation_object: str
    client_data_json: str
    
class MFABackupCodesRequest(BaseModel):
    """Request new backup codes"""
    regenerate: bool = True


# MFA Setup Endpoints

@router.get("/methods")
async def get_available_methods(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get available MFA methods for user"""
    
    mfa_service = MFAService()
    
    user_methods = await mfa_service.get_user_mfa_methods(
        user_id=str(current_user.id),
        db=db
    )
    
    return {
        "user_id": str(current_user.id),
        "mfa_enabled": current_user.mfa_enabled,
        "configured_methods": user_methods["configured_methods"],
        "available_methods": user_methods["available_methods"],
        "recommended_method": "totp"  # Authenticator app is most secure
    }


@router.post("/setup/{method}")
async def setup_mfa_method(
    method: str,
    phone_number: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Setup a new MFA method"""
    
    mfa_service = MFAService()
    
    if method == "totp":
        result = await mfa_service.setup_totp(
            user_id=str(current_user.id),
            user_email=current_user.email,
            issuer="HODOS Marketing"
        )
        
        return {
            "method": "totp",
            "qr_code": result["qr_code"],
            "secret": result["secret"],
            "setup_key": result["setup_key"],
            "instructions": [
                "Install an authenticator app (Google Authenticator, Authy, etc.)",
                "Scan the QR code or enter the secret manually",
                "Enter the 6-digit code to verify setup"
            ]
        }
        
    elif method == "sms":
        if not phone_number:
            raise HTTPException(
                status_code=400,
                detail="Phone number required for SMS authentication"
            )
        
        # Store phone number
        current_user.phone_number = phone_number
        await db.commit()
        
        # Send verification code
        result = await mfa_service.send_sms_code(
            user_id=str(current_user.id),
            phone_number=phone_number
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=500,
                detail=result.get("error", "Failed to send SMS")
            )
        
        return {
            "method": "sms",
            "phone_number": mfa_service._mask_phone(phone_number),
            "message": "Verification code sent via SMS",
            "expires_in": result["expires_in"]
        }
        
    elif method == "webauthn":
        result = await mfa_service.setup_webauthn(
            user_id=str(current_user.id),
            user_email=current_user.email
        )
        
        return {
            "method": "webauthn",
            "options": result["options"],
            "instructions": [
                "Insert your security key",
                "Follow your browser's prompts",
                "Touch the key when it blinks"
            ]
        }
        
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid MFA method: {method}"
        )


@router.post("/verify-setup")
async def verify_mfa_setup(
    request: MFAVerifySetupRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Verify MFA setup with provided code"""
    
    mfa_service = MFAService()
    
    result = await mfa_service.verify_totp_setup(
        user_id=str(current_user.id),
        code=request.code,
        setup_key=request.setup_key,
        db=db
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result.get("error", "Invalid verification code")
        )
    
    return {
        "success": True,
        "message": result["message"],
        "backup_codes": result["backup_codes"],
        "warning": "Save these backup codes in a secure location. Each code can only be used once."
    }


@router.post("/verify-setup/webauthn")
async def verify_webauthn_setup(
    request: MFAWebAuthnSetupRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Verify WebAuthn registration"""
    
    mfa_service = MFAService()
    
    result = await mfa_service.verify_webauthn_registration(
        user_id=str(current_user.id),
        credential_id=request.credential_id,
        public_key=request.public_key,
        attestation_object=request.attestation_object,
        client_data_json=request.client_data_json,
        db=db
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result.get("error", "WebAuthn registration failed")
        )
    
    return {
        "success": True,
        "credential_id": result["credential_id"],
        "message": result["message"]
    }


# MFA Login Endpoints

@router.post("/verify")
async def verify_mfa_code(
    request: MFALoginRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Verify MFA code during login"""
    
    mfa_service = MFAService()
    
    if request.method == "totp":
        result = await mfa_service.verify_totp(
            user_id=str(current_user.id),
            code=request.code,
            db=db
        )
        
    elif request.method in ["sms", "email"]:
        result = await mfa_service.verify_code(
            user_id=str(current_user.id),
            code=request.code,
            method=request.method
        )
        
    elif request.method == "backup_code":
        result = await mfa_service.verify_backup_code(
            user_id=str(current_user.id),
            code=request.code,
            db=db
        )
        
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid verification method: {request.method}"
        )
    
    if not result["success"]:
        # Check if account is locked
        if "locked_until" in result:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": result["error"],
                    "locked_until": result["locked_until"].isoformat() if result["locked_until"] else None
                }
            )
        
        raise HTTPException(
            status_code=401,
            detail={
                "error": result.get("error", "Invalid code"),
                "remaining_attempts": result.get("remaining_attempts")
            }
        )
    
    # Additional info for backup codes
    response = {"success": True, "verified": True}
    
    if request.method == "backup_code" and "remaining_codes" in result:
        response["remaining_backup_codes"] = result["remaining_codes"]
        if result.get("warning"):
            response["warning"] = result["warning"]
    
    return response


@router.post("/send-code")
async def send_verification_code(
    request: MFASendCodeRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Send verification code via SMS or email"""
    
    mfa_service = MFAService()
    
    if request.method == "sms":
        if not current_user.phone_number:
            raise HTTPException(
                status_code=400,
                detail="No phone number configured"
            )
            
        result = await mfa_service.send_sms_code(
            user_id=str(current_user.id),
            phone_number=current_user.phone_number
        )
        
    elif request.method == "email":
        result = await mfa_service.send_email_code(
            user_id=str(current_user.id),
            email=current_user.email
        )
        
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid method: {request.method}"
        )
    
    if not result["success"]:
        raise HTTPException(
            status_code=500,
            detail=result.get("error", "Failed to send code")
        )
    
    return {
        "success": True,
        "method": request.method,
        "expires_in": result["expires_in"],
        "message": f"Verification code sent via {request.method.upper()}"
    }


# Backup Codes

@router.get("/backup-codes")
async def get_backup_codes_status(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get backup codes status"""
    
    mfa_service = MFAService()
    
    backup_codes = await mfa_service._get_backup_codes(
        user_id=str(current_user.id),
        db=db
    )
    
    if not backup_codes:
        return {
            "has_backup_codes": False,
            "remaining_codes": 0
        }
    
    remaining = sum(1 for c in backup_codes if not c['used'])
    
    return {
        "has_backup_codes": True,
        "remaining_codes": remaining,
        "should_regenerate": remaining < 3,
        "codes": None  # Don't return actual codes for security
    }


@router.post("/backup-codes/regenerate")
async def regenerate_backup_codes(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Regenerate backup codes"""
    
    mfa_service = MFAService()
    
    result = await mfa_service.regenerate_backup_codes(
        user_id=str(current_user.id),
        db=db
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=500,
            detail="Failed to regenerate backup codes"
        )
    
    return {
        "success": True,
        "backup_codes": result["backup_codes"],
        "count": result["count"],
        "warning": "Save these codes securely. Previous codes are now invalid."
    }


# MFA Management

@router.delete("/disable/{method}")
async def disable_mfa_method(
    method: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Disable a specific MFA method"""
    
    # Prevent disabling if it's the only method
    mfa_service = MFAService()
    
    user_methods = await mfa_service.get_user_mfa_methods(
        user_id=str(current_user.id),
        db=db
    )
    
    configured_count = len(user_methods["configured_methods"])
    
    if configured_count <= 1 and current_user.mfa_enabled:
        raise HTTPException(
            status_code=400,
            detail="Cannot disable the only configured MFA method. Add another method first."
        )
    
    result = await mfa_service.disable_mfa_method(
        user_id=str(current_user.id),
        method=method,
        db=db
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result.get("error", "Failed to disable method")
        )
    
    return {
        "success": True,
        "method_disabled": method,
        "mfa_enabled": result["mfa_enabled"],
        "message": f"MFA method '{method}' has been disabled"
    }


@router.post("/disable-all")
async def disable_all_mfa(
    confirmation: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Disable all MFA (requires confirmation)"""
    
    if confirmation != "DISABLE_ALL_MFA":
        raise HTTPException(
            status_code=400,
            detail="Invalid confirmation. Send 'DISABLE_ALL_MFA' to confirm."
        )
    
    mfa_service = MFAService()
    
    # Disable all methods
    methods = ["totp", "backup_codes", "webauthn"]
    for method in methods:
        await mfa_service.disable_mfa_method(
            user_id=str(current_user.id),
            method=method,
            db=db
        )
    
    # Disable MFA on user
    current_user.mfa_enabled = False
    await db.commit()
    
    return {
        "success": True,
        "mfa_enabled": False,
        "message": "All MFA methods have been disabled",
        "warning": "Your account is now less secure. Consider re-enabling MFA."
    }


# MFA Status

@router.get("/status")
async def get_mfa_status(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive MFA status"""
    
    mfa_service = MFAService()
    
    user_methods = await mfa_service.get_user_mfa_methods(
        user_id=str(current_user.id),
        db=db
    )
    
    # Security score calculation
    security_score = 0
    if current_user.mfa_enabled:
        security_score += 50
    
    for method in user_methods["configured_methods"]:
        if method["method"] == "totp":
            security_score += 30
        elif method["method"] == "webauthn":
            security_score += 20
        elif method["method"] == "backup_codes":
            security_score += 10
    
    security_score = min(security_score, 100)
    
    return {
        "user_id": str(current_user.id),
        "mfa_enabled": current_user.mfa_enabled,
        "security_score": security_score,
        "configured_methods": user_methods["configured_methods"],
        "recommendations": [
            "Enable authenticator app for strongest security" 
            if not any(m["method"] == "totp" for m in user_methods["configured_methods"]) else None,
            "Add a security key for passwordless authentication"
            if not any(m["method"] == "webauthn" for m in user_methods["configured_methods"]) else None,
            "Generate backup codes in case you lose access"
            if not any(m["method"] == "backup_codes" for m in user_methods["configured_methods"]) else None
        ],
        "last_verified": getattr(current_user, "last_mfa_verified", None)
    }


# WebAuthn specific endpoints

@router.get("/webauthn/credentials")
async def get_webauthn_credentials(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get registered WebAuthn credentials"""
    
    mfa_service = MFAService()
    
    count = await mfa_service._count_webauthn_credentials(
        user_id=str(current_user.id),
        db=db
    )
    
    return {
        "credentials_count": count,
        "can_add_more": count < 5  # Limit to 5 security keys
    }


@router.post("/webauthn/assertion/options")
async def get_webauthn_assertion_options(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get WebAuthn assertion options for login"""
    
    # In production, implement proper WebAuthn assertion
    return {
        "challenge": "mock_challenge",
        "timeout": 60000,
        "rpId": "hodos.ai",
        "userVerification": "preferred"
    }