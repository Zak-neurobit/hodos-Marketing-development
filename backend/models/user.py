from datetime import datetime
from uuid import uuid4

from sqlalchemy import JSON, Boolean, Column, DateTime, LargeBinary, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    password_reset_token = Column(String(255))
    password_reset_expires = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # MFA fields
    mfa_enabled = Column(Boolean, default=False)
    phone_number = Column(String(20))
    phone_verified = Column(Boolean, default=False)
    totp_secret = Column(LargeBinary)  # Encrypted TOTP secret
    totp_configured_at = Column(DateTime)
    backup_codes = Column(JSON)  # Encrypted backup codes
    webauthn_credentials = Column(JSON)  # WebAuthn credential data
    last_mfa_verified = Column(DateTime)

    # Relationships
    owned_workspaces = relationship("Workspace", back_populates="owner")
    workspace_memberships = relationship("WorkspaceMember", back_populates="user")

    # Enhanced auth relationships
    two_factor_auth = relationship("TwoFactorAuth", back_populates="user", uselist=False)
    sso_connections = relationship("SSOConnection", back_populates="user")
    sessions = relationship("Session", back_populates="user")
    
    # RBAC relationships
    roles = relationship("RBACRole", secondary="user_roles", back_populates="users")
