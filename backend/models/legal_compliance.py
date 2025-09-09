"""Legal Compliance Models for HIPAA and State Bar Regulations.

This module provides comprehensive data models for:
- HIPAA compliance and BAA management
- State bar advertising compliance
- Attorney-client privilege protection
- Legal audit trails and compliance monitoring
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum as SQLEnum,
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


class ComplianceStatus(str, Enum):
    """Compliance status enumeration."""

    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    UNDER_REVIEW = "under_review"
    NEEDS_ATTENTION = "needs_attention"
    EXEMPTED = "exempted"


class RiskLevel(str, Enum):
    """Risk level enumeration."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PHIDataType(str, Enum):
    """Protected Health Information data types."""

    DEMOGRAPHIC = "demographic"
    MEDICAL_RECORDS = "medical_records"
    BILLING_INFO = "billing_info"
    INSURANCE_INFO = "insurance_info"
    TREATMENT_NOTES = "treatment_notes"
    DIAGNOSTIC_INFO = "diagnostic_info"
    APPOINTMENT_INFO = "appointment_info"
    COMMUNICATION = "communication"


class PrivilegeLevel(str, Enum):
    """Attorney-client privilege levels."""

    PUBLIC = "public"
    CONFIDENTIAL = "confidential"
    PRIVILEGED = "privileged"
    WORK_PRODUCT = "work_product"
    HIGHLY_CONFIDENTIAL = "highly_confidential"


class ComplianceFramework(str, Enum):
    """Legal compliance frameworks."""

    HIPAA = "hipaa"
    STATE_BAR = "state_bar"
    ABA_RULES = "aba_rules"
    GDPR = "gdpr"
    CCPA = "ccpa"
    SOX = "sox"
    CUSTOM = "custom"


# HIPAA Compliance Models
class BusinessAssociateAgreement(Base):
    """Business Associate Agreement management for HIPAA compliance."""

    __tablename__ = "business_associate_agreements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    vendor_name = Column(String(255), nullable=False)
    vendor_contact_email = Column(String(255), nullable=False)
    agreement_type = Column(
        String(50),
        nullable=False,
    )  # primary, subcontractor, hybrid

    # Agreement details
    effective_date = Column(DateTime, nullable=False)
    expiration_date = Column(DateTime, nullable=False)
    auto_renewal = Column(Boolean, default=False)
    renewal_notice_days = Column(Integer, default=60)

    # Compliance tracking
    status = Column(SQLEnum(ComplianceStatus), default=ComplianceStatus.UNDER_REVIEW)
    risk_level = Column(SQLEnum(RiskLevel), default=RiskLevel.MEDIUM)
    last_reviewed = Column(DateTime)
    next_review_date = Column(DateTime)

    # Document management
    agreement_document_path = Column(String(500))
    signed_agreement_path = Column(String(500))
    amendment_documents = Column(JSON)  # List of amendment document paths

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    updated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    # Relationships
    law_firm = relationship("LawFirm", back_populates="baa_agreements")
    phi_access_logs = relationship("PHIAccessLog", back_populates="baa_agreement")
    compliance_assessments = relationship(
        "ComplianceAssessment",
        back_populates="baa_agreement",
    )

    # Indexes
    __table_args__ = (
        Index("idx_baa_law_firm_id", "law_firm_id"),
        Index("idx_baa_status", "status"),
        Index("idx_baa_expiration_date", "expiration_date"),
        Index("idx_baa_next_review_date", "next_review_date"),
    )


