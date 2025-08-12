"""
Platform integration models for real API connections
"""

from uuid import uuid4
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Boolean, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy_utils import EncryptedType
from sqlalchemy_utils.types.encrypted.encrypted_type import AesEngine
import enum

from core.database import Base
from core.config_secure import settings


class IntegrationStatus(str, enum.Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    EXPIRED = "expired"
    PENDING = "pending"


class PlatformIntegration(Base):
    """Store platform API credentials and settings"""
    __tablename__ = "platform_integrations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    platform = Column(String(50), nullable=False)  # facebook, google, linkedin, tiktok
    
    # Status
    status = Column(String(50), default=IntegrationStatus.PENDING)
    
    # Encrypted credentials
    access_token = Column(
        EncryptedType(Text, settings.SECRET_KEY, AesEngine, 'pkcs5'),
        nullable=True
    )
    refresh_token = Column(
        EncryptedType(Text, settings.SECRET_KEY, AesEngine, 'pkcs5'),
        nullable=True
    )
    
    # Platform specific IDs
    platform_user_id = Column(String(255))
    platform_account_id = Column(String(255))
    
    # OAuth details
    token_expires_at = Column(DateTime)
    scope = Column(Text)
    
    # Additional platform data
    account_name = Column(String(255))
    account_data = Column(JSON, default={})
    
    # Error tracking
    last_error = Column(Text)
    error_count = Column(Integer, default=0)
    
    # Sync status
    last_sync_at = Column(DateTime)
    sync_frequency_minutes = Column(Integer, default=60)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="integrations")
    ad_accounts = relationship("AdAccount", back_populates="integration")
    sync_logs = relationship("SyncLog", back_populates="integration")


class AdAccount(Base):
    """Platform ad accounts"""
    __tablename__ = "ad_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("platform_integrations.id"), nullable=False)
    
    # Platform IDs
    platform_account_id = Column(String(255), nullable=False, index=True)
    platform = Column(String(50), nullable=False)
    
    # Account info
    name = Column(String(255), nullable=False)
    currency = Column(String(3), default="USD")
    timezone = Column(String(50))
    
    # Status
    is_active = Column(Boolean, default=True)
    status = Column(String(50))
    
    # Spending limits
    spend_cap = Column(JSON)
    daily_budget_limit = Column(JSON)
    
    # Metadata
    account_data = Column(JSON, default={})
    permissions = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    integration = relationship("PlatformIntegration", back_populates="ad_accounts")
    campaigns = relationship("Campaign", back_populates="ad_account")


class SyncLog(Base):
    """Track platform sync operations"""
    __tablename__ = "sync_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    integration_id = Column(UUID(as_uuid=True), ForeignKey("platform_integrations.id"), nullable=False)
    
    # Sync details
    sync_type = Column(String(50))  # campaigns, metrics, audiences
    status = Column(String(50))  # started, completed, failed
    
    # Timing
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    duration_seconds = Column(Integer)
    
    # Results
    records_synced = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    
    # Error info
    error_message = Column(Text)
    error_details = Column(JSON)
    
    # Relationships
    integration = relationship("PlatformIntegration", back_populates="sync_logs")


class WebhookEvent(Base):
    """Store platform webhook events"""
    __tablename__ = "webhook_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    platform = Column(String(50), nullable=False)
    
    # Event details
    event_type = Column(String(100), nullable=False)
    event_id = Column(String(255), unique=True, index=True)
    
    # Payload
    headers = Column(JSON)
    payload = Column(JSON, nullable=False)
    
    # Processing
    status = Column(String(50), default="pending")  # pending, processed, failed
    processed_at = Column(DateTime)
    attempts = Column(Integer, default=0)
    
    # Error tracking
    error_message = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Indexes for cleanup
    __table_args__ = (
        # Index for finding old events to clean up
        {"schema": "public"},
    )