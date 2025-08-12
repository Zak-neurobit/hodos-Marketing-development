"""
GDPR Compliance Models
"""

from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy import (
    Column, String, DateTime, JSON, Boolean, 
    Index, Text, Enum as SQLEnum, ForeignKey, Integer
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from models.base import Base
from services.gdpr_service import ConsentType, RequestType, RequestStatus, DataCategory


class ConsentRecord(Base):
    """User consent records"""
    __tablename__ = "consent_records"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # User and consent details
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    consent_type = Column(SQLEnum(ConsentType), nullable=False, index=True)
    granted = Column(Boolean, nullable=False, default=False)
    
    # Metadata
    version = Column(String(50), nullable=False, default="1.0")
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    # Timestamps
    granted_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    
    # Additional data
    metadata = Column(JSON, nullable=True)
    purpose = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User", backref="consent_records")
    
    # Indexes
    __table_args__ = (
        Index("idx_consent_user_type", "user_id", "consent_type"),
        Index("idx_consent_granted_at", "granted_at"),
        Index("idx_consent_status", "granted", "expires_at"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "consent_type": self.consent_type.value,
            "granted": self.granted,
            "version": self.version,
            "granted_at": self.granted_at.isoformat() if self.granted_at else None,
            "revoked_at": self.revoked_at.isoformat() if self.revoked_at else None,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "metadata": self.metadata
        }


class GDPRRequest(Base):
    """GDPR data requests (access, erasure, etc.)"""
    __tablename__ = "gdpr_requests"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Request details
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    request_type = Column(SQLEnum(RequestType), nullable=False, index=True)
    status = Column(SQLEnum(RequestStatus), nullable=False, default=RequestStatus.PENDING, index=True)
    
    # Request data
    details = Column(Text, nullable=True)
    data_categories = Column(JSON, nullable=True)  # List of DataCategory values
    
    # Processing
    processed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    processing_notes = Column(JSON, nullable=True)  # List of notes
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    deadline = Column(DateTime, nullable=False, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Results
    result = Column(JSON, nullable=True)
    download_url = Column(String(500), nullable=True)
    download_expires_at = Column(DateTime, nullable=True)
    
    # Metadata
    ip_address = Column(String(45), nullable=True)
    verification_method = Column(String(100), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], backref="gdpr_requests")
    processor = relationship("User", foreign_keys=[processed_by])
    
    # Indexes
    __table_args__ = (
        Index("idx_gdpr_request_user_status", "user_id", "status"),
        Index("idx_gdpr_request_type_status", "request_type", "status"),
        Index("idx_gdpr_request_deadline", "deadline", "status"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "request_type": self.request_type.value,
            "status": self.status.value,
            "details": self.details,
            "data_categories": self.data_categories,
            "created_at": self.created_at.isoformat(),
            "deadline": self.deadline.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "result": self.result,
            "download_url": self.download_url,
            "download_expires_at": self.download_expires_at.isoformat() if self.download_expires_at else None
        }


class DataRetentionPolicy(Base):
    """Data retention policies by category"""
    __tablename__ = "data_retention_policies"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Policy details
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=True, index=True)
    data_category = Column(SQLEnum(DataCategory), nullable=False)
    retention_days = Column(Integer, nullable=False)
    
    # Legal basis
    legal_basis = Column(String(200), nullable=True)
    regulatory_requirement = Column(Boolean, nullable=False, default=False)
    
    # Metadata
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Auto-deletion settings
    auto_delete_enabled = Column(Boolean, nullable=False, default=True)
    last_cleanup_at = Column(DateTime, nullable=True)
    next_cleanup_at = Column(DateTime, nullable=True)
    
    # Relationships
    workspace = relationship("Workspace", backref="retention_policies")
    creator = relationship("User", backref="created_retention_policies")
    
    # Unique constraint
    __table_args__ = (
        Index("idx_retention_workspace_category", "workspace_id", "data_category", unique=True),
    )


class DataBreach(Base):
    """Data breach records for compliance"""
    __tablename__ = "data_breaches"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Breach details
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    breach_type = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=False)  # low, medium, high, critical
    
    # Description
    description = Column(Text, nullable=False)
    data_categories = Column(JSON, nullable=False)  # List of affected data categories
    affected_users_count = Column(Integer, nullable=False, default=0)
    affected_user_ids = Column(JSON, nullable=True)  # List of user IDs
    
    # Timeline
    occurred_at = Column(DateTime, nullable=False)
    detected_at = Column(DateTime, nullable=False)
    reported_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    contained_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Response
    reported_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    actions_taken = Column(JSON, nullable=True)  # List of actions
    notifications_sent = Column(JSON, nullable=True)  # Notification details
    
    # Regulatory
    regulatory_notified = Column(Boolean, nullable=False, default=False)
    regulatory_notification_date = Column(DateTime, nullable=True)
    regulatory_reference = Column(String(200), nullable=True)
    
    # Status
    status = Column(String(50), nullable=False, default="reported")
    
    # Relationships
    workspace = relationship("Workspace", backref="data_breaches")
    reporter = relationship("User", backref="reported_breaches")
    
    # Indexes
    __table_args__ = (
        Index("idx_breach_workspace_status", "workspace_id", "status"),
        Index("idx_breach_occurred_at", "occurred_at"),
        Index("idx_breach_severity", "severity", "status"),
    )


class PrivacyPreference(Base):
    """User privacy preferences"""
    __tablename__ = "privacy_preferences"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # User
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)
    
    # Communication preferences
    email_frequency = Column(String(50), nullable=False, default="weekly")  # none, daily, weekly, monthly
    sms_enabled = Column(Boolean, nullable=False, default=False)
    push_enabled = Column(Boolean, nullable=False, default=True)
    
    # Data sharing
    share_with_partners = Column(Boolean, nullable=False, default=False)
    anonymized_analytics = Column(Boolean, nullable=False, default=True)
    
    # Visibility
    profile_visibility = Column(String(50), nullable=False, default="private")  # public, workspace, private
    activity_visibility = Column(String(50), nullable=False, default="workspace")
    
    # Advanced
    do_not_track = Column(Boolean, nullable=False, default=False)
    auto_delete_after_days = Column(Integer, nullable=True)  # Auto-delete account after inactivity
    
    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", backref="privacy_preferences", uselist=False)


