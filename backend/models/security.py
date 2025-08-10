"""
Security and Compliance Models
For SOC 2, GDPR, and security audit trails
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Text, Integer, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class DataClassification(str, Enum):
    """Data sensitivity levels"""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    PII = "pii"  # Personally Identifiable Information


class AuditEventType(str, Enum):
    """Types of audit events"""
    # Authentication
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGED = "password_changed"
    MFA_ENABLED = "mfa_enabled"
    MFA_DISABLED = "mfa_disabled"
    
    # Data Access
    DATA_VIEWED = "data_viewed"
    DATA_EXPORTED = "data_exported"
    DATA_MODIFIED = "data_modified"
    DATA_DELETED = "data_deleted"
    
    # User Management
    USER_CREATED = "user_created"
    USER_MODIFIED = "user_modified"
    USER_DELETED = "user_deleted"
    PERMISSION_GRANTED = "permission_granted"
    PERMISSION_REVOKED = "permission_revoked"
    
    # System
    CONFIG_CHANGED = "config_changed"
    INTEGRATION_ADDED = "integration_added"
    INTEGRATION_REMOVED = "integration_removed"
    API_KEY_CREATED = "api_key_created"
    API_KEY_REVOKED = "api_key_revoked"
    
    # Compliance
    DATA_REQUEST = "data_request"
    DATA_DELETION_REQUEST = "data_deletion_request"
    CONSENT_GIVEN = "consent_given"
    CONSENT_WITHDRAWN = "consent_withdrawn"


class ComplianceStatus(str, Enum):
    """Compliance check status"""
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    IN_PROGRESS = "in_progress"
    NOT_APPLICABLE = "not_applicable"


class AuditLog(Base):
    """Comprehensive audit trail for SOC 2 compliance"""
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Event details
    event_type = Column(String(50), nullable=False, index=True)
    event_category = Column(String(50))  # auth, data, user, system, compliance
    event_description = Column(Text)
    
    # Actor information
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=True)
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    
    # Resource information
    resource_type = Column(String(50))  # user, campaign, workspace, etc.
    resource_id = Column(String(255))
    resource_name = Column(String(255))
    data_classification = Column(String(20))
    
    # Change details
    old_values = Column(JSON)
    new_values = Column(JSON)
    
    # Request details
    request_id = Column(String(255))
    session_id = Column(String(255))
    api_endpoint = Column(String(500))
    http_method = Column(String(10))
    
    # Response details
    response_status = Column(Integer)
    error_message = Column(Text)
    
    # Compliance metadata
    compliance_relevant = Column(Boolean, default=False)
    retention_period_days = Column(Integer, default=2555)  # 7 years default
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    workspace = relationship("Workspace", back_populates="audit_logs")


class DataProcessingRecord(Base):
    """GDPR Article 30 - Records of processing activities"""
    __tablename__ = "data_processing_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Processing details
    name = Column(String(255), nullable=False)
    purpose = Column(Text, nullable=False)
    legal_basis = Column(String(100))  # consent, contract, legal_obligation, etc.
    
    # Data categories
    data_categories = Column(JSON)  # List of data types processed
    data_subjects = Column(JSON)  # customers, employees, prospects, etc.
    
    # Recipients
    recipients = Column(JSON)  # Who receives the data
    third_countries = Column(JSON)  # International transfers
    
    # Retention
    retention_period = Column(String(255))
    deletion_procedure = Column(Text)
    
    # Security measures
    technical_measures = Column(JSON)
    organizational_measures = Column(JSON)
    
    # Risk assessment
    risk_level = Column(String(20))  # low, medium, high
    dpia_required = Column(Boolean, default=False)
    dpia_completed = Column(Boolean, default=False)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="data_processing_records")


class ConsentRecord(Base):
    """GDPR consent tracking"""
    __tablename__ = "consent_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Consent details
    consent_type = Column(String(50), nullable=False)  # marketing, analytics, cookies
    purpose = Column(Text, nullable=False)
    lawful_basis = Column(String(50))
    
    # Status
    granted = Column(Boolean, nullable=False)
    granted_at = Column(DateTime)
    withdrawn_at = Column(DateTime)
    expires_at = Column(DateTime)
    
    # Consent context
    version = Column(String(50))  # Privacy policy version
    language = Column(String(10))
    method = Column(String(50))  # web_form, email, api
    
    # Evidence
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    consent_text = Column(Text)  # Exact text shown to user
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="consent_records")


class DataSubjectRequest(Base):
    """GDPR data subject requests (access, deletion, portability)"""
    __tablename__ = "data_subject_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Requester information
    email = Column(String(255), nullable=False)
    full_name = Column(String(255))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Request details
    request_type = Column(String(50), nullable=False)  # access, deletion, portability, rectification
    request_details = Column(Text)
    verification_method = Column(String(50))
    verification_completed = Column(Boolean, default=False)
    
    # Processing
    status = Column(String(50), default="pending")  # pending, verified, processing, completed, rejected
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Response
    response_date = Column(DateTime)
    response_method = Column(String(50))  # email, portal, api
    response_details = Column(Text)
    
    # Files
    request_documents = Column(JSON)  # Uploaded verification docs
    response_documents = Column(JSON)  # Generated reports/exports
    
    # Compliance tracking
    deadline = Column(DateTime)  # 30 days from request
    completed_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], backref="data_requests")
    assigned_user = relationship("User", foreign_keys=[assigned_to], backref="assigned_requests")


class SecurityPolicy(Base):
    """Security policies and controls for SOC 2"""
    __tablename__ = "security_policies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Policy details
    name = Column(String(255), nullable=False)
    category = Column(String(100))  # access_control, encryption, monitoring, etc.
    description = Column(Text)
    version = Column(String(50))
    
    # Controls
    control_objectives = Column(JSON)
    implementation_details = Column(JSON)
    
    # Compliance mapping
    soc2_criteria = Column(JSON)  # CC1.1, CC2.1, etc.
    iso27001_controls = Column(JSON)
    gdpr_articles = Column(JSON)
    
    # Review and approval
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approved_at = Column(DateTime)
    next_review_date = Column(DateTime)
    
    # Status
    is_active = Column(Boolean, default=True)
    effective_date = Column(DateTime)
    expiry_date = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    owner = relationship("User", foreign_keys=[owner_id], backref="owned_policies")
    approver = relationship("User", foreign_keys=[approved_by], backref="approved_policies")


class ComplianceCheck(Base):
    """Regular compliance checks and assessments"""
    __tablename__ = "compliance_checks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Check details
    check_type = Column(String(50))  # soc2, gdpr, hipaa, iso27001
    check_name = Column(String(255))
    description = Column(Text)
    
    # Scope
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=True)
    scope = Column(JSON)  # Systems, processes, data types covered
    
    # Results
    status = Column(String(50), default=ComplianceStatus.IN_PROGRESS)
    findings = Column(JSON)
    risk_level = Column(String(20))
    
    # Evidence
    evidence_collected = Column(JSON)
    test_procedures = Column(JSON)
    
    # Remediation
    issues_found = Column(Integer, default=0)
    issues_resolved = Column(Integer, default=0)
    remediation_plan = Column(JSON)
    
    # Timing
    scheduled_date = Column(DateTime)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    due_date = Column(DateTime)
    
    # Personnel
    performed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="compliance_checks")
    performer = relationship("User", foreign_keys=[performed_by], backref="performed_checks")
    reviewer = relationship("User", foreign_keys=[reviewed_by], backref="reviewed_checks")


class DataEncryptionKey(Base):
    """Encryption key management"""
    __tablename__ = "data_encryption_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Key details
    key_name = Column(String(255), nullable=False)
    key_type = Column(String(50))  # master, data, field
    algorithm = Column(String(50))  # AES-256-GCM, RSA-4096
    key_size = Column(Integer)
    
    # Key material (encrypted)
    encrypted_key = Column(Text)  # Never store plain keys
    key_version = Column(Integer, default=1)
    
    # Usage
    purpose = Column(String(100))  # database, file, api
    scope = Column(JSON)  # What data this key protects
    
    # Rotation
    created_at = Column(DateTime, default=datetime.utcnow)
    rotated_at = Column(DateTime)
    expires_at = Column(DateTime)
    is_active = Column(Boolean, default=True)
    
    # Audit
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    last_used_at = Column(DateTime)
    usage_count = Column(Integer, default=0)
    
    # Relationships
    creator = relationship("User", back_populates="encryption_keys")


class SecurityIncident(Base):
    """Security incident tracking"""
    __tablename__ = "security_incidents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Incident details
    incident_type = Column(String(50))  # breach, unauthorized_access, data_loss
    severity = Column(String(20))  # critical, high, medium, low
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Discovery
    discovered_at = Column(DateTime, nullable=False)
    discovered_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    discovery_method = Column(String(100))
    
    # Impact
    affected_systems = Column(JSON)
    affected_users = Column(Integer, default=0)
    data_types_affected = Column(JSON)
    
    # Response
    response_started_at = Column(DateTime)
    contained_at = Column(DateTime)
    resolved_at = Column(DateTime)
    
    # Investigation
    root_cause = Column(Text)
    attack_vector = Column(String(100))
    remediation_steps = Column(JSON)
    lessons_learned = Column(Text)
    
    # Compliance
    regulatory_notification_required = Column(Boolean, default=False)
    notifications_sent = Column(JSON)
    
    # Status
    status = Column(String(50))  # detected, investigating, contained, resolved
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    discoverer = relationship("User", back_populates="discovered_incidents")