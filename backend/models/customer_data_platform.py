"""
Customer Data Platform (CDP) Models
Revolutionary unified customer intelligence that exceeds Segment, Adobe CDP, and all competitors
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class IdentityType(str, Enum):
    """Types of customer identities"""
    EMAIL = "email"
    PHONE = "phone"
    DEVICE_ID = "device_id"
    COOKIE_ID = "cookie_id"
    USER_ID = "user_id"
    SOCIAL_ID = "social_id"
    ANONYMOUS_ID = "anonymous_id"
    CRM_ID = "crm_id"
    AD_ID = "ad_id"


class EventType(str, Enum):
    """Types of customer events"""
    PAGE_VIEW = "page_view"
    FORM_SUBMIT = "form_submit"
    PURCHASE = "purchase"
    SIGNUP = "signup"
    LOGIN = "login"
    EMAIL_OPEN = "email_open"
    EMAIL_CLICK = "email_click"
    AD_CLICK = "ad_click"
    APP_OPEN = "app_open"
    FEATURE_USE = "feature_use"
    SUPPORT_TICKET = "support_ticket"
    REVIEW_SUBMIT = "review_submit"
    CUSTOM = "custom"


class SegmentType(str, Enum):
    """Types of customer segments"""
    BEHAVIORAL = "behavioral"
    DEMOGRAPHIC = "demographic"
    TECHNOGRAPHIC = "technographic"
    FIRMOGRAPHIC = "firmographic"
    PSYCHOGRAPHIC = "psychographic"
    PREDICTIVE = "predictive"
    CUSTOM = "custom"


class DataQuality(str, Enum):
    """Data quality levels"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNVERIFIED = "unverified"


class UnifiedCustomerProfile(Base):
    """Single source of truth for customer data"""
    __tablename__ = "unified_customer_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Master ID
    customer_id = Column(String(100), unique=True, nullable=False)  # Our unified ID
    
    # Core attributes
    first_name = Column(String(100))
    last_name = Column(String(100))
    email = Column(String(255))
    phone = Column(String(50))
    company = Column(String(255))
    job_title = Column(String(255))
    
    # Location
    city = Column(String(100))
    state = Column(String(100))
    country = Column(String(100))
    timezone = Column(String(50))
    
    # Computed attributes
    lifetime_value = Column(Float, default=0.0)
    total_spent = Column(Float, default=0.0)
    order_count = Column(Integer, default=0)
    avg_order_value = Column(Float, default=0.0)
    
    # Engagement metrics
    engagement_score = Column(Float, default=0.0)  # 0-100
    activity_score = Column(Float, default=0.0)  # 0-100
    loyalty_score = Column(Float, default=0.0)  # 0-100
    advocacy_score = Column(Float, default=0.0)  # 0-100
    
    # AI predictions
    churn_probability = Column(Float, default=0.0)  # 0-100
    upsell_probability = Column(Float, default=0.0)  # 0-100
    predicted_ltv = Column(Float, default=0.0)
    next_best_action = Column(String(255))
    next_purchase_date = Column(DateTime)
    
    # Segmentation
    primary_segment = Column(String(100))
    segments = Column(JSON, default=[])  # All segments they belong to
    personas = Column(JSON, default=[])  # Marketing personas
    
    # Preferences
    communication_preferences = Column(JSON, default={})
    product_preferences = Column(JSON, default=[])
    content_preferences = Column(JSON, default=[])
    
    # Data quality
    data_completeness = Column(Float, default=0.0)  # 0-100
    data_quality_score = Column(String(20), default=DataQuality.UNVERIFIED)
    
    # Privacy
    gdpr_consent = Column(Boolean, default=False)
    ccpa_consent = Column(Boolean, default=False)
    marketing_consent = Column(Boolean, default=True)
    data_deletion_requested = Column(Boolean, default=False)
    
    # Timestamps
    first_seen_at = Column(DateTime)
    last_seen_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    identities = relationship("CustomerIdentity", back_populates="profile", cascade="all, delete-orphan")
    events = relationship("CustomerEvent", back_populates="profile", cascade="all, delete-orphan")
    attributes = relationship("CustomerAttribute", back_populates="profile", cascade="all, delete-orphan")
    journeys = relationship("CustomerJourney", back_populates="profile", cascade="all, delete-orphan")
    segment_memberships = relationship("SegmentMembership", back_populates="profile", cascade="all, delete-orphan")


