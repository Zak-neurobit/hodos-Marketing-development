"""Enterprise Sales Models for HODOS Platform.

Comprehensive B2B sales system models for law firm acquisition and management:
- Lead qualification and scoring
- Sales pipeline management
- Customer onboarding workflows
- Account management and expansion
- Revenue forecasting and optimization

Designed to scale from Phase 2 (25 law firms) to Phase 3 (100+ law firms).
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
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    CheckConstraint,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, ENUM, UUID
from sqlalchemy.orm import relationship, validates

from core.database import Base


class LeadStatus(str, Enum):
    """Lead qualification status."""
    NEW = "new"
    QUALIFIED = "qualified"
    DEMO_SCHEDULED = "demo_scheduled"
    PROPOSAL_SENT = "proposal_sent"
    NEGOTIATING = "negotiating"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"
    NURTURING = "nurturing"


class SalesStage(str, Enum):
    """B2B sales pipeline stages."""
    PROSPECTING = "prospecting"
    DISCOVERY = "discovery"
    QUALIFICATION = "qualification"
    DEMO = "demo"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSING = "closing"
    ONBOARDING = "onboarding"
    ACTIVE = "active"


class OnboardingStatus(str, Enum):
    """Customer onboarding status."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLIANCE_SETUP = "compliance_setup"
    SYSTEM_INTEGRATION = "system_integration"
    TRAINING = "training"
    TESTING = "testing"
    GO_LIVE = "go_live"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class AccountTier(str, Enum):
    """Enterprise account tiers."""
    STARTER = "starter"      # Solo/small firms
    PROFESSIONAL = "professional"  # Medium firms
    ENTERPRISE = "enterprise"      # Large firms
    ENTERPRISE_PLUS = "enterprise_plus"  # Enterprise+ firms


