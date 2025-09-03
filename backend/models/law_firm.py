"""Law Firm Multi-Tenant Database Models for HODOS Platform.

Comprehensive legal industry database schema with:
- Multi-tenant law firm architecture
- Matter/case tracking and management
- Client relationships with ethical wall support
- Team and user management with legal roles
- Marketing campaign integration
- Billing and time tracking
- Document management with privilege classifications
- Compliance and data retention
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    DECIMAL,
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, ENUM, UUID
from sqlalchemy.orm import relationship, validates

from core.database import Base


# Enums for status and classification fields
class FirmSize(str, Enum):
    SOLO = "solo"
    SMALL = "small"  # 2-10 attorneys
    MEDIUM = "medium"  # 11-50 attorneys
    LARGE = "large"  # 51-200 attorneys
    ENTERPRISE = "enterprise"  # 200+ attorneys


class PracticeArea(str, Enum):
    PERSONAL_INJURY = "personal_injury"
    FAMILY_LAW = "family_law"
    CRIMINAL_DEFENSE = "criminal_defense"
    CORPORATE = "corporate"
    REAL_ESTATE = "real_estate"
    ESTATE_PLANNING = "estate_planning"
    IMMIGRATION = "immigration"
    EMPLOYMENT = "employment"
    BANKRUPTCY = "bankruptcy"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    LITIGATION = "litigation"
    TAX_LAW = "tax_law"
    ENVIRONMENTAL = "environmental"
    HEALTHCARE = "healthcare"
    INSURANCE_DEFENSE = "insurance_defense"
    WORKERS_COMPENSATION = "workers_compensation"
    MEDICAL_MALPRACTICE = "medical_malpractice"
    CLASS_ACTION = "class_action"
    APPEALS = "appeals"
    OTHER = "other"


class MatterStatus(str, Enum):
    PROSPECTIVE = "prospective"
    ACTIVE = "active"
    PENDING = "pending"
    ON_HOLD = "on_hold"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"
    DISMISSED = "dismissed"
    SETTLED = "settled"
    REFERRED_OUT = "referred_out"
    DECLINED = "declined"


class MatterType(str, Enum):
    LITIGATION = "litigation"
    TRANSACTIONAL = "transactional"
    ADVISORY = "advisory"
    COMPLIANCE = "compliance"
    INVESTIGATION = "investigation"
    NEGOTIATION = "negotiation"


class UserRole(str, Enum):
    MANAGING_PARTNER = "managing_partner"
    PARTNER = "partner"
    SENIOR_ASSOCIATE = "senior_associate"
    ASSOCIATE = "associate"
    OF_COUNSEL = "of_counsel"
    PARALEGAL = "paralegal"
    LEGAL_ASSISTANT = "legal_assistant"
    SECRETARY = "secretary"
    OFFICE_MANAGER = "office_manager"
    IT_ADMIN = "it_admin"
    BILLING_ADMIN = "billing_admin"
    MARKETING_ADMIN = "marketing_admin"
    RECEPTIONIST = "receptionist"
    INTERN = "intern"


class ClientType(str, Enum):
    INDIVIDUAL = "individual"
    BUSINESS = "business"
    GOVERNMENT = "government"
    NON_PROFIT = "non_profit"
    INSURANCE_COMPANY = "insurance_company"
    CORPORATION = "corporation"
    PARTNERSHIP = "partnership"
    LLC = "llc"
    TRUST = "trust"
    ESTATE = "estate"


class LeadSource(str, Enum):
    REFERRAL_ATTORNEY = "referral_attorney"
    REFERRAL_CLIENT = "referral_client"
    WEBSITE = "website"
    GOOGLE_ADS = "google_ads"
    FACEBOOK_ADS = "facebook_ads"
    SEO = "seo"
    LOCAL_SEO = "local_seo"
    DIRECTORY = "directory"
    YELLOW_PAGES = "yellow_pages"
    TELEVISION = "television"
    RADIO = "radio"
    PRINT = "print"
    BILLBOARD = "billboard"
    NETWORKING = "networking"
    COLD_CALL = "cold_call"
    WALK_IN = "walk_in"
    REPEAT_CLIENT = "repeat_client"
    OTHER = "other"


class DocumentPrivilege(str, Enum):
    ATTORNEY_CLIENT = "attorney_client"
    WORK_PRODUCT = "work_product"
    CONFIDENTIAL = "confidential"
    PRIVILEGED_CONFIDENTIAL = "privileged_confidential"
    PUBLIC = "public"
    RESTRICTED = "restricted"


class BillingType(str, Enum):
    HOURLY = "hourly"
    FLAT_FEE = "flat_fee"
    CONTINGENCY = "contingency"
    RETAINER = "retainer"
    HYBRID = "hybrid"
    PRO_BONO = "pro_bono"
    SUBSCRIPTION = "subscription"


# Core Law Firm Models
class LawFirm(Base):
    """Multi-tenant law firm entity with comprehensive firm management."""

    __tablename__ = "law_firms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False, index=True)
    legal_name = Column(String(255), nullable=False)  # Official registered name
    tax_id = Column(String(50))  # EIN/Tax ID
    bar_number = Column(String(50))  # State bar registration

    # Firm classification
    size = Column(ENUM(FirmSize), nullable=False, default=FirmSize.SMALL)
    practice_areas = Column(ARRAY(ENUM(PracticeArea)), nullable=False)

    # Contact information
    phone = Column(String(20))
    email = Column(String(255), index=True)
    website = Column(String(255))

    # Billing and subscription
    subscription_tier = Column(String(50), default="basic")
    billing_contact_id = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    payment_terms = Column(Integer, default=30)  # Net 30, etc.

    # Compliance and settings
    data_retention_years = Column(Integer, default=7)
    ethical_wall_enabled = Column(Boolean, default=True)
    conflict_checking_enabled = Column(Boolean, default=True)
    trust_accounting_enabled = Column(Boolean, default=False)

    # Marketing settings
    marketing_budget = Column(DECIMAL(15, 2))
    preferred_lead_sources = Column(ARRAY(ENUM(LeadSource)))

    # Audit fields
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)

    # Relationships
    locations = relationship(
        "FirmLocation",
        back_populates="firm",
        cascade="all, delete-orphan",
    )
    users = relationship(
        "FirmUser", back_populates="firm", cascade="all, delete-orphan"
    )
    clients = relationship(
        "Client",
        back_populates="firm",
        cascade="all, delete-orphan",
    )
    matters = relationship(
        "Matter", back_populates="firm", cascade="all, delete-orphan"
    )
    campaigns = relationship(
        "LegalCampaign",
        back_populates="firm",
        cascade="all, delete-orphan",
    )
    billing_contact = relationship("FirmUser", foreign_keys=[billing_contact_id])

    __table_args__ = (
        Index("ix_law_firms_practice_areas", "practice_areas", postgresql_using="gin"),
        Index("ix_law_firms_name_active", "name", "is_active"),
        CheckConstraint(
            "data_retention_years >= 1 AND data_retention_years <= 50",
            name="valid_retention_years",
        ),
    )


class FirmLocation(Base):
    """Law firm office locations for multi-location firms."""

    __tablename__ = "firm_locations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    name = Column(
        String(255),
        nullable=False,
    )  # e.g., "Main Office", "Satellite Office"
    is_primary = Column(Boolean, default=False)

    # Address
    address_line1 = Column(String(255), nullable=False)
    address_line2 = Column(String(255))
    city = Column(String(100), nullable=False)
    state = Column(String(50), nullable=False)
    postal_code = Column(String(20), nullable=False)
    country = Column(String(100), default="United States")

    # Contact
    phone = Column(String(20))
    fax = Column(String(20))
    email = Column(String(255))

    # Geographic data for local marketing
    latitude = Column(DECIMAL(10, 8))
    longitude = Column(DECIMAL(11, 8))
    timezone = Column(String(50))

    # Operational details
    is_active = Column(Boolean, default=True)
    practice_areas = Column(ARRAY(ENUM(PracticeArea)))  # Specializations per location

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm", back_populates="locations")
    users = relationship("FirmUser", back_populates="location")

    __table_args__ = (
        Index("ix_firm_locations_firm_active", "firm_id", "is_active"),
        Index("ix_firm_locations_geo", "latitude", "longitude"),
        Index(
            "ix_firm_locations_practice_areas",
            "practice_areas",
            postgresql_using="gin",
        ),
        UniqueConstraint("firm_id", "name", name="unique_firm_location_name"),
    )


class FirmUser(Base):
    """Law firm users with legal industry roles and permissions."""

    __tablename__ = "firm_users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    location_id = Column(UUID(as_uuid=True), ForeignKey("firm_locations.id"))

    # User identity
    email = Column(String(255), nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    middle_name = Column(String(100))
    suffix = Column(String(20))  # Jr., Sr., III, etc.

    # Professional details
    role = Column(ENUM(UserRole), nullable=False)
    title = Column(String(100))  # Custom title
    practice_areas = Column(ARRAY(ENUM(PracticeArea)))

    # Bar admission and licensing
    bar_number = Column(String(50))
    bar_states = Column(ARRAY(String(2)))  # State codes
    bar_admission_date = Column(Date)
    is_attorney = Column(Boolean, default=False)

    # Employment details
    hire_date = Column(Date)
    salary = Column(DECIMAL(12, 2))
    hourly_rate = Column(DECIMAL(8, 2))
    billable_hour_target = Column(Integer)  # Annual target

    # Contact information
    phone = Column(String(20))
    mobile = Column(String(20))
    emergency_contact = Column(JSON)  # Name, phone, relationship

    # System access
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime)
    permissions = Column(JSON)  # Role-based permissions

    # Marketing permissions
    can_manage_campaigns = Column(Boolean, default=False)
    can_view_analytics = Column(Boolean, default=False)
    can_approve_marketing_spend = Column(Boolean, default=False)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm", back_populates="users")
    location = relationship("FirmLocation", back_populates="users")
    matters_as_attorney = relationship("MatterAttorney", back_populates="attorney")
    time_entries = relationship("TimeEntry", back_populates="user")
    documents_created = relationship("Document", back_populates="created_by")

    __table_args__ = (
        Index("ix_firm_users_firm_role", "firm_id", "role"),
        Index("ix_firm_users_email_active", "email", "is_active"),
        Index("ix_firm_users_bar_states", "bar_states", postgresql_using="gin"),
        Index("ix_firm_users_practice_areas", "practice_areas", postgresql_using="gin"),
        UniqueConstraint("firm_id", "email", name="unique_firm_user_email"),
    )

    @validates("email")
    def validate_email(self, key, address):
        assert "@" in address
        return address


class Client(Base):
    """Client profiles with intake information and relationship management."""

    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Client identity
    client_number = Column(String(50), nullable=False)  # Firm's internal numbering
    client_type = Column(
        ENUM(ClientType),
        nullable=False,
        default=ClientType.INDIVIDUAL,
    )

    # Individual client fields
    first_name = Column(String(100))
    last_name = Column(String(100))
    middle_name = Column(String(100))
    suffix = Column(String(20))
    date_of_birth = Column(Date)
    ssn_last_four = Column(String(4))  # Only store last 4 digits for security

    # Business client fields
    business_name = Column(String(255))
    business_type = Column(String(50))  # LLC, Corp, etc.
    tax_id = Column(String(50))
    duns_number = Column(String(20))

    # Contact information
    email = Column(String(255), index=True)
    phone = Column(String(20))
    mobile = Column(String(20))
    fax = Column(String(20))
    preferred_contact = Column(String(20), default="email")

    # Address
    address_line1 = Column(String(255))
    address_line2 = Column(String(255))
    city = Column(String(100))
    state = Column(String(50))
    postal_code = Column(String(20))
    country = Column(String(100), default="United States")

    # Lead tracking and attribution
    lead_source = Column(ENUM(LeadSource))
    referral_source = Column(String(255))  # Specific referrer name
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("legal_campaigns.id"))
    lead_created_date = Column(DateTime)
    first_contact_date = Column(DateTime)

    # Client status
    is_active = Column(Boolean, default=True)
    status_notes = Column(Text)

    # Financial information
    estimated_case_value = Column(DECIMAL(15, 2))
    credit_score = Column(Integer)
    annual_income = Column(DECIMAL(12, 2))

    # Communication preferences
    language_preference = Column(String(10), default="en")
    communication_preferences = Column(JSON)  # Email, SMS, phone preferences

    # Intake information
    intake_date = Column(DateTime)
    intake_notes = Column(Text)
    conflict_checked = Column(Boolean, default=False)
    conflict_check_date = Column(DateTime)
    conflict_check_results = Column(JSON)

    # Marketing attribution
    utm_source = Column(String(100))
    utm_medium = Column(String(100))
    utm_campaign = Column(String(100))
    utm_content = Column(String(100))

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm", back_populates="clients")
    matters = relationship(
        "Matter",
        back_populates="client",
        cascade="all, delete-orphan",
    )
    campaign = relationship("LegalCampaign", back_populates="leads")

    __table_args__ = (
        Index("ix_clients_firm_active", "firm_id", "is_active"),
        Index("ix_clients_client_number", "firm_id", "client_number"),
        Index("ix_clients_lead_source", "lead_source", "lead_created_date"),
        Index("ix_clients_campaign_id", "campaign_id"),
        UniqueConstraint("firm_id", "client_number", name="unique_firm_client_number"),
    )

    @property
    def full_name(self) -> str:
        """Get formatted full name for individual clients."""
        if self.client_type == ClientType.INDIVIDUAL:
            parts = [self.first_name, self.middle_name, self.last_name, self.suffix]
            return " ".join(filter(None, parts))
        return self.business_name or "Unknown Client"


class Matter(Base):
    """Legal matter/case tracking with comprehensive case management."""

    __tablename__ = "matters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)

    # Matter identification
    matter_number = Column(String(50), nullable=False)  # Firm's internal numbering
    matter_name = Column(String(255), nullable=False)
    practice_area = Column(ENUM(PracticeArea), nullable=False)
    matter_type = Column(ENUM(MatterType), nullable=False)

    # Matter details
    description = Column(Text)
    case_summary = Column(Text)
    status = Column(
        ENUM(MatterStatus),
        nullable=False,
        default=MatterStatus.PROSPECTIVE,
    )

    # Important dates
    opened_date = Column(Date, nullable=False)
    statute_limitations = Column(Date)  # Critical deadline tracking
    closed_date = Column(Date)

    # Financial information
    estimated_value = Column(DECIMAL(15, 2))
    actual_value = Column(DECIMAL(15, 2))
    billing_type = Column(ENUM(BillingType), nullable=False, default=BillingType.HOURLY)
    contingency_percentage = Column(DECIMAL(5, 2))  # For contingency cases
    hourly_rate = Column(DECIMAL(8, 2))
    flat_fee_amount = Column(DECIMAL(12, 2))
    retainer_amount = Column(DECIMAL(12, 2))

    # Case outcome tracking
    settlement_amount = Column(DECIMAL(15, 2))
    judgment_amount = Column(DECIMAL(15, 2))
    fees_collected = Column(DECIMAL(12, 2))
    costs_incurred = Column(DECIMAL(12, 2))

    # Court and jurisdiction
    court_name = Column(String(255))
    court_address = Column(Text)
    case_number = Column(String(100))
    judge_name = Column(String(255))
    jurisdiction = Column(String(100))

    # Opposing parties
    opposing_parties = Column(JSON)  # Array of opposing party information
    opposing_counsel = Column(JSON)  # Array of opposing counsel

    # Marketing attribution
    lead_source = Column(ENUM(LeadSource))
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("legal_campaigns.id"))
    estimated_marketing_cost = Column(DECIMAL(10, 2))  # Cost to acquire this matter

    # Internal tracking
    priority_level = Column(Integer, default=3)  # 1-5 scale
    case_complexity = Column(String(20))  # Simple, Moderate, Complex
    estimated_hours = Column(Integer)

    # Compliance and ethical walls
    ethical_wall_exempt = Column(Boolean, default=False)
    conflict_waiver_signed = Column(Boolean, default=False)

    # Notes and updates
    internal_notes = Column(Text)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm", back_populates="matters")
    client = relationship("Client", back_populates="matters")
    attorneys = relationship(
        "MatterAttorney",
        back_populates="matter",
        cascade="all, delete-orphan",
    )
    time_entries = relationship(
        "TimeEntry", back_populates="matter", cascade="all, delete-orphan"
    )
    documents = relationship(
        "Document",
        back_populates="matter",
        cascade="all, delete-orphan",
    )
    campaign = relationship("LegalCampaign", back_populates="matters")

    __table_args__ = (
        Index("ix_matters_firm_status", "firm_id", "status"),
        Index("ix_matters_practice_area", "practice_area", "opened_date"),
        Index("ix_matters_client_id", "client_id"),
        Index("ix_matters_campaign_id", "campaign_id"),
        Index("ix_matters_statute_limitations", "statute_limitations"),
        Index("ix_matters_matter_number", "firm_id", "matter_number"),
        UniqueConstraint("firm_id", "matter_number", name="unique_firm_matter_number"),
        CheckConstraint(
            "priority_level >= 1 AND priority_level <= 5",
            name="valid_priority_level",
        ),
        CheckConstraint(
            "contingency_percentage IS NULL OR (contingency_percentage >= 0 AND contingency_percentage <= 100)",
            name="valid_contingency",
        ),
    )

    @property
    def is_active(self) -> bool:
        """Check if matter is currently active."""
        return self.status in [MatterStatus.ACTIVE, MatterStatus.PENDING]

    @property
    def days_since_opened(self) -> int:
        """Calculate days since matter was opened."""
        from datetime import date

        return (date.today() - self.opened_date).days if self.opened_date else 0


class MatterAttorney(Base):
    """Association table for matter-attorney assignments with roles."""

    __tablename__ = "matter_attorneys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    matter_id = Column(UUID(as_uuid=True), ForeignKey("matters.id"), nullable=False)
    attorney_id = Column(
        UUID(as_uuid=True),
        ForeignKey("firm_users.id"),
        nullable=False,
    )

    # Assignment details
    role = Column(String(50), nullable=False)  # Lead Attorney, Associate, Of Counsel
    is_primary = Column(Boolean, default=False)
    assigned_date = Column(Date, nullable=False, default=func.current_date())
    unassigned_date = Column(Date)

    # Billing rate for this matter (can override user's default rate)
    hourly_rate_override = Column(DECIMAL(8, 2))

    # Permissions
    can_make_decisions = Column(Boolean, default=False)
    can_settle = Column(Boolean, default=False)
    can_incur_costs = Column(Boolean, default=False)

    created_at = Column(DateTime, default=func.now())

    # Relationships
    matter = relationship("Matter", back_populates="attorneys")
    attorney = relationship("FirmUser", back_populates="matters_as_attorney")

    __table_args__ = (
        Index("ix_matter_attorneys_matter_id", "matter_id"),
        Index("ix_matter_attorneys_attorney_id", "attorney_id"),
        UniqueConstraint("matter_id", "attorney_id", name="unique_matter_attorney"),
    )


class TimeEntry(Base):
    """Time tracking for billable and non-billable work."""

    __tablename__ = "time_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    matter_id = Column(UUID(as_uuid=True), ForeignKey("matters.id"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"), nullable=False)

    # Time details
    entry_date = Column(Date, nullable=False)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    hours = Column(DECIMAL(4, 2), nullable=False)  # Total hours worked

    # Billing information
    hourly_rate = Column(DECIMAL(8, 2), nullable=False)
    is_billable = Column(Boolean, default=True)
    billed_amount = Column(DECIMAL(10, 2))

    # Work description
    description = Column(Text, nullable=False)
    task_category = Column(String(100))  # Research, Drafting, Court Time, etc.

    # Approval workflow
    is_approved = Column(Boolean, default=False)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    approved_date = Column(DateTime)

    # Invoicing
    invoice_id = Column(UUID(as_uuid=True))  # Link to invoicing system
    is_invoiced = Column(Boolean, default=False)
    invoice_date = Column(Date)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")
    matter = relationship("Matter", back_populates="time_entries")
    user = relationship("FirmUser", back_populates="time_entries")

    __table_args__ = (
        Index("ix_time_entries_matter_date", "matter_id", "entry_date"),
        Index("ix_time_entries_user_date", "user_id", "entry_date"),
        Index("ix_time_entries_firm_billable", "firm_id", "is_billable", "entry_date"),
        Index("ix_time_entries_invoice_status", "is_invoiced", "invoice_date"),
        CheckConstraint("hours > 0 AND hours <= 24", name="valid_hours"),
        CheckConstraint("hourly_rate >= 0", name="valid_rate"),
    )


class Document(Base):
    """Document management with privilege classifications and ethical walls."""

    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    matter_id = Column(UUID(as_uuid=True), ForeignKey("matters.id"))
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"))

    # Document identification
    name = Column(String(255), nullable=False)
    description = Column(Text)
    document_type = Column(String(100))  # Contract, Pleading, Discovery, etc.

    # File information
    file_path = Column(String(500))
    file_size = Column(Integer)  # In bytes
    file_extension = Column(String(10))
    mime_type = Column(String(100))
    checksum = Column(String(64))  # For integrity verification

    # Privilege and security classification
    privilege_level = Column(
        ENUM(DocumentPrivilege),
        nullable=False,
        default=DocumentPrivilege.CONFIDENTIAL,
    )
    is_work_product = Column(Boolean, default=False)
    ethical_wall_restricted = Column(Boolean, default=False)

    # Access control
    restricted_users = Column(ARRAY(UUID(as_uuid=True)))  # Specific user access
    allowed_roles = Column(ARRAY(ENUM(UserRole)))  # Role-based access

    # Document lifecycle
    version = Column(String(20), default="1.0")
    is_final = Column(Boolean, default=False)
    retention_date = Column(Date)  # When document can be destroyed

    # Metadata
    created_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"), nullable=False)
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    approved_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))

    # Important dates
    document_date = Column(Date)  # Date of the document itself
    received_date = Column(Date)
    served_date = Column(Date)
    deadline_date = Column(Date)

    # External references
    court_filing_number = Column(String(100))
    exhibit_number = Column(String(20))

    # Tags and categorization
    tags = Column(ARRAY(String(50)))
    practice_area = Column(ENUM(PracticeArea))

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")
    matter = relationship("Matter", back_populates="documents")
    client = relationship("Client")
    created_by_user = relationship("FirmUser", back_populates="documents_created")

    __table_args__ = (
        Index("ix_documents_matter_id", "matter_id"),
        Index("ix_documents_privilege_level", "privilege_level"),
        Index("ix_documents_retention_date", "retention_date"),
        Index("ix_documents_tags", "tags", postgresql_using="gin"),
        Index("ix_documents_firm_type", "firm_id", "document_type"),
    )


class LegalCampaign(Base):
    """Marketing campaigns specifically for law firms with legal industry metrics."""

    __tablename__ = "legal_campaigns"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Campaign identification
    name = Column(String(255), nullable=False)
    description = Column(Text)
    campaign_type = Column(String(50), nullable=False)  # PPC, SEO, Social, etc.

    # Targeting
    practice_areas = Column(ARRAY(ENUM(PracticeArea)), nullable=False)
    target_locations = Column(ARRAY(String(100)))  # Geographic targeting
    target_demographics = Column(JSON)

    # Campaign settings
    status = Column(String(20), default="draft")  # draft, active, paused, completed
    start_date = Column(Date)
    end_date = Column(Date)

    # Budget and spend
    total_budget = Column(DECIMAL(12, 2))
    daily_budget = Column(DECIMAL(10, 2))
    spent_amount = Column(DECIMAL(12, 2), default=0)

    # Performance metrics
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    leads_generated = Column(Integer, default=0)
    consultations_scheduled = Column(Integer, default=0)
    clients_retained = Column(Integer, default=0)

    # Legal-specific metrics
    cases_signed = Column(Integer, default=0)
    total_case_value = Column(DECIMAL(15, 2), default=0)
    average_case_value = Column(DECIMAL(12, 2), default=0)
    cost_per_case = Column(DECIMAL(10, 2))

    # Attribution and tracking
    utm_parameters = Column(JSON)  # UTM tracking codes
    tracking_phone = Column(String(20))  # Call tracking number
    landing_page_url = Column(String(500))

    # Platform-specific data
    google_ads_campaign_id = Column(String(50))
    facebook_campaign_id = Column(String(50))
    platform_data = Column(JSON)  # Platform-specific metrics and settings

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm", back_populates="campaigns")
    leads = relationship("Client", back_populates="campaign")
    matters = relationship("Matter", back_populates="campaign")

    __table_args__ = (
        Index("ix_legal_campaigns_firm_status", "firm_id", "status"),
        Index(
            "ix_legal_campaigns_practice_areas",
            "practice_areas",
            postgresql_using="gin",
        ),
        Index("ix_legal_campaigns_dates", "start_date", "end_date"),
        CheckConstraint("total_budget >= 0", name="valid_total_budget"),
        CheckConstraint("daily_budget >= 0", name="valid_daily_budget"),
    )

    @property
    def roi(self) -> float | None:
        """Calculate return on investment"""
        if self.spent_amount and self.spent_amount > 0 and self.total_case_value:
            return float(self.total_case_value / self.spent_amount)
        return None

    @property
    def conversion_rate(self) -> float | None:
        """Calculate lead to client conversion rate"""
        if self.leads_generated and self.leads_generated > 0:
            return float(self.clients_retained / self.leads_generated * 100)
        return None


# Association tables and supporting models
class ConflictCheck(Base):
    """Conflict of interest checking and tracking."""

    __tablename__ = "conflict_checks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    matter_id = Column(UUID(as_uuid=True), ForeignKey("matters.id"))
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"))

    # Conflict check details
    check_type = Column(String(50), nullable=False)  # new_client, new_matter, periodic
    performed_by = Column(
        UUID(as_uuid=True),
        ForeignKey("firm_users.id"),
        nullable=False,
    )
    check_date = Column(DateTime, default=func.now())

    # Search criteria
    search_terms = Column(ARRAY(String(255)))
    opposing_parties = Column(ARRAY(String(255)))
    related_entities = Column(ARRAY(String(255)))

    # Results
    conflicts_found = Column(Boolean, default=False)
    potential_conflicts = Column(JSON)  # Details of potential conflicts
    resolution_notes = Column(Text)

    # Approval status
    status = Column(String(20), default="pending")  # pending, approved, rejected
    approved_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    approval_date = Column(DateTime)
    waiver_obtained = Column(Boolean, default=False)

    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        Index("ix_conflict_checks_firm_date", "firm_id", "check_date"),
        Index("ix_conflict_checks_matter_id", "matter_id"),
        Index("ix_conflict_checks_status", "status"),
        Index(
            "ix_conflict_checks_search_terms",
            "search_terms",
            postgresql_using="gin",
        ),
    )


class EthicalWall(Base):
    """Ethical wall/Chinese wall implementation for conflict management."""

    __tablename__ = "ethical_walls"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    name = Column(String(255), nullable=False)
    description = Column(Text)
    reason = Column(Text, nullable=False)  # Reason for the ethical wall

    # Matters and clients affected
    affected_matters = Column(ARRAY(UUID(as_uuid=True)))
    affected_clients = Column(ARRAY(UUID(as_uuid=True)))

    # Users restricted from accessing
    restricted_users = Column(ARRAY(UUID(as_uuid=True)), nullable=False)
    wall_administrators = Column(ARRAY(UUID(as_uuid=True)), nullable=False)

    # Wall status
    is_active = Column(Boolean, default=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date)  # Can be indefinite

    # Monitoring and compliance
    breach_monitoring_enabled = Column(Boolean, default=True)
    access_log_retention_days = Column(Integer, default=2555)  # 7 years

    created_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"), nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_ethical_walls_firm_active", "firm_id", "is_active"),
        Index(
            "ix_ethical_walls_restricted_users",
            "restricted_users",
            postgresql_using="gin",
        ),
        Index(
            "ix_ethical_walls_affected_matters",
            "affected_matters",
            postgresql_using="gin",
        ),
    )


class ComplianceLog(Base):
    """Compliance and audit logging for regulatory requirements."""

    __tablename__ = "compliance_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Log details
    event_type = Column(
        String(100),
        nullable=False,
    )  # access, modification, deletion, etc.
    entity_type = Column(String(50), nullable=False)  # client, matter, document, etc.
    entity_id = Column(UUID(as_uuid=True))

    # User and action
    user_id = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    user_ip_address = Column(String(45))  # IPv6 compatible
    user_agent = Column(String(500))

    # Event details
    action_performed = Column(String(255), nullable=False)
    before_values = Column(JSON)  # Data before change
    after_values = Column(JSON)  # Data after change

    # Context
    session_id = Column(String(255))
    request_id = Column(String(255))

    # Compliance flags
    requires_retention = Column(Boolean, default=True)
    retention_until = Column(Date)
    is_sensitive = Column(Boolean, default=False)

    timestamp = Column(DateTime, default=func.now())

    __table_args__ = (
        Index("ix_compliance_logs_firm_timestamp", "firm_id", "timestamp"),
        Index("ix_compliance_logs_user_timestamp", "user_id", "timestamp"),
        Index("ix_compliance_logs_entity", "entity_type", "entity_id"),
        Index("ix_compliance_logs_event_type", "event_type"),
        Index("ix_compliance_logs_retention", "retention_until"),
    )


# Database indexes for optimization
def create_performance_indexes(bind):
    """Create additional performance indexes."""
    indexes = [
        # Multi-column indexes for common queries
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_matters_performance ON matters (firm_id, status, practice_area, opened_date DESC)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clients_conversion ON clients (firm_id, lead_source, lead_created_date, campaign_id)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_time_entries_billing ON time_entries (matter_id, is_billable, entry_date DESC)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_documents_security ON documents (firm_id, privilege_level, ethical_wall_restricted)",
        # Full-text search indexes
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clients_search ON clients USING gin(to_tsvector('english', coalesce(first_name,'') || ' ' || coalesce(last_name,'') || ' ' || coalesce(business_name,'')))",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_matters_search ON matters USING gin(to_tsvector('english', matter_name || ' ' || coalesce(description,'')))",
        # Partial indexes for active records
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_active_matters ON matters (firm_id, practice_area) WHERE status IN ('active', 'pending')",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_active_clients ON clients (firm_id, client_type) WHERE is_active = true",
        # Campaign performance indexes
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_campaign_performance ON legal_campaigns (firm_id, status, start_date DESC) WHERE status = 'active'",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_campaign_roi ON legal_campaigns (firm_id, total_case_value DESC) WHERE total_case_value IS NOT NULL",
    ]

    for index_sql in indexes:
        try:
            bind.execute(index_sql)
        except Exception as e:
            print(f"Warning: Could not create index: {e}")
