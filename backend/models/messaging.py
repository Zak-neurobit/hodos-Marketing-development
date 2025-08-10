"""
SMS & WhatsApp Marketing Models
Revolutionary messaging that exceeds industry standards
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class MessageType(str, Enum):
    """Types of messages"""
    SMS = "sms"
    WHATSAPP = "whatsapp"
    RCS = "rcs"  # Rich Communication Services
    IMESSAGE = "imessage"


class MessageStatus(str, Enum):
    """Message delivery status"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
    OPTED_OUT = "opted_out"


class ConversationType(str, Enum):
    """WhatsApp conversation types"""
    MARKETING = "marketing"
    UTILITY = "utility"
    AUTHENTICATION = "authentication"
    SERVICE = "service"


class MessagingList(Base):
    """SMS/WhatsApp contact lists with AI segmentation"""
    __tablename__ = "messaging_lists"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # List details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    list_type = Column(String(50), default="mixed")  # sms_only, whatsapp_only, mixed
    
    # Segmentation
    is_dynamic = Column(Boolean, default=False)
    segment_rules = Column(JSON, default={})
    ai_segmentation_enabled = Column(Boolean, default=True)
    
    # Stats
    total_contacts = Column(Integer, default=0)
    sms_enabled = Column(Integer, default=0)
    whatsapp_enabled = Column(Integer, default=0)
    active_conversations = Column(Integer, default=0)
    
    # Compliance
    opt_in_source = Column(String(255))
    double_opt_in = Column(Boolean, default=True)
    compliance_verified = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="messaging_lists")
    contacts = relationship("MessagingContact", back_populates="list", secondary="messaging_list_contacts")
    campaigns = relationship("MessagingCampaign", back_populates="list")


class MessagingContact(Base):
    """Contact profiles with rich messaging data"""
    __tablename__ = "messaging_contacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Contact info
    phone_number = Column(String(50), nullable=False)  # E.164 format
    country_code = Column(String(10))
    first_name = Column(String(100))
    last_name = Column(String(100))
    
    # Channel preferences
    sms_enabled = Column(Boolean, default=True)
    whatsapp_enabled = Column(Boolean, default=False)
    whatsapp_verified = Column(Boolean, default=False)
    rcs_enabled = Column(Boolean, default=False)
    imessage_enabled = Column(Boolean, default=False)
    preferred_channel = Column(String(50))  # AI-determined
    
    # Engagement metrics
    messages_sent = Column(Integer, default=0)
    messages_delivered = Column(Integer, default=0)
    messages_read = Column(Integer, default=0)
    replies_received = Column(Integer, default=0)
    links_clicked = Column(Integer, default=0)
    
    # AI insights
    engagement_score = Column(Float, default=0.0)  # 0-100
    response_likelihood = Column(Float, default=0.0)  # 0-100
    best_send_time = Column(String(50))  # AI-calculated
    language_preference = Column(String(10), default="en")
    sentiment_score = Column(Float, default=0.0)  # -1 to 1
    
    # WhatsApp specific
    whatsapp_profile_name = Column(String(255))
    whatsapp_profile_pic = Column(String(500))
    whatsapp_business_verified = Column(Boolean, default=False)
    last_seen_at = Column(DateTime)
    
    # Conversation state
    active_conversation = Column(Boolean, default=False)
    conversation_stage = Column(String(50))  # awareness, consideration, decision
    last_interaction_at = Column(DateTime)
    
    # Custom fields
    custom_attributes = Column(JSON, default={})
    tags = Column(JSON, default=[])
    
    # Compliance
    opted_in_at = Column(DateTime)
    opted_out_at = Column(DateTime)
    opt_out_reason = Column(String(255))
    consent_method = Column(String(100))  # sms_keyword, web_form, qr_code, etc.
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="messaging_contacts")
    lists = relationship("MessagingList", secondary="messaging_list_contacts", back_populates="contacts")
    messages = relationship("Message", back_populates="contact")
    conversations = relationship("Conversation", back_populates="contact")


class MessagingListContact(Base):
    """Many-to-many relationship for lists and contacts"""
    __tablename__ = "messaging_list_contacts"
    
    list_id = Column(UUID(as_uuid=True), ForeignKey("messaging_lists.id"), primary_key=True)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("messaging_contacts.id"), primary_key=True)
    added_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default="active")


