"""Attribution and Customer Journey Models
Tracking touchpoints, conversions, and customer paths.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from core.database import Base


class TouchPointType(str, enum.Enum):
    """Types of marketing touchpoints."""

    ORGANIC_SEARCH = "organic_search"
    PAID_SEARCH = "paid_search"
    SOCIAL_ORGANIC = "social_organic"
    SOCIAL_PAID = "social_paid"
    EMAIL = "email"
    DIRECT = "direct"
    REFERRAL = "referral"
    DISPLAY = "display"
    VIDEO = "video"
    AFFILIATE = "affiliate"
    SMS = "sms"
    PUSH = "push"
    OTHER = "other"


class ConversionType(str, enum.Enum):
    """Types of conversions."""

    PURCHASE = "purchase"
    SIGNUP = "signup"
    LEAD = "lead"
    TRIAL = "trial"
    SUBSCRIPTION = "subscription"
    APP_INSTALL = "app_install"
    FORM_SUBMIT = "form_submit"
    CUSTOM = "custom"


class TouchPoint(Base):
    """Individual customer interaction with marketing channel."""

    __tablename__ = "touchpoints"
    __table_args__ = {'extend_existing': True}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    journey_id = Column(UUID(as_uuid=True), ForeignKey("customer_journeys.id"))

    # Touchpoint details
    touchpoint_type = Column(SQLEnum(TouchPointType), nullable=False)
    channel = Column(String(100), nullable=False, index=True)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"))
    ad_id = Column(String(255))

    # Interaction data
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    interaction_type = Column(String(50))  # click, view, engagement
    duration_seconds = Column(Integer)

    # Attribution data
    device_type = Column(String(50))
    location = Column(JSON)  # {country, region, city}
    referrer_url = Column(Text)
    landing_page = Column(Text)

    # Cost data
    cost = Column(Float, default=0)

    # Metadata
    properties = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    customer = relationship("Customer", back_populates="touchpoints")
    journey = relationship("CustomerJourney", back_populates="touchpoints")
    campaign = relationship("Campaign", back_populates="touchpoints")
    conversions = relationship("Conversion", secondary="conversion_touchpoints", back_populates="touchpoints")


class CustomerJourney(Base):
    """Complete customer journey from first touch to conversion."""

    __tablename__ = "customer_journeys"
    __table_args__ = {'extend_existing': True}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)

    # Journey details
    journey_start = Column(DateTime, nullable=False)
    journey_end = Column(DateTime)
    is_converted = Column(Boolean, default=False)

    # Journey metrics
    total_touchpoints = Column(Integer, default=0)
    total_cost = Column(Float, default=0)
    days_to_conversion = Column(Integer)

    # Path data
    touchpoint_sequence = Column(JSON)  # Array of touchpoint IDs in order
    channel_path = Column(Text)  # "email -> social -> search"

    # Attribution results (cached)
    attribution_results = Column(JSON)  # {model_type: {channel: credit}}

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    customer = relationship("Customer", back_populates="journeys")
    touchpoints = relationship("TouchPoint", back_populates="journey", order_by="TouchPoint.timestamp")
    conversions = relationship("Conversion", back_populates="journey")


class Conversion(Base):
    """Conversion events with value and attribution."""

    __tablename__ = "conversions"
    __table_args__ = {'extend_existing': True}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    journey_id = Column(UUID(as_uuid=True), ForeignKey("customer_journeys.id"))

    # Conversion details
    conversion_type = Column(SQLEnum(ConversionType), nullable=False)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Value data
    revenue = Column(Float, default=0)
    currency = Column(String(3), default="USD")
    quantity = Column(Integer, default=1)

    # Attribution data
    last_touchpoint_id = Column(UUID(as_uuid=True), ForeignKey("touchpoints.id"))
    attribution_window_hours = Column(Integer, default=720)  # 30 days default

    # Additional data
    product_id = Column(String(255))
    order_id = Column(String(255))
    properties = Column(JSON)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    customer = relationship("Customer", back_populates="conversions")
    journey = relationship("CustomerJourney", back_populates="conversions")
    last_touchpoint = relationship("TouchPoint", foreign_keys=[last_touchpoint_id])
    touchpoints = relationship("TouchPoint", secondary="conversion_touchpoints", back_populates="conversions")


class ConversionTouchpoint(Base):
    """Many-to-many relationship between conversions and touchpoints."""

    __tablename__ = "attribution_conversion_touchpoints"
    __table_args__ = {'extend_existing': True}

    conversion_id = Column(UUID(as_uuid=True), ForeignKey("conversions.id"), primary_key=True)
    touchpoint_id = Column(UUID(as_uuid=True), ForeignKey("touchpoints.id"), primary_key=True)

    # Attribution credit for this touchpoint in this conversion
    credit_percentage = Column(Float)
    model_type = Column(String(50))  # Which attribution model assigned this credit

    created_at = Column(DateTime, default=datetime.utcnow)


class AttributionModel(Base):
    """Saved attribution model configurations and results."""

    __tablename__ = "attribution_models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)

    # Model details
    name = Column(String(255), nullable=False)
    model_type = Column(String(50), nullable=False)  # last_click, linear, etc.
    description = Column(Text)

    # Configuration
    configuration = Column(JSON)  # Model-specific parameters
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)

    # Performance metrics
    accuracy_score = Column(Float)
    last_trained_at = Column(DateTime)
    training_data_size = Column(Integer)

    # Results cache
    last_results = Column(JSON)
    last_run_at = Column(DateTime)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))


class ChannelPerformance(Base):
    """Aggregated channel performance with attribution."""

    __tablename__ = "channel_performance"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)

    # Time period
    date = Column(DateTime, nullable=False, index=True)
    period_type = Column(String(20))  # daily, weekly, monthly

    # Channel info
    channel = Column(String(100), nullable=False, index=True)

    # Metrics
    touchpoints = Column(Integer, default=0)
    unique_customers = Column(Integer, default=0)

    # Attribution metrics (by model)
    attributed_conversions = Column(JSON)  # {model_type: count}
    attributed_revenue = Column(JSON)  # {model_type: amount}

    # Cost and ROI
    spend = Column(Float, default=0)
    roi = Column(JSON)  # {model_type: roi_value}

    # Journey metrics
    avg_position_in_journey = Column(Float)
    first_touch_count = Column(Integer, default=0)
    last_touch_count = Column(Integer, default=0)
    assist_count = Column(Integer, default=0)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class IncrementalityTest(Base):
    """A/B tests for measuring incremental impact."""

    __tablename__ = "incrementality_tests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)

    # Test details
    name = Column(String(255), nullable=False)
    channel = Column(String(100), nullable=False)
    test_type = Column(String(50))  # holdout, geo_split, time_based

    # Test configuration
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime)
    control_percentage = Column(Float)
    control_regions = Column(JSON)  # For geo tests

    # Results
    control_conversions = Column(Integer)
    control_revenue = Column(Float)
    test_conversions = Column(Integer)
    test_revenue = Column(Float)

    # Statistical results
    lift_percentage = Column(Float)
    confidence_level = Column(Float)
    p_value = Column(Float)
    is_significant = Column(Boolean)

    # Status
    status = Column(String(50))  # planning, running, completed, failed

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))


# Update Customer model to include attribution relationships
def update_customer_model():
    """Add attribution relationships to existing Customer model."""
    from models import Customer

    # Add relationships if not already present
    if not hasattr(Customer, "touchpoints"):
        Customer.touchpoints = relationship("TouchPoint", back_populates="customer")
    if not hasattr(Customer, "journeys"):
        Customer.journeys = relationship("CustomerJourney", back_populates="customer")
    if not hasattr(Customer, "conversions"):
        Customer.conversions = relationship("Conversion", back_populates="customer")


# Update Campaign model to include touchpoint relationship
def update_campaign_model():
    """Add touchpoint relationship to existing Campaign model."""
    from models import Campaign

    if not hasattr(Campaign, "touchpoints"):
        Campaign.touchpoints = relationship("TouchPoint", back_populates="campaign")
