"""Predictive Analytics Database Models for HODOS Law Firm Platform.

Advanced ML-powered systems for case value prediction, settlement forecasting,
campaign optimization, and resource allocation.
"""

from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    DECIMAL,
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, ENUM, UUID
from sqlalchemy.orm import relationship

from core.database import Base


# Enums for predictive analytics
class PredictionModelType(str, Enum):
    CASE_VALUE = "case_value"
    SETTLEMENT_TIMELINE = "settlement_timeline"
    CAMPAIGN_ROI = "campaign_roi"
    CLIENT_LIFETIME_VALUE = "client_lifetime_value"
    MARKET_TREND = "market_trend"
    RESOURCE_ALLOCATION = "resource_allocation"


class PredictionStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ModelAccuracy(str, Enum):
    EXCELLENT = "excellent"  # >90%
    GOOD = "good"  # 80-90%
    FAIR = "fair"  # 70-80%
    POOR = "poor"  # <70%


class OptimizationStrategy(str, Enum):
    MAXIMIZE_ROI = "maximize_roi"
    MINIMIZE_COST = "minimize_cost"
    MAXIMIZE_VOLUME = "maximize_volume"
    BALANCED = "balanced"


class MarketTrendDirection(str, Enum):
    INCREASING = "increasing"
    DECREASING = "decreasing"
    STABLE = "stable"
    VOLATILE = "volatile"


# Core Predictive Models
class CaseValuePrediction(Base):
    """ML-powered case value and settlement predictions."""

    __tablename__ = "case_value_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    matter_id = Column(UUID(as_uuid=True), ForeignKey("matters.id"), nullable=False)

    # Prediction details
    model_version = Column(String(50), nullable=False)
    prediction_date = Column(DateTime, default=func.now())

    # Case value predictions
    predicted_settlement_value = Column(DECIMAL(15, 2))
    predicted_judgment_value = Column(DECIMAL(15, 2))
    confidence_score = Column(Float)  # 0.0 to 1.0
    prediction_range_low = Column(DECIMAL(15, 2))
    prediction_range_high = Column(DECIMAL(15, 2))

    # Settlement timeline prediction
    estimated_settlement_days = Column(Integer)
    estimated_trial_days = Column(Integer)
    timeline_confidence = Column(Float)

    # Risk assessment
    win_probability = Column(Float)  # Probability of favorable outcome
    settlement_probability = Column(Float)  # Probability of settlement vs trial
    risk_score = Column(Float)  # Overall risk assessment (0-10)

    # Contributing factors (ML feature importance)
    key_factors = Column(JSON)  # Top factors influencing prediction
    practice_area_factors = Column(JSON)
    jurisdiction_factors = Column(JSON)
    attorney_experience_factor = Column(Float)
    case_complexity_factor = Column(Float)

    # Historical comparison
    similar_cases_analyzed = Column(Integer)
    historical_accuracy = Column(Float)  # Accuracy of similar predictions

    # ROI predictions
    estimated_attorney_fees = Column(DECIMAL(12, 2))
    estimated_costs = Column(DECIMAL(12, 2))
    predicted_net_recovery = Column(DECIMAL(15, 2))
    predicted_roi = Column(Float)

    # Marketing attribution impact
    marketing_cost_factor = Column(DECIMAL(10, 2))
    lead_quality_score = Column(Float)
    client_acquisition_cost = Column(DECIMAL(8, 2))

    # Model performance tracking
    actual_settlement_value = Column(DECIMAL(15, 2))  # Updated when case closes
    actual_timeline_days = Column(Integer)
    prediction_accuracy = Column(Float)  # Calculated post-resolution

    # Status and metadata
    status = Column(ENUM(PredictionStatus), default=PredictionStatus.PENDING)
    model_accuracy_rating = Column(ENUM(ModelAccuracy))
    notes = Column(Text)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")
    matter = relationship("Matter")

    __table_args__ = (
        Index("ix_case_predictions_matter_id", "matter_id"),
        Index("ix_case_predictions_firm_date", "firm_id", "prediction_date"),
        Index("ix_case_predictions_confidence", "confidence_score"),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="valid_confidence",
        ),
        CheckConstraint(
            "win_probability >= 0 AND win_probability <= 1", name="valid_win_prob"
        ),
        CheckConstraint(
            "risk_score >= 0 AND risk_score <= 10",
            name="valid_risk_score",
        ),
    )