class RenewalRisk(str, Enum):
    """Account renewal risk levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ContractType(str, Enum):
    """Contract types."""
    MONTHLY = "monthly"
    ANNUAL = "annual"
    MULTI_YEAR = "multi_year"
    CUSTOM = "custom"


class LeadQualification(Base):
    """Lead qualification and scoring system."""
    
    __tablename__ = "lead_qualifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Lead information
    company_name = Column(String(255), nullable=False)
    website = Column(String(255))
    industry = Column(String(100), default="Legal Services")
    
    # Contact information
    primary_contact_name = Column(String(255), nullable=False)
    primary_contact_email = Column(String(255), nullable=False, index=True)
    primary_contact_phone = Column(String(20))
    primary_contact_title = Column(String(100))
    
    # Firm characteristics
    firm_size = Column(String(20), nullable=False)  # solo, small, medium, large, enterprise
    attorney_count = Column(Integer)
    practice_areas = Column(ARRAY(String(50)))
    annual_revenue = Column(DECIMAL(12, 2))
    current_marketing_spend = Column(DECIMAL(10, 2))
    
    # Geographic information
    primary_location_city = Column(String(100))
    primary_location_state = Column(String(50))
    service_areas = Column(ARRAY(String(100)))
    
    # Technology profile
    current_practice_management = Column(String(100))  # Clio, MyCase, etc.
    current_marketing_tools = Column(ARRAY(String(100)))
    tech_sophistication = Column(Integer)  # 1-10 scale
    
    # Lead scoring
    lead_score = Column(Integer, default=0)  # 0-100 scale
    qualification_status = Column(ENUM(LeadStatus), default=LeadStatus.NEW)
    
    # Scoring factors
    budget_qualified = Column(Boolean, default=False)
    authority_identified = Column(Boolean, default=False)
    need_confirmed = Column(Boolean, default=False)
    timeline_defined = Column(Boolean, default=False)
    
    # Lead source and attribution
    lead_source = Column(String(100))
    utm_source = Column(String(100))
    utm_medium = Column(String(100))
    utm_campaign = Column(String(100))
    referral_source = Column(String(255))
    
    # AI insights
    ai_qualification_notes = Column(Text)
    predicted_close_probability = Column(DECIMAL(5, 2))  # 0-100%
    predicted_deal_size = Column(DECIMAL(10, 2))
    predicted_close_date = Column(Date)
    
    # Qualification notes
    pain_points = Column(Text)
    current_challenges = Column(Text)
    decision_criteria = Column(Text)
    competition = Column(String(255))
    
    # Tracking
    assigned_sales_rep = Column(String(255))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    qualified_at = Column(DateTime)
    last_contact_date = Column(DateTime)
    next_followup_date = Column(DateTime)
    
    # Relationships
    sales_opportunities = relationship(
        "SalesOpportunity",
        back_populates="lead_qualification",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_lead_qual_score", "lead_score", "qualification_status"),
        Index("ix_lead_qual_source", "lead_source", "created_at"),
        Index("ix_lead_qual_rep", "assigned_sales_rep", "qualification_status"),
        Index("ix_lead_qual_followup", "next_followup_date"),
        CheckConstraint("lead_score >= 0 AND lead_score <= 100", name="valid_lead_score"),
        CheckConstraint("predicted_close_probability >= 0 AND predicted_close_probability <= 100", name="valid_close_probability"),
    )
    
    @property
    def bant_score(self) -> int:
        """Calculate BANT (Budget, Authority, Need, Timeline) score."""
        score = 0
        if self.budget_qualified:
            score += 25
        if self.authority_identified:
            score += 25
        if self.need_confirmed:
            score += 25
        if self.timeline_defined:
            score += 25
        return score


class SalesOpportunity(Base):
    """B2B sales pipeline opportunity tracking."""
    
    __tablename__ = "sales_opportunities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    opportunity_name = Column(String(255), nullable=False)
    
    # Relationship to lead
    lead_qualification_id = Column(
        UUID(as_uuid=True),
        ForeignKey("lead_qualifications.id"),
        nullable=False
    )
    
    # Opportunity details
    sales_stage = Column(ENUM(SalesStage), default=SalesStage.PROSPECTING)
    deal_size = Column(DECIMAL(10, 2), nullable=False)
    annual_contract_value = Column(DECIMAL(10, 2))
    contract_length_months = Column(Integer, default=12)
    close_probability = Column(DECIMAL(5, 2))  # 0-100%
    
    # Timeline
    expected_close_date = Column(Date)
    actual_close_date = Column(Date)
    sales_cycle_start = Column(Date, default=func.current_date())
    
    # Account tier and pricing
    proposed_tier = Column(ENUM(AccountTier), default=AccountTier.PROFESSIONAL)
    monthly_recurring_revenue = Column(DECIMAL(8, 2))
    setup_fee = Column(DECIMAL(8, 2), default=0)
    discount_percentage = Column(DECIMAL(5, 2), default=0)
    
    # Competition and positioning
    competitors = Column(ARRAY(String(100)))
    competitive_differentiators = Column(Text)
    key_decision_factors = Column(Text)
    
    # Demo and proposal tracking
    demo_completed = Column(Boolean, default=False)
    demo_date = Column(DateTime)
    demo_feedback = Column(Text)
    proposal_sent = Column(Boolean, default=False)
    proposal_sent_date = Column(DateTime)
    proposal_value = Column(DECIMAL(10, 2))
    
    # Contract and legal
    contract_sent = Column(Boolean, default=False)
    contract_signed = Column(Boolean, default=False)
    legal_review_required = Column(Boolean, default=False)
    security_review_required = Column(Boolean, default=False)
    
    # Sales team
    assigned_sales_rep = Column(String(255), nullable=False)
    sales_engineer = Column(String(255))
    account_executive = Column(String(255))
    
    # Activity tracking
    next_activity = Column(String(255))
    next_activity_date = Column(DateTime)
    last_activity_date = Column(DateTime)
    
    # Loss analysis (if applicable)
    loss_reason = Column(String(255))
    loss_notes = Column(Text)
    competitor_won = Column(String(100))
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    lead_qualification = relationship("LeadQualification", back_populates="sales_opportunities")
    onboarding = relationship(
        "CustomerOnboarding",
        back_populates="sales_opportunity",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_sales_opp_stage", "sales_stage", "expected_close_date"),
        Index("ix_sales_opp_rep", "assigned_sales_rep", "sales_stage"),
        Index("ix_sales_opp_value", "deal_size", "close_probability"),
        Index("ix_sales_opp_tier", "proposed_tier", "sales_stage"),
        CheckConstraint("close_probability >= 0 AND close_probability <= 100", name="valid_probability"),
        CheckConstraint("discount_percentage >= 0 AND discount_percentage <= 100", name="valid_discount"),
        CheckConstraint("contract_length_months > 0", name="valid_contract_length"),
    )
    
    @property
    def weighted_value(self) -> float:
        """Calculate probability-weighted deal value."""
        return float(self.deal_size * (self.close_probability or 0) / 100)
    
    @property
    def days_in_stage(self) -> int:
        """Calculate days in current stage."""
        return (datetime.now().date() - self.sales_cycle_start).days


class CustomerOnboarding(Base):
    """60-day customer onboarding workflow."""
    
    __tablename__ = "customer_onboardings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Relationship to sales opportunity
    sales_opportunity_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sales_opportunities.id"),
        nullable=False
    )
    
    # Onboarding status
    onboarding_status = Column(ENUM(OnboardingStatus), default=OnboardingStatus.NOT_STARTED)
    start_date = Column(Date)
    target_completion_date = Column(Date)
    actual_completion_date = Column(Date)
    
    # Team assignments
    customer_success_manager = Column(String(255), nullable=False)
    technical_specialist = Column(String(255))
    implementation_consultant = Column(String(255))
    
    # Client information
    client_firm_id = Column(UUID(as_uuid=True))  # Links to LawFirm after creation
    primary_contact_name = Column(String(255))
    primary_contact_email = Column(String(255))
    technical_contact_name = Column(String(255))
    technical_contact_email = Column(String(255))
    
    # Onboarding milestones (60-day workflow)
    kickoff_completed = Column(Boolean, default=False)
    kickoff_date = Column(Date)
    
    compliance_setup_completed = Column(Boolean, default=False)
    compliance_setup_date = Column(Date)
    state_compliance_configured = Column(ARRAY(String(2)))  # State codes
    
    system_integration_completed = Column(Boolean, default=False)
    system_integration_date = Column(Date)
    practice_management_integrated = Column(Boolean, default=False)
    payment_processing_integrated = Column(Boolean, default=False)
    accounting_integrated = Column(Boolean, default=False)
    
    training_completed = Column(Boolean, default=False)
    training_date = Column(Date)
    admin_training_completed = Column(Boolean, default=False)
    user_training_completed = Column(Boolean, default=False)
    
    testing_completed = Column(Boolean, default=False)
    testing_date = Column(Date)
    uat_signoff = Column(Boolean, default=False)
    
    go_live_completed = Column(Boolean, default=False)
    go_live_date = Column(Date)
    
    # Configuration details
    configured_practice_areas = Column(ARRAY(String(50)))
    configured_locations = Column(ARRAY(String(100)))
    initial_campaign_setup = Column(Boolean, default=False)
    
    # Success metrics
    first_lead_generated_date = Column(Date)
    first_case_signed_date = Column(Date)
    onboarding_satisfaction_score = Column(Integer)  # 1-10
    
    # Issues tracking
    blockers = Column(Text)
    open_issues = Column(Text)
    escalated_issues = Column(Text)
    
    # Progress tracking
    overall_completion_percentage = Column(Integer, default=0)
    days_behind_schedule = Column(Integer, default=0)
    
    # Notes
    onboarding_notes = Column(Text)
    client_feedback = Column(Text)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    sales_opportunity = relationship("SalesOpportunity", back_populates="onboarding")
    
    __table_args__ = (
        Index("ix_onboarding_status", "onboarding_status", "target_completion_date"),
        Index("ix_onboarding_csm", "customer_success_manager", "onboarding_status"),
        Index("ix_onboarding_dates", "start_date", "target_completion_date"),
        CheckConstraint("overall_completion_percentage >= 0 AND overall_completion_percentage <= 100", name="valid_completion"),
        CheckConstraint("onboarding_satisfaction_score >= 1 AND onboarding_satisfaction_score <= 10", name="valid_satisfaction"),
    )
    
    @property
    def days_since_start(self) -> int:
        """Calculate days since onboarding started."""
        if not self.start_date:
            return 0
        return (datetime.now().date() - self.start_date).days
    
    @property
    def is_on_track(self) -> bool:
        """Check if onboarding is on track."""
        return self.days_behind_schedule <= 3  # Allow 3-day buffer


class EnterpriseAccount(Base):
    """Enterprise account management and tracking."""
    
    __tablename__ = "enterprise_accounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Account identification
    account_name = Column(String(255), nullable=False)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"))
    
    # Account details
    account_tier = Column(ENUM(AccountTier), nullable=False)
    contract_type = Column(ENUM(ContractType), default=ContractType.ANNUAL)
    
    # Contract information
    contract_start_date = Column(Date, nullable=False)
    contract_end_date = Column(Date, nullable=False)
    auto_renewal = Column(Boolean, default=True)
    
    # Financial information
    monthly_recurring_revenue = Column(DECIMAL(10, 2), nullable=False)
    annual_contract_value = Column(DECIMAL(12, 2), nullable=False)
    total_contract_value = Column(DECIMAL(12, 2))
    setup_fee_paid = Column(DECIMAL(8, 2), default=0)
    
    # Account management
    account_manager = Column(String(255), nullable=False)
    customer_success_manager = Column(String(255))
    technical_account_manager = Column(String(255))
    
    # Health and engagement
    account_health_score = Column(Integer)  # 1-100
    engagement_level = Column(String(20))  # low, medium, high, champion
    last_business_review = Column(Date)
    next_business_review = Column(Date)
    
    # Renewal prediction
    renewal_probability = Column(DECIMAL(5, 2))  # 0-100%
    renewal_risk = Column(ENUM(RenewalRisk), default=RenewalRisk.LOW)
    renewal_notes = Column(Text)
    
    # Expansion tracking
    expansion_opportunities = Column(Text)
    upsell_potential = Column(DECIMAL(10, 2))
    cross_sell_potential = Column(Text)
    
    # Support and satisfaction
    support_tickets_last_90_days = Column(Integer, default=0)
    nps_score = Column(Integer)  # Net Promoter Score
    satisfaction_score = Column(Integer)  # 1-10
    
    # Usage and performance metrics
    monthly_leads_generated = Column(Integer, default=0)
    monthly_cases_signed = Column(Integer, default=0)
    client_roi_percentage = Column(DECIMAL(8, 2))
    
    # Risk factors
    payment_issues = Column(Boolean, default=False)
    contract_disputes = Column(Boolean, default=False)
    key_contact_turnover = Column(Boolean, default=False)
    usage_decline = Column(Boolean, default=False)
    
    # Strategic information
    strategic_importance = Column(String(20))  # low, medium, high, critical
    reference_potential = Column(Boolean, default=False)
    case_study_potential = Column(Boolean, default=False)
    
    # Notes and communication
    account_notes = Column(Text)
    recent_communication = Column(Text)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("ix_enterprise_account_tier", "account_tier", "account_health_score"),
        Index("ix_enterprise_account_renewal", "contract_end_date", "renewal_risk"),
        Index("ix_enterprise_account_manager", "account_manager", "account_tier"),
        Index("ix_enterprise_account_health", "account_health_score", "engagement_level"),
        CheckConstraint("account_health_score >= 1 AND account_health_score <= 100", name="valid_health_score"),
        CheckConstraint("renewal_probability >= 0 AND renewal_probability <= 100", name="valid_renewal_probability"),
        CheckConstraint("nps_score >= -100 AND nps_score <= 100", name="valid_nps_score"),
        CheckConstraint("satisfaction_score >= 1 AND satisfaction_score <= 10", name="valid_satisfaction_score"),
        UniqueConstraint("law_firm_id", name="unique_law_firm_account"),
    )
    
    @property
    def days_to_renewal(self) -> int:
        """Calculate days until contract renewal."""
        return (self.contract_end_date - datetime.now().date()).days
    
    @property
    def monthly_retention_rate(self) -> float:
        """Calculate implied monthly retention rate."""
        if not self.renewal_probability:
            return 0.0
        # Convert annual renewal probability to monthly retention
        annual_renewal = float(self.renewal_probability) / 100
        return annual_renewal ** (1/12)


class SalesQuota(Base):
    """Sales team quota and performance tracking."""
    
    __tablename__ = "sales_quotas"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    sales_rep = Column(String(255), nullable=False)
    quota_period = Column(String(20), nullable=False)  # Q1-2024, 2024, etc.
    
    # Quota targets
    revenue_quota = Column(DECIMAL(12, 2), nullable=False)
    deals_quota = Column(Integer, nullable=False)
    new_logo_quota = Column(Integer)  # New customers
    expansion_quota = Column(DECIMAL(10, 2))  # Expansion revenue
    
    # Actual performance
    revenue_achieved = Column(DECIMAL(12, 2), default=0)
    deals_closed = Column(Integer, default=0)
    new_logos_acquired = Column(Integer, default=0)
    expansion_revenue = Column(DECIMAL(10, 2), default=0)
    
    # Activity metrics
    calls_made = Column(Integer, default=0)
    demos_delivered = Column(Integer, default=0)
    proposals_sent = Column(Integer, default=0)
    
    # Performance calculations
    revenue_attainment = Column(DECIMAL(5, 2))  # Percentage of quota achieved
    deals_attainment = Column(DECIMAL(5, 2))
    
    # Commission and incentives
    base_commission_rate = Column(DECIMAL(5, 2))  # Percentage
    accelerator_rate = Column(DECIMAL(5, 2))  # Above 100% quota
    commission_earned = Column(DECIMAL(10, 2))
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("ix_sales_quota_rep", "sales_rep", "quota_period"),
        Index("ix_sales_quota_attainment", "revenue_attainment", "deals_attainment"),
        UniqueConstraint("sales_rep", "quota_period", name="unique_rep_period"),
        CheckConstraint("revenue_attainment >= 0", name="valid_revenue_attainment"),
        CheckConstraint("deals_attainment >= 0", name="valid_deals_attainment"),
    )


class RevenueForecasting(Base):
    """Enterprise sales revenue forecasting."""
    
    __tablename__ = "revenue_forecasting"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    forecast_period = Column(String(20), nullable=False)  # Q1-2024, 2024, etc.
    forecast_date = Column(Date, default=func.current_date())
    
    # Pipeline forecasting
    total_pipeline_value = Column(DECIMAL(15, 2))
    weighted_pipeline = Column(DECIMAL(15, 2))
    committed_forecast = Column(DECIMAL(15, 2))
    best_case_forecast = Column(DECIMAL(15, 2))
    worst_case_forecast = Column(DECIMAL(15, 2))
    
    # Segmentation
    new_business_forecast = Column(DECIMAL(12, 2))
    expansion_forecast = Column(DECIMAL(12, 2))
    renewal_forecast = Column(DECIMAL(12, 2))
    
    # Confidence and accuracy
    forecast_confidence = Column(DECIMAL(5, 2))  # 0-100%
    historical_accuracy = Column(DECIMAL(5, 2))  # Based on past forecasts
    
    # Market factors
    market_conditions_adjustment = Column(DECIMAL(5, 2))  # +/- percentage
    seasonality_adjustment = Column(DECIMAL(5, 2))
    competitive_impact = Column(DECIMAL(5, 2))
    
    # Key assumptions
    assumptions = Column(Text)
    risk_factors = Column(Text)
    upside_opportunities = Column(Text)
    
    # AI predictions
    ai_predicted_revenue = Column(DECIMAL(15, 2))
    ai_confidence_score = Column(DECIMAL(5, 2))
    ai_model_version = Column(String(50))
    
    created_by = Column(String(255))
    created_at = Column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("ix_revenue_forecast_period", "forecast_period", "forecast_date"),
        Index("ix_revenue_forecast_confidence", "forecast_confidence", "forecast_period"),
        CheckConstraint("forecast_confidence >= 0 AND forecast_confidence <= 100", name="valid_forecast_confidence"),
        CheckConstraint("ai_confidence_score >= 0 AND ai_confidence_score <= 100", name="valid_ai_confidence"),
        UniqueConstraint("forecast_period", "forecast_date", name="unique_period_date"),
    )