"""
SEO Models
For search engine optimization features
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Text, Integer, Float, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class KeywordDifficulty(str, Enum):
    """Keyword competition levels"""
    EASY = "easy"           # 0-20
    MEDIUM = "medium"       # 21-50
    HARD = "hard"          # 51-80
    VERY_HARD = "very_hard" # 81-100


class RankChangeDirection(str, Enum):
    """Rank change directions"""
    UP = "up"
    DOWN = "down"
    STABLE = "stable"
    NEW = "new"
    LOST = "lost"


class SEOProject(Base):
    """SEO project/website tracking"""
    __tablename__ = "seo_projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Project details
    name = Column(String(255), nullable=False)
    domain = Column(String(255), nullable=False, unique=True)
    description = Column(Text)
    
    # Competitors
    competitors = Column(JSON, default=[])  # List of competitor domains
    
    # Target settings
    target_location = Column(String(100), default="United States")
    target_language = Column(String(10), default="en")
    search_engine = Column(String(50), default="google")
    
    # Tracking settings
    desktop_tracking = Column(Boolean, default=True)
    mobile_tracking = Column(Boolean, default=True)
    local_tracking = Column(Boolean, default=False)
    
    # Status
    is_active = Column(Boolean, default=True)
    last_crawled_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="seo_projects")
    keywords = relationship("Keyword", back_populates="project", cascade="all, delete-orphan")
    rank_history = relationship("RankHistory", back_populates="project")
    site_audits = relationship("SiteAudit", back_populates="project")
    backlinks = relationship("Backlink", back_populates="project")
    pages = relationship("SEOPage", back_populates="project")


class Keyword(Base):
    """Keywords to track"""
    __tablename__ = "seo_keywords"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("seo_projects.id"), nullable=False)
    
    # Keyword details
    keyword = Column(String(500), nullable=False)
    keyword_group = Column(String(100))  # Category/group
    
    # Metrics
    search_volume = Column(Integer, default=0)
    cpc = Column(Float, default=0.0)  # Cost per click
    competition = Column(Float, default=0.0)  # 0-1 scale
    difficulty = Column(String(20), default=KeywordDifficulty.MEDIUM)
    
    # Current rankings
    current_position = Column(Integer)
    previous_position = Column(Integer)
    best_position = Column(Integer)
    
    # URLs
    ranking_url = Column(String(1000))
    preferred_url = Column(String(1000))
    
    # SERP features
    serp_features = Column(JSON, default=[])  # featured_snippet, local_pack, etc.
    
    # Tracking
    is_tracked = Column(Boolean, default=True)
    added_at = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_keyword_project', 'project_id', 'keyword'),
    )
    
    # Relationships
    project = relationship("SEOProject", back_populates="keywords")
    rank_history = relationship("RankHistory", back_populates="keyword")


class RankHistory(Base):
    """Historical ranking data"""
    __tablename__ = "seo_rank_history"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("seo_projects.id"), nullable=False)
    keyword_id = Column(UUID(as_uuid=True), ForeignKey("seo_keywords.id"), nullable=False)
    
    # Ranking data
    position = Column(Integer)  # null if not in top 100
    url = Column(String(1000))
    
    # Device type
    device = Column(String(20), default="desktop")  # desktop, mobile
    
    # SERP data
    serp_features = Column(JSON)
    search_volume = Column(Integer)
    
    # Change tracking
    change_direction = Column(String(20))
    change_amount = Column(Integer, default=0)
    
    # Timestamp
    checked_at = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_rank_history_keyword_date', 'keyword_id', 'checked_at'),
    )
    
    # Relationships
    project = relationship("SEOProject", back_populates="rank_history")
    keyword = relationship("Keyword", back_populates="rank_history")


class SiteAudit(Base):
    """SEO site audits"""
    __tablename__ = "seo_site_audits"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("seo_projects.id"), nullable=False)
    
    # Audit summary
    pages_crawled = Column(Integer, default=0)
    issues_found = Column(Integer, default=0)
    warnings_found = Column(Integer, default=0)
    notices_found = Column(Integer, default=0)
    
    # Health score (0-100)
    health_score = Column(Integer, default=0)
    
    # Issue breakdown
    critical_issues = Column(JSON, default=[])
    warnings = Column(JSON, default=[])
    notices = Column(JSON, default=[])
    
    # Technical SEO metrics
    avg_page_load_time = Column(Float)  # seconds
    pages_with_thin_content = Column(Integer, default=0)
    duplicate_content_pages = Column(Integer, default=0)
    broken_links = Column(Integer, default=0)
    missing_meta_titles = Column(Integer, default=0)
    missing_meta_descriptions = Column(Integer, default=0)
    
    # Crawl data
    crawl_status = Column(String(50), default="pending")  # pending, running, completed, failed
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    project = relationship("SEOProject", back_populates="site_audits")
    audit_issues = relationship("AuditIssue", back_populates="audit", cascade="all, delete-orphan")


class AuditIssue(Base):
    """Individual SEO issues found in audits"""
    __tablename__ = "seo_audit_issues"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audit_id = Column(UUID(as_uuid=True), ForeignKey("seo_site_audits.id"), nullable=False)
    
    # Issue details
    issue_type = Column(String(100), nullable=False)  # duplicate_title, missing_h1, etc.
    severity = Column(String(20), nullable=False)  # critical, warning, notice
    
    # Affected resource
    url = Column(String(1000))
    element = Column(String(100))  # title, h1, meta_description, etc.
    
    # Issue description
    title = Column(String(500), nullable=False)
    description = Column(Text)
    recommendation = Column(Text)
    
    # Additional data
    details = Column(JSON)  # Extra information specific to issue type
    
    # Status
    is_fixed = Column(Boolean, default=False)
    fixed_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    audit = relationship("SiteAudit", back_populates="audit_issues")


class Backlink(Base):
    """Backlink tracking"""
    __tablename__ = "seo_backlinks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("seo_projects.id"), nullable=False)
    
    # Link details
    source_url = Column(String(1000), nullable=False)
    target_url = Column(String(1000), nullable=False)
    anchor_text = Column(String(500))
    
    # Link attributes
    is_follow = Column(Boolean, default=True)
    is_image = Column(Boolean, default=False)
    
    # Domain metrics
    source_domain = Column(String(255))
    domain_authority = Column(Integer)  # 0-100
    page_authority = Column(Integer)   # 0-100
    spam_score = Column(Integer)       # 0-100
    
    # Status
    status = Column(String(50), default="live")  # live, lost, not_checked
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    
    # Additional metrics
    traffic_value = Column(Float)  # Estimated traffic value
    
    # Relationships
    project = relationship("SEOProject", back_populates="backlinks")


class SEOPage(Base):
    """Individual page SEO data"""
    __tablename__ = "seo_pages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("seo_projects.id"), nullable=False)
    
    # Page details
    url = Column(String(1000), nullable=False)
    title = Column(String(500))
    meta_description = Column(Text)
    h1 = Column(String(500))
    
    # Content metrics
    word_count = Column(Integer, default=0)
    internal_links = Column(Integer, default=0)
    external_links = Column(Integer, default=0)
    images = Column(Integer, default=0)
    images_without_alt = Column(Integer, default=0)
    
    # Technical metrics
    load_time = Column(Float)  # seconds
    page_size = Column(Integer)  # bytes
    status_code = Column(Integer)
    
    # SEO scores
    content_score = Column(Integer)  # 0-100
    technical_score = Column(Integer)  # 0-100
    overall_score = Column(Integer)  # 0-100
    
    # Schema markup
    has_schema = Column(Boolean, default=False)
    schema_types = Column(JSON, default=[])
    
    # Mobile
    is_mobile_friendly = Column(Boolean, default=True)
    
    # Indexing
    is_indexed = Column(Boolean, default=True)
    canonical_url = Column(String(1000))
    
    # Social meta
    og_title = Column(String(500))
    og_description = Column(Text)
    og_image = Column(String(1000))
    
    last_crawled = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    project = relationship("SEOProject", back_populates="pages")


class ContentOptimization(Base):
    """AI-powered content optimization suggestions"""
    __tablename__ = "seo_content_optimizations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id = Column(UUID(as_uuid=True), ForeignKey("seo_pages.id"), nullable=False)
    keyword_id = Column(UUID(as_uuid=True), ForeignKey("seo_keywords.id"), nullable=False)
    
    # Target keyword optimization
    keyword_density = Column(Float)  # Current density %
    recommended_density = Column(Float)  # Recommended density %
    
    # Content suggestions
    title_suggestions = Column(JSON, default=[])
    meta_description_suggestions = Column(JSON, default=[])
    h1_suggestions = Column(JSON, default=[])
    content_suggestions = Column(JSON, default=[])
    
    # Semantic keywords
    lsi_keywords = Column(JSON, default=[])  # Latent Semantic Indexing keywords
    related_keywords = Column(JSON, default=[])
    
    # Competitor analysis
    competitor_avg_word_count = Column(Integer)
    competitor_common_topics = Column(JSON, default=[])
    
    # AI optimization score
    optimization_score = Column(Integer)  # 0-100
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SearchConsoleData(Base):
    """Google Search Console integration data"""
    __tablename__ = "seo_search_console_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("seo_projects.id"), nullable=False)
    
    # Query data
    query = Column(String(500), nullable=False)
    url = Column(String(1000))
    
    # Metrics
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    ctr = Column(Float, default=0.0)  # Click-through rate
    position = Column(Float)  # Average position
    
    # Dimensions
    country = Column(String(10))
    device = Column(String(20))
    
    # Date
    date = Column(DateTime, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_search_console_project_date', 'project_id', 'date'),
        Index('idx_search_console_query', 'project_id', 'query'),
    )