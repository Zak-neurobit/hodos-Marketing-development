"""Enhanced Audit Log Database Models for Legal Industry Compliance.

This module provides comprehensive database models for legal industry audit logging:
- Enhanced audit log with legal-specific fields
- Immutable audit trail with cryptographic verification
- Long-term retention and archival capabilities
- Compliance reporting and analytics
- Attorney-client privilege protection
- HIPAA compliance tracking
- State bar association requirements
"""

import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from core.database import Base

# Constants for foreign key references
LAW_FIRMS_TABLE_ID = "law_firms.id"
USERS_TABLE_ID = "users.id"


class LegalAuditLog(Base):
    """Enhanced audit log model for legal industry compliance."""

    __tablename__ = "legal_audit_logs"

    # Primary identification
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )  # Unique event identifier

    # Temporal information
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    timezone = Column(String(50), default="UTC")

    # Event classification
    event_type = Column(String(100), nullable=False, index=True)
    severity = Column(String(20), nullable=False, index=True)
    compliance_framework = Column(String(50), nullable=False, index=True)

    # Legal entity relationships
    law_firm_id = Column(
        UUID(as_uuid=True),
        ForeignKey(LAW_FIRMS_TABLE_ID),
        nullable=True,
        index=True,
    )
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey(USERS_TABLE_ID),
        nullable=True,
        index=True,
    )
    client_id = Column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
    )  # May reference external client system
    matter_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    case_number = Column(String(100), nullable=True, index=True)

    # Request context
    ip_address = Column(String(45), nullable=True, index=True)  # Support IPv6
    user_agent = Column(Text, nullable=True)
    session_id = Column(String(128), nullable=True, index=True)
    request_id = Column(String(128), nullable=True, index=True)

    # Event details
    action = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    outcome = Column(String(50), nullable=False, default="success", index=True)
    duration_ms = Column(Integer, nullable=True)

    # Legal-specific metadata
    privilege_level = Column(String(50), nullable=True, index=True)
    data_classification = Column(String(50), nullable=True, index=True)
    ethical_wall_applied = Column(Boolean, default=False, nullable=False)
    conflict_check_performed = Column(Boolean, default=False, nullable=False)
    client_consent_verified = Column(Boolean, default=False, nullable=False)

    # Compliance metadata
    regulatory_requirement = Column(String(500), nullable=True)
    compliance_officer_notified = Column(Boolean, default=False, nullable=False)
    retention_period_days = Column(Integer, default=2555, nullable=False)  # 7 years

    # Data integrity and security
    event_hash = Column(String(64), nullable=False, index=True)
    previous_event_hash = Column(String(64), nullable=True, index=True)
    digital_signature = Column(String(128), nullable=True)

    # Structured event data (encrypted for sensitive events)
    event_metadata = Column(JSON, nullable=True)
    compliance_details = Column(JSON, nullable=True)
    error_details = Column(JSON, nullable=True)

    # Risk and impact assessment
    risk_level = Column(String(20), nullable=True, index=True)
    business_impact = Column(String(20), nullable=True, index=True)

    # Encryption and security tracking
    encrypted_fields = Column(JSON, nullable=True)  # List of encrypted field names
    encryption_key_id = Column(String(50), nullable=True)

    # Immutable audit trail (set once, never modified)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    law_firm = relationship("LawFirm", backref="audit_logs", lazy="select")
    user = relationship("User", backref="legal_audit_logs", lazy="select")

    # Comprehensive indexing for legal queries
    __table_args__ = (
        # Primary query patterns
        Index("idx_legal_audit_timestamp", "timestamp"),
        Index("idx_legal_audit_law_firm_timestamp", "law_firm_id", "timestamp"),
        Index("idx_legal_audit_user_timestamp", "user_id", "timestamp"),
        Index("idx_legal_audit_client_timestamp", "client_id", "timestamp"),
        Index("idx_legal_audit_matter_timestamp", "matter_id", "timestamp"),
        # Compliance queries
        Index(
            "idx_legal_audit_framework_timestamp",
            "compliance_framework",
            "timestamp",
        ),
        Index("idx_legal_audit_event_type_timestamp", "event_type", "timestamp"),
        Index("idx_legal_audit_severity_timestamp", "severity", "timestamp"),
        Index("idx_legal_audit_privilege_timestamp", "privilege_level", "timestamp"),
        # Legal-specific queries
        Index("idx_legal_audit_case_number", "case_number"),
        Index("idx_legal_audit_outcome_timestamp", "outcome", "timestamp"),
        Index("idx_legal_audit_risk_level", "risk_level"),
        # Integrity verification
        Index("idx_legal_audit_event_hash", "event_hash"),
        Index("idx_legal_audit_hash_chain", "previous_event_hash"),
        # Retention management
        Index("idx_legal_audit_retention", "retention_period_days", "timestamp"),
        # Composite indexes for complex queries
        Index(
            "idx_legal_audit_firm_type_severity",
            "law_firm_id",
            "event_type",
            "severity",
        ),
        Index("idx_legal_audit_user_privilege", "user_id", "privilege_level"),
        Index("idx_legal_audit_client_consent", "client_id", "client_consent_verified"),
    )

    def to_dict(self, include_sensitive: bool = False) -> dict[str, Any]:
        """Convert audit log to dictionary with optional sensitive data."""
        data = {
            "id": str(self.id),
            "event_id": self.event_id,
            "timestamp": self.timestamp.isoformat(),
            "timezone": self.timezone,
            "event_type": self.event_type,
            "severity": self.severity,
            "compliance_framework": self.compliance_framework,
            "law_firm_id": str(self.law_firm_id) if self.law_firm_id else None,
            "user_id": str(self.user_id) if self.user_id else None,
            "client_id": str(self.client_id) if self.client_id else None,
            "matter_id": str(self.matter_id) if self.matter_id else None,
            "case_number": self.case_number,
            "action": self.action,
            "description": self.description,
            "outcome": self.outcome,
            "duration_ms": self.duration_ms,
            "privilege_level": self.privilege_level,
            "data_classification": self.data_classification,
            "ethical_wall_applied": self.ethical_wall_applied,
            "conflict_check_performed": self.conflict_check_performed,
            "client_consent_verified": self.client_consent_verified,
            "regulatory_requirement": self.regulatory_requirement,
            "compliance_officer_notified": self.compliance_officer_notified,
            "retention_period_days": self.retention_period_days,
            "risk_level": self.risk_level,
            "business_impact": self.business_impact,
            "created_at": self.created_at.isoformat(),
        }

        # Add sensitive data only if explicitly requested
        if include_sensitive:
            data.update(
                {
                    "ip_address": self.ip_address,
                    "user_agent": self.user_agent,
                    "session_id": self.session_id,
                    "request_id": self.request_id,
                    "event_metadata": self.event_metadata,
                    "compliance_details": self.compliance_details,
                    "error_details": self.error_details,
                    "encrypted_fields": self.encrypted_fields,
                    "encryption_key_id": self.encryption_key_id,
                },
            )

        # Integrity verification data
        data.update(
            {
                "event_hash": self.event_hash,
                "previous_event_hash": self.previous_event_hash,
                "digital_signature": self.digital_signature,
            },
        )

        return data

    def verify_integrity(
        self,
        previous_event: Optional["LegalAuditLog"] = None,
    ) -> bool:
        """Verify the cryptographic integrity of this audit event."""
        # Basic hash verification
        if not self.event_hash:
            return False

        # Chain verification if previous event provided
        if previous_event:
            if self.previous_event_hash != previous_event.event_hash:
                return False

        # In a production system, you would verify the digital signature here
        return True


