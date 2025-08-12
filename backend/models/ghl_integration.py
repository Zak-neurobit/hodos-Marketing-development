"""GoHighLevel Integration Models for HODOS Marketing Platform

This module defines the database models for GHL integration:
- GHL campaigns with workflow integration
- GHL contacts synced from CRM
- Messages and conversations
- Workflows and automation
- Webhooks for real-time updates
"""

from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum
import uuid
from sqlalchemy import (
    Column, String, DateTime, Boolean, Integer, Float, JSON, Text,
    ForeignKey, Index, UniqueConstraint, CheckConstraint, Enum as SQLEnum
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID

from ..core.database import Base


class CampaignStatus(str, Enum):
    """Campaign status"""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    COMPLETED = "completed"
    PAUSED = "paused"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MessageStatus(str, Enum):
    """Message delivery status"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    RECEIVED = "received"
    REPLIED = "replied"
    UNKNOWN = "unknown"


class GHLCampaign(Base):
    """GHL SMS campaign"""
    __tablename__ = "ghl_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Campaign details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    message = Column(Text, nullable=False)
    
    # GHL integration
    ghl_workflow_id = Column(String(100))
    ghl_location_id = Column(String(100))
    
    # Targeting
    tags = Column(JSON, default=[])
    segment_filters = Column(JSON, default={})
    
    # Settings
    settings = Column(JSON, default={})
    
    # Status
    status = Column(SQLEnum(CampaignStatus), default=CampaignStatus.DRAFT, nullable=False)
    
    # Schedule
    schedule_time = Column(DateTime(timezone=True))
    timezone = Column(String(50), default="UTC")
    
    # Statistics
    total_recipients = Column(Integer, default=0)
    total_sent = Column(Integer, default=0)
    total_delivered = Column(Integer, default=0)
    total_failed = Column(Integer, default=0)
    total_replied = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    workspace = relationship("Workspace", back_populates="ghl_campaigns")
    messages = relationship("GHLMessage", back_populates="campaign", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_ghl_campaigns_workspace", "workspace_id"),
        Index("idx_ghl_campaigns_status", "status"),
        Index("idx_ghl_campaigns_workflow", "ghl_workflow_id"),
    )


class GHLContact(Base):
    """GHL contact synced from CRM"""
    __tablename__ = "ghl_contacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # GHL reference
    ghl_id = Column(String(100), unique=True, nullable=False)
    ghl_location_id = Column(String(100))
    
    # Contact info
    email = Column(String(255))
    phone = Column(String(50))
    first_name = Column(String(100))
    last_name = Column(String(100))
    company = Column(String(255))
    
    # GHL data
    tags = Column(JSON, default=[])
    custom_fields = Column(JSON, default={})
    ghl_data = Column(JSON, default={})  # Full GHL contact object
    
    # Engagement
    total_messages_sent = Column(Integer, default=0)
    total_messages_received = Column(Integer, default=0)
    last_contacted = Column(DateTime(timezone=True))
    last_replied = Column(DateTime(timezone=True))
    
    # Status
    is_active = Column(Boolean, default=True)
    do_not_contact = Column(Boolean, default=False)
    
    # Sync info
    last_synced = Column(DateTime(timezone=True))
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="ghl_contacts")
    messages = relationship("GHLMessage", back_populates="contact")
    conversations = relationship("GHLConversation", back_populates="contact")
    
    # Indexes
    __table_args__ = (
        Index("idx_ghl_contacts_workspace", "workspace_id"),
        Index("idx_ghl_contacts_ghl_id", "ghl_id"),
        Index("idx_ghl_contacts_phone", "phone"),
        Index("idx_ghl_contacts_email", "email"),
        Index("idx_ghl_contacts_tags", "tags", postgresql_using="gin"),
    )


class GHLMessage(Base):
    """SMS messages sent/received via GHL"""
    __tablename__ = "ghl_messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("ghl_campaigns.id"))
    
    # GHL references
    ghl_contact_id = Column(String(100))
    ghl_message_id = Column(String(100), unique=True)
    ghl_conversation_id = Column(String(100))
    
    # Message details
    phone_number = Column(String(50))
    message = Column(Text, nullable=False)
    media_urls = Column(JSON, default=[])
    
    # Direction and status
    direction = Column(String(20), default="outbound")  # inbound/outbound
    status = Column(SQLEnum(MessageStatus), default=MessageStatus.PENDING, nullable=False)
    
    # Timestamps
    sent_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))
    received_at = Column(DateTime(timezone=True))
    read_at = Column(DateTime(timezone=True))
    
    # Error handling
    error = Column(Text)
    retry_count = Column(Integer, default=0)
    
    # Tracking
    click_count = Column(Integer, default=0)
    clicked_at = Column(DateTime(timezone=True))
    
    # Cost tracking
    segments = Column(Integer, default=1)
    cost = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="ghl_messages")
    campaign = relationship("GHLCampaign", back_populates="messages")
    contact = relationship("GHLContact", back_populates="messages")
    
    # Indexes
    __table_args__ = (
        Index("idx_ghl_messages_campaign", "campaign_id"),
        Index("idx_ghl_messages_contact", "ghl_contact_id"),
        Index("idx_ghl_messages_status", "status"),
        Index("idx_ghl_messages_direction", "direction"),
        Index("idx_ghl_messages_ghl_id", "ghl_message_id"),
    )


class GHLWorkflow(Base):
    """GHL workflows for automation"""
    __tablename__ = "ghl_workflows"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # GHL reference
    ghl_id = Column(String(100), unique=True, nullable=False)
    
    # Workflow details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    trigger_type = Column(String(50))  # manual, tag_added, form_submit, etc.
    
    # Configuration
    ghl_data = Column(JSON, default={})  # Full GHL workflow object
    
    # Status
    status = Column(String(50), default="active")  # active, inactive, archived
    
    # Statistics
    total_enrollments = Column(Integer, default=0)
    total_completions = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    last_triggered = Column(DateTime(timezone=True))
    
    # Relationships
    workspace = relationship("Workspace", back_populates="ghl_workflows")
    
    # Indexes
    __table_args__ = (
        Index("idx_ghl_workflows_workspace", "workspace_id"),
        Index("idx_ghl_workflows_ghl_id", "ghl_id"),
        Index("idx_ghl_workflows_status", "status"),
    )


class GHLConversation(Base):
    """GHL conversations for two-way messaging"""
    __tablename__ = "ghl_conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # GHL references
    ghl_id = Column(String(100), unique=True, nullable=False)
    ghl_contact_id = Column(String(100), ForeignKey("ghl_contacts.ghl_id"))
    
    # Conversation details
    type = Column(String(50))  # SMS, Email, etc.
    status = Column(String(50), default="open")  # open, closed, archived
    
    # Latest message info
    last_message = Column(Text)
    last_message_date = Column(DateTime(timezone=True))
    last_message_direction = Column(String(20))  # inbound/outbound
    
    # Engagement
    unread_count = Column(Integer, default=0)
    message_count = Column(Integer, default=0)
    
    # Assignment
    assigned_to = Column(String(100))  # GHL user ID
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    closed_at = Column(DateTime(timezone=True))
    
    # Relationships
    workspace = relationship("Workspace", back_populates="ghl_conversations")
    contact = relationship("GHLContact", back_populates="conversations")
    
    # Indexes
    __table_args__ = (
        Index("idx_ghl_conversations_workspace", "workspace_id"),
        Index("idx_ghl_conversations_ghl_id", "ghl_id"),
        Index("idx_ghl_conversations_contact", "ghl_contact_id"),
        Index("idx_ghl_conversations_status", "status"),
    )


class GHLWebhook(Base):
    """Webhook logs from GHL"""
    __tablename__ = "ghl_webhooks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Webhook info
    type = Column(String(50), nullable=False)  # ContactCreate, InboundMessage, etc.
    data = Column(JSON, nullable=False)
    
    # Processing
    processed = Column(Boolean, default=False)
    processed_at = Column(DateTime(timezone=True))
    error = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index("idx_ghl_webhooks_type", "type"),
        Index("idx_ghl_webhooks_created", "created_at"),
        Index("idx_ghl_webhooks_processed", "processed"),
    )