class DataProcessingActivity(Base):
    """Record of data processing activities (Article 30 GDPR)"""
    __tablename__ = "data_processing_activities"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Activity details
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    purpose = Column(Text, nullable=False)
    
    # Data details
    data_categories = Column(JSON, nullable=False)  # List of DataCategory values
    data_subjects = Column(JSON, nullable=False)  # Types of data subjects (customers, employees, etc.)
    
    # Legal basis
    legal_basis = Column(String(200), nullable=False)
    legitimate_interests = Column(Text, nullable=True)
    
    # Recipients
    recipients = Column(JSON, nullable=True)  # List of recipient categories
    third_countries = Column(JSON, nullable=True)  # List of countries for data transfer
    safeguards = Column(Text, nullable=True)  # Transfer safeguards
    
    # Retention
    retention_period = Column(String(200), nullable=False)
    
    # Security measures
    technical_measures = Column(JSON, nullable=True)
    organizational_measures = Column(JSON, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    
    # Status
    is_active = Column(Boolean, nullable=False, default=True)
    review_date = Column(DateTime, nullable=True)
    
    # Relationships
    workspace = relationship("Workspace", backref="processing_activities")
    creator = relationship("User", foreign_keys=[created_by])
    approver = relationship("User", foreign_keys=[approved_by])
    
    # Indexes
    __table_args__ = (
        Index("idx_processing_workspace_active", "workspace_id", "is_active"),
        Index("idx_processing_review_date", "review_date"),
    )