class CampaignOptimizationPrediction(Base):
    """AI-powered campaign performance predictions and optimization recommendations."""

    __tablename__ = "campaign_optimization_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    campaign_id = Column(
        UUID(as_uuid=True),
        ForeignKey("legal_campaigns.id"),
        nullable=False,
    )

    # Prediction metadata
    model_version = Column(String(50), nullable=False)
    prediction_date = Column(DateTime, default=func.now())
    prediction_horizon_days = Column(Integer, default=30)  # Prediction window

    # Performance predictions
    predicted_leads = Column(Integer)
    predicted_clients = Column(Integer)
    predicted_case_value = Column(DECIMAL(15, 2))
    predicted_roi = Column(Float)

    # Cost predictions
    predicted_cost_per_lead = Column(DECIMAL(8, 2))
    predicted_cost_per_client = Column(DECIMAL(10, 2))
    predicted_total_spend = Column(DECIMAL(12, 2))

    # Optimization recommendations
    optimization_strategy = Column(ENUM(OptimizationStrategy))
    recommended_daily_budget = Column(DECIMAL(10, 2))
    recommended_bid_adjustment = Column(Float)  # Percentage change
    recommended_targeting_changes = Column(JSON)
    recommended_creative_changes = Column(JSON)

    # Cross-platform optimization
    platform_recommendations = Column(JSON)  # Per-platform suggestions
    budget_reallocation = Column(JSON)  # Suggested budget distribution

    # Seasonal and trend factors
    seasonal_adjustment_factor = Column(Float)
    market_trend_impact = Column(Float)
    competitive_pressure_factor = Column(Float)

    # A/B testing recommendations
    suggested_ab_tests = Column(JSON)
    creative_variant_predictions = Column(JSON)
    audience_segment_predictions = Column(JSON)

    # Performance benchmarks
    industry_benchmark_comparison = Column(JSON)
    historical_performance_trend = Column(JSON)
    peer_firm_comparison = Column(JSON)

    # Confidence and accuracy
    prediction_confidence = Column(Float)
    model_accuracy_rating = Column(ENUM(ModelAccuracy))
    uncertainty_factors = Column(JSON)

    # Actual results tracking
    actual_leads = Column(Integer)
    actual_clients = Column(Integer)
    actual_case_value = Column(DECIMAL(15, 2))
    actual_roi = Column(Float)
    prediction_accuracy = Column(Float)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")
    campaign = relationship("LegalCampaign")

    __table_args__ = (
        Index("ix_campaign_predictions_campaign_id", "campaign_id"),
        Index("ix_campaign_predictions_firm_date", "firm_id", "prediction_date"),
        Index("ix_campaign_predictions_roi", "predicted_roi"),
        CheckConstraint(
            "prediction_confidence >= 0 AND prediction_confidence <= 1",
            name="valid_prediction_confidence",
        ),
    )


class ClientJourneyPrediction(Base):
    """Predictive client journey orchestration and lifetime value models."""

    __tablename__ = "client_journey_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)

    # Client lifetime value prediction
    predicted_lifetime_value = Column(DECIMAL(15, 2))
    predicted_case_count = Column(Integer)
    predicted_referral_count = Column(Integer)
    predicted_referral_value = Column(DECIMAL(12, 2))

    # Retention and churn prediction
    retention_probability = Column(Float)  # 12-month retention likelihood
    churn_risk_score = Column(Float)  # 0-10 churn risk
    satisfaction_prediction = Column(Float)  # Predicted satisfaction score

    # Cross-selling and upselling opportunities
    additional_service_probability = Column(JSON)  # By practice area
    upselling_opportunities = Column(JSON)
    optimal_contact_frequency = Column(Integer)  # Days between contacts

    # Journey stage prediction
    current_journey_stage = Column(String(50))
    predicted_next_stage = Column(String(50))
    stage_progression_timeline = Column(JSON)

    # Communication preferences
    preferred_communication_channel = Column(String(50))
    optimal_contact_times = Column(JSON)
    response_probability = Column(Float)

    # Matter likelihood predictions
    future_matter_probability = Column(JSON)  # By practice area
    referral_source_likelihood = Column(Float)
    word_of_mouth_potential = Column(Float)

    # Risk factors
    payment_risk_score = Column(Float)  # Risk of non-payment
    difficult_client_score = Column(Float)  # Difficulty/maintenance score
    ethical_risk_factors = Column(JSON)

    # Intervention recommendations
    retention_interventions = Column(JSON)  # Suggested actions to retain client
    satisfaction_improvements = Column(JSON)
    communication_strategy = Column(JSON)

    # Model metadata
    model_version = Column(String(50), nullable=False)
    prediction_date = Column(DateTime, default=func.now())
    confidence_score = Column(Float)
    data_quality_score = Column(Float)  # Quality of input data

    # Tracking and validation
    actual_lifetime_value = Column(DECIMAL(15, 2))
    actual_case_count = Column(Integer)
    prediction_accuracy = Column(Float)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")
    client = relationship("Client")

    __table_args__ = (
        Index("ix_client_journey_client_id", "client_id"),
        Index("ix_client_journey_firm_date", "firm_id", "prediction_date"),
        Index("ix_client_journey_lifetime_value", "predicted_lifetime_value"),
        Index("ix_client_journey_churn_risk", "churn_risk_score"),
        CheckConstraint(
            "retention_probability >= 0 AND retention_probability <= 1",
            name="valid_retention_prob",
        ),
        CheckConstraint(
            "churn_risk_score >= 0 AND churn_risk_score <= 10",
            name="valid_churn_risk",
        ),
    )


