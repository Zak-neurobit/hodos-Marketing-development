from uuid import uuid4
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Enum, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class PlatformType(str, enum.Enum):
    FACEBOOK = "facebook"
    GOOGLE = "google"
    TIKTOK = "tiktok"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"


class AccountStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    EXPIRED = "expired"
    ERROR = "error"


class PlatformAccount(Base):
    __tablename__ = "platform_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    platform = Column(Enum(PlatformType), nullable=False)
    account_id = Column(String(255), nullable=False)
    account_name = Column(String(255))
    status = Column(Enum(AccountStatus), default=AccountStatus.ACTIVE)
    
    # Encrypted credentials
    credentials = Column(JSON, nullable=False)
    
    # Permissions
    permissions = Column(JSON, default=[])
    
    # Metadata
    account_metadata = Column(JSON, default={})
    last_synced = Column(DateTime)
    sync_errors = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="platform_accounts")