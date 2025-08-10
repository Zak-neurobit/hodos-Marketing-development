"""
Landing Page Models
AI-powered landing page builder that exceeds all competitors
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class PageType(str, Enum):
    """Types of landing pages"""
    LEAD_CAPTURE = "lead_capture"
    SALES = "sales"
    WEBINAR = "webinar"
    APPOINTMENT = "appointment"
    DOWNLOAD = "download"
    VIDEO_SALES_LETTER = "video_sales_letter"
    SQUEEZE = "squeeze"
    THANK_YOU = "thank_you"


class PageStatus(str, Enum):
    """Landing page status"""
    DRAFT = "draft"
    PUBLISHED = "published"
    PAUSED = "paused"
    ARCHIVED = "archived"
    AB_TESTING = "ab_testing"


class ComponentType(str, Enum):
    """Page component types"""
    HERO = "hero"
    FORM = "form"
    VIDEO = "video"
    TESTIMONIAL = "testimonial"
    FAQ = "faq"
    PRICING = "pricing"
    FEATURES = "features"
    CTA = "cta"
    COUNTDOWN = "countdown"
    SOCIAL_PROOF = "social_proof"
    CHAT = "chat"
    CALCULATOR = "calculator"


class LandingPage(Base):
    """AI-powered landing pages with conversion optimization"""
    __tablename__ = "landing_pages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Page details
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False)
    page_type = Column(String(50), default=PageType.LEAD_CAPTURE)
    status = Column(String(50), default=PageStatus.DRAFT)
    
    # Content
    title = Column(String(500))
    meta_description = Column(String(500))
    
    # AI-generated content
    ai_generated = Column(Boolean, default=True)
    ai_optimization_score = Column(Float, default=0.0)  # 0-100
    ai_suggestions = Column(JSON, default=[])
    
    # Design
    template_id = Column(UUID(as_uuid=True), ForeignKey("page_templates.id"))
    custom_css = Column(Text)
    custom_js = Column(Text)
    mobile_optimized = Column(Boolean, default=True)
    
    # Components
    components = Column(JSON, default=[])  # Array of component configurations
    component_order = Column(JSON, default=[])  # Order of components
    
    # Performance
    load_time = Column(Float)  # Seconds
    mobile_score = Column(Integer)  # 0-100
    seo_score = Column(Integer)  # 0-100
    
    # Analytics
    views = Column(Integer, default=0)
    unique_views = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    conversion_rate = Column(Float, default=0.0)
    bounce_rate = Column(Float, default=0.0)
    avg_time_on_page = Column(Float, default=0.0)
    
    # A/B Testing
    is_variant = Column(Boolean, default=False)
    parent_page_id = Column(UUID(as_uuid=True), ForeignKey("landing_pages.id"))
    variant_name = Column(String(100))
    traffic_percentage = Column(Integer, default=50)
    
    # Integrations
    form_integration = Column(JSON, default={})  # CRM, email, etc.
    analytics_integration = Column(JSON, default={})  # GA, GTM, etc.
    pixel_tracking = Column(JSON, default=[])  # FB, Google, etc.
    
    # Publishing
    domain = Column(String(255))
    published_url = Column(String(500))
    published_at = Column(DateTime)
    ssl_enabled = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="landing_pages")
    template = relationship("PageTemplate", back_populates="pages")
    variants = relationship("LandingPage", back_populates="parent_page")
    parent_page = relationship("LandingPage", remote_side=[id])
    forms = relationship("PageForm", back_populates="page")
    conversions_tracking = relationship("PageConversion", back_populates="page")


class PageTemplate(Base):
    """Pre-built landing page templates with AI enhancement"""
    __tablename__ = "page_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Template info
    name = Column(String(255), nullable=False)
    category = Column(String(100))  # Industry or use case
    page_type = Column(String(50))
    thumbnail_url = Column(String(500))
    
    # Design
    layout_structure = Column(JSON)  # Component layout
    default_components = Column(JSON)  # Pre-configured components
    color_scheme = Column(JSON)
    typography = Column(JSON)
    
    # Performance
    avg_conversion_rate = Column(Float, default=0.0)
    mobile_optimized = Column(Boolean, default=True)
    load_time_optimized = Column(Boolean, default=True)
    
    # AI features
    ai_enhanced = Column(Boolean, default=True)
    industry_optimized = Column(JSON, default=[])  # List of industries
    conversion_elements = Column(JSON, default=[])  # Proven elements
    
    # Usage
    times_used = Column(Integer, default=0)
    avg_performance_score = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    pages = relationship("LandingPage", back_populates="template")


class PageComponent(Base):
    """Reusable page components with AI optimization"""
    __tablename__ = "page_components"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id = Column(UUID(as_uuid=True), ForeignKey("landing_pages.id"), nullable=False)
    
    # Component details
    component_type = Column(String(50), nullable=False)
    name = Column(String(255))
    position = Column(Integer)  # Order on page
    
    # Content
    content = Column(JSON)  # Component-specific content
    settings = Column(JSON)  # Component settings
    
    # AI optimization
    ai_optimized = Column(Boolean, default=True)
    optimization_score = Column(Float, default=0.0)
    ab_test_variations = Column(JSON, default=[])
    
    # Performance
    interaction_rate = Column(Float, default=0.0)
    conversion_impact = Column(Float, default=0.0)  # Impact on conversion
    
    # Visibility
    desktop_visible = Column(Boolean, default=True)
    mobile_visible = Column(Boolean, default=True)
    tablet_visible = Column(Boolean, default=True)
    
    # Advanced features
    dynamic_content = Column(JSON, default={})  # Personalization rules
    animation_settings = Column(JSON, default={})
    interaction_tracking = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PageForm(Base):
    """Smart forms with AI-powered optimization"""
    __tablename__ = "page_forms"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id = Column(UUID(as_uuid=True), ForeignKey("landing_pages.id"), nullable=False)
    
    # Form details
    name = Column(String(255), nullable=False)
    form_type = Column(String(50))  # contact, appointment, download, etc.
    
    # Fields
    fields = Column(JSON, nullable=False)  # Array of field configurations
    field_order = Column(JSON)
    
    # AI features
    smart_fields = Column(Boolean, default=True)  # Progressive disclosure
    field_optimization = Column(JSON, default={})  # AI-optimized field order
    auto_complete_enabled = Column(Boolean, default=True)
    
    # Validation
    validation_rules = Column(JSON, default={})
    error_messages = Column(JSON, default={})
    
    # Submission
    submit_button_text = Column(String(100), default="Submit")
    submit_action = Column(JSON)  # What happens on submit
    confirmation_message = Column(Text)
    redirect_url = Column(String(500))
    
    # Integration
    integration_type = Column(String(50))  # crm, email, webhook
    integration_config = Column(JSON, default={})
    
    # Analytics
    submissions = Column(Integer, default=0)
    completion_rate = Column(Float, default=0.0)
    avg_completion_time = Column(Float, default=0.0)
    field_drop_off = Column(JSON, default={})  # Where users abandon
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    page = relationship("LandingPage", back_populates="forms")
    submissions_data = relationship("FormSubmission", back_populates="form")


class FormSubmission(Base):
    """Form submission tracking with lead scoring"""
    __tablename__ = "form_submissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    form_id = Column(UUID(as_uuid=True), ForeignKey("page_forms.id"), nullable=False)
    page_id = Column(UUID(as_uuid=True), ForeignKey("landing_pages.id"), nullable=False)
    
    # Submission data
    form_data = Column(JSON, nullable=False)
    
    # Lead info
    email = Column(String(255))
    phone = Column(String(50))
    name = Column(String(255))
    
    # AI lead scoring
    lead_score = Column(Float, default=0.0)  # 0-100
    lead_temperature = Column(String(20))  # hot, warm, cold
    predicted_value = Column(Float)
    
    # Source tracking
    referrer = Column(String(500))
    utm_source = Column(String(100))
    utm_medium = Column(String(100))
    utm_campaign = Column(String(100))
    
    # Device/Location
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    device_type = Column(String(50))
    country = Column(String(100))
    city = Column(String(100))
    
    # Behavior
    time_to_submit = Column(Float)  # Seconds from page load
    form_interactions = Column(Integer)  # Number of field interactions
    
    submitted_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    form = relationship("PageForm", back_populates="submissions_data")


class PageConversion(Base):
    """Detailed conversion tracking and attribution"""
    __tablename__ = "page_conversions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id = Column(UUID(as_uuid=True), ForeignKey("landing_pages.id"), nullable=False)
    
    # Conversion details
    conversion_type = Column(String(50))  # form_submit, purchase, signup, etc.
    conversion_value = Column(Float, default=0.0)
    
    # Attribution
    first_touch_source = Column(String(100))
    last_touch_source = Column(String(100))
    attribution_path = Column(JSON, default=[])  # Full journey
    
    # Visitor info
    visitor_id = Column(String(255))
    session_id = Column(String(255))
    
    # Timing
    time_to_convert = Column(Float)  # Seconds from first visit
    page_views_before_conversion = Column(Integer)
    
    converted_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    page = relationship("LandingPage", back_populates="conversions_tracking")


class DynamicContent(Base):
    """Dynamic content rules for personalization"""
    __tablename__ = "dynamic_content"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id = Column(UUID(as_uuid=True), ForeignKey("landing_pages.id"), nullable=False)
    
    # Rule details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Targeting
    targeting_rules = Column(JSON, nullable=False)  # Conditions for display
    priority = Column(Integer, default=0)  # Higher priority wins
    
    # Content variations
    content_variations = Column(JSON, nullable=False)  # Different content options
    
    # Performance
    times_shown = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    conversion_rate = Column(Float, default=0.0)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PageSpeed(Base):
    """Page speed optimization tracking"""
    __tablename__ = "page_speed"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id = Column(UUID(as_uuid=True), ForeignKey("landing_pages.id"), nullable=False)
    
    # Core Web Vitals
    lcp = Column(Float)  # Largest Contentful Paint
    fid = Column(Float)  # First Input Delay
    cls = Column(Float)  # Cumulative Layout Shift
    
    # Additional metrics
    ttfb = Column(Float)  # Time to First Byte
    fcp = Column(Float)  # First Contentful Paint
    tti = Column(Float)  # Time to Interactive
    total_blocking_time = Column(Float)
    
    # Optimization suggestions
    optimization_suggestions = Column(JSON, default=[])
    
    # Device breakdown
    desktop_score = Column(Integer)  # 0-100
    mobile_score = Column(Integer)  # 0-100
    
    measured_at = Column(DateTime, default=datetime.utcnow)