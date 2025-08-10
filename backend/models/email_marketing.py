"""
Email Marketing Models
Next-generation email marketing with AI personalization
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Text, Integer, Float, Enum as SQLEnum, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class EmailCampaignType(str, Enum):
    """Types of email campaigns"""
    STANDARD = "standard"
    AUTOMATED = "automated"
    DRIP = "drip"
    TRANSACTIONAL = "transactional"
    NEWSLETTER = "newsletter"
    ANNOUNCEMENT = "announcement"
    NURTURE = "nurture"
    REENGAGEMENT = "reengagement"
    AB_TEST = "ab_test"


class EmailStatus(str, Enum):
    """Email campaign status"""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    SENT = "sent"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class RecipientStatus(str, Enum):
    """Recipient email status"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    OPENED = "opened"
    CLICKED = "clicked"
    BOUNCED = "bounced"
    UNSUBSCRIBED = "unsubscribed"
    COMPLAINED = "complained"


class EmailList(Base):
    """Email lists/segments"""
    __tablename__ = "email_lists"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # List details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Segmentation
    is_dynamic = Column(Boolean, default=False)
    segment_rules = Column(JSON, default={})  # Dynamic segmentation rules
    
    # Stats
    subscriber_count = Column(Integer, default=0)
    active_count = Column(Integer, default=0)
    unsubscribe_rate = Column(Float, default=0.0)
    
    # Compliance
    double_opt_in = Column(Boolean, default=True)
    gdpr_compliant = Column(Boolean, default=True)
    
    # AI features
    ai_segmentation_enabled = Column(Boolean, default=False)
    predictive_segments = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="email_lists")
    subscribers = relationship("EmailSubscriber", back_populates="list", secondary="email_list_subscribers")
    campaigns = relationship("EmailCampaign", back_populates="list")


class EmailSubscriber(Base):
    """Email subscribers with rich profiles"""
    __tablename__ = "email_subscribers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Contact info
    email = Column(String(255), nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    full_name = Column(String(255))
    
    # Additional data
    phone = Column(String(50))
    company = Column(String(255))
    job_title = Column(String(255))
    
    # Location
    city = Column(String(100))
    state = Column(String(100))
    country = Column(String(100))
    timezone = Column(String(50))
    
    # Engagement metrics
    total_sent = Column(Integer, default=0)
    total_opened = Column(Integer, default=0)
    total_clicked = Column(Integer, default=0)
    avg_open_rate = Column(Float, default=0.0)
    avg_click_rate = Column(Float, default=0.0)
    
    # Behavioral data
    last_opened_at = Column(DateTime)
    last_clicked_at = Column(DateTime)
    most_engaged_time = Column(String(50))  # Best time to send
    preferred_content_types = Column(JSON, default=[])
    
    # AI-generated insights
    engagement_score = Column(Float, default=0.0)  # 0-100
    churn_risk_score = Column(Float, default=0.0)  # 0-100
    lifetime_value = Column(Float, default=0.0)
    predicted_interests = Column(JSON, default=[])
    
    # Custom fields
    custom_fields = Column(JSON, default={})
    tags = Column(JSON, default=[])
    
    # Status
    status = Column(String(50), default="active")  # active, unsubscribed, bounced, cleaned
    unsubscribed_at = Column(DateTime)
    bounced_at = Column(DateTime)
    
    # Source
    source = Column(String(100))  # signup_form, import, api, etc.
    signup_ip = Column(String(45))
    
    # GDPR
    consent_given = Column(Boolean, default=True)
    consent_date = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_subscriber_email', 'workspace_id', 'email', unique=True),
        Index('idx_subscriber_engagement', 'engagement_score'),
    )
    
    # Relationships
    workspace = relationship("Workspace", back_populates="email_subscribers")
    lists = relationship("EmailList", secondary="email_list_subscribers", back_populates="subscribers")
    activities = relationship("EmailActivity", back_populates="subscriber")


class EmailListSubscriber(Base):
    """Many-to-many relationship between lists and subscribers"""
    __tablename__ = "email_list_subscribers"
    
    list_id = Column(UUID(as_uuid=True), ForeignKey("email_lists.id"), primary_key=True)
    subscriber_id = Column(UUID(as_uuid=True), ForeignKey("email_subscribers.id"), primary_key=True)
    
    added_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default="active")


