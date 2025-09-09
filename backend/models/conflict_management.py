"""HODOS Conflict Management Database Models.

Database models for legal conflict checking, attorney-client privilege protection,
and ethical wall management. Ensures proper data structure for legal compliance.
"""

from datetime import datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ENUM, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

# Constants for foreign key references
CLIENTS_TABLE_ID = "clients.id"
LEGAL_MATTERS_TABLE_ID = "legal_matters.id"
CONFLICT_CHECKS_TABLE_ID = "conflict_checks.id"
PRIVILEGED_DOCUMENTS_TABLE_ID = "privileged_documents.id"


class ConflictSeverityType(Enum):
    """Conflict severity levels for database storage."""

    NONE = "none"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    ABSOLUTE = "absolute"


class PrivilegeLevelType(Enum):
    """Privilege levels for information protection."""

    PUBLIC = "public"
    CONFIDENTIAL = "confidential"
    ATTORNEY_CLIENT = "attorney_client"
    WORK_PRODUCT = "work_product"
    EYES_ONLY = "eyes_only"


class ConflictTypeEnum(Enum):
    """Types of legal conflicts."""

    DIRECT_ADVERSE = "direct_adverse"
    POSITIONAL = "positional"
    SUCCESSIVE = "successive"
    IMPUTED = "imputed"
    BUSINESS_TRANSACTION = "business_transaction"
    THIRD_PARTY_PAYMENT = "third_party_payment"
    FORMER_CLIENT = "former_client"
    GOVERNMENT_LAWYER = "government_lawyer"


class EthicalRuleEnum(Enum):
    """Model Rules of Professional Conduct."""

    RULE_1_7 = "1.7"
    RULE_1_9 = "1.9"
    RULE_1_10 = "1.10"
    RULE_1_11 = "1.11"
    RULE_1_12 = "1.12"
    RULE_1_18 = "1.18"


class Client(Base):
    """Client entity model with conflict tracking capabilities."""

    __tablename__ = "conflict_clients"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False, index=True)
    entity_type = Column(String, default="person")  # person, corporation, llc, etc.
    status = Column(String, default="active")  # active, inactive, former

    # Contact and identification
    email = Column(String, index=True)
    phone = Column(String)
    address = Column(Text)
    tax_id = Column(String, index=True)

    # Conflict tracking metadata
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(String, nullable=False)

    # Risk and compliance flags
    high_risk_client = Column(Boolean, default=False)
    requires_special_handling = Column(Boolean, default=False)
    compliance_notes = Column(Text)

    # Relationships
    entities = relationship(
        "ClientEntity",
        back_populates="client",
        cascade="all, delete-orphan",
    )
    matters = relationship("LegalMatter", back_populates="client")
    conflict_checks = relationship("ConflictCheck", back_populates="client")
    privilege_access = relationship("PrivilegeAccess", back_populates="client")


class ClientEntity(Base):
    """Related entities and aliases for comprehensive conflict checking."""

    __tablename__ = "client_entities"

    id = Column(Integer, primary_key=True)
    client_id = Column(String, ForeignKey(CLIENTS_TABLE_ID), nullable=False)

    # Entity identification
    entity_name = Column(String, nullable=False, index=True)
    entity_type = Column(String, nullable=False)  # alias, dba, subsidiary, parent, etc.

    # Business information
    industry = Column(String, index=True)
    business_type = Column(String)
    jurisdiction = Column(String)

    # Related entity mappings
    aliases = Column(Text)  # Comma-separated aliases
    dba_names = Column(Text)  # Doing-business-as names
    related_entities = Column(Text)  # Related entity IDs

    # Metadata
    created_date = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # Relationships
    client = relationship("Client", back_populates="entities")

    __table_args__ = (
        UniqueConstraint(
            "client_id",
            "entity_name",
            "entity_type",
            name="unique_client_entity",
        ),
    )