class MarketIntelligencePrediction(Base):
    """Predictive market intelligence and competitive analysis."""

    __tablename__ = "market_intelligence_predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Market scope
    geographic_scope = Column(ARRAY(String(100)))  # Markets analyzed
    practice_areas = Column(ARRAY(String(50)))  # Practice areas covered
    analysis_period_start = Column(Date)
    analysis_period_end = Column(Date)

    # Market trends
    overall_market_trend = Column(ENUM(MarketTrendDirection))
    market_growth_rate = Column(Float)  # Percentage growth/decline
    demand_forecast = Column(JSON)  # By practice area and time period

    # Competitive landscape
    competitor_analysis = Column(JSON)  # Competitive positioning
    market_share_trend = Column(Float)  # Firm's market share change
    competitive_threats = Column(JSON)
    competitive_opportunities = Column(JSON)

    # Practice area opportunities
    high_opportunity_areas = Column(JSON)  # Growing practice areas
    declining_areas = Column(JSON)  # Areas to avoid or exit
    emerging_specializations = Column(JSON)

    # Geographic expansion recommendations
    expansion_opportunities = Column(JSON)  # Recommended new markets
    market_entry_difficulty = Column(JSON)  # Entry barriers by market
    estimated_expansion_roi = Column(JSON)  # ROI estimates by market

    # Economic indicators impact
    economic_factor_analysis = Column(JSON)
    recession_impact_prediction = Column(JSON)
    economic_sensitivity_score = Column(Float)

    # Regulatory and legal environment
    regulatory_changes_impact = Column(JSON)
    compliance_requirements = Column(JSON)
    regulatory_opportunities = Column(JSON)

    # Client demand patterns
    seasonal_demand_patterns = Column(JSON)
    demographic_trends = Column(JSON)
    client_behavior_changes = Column(JSON)

    # Technology and innovation trends
    legal_tech_adoption_trends = Column(JSON)
    innovation_opportunities = Column(JSON)
    disruption_risks = Column(JSON)

    # Pricing and revenue optimization
    optimal_pricing_strategy = Column(JSON)
    fee_structure_recommendations = Column(JSON)
    revenue_optimization_opportunities = Column(JSON)

    # Resource allocation recommendations
    staffing_recommendations = Column(JSON)
    skill_development_priorities = Column(JSON)
    investment_priorities = Column(JSON)

    # Model metadata
    model_version = Column(String(50), nullable=False)
    prediction_date = Column(DateTime, default=func.now())
    confidence_score = Column(Float)
    data_sources = Column(JSON)  # Sources used for analysis

    # Validation and tracking
    accuracy_score = Column(Float)
    recommendations_implemented = Column(JSON)
    implementation_results = Column(JSON)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")

    __table_args__ = (
        Index("ix_market_intelligence_firm_date", "firm_id", "prediction_date"),
        Index(
            "ix_market_intelligence_practice_areas",
            "practice_areas",
            postgresql_using="gin",
        ),
        Index(
            "ix_market_intelligence_geographic",
            "geographic_scope",
            postgresql_using="gin",
        ),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="valid_market_confidence",
        ),
        CheckConstraint(
            "market_growth_rate >= -1 AND market_growth_rate <= 5",
            name="valid_growth_rate",
        ),
    )