class EmailTemplate(Base):
    """Reusable email templates with AI enhancement"""
    __tablename__ = "email_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Template info
    name = Column(String(255), nullable=False)
    category = Column(String(100))  # newsletter, promotional, transactional, etc.
    description = Column(Text)
    
    # Design
    design_json = Column(JSON)  # Email builder JSON
    html_content = Column(Text)
    text_content = Column(Text)
    
    # Dynamic content zones
    personalization_zones = Column(JSON, default=[])  # Areas for AI personalization
    dynamic_blocks = Column(JSON, default=[])  # Conditional content blocks
    
    # AI features
    ai_optimized = Column(Boolean, default=False)
    subject_line_variations = Column(JSON, default=[])
    content_variations = Column(JSON, default=[])
    
    # Performance data
    times_used = Column(Integer, default=0)
    avg_open_rate = Column(Float, default=0.0)
    avg_click_rate = Column(Float, default=0.0)
    
    # Template settings
    is_responsive = Column(Boolean, default=True)
    is_amp_enabled = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="email_templates")
    campaigns = relationship("EmailCampaign", back_populates="template")


class EmailCampaign(Base):
    """Email campaigns with advanced features"""
    __tablename__ = "email_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    list_id = Column(UUID(as_uuid=True), ForeignKey("email_lists.id"), nullable=False)
    template_id = Column(UUID(as_uuid=True), ForeignKey("email_templates.id"), nullable=True)
    
    # Campaign details
    name = Column(String(255), nullable=False)
    campaign_type = Column(String(50), default=EmailCampaignType.STANDARD)
    
    # Content
    subject_line = Column(String(500), nullable=False)
    preview_text = Column(String(500))
    from_name = Column(String(255), nullable=False)
    from_email = Column(String(255), nullable=False)
    reply_to = Column(String(255))
    
    # AI-enhanced content
    ai_personalization = Column(Boolean, default=False)
    personalization_rules = Column(JSON, default={})
    dynamic_content_map = Column(JSON, default={})  # Different content for segments
    
    # Scheduling
    status = Column(String(50), default=EmailStatus.DRAFT)
    scheduled_at = Column(DateTime)
    sent_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Send settings
    send_time_optimization = Column(Boolean, default=True)  # AI optimal send time
    batch_size = Column(Integer)  # For throttling
    
    # A/B Testing
    is_ab_test = Column(Boolean, default=False)
    ab_test_config = Column(JSON, default={})  # Test variations
    winning_variation = Column(String(50))
    
    # Analytics
    total_recipients = Column(Integer, default=0)
    sent_count = Column(Integer, default=0)
    delivered_count = Column(Integer, default=0)
    opened_count = Column(Integer, default=0)
    unique_opened_count = Column(Integer, default=0)
    clicked_count = Column(Integer, default=0)
    unique_clicked_count = Column(Integer, default=0)
    bounced_count = Column(Integer, default=0)
    unsubscribed_count = Column(Integer, default=0)
    complained_count = Column(Integer, default=0)
    
    # Rates
    delivery_rate = Column(Float, default=0.0)
    open_rate = Column(Float, default=0.0)
    click_rate = Column(Float, default=0.0)
    bounce_rate = Column(Float, default=0.0)
    
    # Revenue tracking
    revenue_generated = Column(Float, default=0.0)
    conversions = Column(Integer, default=0)
    conversion_rate = Column(Float, default=0.0)
    
    # AI insights
    predicted_open_rate = Column(Float)
    predicted_click_rate = Column(Float)
    quality_score = Column(Float)  # 0-100
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="email_campaigns")
    list = relationship("EmailList", back_populates="campaigns")
    template = relationship("EmailTemplate", back_populates="campaigns")
    recipients = relationship("EmailRecipient", back_populates="campaign")
    activities = relationship("EmailActivity", back_populates="campaign")
    automation = relationship("EmailAutomation", back_populates="campaigns")


class EmailRecipient(Base):
    """Individual email recipients with tracking"""
    __tablename__ = "email_recipients"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("email_campaigns.id"), nullable=False)
    subscriber_id = Column(UUID(as_uuid=True), ForeignKey("email_subscribers.id"), nullable=False)
    
    # Personalization
    personalized_subject = Column(String(500))
    personalized_content = Column(JSON)  # Dynamic content used
    send_time = Column(DateTime)  # Optimized send time
    
    # Status
    status = Column(String(50), default=RecipientStatus.PENDING)
    
    # Delivery
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    
    # Engagement
    opened_at = Column(DateTime)
    open_count = Column(Integer, default=0)
    clicked_at = Column(DateTime)
    click_count = Column(Integer, default=0)
    
    # Issues
    bounced_at = Column(DateTime)
    bounce_type = Column(String(50))  # hard, soft
    unsubscribed_at = Column(DateTime)
    complained_at = Column(DateTime)
    
    # Revenue
    converted = Column(Boolean, default=False)
    revenue = Column(Float, default=0.0)
    
    # Indexes
    __table_args__ = (
        Index('idx_recipient_campaign', 'campaign_id', 'subscriber_id'),
    )
    
    # Relationships
    campaign = relationship("EmailCampaign", back_populates="recipients")
    subscriber = relationship("EmailSubscriber")
    activities = relationship("EmailActivity", back_populates="recipient")