class LegalMatter(Base):
    """Legal matters/cases with privilege and conflict tracking."""

    __tablename__ = "legal_matters"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False, index=True)
    matter_number = Column(String, unique=True, index=True)

    # Client and practice information
    client_id = Column(String, ForeignKey(CLIENTS_TABLE_ID), nullable=False)
    practice_area = Column(String, nullable=False, index=True)
    matter_type = Column(String, nullable=False)
    status = Column(
        String,
        default="active",
        index=True,
    )  # active, pending, closed, on_hold

    # Matter details
    description = Column(Text)
    opposing_parties = Column(JSON)  # List of opposing party IDs/names
    related_parties = Column(JSON)  # List of related party IDs/names
    jurisdictions = Column(JSON)  # List of relevant jurisdictions

    # Privilege and confidentiality
    privilege_level = Column(
        ENUM(PrivilegeLevelType, name="privilege_level_enum"),
        default=PrivilegeLevelType.CONFIDENTIAL,
        nullable=False,
    )
    is_confidential = Column(Boolean, default=True, nullable=False)
    confidential_information = Column(JSON)  # List of confidential info types

    # Timeline
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    opened_date = Column(DateTime, nullable=False)
    closed_date = Column(DateTime, nullable=True)
    statute_limitations_date = Column(DateTime)

    # Matter management
    responsible_attorney = Column(String, nullable=False)
    billing_attorney = Column(String)
    matter_value = Column(String)  # Estimated value range

    # Metadata
    created_by = Column(String, nullable=False)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    client = relationship("Client", back_populates="matters")
    attorneys = relationship("MatterAttorney", back_populates="matter")
    conflict_checks = relationship("ConflictCheck", back_populates="matter")
    information_barriers = relationship(
        "InformationBarrier",
        foreign_keys="[InformationBarrier.matter_id]",
        back_populates="matter",
    )
    conflicted_barriers = relationship(
        "InformationBarrier",
        foreign_keys="[InformationBarrier.conflicted_matter_id]",
        back_populates="conflicted_matter",
    )
    privileged_documents = relationship("PrivilegedDocument", back_populates="matter")


class MatterAttorney(Base):
    """Attorney assignments to legal matters with role tracking."""

    __tablename__ = "matter_attorneys"

    id = Column(Integer, primary_key=True)
    matter_id = Column(String, ForeignKey(LEGAL_MATTERS_TABLE_ID), nullable=False)
    attorney_id = Column(String, nullable=False, index=True)

    # Role and permissions
    role = Column(String, nullable=False)  # lead, associate, paralegal, consultant
    can_access_privileged = Column(Boolean, default=True)
    can_share_information = Column(Boolean, default=False)

    # Timeline
    assigned_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    removed_date = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Assignment details
    assigned_by = Column(String, nullable=False)
    assignment_reason = Column(Text)
    hourly_rate = Column(String)  # For billing purposes

    # Relationships
    matter = relationship("LegalMatter", back_populates="attorneys")

    __table_args__ = (
        UniqueConstraint("matter_id", "attorney_id", name="unique_matter_attorney"),
    )