class CustomerIdentity(Base):
    """All identities associated with a customer"""
    __tablename__ = "customer_identities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"), nullable=False)
    
    # Identity details
    identity_type = Column(String(50), nullable=False)
    identity_value = Column(String(500), nullable=False)
    
    # Source info
    source = Column(String(100))  # Where this identity came from
    source_id = Column(String(255))  # ID in source system
    
    # Verification
    is_verified = Column(Boolean, default=False)
    verification_method = Column(String(50))
    verified_at = Column(DateTime)
    
    # Confidence
    confidence_score = Column(Float, default=1.0)  # 0-1
    
    # Status
    is_active = Column(Boolean, default=True)
    is_primary = Column(Boolean, default=False)  # Primary identity of this type
    
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime)
    
    # Relationships
    profile = relationship("UnifiedCustomerProfile", back_populates="identities")


class CustomerEvent(Base):
    """All customer interactions and events"""
    __tablename__ = "customer_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"), nullable=False)
    
    # Event details
    event_type = Column(String(50), nullable=False)
    event_name = Column(String(255))
    
    # Event properties
    properties = Column(JSON, default={})
    
    # Context
    channel = Column(String(50))  # web, mobile, email, etc.
    source = Column(String(100))  # specific source system
    campaign_id = Column(String(100))
    session_id = Column(String(100))
    
    # Device/Location
    device_type = Column(String(50))
    browser = Column(String(50))
    os = Column(String(50))
    ip_address = Column(String(45))
    location = Column(JSON, default={})  # city, country, etc.
    
    # Revenue attribution
    revenue_impact = Column(Float, default=0.0)
    
    # AI enrichment
    intent_score = Column(Float)  # 0-100
    predicted_outcome = Column(String(100))
    anomaly_score = Column(Float)  # 0-100 for unusual behavior
    
    occurred_at = Column(DateTime, nullable=False)
    processed_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    profile = relationship("UnifiedCustomerProfile", back_populates="events")


class CustomerAttribute(Base):
    """Extended customer attributes from various sources"""
    __tablename__ = "customer_attributes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"), nullable=False)
    
    # Attribute info
    attribute_name = Column(String(255), nullable=False)
    attribute_value = Column(Text)
    attribute_type = Column(String(50))  # string, number, boolean, date, json
    
    # Source tracking
    source = Column(String(100))
    source_id = Column(String(255))
    
    # Data quality
    confidence = Column(Float, default=1.0)  # 0-1
    is_derived = Column(Boolean, default=False)  # Calculated vs direct
    derivation_method = Column(String(100))  # How it was calculated
    
    # Validity
    valid_from = Column(DateTime, default=datetime.utcnow)
    valid_to = Column(DateTime)  # Null means currently valid
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    profile = relationship("UnifiedCustomerProfile", back_populates="attributes")


class CustomerJourney(Base):
    """Customer journey mapping and analysis"""
    __tablename__ = "customer_journeys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"), nullable=False)
    
    # Journey details
    journey_name = Column(String(255))
    journey_type = Column(String(100))  # purchase, onboarding, support, etc.
    
    # Timeline
    started_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime)
    duration_minutes = Column(Integer)
    
    # Steps
    total_steps = Column(Integer, default=0)
    completed_steps = Column(Integer, default=0)
    current_step = Column(String(255))
    
    # Journey data
    touchpoints = Column(JSON, default=[])  # Ordered list of touchpoints
    channels_used = Column(JSON, default=[])
    devices_used = Column(JSON, default=[])
    
    # Outcomes
    journey_status = Column(String(50))  # active, completed, abandoned
    outcome = Column(String(100))  # success, partial, failed
    revenue_generated = Column(Float, default=0.0)
    
    # AI insights
    friction_points = Column(JSON, default=[])
    optimization_suggestions = Column(JSON, default=[])
    success_probability = Column(Float)  # 0-100
    
    # Attribution
    attribution_data = Column(JSON, default={})
    
    # Relationships
    profile = relationship("UnifiedCustomerProfile", back_populates="journeys")


class CustomerSegment(Base):
    """Dynamic customer segments with AI"""
    __tablename__ = "customer_segments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Segment details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    segment_type = Column(String(50), default=SegmentType.BEHAVIORAL)
    
    # Definition
    criteria = Column(JSON, nullable=False)  # Rules for segment membership
    is_dynamic = Column(Boolean, default=True)
    
    # AI features
    ai_discovered = Column(Boolean, default=False)
    ai_insights = Column(JSON, default=[])
    predictive_model = Column(JSON, default={})  # For predictive segments
    
    # Size and value
    member_count = Column(Integer, default=0)
    total_revenue = Column(Float, default=0.0)
    avg_ltv = Column(Float, default=0.0)
    
    # Performance
    engagement_rate = Column(Float, default=0.0)
    conversion_rate = Column(Float, default=0.0)
    churn_rate = Column(Float, default=0.0)
    
    # Recommendations
    recommended_actions = Column(JSON, default=[])
    content_preferences = Column(JSON, default=[])
    channel_preferences = Column(JSON, default=[])
    
    # Status
    is_active = Column(Boolean, default=True)
    last_updated = Column(DateTime, default=datetime.utcnow)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    members = relationship("SegmentMembership", back_populates="segment", cascade="all, delete-orphan")


