"""
Google Local Services Ads (LSA) Models
Database models for LSA management and monitoring
"""

from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, JSON, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime
import enum

from core.database import Base


class LSAAccount(Base):
    """Google LSA account configuration and settings"""
    __tablename__ = "lsa_accounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)
    platform_account_id = Column(UUID(as_uuid=True), ForeignKey("platform_accounts.id"))
    
    # Business information
    business_name = Column(String(255), nullable=False)
    business_phone = Column(String(50))
    business_address = Column(JSON)  # {street, city, state, zip, country}
    license_info = Column(JSON)  # {license_number, state, expiry_date, type}
    
    # Google LSA identifiers
    google_account_id = Column(String(255), unique=True)
    google_customer_id = Column(String(255))
    
    # Account status
    status = Column(String(50), default="pending_verification")
    verification_status = Column(JSON)  # {background_check, license, insurance}
    is_active = Column(Boolean, default=True)
    
    # Settings
    settings = Column(JSON)  # {auto_refund_enabled, quality_threshold, etc}
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_synced_at = Column(DateTime)
    
    # Relationships
    platform_account = relationship("PlatformAccount")
    practice_areas = relationship("LSAPracticeArea", back_populates="lsa_account")
    call_recordings = relationship("LSACallRecording", back_populates="lsa_account")
    refund_requests = relationship("LSARefundRequest", back_populates="lsa_account")
    budgets = relationship("LSABudget", back_populates="lsa_account")


class LSAPracticeArea(Base):
    """Practice areas configured for LSA account"""
    __tablename__ = "lsa_practice_areas"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lsa_account_id = Column(UUID(as_uuid=True), ForeignKey("lsa_accounts.id"))
    
    # Practice area details
    practice_type = Column(String(100), nullable=False)  # personal_injury, criminal_defense, etc
    is_primary = Column(Boolean, default=False)
    
    # Service areas
    service_areas = Column(JSON)  # [{city, state, zip_codes, radius}]
    excluded_areas = Column(JSON)  # Areas to exclude
    
    # Keywords and targeting
    keywords = Column(JSON)  # List of relevant keywords
    negative_keywords = Column(JSON)  # Keywords to exclude
    
    # Bidding and budget
    bid_modifier = Column(Float, default=1.0)
    max_cost_per_lead = Column(Float)
    target_cost_per_lead = Column(Float)
    
    # Performance metrics
    total_leads = Column(Integer, default=0)
    qualified_leads = Column(Integer, default=0)
    conversion_rate = Column(Float, default=0.0)
    avg_cost_per_lead = Column(Float, default=0.0)
    
    # Status
    status = Column(String(50), default="active")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    lsa_account = relationship("LSAAccount", back_populates="practice_areas")


class LSACallRecording(Base):
    """LSA call recordings and transcripts"""
    __tablename__ = "lsa_call_recordings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lsa_account_id = Column(UUID(as_uuid=True), ForeignKey("lsa_accounts.id"))
    
    # Call details
    google_call_id = Column(String(255), unique=True)
    caller_phone = Column(String(50))
    call_timestamp = Column(DateTime, nullable=False)
    duration_seconds = Column(Integer)
    
    # Recording data
    recording_url = Column(Text)
    transcript = Column(Text)
    transcript_confidence = Column(Float)
    
    # Lead details
    lead_type = Column(String(100))  # From Google
    lead_category = Column(String(100))
    charged_amount = Column(Float)
    
    # Quality analysis
    quality_score = Column(Float)  # 0-1 score
    practice_area_match = Column(Boolean)
    detected_practice_area = Column(String(100))
    is_potential_client = Column(Boolean)
    
    # Analysis results
    analysis_results = Column(JSON)  # {issues, evidence, ai_insights}
    call_quality = Column(String(50))  # good, poor, spam, wrong_area
    
    # Refund status
    refund_requested = Column(Boolean, default=False)
    refund_approved = Column(Boolean, default=False)
    refund_amount = Column(Float)
    
    # Metadata
    metadata = Column(JSON)  # Additional call data from Google
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    analyzed_at = Column(DateTime)
    
    # Relationships
    lsa_account = relationship("LSAAccount", back_populates="call_recordings")
    refund_requests = relationship("LSARefundRequest", back_populates="call_recording")


