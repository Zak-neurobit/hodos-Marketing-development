"""
Enhanced Authentication API Endpoints
Handles 2FA, SSO, team management, and API keys
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query, Body
from fastapi.security import OAuth2PasswordBearer, HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import and_
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from loguru import logger

from core.database import get_db
from core.security import verify_token
from models import User, TeamMember, TeamInvitation, APIKey, Session
from models.auth_enhanced import AuthProvider, UserRole
from services.auth_service import AuthService
from api.auth import get_current_user

router = APIRouter()
auth_service = AuthService()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")
bearer_scheme = HTTPBearer()


# Request/Response Models

class Enable2FARequest(BaseModel):
    """Request to enable 2FA"""
    password: str = Field(..., description="Current password for verification")


class Enable2FAResponse(BaseModel):
    """Response with 2FA setup info"""
    secret: str
    qr_code: str
    backup_codes: List[str]
    manual_entry_key: str


class Verify2FASetupRequest(BaseModel):
    """Request to verify 2FA setup"""
    token: str = Field(..., min_length=6, max_length=6, description="6-digit TOTP token")


class Verify2FARequest(BaseModel):
    """Request to verify 2FA during login"""
    token: str = Field(..., description="6-digit TOTP token or backup code")


class SSOInitRequest(BaseModel):
    """Request to initiate SSO"""
    provider: AuthProvider
    redirect_uri: str = Field(..., description="Where to redirect after SSO")


class SSOCompleteRequest(BaseModel):
    """Request to complete SSO"""
    provider: AuthProvider
    code: str
    state: str
    redirect_uri: str


class TeamInviteRequest(BaseModel):
    """Request to invite team member"""
    email: EmailStr
    role: UserRole = UserRole.USER
    message: Optional[str] = None


class AcceptInviteRequest(BaseModel):
    """Request to accept team invitation"""
    token: str


class UpdateRoleRequest(BaseModel):
    """Request to update team member role"""
    role: UserRole


class CreateAPIKeyRequest(BaseModel):
    """Request to create API key"""
    name: str = Field(..., min_length=1, max_length=100)
    scopes: List[str] = Field(default_factory=list)
    expires_in_days: Optional[int] = Field(None, ge=1, le=365)


class APIKeyResponse(BaseModel):
    """API key creation response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    name: str
    key: str  # Only returned on creation
    key_prefix: str
    scopes: List[str]
    expires_at: Optional[datetime]
    created_at: datetime


class TeamMemberResponse(BaseModel):
    """Team member response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    user_id: str
    email: str
    full_name: str
    role: UserRole
    department: Optional[str]
    title: Optional[str]
    joined_at: datetime
    last_active_at: Optional[datetime]


class SessionResponse(BaseModel):
    """Session response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    device_name: str
    device_type: str
    ip_address: Optional[str]
    location: Optional[str]
    last_active_at: datetime
    created_at: datetime


class PasswordResetRequest(BaseModel):
    """Request password reset"""
    email: EmailStr


class CompletePasswordResetRequest(BaseModel):
    """Complete password reset"""
    token: str
    new_password: str = Field(..., min_length=8)


# Helper Functions

async def get_current_workspace_member(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> TeamMember:
    """Get current user's team member in workspace"""
    
    # Check if owner
    from models import Workspace
    from sqlalchemy import select, and_
    
    result = await db.execute(
        select(Workspace).where(
            and_(
                Workspace.id == workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
    )
    if result.scalar_one_or_none():
        # Create virtual team member for owner
        return TeamMember(
            workspace_id=workspace_id,
            user_id=current_user.id,
            role=UserRole.SUPER_ADMIN
        )
    
    # Get team member
    result = await db.execute(
        select(TeamMember).where(
            and_(
                TeamMember.workspace_id == workspace_id,
                TeamMember.user_id == current_user.id,
                TeamMember.is_active == True
            )
        )
    )
    member = result.scalar_one_or_none()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a member of this workspace"
        )
    
    return member


async def verify_api_key_auth(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db)
) -> APIKey:
    """Verify API key authentication"""
    
    token = credentials.credentials
    
    # Check if it's an API key (starts with hodos_)
    if not token.startswith("hodos_"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key format"
        )
    
    api_key = await auth_service.verify_api_key(token, None, db)
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired API key"
        )
    
    return api_key


