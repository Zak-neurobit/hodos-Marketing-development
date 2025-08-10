"""
Enhanced Authentication Service
Handles 2FA, SSO, team management, and API keys
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import secrets
import string
import hashlib
import hmac
import pyotp
import qrcode
import io
import base64
from urllib.parse import urlencode
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from fastapi import HTTPException
import httpx
import jwt

from models import (
    User, Workspace, TeamMember, TeamInvitation,
    TwoFactorAuth, SSOConnection, APIKey, Session,
    AuditLog, Permission, RolePermission,
    AuthProvider, UserRole
)
from core.config import settings
from services.email_service import EmailService


class AuthService:
    """Enhanced authentication service"""
    
    def __init__(self, email_service: Optional[EmailService] = None):
        self.email_service = email_service or EmailService()
    
    # Two-Factor Authentication
    
    async def enable_2fa(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Enable 2FA for user"""
        
        # Check if already enabled
        result = await db.execute(
            select(TwoFactorAuth).where(TwoFactorAuth.user_id == user_id)
        )
        two_fa = result.scalar_one_or_none()
        
        if two_fa and two_fa.is_enabled:
            raise ValueError("2FA is already enabled")
        
        # Generate secret
        secret = pyotp.random_base32()
        
        # Generate backup codes
        backup_codes = [
            ''.join(secrets.choice(string.digits) for _ in range(8))
            for _ in range(10)
        ]
        
        # Create or update 2FA record
        if not two_fa:
            two_fa = TwoFactorAuth(
                user_id=user_id,
                secret=secret,  # In production, encrypt this
                backup_codes=backup_codes  # In production, hash these
            )
            db.add(two_fa)
        else:
            two_fa.secret = secret
            two_fa.backup_codes = backup_codes
        
        # Get user for QR code
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        # Generate QR code
        totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=user.email,
            issuer_name='HODOS Marketing'
        )
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        qr_code_base64 = base64.b64encode(buf.getvalue()).decode()
        
        await db.commit()
        
        return {
            "secret": secret,
            "qr_code": f"data:image/png;base64,{qr_code_base64}",
            "backup_codes": backup_codes,
            "manual_entry_key": secret
        }
    
    async def verify_2fa_setup(
        self,
        user_id: str,
        token: str,
        db: AsyncSession
    ) -> bool:
        """Verify 2FA setup with token"""
        
        result = await db.execute(
            select(TwoFactorAuth).where(TwoFactorAuth.user_id == user_id)
        )
        two_fa = result.scalar_one_or_none()
        
        if not two_fa:
            raise ValueError("2FA not found")
        
        # Verify token
        totp = pyotp.TOTP(two_fa.secret)
        if not totp.verify(token, valid_window=1):
            return False
        
        # Enable 2FA
        two_fa.is_enabled = True
        two_fa.verified_at = datetime.utcnow()
        
        await db.commit()
        
        # Log audit event
        await self._log_audit(
            user_id=user_id,
            action="2fa_enabled",
            status="success",
            db=db
        )
        
        return True
    
    async def verify_2fa_token(
        self,
        user_id: str,
        token: str,
        db: AsyncSession
    ) -> bool:
        """Verify 2FA token during login"""
        
        result = await db.execute(
            select(TwoFactorAuth).where(
                and_(
                    TwoFactorAuth.user_id == user_id,
                    TwoFactorAuth.is_enabled == True
                )
            )
        )
        two_fa = result.scalar_one_or_none()
        
        if not two_fa:
            return True  # 2FA not enabled
        
        # Check if token is a backup code
        if token in two_fa.backup_codes:
            # Remove used backup code
            two_fa.backup_codes = [c for c in two_fa.backup_codes if c != token]
            two_fa.last_used_at = datetime.utcnow()
            await db.commit()
            return True
        
        # Verify TOTP token
        totp = pyotp.TOTP(two_fa.secret)
        if totp.verify(token, valid_window=1):
            two_fa.last_used_at = datetime.utcnow()
            await db.commit()
            return True
        
        return False
    
    # Single Sign-On (SSO)
    
    async def initiate_sso(
        self,
        provider: AuthProvider,
        redirect_uri: str
    ) -> str:
        """Initiate SSO login flow"""
        
        state = secrets.token_urlsafe(32)
        
        if provider == AuthProvider.GOOGLE:
            params = {
                'client_id': settings.GOOGLE_CLIENT_ID,
                'redirect_uri': redirect_uri,
                'response_type': 'code',
                'scope': 'openid email profile',
                'state': state,
                'access_type': 'offline'
            }
            auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
        
        elif provider == AuthProvider.MICROSOFT:
            params = {
                'client_id': settings.MICROSOFT_CLIENT_ID,
                'redirect_uri': redirect_uri,
                'response_type': 'code',
                'scope': 'openid email profile offline_access',
                'state': state
            }
            auth_url = f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize?{urlencode(params)}"
        
        else:
            raise ValueError(f"Unsupported provider: {provider}")
        
        # Store state in cache for verification
        # In production, use Redis or similar
        
        return auth_url
    
    async def complete_sso(
        self,
        provider: AuthProvider,
        code: str,
        state: str,
        redirect_uri: str,
        db: AsyncSession
    ) -> Tuple[User, str]:
        """Complete SSO login flow"""
        
        # Verify state
        # In production, check against stored state
        
        # Exchange code for tokens
        tokens = await self._exchange_sso_code(provider, code, redirect_uri)
        
        # Get user info from provider
        user_info = await self._get_sso_user_info(provider, tokens['access_token'])
        
        # Find or create user
        result = await db.execute(
            select(User).where(User.email == user_info['email'])
        )
        user = result.scalar_one_or_none()
        
        if not user:
            # Create new user
            user = User(
                email=user_info['email'],
                full_name=user_info.get('name', ''),
                is_active=True,
                is_verified=True  # SSO users are pre-verified
            )
            db.add(user)
            await db.flush()
        
        # Update or create SSO connection
        result = await db.execute(
            select(SSOConnection).where(
                and_(
                    SSOConnection.user_id == user.id,
                    SSOConnection.provider == provider
                )
            )
        )
        sso_connection = result.scalar_one_or_none()
        
        if not sso_connection:
            sso_connection = SSOConnection(
                user_id=user.id,
                provider=provider,
                provider_user_id=user_info['id']
            )
            db.add(sso_connection)
        
        # Update tokens
        sso_connection.access_token = tokens['access_token']  # Encrypt in production
        sso_connection.refresh_token = tokens.get('refresh_token')
        sso_connection.token_expires_at = datetime.utcnow() + timedelta(seconds=tokens.get('expires_in', 3600))
        sso_connection.profile_data = user_info
        sso_connection.last_login_at = datetime.utcnow()
        
        await db.commit()
        
        # Create session
        session_token = await self._create_session(user, db)
        
        return user, session_token
    
    # Team Management
    
    async def invite_team_member(
        self,
        workspace_id: str,
        email: str,
        role: UserRole,
        invited_by: User,
        message: Optional[str] = None,
        db: AsyncSession = None
    ) -> TeamInvitation:
        """Invite a team member to workspace"""
        
        # Check if user already exists
        result = await db.execute(
            select(User).where(User.email == email)
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            # Check if already a member
            result = await db.execute(
                select(TeamMember).where(
                    and_(
                        TeamMember.workspace_id == workspace_id,
                        TeamMember.user_id == existing_user.id
                    )
                )
            )
            if result.scalar_one_or_none():
                raise ValueError("User is already a team member")
        
        # Check for existing pending invitation
        result = await db.execute(
            select(TeamInvitation).where(
                and_(
                    TeamInvitation.workspace_id == workspace_id,
                    TeamInvitation.email == email,
                    TeamInvitation.status == "pending"
                )
            )
        )
        if result.scalar_one_or_none():
            raise ValueError("Invitation already sent")
        
        # Create invitation
        token = self._generate_invitation_token()
        expires_at = datetime.utcnow() + timedelta(days=7)
        
        invitation = TeamInvitation(
            workspace_id=workspace_id,
            email=email,
            role=role,
            invited_by_id=invited_by.id,
            message=message,
            token=token,
            expires_at=expires_at
        )
        
        db.add(invitation)
        await db.commit()
        await db.refresh(invitation)
        
        # Send invitation email
        if self.email_service:
            await self._send_team_invitation_email(invitation, invited_by)
        
        return invitation
    
    async def accept_team_invitation(
        self,
        token: str,
        user: User,
        db: AsyncSession
    ) -> TeamMember:
        """Accept team invitation"""
        
        # Find invitation
        result = await db.execute(
            select(TeamInvitation).where(
                and_(
                    TeamInvitation.token == token,
                    TeamInvitation.status == "pending"
                )
            )
        )
        invitation = result.scalar_one_or_none()
        
        if not invitation:
            raise ValueError("Invalid or expired invitation")
        
        # Check expiration
        if datetime.utcnow() > invitation.expires_at:
            invitation.status = "expired"
            await db.commit()
            raise ValueError("Invitation has expired")
        
        # Verify email match (optional)
        if invitation.email != user.email:
            logger.warning(f"Email mismatch: {invitation.email} vs {user.email}")
        
        # Create team member
        team_member = TeamMember(
            workspace_id=invitation.workspace_id,
            user_id=user.id,
            invited_by_id=invitation.invited_by_id,
            role=invitation.role
        )
        
        # Update invitation
        invitation.status = "accepted"
        invitation.accepted_at = datetime.utcnow()
        invitation.accepted_by_id = user.id
        
        db.add(team_member)
        await db.commit()
        await db.refresh(team_member)
        
        return team_member
    
    async def update_team_member_role(
        self,
        workspace_id: str,
        user_id: str,
        new_role: UserRole,
        updated_by: User,
        db: AsyncSession
    ) -> TeamMember:
        """Update team member role"""
        
        result = await db.execute(
            select(TeamMember).where(
                and_(
                    TeamMember.workspace_id == workspace_id,
                    TeamMember.user_id == user_id
                )
            )
        )
        team_member = result.scalar_one_or_none()
        
        if not team_member:
            raise ValueError("Team member not found")
        
        old_role = team_member.role
        team_member.role = new_role
        
        await db.commit()
        await db.refresh(team_member)
        
        # Log audit event
        await self._log_audit(
            user_id=updated_by.id,
            action="team_member_role_updated",
            resource_type="team_member",
            resource_id=str(team_member.id),
            old_values={"role": old_role.value},
            new_values={"role": new_role.value},
            workspace_id=workspace_id,
            db=db
        )
        
        return team_member
    
    # API Key Management
    
    async def create_api_key(
        self,
        workspace_id: str,
        name: str,
        scopes: List[str],
        expires_in_days: Optional[int],
        created_by: User,
        db: AsyncSession
    ) -> Tuple[str, APIKey]:
        """Create new API key"""
        
        # Generate key
        key = f"hodos_{secrets.token_urlsafe(32)}"
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        key_prefix = key[:10]
        
        # Calculate expiration
        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
        
        # Create API key record
        api_key = APIKey(
            workspace_id=workspace_id,
            created_by_id=created_by.id,
            name=name,
            key_prefix=key_prefix,
            key_hash=key_hash,
            scopes=scopes,
            expires_at=expires_at
        )
        
        db.add(api_key)
        await db.commit()
        await db.refresh(api_key)
        
        # Log creation
        await self._log_audit(
            user_id=created_by.id,
            action="api_key_created",
            resource_type="api_key",
            resource_id=str(api_key.id),
            workspace_id=workspace_id,
            db=db
        )
        
        return key, api_key
    
    async def verify_api_key(
        self,
        key: str,
        required_scope: Optional[str],
        db: AsyncSession
    ) -> Optional[APIKey]:
        """Verify API key and check scope"""
        
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        
        result = await db.execute(
            select(APIKey).where(
                and_(
                    APIKey.key_hash == key_hash,
                    APIKey.is_active == True
                )
            )
        )
        api_key = result.scalar_one_or_none()
        
        if not api_key:
            return None
        
        # Check expiration
        if api_key.expires_at and datetime.utcnow() > api_key.expires_at:
            return None
        
        # Check scope
        if required_scope and required_scope not in api_key.scopes:
            return None
        
        # Update usage
        api_key.last_used_at = datetime.utcnow()
        api_key.usage_count += 1
        
        await db.commit()
        
        return api_key
    
    async def revoke_api_key(
        self,
        api_key_id: str,
        revoked_by: User,
        db: AsyncSession
    ) -> APIKey:
        """Revoke API key"""
        
        result = await db.execute(
            select(APIKey).where(APIKey.id == api_key_id)
        )
        api_key = result.scalar_one_or_none()
        
        if not api_key:
            raise ValueError("API key not found")
        
        api_key.is_active = False
        api_key.revoked_at = datetime.utcnow()
        api_key.revoked_by_id = revoked_by.id
        
        await db.commit()
        await db.refresh(api_key)
        
        # Log revocation
        await self._log_audit(
            user_id=revoked_by.id,
            action="api_key_revoked",
            resource_type="api_key",
            resource_id=str(api_key.id),
            workspace_id=api_key.workspace_id,
            db=db
        )
        
        return api_key
    
    # Session Management
    
    async def create_session(
        self,
        user: User,
        device_info: Dict[str, Any],
        db: AsyncSession
    ) -> str:
        """Create new user session"""
        
        # Generate tokens
        access_token = self._generate_access_token(user)
        refresh_token = secrets.token_urlsafe(32)
        
        # Hash tokens for storage
        access_hash = hashlib.sha256(access_token.encode()).hexdigest()
        refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        
        # Create session
        session = Session(
            user_id=user.id,
            token_hash=access_hash,
            refresh_token_hash=refresh_hash,
            device_name=device_info.get('device_name', 'Unknown'),
            device_type=device_info.get('device_type', 'web'),
            ip_address=device_info.get('ip_address'),
            user_agent=device_info.get('user_agent'),
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        
        db.add(session)
        await db.commit()
        
        return access_token
    
    async def get_user_sessions(
        self,
        user_id: str,
        db: AsyncSession
    ) -> List[Session]:
        """Get all active sessions for user"""
        
        result = await db.execute(
            select(Session).where(
                and_(
                    Session.user_id == user_id,
                    Session.is_active == True,
                    Session.expires_at > datetime.utcnow()
                )
            )
        )
        return result.scalars().all()
    
    async def revoke_session(
        self,
        session_id: str,
        reason: str,
        db: AsyncSession
    ) -> Session:
        """Revoke a session"""
        
        result = await db.execute(
            select(Session).where(Session.id == session_id)
        )
        session = result.scalar_one_or_none()
        
        if not session:
            raise ValueError("Session not found")
        
        session.is_active = False
        session.revoked_at = datetime.utcnow()
        session.revoke_reason = reason
        
        await db.commit()
        await db.refresh(session)
        
        return session
    
    # Password Reset
    
    async def initiate_password_reset(
        self,
        email: str,
        db: AsyncSession
    ) -> str:
        """Initiate password reset flow"""
        
        result = await db.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            # Don't reveal if user exists
            return "If the email exists, a reset link has been sent"
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        reset_expires = datetime.utcnow() + timedelta(hours=1)
        
        # Store token (in production, use cache or dedicated table)
        user.password_reset_token = reset_token  # Would need to add this field
        user.password_reset_expires = reset_expires
        
        await db.commit()
        
        # Send email
        if self.email_service:
            await self._send_password_reset_email(user, reset_token)
        
        return "Password reset email sent"
    
    async def complete_password_reset(
        self,
        token: str,
        new_password: str,
        db: AsyncSession
    ) -> bool:
        """Complete password reset"""
        
        result = await db.execute(
            select(User).where(
                and_(
                    User.password_reset_token == token,
                    User.password_reset_expires > datetime.utcnow()
                )
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return False
        
        # Update password
        from core.security import get_password_hash
        user.hashed_password = get_password_hash(new_password)
        user.password_reset_token = None
        user.password_reset_expires = None
        
        await db.commit()
        
        # Revoke all sessions
        await db.execute(
            select(Session).where(
                and_(
                    Session.user_id == user.id,
                    Session.is_active == True
                )
            ).update({"is_active": False, "revoke_reason": "password_reset"})
        )
        
        await db.commit()
        
        return True
    
    # Permissions
    
    async def check_permission(
        self,
        user_id: str,
        workspace_id: str,
        resource: str,
        action: str,
        db: AsyncSession
    ) -> bool:
        """Check if user has permission"""
        
        # Get user's role in workspace
        result = await db.execute(
            select(TeamMember).where(
                and_(
                    TeamMember.workspace_id == workspace_id,
                    TeamMember.user_id == user_id,
                    TeamMember.is_active == True
                )
            )
        )
        team_member = result.scalar_one_or_none()
        
        if not team_member:
            # Check if workspace owner
            result = await db.execute(
                select(Workspace).where(
                    and_(
                        Workspace.id == workspace_id,
                        Workspace.owner_id == user_id
                    )
                )
            )
            if result.scalar_one_or_none():
                return True  # Owners have all permissions
            return False
        
        # Check role permissions
        result = await db.execute(
            select(Permission).join(RolePermission).where(
                and_(
                    RolePermission.role == team_member.role,
                    Permission.resource == resource,
                    Permission.action == action
                )
            )
        )
        permission = result.scalar_one_or_none()
        
        if permission:
            return True
        
        # Check custom permissions
        custom_perms = team_member.custom_permissions or {}
        return custom_perms.get(f"{resource}:{action}", False)
    
    # Private helper methods
    
    async def _exchange_sso_code(
        self,
        provider: AuthProvider,
        code: str,
        redirect_uri: str
    ) -> Dict[str, Any]:
        """Exchange authorization code for tokens"""
        
        async with httpx.AsyncClient() as client:
            if provider == AuthProvider.GOOGLE:
                response = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        'code': code,
                        'client_id': settings.GOOGLE_CLIENT_ID,
                        'client_secret': settings.GOOGLE_CLIENT_SECRET,
                        'redirect_uri': redirect_uri,
                        'grant_type': 'authorization_code'
                    }
                )
            elif provider == AuthProvider.MICROSOFT:
                response = await client.post(
                    "https://login.microsoftonline.com/common/oauth2/v2.0/token",
                    data={
                        'code': code,
                        'client_id': settings.MICROSOFT_CLIENT_ID,
                        'client_secret': settings.MICROSOFT_CLIENT_SECRET,
                        'redirect_uri': redirect_uri,
                        'grant_type': 'authorization_code'
                    }
                )
            else:
                raise ValueError(f"Unsupported provider: {provider}")
        
        response.raise_for_status()
        return response.json()
    
    async def _get_sso_user_info(
        self,
        provider: AuthProvider,
        access_token: str
    ) -> Dict[str, Any]:
        """Get user info from SSO provider"""
        
        async with httpx.AsyncClient() as client:
            if provider == AuthProvider.GOOGLE:
                response = await client.get(
                    "https://www.googleapis.com/oauth2/v2/userinfo",
                    headers={'Authorization': f'Bearer {access_token}'}
                )
            elif provider == AuthProvider.MICROSOFT:
                response = await client.get(
                    "https://graph.microsoft.com/v1.0/me",
                    headers={'Authorization': f'Bearer {access_token}'}
                )
            else:
                raise ValueError(f"Unsupported provider: {provider}")
        
        response.raise_for_status()
        return response.json()
    
    def _generate_access_token(self, user: User) -> str:
        """Generate JWT access token"""
        
        payload = {
            'sub': str(user.id),
            'email': user.email,
            'exp': datetime.utcnow() + timedelta(hours=24),
            'iat': datetime.utcnow()
        }
        
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    
    def _generate_invitation_token(self) -> str:
        """Generate secure invitation token"""
        return secrets.token_urlsafe(32)
    
    async def _log_audit(
        self,
        user_id: str,
        action: str,
        status: str = "success",
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        old_values: Optional[Dict] = None,
        new_values: Optional[Dict] = None,
        workspace_id: Optional[str] = None,
        db: AsyncSession = None
    ):
        """Log audit event"""
        
        audit_log = AuditLog(
            user_id=user_id,
            workspace_id=workspace_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            old_values=old_values,
            new_values=new_values,
            status=status
        )
        
        db.add(audit_log)
        await db.commit()
    
    async def _send_team_invitation_email(
        self,
        invitation: TeamInvitation,
        invited_by: User
    ):
        """Send team invitation email"""
        
        subject = f"{invited_by.full_name} invited you to join HODOS Marketing"
        
        body = f"""
        Hi there,
        
        {invited_by.full_name} has invited you to join their team on HODOS Marketing.
        
        {invitation.message or ''}
        
        Click here to accept your invitation:
        https://app.hodos.ai/accept-invitation?token={invitation.token}
        
        This invitation will expire in 7 days.
        
        Best regards,
        The HODOS Team
        """
        
        logger.info(f"Would send invitation email to {invitation.email}")
    
    async def _send_password_reset_email(
        self,
        user: User,
        reset_token: str
    ):
        """Send password reset email"""
        
        subject = "Reset your HODOS password"
        
        body = f"""
        Hi {user.full_name},
        
        You requested to reset your password. Click the link below to proceed:
        
        https://app.hodos.ai/reset-password?token={reset_token}
        
        This link will expire in 1 hour.
        
        If you didn't request this, please ignore this email.
        
        Best regards,
        The HODOS Team
        """
        
        logger.info(f"Would send password reset email to {user.email}")