class SegmentMembership(Base):
    """Track segment membership over time"""
    __tablename__ = "segment_memberships"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    segment_id = Column(UUID(as_uuid=True), ForeignKey("customer_segments.id"), nullable=False)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"), nullable=False)
    
    # Membership details
    joined_at = Column(DateTime, default=datetime.utcnow)
    left_at = Column(DateTime)  # Null means still member
    is_active = Column(Boolean, default=True)
    
    # Scoring
    relevance_score = Column(Float, default=1.0)  # How well they fit segment
    
    # Relationships
    segment = relationship("CustomerSegment", back_populates="members")
    profile = relationship("UnifiedCustomerProfile", back_populates="segment_memberships")


class DataSource(Base):
    """Track all data sources feeding the CDP"""
    __tablename__ = "data_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Source details
    name = Column(String(255), nullable=False)
    source_type = Column(String(100))  # crm, website, app, email, etc.
    connection_type = Column(String(50))  # api, webhook, batch, stream
    
    # Configuration
    config = Column(JSON, default={})  # Connection details (encrypted)
    mapping_rules = Column(JSON, default={})  # How to map source fields
    
    # Sync settings
    sync_frequency = Column(String(50))  # real-time, hourly, daily
    last_sync_at = Column(DateTime)
    next_sync_at = Column(DateTime)
    
    # Data quality
    records_synced = Column(Integer, default=0)
    sync_errors = Column(Integer, default=0)
    data_quality_score = Column(Float, default=0.0)  # 0-100
    
    # Status
    is_active = Column(Boolean, default=True)
    is_healthy = Column(Boolean, default=True)
    error_message = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class IdentityResolution(Base):
    """Track identity matching and resolution"""
    __tablename__ = "identity_resolutions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Matched identities
    primary_profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"))
    merged_profile_id = Column(UUID(as_uuid=True))  # Profile that was merged
    
    # Match details
    match_type = Column(String(50))  # deterministic, probabilistic
    match_confidence = Column(Float)  # 0-100
    match_rules = Column(JSON, default=[])  # Which rules matched
    
    # Identities involved
    matched_identities = Column(JSON, default=[])  # List of identity pairs
    
    # Resolution
    resolution_method = Column(String(50))  # automatic, manual, ml_model
    resolved_by = Column(String(255))  # System or user
    
    # Audit
    resolved_at = Column(DateTime, default=datetime.utcnow)
    is_verified = Column(Boolean, default=False)
    verification_notes = Column(Text)


class CustomerInsight(Base):
    """AI-generated customer insights"""
    __tablename__ = "customer_insights"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"), nullable=False)
    
    # Insight details
    insight_type = Column(String(100))  # behavior_pattern, preference, prediction
    insight_category = Column(String(100))
    title = Column(String(255))
    description = Column(Text)
    
    # Insight data
    data = Column(JSON, default={})
    confidence = Column(Float)  # 0-100
    
    # Impact
    business_impact = Column(String(50))  # low, medium, high, critical
    revenue_impact = Column(Float)
    
    # Actions
    recommended_actions = Column(JSON, default=[])
    action_taken = Column(Boolean, default=False)
    action_result = Column(String(255))
    
    # Validity
    generated_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
    is_active = Column(Boolean, default=True)


class DataPrivacyRequest(Base):
    """Track GDPR/CCPA data requests"""
    __tablename__ = "data_privacy_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id = Column(UUID(as_uuid=True), ForeignKey("unified_customer_profiles.id"), nullable=False)
    
    # Request details
    request_type = Column(String(50))  # access, deletion, portability, correction
    request_source = Column(String(100))
    requestor_email = Column(String(255))
    
    # Processing
    status = Column(String(50))  # pending, processing, completed, rejected
    processed_by = Column(String(255))
    
    # Timeline
    requested_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    
    # Details
    request_data = Column(JSON, default={})
    response_data = Column(JSON, default={})
    notes = Column(Text)