"""
Business Profile Models
For capturing business identity, branding, and values
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class BusinessStage(str, Enum):
    """Business development stages"""
    STARTUP = "startup"
    GROWING = "growing"
    ESTABLISHED = "established"
    ENTERPRISE = "enterprise"


class IndustryType(str, Enum):
    """Primary industry types with focus on law firms"""
    LAW_FIRM = "law_firm"
    MEDICAL_PRACTICE = "medical_practice"
    DENTAL_PRACTICE = "dental_practice"
    FINANCIAL_SERVICES = "financial_services"
    REAL_ESTATE = "real_estate"
    HOME_SERVICES = "home_services"
    PROFESSIONAL_SERVICES = "professional_services"
    ECOMMERCE = "ecommerce"
    SAAS = "saas"
    OTHER = "other"


class BusinessProfile(Base):
    """Complete business profile and identity"""
    __tablename__ = "business_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False, unique=True)
    
    # Basic Information
    business_name = Column(String(255), nullable=False)
    legal_name = Column(String(255))
    industry = Column(String(50), nullable=False)
    sub_industry = Column(String(100))  # e.g., "personal_injury" for law firms
    business_stage = Column(String(50), default=BusinessStage.GROWING)
    years_in_business = Column(Integer, default=0)
    
    # Mission, Vision, Values
    mission_statement = Column(Text)
    vision_statement = Column(Text)
    core_values = Column(JSON, default=[])  # List of {value, description}
    unique_value_proposition = Column(Text)
    
    # Service Standards
    service_standards = Column(JSON, default=[])  # List of standards
    quality_guarantees = Column(JSON, default=[])
    response_time_commitment = Column(String(100))  # "24 hours", "Same day", etc.
    
    # Target Market
    target_audience = Column(JSON, default={})  # Demographics, psychographics
    ideal_client_profile = Column(Text)
    geographic_markets = Column(JSON, default=[])  # List of locations served
    
    # Competitive Positioning
    key_differentiators = Column(JSON, default=[])
    competitive_advantages = Column(JSON, default=[])
    market_position = Column(String(100))  # "Premium", "Value", "Specialist"
    
    # Company Culture
    company_culture = Column(Text)
    team_size = Column(String(50))  # "1-10", "11-50", etc.
    
    # Goals and Objectives
    business_goals = Column(JSON, default=[])  # Short and long term goals
    revenue_goals = Column(JSON, default={})
    growth_targets = Column(JSON, default={})
    
    # Profile Completion
    profile_completion = Column(Integer, default=0)  # Percentage
    onboarding_completed = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace", back_populates="business_profile")
    brand_identity = relationship("BrandIdentity", back_populates="business_profile", uselist=False)
    service_offerings = relationship("ServiceOffering", back_populates="business_profile")
    client_personas = relationship("ClientPersona", back_populates="business_profile")


class BrandIdentity(Base):
    """Brand identity and visual guidelines"""
    __tablename__ = "brand_identities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_profile_id = Column(UUID(as_uuid=True), ForeignKey("business_profiles.id"), nullable=False, unique=True)
    
    # Brand Basics
    brand_name = Column(String(255))  # May differ from business name
    tagline = Column(String(500))
    brand_story = Column(Text)
    
    # Visual Identity
    logo_url = Column(String(1000))
    logo_variations = Column(JSON, default={})  # Different versions/formats
    
    # Colors
    primary_color = Column(String(7))  # Hex color
    secondary_color = Column(String(7))
    accent_colors = Column(JSON, default=[])  # List of hex colors
    color_palette = Column(JSON, default={})  # Complete palette with names
    
    # Typography
    primary_font = Column(String(100))
    secondary_font = Column(String(100))
    font_guidelines = Column(JSON, default={})
    
    # Brand Voice
    brand_personality = Column(JSON, default=[])  # Adjectives describing brand
    tone_of_voice = Column(String(100))  # "Professional", "Friendly", etc.
    communication_style = Column(Text)
    messaging_pillars = Column(JSON, default=[])
    
    # Brand Guidelines
    do_guidelines = Column(JSON, default=[])  # What to do
    dont_guidelines = Column(JSON, default=[])  # What not to do
    
    # Digital Presence
    website_url = Column(String(500))
    social_media_handles = Column(JSON, default={})
    
    # Files
    brand_assets = Column(JSON, default={})  # Links to uploaded files
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    business_profile = relationship("BusinessProfile", back_populates="brand_identity")


class ServiceOffering(Base):
    """Services or products offered by the business"""
    __tablename__ = "service_offerings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_profile_id = Column(UUID(as_uuid=True), ForeignKey("business_profiles.id"), nullable=False)
    
    # Service Details
    service_name = Column(String(255), nullable=False)
    service_category = Column(String(100))
    description = Column(Text)
    
    # Pricing
    pricing_model = Column(String(50))  # "hourly", "fixed", "contingency", "subscription"
    price_range = Column(JSON, default={})  # {min, max, currency}
    
    # Features
    key_features = Column(JSON, default=[])
    benefits = Column(JSON, default=[])
    
    # Delivery
    delivery_method = Column(String(100))  # "in-person", "remote", "hybrid"
    typical_duration = Column(String(100))
    
    # Priority
    is_primary = Column(Boolean, default=False)
    display_order = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    business_profile = relationship("BusinessProfile", back_populates="service_offerings")


class ClientPersona(Base):
    """Ideal client personas for targeting"""
    __tablename__ = "client_personas"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    business_profile_id = Column(UUID(as_uuid=True), ForeignKey("business_profiles.id"), nullable=False)
    
    # Persona Details
    persona_name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Demographics
    age_range = Column(JSON, default={})  # {min, max}
    gender = Column(String(50))
    income_range = Column(JSON, default={})
    education_level = Column(String(100))
    occupation = Column(String(200))
    location = Column(String(200))
    
    # Psychographics
    goals = Column(JSON, default=[])
    challenges = Column(JSON, default=[])
    values = Column(JSON, default=[])
    interests = Column(JSON, default=[])
    
    # Behavior
    buying_behavior = Column(Text)
    decision_factors = Column(JSON, default=[])
    preferred_channels = Column(JSON, default=[])  # How they find services
    
    # Marketing
    messaging_themes = Column(JSON, default=[])
    content_preferences = Column(JSON, default=[])
    
    # Priority
    is_primary = Column(Boolean, default=False)
    percentage_of_business = Column(Integer)  # Estimated %
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    business_profile = relationship("BusinessProfile", back_populates="client_personas")


class BrandingWizardProgress(Base):
    """Track progress through branding wizard"""
    __tablename__ = "branding_wizard_progress"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Progress tracking
    current_step = Column(Integer, default=1)
    total_steps = Column(Integer, default=10)
    completed_steps = Column(JSON, default=[])
    
    # Step data (temporary storage)
    step_data = Column(JSON, default={})
    
    # AI assistance used
    ai_suggestions_used = Column(JSON, default=[])
    
    # Status
    status = Column(String(50), default="in_progress")  # in_progress, completed, abandoned
    
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    workspace = relationship("Workspace")


class IndustryTemplate(Base):
    """Pre-built templates for different industries"""
    __tablename__ = "industry_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Template info
    industry = Column(String(50), nullable=False)
    sub_industry = Column(String(100))
    template_name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Pre-filled content
    mission_template = Column(Text)
    vision_template = Column(Text)
    values_template = Column(JSON, default=[])
    service_standards_template = Column(JSON, default=[])
    
    # Suggested content
    suggested_services = Column(JSON, default=[])
    suggested_differentiators = Column(JSON, default=[])
    suggested_personas = Column(JSON, default=[])
    
    # Keywords and messaging
    keyword_suggestions = Column(JSON, default=[])
    messaging_themes = Column(JSON, default=[])
    
    # Visual suggestions
    color_schemes = Column(JSON, default=[])
    font_combinations = Column(JSON, default=[])
    
    # Metadata
    is_active = Column(Boolean, default=True)
    usage_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)