class MessageTemplate(Base):
    """Pre-approved message templates with AI enhancement"""
    __tablename__ = "message_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Template info
    name = Column(String(255), nullable=False)
    category = Column(String(100))  # appointment, promotion, alert, etc.
    message_type = Column(String(50), default=MessageType.SMS)
    
    # Content
    content = Column(Text, nullable=False)
    media_url = Column(String(500))  # For WhatsApp/RCS
    
    # WhatsApp specific
    whatsapp_template_id = Column(String(255))
    whatsapp_status = Column(String(50))  # submitted, approved, rejected
    whatsapp_category = Column(String(50))  # MARKETING, UTILITY, AUTHENTICATION
    header_type = Column(String(50))  # text, image, video, document
    header_content = Column(String(500))
    footer_text = Column(String(255))
    buttons = Column(JSON, default=[])  # Quick reply or CTA buttons
    
    # Personalization
    variables = Column(JSON, default=[])  # {{first_name}}, {{appointment_time}}, etc.
    ai_personalization_enabled = Column(Boolean, default=True)
    dynamic_content_zones = Column(JSON, default=[])
    
    # Performance
    times_used = Column(Integer, default=0)
    avg_delivery_rate = Column(Float, default=0.0)
    avg_read_rate = Column(Float, default=0.0)
    avg_response_rate = Column(Float, default=0.0)
    
    # AI optimization
    ai_optimized = Column(Boolean, default=False)
    content_variations = Column(JSON, default=[])
    best_performing_variation = Column(Integer)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="message_templates")
    campaigns = relationship("MessagingCampaign", back_populates="template")


class MessagingCampaign(Base):
    """SMS/WhatsApp campaigns with advanced features"""
    __tablename__ = "messaging_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    list_id = Column(UUID(as_uuid=True), ForeignKey("messaging_lists.id"), nullable=False)
    template_id = Column(UUID(as_uuid=True), ForeignKey("message_templates.id"))
    
    # Campaign details
    name = Column(String(255), nullable=False)
    campaign_type = Column(String(50))  # blast, drip, conversational, transactional
    message_type = Column(String(50), default=MessageType.SMS)
    
    # Content
    message_content = Column(Text)
    media_urls = Column(JSON, default=[])
    
    # AI features
    ai_conversation_enabled = Column(Boolean, default=False)
    conversation_flow = Column(JSON, default={})  # AI conversation tree
    intent_recognition = Column(Boolean, default=True)
    sentiment_monitoring = Column(Boolean, default=True)
    
    # Scheduling
    status = Column(String(50), default="draft")
    scheduled_at = Column(DateTime)
    sent_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Send settings
    send_time_optimization = Column(Boolean, default=True)
    batch_size = Column(Integer)
    throttle_rate = Column(Integer)  # Messages per second
    
    # Targeting
    segment_filters = Column(JSON, default={})
    exclude_recent_recipients = Column(Integer)  # Days
    
    # Budget
    estimated_cost = Column(Float, default=0.0)
    actual_cost = Column(Float, default=0.0)
    cost_per_message = Column(Float, default=0.0)
    
    # Analytics
    total_recipients = Column(Integer, default=0)
    messages_sent = Column(Integer, default=0)
    messages_delivered = Column(Integer, default=0)
    messages_read = Column(Integer, default=0)
    replies_received = Column(Integer, default=0)
    links_clicked = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    
    # Rates
    delivery_rate = Column(Float, default=0.0)
    read_rate = Column(Float, default=0.0)
    response_rate = Column(Float, default=0.0)
    click_rate = Column(Float, default=0.0)
    conversion_rate = Column(Float, default=0.0)
    
    # ROI tracking
    revenue_generated = Column(Float, default=0.0)
    roi = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="messaging_campaigns")
    list = relationship("MessagingList", back_populates="campaigns")
    template = relationship("MessageTemplate", back_populates="campaigns")
    messages = relationship("Message", back_populates="campaign")


