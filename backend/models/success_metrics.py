"""Success Metrics and KPI Tracking Models for HODOS Law Firm Market Domination.

Comprehensive tracking system for Phase 2 (90 days) and Phase 3 (12 months) success metrics:
- Customer acquisition and revenue milestones
- Market penetration and competitive positioning
- Operational excellence and performance indicators
- Risk management and early warning systems
- Strategic forecasting and predictive analytics
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any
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
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, ENUM, UUID
from sqlalchemy.orm import relationship

from core.database import Base


# Enums for success metrics tracking
class MetricCategory(str, Enum):
    CUSTOMER_ACQUISITION = "customer_acquisition"
    REVENUE = "revenue"
    CUSTOMER_SATISFACTION = "customer_satisfaction"
    PLATFORM_PERFORMANCE = "platform_performance"
    LEGAL_COMPLIANCE = "legal_compliance"
    MARKET_PENETRATION = "market_penetration"
    OPERATIONAL_EXCELLENCE = "operational_excellence"
    RISK_MANAGEMENT = "risk_management"
    INNOVATION = "innovation"
    COMPETITIVE_POSITIONING = "competitive_positioning"


class PhaseTarget(str, Enum):
    PHASE_2_90_DAYS = "phase_2_90_days"
    PHASE_3_12_MONTHS = "phase_3_12_months"
    ONGOING = "ongoing"


class MetricStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    ON_TRACK = "on_track"
    AT_RISK = "at_risk"
    BEHIND = "behind"
    ACHIEVED = "achieved"
    EXCEEDED = "exceeded"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class GeographicRegion(str, Enum):
    NORTHEAST = "northeast"
    SOUTHEAST = "southeast"
    MIDWEST = "midwest"
    SOUTHWEST = "southwest"
    WEST = "west"
    NATIONAL = "national"
    INTERNATIONAL = "international"


class CompetitorTier(str, Enum):
    TIER_1_MAJOR = "tier_1_major"  # Major legal tech companies
    TIER_2_REGIONAL = "tier_2_regional"  # Regional competitors
    TIER_3_NICHE = "tier_3_niche"  # Niche/specialty providers
    STARTUP = "startup"
    ENTERPRISE = "enterprise"


# Core Success Metrics Models
class SuccessMetric(Base):
    """Master success metrics definition and tracking."""

    __tablename__ = "success_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Metric identification
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(ENUM(MetricCategory), nullable=False)
    phase_target = Column(ENUM(PhaseTarget), nullable=False)
    
    # Metric configuration
    metric_type = Column(String(50), nullable=False)  # counter, gauge, percentage, currency
    unit = Column(String(50))  # firms, dollars, percentage, etc.
    
    # Target values
    target_value = Column(DECIMAL(15, 2), nullable=False)
    minimum_threshold = Column(DECIMAL(15, 2))  # Warning threshold
    maximum_threshold = Column(DECIMAL(15, 2))  # Upper bound if applicable
    
    # Time boundaries
    start_date = Column(Date, nullable=False)
    target_date = Column(Date, nullable=False)
    
    # Calculation method
    calculation_method = Column(Text)  # SQL query or calculation description
    data_source = Column(String(255))  # Table or API source
    update_frequency = Column(String(50), default="daily")  # daily, weekly, monthly
    
    # Status tracking
    status = Column(ENUM(MetricStatus), default=MetricStatus.NOT_STARTED)
    current_value = Column(DECIMAL(15, 2), default=0)
    achievement_percentage = Column(DECIMAL(5, 2), default=0)
    
    # Metadata
    owner = Column(String(255))  # Person/team responsible
    priority = Column(Integer, default=3)  # 1-5 scale
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    measurements = relationship(
        "MetricMeasurement",
        back_populates="metric",
        cascade="all, delete-orphan",
        order_by="MetricMeasurement.measurement_date.desc()"
    )
    
    milestones = relationship(
        "MetricMilestone",
        back_populates="metric",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_success_metrics_category_phase", "category", "phase_target"),
        Index("ix_success_metrics_status_priority", "status", "priority"),
        Index("ix_success_metrics_target_date", "target_date"),
        CheckConstraint("priority >= 1 AND priority <= 5", name="valid_priority"),
        CheckConstraint("achievement_percentage >= 0", name="valid_achievement"),
    )


class MetricMeasurement(Base):
    """Time-series measurements for success metrics."""

    __tablename__ = "metric_measurements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    metric_id = Column(UUID(as_uuid=True), ForeignKey("success_metrics.id"), nullable=False)
    
    # Measurement data
    measurement_date = Column(Date, nullable=False)
    value = Column(DECIMAL(15, 2), nullable=False)
    target_value_at_date = Column(DECIMAL(15, 2))  # Interpolated target
    
    # Context and attribution
    data_source = Column(String(255))
    collection_method = Column(String(100))  # automated, manual, calculated
    
    # Additional context
    notes = Column(Text)
    metadata = Column(JSON)  # Additional context data
    
    # Quality indicators
    confidence_level = Column(DECIMAL(3, 2), default=1.0)  # 0.0-1.0
    is_estimated = Column(Boolean, default=False)
    is_validated = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=func.now())

    # Relationships
    metric = relationship("SuccessMetric", back_populates="measurements")

    __table_args__ = (
        Index("ix_metric_measurements_metric_date", "metric_id", "measurement_date"),
        Index("ix_metric_measurements_date", "measurement_date"),
        CheckConstraint("confidence_level >= 0 AND confidence_level <= 1", name="valid_confidence"),
    )


class MetricMilestone(Base):
    """Key milestones and checkpoints for success metrics."""

    __tablename__ = "metric_milestones"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    metric_id = Column(UUID(as_uuid=True), ForeignKey("success_metrics.id"), nullable=False)
    
    # Milestone definition
    name = Column(String(255), nullable=False)
    description = Column(Text)
    target_value = Column(DECIMAL(15, 2), nullable=False)
    target_date = Column(Date, nullable=False)
    
    # Achievement tracking
    is_achieved = Column(Boolean, default=False)
    achieved_date = Column(Date)
    achieved_value = Column(DECIMAL(15, 2))
    
    # Celebration and recognition
    reward_amount = Column(DECIMAL(10, 2))
    celebration_notes = Column(Text)
    team_recognition = Column(JSON)
    
    created_at = Column(DateTime, default=func.now())

    # Relationships
    metric = relationship("SuccessMetric", back_populates="milestones")

    __table_args__ = (
        Index("ix_metric_milestones_metric_target", "metric_id", "target_date"),
        Index("ix_metric_milestones_achieved", "is_achieved", "achieved_date"),
    )


# Phase-Specific Success Tracking
class Phase2Metrics(Base):
    """Phase 2 (90 days) specific success metrics tracking."""

    __tablename__ = "phase2_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    measurement_date = Column(Date, nullable=False, default=func.current_date())
    
    # Customer Acquisition (Target: 25 law firms)
    total_law_firms_acquired = Column(Integer, default=0)
    conversion_rate_percentage = Column(DECIMAL(5, 2), default=0)
    average_sales_cycle_days = Column(Integer)
    
    # Revenue (Target: $250K MRR)
    monthly_recurring_revenue = Column(DECIMAL(12, 2), default=0)
    average_revenue_per_firm = Column(DECIMAL(10, 2), default=0)
    revenue_growth_rate = Column(DECIMAL(5, 2), default=0)
    
    # Customer Satisfaction (Target: 95%)
    nps_score = Column(DECIMAL(3, 1))  # -100 to 100
    customer_satisfaction_score = Column(DECIMAL(3, 1))  # 0-5 or 0-10 scale
    churn_rate_percentage = Column(DECIMAL(5, 2), default=0)
    support_ticket_resolution_hours = Column(DECIMAL(6, 2))
    
    # Platform Performance (Target: 99.5% uptime, <200ms response)
    uptime_percentage = Column(DECIMAL(5, 2), default=0)
    average_response_time_ms = Column(Integer)
    error_rate_percentage = Column(DECIMAL(5, 2), default=0)
    
    # Legal Compliance (Target: 100%)
    compliance_score_percentage = Column(DECIMAL(5, 2), default=0)
    active_jurisdictions = Column(Integer, default=0)
    compliance_incidents = Column(Integer, default=0)
    
    # Geographic distribution
    firms_by_region = Column(JSON)  # {region: count}
    top_performing_regions = Column(ARRAY(String(50)))
    
    # Quality indicators
    data_accuracy_percentage = Column(DECIMAL(5, 2), default=100)
    is_validated = Column(Boolean, default=False)
    notes = Column(Text)
    
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        Index("ix_phase2_metrics_date", "measurement_date"),
        Index("ix_phase2_metrics_revenue", "monthly_recurring_revenue"),
        CheckConstraint("total_law_firms_acquired >= 0", name="valid_firm_count"),
        CheckConstraint("monthly_recurring_revenue >= 0", name="valid_mrr"),
        CheckConstraint("uptime_percentage >= 0 AND uptime_percentage <= 100", name="valid_uptime"),
    )


class Phase3Metrics(Base):
    """Phase 3 (12 months) specific success metrics tracking."""

    __tablename__ = "phase3_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    measurement_date = Column(Date, nullable=False, default=func.current_date())
    
    # Market Penetration (Target: 100+ law firms)
    total_law_firms_acquired = Column(Integer, default=0)
    market_share_percentage = Column(DECIMAL(5, 2), default=0)
    geographic_coverage_states = Column(Integer, default=0)
    practice_area_coverage = Column(ARRAY(String(50)))
    
    # Revenue Scale (Target: $1.5M-15M ARR)
    annual_recurring_revenue = Column(DECIMAL(15, 2), default=0)
    revenue_run_rate = Column(DECIMAL(15, 2), default=0)
    year_over_year_growth = Column(DECIMAL(5, 2), default=0)
    
    # Market Position
    industry_ranking = Column(Integer)
    competitive_win_rate = Column(DECIMAL(5, 2))
    market_recognition_score = Column(DECIMAL(3, 1))  # 1-10 scale
    
    # International Expansion
    international_markets = Column(Integer, default=0)
    international_revenue_percentage = Column(DECIMAL(5, 2), default=0)
    cross_border_clients = Column(Integer, default=0)
    
    # Innovation Leadership
    patent_applications = Column(Integer, default=0)
    technology_differentiation_score = Column(DECIMAL(3, 1))
    r_and_d_percentage = Column(DECIMAL(5, 2), default=0)
    
    # Enterprise metrics
    enterprise_clients = Column(Integer, default=0)
    average_contract_value = Column(DECIMAL(12, 2))
    retention_rate_percentage = Column(DECIMAL(5, 2), default=0)
    expansion_revenue_percentage = Column(DECIMAL(5, 2), default=0)
    
    # Market conditions
    market_size_estimate = Column(DECIMAL(15, 2))
    addressable_market_percentage = Column(DECIMAL(5, 2))
    
    # Quality indicators
    data_accuracy_percentage = Column(DECIMAL(5, 2), default=100)
    is_validated = Column(Boolean, default=False)
    notes = Column(Text)
    
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        Index("ix_phase3_metrics_date", "measurement_date"),
        Index("ix_phase3_metrics_arr", "annual_recurring_revenue"),
        Index("ix_phase3_metrics_market_share", "market_share_percentage"),
        CheckConstraint("total_law_firms_acquired >= 0", name="valid_firm_count_p3"),
        CheckConstraint("annual_recurring_revenue >= 0", name="valid_arr"),
        CheckConstraint("market_share_percentage >= 0 AND market_share_percentage <= 100", name="valid_market_share"),
    )


# Business Intelligence and Analytics
class BusinessIntelligenceDashboard(Base):
    """Real-time business intelligence dashboard metrics."""

    __tablename__ = "bi_dashboard_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    measurement_date = Column(Date, nullable=False, default=func.current_date())
    measurement_hour = Column(Integer, nullable=False)  # Hour of day for real-time tracking
    
    # Real-time revenue tracking
    current_mrr = Column(DECIMAL(12, 2), default=0)
    current_arr = Column(DECIMAL(15, 2), default=0)
    daily_revenue = Column(DECIMAL(10, 2), default=0)
    revenue_velocity = Column(DECIMAL(8, 2))  # Revenue change per hour
    
    # Customer acquisition
    leads_generated_today = Column(Integer, default=0)
    trials_started_today = Column(Integer, default=0)
    demos_scheduled_today = Column(Integer, default=0)
    contracts_signed_today = Column(Integer, default=0)
    
    # Cohort analysis
    new_customer_cohort_retention = Column(JSON)  # {month: retention_rate}
    customer_lifetime_value = Column(DECIMAL(12, 2))
    customer_acquisition_cost = Column(DECIMAL(8, 2))
    ltv_cac_ratio = Column(DECIMAL(4, 2))
    
    # Geographic performance
    revenue_by_region = Column(JSON)  # {region: revenue}
    customers_by_region = Column(JSON)  # {region: count}
    top_performing_states = Column(ARRAY(String(50)))
    
    # Practice area performance
    revenue_by_practice_area = Column(JSON)
    customers_by_practice_area = Column(JSON)
    fastest_growing_practice_areas = Column(ARRAY(String(50)))
    
    # Competitive analysis
    win_rate_vs_competitors = Column(JSON)  # {competitor: win_rate}
    competitive_losses_today = Column(Integer, default=0)
    competitive_wins_today = Column(Integer, default=0)
    
    # System performance impact on business
    system_performance_impact_score = Column(DECIMAL(3, 1))  # 1-10 scale
    revenue_at_risk_from_downtime = Column(DECIMAL(10, 2), default=0)
    
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        Index("ix_bi_dashboard_date_hour", "measurement_date", "measurement_hour"),
        Index("ix_bi_dashboard_revenue", "current_mrr", "current_arr"),
    )


# Operational Excellence Metrics
class OperationalMetrics(Base):
    """Operational excellence and performance indicators."""

    __tablename__ = "operational_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    measurement_date = Column(Date, nullable=False, default=func.current_date())
    
    # Customer Success
    gross_retention_rate = Column(DECIMAL(5, 2))
    net_retention_rate = Column(DECIMAL(5, 2))
    customer_health_score_avg = Column(DECIMAL(3, 1))
    time_to_value_days = Column(Integer)
    feature_adoption_rate = Column(DECIMAL(5, 2))
    
    # Sales Efficiency
    sales_cycle_length_days = Column(Integer)
    lead_to_opportunity_rate = Column(DECIMAL(5, 2))
    opportunity_to_close_rate = Column(DECIMAL(5, 2))
    sales_team_productivity_score = Column(DECIMAL(3, 1))
    
    # Product Development
    development_velocity_points = Column(Integer)
    feature_delivery_on_time_rate = Column(DECIMAL(5, 2))
    bug_resolution_time_hours = Column(DECIMAL(6, 2))
    customer_requested_features_delivered = Column(Integer)
    
    # Support Quality
    first_response_time_minutes = Column(DECIMAL(8, 2))
    resolution_time_hours = Column(DECIMAL(8, 2))
    customer_satisfaction_rating = Column(DECIMAL(3, 1))
    escalation_rate = Column(DECIMAL(5, 2))
    
    # Team Performance
    employee_satisfaction_score = Column(DECIMAL(3, 1))
    team_productivity_index = Column(DECIMAL(4, 2))
    knowledge_sharing_activities = Column(Integer)
    training_completion_rate = Column(DECIMAL(5, 2))
    
    # Financial Efficiency
    cost_per_customer_acquired = Column(DECIMAL(8, 2))
    cost_per_customer_served = Column(DECIMAL(6, 2))
    operational_efficiency_ratio = Column(DECIMAL(4, 2))
    profit_margin_percentage = Column(DECIMAL(5, 2))
    
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        Index("ix_operational_metrics_date", "measurement_date"),
        Index("ix_operational_metrics_retention", "gross_retention_rate", "net_retention_rate"),
    )


# Risk Management and Early Warning
class RiskIndicator(Base):
    """Risk indicators and early warning system."""

    __tablename__ = "risk_indicators"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Risk identification
    risk_name = Column(String(255), nullable=False)
    risk_category = Column(String(100), nullable=False)
    risk_level = Column(ENUM(RiskLevel), nullable=False)
    
    # Risk metrics
    probability_percentage = Column(DECIMAL(5, 2))
    potential_impact_score = Column(DECIMAL(3, 1))  # 1-10 scale
    financial_impact_estimate = Column(DECIMAL(12, 2))
    
    # Monitoring
    current_value = Column(DECIMAL(15, 2))
    threshold_warning = Column(DECIMAL(15, 2))
    threshold_critical = Column(DECIMAL(15, 2))
    
    # Timeline
    detection_date = Column(Date, nullable=False, default=func.current_date())
    estimated_impact_date = Column(Date)
    resolution_target_date = Column(Date)
    
    # Response
    mitigation_plan = Column(Text)
    responsible_team = Column(String(255))
    status = Column(String(50), default="active")  # active, monitoring, resolved
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    measurements = relationship(
        "RiskMeasurement",
        back_populates="risk_indicator",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_risk_indicators_level_status", "risk_level", "status"),
        Index("ix_risk_indicators_impact_date", "estimated_impact_date"),
    )


class RiskMeasurement(Base):
    """Time-series risk measurements for trend analysis."""

    __tablename__ = "risk_measurements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    risk_indicator_id = Column(UUID(as_uuid=True), ForeignKey("risk_indicators.id"), nullable=False)
    
    measurement_date = Column(Date, nullable=False)
    risk_score = Column(DECIMAL(3, 1))  # Current risk score
    probability = Column(DECIMAL(5, 2))  # Current probability
    impact_severity = Column(DECIMAL(3, 1))  # Current impact severity
    
    # Trend indicators
    trend_direction = Column(String(20))  # increasing, decreasing, stable
    velocity = Column(DECIMAL(6, 2))  # Rate of change
    
    # Context
    contributing_factors = Column(JSON)
    notes = Column(Text)
    
    created_at = Column(DateTime, default=func.now())

    # Relationships
    risk_indicator = relationship("RiskIndicator", back_populates="measurements")

    __table_args__ = (
        Index("ix_risk_measurements_indicator_date", "risk_indicator_id", "measurement_date"),
    )


# Strategic Planning and Forecasting
class StrategicForecast(Base):
    """Strategic planning forecasts and predictions."""

    __tablename__ = "strategic_forecasts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Forecast identification
    forecast_name = Column(String(255), nullable=False)
    forecast_type = Column(String(100), nullable=False)  # revenue, growth, market_share, etc.
    forecast_horizon_months = Column(Integer, nullable=False)
    
    # Time period
    forecast_date = Column(Date, nullable=False, default=func.current_date())
    forecast_start_date = Column(Date, nullable=False)
    forecast_end_date = Column(Date, nullable=False)
    
    # Prediction values
    conservative_estimate = Column(DECIMAL(15, 2))
    most_likely_estimate = Column(DECIMAL(15, 2), nullable=False)
    optimistic_estimate = Column(DECIMAL(15, 2))
    
    # Model information
    prediction_model = Column(String(255))  # Model used for prediction
    confidence_interval = Column(DECIMAL(5, 2))  # e.g., 95%
    accuracy_score = Column(DECIMAL(5, 2))  # Historical accuracy
    
    # Assumptions and factors
    key_assumptions = Column(JSON)
    external_factors = Column(JSON)
    risk_factors = Column(JSON)
    
    # Market conditions
    market_size_forecast = Column(DECIMAL(15, 2))
    competitive_landscape = Column(JSON)
    economic_indicators = Column(JSON)
    
    # Resource requirements
    required_investment = Column(DECIMAL(12, 2))
    headcount_requirements = Column(JSON)
    technology_requirements = Column(JSON)
    
    # Status and validation
    is_approved = Column(Boolean, default=False)
    approved_by = Column(String(255))
    last_review_date = Column(Date)
    next_review_date = Column(Date)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_strategic_forecasts_type_horizon", "forecast_type", "forecast_horizon_months"),
        Index("ix_strategic_forecasts_period", "forecast_start_date", "forecast_end_date"),
    )


# Competitive Analysis
class CompetitiveIntelligence(Base):
    """Competitive intelligence and market positioning."""

    __tablename__ = "competitive_intelligence"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Competitor information
    competitor_name = Column(String(255), nullable=False)
    competitor_tier = Column(ENUM(CompetitorTier), nullable=False)
    market_focus = Column(ARRAY(String(100)))  # Practice areas or segments
    
    # Market metrics
    estimated_revenue = Column(DECIMAL(15, 2))
    estimated_customer_count = Column(Integer)
    market_share_percentage = Column(DECIMAL(5, 2))
    geographic_presence = Column(ARRAY(String(100)))
    
    # Competitive positioning
    win_rate_against = Column(DECIMAL(5, 2))  # Our win rate against them
    average_deal_size_ratio = Column(DECIMAL(4, 2))  # Their ACV / Our ACV
    sales_cycle_ratio = Column(DECIMAL(4, 2))  # Their cycle / Our cycle
    
    # Product comparison
    feature_parity_score = Column(DECIMAL(3, 1))  # 1-10 scale
    technology_advantage_score = Column(DECIMAL(3, 1))  # 1-10 scale
    user_experience_score = Column(DECIMAL(3, 1))  # 1-10 scale
    
    # Market intelligence
    pricing_strategy = Column(String(255))
    recent_funding_amount = Column(DECIMAL(12, 2))
    recent_partnerships = Column(JSON)
    product_roadmap_intelligence = Column(JSON)
    
    # Threat assessment
    threat_level = Column(ENUM(RiskLevel))
    key_differentiators = Column(JSON)
    vulnerability_areas = Column(JSON)
    
    # Monitoring
    last_intelligence_update = Column(Date)
    intelligence_confidence = Column(DECIMAL(3, 2))  # 0-1 confidence level
    data_sources = Column(ARRAY(String(255)))
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_competitive_intelligence_tier", "competitor_tier"),
        Index("ix_competitive_intelligence_threat", "threat_level"),
        Index("ix_competitive_intelligence_market_share", "market_share_percentage"),
    )


# Success Milestone Celebrations
class SuccessCelebration(Base):
    """Track and celebrate success milestones and achievements."""

    __tablename__ = "success_celebrations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Achievement details
    milestone_name = Column(String(255), nullable=False)
    achievement_description = Column(Text)
    category = Column(ENUM(MetricCategory), nullable=False)
    
    # Achievement values
    target_value = Column(DECIMAL(15, 2), nullable=False)
    achieved_value = Column(DECIMAL(15, 2), nullable=False)
    exceeded_by_percentage = Column(DECIMAL(5, 2))
    
    # Timeline
    target_date = Column(Date, nullable=False)
    achieved_date = Column(Date, nullable=False)
    days_ahead_behind = Column(Integer)  # Positive if ahead, negative if behind
    
    # Team recognition
    team_members = Column(JSON)  # Team members to recognize
    celebration_budget = Column(DECIMAL(8, 2))
    celebration_activities = Column(JSON)
    
    # Public recognition
    press_release = Column(Boolean, default=False)
    social_media_announcement = Column(Boolean, default=False)
    internal_announcement = Column(Text)
    
    # Learning and insights
    success_factors = Column(JSON)
    lessons_learned = Column(Text)
    replicable_strategies = Column(JSON)
    
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        Index("ix_success_celebrations_category", "category"),
        Index("ix_success_celebrations_achieved_date", "achieved_date"),
    )


# Views and Summary Tables for Quick Access
def create_success_metrics_views(bind):
    """Create database views for quick access to success metrics summaries."""
    
    views = [
        # Current metrics summary
        """
        CREATE OR REPLACE VIEW current_success_metrics AS
        SELECT 
            sm.id,
            sm.name,
            sm.category,
            sm.phase_target,
            sm.target_value,
            sm.current_value,
            sm.achievement_percentage,
            sm.status,
            sm.target_date,
            (sm.target_date - CURRENT_DATE) as days_remaining,
            CASE 
                WHEN sm.current_value >= sm.target_value THEN 'achieved'
                WHEN sm.current_value >= sm.minimum_threshold THEN 'on_track'
                WHEN sm.target_date - CURRENT_DATE <= 7 THEN 'at_risk'
                ELSE 'behind'
            END as health_status
        FROM success_metrics sm
        WHERE sm.is_active = true;
        """,
        
        # Phase 2 dashboard summary
        """
        CREATE OR REPLACE VIEW phase2_dashboard AS
        SELECT 
            measurement_date,
            total_law_firms_acquired,
            (total_law_firms_acquired::decimal / 25) * 100 as firm_target_percentage,
            monthly_recurring_revenue,
            (monthly_recurring_revenue / 250000) * 100 as mrr_target_percentage,
            customer_satisfaction_score,
            uptime_percentage,
            compliance_score_percentage
        FROM phase2_metrics 
        ORDER BY measurement_date DESC
        LIMIT 1;
        """,
        
        # Phase 3 dashboard summary  
        """
        CREATE OR REPLACE VIEW phase3_dashboard AS
        SELECT 
            measurement_date,
            total_law_firms_acquired,
            (total_law_firms_acquired::decimal / 100) * 100 as firm_target_percentage,
            annual_recurring_revenue,
            market_share_percentage,
            international_markets,
            technology_differentiation_score
        FROM phase3_metrics 
        ORDER BY measurement_date DESC
        LIMIT 1;
        """,
        
        # Risk summary view
        """
        CREATE OR REPLACE VIEW current_risk_summary AS
        SELECT 
            risk_level,
            COUNT(*) as risk_count,
            AVG(potential_impact_score) as avg_impact_score,
            SUM(financial_impact_estimate) as total_financial_impact
        FROM risk_indicators 
        WHERE status = 'active'
        GROUP BY risk_level;
        """
    ]
    
    for view_sql in views:
        try:
            bind.execute(view_sql)
        except Exception as e:
            print(f"Warning: Could not create view: {e}")