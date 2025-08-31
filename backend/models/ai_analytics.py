"""AI Analytics Models
For predictive analytics and performance tracking.
"""

import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from core.database import Base


class ActionStatus(str, Enum):
    """Status of insight actions."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class InsightType(str, Enum):
    """Types of AI insights."""
    TREND = "trend"
    ANOMALY = "anomaly"
    OPPORTUNITY = "opportunity"
    WARNING = "warning"
    OPTIMIZATION = "optimization"
    PREDICTION = "prediction"


class PredictionType(str, Enum):
    """Types of predictions."""

    PERFORMANCE = "performance"
    BUDGET = "budget"
    AUDIENCE = "audience"
    CREATIVE = "creative"
    CONVERSION = "conversion"
    TREND = "trend"


class ModelType(str, Enum):
    """AI model types."""

    TIME_SERIES = "time_series"
    CLASSIFICATION = "classification"
    REGRESSION = "regression"
    CLUSTERING = "clustering"
    NLP = "nlp"
    COMPUTER_VISION = "computer_vision"


class PredictiveModel(Base):
    """ML models for predictions."""

    __tablename__ = "predictive_models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)

    # Model info
    name = Column(String(255), nullable=False)
    model_type = Column(String(50), nullable=False)
    prediction_type = Column(String(50), nullable=False)
    version = Column(String(50), default="1.0.0")

    # Model parameters
    parameters = Column(JSON)
    features = Column(JSON)  # List of features used
    target_variable = Column(String(100))

    # Performance metrics
    accuracy = Column(Float)
    precision = Column(Float)
    recall = Column(Float)
    f1_score = Column(Float)
    mse = Column(Float)  # For regression models
    mae = Column(Float)  # For regression models

    # Training info
    training_data_size = Column(Integer)
    training_date = Column(DateTime)
    last_updated = Column(DateTime, default=datetime.utcnow)

    # Status
    is_active = Column(Boolean, default=True)
    is_deployed = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    workspace = relationship("Workspace", back_populates="predictive_models")
    predictions = relationship("Prediction", back_populates="model")


class Prediction(Base):
    """AI predictions and forecasts."""

    __tablename__ = "predictions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey("predictive_models.id"), nullable=False)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"))

    # Prediction details
    prediction_type = Column(String(50), nullable=False)
    prediction_date = Column(DateTime, nullable=False)
    target_date = Column(DateTime, nullable=False)  # When the prediction is for

    # Prediction values
    predicted_value = Column(Float)
    confidence_score = Column(Float)  # 0-1
    prediction_range = Column(JSON)  # {"min": x, "max": y}

    # Actual vs predicted (for evaluation)
    actual_value = Column(Float)
    error_rate = Column(Float)

    # Additional insights
    insights = Column(JSON)
    recommendations = Column(JSON)
    risk_factors = Column(JSON)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    model = relationship("PredictiveModel", back_populates="predictions")
    campaign = relationship("Campaign", back_populates="predictions")


class AutomatedCreative(Base):
    """AI-generated creative content."""

    __tablename__ = "automated_creatives"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"))

    # Generation details
    generation_type = Column(String(50))  # batch, real-time, scheduled
    template_id = Column(String(100))
    prompt = Column(JSON)

    # Generated content
    content_type = Column(String(50))  # text, image, video, carousel
    generated_content = Column(JSON)
    variations = Column(JSON)  # Multiple versions

    # Performance tracking
    selected_variation = Column(Integer)
    performance_metrics = Column(JSON)
    ab_test_results = Column(JSON)

    # AI metrics
    quality_score = Column(Float)
    relevance_score = Column(Float)
    engagement_prediction = Column(Float)

    # Status
    status = Column(String(50), default="generated")  # generated, approved, rejected, live
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approved_at = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    workspace = relationship("Workspace", back_populates="automated_creatives")
    campaign = relationship("Campaign", back_populates="automated_creatives")


class AIInsight(Base):
    """AI-generated insights and recommendations."""

    __tablename__ = "ai_insights"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"))

    # Insight details
    insight_type = Column(String(50))  # trend, anomaly, opportunity, warning
    category = Column(String(50))  # performance, audience, creative, budget
    severity = Column(String(20))  # info, warning, critical

    # Content
    title = Column(String(255), nullable=False)
    description = Column(String(1000))
    detailed_analysis = Column(JSON)

    # Recommendations
    recommendations = Column(JSON)
    action_items = Column(JSON)
    expected_impact = Column(JSON)

    # Metrics
    confidence_score = Column(Float)
    relevance_score = Column(Float)
    priority_score = Column(Float)
    impact_score = Column(Float)

    # Data and insights
    data = Column(JSON)

    # Action status
    action_status = Column(String(20), default=ActionStatus.PENDING)

    # User interaction
    is_read = Column(Boolean, default=False)
    is_dismissed = Column(Boolean, default=False)
    action_taken = Column(String(100))
    feedback = Column(String(50))  # helpful, not_helpful, neutral

    # Validity
    valid_from = Column(DateTime, default=datetime.utcnow)
    valid_until = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    workspace = relationship("Workspace", back_populates="ai_insights")
    campaign = relationship("Campaign", back_populates="ai_insights")


class CreativeTemplate(Base):
    """Templates for automated creative generation."""

    __tablename__ = "creative_templates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)

    # Template info
    name = Column(String(255), nullable=False)
    description = Column(String(1000))
    category = Column(String(50))  # social, display, video, email
    platform = Column(String(50))  # facebook, google, tiktok, etc

    # Template structure
    template_type = Column(String(50))  # static, dynamic, ai_powered
    structure = Column(JSON)  # Template components and layout
    variables = Column(JSON)  # Dynamic variables
    constraints = Column(JSON)  # Size, character limits, etc

    # AI parameters
    ai_prompts = Column(JSON)
    generation_rules = Column(JSON)
    optimization_goals = Column(JSON)

    # Usage stats
    usage_count = Column(Integer, default=0)
    avg_performance = Column(Float)
    success_rate = Column(Float)

    # Status
    is_active = Column(Boolean, default=True)
    is_premium = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    workspace = relationship("Workspace", back_populates="creative_templates")


class PerformanceAnomaly(Base):
    """Detected anomalies in campaign performance."""

    __tablename__ = "performance_anomalies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)

    # Anomaly details
    anomaly_type = Column(String(50))  # spike, drop, pattern_change, outlier
    metric = Column(String(50))  # ctr, conversion, spend, etc
    severity = Column(String(20))  # low, medium, high, critical

    # Detection info
    detected_at = Column(DateTime, default=datetime.utcnow)
    detection_method = Column(String(50))  # statistical, ml, rule_based
    confidence = Column(Float)

    # Anomaly data
    expected_value = Column(Float)
    actual_value = Column(Float)
    deviation = Column(Float)
    historical_context = Column(JSON)

    # Analysis
    possible_causes = Column(JSON)
    impact_assessment = Column(JSON)
    recommended_actions = Column(JSON)

    # Resolution
    status = Column(String(50), default="detected")  # detected, investigating, resolved, false_positive
    resolution_notes = Column(String(1000))
    resolved_at = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    campaign = relationship("Campaign", back_populates="anomalies")