class PHIAccessLog(Base):
    """Protected Health Information access logging for HIPAA compliance."""

    __tablename__ = "phi_access_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"))
    matter_id = Column(UUID(as_uuid=True), ForeignKey("legal_matters.id"))
    baa_agreement_id = Column(
        UUID(as_uuid=True),
        ForeignKey("business_associate_agreements.id"),
    )

    # Access details
    access_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    access_type = Column(
        String(50),
        nullable=False,
    )  # view, edit, delete, export, share
    phi_data_type = Column(SQLEnum(PHIDataType), nullable=False)
    data_elements_accessed = Column(JSON)  # Specific PHI elements accessed

    # Technical details
    ip_address = Column(String(45))  # IPv6 compatible
    user_agent = Column(Text)
    session_id = Column(String(255))
    request_id = Column(String(255))

    # Purpose and justification
    access_purpose = Column(
        String(255),
    )  # Required for HIPAA minimum necessary standard
    business_justification = Column(Text)
    minimum_necessary_applied = Column(Boolean, default=True)

    # Data handling
    data_encrypted = Column(Boolean, default=True)
    transmission_method = Column(String(100))  # https, sftp, encrypted_email, etc.
    destination_system = Column(String(255))
    retention_period_days = Column(Integer)

    # Audit and compliance
    risk_level = Column(SQLEnum(RiskLevel), default=RiskLevel.LOW)
    compliance_flags = Column(JSON)  # Any compliance issues or flags
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    review_notes = Column(Text)

    # Relationships
    law_firm = relationship("LawFirm")
    user = relationship("User")
    client = relationship("Client")
    matter = relationship("LegalMatter")
    baa_agreement = relationship(
        "BusinessAssociateAgreement",
        back_populates="phi_access_logs",
    )

    # Indexes for performance and compliance reporting
    __table_args__ = (
        Index("idx_phi_access_timestamp", "access_timestamp"),
        Index("idx_phi_law_firm_id", "law_firm_id"),
        Index("idx_phi_user_id", "user_id"),
        Index("idx_phi_client_id", "client_id"),
        Index("idx_phi_data_type", "phi_data_type"),
        Index("idx_phi_access_type", "access_type"),
        Index("idx_phi_risk_level", "risk_level"),
        # Composite indexes for common queries
        Index("idx_phi_law_firm_date", "law_firm_id", "access_timestamp"),
        Index("idx_phi_user_date", "user_id", "access_timestamp"),
        Index("idx_phi_client_matter", "client_id", "matter_id"),
    )


class HIPAABreachIncident(Base):
    """HIPAA breach incident tracking and notification management."""

    __tablename__ = "hipaa_breach_incidents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    incident_number = Column(String(50), unique=True, nullable=False)  # Auto-generated

    # Incident details
    discovery_date = Column(DateTime, nullable=False)
    incident_date = Column(DateTime)  # May be estimated
    incident_type = Column(
        String(100),
        nullable=False,
    )  # theft, loss, unauthorized_access, etc.
    description = Column(Text, nullable=False)

    # Affected data
    phi_types_affected = Column(JSON, nullable=False)  # List of PHI data types
    individuals_affected_count = Column(Integer, nullable=False)
    individuals_affected_list = Column(JSON)  # Encrypted list if < 500 individuals

    # Risk assessment
    risk_level = Column(SQLEnum(RiskLevel), nullable=False)
    likelihood_of_compromise = Column(String(50))  # low, medium, high
    safeguards_in_place = Column(JSON)  # Security measures that were/weren't in place

    # Breach analysis
    root_cause = Column(Text)
    contributing_factors = Column(JSON)
    similar_incidents_count = Column(Integer, default=0)

    # Notification requirements
    requires_individual_notification = Column(Boolean, default=True)
    requires_hhs_notification = Column(Boolean, default=False)  # > 500 individuals
    requires_media_notification = Column(
        Boolean,
        default=False,
    )  # > 500 individuals in jurisdiction

    # Notification tracking
    individual_notification_date = Column(DateTime)
    individual_notification_method = Column(String(100))
    hhs_notification_date = Column(DateTime)
    media_notification_date = Column(DateTime)

    # Response and mitigation
    immediate_actions_taken = Column(JSON)
    mitigation_measures = Column(JSON)
    corrective_actions = Column(JSON)
    corrective_action_deadline = Column(DateTime)

    # Status tracking
    status = Column(
        String(50),
        default="investigating",
    )  # investigating, notifying, mitigating, closed
    resolution_date = Column(DateTime)
    lessons_learned = Column(Text)

    # Regulatory and legal
    regulatory_notifications = Column(JSON)  # Other regulatory bodies notified
    legal_counsel_engaged = Column(Boolean, default=False)
    insurance_claim_filed = Column(Boolean, default=False)
    litigation_risk = Column(SQLEnum(RiskLevel))

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    updated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    # Relationships
    law_firm = relationship("LawFirm")
    created_by_user = relationship("User", foreign_keys=[created_by])
    updated_by_user = relationship("User", foreign_keys=[updated_by])

    __table_args__ = (
        Index("idx_breach_law_firm_id", "law_firm_id"),
        Index("idx_breach_discovery_date", "discovery_date"),
        Index("idx_breach_status", "status"),
        Index("idx_breach_risk_level", "risk_level"),
        Index(
            "idx_breach_notification_dates",
            "individual_notification_date",
            "hhs_notification_date",
        ),
    )


