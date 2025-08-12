"""
Audit models for database storage
"""

from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy import (
    Column, String, DateTime, JSON, Integer, 
    Index, Text, Enum as SQLEnum, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from models.base import Base
from core.audit_logger import AuditEventType, AuditSeverity


class AuditLog(Base):
    """Audit log database model"""
    __tablename__ = "audit_logs"
    
    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Timestamp
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    # Event information
    event_type = Column(SQLEnum(AuditEventType), nullable=False, index=True)
    severity = Column(SQLEnum(AuditSeverity), nullable=False, index=True)
    action = Column(String(255), nullable=False)
    outcome = Column(String(50), nullable=False, default="success", index=True)
    
    # User and workspace
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=True, index=True)
    
    # Request information
    ip_address = Column(String(45), nullable=True, index=True)  # Support IPv6
    user_agent = Column(Text, nullable=True)
    session_id = Column(String(128), nullable=True, index=True)
    request_id = Column(String(128), nullable=True, index=True)
    correlation_id = Column(String(128), nullable=True, index=True)
    
    # Resource information
    resource_type = Column(String(100), nullable=True, index=True)
    resource_id = Column(String(128), nullable=True, index=True)
    
    # Performance
    duration_ms = Column(Integer, nullable=True)
    
    # Additional data
    metadata = Column(JSON, nullable=True)
    error_details = Column(JSON, nullable=True)
    
    # Deduplication
    fingerprint = Column(String(64), nullable=True, index=True)
    
    # Relationships
    user = relationship("User", backref="audit_logs", lazy="joined")
    workspace = relationship("Workspace", backref="audit_logs", lazy="joined")
    
    # Indexes for common queries
    __table_args__ = (
        Index("idx_audit_timestamp_workspace", "timestamp", "workspace_id"),
        Index("idx_audit_timestamp_user", "timestamp", "user_id"),
        Index("idx_audit_resource", "resource_type", "resource_id"),
        Index("idx_audit_event_severity", "event_type", "severity"),
        Index("idx_audit_outcome_timestamp", "outcome", "timestamp"),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": str(self.id),
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type.value,
            "severity": self.severity.value,
            "action": self.action,
            "outcome": self.outcome,
            "user_id": str(self.user_id) if self.user_id else None,
            "workspace_id": str(self.workspace_id) if self.workspace_id else None,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "session_id": self.session_id,
            "request_id": self.request_id,
            "correlation_id": self.correlation_id,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
            "error_details": self.error_details,
            "fingerprint": self.fingerprint
        }


class AuditLogArchive(Base):
    """Archive table for old audit logs"""
    __tablename__ = "audit_logs_archive"
    
    # Same structure as AuditLog
    id = Column(UUID(as_uuid=True), primary_key=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    event_type = Column(SQLEnum(AuditEventType), nullable=False)
    severity = Column(SQLEnum(AuditSeverity), nullable=False)
    action = Column(String(255), nullable=False)
    outcome = Column(String(50), nullable=False, default="success")
    user_id = Column(UUID(as_uuid=True), nullable=True)
    workspace_id = Column(UUID(as_uuid=True), nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    session_id = Column(String(128), nullable=True)
    request_id = Column(String(128), nullable=True)
    correlation_id = Column(String(128), nullable=True)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(String(128), nullable=True)
    duration_ms = Column(Integer, nullable=True)
    metadata = Column(JSON, nullable=True)
    error_details = Column(JSON, nullable=True)
    fingerprint = Column(String(64), nullable=True)
    
    # Archive metadata
    archived_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    archive_reason = Column(String(100), nullable=True)
    
    # Minimal indexing for archive
    __table_args__ = (
        Index("idx_archive_timestamp", "timestamp"),
        Index("idx_archive_workspace", "workspace_id"),
    )


class AuditReport(Base):
    """Pre-generated audit reports for compliance"""
    __tablename__ = "audit_reports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    
    # Report details
    report_type = Column(String(100), nullable=False)  # compliance, security, activity
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    
    # Generation details
    generated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    generated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Report data
    summary = Column(JSON, nullable=False)
    details = Column(JSON, nullable=True)
    
    # Storage
    file_path = Column(String(500), nullable=True)  # S3 or local path
    file_size = Column(Integer, nullable=True)
    file_hash = Column(String(64), nullable=True)
    
    # Status
    status = Column(String(50), nullable=False, default="completed")
    error_message = Column(Text, nullable=True)
    
    # Relationships
    workspace = relationship("Workspace", backref="audit_reports")
    generated_by_user = relationship("User", backref="generated_audit_reports")
    
    # Indexes
    __table_args__ = (
        Index("idx_report_workspace_period", "workspace_id", "period_start", "period_end"),
        Index("idx_report_type_status", "report_type", "status"),
    )


class AuditRule(Base):
    """Rules for automatic audit alerts and actions"""
    __tablename__ = "audit_rules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, index=True)
    
    # Rule definition
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    enabled = Column(Boolean, nullable=False, default=True)
    
    # Conditions
    event_types = Column(JSON, nullable=True)  # List of event types
    severities = Column(JSON, nullable=True)  # List of severities
    resource_types = Column(JSON, nullable=True)  # List of resource types
    conditions = Column(JSON, nullable=True)  # Complex conditions
    
    # Thresholds
    threshold_count = Column(Integer, nullable=True)  # Number of events
    threshold_period = Column(Integer, nullable=True)  # In seconds
    
    # Actions
    actions = Column(JSON, nullable=False)  # List of actions to take
    notification_channels = Column(JSON, nullable=True)  # Email, webhook, etc.
    
    # Metadata
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Statistics
    last_triggered = Column(DateTime, nullable=True)
    trigger_count = Column(Integer, nullable=False, default=0)
    
    # Relationships
    workspace = relationship("Workspace", backref="audit_rules")
    created_by_user = relationship("User", backref="created_audit_rules")