class ConflictCheck(Base):
    """Record of conflict checks performed with detailed results."""

    __tablename__ = "conflict_checks"

    id = Column(String, primary_key=True)

    # Check details
    prospective_client_id = Column(String, ForeignKey("clients.id"), nullable=False)
    matter_id = Column(String, ForeignKey(LEGAL_MATTERS_TABLE_ID), nullable=True)
    matter_description = Column(Text, nullable=False)

    # Check parameters
    opposing_parties = Column(JSON)  # List of opposing party information
    related_parties = Column(JSON)  # List of related parties
    practice_area = Column(String, index=True)

    # Results
    conflict_result = Column(
        String,
        nullable=False,
        index=True,
    )  # conflict, no_conflict, requires_review
    severity = Column(
        ENUM(ConflictSeverityType, name="conflict_severity_enum"),
        nullable=False,
        index=True,
    )
    conflict_type = Column(
        ENUM(ConflictTypeEnum, name="conflict_type_enum"),
        nullable=True,
    )

    # Ethical analysis
    ethical_rules = Column(JSON)  # List of applicable ethical rules
    conflicted_parties = Column(JSON)  # List of conflicted party names
    affected_matters = Column(JSON)  # List of affected matter IDs

    # Waiver analysis
    can_waive = Column(Boolean, nullable=False, default=False)
    waiver_requirements = Column(JSON)  # List of waiver requirements
    recommended_action = Column(String, nullable=False)

    # Detailed results
    details = Column(Text)  # Detailed conflict analysis
    privilege_barriers = Column(JSON)  # Information barriers needed
    conflicts_found = Column(JSON)  # Detailed list of conflicts

    # Resolution tracking
    resolved_date = Column(DateTime, nullable=True)
    resolution_method = Column(String, nullable=True)  # waiver, decline, screening
    resolution_details = Column(Text)

    # Metadata
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String, nullable=False)
    performed_by = Column(String, nullable=False)  # Attorney who performed check

    # Relationships
    client = relationship("Client", back_populates="conflict_checks")
    matter = relationship("LegalMatter", back_populates="conflict_checks")


class ProspectiveClient(Base):
    """Prospective clients for Rule 1.18 conflict tracking."""

    __tablename__ = "prospective_clients"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False, index=True)

    # Contact information
    email = Column(String, index=True)
    phone = Column(String)
    company = Column(String, index=True)

    # Consultation details
    consultation_date = Column(DateTime, nullable=False)
    matter_description = Column(Text, nullable=False)
    practice_area = Column(String, index=True)

    # Privilege protection
    confidential_information_shared = Column(Boolean, default=False, nullable=False)
    confidential_details = Column(Text)  # What confidential info was shared

    # Outcome tracking
    representation_declined = Column(Boolean, default=False)
    declined_reason = Column(String)
    rejected_reason = Column(Text)
    became_client = Column(Boolean, default=False)
    client_id = Column(String, ForeignKey(CLIENTS_TABLE_ID), nullable=True)

    # Metadata
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String, nullable=False)
    consulted_with = Column(String, nullable=False)  # Attorney who met with prospect

    # Follow-up tracking
    follow_up_required = Column(Boolean, default=False)
    follow_up_date = Column(DateTime)
    follow_up_completed = Column(Boolean, default=False)


class InformationBarrier(Base):
    """Ethical walls/information barriers between conflicted matters."""

    __tablename__ = "information_barriers"

    id = Column(String, primary_key=True)

    # Matter relationships
    matter_id = Column(String, ForeignKey(LEGAL_MATTERS_TABLE_ID), nullable=False)
    conflicted_matter_id = Column(
        String,
        ForeignKey(LEGAL_MATTERS_TABLE_ID),
        nullable=False,
    )

    # Barrier configuration
    barrier_type = Column(String, default="ethical_wall", nullable=False)
    status = Column(String, default="active", nullable=False, index=True)

    # Restrictions and controls
    restrictions = Column(JSON, nullable=False)  # Detailed restriction rules
    monitoring_required = Column(Boolean, default=True)
    automatic_enforcement = Column(Boolean, default=True)

    # Implementation details
    implementation_date = Column(DateTime, nullable=False)
    review_date = Column(DateTime)  # Next review date
    expiration_date = Column(DateTime)  # When barrier expires

    # Personnel restrictions
    restricted_attorneys = Column(JSON)  # Attorneys who cannot access
    authorized_personnel = Column(JSON)  # Personnel authorized to cross barrier

    # Compliance tracking
    violations_detected = Column(Integer, default=0)
    last_violation_date = Column(DateTime)
    compliance_notes = Column(Text)

    # Metadata
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String, nullable=False)
    approved_by = Column(String)  # Senior attorney who approved barrier
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    matter = relationship(
        "LegalMatter",
        foreign_keys=[matter_id],
        back_populates="information_barriers",
    )
    conflicted_matter = relationship(
        "LegalMatter",
        foreign_keys=[conflicted_matter_id],
        back_populates="conflicted_barriers",
    )

    __table_args__ = (
        UniqueConstraint(
            "matter_id",
            "conflicted_matter_id",
            name="unique_matter_barrier",
        ),
    )