# State Bar Compliance Models
class StateBarRule(Base):
    """State bar advertising rules and regulations by jurisdiction."""

    __tablename__ = "state_bar_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Jurisdiction details
    state = Column(String(2), nullable=False)  # US state code
    jurisdiction = Column(String(255), nullable=False)  # State bar name
    rule_number = Column(String(50), nullable=False)
    rule_title = Column(String(500), nullable=False)

    # Rule content
    rule_text = Column(Text, nullable=False)
    interpretation_notes = Column(Text)
    key_requirements = Column(JSON)  # Structured requirements list
    prohibited_practices = Column(JSON)  # List of prohibited practices
    mandatory_disclaimers = Column(JSON)  # Required disclaimers

    # Applicability
    applies_to_marketing = Column(Boolean, default=True)
    applies_to_solicitation = Column(Boolean, default=False)
    applies_to_advertising = Column(Boolean, default=True)
    practice_areas = Column(JSON)  # Specific practice areas if applicable

    # Rule metadata
    effective_date = Column(DateTime, nullable=False)
    last_updated = Column(DateTime, nullable=False)
    sunset_date = Column(DateTime)  # If rule expires
    superseded_rule_id = Column(UUID(as_uuid=True), ForeignKey("state_bar_rules.id"))

    # Enforcement and penalties
    enforcement_mechanism = Column(String(255))
    penalty_types = Column(JSON)  # disciplinary action, fines, etc.
    precedent_cases = Column(JSON)  # Notable enforcement cases

    # Compliance automation
    automation_rules = Column(JSON)  # Rules for automated compliance checking
    validation_patterns = Column(JSON)  # Regex or other patterns for validation

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    version = Column(Integer, default=1)

    # Relationships
    superseded_rule = relationship("StateBarRule", remote_side=[id])
    compliance_checks = relationship("ComplianceCheck", back_populates="state_bar_rule")

    __table_args__ = (
        Index("idx_state_bar_state", "state"),
        Index("idx_state_bar_effective_date", "effective_date"),
        Index("idx_state_bar_marketing", "applies_to_marketing"),
        Index("idx_state_bar_advertising", "applies_to_advertising"),
        UniqueConstraint(
            "state",
            "rule_number",
            "version",
            name="uq_state_bar_rule_version",
        ),
    )


class ComplianceCheck(Base):
    """Automated and manual compliance checks for marketing materials."""

    __tablename__ = "compliance_checks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"))
    state_bar_rule_id = Column(UUID(as_uuid=True), ForeignKey("state_bar_rules.id"))

    # Content being checked
    content_type = Column(
        String(100),
        nullable=False,
    )  # ad_copy, website, brochure, etc.
    content_title = Column(String(500))
    content_text = Column(Text)
    content_metadata = Column(JSON)  # Images, links, etc.
    target_jurisdiction = Column(String(2), nullable=False)  # State code

    # Check details
    check_type = Column(String(50), nullable=False)  # automated, manual, hybrid
    check_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    checker_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))  # Manual checker

    # Results
    compliance_status = Column(SQLEnum(ComplianceStatus), nullable=False)
    risk_level = Column(SQLEnum(RiskLevel), default=RiskLevel.LOW)
    confidence_score = Column(Integer)  # 0-100 for automated checks

    # Violations and issues
    violations_found = Column(JSON)  # List of specific violations
    warnings = Column(JSON)  # Potential issues that need review
    recommendations = Column(JSON)  # Suggested improvements
    required_changes = Column(JSON)  # Mandatory changes for compliance

    # Disclaimer requirements
    required_disclaimers = Column(JSON)  # Disclaimers that must be added
    disclaimer_placement_rules = Column(JSON)  # Where disclaimers must appear

    # Review and approval
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    review_notes = Column(Text)
    approved_for_use = Column(Boolean, default=False)
    approval_timestamp = Column(DateTime)
    approval_conditions = Column(JSON)  # Conditions for approval

    # Tracking
    remediation_required = Column(Boolean, default=False)
    remediation_deadline = Column(DateTime)
    follow_up_check_required = Column(Boolean, default=False)
    follow_up_check_date = Column(DateTime)

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    law_firm = relationship("LawFirm")
    campaign = relationship("Campaign")
    state_bar_rule = relationship("StateBarRule", back_populates="compliance_checks")
    checker = relationship("User", foreign_keys=[checker_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])

    __table_args__ = (
        Index("idx_compliance_check_law_firm", "law_firm_id"),
        Index("idx_compliance_check_campaign", "campaign_id"),
        Index("idx_compliance_check_status", "compliance_status"),
        Index("idx_compliance_check_jurisdiction", "target_jurisdiction"),
        Index("idx_compliance_check_timestamp", "check_timestamp"),
        Index(
            "idx_compliance_check_remediation",
            "remediation_required",
            "remediation_deadline",
        ),
    )