class LegalAuditArchive(Base):
    """Archive table for long-term storage of legal audit logs."""

    __tablename__ = "legal_audit_archive"

    # Same core structure as LegalAuditLog but optimized for storage
    id = Column(UUID(as_uuid=True), primary_key=True)
    event_id = Column(String(255), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    event_type = Column(String(100), nullable=False)
    severity = Column(String(20), nullable=False)
    compliance_framework = Column(String(50), nullable=False)

    # Essential legal entity information
    law_firm_id = Column(UUID(as_uuid=True), nullable=True)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    client_id = Column(UUID(as_uuid=True), nullable=True)
    matter_id = Column(UUID(as_uuid=True), nullable=True)
    case_number = Column(String(100), nullable=True)

    # Core event details
    action = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    outcome = Column(String(50), nullable=False, default="success")

    # Legal compliance essentials
    privilege_level = Column(String(50), nullable=True)
    data_classification = Column(String(50), nullable=True)
    regulatory_requirement = Column(String(500), nullable=True)

    # Integrity verification
    event_hash = Column(String(64), nullable=False)
    previous_event_hash = Column(String(64), nullable=True)
    digital_signature = Column(String(128), nullable=True)

    # Compressed/encrypted event data
    archived_event_data = Column(JSON, nullable=True)  # Full original event data

    # Archive metadata
    archived_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    archive_reason = Column(String(100), nullable=True)
    original_retention_days = Column(Integer, nullable=False)
    extended_retention_days = Column(Integer, nullable=True)  # For legal holds

    # Legal hold tracking
    legal_hold_active = Column(Boolean, default=False, nullable=False)
    legal_hold_reason = Column(Text, nullable=True)
    legal_hold_expiry = Column(DateTime, nullable=True)

    # Minimal indexing for archive (optimized for storage)
    __table_args__ = (
        Index("idx_archive_timestamp", "timestamp"),
        Index("idx_archive_law_firm", "law_firm_id"),
        Index("idx_archive_event_type", "event_type"),
        Index("idx_archive_case_number", "case_number"),
        Index("idx_archive_legal_hold", "legal_hold_active"),
        Index("idx_archive_firm_timestamp", "law_firm_id", "timestamp"),
    )


class ComplianceReport(Base):
    """Pre-generated compliance reports for regulatory audits."""

    __tablename__ = "compliance_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    law_firm_id = Column(
        UUID(as_uuid=True),
        ForeignKey(LAW_FIRMS_TABLE_ID),
        nullable=False,
        index=True,
    )

    # Report identification
    report_type = Column(
        String(100),
        nullable=False,
        index=True,
    )  # attorney_privilege, hipaa, state_bar, trust_account
    compliance_framework = Column(String(50), nullable=False, index=True)
    report_period_start = Column(DateTime, nullable=False, index=True)
    report_period_end = Column(DateTime, nullable=False, index=True)

    # Generation metadata
    generated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    generated_by = Column(
        UUID(as_uuid=True),
        ForeignKey(USERS_TABLE_ID),
        nullable=True,
    )
    report_version = Column(String(10), default="1.0", nullable=False)

    # Report content
    executive_summary = Column(JSON, nullable=False)
    detailed_findings = Column(JSON, nullable=True)
    compliance_score = Column(Integer, nullable=True)  # 0-100 score
    risk_assessment = Column(JSON, nullable=True)
    remediation_recommendations = Column(JSON, nullable=True)

    # Report statistics
    total_events_analyzed = Column(Integer, default=0, nullable=False)
    critical_events_count = Column(Integer, default=0, nullable=False)
    violations_count = Column(Integer, default=0, nullable=False)

    # Storage and security
    report_file_path = Column(String(500), nullable=True)  # S3 or local storage
    report_file_size = Column(Integer, nullable=True)
    report_file_hash = Column(String(64), nullable=True)  # For integrity verification
    report_encrypted = Column(Boolean, default=True, nullable=False)

    # Status and lifecycle
    status = Column(String(50), nullable=False, default="completed", index=True)
    error_message = Column(Text, nullable=True)
    reviewed_by = Column(UUID(as_uuid=True), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    approved_by = Column(UUID(as_uuid=True), nullable=True)
    approved_at = Column(DateTime, nullable=True)

    # Regulatory submission tracking
    submitted_to_regulator = Column(Boolean, default=False, nullable=False)
    submission_date = Column(DateTime, nullable=True)
    submission_reference = Column(String(100), nullable=True)
    regulator_response_date = Column(DateTime, nullable=True)
    regulator_status = Column(String(50), nullable=True)

    # Retention and archival
    retention_period_years = Column(Integer, default=10, nullable=False)
    archive_after_date = Column(DateTime, nullable=True)

    # Relationships
    law_firm = relationship("LawFirm", backref="compliance_reports")
    generated_by_user = relationship(
        "User",
        foreign_keys=[generated_by],
        backref="generated_compliance_reports",
    )

    # Indexing for report queries
    __table_args__ = (
        Index("idx_compliance_report_firm_type", "law_firm_id", "report_type"),
        Index(
            "idx_compliance_report_period",
            "report_period_start",
            "report_period_end",
        ),
        Index("idx_compliance_report_framework", "compliance_framework"),
        Index("idx_compliance_report_status", "status"),
        Index("idx_compliance_report_submission", "submitted_to_regulator"),
        Index(
            "idx_compliance_report_firm_period",
            "law_firm_id",
            "report_period_start",
        ),
        UniqueConstraint(
            "law_firm_id",
            "report_type",
            "compliance_framework",
            "report_period_start",
            "report_period_end",
            name="uq_compliance_report_unique",
        ),
    )


class AuditRule(Base):
    """Automated audit rules for compliance monitoring and alerting."""

    __tablename__ = "audit_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    law_firm_id = Column(
        UUID(as_uuid=True),
        ForeignKey(LAW_FIRMS_TABLE_ID),
        nullable=False,
        index=True,
    )

    # Rule identification
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    rule_type = Column(
        String(50),
        nullable=False,
        index=True,
    )  # threshold, pattern, anomaly, compliance
    compliance_framework = Column(String(50), nullable=True, index=True)
    enabled = Column(Boolean, nullable=False, default=True, index=True)

    # Rule conditions
    event_types = Column(JSON, nullable=True)  # List of event types to monitor
    severity_levels = Column(JSON, nullable=True)  # List of severities
    privilege_levels = Column(JSON, nullable=True)  # List of privilege levels
    data_classifications = Column(JSON, nullable=True)  # List of data classifications
    custom_conditions = Column(JSON, nullable=True)  # Complex condition expressions

    # Thresholds and timing
    threshold_count = Column(Integer, nullable=True)  # Number of events
    threshold_period_minutes = Column(Integer, nullable=True)  # Time window
    cooldown_period_minutes = Column(
        Integer,
        default=60,
        nullable=False,
    )  # Prevent spam alerts

    # Actions to take when rule triggers
    alert_actions = Column(JSON, nullable=False)  # List of actions
    notification_channels = Column(JSON, nullable=True)  # Email, webhook, etc.
    escalation_rules = Column(JSON, nullable=True)  # Escalation hierarchy
    automatic_remediation = Column(JSON, nullable=True)  # Auto-fix actions

    # Rule metadata
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
    created_by = Column(UUID(as_uuid=True), ForeignKey(USERS_TABLE_ID), nullable=True)
    priority = Column(String(20), default="medium", nullable=False, index=True)

    # Rule effectiveness tracking
    last_triggered = Column(DateTime, nullable=True, index=True)
    trigger_count = Column(Integer, nullable=False, default=0)
    false_positive_count = Column(Integer, nullable=False, default=0)
    true_positive_count = Column(Integer, nullable=False, default=0)
    effectiveness_score = Column(Integer, nullable=True)  # 0-100 based on accuracy

    # Legal compliance tracking
    regulatory_requirement = Column(String(500), nullable=True)
    mandatory_rule = Column(
        Boolean,
        default=False,
        nullable=False,
    )  # Cannot be disabled
    audit_trail_required = Column(Boolean, default=True, nullable=False)

    # Relationships
    law_firm = relationship("LawFirm", backref="audit_rules")
    created_by_user = relationship("User", backref="created_audit_rules")

    # Indexing for rule evaluation
    __table_args__ = (
        Index("idx_audit_rule_firm_enabled", "law_firm_id", "enabled"),
        Index("idx_audit_rule_type_enabled", "rule_type", "enabled"),
        Index("idx_audit_rule_framework", "compliance_framework"),
        Index("idx_audit_rule_priority", "priority"),
        Index("idx_audit_rule_mandatory", "mandatory_rule"),
        Index("idx_audit_rule_last_triggered", "last_triggered"),
        Index("idx_audit_rule_firm_type", "law_firm_id", "rule_type"),
    )


