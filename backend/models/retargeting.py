"""
Advanced Retargeting Models
Database models for AI-powered retargeting campaigns
"""

from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, JSON, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
import uuid
from datetime import datetime
import enum

from core.database import Base


class RetargetingStrategyType(str, enum.Enum):
    """Types of retargeting strategies"""
    CART_ABANDONMENT = "cart_abandonment"
    BROWSE_ABANDONMENT = "browse_abandonment"
    POST_PURCHASE = "post_purchase"
    WIN_BACK = "win_back"
    CROSS_SELL = "cross_sell"
    UPSELL = "upsell"
    LOYALTY = "loyalty"
    PREDICTIVE_CHURN = "predictive_churn"
    LOOKALIKE = "lookalike"
    SEQUENTIAL = "sequential"
    DYNAMIC_CREATIVE = "dynamic_creative"
    WEATHER_BASED = "weather_based"
    LOCATION_BASED = "location_based"
    BEHAVIORAL_TRIGGER = "behavioral_trigger"
    SENTIMENT_BASED = "sentiment_based"


class AudienceType(str, enum.Enum):
    """Types of retargeting audiences"""
    BEHAVIORAL = "behavioral"
    PREDICTIVE = "predictive"
    LOOKALIKE = "lookalike"
    CUSTOM = "custom"
    DYNAMIC = "dynamic"
    LIFECYCLE = "lifecycle"
    ENGAGEMENT = "engagement"


class RetargetingCampaign(Base):
    """Advanced retargeting campaign with AI optimization"""
    __tablename__ = "retargeting_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)
    
    # Campaign details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    strategy_type = Column(SQLEnum(RetargetingStrategyType), nullable=False)
    
    # Targeting configuration
    target_audiences = Column(JSON)  # List of audience IDs
    target_segments = Column(JSON)  # List of segment IDs
    exclusion_audiences = Column(JSON)  # Audiences to exclude
    
    # Creative configuration
    creative_sets = Column(JSON)  # Dynamic creative configurations
    personalization_rules = Column(JSON)  # Rules for personalization
    
    # Channel configuration
    channel_config = Column(JSON)  # {channel: settings}
    cross_channel_sync = Column(Boolean, default=True)
    
    # Budget and bidding
    budget_allocation = Column(JSON)  # {segment/channel: budget}
    bidding_strategy = Column(String(50))
    optimization_goal = Column(String(50))
    
    # ML configuration
    ml_optimization_enabled = Column(Boolean, default=True)
    predictive_config = Column(JSON)  # ML model settings
    sequence_config = Column(JSON)  # For sequential campaigns
    dco_config = Column(JSON)  # Dynamic creative optimization
    weather_config = Column(JSON)  # Weather-based settings
    
    # Performance tracking
    performance_metrics = Column(JSON)
    optimization_history = Column(JSON)
    
    # Settings
    settings = Column(JSON)  # Frequency caps, scheduling, etc.
    
    # Status
    status = Column(String(50), default="draft")
    is_active = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    launched_at = Column(DateTime)
    
    # Relationships
    audiences = relationship("RetargetingAudience", back_populates="campaigns", secondary="campaign_audiences")
    segments = relationship("RetargetingSegment", back_populates="campaigns", secondary="campaign_segments")
    creatives = relationship("RetargetingCreative", back_populates="campaign")


class RetargetingAudience(Base):
    """AI-powered retargeting audience"""
    __tablename__ = "retargeting_audiences"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(String(255), nullable=False, index=True)
    
    # Audience details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    audience_type = Column(SQLEnum(AudienceType), nullable=False)
    
    # Audience definition
    criteria = Column(JSON)  # Behavioral criteria
    segment_ids = Column(ARRAY(UUID))  # Component segments
    base_audience_id = Column(UUID(as_uuid=True))  # For lookalikes
    
    # Size and quality
    size = Column(Integer, default=0)
    estimated_reach = Column(Integer)
    quality_score = Column(Float)  # 0-1 score
    
    # ML insights
    ml_insights = Column(JSON)  # Clustering results, predictions, etc.
    predictive_scores = Column(JSON)  # LTV, churn risk, etc.
    behavioral_patterns = Column(JSON)  # Identified patterns
    
    # Update settings
    refresh_frequency = Column(String(50))  # hourly, daily, weekly
    last_refreshed = Column(DateTime)
    
    # Status
    status = Column(String(50), default="active")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaigns = relationship("RetargetingCampaign", back_populates="audiences", secondary="campaign_audiences")
    segments = relationship("RetargetingSegment", back_populates="audience")


class RetargetingSegment(Base):
    """Micro-segment within an audience"""
    __tablename__ = "retargeting_segments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audience_id = Column(UUID(as_uuid=True), ForeignKey("retargeting_audiences.id"))
    
    # Segment details
    name = Column(String(255), nullable=False)
    characteristics = Column(JSON)  # Key traits
    
    # Customer data
    customer_ids = Column(ARRAY(UUID))
    size = Column(Integer, default=0)
    
    # Behavioral data
    avg_engagement_score = Column(Float)
    avg_purchase_frequency = Column(Float)
    avg_order_value = Column(Float)
    dominant_channels = Column(ARRAY(String))
    
    # Predictive data
    avg_ltv_prediction = Column(Float)
    avg_churn_risk = Column(Float)
    purchase_probability = Column(Float)
    
    # Optimization data
    best_send_times = Column(JSON)  # {channel: [times]}
    preferred_content_types = Column(ARRAY(String))
    responsive_to_discounts = Column(Boolean)
    
    # Performance
    conversion_rate = Column(Float)
    engagement_rate = Column(Float)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    audience = relationship("RetargetingAudience", back_populates="segments")
    campaigns = relationship("RetargetingCampaign", back_populates="segments", secondary="campaign_segments")