# Attorney-Client Privilege Protection Models
class PrivilegeClassification(Base):
    """Document and communication privilege classification system."""

    __tablename__ = "privilege_classifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    matter_id = Column(
        UUID(as_uuid=True),
        ForeignKey("legal_matters.id"),
        nullable=False,
    )
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)

    # Document/content identification
    document_id = Column(String(255))  # Reference to document management system
    document_type = Column(String(100), nullable=False)  # email, memo, contract, etc.
    document_title = Column(String(500))
    document_path = Column(String(1000))
    content_hash = Column(String(64))  # SHA-256 hash for integrity

    # Privilege determination
    privilege_level = Column(SQLEnum(PrivilegeLevel), nullable=False)
    privilege_basis = Column(String(255))  # attorney-client, work product, etc.
    privilege_scope = Column(Text)  # Description of privileged content

    # Classification metadata
    classification_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    classified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    classification_method = Column(String(50))  # manual, automated, hybrid
    confidence_level = Column(Integer)  # 0-100 for automated classifications

    # Review and validation
    reviewed = Column(Boolean, default=False)
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    review_date = Column(DateTime)
    review_notes = Column(Text)

    # Access control
    authorized_users = Column(JSON)  # List of user IDs with access
    authorized_roles = Column(JSON)  # List of roles with access
    access_conditions = Column(JSON)  # Conditions for access (time, location, etc.)
    external_sharing_prohibited = Column(Boolean, default=True)

    # Ethical walls and conflicts
    conflict_check_required = Column(Boolean, default=True)
    conflict_check_status = Column(String(50))  # pending, cleared, blocked
    ethical_wall_applied = Column(Boolean, default=False)
    wall_participants = Column(JSON)  # Users/teams separated by ethical wall

    # Retention and destruction
    retention_period_years = Column(Integer)
    destruction_date = Column(DateTime)
    destruction_method = Column(String(100))
    destruction_certified = Column(Boolean, default=False)
    destruction_certificate_path = Column(String(500))

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    law_firm = relationship("LawFirm")
    matter = relationship("LegalMatter")
    client = relationship("Client")
    classifier = relationship("User", foreign_keys=[classified_by])
    reviewer = relationship("User", foreign_keys=[reviewed_by])
    access_logs = relationship(
        "PrivilegeAccessLog",
        back_populates="privilege_classification",
    )

    __table_args__ = (
        Index("idx_privilege_law_firm", "law_firm_id"),
        Index("idx_privilege_matter", "matter_id"),
        Index("idx_privilege_client", "client_id"),
        Index("idx_privilege_level", "privilege_level"),
        Index("idx_privilege_classification_date", "classification_date"),
        Index("idx_privilege_review_status", "reviewed"),
        Index("idx_privilege_conflict_status", "conflict_check_status"),
    )


