from uuid import uuid4
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Enum, Float, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from core.database import Base


class CampaignStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class Platform(str, enum.Enum):
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    GOOGLE = "google"
    TIKTOK = "tiktok"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    BING = "bing"
    REDDIT = "reddit"
    PINTEREST = "pinterest"
    SNAPCHAT = "snapchat"


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    name = Column(String(255), nullable=False)
    platform = Column(Enum(Platform), nullable=False)
    platform_campaign_id = Column(String(255))
    status = Column(Enum(CampaignStatus), default=CampaignStatus.DRAFT)
    ad_account_id = Column(UUID(as_uuid=True), ForeignKey("ad_accounts.id"))
    
    # Budget
    daily_budget = Column(Float)
    lifetime_budget = Column(Float)
    
    # Performance Metrics
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    spend = Column(Float, default=0.0)
    
    # Configuration
    config = Column(JSON, nullable=False)
    targeting = Column(JSON, default={})
    
    # Optimization Settings
    auto_optimize = Column(JSON, default={"enabled": False})
    optimization_rules = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="campaigns")
    ad_account = relationship("AdAccount", back_populates="campaigns")
    ad_sets = relationship("AdSet", back_populates="campaign")
    optimization_logs = relationship("OptimizationLog", back_populates="campaign")
    predictions = relationship("Prediction", back_populates="campaign")
    automated_creatives = relationship("AutomatedCreative", back_populates="campaign")
    ai_insights = relationship("AIInsight", back_populates="campaign")
    anomalies = relationship("PerformanceAnomaly", back_populates="campaign")
    
    # Extended platform relationships
    bing_campaign = relationship("BingCampaign", back_populates="campaign", uselist=False)
    reddit_campaign = relationship("RedditCampaign", back_populates="campaign", uselist=False)
    pinterest_campaign = relationship("PinterestCampaign", back_populates="campaign", uselist=False)
    snapchat_campaign = relationship("SnapchatCampaign", back_populates="campaign", uselist=False)
    twitter_campaign = relationship("TwitterCampaign", back_populates="campaign", uselist=False)


class AdSet(Base):
    __tablename__ = "ad_sets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    name = Column(String(255), nullable=False)
    platform_adset_id = Column(String(255))
    status = Column(Enum(CampaignStatus), default=CampaignStatus.DRAFT)
    
    daily_budget = Column(Float)
    targeting = Column(JSON, default={})
    schedule = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="ad_sets")
    ads = relationship("Ad", back_populates="ad_set")


class Ad(Base):
    __tablename__ = "ads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    ad_set_id = Column(UUID(as_uuid=True), ForeignKey("ad_sets.id"), nullable=False)
    name = Column(String(255), nullable=False)
    platform_ad_id = Column(String(255))
    status = Column(Enum(CampaignStatus), default=CampaignStatus.DRAFT)
    
    # Creative
    headline = Column(String(500))
    body = Column(String(2000))
    call_to_action = Column(String(100))
    media_urls = Column(JSON, default=[])
    
    # Performance
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    spend = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    ad_set = relationship("AdSet", back_populates="ads")