class PrivilegedDocument(Base):
    """Documents with attorney-client privilege protection."""

    __tablename__ = "privileged_documents"

    id = Column(String, primary_key=True)

    # Document identification
    document_name = Column(String, nullable=False)
    file_path = Column(String)
    document_type = Column(String, nullable=False)  # email, memo, contract, etc.

    # Matter association
    matter_id = Column(String, ForeignKey(LEGAL_MATTERS_TABLE_ID), nullable=False)
    client_id = Column(String, ForeignKey(CLIENTS_TABLE_ID), nullable=False)

    # Privilege classification
    privilege_level = Column(
        ENUM(PrivilegeLevelType, name="doc_privilege_level_enum"),
        default=PrivilegeLevelType.CONFIDENTIAL,
        nullable=False,
    )
    privilege_basis = Column(
        String,
        nullable=False,
    )  # attorney_client, work_product, etc.

    # Access controls
    access_restrictions = Column(JSON)  # Detailed access rules
    redaction_required = Column(Boolean, default=False)
    redaction_template = Column(Text)  # Redaction instructions

    # Document details
    created_by_attorney = Column(String, nullable=False)
    document_date = Column(DateTime, nullable=False)
    recipients = Column(JSON)  # List of original recipients

    # Classification metadata
    classified_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    classified_by = Column(String, nullable=False)
    classification_reviewed = Column(Boolean, default=False)
    last_review_date = Column(DateTime)

    # Waiver tracking
    privilege_waived = Column(Boolean, default=False)
    waiver_date = Column(DateTime)
    waiver_reason = Column(Text)
    waived_by = Column(String)

    # Metadata
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    matter = relationship("LegalMatter", back_populates="privileged_documents")


class PrivilegeAccess(Base):
    """Track access to privileged information for audit purposes."""

    __tablename__ = "privilege_access"

    id = Column(String, primary_key=True)

    # Access details
    user_id = Column(String, nullable=False, index=True)
    client_id = Column(String, ForeignKey(CLIENTS_TABLE_ID), nullable=False)
    matter_id = Column(String, ForeignKey(LEGAL_MATTERS_TABLE_ID), nullable=True)
    document_id = Column(String, ForeignKey(PRIVILEGED_DOCUMENTS_TABLE_ID), nullable=True)

    # Access attempt
    access_type = Column(String, nullable=False)  # view, edit, download, share
    access_granted = Column(Boolean, nullable=False)
    denial_reason = Column(String)  # If access denied

    # Context information
    access_location = Column(String)  # IP address or location
    user_agent = Column(String)  # Browser/device information
    session_id = Column(String, index=True)

    # Privilege validation
    user_clearance_level = Column(
        ENUM(PrivilegeLevelType, name="user_privilege_level_enum"),
        nullable=False,
    )
    required_clearance = Column(
        ENUM(PrivilegeLevelType, name="required_privilege_level_enum"),
        nullable=False,
    )

    # Information barriers
    barrier_check_performed = Column(Boolean, default=False)
    barrier_violations = Column(JSON)  # List of any barrier violations

    # Metadata
    access_timestamp = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True,
    )

    # Relationships
    client = relationship("Client", back_populates="privilege_access")