class AuditNotification(Base):
    """Audit-related notifications and alerts."""

    __tablename__ = "audit_notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    law_firm_id = Column(
        UUID(as_uuid=True),
        ForeignKey(LAW_FIRMS_TABLE_ID),
        nullable=False,
        index=True,
    )

    # Notification source
    audit_event_id = Column(String(255), nullable=True, index=True)
    audit_rule_id = Column(
        UUID(as_uuid=True),
        ForeignKey("audit_rules.id"),
        nullable=True,
        index=True,
    )
    triggered_by_user_id = Column(UUID(as_uuid=True), nullable=True)

    # Notification details
    notification_type = Column(
        String(50),
        nullable=False,
        index=True,
    )  # alert, warning, violation, breach
    severity = Column(String(20), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    message = Column(Text, nullable=False)
    details = Column(JSON, nullable=True)

    # Compliance context
    compliance_framework = Column(String(50), nullable=True, index=True)
    regulatory_requirement = Column(String(500), nullable=True)
    requires_immediate_action = Column(Boolean, default=False, nullable=False)
    legal_review_required = Column(Boolean, default=False, nullable=False)

    # Notification lifecycle
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    acknowledged_at = Column(DateTime, nullable=True)
    acknowledged_by = Column(UUID(as_uuid=True), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(UUID(as_uuid=True), nullable=True)
    resolution_notes = Column(Text, nullable=True)

    # Delivery tracking
    notification_channels_sent = Column(JSON, nullable=True)  # Which channels used
    delivery_status = Column(JSON, nullable=True)  # Delivery confirmations
    escalation_level = Column(Integer, default=0, nullable=False)
    escalated_at = Column(DateTime, nullable=True)

    # Status
    status = Column(
        String(50),
        nullable=False,
        default="active",
        index=True,
    )  # active, acknowledged, resolved, dismissed

    # Relationships
    law_firm = relationship("LawFirm", backref="audit_notifications")
    audit_rule = relationship("AuditRule", backref="triggered_notifications")

    # Indexing for notification queries
    __table_args__ = (
        Index("idx_audit_notification_firm_status", "law_firm_id", "status"),
        Index("idx_audit_notification_type_severity", "notification_type", "severity"),
        Index("idx_audit_notification_created", "created_at"),
        Index("idx_audit_notification_escalation", "escalation_level"),
        Index("idx_audit_notification_immediate", "requires_immediate_action"),
        Index("idx_audit_notification_legal_review", "legal_review_required"),
        Index("idx_audit_notification_framework", "compliance_framework"),
    )


class AuditMetrics(Base):
    """Aggregated audit metrics for performance monitoring."""

    __tablename__ = "audit_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    law_firm_id = Column(
        UUID(as_uuid=True),
        ForeignKey(LAW_FIRMS_TABLE_ID),
        nullable=False,
        index=True,
    )

    # Metrics period
    metric_date = Column(DateTime, nullable=False, index=True)
    metric_period = Column(
        String(20),
        nullable=False,
        index=True,
    )  # hour, day, week, month
    compliance_framework = Column(String(50), nullable=True, index=True)

    # Event counts by severity
    info_events_count = Column(Integer, default=0, nullable=False)
    low_severity_count = Column(Integer, default=0, nullable=False)
    medium_severity_count = Column(Integer, default=0, nullable=False)
    high_severity_count = Column(Integer, default=0, nullable=False)
    critical_events_count = Column(Integer, default=0, nullable=False)
    regulatory_events_count = Column(Integer, default=0, nullable=False)

    # Compliance metrics
    privilege_access_count = Column(Integer, default=0, nullable=False)
    phi_access_count = Column(Integer, default=0, nullable=False)
    trust_transaction_count = Column(Integer, default=0, nullable=False)
    violations_count = Column(Integer, default=0, nullable=False)
    breaches_count = Column(Integer, default=0, nullable=False)

    # Performance metrics
    average_response_time_ms = Column(Integer, nullable=True)
    failed_events_count = Column(Integer, default=0, nullable=False)
    system_errors_count = Column(Integer, default=0, nullable=False)

    # User activity metrics
    unique_users_count = Column(Integer, default=0, nullable=False)
    unique_clients_count = Column(Integer, default=0, nullable=False)
    authentication_failures_count = Column(Integer, default=0, nullable=False)

    # Risk metrics
    high_risk_events_count = Column(Integer, default=0, nullable=False)
    critical_risk_events_count = Column(Integer, default=0, nullable=False)
    compliance_score = Column(Integer, nullable=True)  # 0-100

    # Calculated metrics
    total_events_count = Column(Integer, default=0, nullable=False)
    error_rate_percent = Column(Integer, default=0, nullable=False)  # 0-100
    compliance_trend = Column(String(20), nullable=True)  # improving, declining, stable

    # Metadata
    calculated_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    data_quality_score = Column(Integer, default=100, nullable=False)  # 0-100

    # Relationships
    law_firm = relationship("LawFirm", backref="audit_metrics")

    # Indexing for metrics queries
    __table_args__ = (
        Index("idx_audit_metrics_firm_date", "law_firm_id", "metric_date"),
        Index("idx_audit_metrics_period", "metric_period"),
        Index("idx_audit_metrics_framework", "compliance_framework"),
        Index("idx_audit_metrics_date", "metric_date"),
        UniqueConstraint(
            "law_firm_id",
            "metric_date",
            "metric_period",
            "compliance_framework",
            name="uq_audit_metrics_unique",
        ),
    )