class ResourceAllocationOptimization(Base):
    """AI-powered resource allocation and capacity optimization."""

    __tablename__ = "resource_allocation_optimizations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Optimization scope
    optimization_period_start = Column(Date)
    optimization_period_end = Column(Date)
    optimization_strategy = Column(ENUM(OptimizationStrategy))

    # Attorney resource optimization
    attorney_utilization_current = Column(JSON)  # Current utilization by attorney
    attorney_utilization_optimal = Column(JSON)  # Recommended utilization
    workload_distribution_recommendations = Column(JSON)
    skill_gap_analysis = Column(JSON)

    # Case load optimization
    optimal_case_distribution = Column(JSON)  # Recommended case assignments
    case_priority_optimization = Column(JSON)  # Priority scoring and allocation
    matter_complexity_balancing = Column(JSON)

    # Marketing budget allocation
    current_marketing_allocation = Column(JSON)  # Current budget distribution
    optimal_marketing_allocation = Column(JSON)  # Recommended distribution
    roi_optimization_recommendations = Column(JSON)
    channel_performance_predictions = Column(JSON)

    # Practice area resource allocation
    practice_area_profitability = Column(JSON)  # Profitability by practice area
    resource_reallocation_recommendations = Column(JSON)
    growth_investment_priorities = Column(JSON)

    # Time and scheduling optimization
    optimal_scheduling_patterns = Column(JSON)
    meeting_efficiency_recommendations = Column(JSON)
    administrative_task_optimization = Column(JSON)

    # Technology and process optimization
    automation_opportunities = Column(JSON)
    technology_investment_recommendations = Column(JSON)
    process_improvement_priorities = Column(JSON)

    # Financial optimization
    billing_efficiency_recommendations = Column(JSON)
    cost_reduction_opportunities = Column(JSON)
    revenue_maximization_strategies = Column(JSON)

    # Capacity planning
    hiring_recommendations = Column(JSON)  # When and what roles to hire
    training_needs_analysis = Column(JSON)
    succession_planning_recommendations = Column(JSON)

    # Performance metrics
    current_efficiency_score = Column(Float)  # 0-100
    predicted_efficiency_improvement = Column(Float)
    roi_improvement_estimate = Column(Float)
    cost_savings_estimate = Column(DECIMAL(12, 2))

    # Implementation plan
    implementation_timeline = Column(JSON)
    change_management_recommendations = Column(JSON)
    risk_mitigation_strategies = Column(JSON)

    # Model metadata
    model_version = Column(String(50), nullable=False)
    analysis_date = Column(DateTime, default=func.now())
    confidence_score = Column(Float)
    data_completeness_score = Column(Float)

    # Tracking and validation
    recommendations_implemented = Column(JSON)
    actual_efficiency_improvement = Column(Float)
    actual_cost_savings = Column(DECIMAL(12, 2))
    optimization_success_score = Column(Float)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")

    __table_args__ = (
        Index("ix_resource_optimization_firm_date", "firm_id", "analysis_date"),
        Index("ix_resource_optimization_efficiency", "current_efficiency_score"),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="valid_resource_confidence",
        ),
        CheckConstraint(
            "current_efficiency_score >= 0 AND current_efficiency_score <= 100",
            name="valid_efficiency",
        ),
    )


class AutomationWorkflow(Base):
    """Automated workflow definitions and execution tracking."""

    __tablename__ = "automation_workflows"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)

    # Workflow identification
    workflow_name = Column(String(255), nullable=False)
    workflow_type = Column(
        String(50),
        nullable=False,
    )  # campaign_optimization, client_nurturing, etc.
    description = Column(Text)

    # Trigger conditions
    trigger_conditions = Column(JSON, nullable=False)  # When to execute
    trigger_frequency = Column(String(50))  # hourly, daily, weekly, event-driven

    # Workflow definition
    workflow_steps = Column(JSON, nullable=False)  # Ordered list of actions
    decision_rules = Column(JSON)  # Conditional logic
    fallback_actions = Column(JSON)  # Error handling

    # Execution settings
    is_active = Column(Boolean, default=True)
    max_executions_per_day = Column(Integer, default=100)
    execution_timeout_minutes = Column(Integer, default=60)

    # Performance tracking
    total_executions = Column(Integer, default=0)
    successful_executions = Column(Integer, default=0)
    failed_executions = Column(Integer, default=0)
    average_execution_time = Column(Float)  # In seconds

    # Impact metrics
    leads_generated = Column(Integer, default=0)
    clients_acquired = Column(Integer, default=0)
    revenue_impact = Column(DECIMAL(15, 2), default=0)
    cost_savings = Column(DECIMAL(12, 2), default=0)

    # Configuration
    retry_count = Column(Integer, default=3)
    retry_delay_seconds = Column(Integer, default=300)
    notification_settings = Column(JSON)  # Who to notify on success/failure

    # Version control
    version = Column(String(20), default="1.0")
    previous_version_id = Column(
        UUID(as_uuid=True),
        ForeignKey("automation_workflows.id"),
    )

    # Metadata
    created_by = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    last_execution_date = Column(DateTime)
    next_execution_date = Column(DateTime)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    firm = relationship("LawFirm")
    created_by_user = relationship("FirmUser")
    previous_version = relationship("AutomationWorkflow", remote_side=[id])
    executions = relationship("WorkflowExecution", back_populates="workflow")

    __table_args__ = (
        Index("ix_automation_workflows_firm_active", "firm_id", "is_active"),
        Index("ix_automation_workflows_type", "workflow_type"),
        Index("ix_automation_workflows_next_execution", "next_execution_date"),
    )