class PrivilegeAccessLog(Base):
    """Access logging for privileged documents and communications."""

    __tablename__ = "privilege_access_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    privilege_classification_id = Column(
        UUID(as_uuid=True),
        ForeignKey("privilege_classifications.id"),
        nullable=False,
    )
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Access details
    access_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    access_type = Column(String(50), nullable=False)  # view, download, share, print
    access_method = Column(String(100))  # web, mobile, api, etc.

    # Technical details
    ip_address = Column(String(45))
    user_agent = Column(Text)
    session_id = Column(String(255))
    device_fingerprint = Column(String(255))

    # Authorization details
    authorization_basis = Column(String(255))  # role, explicit_permission, matter_team
    approving_attorney = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approval_timestamp = Column(DateTime)

    # Context and justification
    business_purpose = Column(Text)  # Required justification for access
    matter_relevance = Column(Text)  # How document relates to current matter

    # Risk and compliance
    risk_flags = Column(JSON)  # Any risk indicators
    compliance_notes = Column(Text)
    external_access = Column(Boolean, default=False)  # Access from external location

    # Audit trail
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    privilege_classification = relationship(
        "PrivilegeClassification",
        back_populates="access_logs",
    )
    user = relationship("User", foreign_keys=[user_id])
    approving_attorney_user = relationship("User", foreign_keys=[approving_attorney])

    __table_args__ = (
        Index("idx_privilege_access_timestamp", "access_timestamp"),
        Index("idx_privilege_access_user", "user_id"),
        Index("idx_privilege_access_classification", "privilege_classification_id"),
        Index("idx_privilege_access_type", "access_type"),
        Index("idx_privilege_access_external", "external_access"),
    )


# Compliance Assessment and Monitoring Models
class ComplianceAssessment(Base):
    """Comprehensive compliance assessments for law firms."""

    __tablename__ = "compliance_assessments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    baa_agreement_id = Column(
        UUID(as_uuid=True),
        ForeignKey("business_associate_agreements.id"),
    )

    # Assessment details
    assessment_type = Column(
        String(100),
        nullable=False,
    )  # annual, incident_response, audit_prep
    assessment_title = Column(String(500), nullable=False)
    compliance_frameworks = Column(JSON, nullable=False)  # HIPAA, state_bar, etc.

    # Timing
    assessment_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    assessment_period_start = Column(DateTime)
    assessment_period_end = Column(DateTime)
    due_date = Column(DateTime)

    # Scope
    assessment_scope = Column(JSON)  # Areas, systems, processes covered
    exclusions = Column(JSON)  # Items explicitly excluded
    assessment_criteria = Column(JSON)  # Specific criteria or standards used

    # Results
    overall_status = Column(SQLEnum(ComplianceStatus), nullable=False)
    overall_risk_level = Column(SQLEnum(RiskLevel), nullable=False)
    compliance_score = Column(Integer)  # 0-100

    # Findings
    compliant_areas = Column(JSON)  # Areas meeting requirements
    non_compliant_areas = Column(JSON)  # Areas with violations
    improvement_areas = Column(JSON)  # Areas needing attention
    critical_findings = Column(JSON)  # High-priority issues

    # Recommendations and actions
    recommendations = Column(JSON)  # Improvement recommendations
    required_actions = Column(JSON)  # Mandatory corrective actions
    action_plan = Column(JSON)  # Structured action plan with timelines

    # Follow-up
    next_assessment_date = Column(DateTime)
    interim_reviews_required = Column(Boolean, default=False)
    interim_review_schedule = Column(JSON)

    # Documentation
    assessment_report_path = Column(String(500))
    supporting_documents = Column(JSON)  # List of supporting document paths
    evidence_collected = Column(JSON)  # Evidence supporting findings

    # Review and approval
    assessor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    reviewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approval_date = Column(DateTime)

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    law_firm = relationship("LawFirm")
    baa_agreement = relationship(
        "BusinessAssociateAgreement",
        back_populates="compliance_assessments",
    )
    assessor = relationship("User", foreign_keys=[assessor_id])
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    approver = relationship("User", foreign_keys=[approved_by])

    __table_args__ = (
        Index("idx_assessment_law_firm", "law_firm_id"),
        Index("idx_assessment_date", "assessment_date"),
        Index("idx_assessment_status", "overall_status"),
        Index("idx_assessment_risk", "overall_risk_level"),
        Index("idx_assessment_due_date", "due_date"),
        Index("idx_assessment_next_date", "next_assessment_date"),
    )


