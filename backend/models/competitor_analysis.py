"""
Competitor Analysis & Monitoring Models
Revolutionary AI-powered competitive intelligence that exceeds all existing solutions
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class CompetitorStatus(str, Enum):
    """Competitor monitoring status"""
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class MonitoringFrequency(str, Enum):
    """How often to check competitor data"""
    REAL_TIME = "real_time"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"


class DataSource(str, Enum):
    """Sources for competitor data"""
    WEBSITE = "website"
    SOCIAL_MEDIA = "social_media"
    ADS = "ads"
    SEO = "seo"
    REVIEWS = "reviews"
    NEWS = "news"
    PATENTS = "patents"
    JOB_POSTINGS = "job_postings"
    FINANCIAL = "financial"
    PRODUCT_UPDATES = "product_updates"


class AlertType(str, Enum):
    """Types of competitive alerts"""
    PRICE_CHANGE = "price_change"
    NEW_PRODUCT = "new_product"
    NEW_FEATURE = "new_feature"
    CAMPAIGN_LAUNCH = "campaign_launch"
    CONTENT_UPDATE = "content_update"
    RANKING_CHANGE = "ranking_change"
    REVIEW_SPIKE = "review_spike"
    SOCIAL_MENTION = "social_mention"
    EXECUTIVE_CHANGE = "executive_change"
    FUNDING_EVENT = "funding_event"


class Competitor(Base):
    """Competitor profile with AI monitoring"""
    __tablename__ = "competitors"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Basic info
    name = Column(String(255), nullable=False)
    domain = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Company details
    company_size = Column(String(50))  # 1-10, 11-50, 51-200, etc.
    founded_year = Column(Integer)
    headquarters = Column(String(255))
    industry = Column(String(100))
    
    # Monitoring settings
    status = Column(String(50), default=CompetitorStatus.ACTIVE)
    monitoring_frequency = Column(String(50), default=MonitoringFrequency.DAILY)
    data_sources = Column(JSON, default=["website", "social_media", "ads"])
    
    # Competitive positioning
    market_position = Column(String(50))  # leader, challenger, follower, niche
    estimated_revenue = Column(Float)
    estimated_market_share = Column(Float)
    
    # AI insights
    threat_level = Column(Integer, default=50)  # 0-100
    innovation_score = Column(Float, default=0.0)  # 0-100
    marketing_effectiveness = Column(Float, default=0.0)  # 0-100
    customer_satisfaction = Column(Float, default=0.0)  # 0-100
    
    # Key differentiators
    strengths = Column(JSON, default=[])
    weaknesses = Column(JSON, default=[])
    opportunities = Column(JSON, default=[])
    threats = Column(JSON, default=[])
    
    # Tracking metrics
    total_mentions = Column(Integer, default=0)
    sentiment_score = Column(Float, default=0.0)  # -100 to 100
    share_of_voice = Column(Float, default=0.0)  # Percentage
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_analyzed_at = Column(DateTime)
    
    # Relationships
    products = relationship("CompetitorProduct", back_populates="competitor", cascade="all, delete-orphan")
    campaigns = relationship("CompetitorCampaign", back_populates="competitor", cascade="all, delete-orphan")
    content = relationship("CompetitorContent", back_populates="competitor", cascade="all, delete-orphan")
    rankings = relationship("CompetitorRanking", back_populates="competitor", cascade="all, delete-orphan")
    alerts = relationship("CompetitorAlert", back_populates="competitor", cascade="all, delete-orphan")
    snapshots = relationship("CompetitorSnapshot", back_populates="competitor", cascade="all, delete-orphan")


class CompetitorProduct(Base):
    """Track competitor products and pricing"""
    __tablename__ = "competitor_products"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    competitor_id = Column(UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False)
    
    # Product info
    name = Column(String(255), nullable=False)
    category = Column(String(100))
    description = Column(Text)
    
    # Pricing
    price = Column(Float)
    currency = Column(String(3), default="USD")
    pricing_model = Column(String(50))  # one-time, subscription, usage-based
    free_trial = Column(Boolean, default=False)
    free_plan = Column(Boolean, default=False)
    
    # Features
    key_features = Column(JSON, default=[])
    target_audience = Column(JSON, default=[])
    integrations = Column(JSON, default=[])
    
    # Performance metrics
    estimated_users = Column(Integer)
    growth_rate = Column(Float)  # Percentage
    market_share = Column(Float)  # Percentage in category
    
    # AI analysis
    competitive_score = Column(Float, default=0.0)  # 0-100
    innovation_rating = Column(Float, default=0.0)  # 0-100
    value_proposition = Column(Text)
    positioning_analysis = Column(Text)
    
    # Tracking
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_updated_at = Column(DateTime, default=datetime.utcnow)
    price_history = Column(JSON, default=[])  # Array of {date, price}
    
    # Relationships
    competitor = relationship("Competitor", back_populates="products")


class CompetitorCampaign(Base):
    """Track competitor marketing campaigns"""
    __tablename__ = "competitor_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    competitor_id = Column(UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False)
    
    # Campaign details
    name = Column(String(255))
    campaign_type = Column(String(50))  # ppc, social, content, email, etc.
    channels = Column(JSON, default=[])
    
    # Timing
    detected_at = Column(DateTime, default=datetime.utcnow)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    is_active = Column(Boolean, default=True)
    
    # Creative elements
    headlines = Column(JSON, default=[])
    ad_copy = Column(JSON, default=[])
    visuals = Column(JSON, default=[])  # URLs to screenshots
    landing_pages = Column(JSON, default=[])
    
    # Targeting
    target_keywords = Column(JSON, default=[])
    target_audience = Column(JSON, default={})
    geographic_targets = Column(JSON, default=[])
    
    # Performance estimates
    estimated_spend = Column(Float)
    estimated_impressions = Column(Integer)
    estimated_clicks = Column(Integer)
    engagement_rate = Column(Float)
    
    # AI analysis
    effectiveness_score = Column(Float, default=0.0)  # 0-100
    creativity_score = Column(Float, default=0.0)  # 0-100
    messaging_analysis = Column(Text)
    strategy_insights = Column(Text)
    recommended_counter_strategy = Column(Text)
    
    # Relationships
    competitor = relationship("Competitor", back_populates="campaigns")


class CompetitorContent(Base):
    """Track competitor content and SEO"""
    __tablename__ = "competitor_content"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    competitor_id = Column(UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False)
    
    # Content details
    url = Column(String(500), nullable=False)
    title = Column(String(500))
    content_type = Column(String(50))  # blog, video, podcast, whitepaper, etc.
    topic = Column(String(255))
    
    # Publishing info
    published_at = Column(DateTime)
    author = Column(String(255))
    
    # SEO metrics
    target_keywords = Column(JSON, default=[])
    meta_description = Column(Text)
    word_count = Column(Integer)
    readability_score = Column(Float)
    
    # Performance
    estimated_traffic = Column(Integer)
    social_shares = Column(Integer)
    backlinks_count = Column(Integer)
    engagement_metrics = Column(JSON, default={})
    
    # AI analysis
    content_quality_score = Column(Float, default=0.0)  # 0-100
    seo_optimization_score = Column(Float, default=0.0)  # 0-100
    topic_relevance = Column(Float, default=0.0)  # 0-100
    key_insights = Column(JSON, default=[])
    content_gaps = Column(JSON, default=[])  # What they missed
    
    detected_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    competitor = relationship("Competitor", back_populates="content")


class CompetitorRanking(Base):
    """Track competitor search rankings"""
    __tablename__ = "competitor_rankings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    competitor_id = Column(UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False)
    
    # Ranking data
    keyword = Column(String(255), nullable=False)
    position = Column(Integer)
    previous_position = Column(Integer)
    position_change = Column(Integer)
    
    # Search metrics
    search_volume = Column(Integer)
    difficulty = Column(Float)  # 0-100
    cpc = Column(Float)
    
    # SERP features
    has_featured_snippet = Column(Boolean, default=False)
    has_site_links = Column(Boolean, default=False)
    has_knowledge_panel = Column(Boolean, default=False)
    
    # Tracking
    checked_at = Column(DateTime, default=datetime.utcnow)
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    competitor = relationship("Competitor", back_populates="rankings")


class CompetitorAlert(Base):
    """Real-time competitive intelligence alerts"""
    __tablename__ = "competitor_alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    competitor_id = Column(UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False)
    
    # Alert details
    alert_type = Column(String(50), nullable=False)
    severity = Column(String(20))  # low, medium, high, critical
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Alert data
    data = Column(JSON, default={})
    source = Column(String(50))
    source_url = Column(String(500))
    
    # Impact assessment
    business_impact = Column(Text)
    recommended_actions = Column(JSON, default=[])
    urgency_score = Column(Integer, default=50)  # 0-100
    
    # Status
    is_read = Column(Boolean, default=False)
    is_actioned = Column(Boolean, default=False)
    action_taken = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    read_at = Column(DateTime)
    actioned_at = Column(DateTime)
    
    # Relationships
    competitor = relationship("Competitor", back_populates="alerts")


class CompetitorSnapshot(Base):
    """Historical snapshots of competitor data"""
    __tablename__ = "competitor_snapshots"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    competitor_id = Column(UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False)
    
    # Snapshot timing
    snapshot_date = Column(DateTime, default=datetime.utcnow)
    snapshot_type = Column(String(50))  # daily, weekly, monthly, triggered
    
    # Metrics snapshot
    metrics = Column(JSON, nullable=False)  # All tracked metrics at this point
    
    # Key changes
    significant_changes = Column(JSON, default=[])
    
    # AI insights
    market_analysis = Column(Text)
    competitive_threats = Column(JSON, default=[])
    opportunities_identified = Column(JSON, default=[])
    
    # Relationships
    competitor = relationship("Competitor", back_populates="snapshots")


class MarketIntelligence(Base):
    """Overall market intelligence and trends"""
    __tablename__ = "market_intelligence"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Market overview
    industry = Column(String(100), nullable=False)
    market_size = Column(Float)
    growth_rate = Column(Float)
    
    # Trend analysis
    trending_topics = Column(JSON, default=[])
    emerging_technologies = Column(JSON, default=[])
    changing_regulations = Column(JSON, default=[])
    
    # Competitive landscape
    market_leaders = Column(JSON, default=[])
    market_share_distribution = Column(JSON, default={})
    competitive_dynamics = Column(Text)
    
    # Customer insights
    buyer_behavior_trends = Column(JSON, default=[])
    unmet_needs = Column(JSON, default=[])
    satisfaction_drivers = Column(JSON, default=[])
    
    # Strategic recommendations
    market_opportunities = Column(JSON, default=[])
    threat_assessment = Column(JSON, default=[])
    strategic_priorities = Column(JSON, default=[])
    
    # AI predictions
    market_forecast = Column(JSON, default={})
    disruption_probability = Column(Float, default=0.0)  # 0-100
    recommended_positioning = Column(Text)
    
    generated_at = Column(DateTime, default=datetime.utcnow)
    valid_until = Column(DateTime)


class CompetitiveBenchmark(Base):
    """Benchmark performance against competitors"""
    __tablename__ = "competitive_benchmarks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Benchmark details
    name = Column(String(255), nullable=False)
    category = Column(String(100))  # pricing, features, performance, etc.
    
    # Comparison data
    our_score = Column(Float, default=0.0)
    industry_average = Column(Float, default=0.0)
    leader_score = Column(Float, default=0.0)
    
    # Detailed comparison
    comparison_metrics = Column(JSON, default={})  # Metric -> {us, competitors}
    
    # Gap analysis
    gaps_identified = Column(JSON, default=[])
    improvement_areas = Column(JSON, default=[])
    competitive_advantages = Column(JSON, default=[])
    
    # Action plan
    recommended_initiatives = Column(JSON, default=[])
    priority_level = Column(String(20))  # low, medium, high, critical
    estimated_impact = Column(Float)  # Expected improvement
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)