# Two-Factor Authentication Endpoints

@router.post("/2fa/enable", response_model=Enable2FAResponse)
async def enable_2fa(
    request: Enable2FARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Enable 2FA for current user"""
    
    # Verify password
    from core.security import verify_password
    if not verify_password(request.password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password"
        )
    
    try:
        result = await auth_service.enable_2fa(str(current_user.id), db)
        return Enable2FAResponse(**result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/2fa/verify-setup")
async def verify_2fa_setup(
    request: Verify2FASetupRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Verify 2FA setup with initial token"""
    
    success = await auth_service.verify_2fa_setup(
        str(current_user.id),
        request.token,
        db
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token"
        )
    
    return {"message": "2FA enabled successfully"}


@router.post("/2fa/disable")
async def disable_2fa(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Disable 2FA for current user"""
    
    # Verify token first
    valid = await auth_service.verify_2fa_token(
        str(current_user.id),
        request.token,
        db
    )
    
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token"
        )
    
    # Disable 2FA
    from sqlalchemy import select
    from models.auth_enhanced import TwoFactorAuth
    
    result = await db.execute(
        select(TwoFactorAuth).where(TwoFactorAuth.user_id == current_user.id)
    )
    two_fa = result.scalar_one_or_none()
    
    if two_fa:
        two_fa.is_enabled = False
        await db.commit()
    
    return {"message": "2FA disabled successfully"}


@router.get("/2fa/backup-codes")
async def get_backup_codes(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current backup codes"""
    
    from sqlalchemy import select
    from models.auth_enhanced import TwoFactorAuth
    
    result = await db.execute(
        select(TwoFactorAuth).where(
            and_(
                TwoFactorAuth.user_id == current_user.id,
                TwoFactorAuth.is_enabled == True
            )
        )
    )
    two_fa = result.scalar_one_or_none()
    
    if not two_fa:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA not enabled"
        )
    
    return {"backup_codes": two_fa.backup_codes}


# Single Sign-On Endpoints

@router.post("/sso/init")
async def initiate_sso(request: SSOInitRequest):
    """Initiate SSO login flow"""
    
    try:
        auth_url = await auth_service.initiate_sso(
            request.provider,
            request.redirect_uri
        )
        return {"auth_url": auth_url}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/sso/complete")
async def complete_sso(
    request: SSOCompleteRequest,
    db: AsyncSession = Depends(get_db)
):
    """Complete SSO login flow"""
    
    try:
        user, session_token = await auth_service.complete_sso(
            request.provider,
            request.code,
            request.state,
            request.redirect_uri,
            db
        )
        
        return {
            "access_token": session_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name
            }
        }
    except Exception as e:
        logger.error(f"SSO error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SSO authentication failed"
        )


