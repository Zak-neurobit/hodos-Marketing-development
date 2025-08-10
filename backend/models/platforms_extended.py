"""
Extended Platform Models
Support for Bing, Reddit, Pinterest, Snapchat, Twitter/X
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class ExtendedPlatformType(str, Enum):
    """Extended advertising platforms"""
    BING = "bing"
    REDDIT = "reddit"
    PINTEREST = "pinterest"
    SNAPCHAT = "snapchat"
    TWITTER = "twitter"
    

class BingCampaign(Base):
    """Microsoft Advertising (Bing) campaigns"""
    __tablename__ = "bing_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    
    # Bing-specific fields
    bing_campaign_id = Column(String(100))
    import_from_google = Column(Boolean, default=False)
    google_campaign_id = Column(String(100))
    
    # LinkedIn integration
    linkedin_targeting_enabled = Column(Boolean, default=False)
    linkedin_audiences = Column(JSON, default=[])
    
    # B2B features
    company_targeting = Column(JSON, default={})
    job_function_targeting = Column(JSON, default=[])
    industry_targeting = Column(JSON, default=[])
    
    # Audience insights
    audience_income_targeting = Column(JSON, default={})
    in_market_audiences = Column(JSON, default=[])
    
    # Performance
    lower_competition_keywords = Column(JSON, default=[])  # vs Google
    cost_savings_vs_google = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="bing_campaign")


class RedditCampaign(Base):
    """Reddit advertising campaigns"""
    __tablename__ = "reddit_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    
    # Reddit-specific
    reddit_campaign_id = Column(String(100))
    
    # Targeting
    target_subreddits = Column(JSON, default=[])
    interest_targeting = Column(JSON, default=[])
    community_targeting = Column(JSON, default=[])
    
    # Content
    promoted_post_ids = Column(JSON, default=[])
    native_content_style = Column(String(50))  # casual, educational, discussion
    
    # Engagement metrics
    upvote_rate = Column(Float, default=0.0)
    comment_rate = Column(Float, default=0.0)
    awards_received = Column(Integer, default=0)
    
    # Community insights
    subreddit_relevance_scores = Column(JSON, default={})
    best_performing_communities = Column(JSON, default=[])
    
    # Conversation targeting
    conversation_keywords = Column(JSON, default=[])
    sentiment_targeting = Column(String(50))  # positive, neutral, negative
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="reddit_campaign")


class PinterestCampaign(Base):
    """Pinterest advertising campaigns"""
    __tablename__ = "pinterest_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    
    # Pinterest-specific
    pinterest_campaign_id = Column(String(100))
    
    # Visual content
    pin_ids = Column(JSON, default=[])
    board_ids = Column(JSON, default=[])
    
    # Shopping features
    shopping_enabled = Column(Boolean, default=False)
    product_catalog_id = Column(String(100))
    dynamic_retargeting = Column(Boolean, default=False)
    
    # Targeting
    interest_targeting = Column(JSON, default=[])
    keyword_targeting = Column(JSON, default=[])
    shopping_intent_targeting = Column(JSON, default=[])
    
    # Seasonal optimization
    seasonal_trends = Column(JSON, default=[])
    peak_planning_months = Column(Integer, default=3)
    
    # Visual insights
    top_performing_colors = Column(JSON, default=[])
    best_aspect_ratios = Column(JSON, default=[])
    lifestyle_context_score = Column(Float, default=0.0)
    
    # Discovery metrics
    impression_share = Column(Float, default=0.0)
    save_rate = Column(Float, default=0.0)
    closeup_rate = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="pinterest_campaign")


class SnapchatCampaign(Base):
    """Snapchat advertising campaigns"""
    __tablename__ = "snapchat_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    
    # Snapchat-specific
    snapchat_campaign_id = Column(String(100))
    
    # Creative formats
    ad_format = Column(String(50))  # snap_ad, story_ad, collection_ad, ar_lens
    
    # AR features
    ar_lens_enabled = Column(Boolean, default=False)
    ar_lens_id = Column(String(100))
    ar_engagement_rate = Column(Float, default=0.0)
    
    # Targeting
    age_targeting = Column(JSON, default={})
    lifestyle_categories = Column(JSON, default=[])
    custom_audiences = Column(JSON, default=[])
    lookalike_audiences = Column(JSON, default=[])
    
    # Location
    snap_map_enabled = Column(Boolean, default=False)
    location_categories = Column(JSON, default=[])
    
    # Performance
    swipe_up_rate = Column(Float, default=0.0)
    completion_rate = Column(Float, default=0.0)
    share_rate = Column(Float, default=0.0)
    screenshot_rate = Column(Float, default=0.0)
    
    # Gen Z optimization
    trending_sounds_used = Column(JSON, default=[])
    emoji_usage_score = Column(Float, default=0.0)
    authenticity_score = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="snapchat_campaign")


class TwitterCampaign(Base):
    """Twitter/X advertising campaigns"""
    __tablename__ = "twitter_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    
    # Twitter-specific
    twitter_campaign_id = Column(String(100))
    
    # Content
    promoted_tweet_ids = Column(JSON, default=[])
    thread_campaigns = Column(JSON, default=[])
    
    # Targeting
    keyword_targeting = Column(JSON, default=[])
    hashtag_targeting = Column(JSON, default=[])
    conversation_targeting = Column(JSON, default=[])
    event_targeting = Column(JSON, default=[])
    handle_targeting = Column(JSON, default=[])  # Competitor followers
    
    # Real-time features
    trend_jacking_enabled = Column(Boolean, default=False)
    trending_topics_targeted = Column(JSON, default=[])
    real_time_optimization = Column(Boolean, default=True)
    
    # Engagement metrics
    retweet_rate = Column(Float, default=0.0)
    reply_rate = Column(Float, default=0.0)
    quote_tweet_rate = Column(Float, default=0.0)
    follow_rate = Column(Float, default=0.0)
    
    # Conversation insights
    sentiment_score = Column(Float, default=0.0)
    conversation_depth = Column(Integer, default=0)  # Avg replies per tweet
    viral_coefficient = Column(Float, default=0.0)
    
    # B2B features
    professional_targeting = Column(JSON, default={})
    company_follower_targeting = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="twitter_campaign")


class PlatformComparison(Base):
    """Cross-platform performance comparison"""
    __tablename__ = "platform_comparisons"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Comparison period
    comparison_name = Column(String(255))
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    
    # Platforms included
    platforms = Column(JSON, default=[])  # List of platform names
    
    # Unified metrics
    total_spend = Column(Float, default=0.0)
    total_impressions = Column(Integer, default=0)
    total_clicks = Column(Integer, default=0)
    total_conversions = Column(Integer, default=0)
    
    # Platform breakdown
    platform_metrics = Column(JSON, default={})  # Detailed metrics per platform
    
    # AI insights
    best_performing_platform = Column(String(50))
    recommended_budget_shift = Column(JSON, default={})
    optimization_opportunities = Column(JSON, default=[])
    
    # ROI analysis
    platform_roi_ranking = Column(JSON, default=[])
    cross_platform_attribution = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="platform_comparisons")


class ExtendedPlatformAccount(Base):
    """Extended platform account connections"""
    __tablename__ = "extended_platform_accounts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    platform_type = Column(String(50), nullable=False)  # bing, reddit, pinterest, etc.
    
    # Authentication
    account_id = Column(String(255))
    account_name = Column(String(255))
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(DateTime)
    
    # Platform-specific data
    platform_specific_data = Column(JSON, default={})
    
    # Status
    is_active = Column(Boolean, default=True)
    last_synced = Column(DateTime)
    sync_errors = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="extended_platform_accounts")