class Message(Base):
    """Individual message records with detailed tracking"""
    __tablename__ = "messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("messaging_campaigns.id"))
    contact_id = Column(UUID(as_uuid=True), ForeignKey("messaging_contacts.id"), nullable=False)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"))
    
    # Message details
    message_type = Column(String(50), nullable=False)
    direction = Column(String(20), nullable=False)  # inbound, outbound
    content = Column(Text)
    media_url = Column(String(500))
    
    # Delivery
    provider_message_id = Column(String(255))
    status = Column(String(50), default=MessageStatus.PENDING)
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    read_at = Column(DateTime)
    failed_at = Column(DateTime)
    failure_reason = Column(String(500))
    
    # Cost
    segments = Column(Integer, default=1)  # SMS segments
    cost = Column(Float, default=0.0)
    
    # Engagement
    clicked_links = Column(JSON, default=[])
    response_received_at = Column(DateTime)
    
    # AI analysis
    sentiment = Column(Float)  # -1 to 1
    intent = Column(String(100))  # AI-detected intent
    language = Column(String(10))
    contains_question = Column(Boolean, default=False)
    urgency_score = Column(Float, default=0.0)  # 0-100
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    campaign = relationship("MessagingCampaign", back_populates="messages")
    contact = relationship("MessagingContact", back_populates="messages")
    conversation = relationship("Conversation", back_populates="messages")


class Conversation(Base):
    """Two-way conversation threads with AI assistance"""
    __tablename__ = "conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    contact_id = Column(UUID(as_uuid=True), ForeignKey("messaging_contacts.id"), nullable=False)
    
    # Conversation details
    channel = Column(String(50), nullable=False)  # sms, whatsapp
    status = Column(String(50), default="active")  # active, resolved, archived
    
    # AI assistance
    ai_enabled = Column(Boolean, default=True)
    ai_suggested_responses = Column(JSON, default=[])
    ai_summary = Column(Text)
    detected_intent = Column(String(100))
    satisfaction_score = Column(Float)  # 0-100
    
    # Context
    context = Column(JSON, default={})  # Order info, case details, etc.
    tags = Column(JSON, default=[])
    priority = Column(String(20), default="normal")  # low, normal, high, urgent
    
    # Assignment
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    assigned_at = Column(DateTime)
    
    # Metrics
    first_response_time = Column(Integer)  # Seconds
    resolution_time = Column(Integer)  # Seconds
    message_count = Column(Integer, default=0)
    
    # Timestamps
    started_at = Column(DateTime, default=datetime.utcnow)
    last_message_at = Column(DateTime)
    resolved_at = Column(DateTime)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="conversations")
    contact = relationship("MessagingContact", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation")
    assigned_user = relationship("User", back_populates="assigned_conversations")


class MessagingAutomation(Base):
    """Automated messaging workflows with AI"""
    __tablename__ = "messaging_automations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Automation details
    name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Trigger
    trigger_type = Column(String(100))  # keyword, time_based, event, ai_intent
    trigger_config = Column(JSON)
    
    # Workflow
    workflow_steps = Column(JSON)  # Complex workflow with conditions
    ai_powered = Column(Boolean, default=True)
    
    # Settings
    is_active = Column(Boolean, default=True)
    channels = Column(JSON, default=["sms", "whatsapp"])
    
    # Performance
    total_triggered = Column(Integer, default=0)
    currently_active = Column(Integer, default=0)
    completed_count = Column(Integer, default=0)
    
    # Analytics
    avg_completion_rate = Column(Float, default=0.0)
    avg_response_rate = Column(Float, default=0.0)
    revenue_generated = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="messaging_automations")


class WhatsAppBusinessProfile(Base):
    """WhatsApp Business account settings"""
    __tablename__ = "whatsapp_business_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Business info
    business_name = Column(String(255), nullable=False)
    phone_number = Column(String(50), nullable=False)
    whatsapp_business_id = Column(String(255))
    
    # Profile
    about = Column(String(500))
    address = Column(String(500))
    description = Column(Text)
    email = Column(String(255))
    website = Column(String(500))
    vertical = Column(String(100))  # Industry
    
    # Media
    profile_picture_url = Column(String(500))
    cover_photo_url = Column(String(500))
    
    # Verification
    is_verified = Column(Boolean, default=False)
    verified_name = Column(String(255))
    
    # Catalog
    catalog_enabled = Column(Boolean, default=False)
    catalog_id = Column(String(255))
    
    # Settings
    messaging_limits = Column(JSON, default={})
    quality_rating = Column(String(50))  # green, yellow, red
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="whatsapp_profiles")