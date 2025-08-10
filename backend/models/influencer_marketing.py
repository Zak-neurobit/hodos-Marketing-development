"""
Influencer Marketing Models
Revolutionary influencer management that exceeds AspireIQ, CreatorIQ, and all competitors
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class InfluencerStatus(str, Enum):
    """Influencer partnership status"""
    DISCOVERED = "discovered"
    VETTED = "vetted"
    CONTACTED = "contacted"
    NEGOTIATING = "negotiating"
    CONTRACTED = "contracted"
    ACTIVE = "active"
    PAUSED = "paused"
    TERMINATED = "terminated"


class CampaignType(str, Enum):
    """Types of influencer campaigns"""
    SPONSORED_POST = "sponsored_post"
    PRODUCT_REVIEW = "product_review"
    BRAND_AMBASSADOR = "brand_ambassador"
    AFFILIATE = "affiliate"
    EVENT_COVERAGE = "event_coverage"
    TAKEOVER = "takeover"
    GIVEAWAY = "giveaway"
    UGC = "user_generated_content"


class Platform(str, Enum):
    """Social media platforms"""
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    FACEBOOK = "facebook"
    TWITCH = "twitch"
    PINTEREST = "pinterest"
    SNAPCHAT = "snapchat"
    PODCAST = "podcast"
    BLOG = "blog"


class ContentStatus(str, Enum):
    """Content approval status"""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REVISION_REQUESTED = "revision_requested"
    PUBLISHED = "published"
    COMPLETED = "completed"


class Influencer(Base):
    """Influencer profiles with AI-powered insights"""
    __tablename__ = "influencers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Basic info
    full_name = Column(String(255), nullable=False)
    username = Column(String(255))
    email = Column(String(255))
    phone = Column(String(50))
    location = Column(String(255))
    languages = Column(JSON, default=[])
    
    # Platform presence
    platforms = Column(JSON, default={})  # {platform: {handle, followers, engagement_rate}}
    primary_platform = Column(String(50))
    total_reach = Column(Integer, default=0)
    
    # AI-powered insights
    ai_quality_score = Column(Float, default=0.0)  # 0-100
    authenticity_score = Column(Float, default=0.0)  # 0-100
    brand_safety_score = Column(Float, default=0.0)  # 0-100
    audience_quality_score = Column(Float, default=0.0)  # 0-100
    
    # Demographics
    audience_demographics = Column(JSON, default={})  # Age, gender, location, interests
    audience_psychographics = Column(JSON, default={})  # Values, lifestyle, behaviors
    fake_follower_percentage = Column(Float, default=0.0)
    
    # Content analysis
    content_categories = Column(JSON, default=[])
    content_style = Column(JSON, default={})
    posting_frequency = Column(JSON, default={})  # Per platform
    best_performing_content = Column(JSON, default=[])
    
    # Performance metrics
    avg_engagement_rate = Column(Float, default=0.0)
    avg_views = Column(Integer, default=0)
    avg_likes = Column(Integer, default=0)
    avg_comments = Column(Integer, default=0)
    avg_shares = Column(Integer, default=0)
    
    # Commercial data
    estimated_post_value = Column(Float, default=0.0)
    typical_rates = Column(JSON, default={})  # Per content type
    past_brand_partnerships = Column(JSON, default=[])
    competitor_partnerships = Column(JSON, default=[])
    
    # Relationship
    status = Column(String(50), default=InfluencerStatus.DISCOVERED)
    first_contacted_at = Column(DateTime)
    last_contacted_at = Column(DateTime)
    notes = Column(Text)
    tags = Column(JSON, default=[])
    
    # Compliance
    ftc_compliant = Column(Boolean, default=None)
    has_media_kit = Column(Boolean, default=False)
    has_signed_agreement = Column(Boolean, default=False)
    
    # AI predictions
    predicted_roi = Column(Float, default=0.0)
    likelihood_to_collaborate = Column(Float, default=0.0)  # 0-100
    recommended_campaign_types = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaigns = relationship("InfluencerCampaignParticipant", back_populates="influencer")
    content = relationship("InfluencerContent", back_populates="influencer")
    conversations = relationship("InfluencerConversation", back_populates="influencer")
    contracts = relationship("InfluencerContract", back_populates="influencer")


class InfluencerCampaign(Base):
    """Influencer marketing campaigns"""
    __tablename__ = "influencer_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Campaign details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    campaign_type = Column(String(50), default=CampaignType.SPONSORED_POST)
    objectives = Column(JSON, default=[])
    
    # Targeting
    target_audience = Column(JSON, default={})
    target_platforms = Column(JSON, default=[])
    target_locations = Column(JSON, default=[])
    min_followers = Column(Integer)
    max_followers = Column(Integer)
    min_engagement_rate = Column(Float)
    
    # Budget
    total_budget = Column(Float, default=0.0)
    allocated_budget = Column(Float, default=0.0)
    spent_budget = Column(Float, default=0.0)
    payment_structure = Column(JSON, default={})  # Fixed, performance-based, hybrid
    
    # Content requirements
    content_guidelines = Column(Text)
    hashtags = Column(JSON, default=[])
    mentions = Column(JSON, default=[])
    required_disclosures = Column(JSON, default=[])
    content_approval_required = Column(Boolean, default=True)
    
    # Timeline
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    content_deadline = Column(DateTime)
    
    # Performance goals
    target_reach = Column(Integer)
    target_engagement = Column(Integer)
    target_conversions = Column(Integer)
    target_roi = Column(Float)
    
    # Actual performance
    total_reach = Column(Integer, default=0)
    total_impressions = Column(Integer, default=0)
    total_engagement = Column(Integer, default=0)
    total_clicks = Column(Integer, default=0)
    total_conversions = Column(Integer, default=0)
    actual_roi = Column(Float, default=0.0)
    
    # AI insights
    ai_recommended_influencers = Column(JSON, default=[])
    predicted_performance = Column(JSON, default={})
    optimization_suggestions = Column(JSON, default=[])
    
    # Status
    status = Column(String(50), default="draft")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    participants = relationship("InfluencerCampaignParticipant", back_populates="campaign")
    content = relationship("InfluencerContent", back_populates="campaign")


class InfluencerCampaignParticipant(Base):
    """Influencers participating in campaigns"""
    __tablename__ = "influencer_campaign_participants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("influencer_campaigns.id"), nullable=False)
    influencer_id = Column(UUID(as_uuid=True), ForeignKey("influencers.id"), nullable=False)
    
    # Participation details
    status = Column(String(50), default="invited")  # invited, accepted, declined, active, completed
    invited_at = Column(DateTime)
    responded_at = Column(DateTime)
    
    # Agreement
    agreed_rate = Column(Float)
    agreed_deliverables = Column(JSON, default=[])
    special_terms = Column(Text)
    contract_id = Column(UUID(as_uuid=True), ForeignKey("influencer_contracts.id"))
    
    # Performance
    content_delivered = Column(Integer, default=0)
    total_reach = Column(Integer, default=0)
    total_engagement = Column(Integer, default=0)
    conversions_generated = Column(Integer, default=0)
    
    # Payment
    payment_status = Column(String(50), default="pending")  # pending, partial, completed
    amount_paid = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    campaign = relationship("InfluencerCampaign", back_populates="participants")
    influencer = relationship("Influencer", back_populates="campaigns")
    content = relationship("InfluencerContent", back_populates="participant")


class InfluencerContent(Base):
    """Content created by influencers"""
    __tablename__ = "influencer_content"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("influencer_campaigns.id"), nullable=False)
    influencer_id = Column(UUID(as_uuid=True), ForeignKey("influencers.id"), nullable=False)
    participant_id = Column(UUID(as_uuid=True), ForeignKey("influencer_campaign_participants.id"))
    
    # Content details
    platform = Column(String(50), nullable=False)
    content_type = Column(String(50))  # post, story, reel, video, etc.
    content_url = Column(String(500))
    caption = Column(Text)
    media_urls = Column(JSON, default=[])
    
    # Approval workflow
    status = Column(String(50), default=ContentStatus.DRAFT)
    submitted_at = Column(DateTime)
    approved_at = Column(DateTime)
    approved_by = Column(UUID(as_uuid=True))
    revision_notes = Column(Text)
    
    # Publishing
    scheduled_at = Column(DateTime)
    published_at = Column(DateTime)
    
    # Performance metrics
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    saves = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    
    # Engagement metrics
    engagement_rate = Column(Float, default=0.0)
    sentiment_score = Column(Float, default=0.0)  # -1 to 1
    authenticity_score = Column(Float, default=0.0)  # 0-100
    
    # AI analysis
    ai_quality_score = Column(Float, default=0.0)  # 0-100
    brand_alignment_score = Column(Float, default=0.0)  # 0-100
    predicted_performance = Column(JSON, default={})
    improvement_suggestions = Column(JSON, default=[])
    
    # Compliance
    has_required_disclosures = Column(Boolean, default=False)
    ftc_compliant = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("InfluencerCampaign", back_populates="content")
    influencer = relationship("Influencer", back_populates="content")
    participant = relationship("InfluencerCampaignParticipant", back_populates="content")


class InfluencerConversation(Base):
    """Communication with influencers"""
    __tablename__ = "influencer_conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    influencer_id = Column(UUID(as_uuid=True), ForeignKey("influencers.id"), nullable=False)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Conversation details
    channel = Column(String(50))  # email, dm, platform_message
    subject = Column(String(500))
    
    # Messages
    messages = Column(JSON, default=[])  # Array of message objects
    last_message_at = Column(DateTime)
    last_message_from = Column(String(50))  # brand or influencer
    
    # AI features
    ai_suggested_responses = Column(JSON, default=[])
    sentiment_analysis = Column(JSON, default={})
    negotiation_insights = Column(JSON, default={})
    
    # Status
    status = Column(String(50), default="open")  # open, waiting, closed
    assigned_to = Column(UUID(as_uuid=True))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    influencer = relationship("Influencer", back_populates="conversations")


class InfluencerContract(Base):
    """Legal agreements with influencers"""
    __tablename__ = "influencer_contracts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    influencer_id = Column(UUID(as_uuid=True), ForeignKey("influencers.id"), nullable=False)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Contract details
    contract_type = Column(String(100))
    title = Column(String(500))
    terms = Column(Text)
    
    # Compensation
    compensation_amount = Column(Float)
    compensation_type = Column(String(50))  # fixed, performance, hybrid
    payment_terms = Column(JSON, default={})
    
    # Deliverables
    deliverables = Column(JSON, default=[])
    exclusivity_terms = Column(JSON, default={})
    usage_rights = Column(JSON, default={})
    
    # Timeline
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    
    # Signatures
    sent_for_signature_at = Column(DateTime)
    brand_signed_at = Column(DateTime)
    influencer_signed_at = Column(DateTime)
    
    # Document
    document_url = Column(String(500))
    
    # Status
    status = Column(String(50), default="draft")  # draft, sent, signed, active, expired
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    influencer = relationship("Influencer", back_populates="contracts")


class InfluencerDiscovery(Base):
    """AI-powered influencer discovery searches"""
    __tablename__ = "influencer_discoveries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Search parameters
    search_name = Column(String(255))
    keywords = Column(JSON, default=[])
    hashtags = Column(JSON, default=[])
    platforms = Column(JSON, default=[])
    
    # Filters
    follower_range = Column(JSON, default={})  # {min, max}
    engagement_rate_min = Column(Float)
    location_filters = Column(JSON, default=[])
    language_filters = Column(JSON, default=[])
    category_filters = Column(JSON, default=[])
    
    # AI parameters
    brand_fit_keywords = Column(JSON, default=[])
    exclude_keywords = Column(JSON, default=[])
    competitor_analysis = Column(Boolean, default=False)
    
    # Results
    influencers_found = Column(Integer, default=0)
    influencers_vetted = Column(Integer, default=0)
    influencers_contacted = Column(Integer, default=0)
    
    # Status
    status = Column(String(50), default="pending")  # pending, running, completed
    
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)