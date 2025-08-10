"""
Conversion Tracking & Attribution Models
Revolutionary multi-touch attribution that exceeds Google Analytics, Segment, and all competitors
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class TouchpointType(str, Enum):
    """Types of marketing touchpoints"""
    ORGANIC_SEARCH = "organic_search"
    PAID_SEARCH = "paid_search"
    SOCIAL_ORGANIC = "social_organic"
    SOCIAL_PAID = "social_paid"
    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"
    DIRECT = "direct"
    REFERRAL = "referral"
    DISPLAY = "display"
    VIDEO = "video"
    INFLUENCER = "influencer"
    LANDING_PAGE = "landing_page"
    WEBINAR = "webinar"
    PODCAST = "podcast"
    OFFLINE = "offline"


class ConversionType(str, Enum):
    """Types of conversions"""
    PAGEVIEW = "pageview"
    SIGNUP = "signup"
    LEAD = "lead"
    DEMO_REQUEST = "demo_request"
    TRIAL_START = "trial_start"
    PURCHASE = "purchase"
    SUBSCRIPTION = "subscription"
    UPSELL = "upsell"
    RENEWAL = "renewal"
    REFERRAL = "referral"
    CUSTOM = "custom"


class AttributionModel(str, Enum):
    """Attribution model types"""
    FIRST_TOUCH = "first_touch"
    LAST_TOUCH = "last_touch"
    LINEAR = "linear"
    TIME_DECAY = "time_decay"
    POSITION_BASED = "position_based"
    DATA_DRIVEN = "data_driven"
    CUSTOM = "custom"


class Visitor(Base):
    """Unified visitor tracking across all channels"""
    __tablename__ = "visitors"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Visitor identifiers
    visitor_id = Column(String(255), unique=True, nullable=False)  # Our tracking ID
    anonymous_id = Column(String(255))  # Before identification
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))  # After signup
    
    # Cross-device tracking
    device_ids = Column(JSON, default=[])  # Array of device fingerprints
    ip_addresses = Column(JSON, default=[])  # Array of IPs
    
    # Contact info (when available)
    email = Column(String(255))
    phone = Column(String(50))
    
    # Demographics (enriched)
    location = Column(JSON, default={})  # Country, state, city
    demographics = Column(JSON, default={})  # Age, gender, income (predicted)
    firmographics = Column(JSON, default={})  # For B2B
    
    # Behavioral data
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)
    total_sessions = Column(Integer, default=0)
    total_pageviews = Column(Integer, default=0)
    total_events = Column(Integer, default=0)
    
    # Engagement scoring
    engagement_score = Column(Float, default=0.0)  # 0-100
    lead_score = Column(Float, default=0.0)  # 0-100
    lifetime_value = Column(Float, default=0.0)
    churn_risk = Column(Float, default=0.0)  # 0-100
    
    # AI insights
    predicted_ltv = Column(Float, default=0.0)
    propensity_to_buy = Column(Float, default=0.0)  # 0-100
    next_best_action = Column(JSON, default={})
    interests = Column(JSON, default=[])  # AI-detected interests
    
    # Privacy
    gdpr_consent = Column(Boolean, default=None)
    ccpa_opted_out = Column(Boolean, default=False)
    do_not_track = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    touchpoints = relationship("Touchpoint", back_populates="visitor")
    conversions = relationship("Conversion", back_populates="visitor")
    journeys = relationship("CustomerJourney", back_populates="visitor")


class Touchpoint(Base):
    """Every interaction with a visitor"""
    __tablename__ = "touchpoints"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visitor_id = Column(UUID(as_uuid=True), ForeignKey("visitors.id"), nullable=False)
    session_id = Column(String(255), nullable=False)
    
    # Touchpoint details
    touchpoint_type = Column(String(50), nullable=False)
    channel = Column(String(50))
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"))
    
    # Source tracking
    source = Column(String(255))  # google, facebook, newsletter
    medium = Column(String(255))  # cpc, organic, email
    campaign_name = Column(String(255))
    content = Column(String(255))
    term = Column(String(255))  # Keyword for paid search
    
    # Page/Content details
    page_url = Column(String(500))
    page_title = Column(String(500))
    content_id = Column(String(255))  # For tracking specific content
    
    # Engagement metrics
    duration = Column(Integer)  # Seconds
    bounce = Column(Boolean, default=False)
    interactions = Column(JSON, default=[])  # Clicks, scrolls, form fills
    
    # Device/Tech
    device_type = Column(String(50))  # mobile, desktop, tablet
    browser = Column(String(100))
    os = Column(String(100))
    screen_resolution = Column(String(50))
    
    # Location
    country = Column(String(100))
    region = Column(String(100))
    city = Column(String(100))
    
    # Revenue attribution
    attributed_revenue = Column(Float, default=0.0)
    attribution_weight = Column(Float, default=0.0)  # For multi-touch
    
    # AI analysis
    intent_score = Column(Float, default=0.0)  # 0-100
    content_relevance = Column(Float, default=0.0)  # 0-100
    
    occurred_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    visitor = relationship("Visitor", back_populates="touchpoints")
    conversions = relationship("ConversionTouchpoint", back_populates="touchpoint")


class Conversion(Base):
    """Conversion events with full attribution"""
    __tablename__ = "conversions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    visitor_id = Column(UUID(as_uuid=True), ForeignKey("visitors.id"), nullable=False)
    
    # Conversion details
    conversion_type = Column(String(50), nullable=False)
    conversion_name = Column(String(255))
    
    # Value
    revenue = Column(Float, default=0.0)
    currency = Column(String(3), default="USD")
    quantity = Column(Integer, default=1)
    
    # Product/Service details
    product_id = Column(String(255))
    product_name = Column(String(255))
    product_category = Column(String(255))
    sku = Column(String(255))
    
    # Form/Lead data
    form_id = Column(UUID(as_uuid=True))
    lead_quality_score = Column(Float, default=0.0)  # 0-100
    
    # Attribution window
    lookback_window = Column(Integer, default=30)  # Days
    
    # Direct attribution (last touch)
    direct_touchpoint_id = Column(UUID(as_uuid=True), ForeignKey("touchpoints.id"))
    direct_channel = Column(String(50))
    direct_source = Column(String(255))
    
    # Multi-touch attribution results
    attribution_model_used = Column(String(50), default=AttributionModel.DATA_DRIVEN)
    attribution_results = Column(JSON, default={})  # Channel credits
    
    # Timing
    time_to_convert = Column(Integer)  # Seconds from first touch
    touchpoints_count = Column(Integer, default=0)
    
    # AI insights
    predicted_ltv = Column(Float, default=0.0)
    cross_sell_opportunity = Column(JSON, default=[])
    retention_probability = Column(Float, default=0.0)  # 0-100
    
    converted_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    visitor = relationship("Visitor", back_populates="conversions")
    touchpoint_attributions = relationship("ConversionTouchpoint", back_populates="conversion")


class ConversionTouchpoint(Base):
    """Many-to-many relationship for multi-touch attribution"""
    __tablename__ = "conversion_touchpoints"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversion_id = Column(UUID(as_uuid=True), ForeignKey("conversions.id"), nullable=False)
    touchpoint_id = Column(UUID(as_uuid=True), ForeignKey("touchpoints.id"), nullable=False)
    
    # Attribution details
    attribution_weight = Column(Float, nullable=False)  # 0-1
    attributed_revenue = Column(Float, default=0.0)
    position_in_journey = Column(Integer)  # 1st, 2nd, etc.
    days_before_conversion = Column(Integer)
    
    # Influence metrics
    influence_score = Column(Float, default=0.0)  # 0-100
    interaction_type = Column(String(50))  # view, click, engage
    
    # Relationships
    conversion = relationship("Conversion", back_populates="touchpoint_attributions")
    touchpoint = relationship("Touchpoint", back_populates="conversions")


class CustomerJourney(Base):
    """Complete customer journey visualization"""
    __tablename__ = "customer_journeys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visitor_id = Column(UUID(as_uuid=True), ForeignKey("visitors.id"), nullable=False)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Journey details
    journey_stage = Column(String(50))  # awareness, consideration, decision, retention
    total_touchpoints = Column(Integer, default=0)
    total_conversions = Column(Integer, default=0)
    
    # Channels used
    channels_touched = Column(JSON, default=[])
    primary_channel = Column(String(50))
    
    # Journey metrics
    journey_duration = Column(Integer)  # Days
    avg_days_between_touches = Column(Float)
    content_consumed = Column(JSON, default=[])
    
    # Revenue
    total_revenue = Column(Float, default=0.0)
    predicted_future_revenue = Column(Float, default=0.0)
    
    # AI insights
    journey_health_score = Column(Float, default=0.0)  # 0-100
    friction_points = Column(JSON, default=[])
    optimization_opportunities = Column(JSON, default=[])
    predicted_next_action = Column(JSON, default={})
    
    # Status
    is_active = Column(Boolean, default=True)
    last_activity_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    visitor = relationship("Visitor", back_populates="journeys")


class AttributionRule(Base):
    """Custom attribution rules and models"""
    __tablename__ = "attribution_rules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Rule details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    model_type = Column(String(50), default=AttributionModel.DATA_DRIVEN)
    
    # Custom weights (for position-based or custom models)
    first_touch_weight = Column(Float, default=0.4)
    last_touch_weight = Column(Float, default=0.4)
    middle_touch_weight = Column(Float, default=0.2)
    
    # Time decay settings
    half_life_days = Column(Integer, default=7)
    
    # Channel-specific rules
    channel_weights = Column(JSON, default={})  # Override weights by channel
    
    # Lookback window
    lookback_window_days = Column(Integer, default=30)
    
    # Filters
    include_channels = Column(JSON, default=[])  # If empty, include all
    exclude_channels = Column(JSON, default=[])
    min_touchpoints = Column(Integer, default=1)
    
    # AI enhancement
    use_machine_learning = Column(Boolean, default=True)
    ml_confidence_threshold = Column(Float, default=0.8)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ConversionGoal(Base):
    """Define and track conversion goals"""
    __tablename__ = "conversion_goals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Goal details
    name = Column(String(255), nullable=False)
    conversion_type = Column(String(50))
    
    # Matching rules
    url_pattern = Column(String(500))  # Regex for URL-based goals
    event_name = Column(String(255))  # For event-based goals
    form_id = Column(UUID(as_uuid=True))  # For form submissions
    
    # Value
    default_value = Column(Float, default=0.0)
    value_type = Column(String(50))  # fixed, dynamic, calculated
    
    # Funnel
    is_funnel_step = Column(Boolean, default=False)
    funnel_order = Column(Integer)
    required_previous_step = Column(UUID(as_uuid=True))
    
    # Tracking
    total_conversions = Column(Integer, default=0)
    total_value = Column(Float, default=0.0)
    conversion_rate = Column(Float, default=0.0)
    
    # AI optimization
    predicted_monthly_conversions = Column(Integer)
    optimization_suggestions = Column(JSON, default=[])
    
    # Status
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CrossDeviceMapping(Base):
    """Track visitors across devices"""
    __tablename__ = "cross_device_mappings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visitor_id = Column(UUID(as_uuid=True), ForeignKey("visitors.id"), nullable=False)
    
    # Device identifiers
    device_fingerprint = Column(String(255), nullable=False)
    device_type = Column(String(50))
    
    # Matching confidence
    confidence_score = Column(Float, default=0.0)  # 0-100
    matching_method = Column(String(50))  # deterministic, probabilistic
    
    # Matching factors
    matching_factors = Column(JSON, default={})  # IP, location, behavior
    
    mapped_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)


class OfflineConversion(Base):
    """Track offline conversions and connect to online journey"""
    __tablename__ = "offline_conversions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Offline identifiers
    transaction_id = Column(String(255))
    store_id = Column(String(255))
    
    # Matching to online
    email = Column(String(255))
    phone = Column(String(50))
    matched_visitor_id = Column(UUID(as_uuid=True), ForeignKey("visitors.id"))
    match_confidence = Column(Float, default=0.0)  # 0-100
    
    # Conversion details
    revenue = Column(Float, default=0.0)
    products = Column(JSON, default=[])
    
    # Attribution
    attributed_campaigns = Column(JSON, default=[])
    attribution_window_hours = Column(Integer, default=168)  # 7 days
    
    occurred_at = Column(DateTime, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)