class AudienceBehavior(Base):
    """Detailed behavioral tracking for audience members"""
    __tablename__ = "audience_behaviors"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    audience_id = Column(UUID(as_uuid=True), ForeignKey("retargeting_audiences.id"))
    
    # Behavioral metrics
    page_views = Column(Integer, default=0)
    time_on_site = Column(Integer)  # seconds
    pages_per_session = Column(Float)
    bounce_rate = Column(Float)
    
    # Engagement metrics
    email_opens = Column(Integer, default=0)
    email_clicks = Column(Integer, default=0)
    ad_impressions = Column(Integer, default=0)
    ad_clicks = Column(Integer, default=0)
    
    # Commerce behavior
    cart_additions = Column(Integer, default=0)
    cart_abandonments = Column(Integer, default=0)
    purchases = Column(Integer, default=0)
    total_revenue = Column(Float, default=0.0)
    
    # Advanced behaviors
    content_preferences = Column(JSON)  # {type: engagement_score}
    device_usage = Column(JSON)  # {device: usage_percentage}
    channel_preferences = Column(JSON)  # {channel: preference_score}
    
    # Temporal patterns
    active_hours = Column(ARRAY(Integer))  # Hours of day
    active_days = Column(ARRAY(Integer))  # Days of week
    seasonal_patterns = Column(JSON)
    
    # Calculated scores
    engagement_score = Column(Float)
    purchase_intent_score = Column(Float)
    loyalty_score = Column(Float)
    
    # Timestamps
    first_seen = Column(DateTime)
    last_seen = Column(DateTime)
    last_purchase = Column(DateTime)
    
    # Relationships
    customer = relationship("Customer")
    audience = relationship("RetargetingAudience")
    predictive_scores = relationship("PredictiveScore", back_populates="behavior")


class PredictiveScore(Base):
    """ML-generated predictive scores for customers"""
    __tablename__ = "predictive_scores"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    behavior_id = Column(UUID(as_uuid=True), ForeignKey("audience_behaviors.id"))
    
    # Predictive scores
    churn_probability = Column(Float)  # 0-1
    ltv_prediction = Column(Float)  # Dollar amount
    next_purchase_days = Column(Integer)  # Days until next purchase
    
    # Category affinities
    category_affinities = Column(JSON)  # {category: affinity_score}
    brand_affinities = Column(JSON)  # {brand: affinity_score}
    
    # Channel propensities
    channel_propensities = Column(JSON)  # {channel: propensity_score}
    
    # Offer responsiveness
    discount_sensitivity = Column(Float)  # 0-1
    free_shipping_sensitivity = Column(Float)  # 0-1
    bundle_affinity = Column(Float)  # 0-1
    
    # Content preferences
    content_type_preferences = Column(JSON)  # {type: preference_score}
    message_tone_preferences = Column(JSON)  # {tone: preference_score}
    
    # Model metadata
    model_version = Column(String(50))
    confidence_scores = Column(JSON)  # {metric: confidence}
    
    # Timestamps
    calculated_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
    
    # Relationships
    customer = relationship("Customer")
    behavior = relationship("AudienceBehavior", back_populates="predictive_scores")


class RetargetingCreative(Base):
    """Dynamic creative for retargeting campaigns"""
    __tablename__ = "retargeting_creatives"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("retargeting_campaigns.id"))
    
    # Creative details
    name = Column(String(255))
    creative_type = Column(String(50))  # image, video, carousel, collection
    
    # Dynamic elements
    headline_variations = Column(JSON)  # List of headlines
    description_variations = Column(JSON)  # List of descriptions
    cta_variations = Column(JSON)  # List of CTAs
    
    # Visual elements
    image_urls = Column(JSON)  # List of image URLs
    video_urls = Column(JSON)  # List of video URLs
    
    # Personalization
    personalization_tokens = Column(JSON)  # Available tokens
    dynamic_product_feed = Column(Boolean, default=False)
    
    # Design elements
    layout_template = Column(String(100))
    color_scheme = Column(JSON)
    font_styles = Column(JSON)
    
    # Targeting rules
    segment_targeting = Column(JSON)  # {segment_id: creative_config}
    behavioral_triggers = Column(JSON)  # {behavior: creative_variation}
    
    # Performance data
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    engagement_rate = Column(Float)
    
    # ML optimization
    performance_predictions = Column(JSON)  # {metric: predicted_value}
    optimal_combinations = Column(JSON)  # Best performing combinations
    
    # Status
    status = Column(String(50), default="active")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("RetargetingCampaign", back_populates="creatives")


# Association tables
campaign_audiences = Table(
    'campaign_audiences',
    Base.metadata,
    Column('campaign_id', UUID(as_uuid=True), ForeignKey('retargeting_campaigns.id')),
    Column('audience_id', UUID(as_uuid=True), ForeignKey('retargeting_audiences.id'))
)

campaign_segments = Table(
    'campaign_segments',
    Base.metadata,
    Column('campaign_id', UUID(as_uuid=True), ForeignKey('retargeting_campaigns.id')),
    Column('segment_id', UUID(as_uuid=True), ForeignKey('retargeting_segments.id'))
)