class ConflictWaiver(Base):
    """Client consent and conflict waivers."""

    __tablename__ = "conflict_waivers"

    id = Column(String, primary_key=True)

    # Conflict details
    conflict_check_id = Column(String, ForeignKey(CONFLICT_CHECKS_TABLE_ID), nullable=False)
    matter_id = Column(String, ForeignKey(LEGAL_MATTERS_TABLE_ID), nullable=False)
    client_id = Column(String, ForeignKey(CLIENTS_TABLE_ID), nullable=False)

    # Waiver details
    waiver_type = Column(String, nullable=False)  # informed_consent, advance_waiver
    conflicts_waived = Column(JSON, nullable=False)  # List of specific conflicts waived

    # Legal requirements
    written_consent = Column(Boolean, default=False, nullable=False)
    informed_consent = Column(Boolean, default=False, nullable=False)
    competent_representation_belief = Column(Boolean, default=False, nullable=False)
    not_prohibited_by_law = Column(Boolean, default=False, nullable=False)

    # Client acknowledgment
    client_signature_date = Column(DateTime)
    client_signature_method = Column(String)  # physical, electronic, verbal
    witness_present = Column(Boolean, default=False)
    witness_name = Column(String)

    # Attorney certifications
    attorney_certification = Column(Text, nullable=False)
    competent_representation_rationale = Column(Text, nullable=False)

    # Document management
    waiver_document_path = Column(String)
    document_retention_date = Column(DateTime, nullable=False)

    # Status tracking
    status = Column(
        String,
        default="active",
        nullable=False,
    )  # active, revoked, expired
    effective_date = Column(DateTime, nullable=False)
    expiration_date = Column(DateTime)
    revocation_date = Column(DateTime)
    revocation_reason = Column(Text)

    # Metadata
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String, nullable=False)
    approved_by = Column(String)  # Senior attorney approval

    __table_args__ = (
        UniqueConstraint(
            "conflict_check_id",
            "client_id",
            name="unique_conflict_waiver",
        ),
    )


class EthicsCompliance(Base):
    """Ethics compliance monitoring and reporting."""

    __tablename__ = "ethics_compliance"

    id = Column(String, primary_key=True)

    # Compliance scope
    compliance_type = Column(
        String,
        nullable=False,
        index=True,
    )  # conflict_check, privilege_protection, etc.
    jurisdiction = Column(String, nullable=False, index=True)  # State bar jurisdiction

    # Rule compliance
    ethical_rule = Column(
        ENUM(EthicalRuleEnum, name="ethical_rule_enum"),
        nullable=False,
        index=True,
    )
    compliance_status = Column(
        String,
        nullable=False,
        index=True,
    )  # compliant, non_compliant, under_review

    # Associated records
    matter_id = Column(String, ForeignKey(LEGAL_MATTERS_TABLE_ID), nullable=True)
    client_id = Column(String, ForeignKey(CLIENTS_TABLE_ID), nullable=True)
    conflict_check_id = Column(String, ForeignKey("conflict_checks.id"), nullable=True)

    # Compliance details
    compliance_notes = Column(Text)
    risk_assessment = Column(String)  # low, medium, high, critical
    mitigation_measures = Column(JSON)  # List of measures taken

    # Violation tracking
    violation_detected = Column(Boolean, default=False)
    violation_date = Column(DateTime)
    violation_details = Column(Text)
    violation_severity = Column(String)  # minor, major, severe

    # Remediation
    remediation_required = Column(Boolean, default=False)
    remediation_plan = Column(Text)
    remediation_completed = Column(Boolean, default=False)
    remediation_date = Column(DateTime)

    # Reporting
    reported_to_bar = Column(Boolean, default=False)
    report_date = Column(DateTime)
    report_reference = Column(String)

    # Metadata
    assessment_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    assessed_by = Column(String, nullable=False)
    next_review_date = Column(DateTime)
    created_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def create_indexes():
    """Create additional database indexes for performance optimization."""
    # This would contain CREATE INDEX statements for frequently queried columns
    # that aren't already indexed through the model definitions