@router.get("/sso/connections")
async def get_sso_connections(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's SSO connections"""
    
    from sqlalchemy import select
    from models.auth_enhanced import SSOConnection
    
    result = await db.execute(
        select(SSOConnection).where(
            and_(
                SSOConnection.user_id == current_user.id,
                SSOConnection.is_active == True
            )
        )
    )
    connections = result.scalars().all()
    
    return {
        "connections": [
            {
                "provider": conn.provider,
                "connected_at": conn.created_at,
                "last_login": conn.last_login_at
            }
            for conn in connections
        ]
    }


# Team Management Endpoints

@router.post("/workspaces/{workspace_id}/invitations", response_model=Dict[str, Any])
async def invite_team_member(
    workspace_id: str,
    request: TeamInviteRequest,
    current_member: TeamMember = Depends(get_current_workspace_member),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Invite a team member to workspace"""
    
    # Check permission
    if current_member.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to invite team members"
        )
    
    try:
        invitation = await auth_service.invite_team_member(
            workspace_id,
            request.email,
            request.role,
            current_user,
            request.message,
            db
        )
        
        return {
            "id": str(invitation.id),
            "email": invitation.email,
            "role": invitation.role,
            "expires_at": invitation.expires_at,
            "status": invitation.status
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/invitations/accept")
async def accept_invitation(
    request: AcceptInviteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Accept team invitation"""
    
    try:
        team_member = await auth_service.accept_team_invitation(
            request.token,
            current_user,
            db
        )
        
        return {
            "workspace_id": str(team_member.workspace_id),
            "role": team_member.role,
            "message": "Successfully joined workspace"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/workspaces/{workspace_id}/members", response_model=List[TeamMemberResponse])
async def get_team_members(
    workspace_id: str,
    current_member: TeamMember = Depends(get_current_workspace_member),
    db: AsyncSession = Depends(get_db)
):
    """Get workspace team members"""
    
    from sqlalchemy import select
    from sqlalchemy.orm import joinedload
    
    result = await db.execute(
        select(TeamMember)
        .where(
            and_(
                TeamMember.workspace_id == workspace_id,
                TeamMember.is_active == True
            )
        )
        .options(joinedload(TeamMember.user))
    )
    members = result.unique().scalars().all()
    
    return [
        TeamMemberResponse(
            id=str(member.id),
            user_id=str(member.user_id),
            email=member.user.email,
            full_name=member.user.full_name,
            role=member.role,
            department=member.department,
            title=member.title,
            joined_at=member.joined_at,
            last_active_at=member.last_active_at
        )
        for member in members
    ]


@router.put("/workspaces/{workspace_id}/members/{user_id}/role")
async def update_member_role(
    workspace_id: str,
    user_id: str,
    request: UpdateRoleRequest,
    current_member: TeamMember = Depends(get_current_workspace_member),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update team member role"""
    
    # Check permission
    if current_member.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to update roles"
        )
    
    # Can't change super admin role
    if request.role == UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign super admin role"
        )
    
    try:
        updated_member = await auth_service.update_team_member_role(
            workspace_id,
            user_id,
            request.role,
            current_user,
            db
        )
        
        return {
            "user_id": str(updated_member.user_id),
            "role": updated_member.role,
            "message": "Role updated successfully"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/workspaces/{workspace_id}/members/{user_id}")
async def remove_team_member(
    workspace_id: str,
    user_id: str,
    current_member: TeamMember = Depends(get_current_workspace_member),
    db: AsyncSession = Depends(get_db)
):
    """Remove team member from workspace"""
    
    # Check permission
    if current_member.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to remove team members"
        )
    
    # Can't remove workspace owner
    from models import Workspace
    from sqlalchemy import select
    
    result = await db.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    workspace = result.scalar_one_or_none()
    
    if workspace and str(workspace.owner_id) == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove workspace owner"
        )
    
    # Remove member
    result = await db.execute(
        select(TeamMember).where(
            and_(
                TeamMember.workspace_id == workspace_id,
                TeamMember.user_id == user_id
            )
        )
    )
    member = result.scalar_one_or_none()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found"
        )
    
    member.is_active = False
    await db.commit()
    
    return {"message": "Team member removed successfully"}


# API Key Management Endpoints

@router.post("/workspaces/{workspace_id}/api-keys", response_model=APIKeyResponse)
async def create_api_key(
    workspace_id: str,
    request: CreateAPIKeyRequest,
    current_member: TeamMember = Depends(get_current_workspace_member),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new API key"""
    
    # Check permission
    if current_member.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to create API keys"
        )
    
    key, api_key = await auth_service.create_api_key(
        workspace_id,
        request.name,
        request.scopes,
        request.expires_in_days,
        current_user,
        db
    )
    
    return APIKeyResponse(
        id=str(api_key.id),
        name=api_key.name,
        key=key,  # Full key only shown once
        key_prefix=api_key.key_prefix,
        scopes=api_key.scopes,
        expires_at=api_key.expires_at,
        created_at=api_key.created_at
    )


@router.get("/workspaces/{workspace_id}/api-keys")
async def list_api_keys(
    workspace_id: str,
    current_member: TeamMember = Depends(get_current_workspace_member),
    db: AsyncSession = Depends(get_db)
):
    """List workspace API keys"""
    
    from sqlalchemy import select
    
    result = await db.execute(
        select(APIKey).where(
            and_(
                APIKey.workspace_id == workspace_id,
                APIKey.is_active == True
            )
        )
    )
    keys = result.scalars().all()
    
    return {
        "api_keys": [
            {
                "id": str(key.id),
                "name": key.name,
                "key_prefix": key.key_prefix,
                "scopes": key.scopes,
                "last_used_at": key.last_used_at,
                "expires_at": key.expires_at,
                "created_at": key.created_at
            }
            for key in keys
        ]
    }


@router.delete("/workspaces/{workspace_id}/api-keys/{key_id}")
async def revoke_api_key(
    workspace_id: str,
    key_id: str,
    current_member: TeamMember = Depends(get_current_workspace_member),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke API key"""
    
    # Check permission
    if current_member.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to revoke API keys"
        )
    
    try:
        await auth_service.revoke_api_key(key_id, current_user, db)
        return {"message": "API key revoked successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


# Session Management Endpoints

@router.get("/sessions", response_model=List[SessionResponse])
async def get_user_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all active sessions for current user"""
    
    sessions = await auth_service.get_user_sessions(str(current_user.id), db)
    
    return [
        SessionResponse(
            id=str(session.id),
            device_name=session.device_name,
            device_type=session.device_type,
            ip_address=session.ip_address,
            location=session.location,
            last_active_at=session.last_active_at,
            created_at=session.created_at
        )
        for session in sessions
    ]


@router.delete("/sessions/{session_id}")
async def revoke_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke a specific session"""
    
    try:
        await auth_service.revoke_session(
            session_id,
            "User requested revocation",
            db
        )
        return {"message": "Session revoked successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.post("/sessions/revoke-all")
async def revoke_all_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke all other sessions except current"""
    
    from sqlalchemy import select, and_, update
    
    # Get current session token from request
    # This is a simplified version - in production, extract from JWT
    
    await db.execute(
        update(Session)
        .where(
            and_(
                Session.user_id == current_user.id,
                Session.is_active == True
            )
        )
        .values(
            is_active=False,
            revoked_at=datetime.utcnow(),
            revoke_reason="User revoked all sessions"
        )
    )
    
    await db.commit()
    
    return {"message": "All sessions revoked successfully"}


# Password Reset Endpoints

@router.post("/password/reset")
async def request_password_reset(
    request: PasswordResetRequest,
    db: AsyncSession = Depends(get_db)
):
    """Request password reset email"""
    
    message = await auth_service.initiate_password_reset(request.email, db)
    return {"message": message}


@router.post("/password/reset/complete")
async def complete_password_reset(
    request: CompletePasswordResetRequest,
    db: AsyncSession = Depends(get_db)
):
    """Complete password reset with token"""
    
    success = await auth_service.complete_password_reset(
        request.token,
        request.new_password,
        db
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    return {"message": "Password reset successfully"}


# API Key Authentication Endpoint

@router.get("/api-key/verify")
async def verify_api_key_endpoint(
    api_key: APIKey = Depends(verify_api_key_auth)
):
    """Verify API key is valid"""
    
    return {
        "valid": True,
        "workspace_id": str(api_key.workspace_id),
        "scopes": api_key.scopes,
        "expires_at": api_key.expires_at
    }


# Permission Check Endpoint

@router.post("/permissions/check")
async def check_permission(
    workspace_id: str = Body(...),
    resource: str = Body(...),
    action: str = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Check if user has specific permission"""
    
    has_permission = await auth_service.check_permission(
        str(current_user.id),
        workspace_id,
        resource,
        action,
        db
    )
    
    return {
        "has_permission": has_permission,
        "user_id": str(current_user.id),
        "workspace_id": workspace_id,
        "resource": resource,
        "action": action
    }