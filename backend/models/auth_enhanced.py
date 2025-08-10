"""
Enhanced Authentication Models
Support for 2FA, SSO, API keys, and team management
"""

from sqlalchemy import Column, String, Boolean, JSON, ForeignKey, Text, Integer, DateTime, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class AuthProvider(str, Enum):
    """Authentication providers"""
    LOCAL = "local"
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    SAML = "saml"


class UserRole(str, Enum):
    """User roles in the system"""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MANAGER = "manager"
    USER = "user"
    VIEWER = "viewer"


class TwoFactorAuth(Base):
    """Two-factor authentication settings"""
    __tablename__ = "two_factor_auth"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    
    # 2FA settings
    is_enabled = Column(Boolean, default=False)
    secret = Column(String(100))  # Encrypted TOTP secret
    backup_codes = Column(JSON)  # Encrypted backup codes
    
    # Recovery
    recovery_email = Column(String(255))
    recovery_phone = Column(String(50))
    
    # Verification
    verified_at = Column(DateTime)
    last_used_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="two_factor_auth")
    
    def __repr__(self):
        return f"<TwoFactorAuth user_id={self.user_id}>"


class SSOConnection(Base):
    """SSO provider connections"""
    __tablename__ = "sso_connections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Provider info
    provider = Column(SQLEnum(AuthProvider), nullable=False)
    provider_user_id = Column(String(255), nullable=False)
    
    # OAuth tokens (encrypted)
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(DateTime)
    
    # Profile data from provider
    profile_data = Column(JSON)
    
    # Status
    is_active = Column(Boolean, default=True)
    last_login_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="sso_connections")
    
    def __repr__(self):
        return f"<SSOConnection {self.provider} user_id={self.user_id}>"


class TeamMember(Base):
    """Team members within a workspace"""
    __tablename__ = "team_members"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    invited_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Role and permissions
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.USER)
    custom_permissions = Column(JSON, default=dict)
    
    # Department/Team
    department = Column(String(100))
    title = Column(String(100))
    
    # Status
    is_active = Column(Boolean, default=True)
    joined_at = Column(DateTime, default=datetime.utcnow)
    last_active_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="team_members")
    user = relationship("User", foreign_keys=[user_id])
    invited_by = relationship("User", foreign_keys=[invited_by_id])
    
    def __repr__(self):
        return f"<TeamMember {self.user_id} in {self.workspace_id}>"


class TeamInvitation(Base):
    """Invitations to join a team"""
    __tablename__ = "team_invitations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    invited_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Invitation details
    email = Column(String(255), nullable=False)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.USER)
    message = Column(Text)
    
    # Token for invitation link
    token = Column(String(100), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    
    # Status
    status = Column(String(50), default="pending")  # pending, accepted, expired, cancelled
    accepted_at = Column(DateTime)
    accepted_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")
    invited_by = relationship("User", foreign_keys=[invited_by_id])
    accepted_by = relationship("User", foreign_keys=[accepted_by_id])
    
    def __repr__(self):
        return f"<TeamInvitation {self.email} to {self.workspace_id}>"


class APIKey(Base):
    """API keys for programmatic access"""
    __tablename__ = "api_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Key details
    name = Column(String(100), nullable=False)
    key_prefix = Column(String(10), nullable=False)  # First 10 chars for identification
    key_hash = Column(String(255), unique=True, nullable=False)  # Hashed full key
    
    # Permissions
    scopes = Column(JSON, default=list)  # List of allowed scopes
    
    # Rate limiting
    rate_limit = Column(Integer, default=1000)  # Requests per hour
    
    # Expiration
    expires_at = Column(DateTime)
    
    # Usage tracking
    last_used_at = Column(DateTime)
    last_used_ip = Column(String(45))
    usage_count = Column(Integer, default=0)
    
    # Status
    is_active = Column(Boolean, default=True)
    revoked_at = Column(DateTime)
    revoked_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")
    created_by = relationship("User", foreign_keys=[created_by_id])
    revoked_by = relationship("User", foreign_keys=[revoked_by_id])
    
    def __repr__(self):
        return f"<APIKey {self.name} - {self.key_prefix}...>"


class AuditLog(Base):
    """Audit log for security-sensitive actions"""
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Action details
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    resource_id = Column(String(100))
    
    # Request info
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    
    # Changes
    old_values = Column(JSON)
    new_values = Column(JSON)
    
    # Status
    status = Column(String(50), default="success")  # success, failure
    error_message = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    workspace = relationship("Workspace")
    user = relationship("User")
    
    def __repr__(self):
        return f"<AuditLog {self.action} by {self.user_id}>"


class Session(Base):
    """Active user sessions"""
    __tablename__ = "sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Session info
    token_hash = Column(String(255), unique=True, nullable=False)
    refresh_token_hash = Column(String(255), unique=True)
    
    # Device info
    device_name = Column(String(100))
    device_type = Column(String(50))  # web, mobile, api
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    location = Column(String(100))  # City, Country from IP
    
    # Validity
    expires_at = Column(DateTime, nullable=False)
    last_active_at = Column(DateTime, default=datetime.utcnow)
    
    # Status
    is_active = Column(Boolean, default=True)
    revoked_at = Column(DateTime)
    revoke_reason = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
    def __repr__(self):
        return f"<Session {self.user_id} - {self.device_name}>"


class Permission(Base):
    """Granular permissions"""
    __tablename__ = "permissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    resource = Column(String(50), nullable=False)
    action = Column(String(50), nullable=False)
    description = Column(String(255))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Permission {self.resource}:{self.action}>"


class RolePermission(Base):
    """Role to permission mapping"""
    __tablename__ = "role_permissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role = Column(SQLEnum(UserRole), nullable=False)
    permission_id = Column(UUID(as_uuid=True), ForeignKey("permissions.id"), nullable=False)
    
    # Relationships
    permission = relationship("Permission")
    
    def __repr__(self):
        return f"<RolePermission {self.role} -> {self.permission_id}>"