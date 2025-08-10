"""
Backlink Strategy Models
Aggressive link building system that dominates SERPs
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class LinkType(str, Enum):
    """Types of backlinks"""
    GUEST_POST = "guest_post"
    EDITORIAL = "editorial"
    RESOURCE_PAGE = "resource_page"
    BROKEN_LINK = "broken_link"
    DIRECTORY = "directory"
    CITATION = "citation"
    PRESS_RELEASE = "press_release"
    SCHOLARSHIP = "scholarship"
    PARTNERSHIP = "partnership"
    HARO = "haro"
    PODCAST = "podcast"
    INFOGRAPHIC = "infographic"
    TOOL = "tool"
    CASE_STUDY = "case_study"
    TESTIMONIAL = "testimonial"
    FORUM = "forum"
    SOCIAL = "social"
    VIDEO = "video"


class OutreachStatus(str, Enum):
    """Outreach campaign status"""
    PROSPECT = "prospect"
    CONTACTED = "contacted"
    NEGOTIATING = "negotiating"
    CONTENT_CREATION = "content_creation"
    PUBLISHED = "published"
    REJECTED = "rejected"
    NO_RESPONSE = "no_response"
    FOLLOW_UP = "follow_up"


class LinkQuality(str, Enum):
    """Link quality tiers"""
    PREMIUM = "premium"  # DR 70+, major publications
    HIGH = "high"        # DR 50-69, authority sites
    MEDIUM = "medium"    # DR 30-49, niche authority
    LOW = "low"          # DR 10-29, relevant sites
    TOXIC = "toxic"      # Avoid these


class BacklinkStrategy(Base):
    """Master backlink strategy for a business"""
    __tablename__ = "backlink_strategies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Business details
    business_name = Column(String(255), nullable=False)
    business_type = Column(String(100))  # attorney, saas, ecommerce, etc.
    target_keywords = Column(JSON, default=[])
    competitors = Column(JSON, default=[])
    
    # Strategy configuration
    monthly_link_target = Column(Integer, default=50)
    quality_distribution = Column(JSON, default={
        "premium": 10,
        "high": 30,
        "medium": 40,
        "low": 20
    })
    
    # Budget
    monthly_budget = Column(Float, default=5000.0)
    cost_per_link_target = Column(JSON, default={})
    
    # Attorney-specific tactics
    legal_directories = Column(JSON, default=[])
    bar_associations = Column(JSON, default=[])
    legal_publications = Column(JSON, default=[])
    case_result_sites = Column(JSON, default=[])
    
    # Universal tactics
    industry_publications = Column(JSON, default=[])
    local_citations = Column(JSON, default=[])
    resource_pages = Column(JSON, default=[])
    
    # AI features
    ai_outreach_enabled = Column(Boolean, default=True)
    ai_content_generation = Column(Boolean, default=True)
    ai_prospect_scoring = Column(Boolean, default=True)
    
    # Performance metrics
    total_links_built = Column(Integer, default=0)
    avg_domain_rating = Column(Float, default=0.0)
    total_referring_domains = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaigns = relationship("LinkBuildingCampaign", back_populates="strategy", cascade="all, delete-orphan")
    link_targets = relationship("LinkTarget", back_populates="strategy", cascade="all, delete-orphan")


class LinkBuildingCampaign(Base):
    """Individual link building campaigns"""
    __tablename__ = "link_building_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    strategy_id = Column(UUID(as_uuid=True), ForeignKey("backlink_strategies.id"), nullable=False)
    
    # Campaign details
    name = Column(String(255), nullable=False)
    campaign_type = Column(String(50))  # guest_post, broken_link, etc.
    target_link_type = Column(String(50), default=LinkType.EDITORIAL)
    
    # Targets
    target_domains = Column(JSON, default=[])
    target_pages = Column(JSON, default=[])
    anchor_text_variations = Column(JSON, default=[])
    
    # Content strategy
    content_topics = Column(JSON, default=[])
    content_angles = Column(JSON, default=[])
    value_propositions = Column(JSON, default=[])
    
    # Outreach settings
    outreach_templates = Column(JSON, default=[])
    follow_up_sequence = Column(JSON, default=[])
    personalization_fields = Column(JSON, default=[])
    
    # Performance
    emails_sent = Column(Integer, default=0)
    response_rate = Column(Float, default=0.0)
    success_rate = Column(Float, default=0.0)
    links_acquired = Column(Integer, default=0)
    
    # Budget tracking
    budget_allocated = Column(Float, default=0.0)
    budget_spent = Column(Float, default=0.0)
    avg_cost_per_link = Column(Float, default=0.0)
    
    # Status
    status = Column(String(50), default="active")
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    strategy = relationship("BacklinkStrategy", back_populates="campaigns")
    prospects = relationship("LinkProspect", back_populates="campaign", cascade="all, delete-orphan")


class LinkTarget(Base):
    """Target websites for link building"""
    __tablename__ = "link_targets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    strategy_id = Column(UUID(as_uuid=True), ForeignKey("backlink_strategies.id"), nullable=False)
    
    # Domain details
    domain = Column(String(255), nullable=False)
    domain_rating = Column(Integer)  # Ahrefs DR
    organic_traffic = Column(Integer)
    referring_domains = Column(Integer)
    
    # Relevance
    relevance_score = Column(Float, default=0.0)  # 0-100
    topical_trust_flow = Column(Float)
    industry_match = Column(Boolean, default=True)
    
    # Link opportunities
    link_opportunities = Column(JSON, default=[])  # Specific pages/sections
    competitor_links_here = Column(Boolean, default=False)
    
    # Contact information
    contact_found = Column(Boolean, default=False)
    contact_email = Column(String(255))
    contact_name = Column(String(255))
    contact_role = Column(String(100))
    
    # Requirements
    content_requirements = Column(JSON, default={})
    pricing_info = Column(JSON, default={})
    
    # History
    previous_outreach = Column(JSON, default=[])
    relationship_status = Column(String(50))  # cold, warm, hot, partner
    
    # Quality assessment
    quality_tier = Column(String(20), default=LinkQuality.MEDIUM)
    spam_score = Column(Float, default=0.0)
    
    # Attorney-specific
    is_legal_site = Column(Boolean, default=False)
    practice_area_match = Column(JSON, default=[])
    bar_affiliated = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    strategy = relationship("BacklinkStrategy", back_populates="link_targets")


class LinkProspect(Base):
    """Individual outreach prospects"""
    __tablename__ = "link_prospects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("link_building_campaigns.id"), nullable=False)
    
    # Target details
    target_url = Column(String(500), nullable=False)
    domain = Column(String(255), nullable=False)
    page_title = Column(String(500))
    
    # Contact details
    contact_email = Column(String(255))
    contact_name = Column(String(255))
    contact_found_via = Column(String(100))  # hunter.io, manual, etc.
    
    # Outreach status
    status = Column(String(50), default=OutreachStatus.PROSPECT)
    
    # Communication history
    emails_sent = Column(Integer, default=0)
    last_contact_date = Column(DateTime)
    next_follow_up = Column(DateTime)
    
    # Response tracking
    opened = Column(Boolean, default=False)
    clicked = Column(Boolean, default=False)
    responded = Column(Boolean, default=False)
    response_sentiment = Column(String(50))  # positive, negative, neutral
    
    # Negotiation
    asking_price = Column(Float)
    agreed_price = Column(Float)
    content_requirements = Column(Text)
    
    # Link details
    link_placed = Column(Boolean, default=False)
    live_link_url = Column(String(500))
    anchor_text_used = Column(String(255))
    link_type_achieved = Column(String(50))
    
    # Quality metrics
    page_authority = Column(Integer)
    domain_authority = Column(Integer)
    organic_traffic_estimate = Column(Integer)
    
    # AI scoring
    ai_quality_score = Column(Float)  # 0-100
    ai_success_probability = Column(Float)  # 0-100
    ai_recommended_approach = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("LinkBuildingCampaign", back_populates="prospects")
    outreach_history = relationship("OutreachMessage", back_populates="prospect", cascade="all, delete-orphan")


class OutreachMessage(Base):
    """Outreach email history"""
    __tablename__ = "outreach_messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prospect_id = Column(UUID(as_uuid=True), ForeignKey("link_prospects.id"), nullable=False)
    
    # Message details
    subject_line = Column(String(500))
    message_body = Column(Text)
    message_type = Column(String(50))  # initial, follow_up_1, follow_up_2, etc.
    
    # Personalization used
    personalization_tokens = Column(JSON, default={})
    ai_generated = Column(Boolean, default=False)
    
    # Tracking
    sent_at = Column(DateTime)
    opened_at = Column(DateTime)
    clicked_at = Column(DateTime)
    responded_at = Column(DateTime)
    
    # Response
    response_received = Column(Text)
    response_action_taken = Column(String(100))
    
    # Performance
    open_rate = Column(Float)
    click_rate = Column(Float)
    response_rate = Column(Float)
    
    # Relationships
    prospect = relationship("LinkProspect", back_populates="outreach_history")


class ContentAsset(Base):
    """Content created for link building"""
    __tablename__ = "content_assets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Content details
    title = Column(String(500), nullable=False)
    content_type = Column(String(50))  # article, infographic, tool, etc.
    word_count = Column(Integer)
    
    # Content
    content_body = Column(Text)
    meta_description = Column(Text)
    target_keywords = Column(JSON, default=[])
    
    # Assets
    main_content_url = Column(String(500))
    supporting_assets = Column(JSON, default=[])  # images, data, etc.
    
    # Performance
    times_used = Column(Integer, default=0)
    links_generated = Column(Integer, default=0)
    avg_link_quality = Column(Float, default=0.0)
    
    # AI features
    ai_generated = Column(Boolean, default=False)
    ai_optimization_score = Column(Float)  # 0-100
    
    # Categories
    industries = Column(JSON, default=[])
    suitable_for = Column(JSON, default=[])  # attorney, saas, etc.
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LinkMonitoring(Base):
    """Monitor acquired backlinks"""
    __tablename__ = "link_monitoring"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Link details
    source_url = Column(String(500), nullable=False)
    target_url = Column(String(500), nullable=False)
    anchor_text = Column(String(500))
    
    # Status
    is_live = Column(Boolean, default=True)
    is_indexed = Column(Boolean, default=False)
    is_dofollow = Column(Boolean, default=True)
    
    # Quality metrics
    source_dr = Column(Integer)  # Domain Rating
    source_traffic = Column(Integer)
    link_position = Column(String(100))  # in-content, sidebar, footer
    
    # Monitoring
    first_seen = Column(DateTime)
    last_checked = Column(DateTime)
    times_lost = Column(Integer, default=0)
    
    # Value metrics
    estimated_value = Column(Float)
    traffic_received = Column(Integer, default=0)
    conversions_attributed = Column(Integer, default=0)
    
    # Alerts
    alert_if_lost = Column(Boolean, default=True)
    alert_if_nofollowed = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CompetitorBacklinks(Base):
    """Track competitor backlink profiles"""
    __tablename__ = "competitor_backlinks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Competitor details
    competitor_domain = Column(String(255), nullable=False)
    competitor_name = Column(String(255))
    
    # Link details
    source_url = Column(String(500))
    source_domain = Column(String(255))
    anchor_text = Column(String(500))
    link_type = Column(String(50))
    
    # Quality metrics
    source_dr = Column(Integer)
    source_traffic = Column(Integer)
    
    # Opportunity analysis
    can_replicate = Column(Boolean, default=True)
    difficulty_score = Column(Float)  # 0-100
    priority_score = Column(Float)  # 0-100
    
    # Action taken
    contacted = Column(Boolean, default=False)
    link_acquired = Column(Boolean, default=False)
    
    discovered_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)