# Regulatory Reporting and Audit Models
class ComplianceReport(Base):
    """Regulatory compliance reports and submissions."""

    __tablename__ = "compliance_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Report identification
    report_type = Column(
        String(100),
        nullable=False,
    )  # hipaa_annual, state_bar_annual, etc.
    report_title = Column(String(500), nullable=False)
    report_number = Column(String(100))  # Auto-generated or assigned

    # Regulatory details
    regulatory_authority = Column(String(255), nullable=False)  # HHS, State Bar, etc.
    jurisdiction = Column(String(100))  # State, federal, etc.
    compliance_period_start = Column(DateTime, nullable=False)
    compliance_period_end = Column(DateTime, nullable=False)

    # Report content
    report_data = Column(JSON, nullable=False)  # Structured report data
    executive_summary = Column(Text)
    findings_summary = Column(JSON)  # Summary of key findings
    metrics_summary = Column(JSON)  # Key compliance metrics

    # Status and submission
    status = Column(
        String(50),
        default="draft",
    )  # draft, pending_review, submitted, accepted
    submission_deadline = Column(DateTime)
    submitted_date = Column(DateTime)
    submission_confirmation = Column(String(255))  # Confirmation number

    # Response and follow-up
    authority_response_received = Column(Boolean, default=False)
    authority_response_date = Column(DateTime)
    authority_response_summary = Column(Text)
    follow_up_required = Column(Boolean, default=False)
    follow_up_actions = Column(JSON)

    # Documentation
    report_document_path = Column(String(500))
    supporting_documents = Column(JSON)
    submission_receipt_path = Column(String(500))

    # Review and approval workflow
    prepared_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    submitted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    # Timestamps
    prepared_date = Column(DateTime, default=datetime.utcnow)
    review_date = Column(DateTime)
    approval_date = Column(DateTime)

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    law_firm = relationship("LawFirm")
    preparer = relationship("User", foreign_keys=[prepared_by])
    reviewer = relationship("User", foreign_keys=[reviewed_by])
    approver = relationship("User", foreign_keys=[approved_by])
    submitter = relationship("User", foreign_keys=[submitted_by])

    __table_args__ = (
        Index("idx_report_law_firm", "law_firm_id"),
        Index("idx_report_type", "report_type"),
        Index("idx_report_status", "status"),
        Index("idx_report_submission_deadline", "submission_deadline"),
        Index(
            "idx_report_compliance_period",
            "compliance_period_start",
            "compliance_period_end",
        ),
    )


class ComplianceAlert(Base):
    """Compliance monitoring alerts and notifications."""

    __tablename__ = "compliance_alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Alert identification
    alert_type = Column(
        String(100),
        nullable=False,
    )  # deadline, violation, threshold, etc.
    alert_title = Column(String(500), nullable=False)
    alert_description = Column(Text, nullable=False)
    compliance_framework = Column(SQLEnum(ComplianceFramework), nullable=False)

    # Severity and priority
    severity = Column(SQLEnum(RiskLevel), nullable=False)
    priority = Column(String(20), default="medium")  # low, medium, high, urgent

    # Alert details
    triggered_by = Column(String(255))  # What triggered the alert
    trigger_data = Column(JSON)  # Relevant data that triggered alert
    threshold_values = Column(JSON)  # Threshold that was exceeded
    current_values = Column(JSON)  # Current values that triggered alert

    # Timing
    triggered_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    first_occurrence = Column(DateTime)  # When this type of alert first occurred
    last_occurrence = Column(DateTime)  # Most recent occurrence
    occurrence_count = Column(Integer, default=1)

    # Deadlines and escalation
    deadline = Column(DateTime)  # Deadline for action
    escalation_schedule = Column(JSON)  # Escalation timeline
    auto_escalate = Column(Boolean, default=True)

    # Status and resolution
    status = Column(
        String(50),
        default="active",
    )  # active, acknowledged, resolved, dismissed
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    acknowledgment_date = Column(DateTime)

    # Resolution
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    resolution_date = Column(DateTime)
    resolution_notes = Column(Text)
    resolution_actions = Column(JSON)

    # Notifications
    notification_methods = Column(JSON)  # email, sms, slack, etc.
    notifications_sent = Column(JSON)  # Log of notifications sent
    notification_recipients = Column(JSON)  # Who was notified

    # Related records
    related_assessment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("compliance_assessments.id"),
    )
    related_incident_id = Column(
        UUID(as_uuid=True), ForeignKey("hipaa_breach_incidents.id")
    )
    related_report_id = Column(UUID(as_uuid=True), ForeignKey("compliance_reports.id"))

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    law_firm = relationship("LawFirm")
    acknowledger = relationship("User", foreign_keys=[acknowledged_by])
    resolver = relationship("User", foreign_keys=[resolved_by])
    related_assessment = relationship("ComplianceAssessment")
    related_incident = relationship("HIPAABreachIncident")
    related_report = relationship("ComplianceReport")

    __table_args__ = (
        Index("idx_alert_law_firm", "law_firm_id"),
        Index("idx_alert_type", "alert_type"),
        Index("idx_alert_severity", "severity"),
        Index("idx_alert_status", "status"),
        Index("idx_alert_triggered_at", "triggered_at"),
        Index("idx_alert_deadline", "deadline"),
        Index("idx_alert_framework", "compliance_framework"),
    )