class EmailActivity(Base):
    """Detailed email activity tracking"""
    __tablename__ = "email_activities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("email_campaigns.id"), nullable=False)
    recipient_id = Column(UUID(as_uuid=True), ForeignKey("email_recipients.id"), nullable=False)
    subscriber_id = Column(UUID(as_uuid=True), ForeignKey("email_subscribers.id"), nullable=False)
    
    # Activity details
    activity_type = Column(String(50), nullable=False)  # sent, delivered, opened, clicked, etc.
    
    # Click tracking
    clicked_url = Column(String(1000))
    click_position = Column(Integer)  # Which link in email
    
    # Device/Client info
    ip_address = Column(String(45))
    user_agent = Column(String(500))
    device_type = Column(String(50))  # desktop, mobile, tablet
    email_client = Column(String(100))  # gmail, outlook, apple mail, etc.
    
    # Location
    country = Column(String(100))
    region = Column(String(100))
    city = Column(String(100))
    
    # Timestamp
    occurred_at = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_activity_campaign', 'campaign_id', 'activity_type'),
        Index('idx_activity_subscriber', 'subscriber_id', 'occurred_at'),
    )
    
    # Relationships
    campaign = relationship("EmailCampaign", back_populates="activities")
    recipient = relationship("EmailRecipient", back_populates="activities")
    subscriber = relationship("EmailSubscriber", back_populates="activities")


class EmailAutomation(Base):
    """Marketing automation workflows"""
    __tablename__ = "email_automations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Automation details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Trigger
    trigger_type = Column(String(100))  # signup, tag_added, date_based, behavior, custom
    trigger_config = Column(JSON)
    
    # Workflow
    workflow_steps = Column(JSON)  # Steps in the automation
    
    # Settings
    is_active = Column(Boolean, default=True)
    send_time_preferences = Column(JSON)  # Time zone handling
    
    # Performance
    total_enrolled = Column(Integer, default=0)
    currently_active = Column(Integer, default=0)
    completed_count = Column(Integer, default=0)
    
    # Analytics
    avg_open_rate = Column(Float, default=0.0)
    avg_click_rate = Column(Float, default=0.0)
    revenue_generated = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="email_automations")
    enrollments = relationship("AutomationEnrollment", back_populates="automation")
    campaigns = relationship("EmailCampaign", back_populates="automation")


class AutomationEnrollment(Base):
    """Subscriber enrollment in automations"""
    __tablename__ = "automation_enrollments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    automation_id = Column(UUID(as_uuid=True), ForeignKey("email_automations.id"), nullable=False)
    subscriber_id = Column(UUID(as_uuid=True), ForeignKey("email_subscribers.id"), nullable=False)
    
    # Progress
    current_step = Column(Integer, default=0)
    status = Column(String(50), default="active")  # active, completed, stopped
    
    # Tracking
    enrolled_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    last_activity_at = Column(DateTime)
    
    # Performance
    emails_sent = Column(Integer, default=0)
    emails_opened = Column(Integer, default=0)
    emails_clicked = Column(Integer, default=0)
    
    # Custom data
    enrollment_data = Column(JSON, default={})  # Data that triggered enrollment
    
    # Relationships
    automation = relationship("EmailAutomation", back_populates="enrollments")
    subscriber = relationship("EmailSubscriber")


class EmailDomain(Base):
    """Verified sending domains for authentication"""
    __tablename__ = "email_domains"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Domain info
    domain = Column(String(255), nullable=False, unique=True)
    
    # Verification
    is_verified = Column(Boolean, default=False)
    verified_at = Column(DateTime)
    
    # Authentication
    dkim_verified = Column(Boolean, default=False)
    spf_verified = Column(Boolean, default=False)
    dmarc_verified = Column(Boolean, default=False)
    
    # DNS records
    dkim_selector = Column(String(100))
    dkim_public_key = Column(Text)
    verification_token = Column(String(255))
    
    # Reputation
    domain_reputation = Column(Float, default=100.0)  # 0-100
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="email_domains")