class WorkflowExecution(Base):
    """Individual workflow execution logs and results."""

    __tablename__ = "workflow_executions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workflow_id = Column(
        UUID(as_uuid=True),
        ForeignKey("automation_workflows.id"),
        nullable=False,
    )

    # Execution details
    execution_date = Column(DateTime, default=func.now())
    trigger_event = Column(String(100))  # What triggered this execution
    execution_status = Column(String(20))  # running, completed, failed, timeout

    # Performance metrics
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    execution_duration_seconds = Column(Float)

    # Step execution details
    steps_executed = Column(JSON)  # Detailed log of each step
    step_results = Column(JSON)  # Results from each step
    errors_encountered = Column(JSON)  # Any errors or warnings

    # Output and impact
    entities_affected = Column(JSON)  # IDs of clients, matters, campaigns affected
    actions_performed = Column(JSON)  # Specific actions taken
    notifications_sent = Column(JSON)  # Notifications that were sent

    # Resource usage
    api_calls_made = Column(Integer, default=0)
    database_queries = Column(Integer, default=0)
    external_service_calls = Column(JSON)

    # Results
    success_metrics = Column(JSON)  # Quantified results
    failure_reasons = Column(JSON)  # If execution failed
    recommendations = Column(JSON)  # Optimization suggestions

    created_at = Column(DateTime, default=func.now())

    # Relationships
    workflow = relationship("AutomationWorkflow", back_populates="executions")

    __table_args__ = (
        Index("ix_workflow_executions_workflow_date", "workflow_id", "execution_date"),
        Index("ix_workflow_executions_status", "execution_status"),
        Index("ix_workflow_executions_duration", "execution_duration_seconds"),
    )


class PredictiveModelRegistry(Base):
    """Registry of all ML models used in the platform."""

    __tablename__ = "predictive_model_registry"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Model identification
    model_name = Column(String(255), nullable=False, unique=True)
    model_type = Column(ENUM(PredictionModelType), nullable=False)
    version = Column(String(50), nullable=False)
    description = Column(Text)

    # Model details
    algorithm_type = Column(String(100))  # Random Forest, XGBoost, Neural Network, etc.
    features_used = Column(JSON)  # List of features/columns used
    training_data_size = Column(Integer)  # Number of training records

    # Performance metrics
    accuracy_score = Column(Float)
    precision_score = Column(Float)
    recall_score = Column(Float)
    f1_score = Column(Float)
    auc_score = Column(Float)

    # Training information
    training_date = Column(DateTime)
    training_duration_minutes = Column(Integer)
    hyperparameters = Column(JSON)
    cross_validation_scores = Column(JSON)

    # Model artifacts
    model_file_path = Column(String(500))  # Path to serialized model
    feature_importance = Column(JSON)  # Feature importance scores
    model_size_mb = Column(Float)

    # Deployment information
    is_active = Column(Boolean, default=True)
    deployment_date = Column(DateTime)
    inference_endpoint = Column(String(500))

    # Performance monitoring
    prediction_count = Column(Integer, default=0)
    average_inference_time_ms = Column(Float)
    error_rate = Column(Float)
    drift_detection_score = Column(Float)  # Model drift monitoring

    # Retraining schedule
    retrain_frequency_days = Column(Integer, default=30)
    last_retrain_date = Column(DateTime)
    next_retrain_date = Column(DateTime)

    # Validation and testing
    test_accuracy = Column(Float)
    validation_results = Column(JSON)
    benchmark_comparisons = Column(JSON)

    # Metadata
    created_by = Column(String(100))  # Data scientist/engineer
    model_tags = Column(ARRAY(String(50)))  # Categorization tags
    dependencies = Column(JSON)  # Software/package dependencies

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_model_registry_type_version", "model_type", "version"),
        Index("ix_model_registry_active", "is_active"),
        Index("ix_model_registry_accuracy", "accuracy_score"),
        CheckConstraint(
            "accuracy_score >= 0 AND accuracy_score <= 1",
            name="valid_accuracy_score",
        ),
    )