# Supporting Models
class LawFirm(Base):
    """Law firm entity for compliance tracking."""

    __tablename__ = "compliance_law_firms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)

    # State bar registration
    state_bar_numbers = Column(JSON)  # Bar numbers by state
    primary_jurisdiction = Column(String(2))  # Primary state

    # HIPAA status
    hipaa_covered_entity = Column(Boolean, default=False)
    hipaa_business_associate = Column(Boolean, default=True)

    # Practice areas affecting compliance
    practice_areas = Column(JSON)  # Medical malpractice, personal injury, etc.
    handles_phi = Column(Boolean, default=False)  # Handles protected health information

    # Contact and administrative
    compliance_officer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    privacy_officer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    compliance_officer = relationship("User", foreign_keys=[compliance_officer_id])
    privacy_officer = relationship("User", foreign_keys=[privacy_officer_id])
    baa_agreements = relationship(
        "BusinessAssociateAgreement",
        back_populates="law_firm",
    )

    __table_args__ = (
        Index("idx_law_firm_name", "name"),
        Index("idx_law_firm_jurisdiction", "primary_jurisdiction"),
        Index(
            "idx_law_firm_hipaa_status",
            "hipaa_covered_entity",
            "hipaa_business_associate",
        ),
    )


class Client(Base):
    """Client entity for privilege and PHI protection."""

    __tablename__ = "compliance_clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Basic information (encrypted in production)
    client_number = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)

    # PHI indicators
    has_phi = Column(Boolean, default=False)
    phi_categories = Column(JSON)  # Categories of PHI for this client

    # Privilege settings
    privilege_level = Column(
        SQLEnum(PrivilegeLevel),
        default=PrivilegeLevel.CONFIDENTIAL,
    )
    special_privilege_requirements = Column(JSON)

    # Conflict checking
    conflict_check_status = Column(String(50), default="pending")
    conflict_check_date = Column(DateTime)

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    law_firm = relationship("LawFirm")

    __table_args__ = (
        Index("idx_client_law_firm", "law_firm_id"),
        Index("idx_client_number", "client_number"),
        Index("idx_client_phi", "has_phi"),
        Index("idx_client_privilege", "privilege_level"),
    )


class LegalMatter(Base):
    """Legal matter/case for privilege and compliance tracking."""

    __tablename__ = "legal_matters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)

    # Matter identification
    matter_number = Column(String(50), unique=True, nullable=False)
    matter_name = Column(String(500), nullable=False)
    practice_area = Column(String(100))

    # Compliance relevance
    involves_phi = Column(Boolean, default=False)
    requires_hipaa_compliance = Column(Boolean, default=False)
    advertising_restrictions = Column(
        JSON,
    )  # Special advertising restrictions for this matter

    # Matter team and access
    matter_team = Column(JSON)  # User IDs on matter team
    external_counsel = Column(JSON)  # External counsel information

    # Status
    status = Column(String(50), default="active")  # active, closed, archived
    opened_date = Column(DateTime, default=datetime.utcnow)
    closed_date = Column(DateTime)

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    law_firm = relationship("LawFirm")
    client = relationship("Client")

    __table_args__ = (
        Index("idx_matter_law_firm", "law_firm_id"),
        Index("idx_matter_client", "client_id"),
        Index("idx_matter_number", "matter_number"),
        Index("idx_matter_phi", "involves_phi"),
        Index("idx_matter_status", "status"),
    )