class LSACallQuality(Base):
    """Call quality metrics and patterns"""
    __tablename__ = "lsa_call_quality"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lsa_account_id = Column(UUID(as_uuid=True), ForeignKey("lsa_accounts.id"))
    
    # Time period
    date = Column(DateTime, nullable=False, index=True)
    period_type = Column(String(20))  # daily, weekly, monthly
    
    # Quality metrics
    total_calls = Column(Integer, default=0)
    quality_calls = Column(Integer, default=0)
    poor_quality_calls = Column(Integer, default=0)
    spam_calls = Column(Integer, default=0)
    wrong_area_calls = Column(Integer, default=0)
    
    # Performance metrics
    avg_quality_score = Column(Float)
    practice_area_match_rate = Column(Float)
    potential_client_rate = Column(Float)
    refund_rate = Column(Float)
    
    # Cost metrics
    total_cost = Column(Float, default=0.0)
    refunded_amount = Column(Float, default=0.0)
    net_cost = Column(Float, default=0.0)
    cost_per_quality_lead = Column(Float)
    
    # Patterns detected
    common_issues = Column(JSON)  # [{issue_type, count, examples}]
    peak_quality_hours = Column(JSON)  # Best performing hours
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LSARefundRequest(Base):
    """LSA refund requests and tracking"""
    __tablename__ = "lsa_refund_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lsa_account_id = Column(UUID(as_uuid=True), ForeignKey("lsa_accounts.id"))
    call_recording_id = Column(UUID(as_uuid=True), ForeignKey("lsa_call_recordings.id"))
    
    # Request details
    google_call_id = Column(String(255))
    google_refund_id = Column(String(255))
    
    # Refund reason
    reason = Column(Text, nullable=False)
    issue_type = Column(String(100))  # wrong_practice_area, spam, not_pnc, etc
    evidence = Column(JSON)  # Supporting evidence
    transcript_excerpt = Column(Text)
    
    # Amounts
    refund_amount = Column(Float, nullable=False)
    
    # Status tracking
    status = Column(String(50), default="pending")  # pending, submitted, approved, denied
    submitted_at = Column(DateTime)
    resolved_at = Column(DateTime)
    
    # Response from Google
    google_response = Column(JSON)
    denial_reason = Column(Text)
    
    # Internal tracking
    is_manual = Column(Boolean, default=False)
    confidence_score = Column(Float)  # How confident we are in the refund
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    lsa_account = relationship("LSAAccount", back_populates="refund_requests")
    call_recording = relationship("LSACallRecording", back_populates="refund_requests")


class LSABudget(Base):
    """LSA budget configuration and tracking"""
    __tablename__ = "lsa_budgets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lsa_account_id = Column(UUID(as_uuid=True), ForeignKey("lsa_accounts.id"))
    
    # Budget settings
    monthly_budget = Column(Float, nullable=False)
    daily_budget = Column(Float)
    practice_area_budgets = Column(JSON)  # {practice_area: budget}
    
    # Optimization settings
    auto_adjust_enabled = Column(Boolean, default=True)
    min_cost_per_lead = Column(Float)
    max_cost_per_lead = Column(Float)
    
    # Performance targets
    performance_targets = Column(JSON)  # {target_leads, target_quality_score, etc}
    
    # Current spend
    current_month_spend = Column(Float, default=0.0)
    current_day_spend = Column(Float, default=0.0)
    
    # Status
    is_active = Column(Boolean, default=True)
    pause_when_exhausted = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    lsa_account = relationship("LSAAccount", back_populates="budgets")