"""
Audio Advertising Models
Revolutionary voice and audio ad capabilities that exceed Spotify Ad Studio, Pandora, and all competitors
"""

from sqlalchemy import Column, String, JSON, ForeignKey, DateTime, Boolean, Float, Integer, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from enum import Enum

from core.database import Base


class AudioAdType(str, Enum):
    """Types of audio ads"""
    AUDIO_SPOT = "audio_spot"
    PODCAST_AD = "podcast_ad"
    VOICE_SEARCH_AD = "voice_search_ad"
    SMART_SPEAKER_AD = "smart_speaker_ad"
    STREAMING_RADIO = "streaming_radio"
    AUDIO_PROGRAMMATIC = "audio_programmatic"
    VOICE_APP_AD = "voice_app_ad"
    AUDIO_NATIVE = "audio_native"


class AudioPlatform(str, Enum):
    """Audio advertising platforms"""
    SPOTIFY = "spotify"
    PANDORA = "pandora"
    YOUTUBE_MUSIC = "youtube_music"
    APPLE_MUSIC = "apple_music"
    AMAZON_MUSIC = "amazon_music"
    SOUNDCLOUD = "soundcloud"
    IHEARTRADIO = "iheartradio"
    PODCAST_NETWORKS = "podcast_networks"
    ALEXA = "alexa"
    GOOGLE_ASSISTANT = "google_assistant"
    SIRI = "siri"


class VoiceStyle(str, Enum):
    """AI voice styles"""
    CONVERSATIONAL = "conversational"
    PROFESSIONAL = "professional"
    ENERGETIC = "energetic"
    CALM = "calm"
    AUTHORITATIVE = "authoritative"
    FRIENDLY = "friendly"
    URGENT = "urgent"
    STORYTELLING = "storytelling"


class AudioCampaign(Base):
    """Audio advertising campaigns with AI optimization"""
    __tablename__ = "audio_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id"), nullable=False)
    
    # Campaign details
    name = Column(String(255), nullable=False)
    objective = Column(String(100))  # brand_awareness, traffic, conversions, etc.
    
    # Targeting
    target_demographics = Column(JSON, default={})
    target_interests = Column(JSON, default=[])
    target_behaviors = Column(JSON, default=[])
    target_locations = Column(JSON, default=[])
    target_devices = Column(JSON, default=[])  # smart_speakers, mobile, desktop
    target_listening_times = Column(JSON, default=[])  # peak times
    target_moods = Column(JSON, default=[])  # contextual mood targeting
    
    # Audio preferences
    music_genres = Column(JSON, default=[])
    podcast_categories = Column(JSON, default=[])
    streaming_services = Column(JSON, default=[])
    
    # Budget and bidding
    budget_amount = Column(Float, nullable=False)
    bid_strategy = Column(String(50))  # cpm, cpc, cpa
    target_cpm = Column(Float)
    target_frequency = Column(Integer, default=3)  # times per user
    
    # Creative settings
    dynamic_creative = Column(Boolean, default=True)
    personalization_level = Column(String(50), default="high")
    
    # AI features
    ai_voice_generation = Column(Boolean, default=True)
    ai_script_optimization = Column(Boolean, default=True)
    ai_music_selection = Column(Boolean, default=True)
    ai_timing_optimization = Column(Boolean, default=True)
    
    # Performance
    impressions = Column(Integer, default=0)
    listens_completed = Column(Integer, default=0)
    completion_rate = Column(Float, default=0.0)
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    
    # Status
    status = Column(String(50), default="draft")
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creatives = relationship("AudioCreative", back_populates="campaign", cascade="all, delete-orphan")
    placements = relationship("AudioPlacement", back_populates="campaign", cascade="all, delete-orphan")


class AudioCreative(Base):
    """Audio ad creatives with AI generation"""
    __tablename__ = "audio_creatives"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("audio_campaigns.id"), nullable=False)
    
    # Creative details
    name = Column(String(255), nullable=False)
    creative_type = Column(String(50), default=AudioAdType.AUDIO_SPOT)
    duration_seconds = Column(Integer, nullable=False)  # 15, 30, 60
    
    # Script
    script_text = Column(Text)
    script_variations = Column(JSON, default=[])  # AI variations
    
    # Voice settings
    voice_style = Column(String(50), default=VoiceStyle.CONVERSATIONAL)
    voice_gender = Column(String(20))  # male, female, neutral
    voice_age = Column(String(20))  # young, middle, senior
    voice_accent = Column(String(50))  # us, uk, au, etc.
    voice_emotion = Column(String(50))  # happy, serious, excited
    custom_voice_id = Column(String(100))  # for celebrity/brand voices
    
    # Audio elements
    background_music_style = Column(String(100))
    music_volume = Column(Float, default=0.3)  # 0-1
    sound_effects = Column(JSON, default=[])
    
    # AI-generated elements
    ai_voice_file_url = Column(String(500))
    ai_voice_quality_score = Column(Float)  # 0-100
    ai_script_score = Column(Float)  # 0-100
    ai_music_url = Column(String(500))
    
    # Dynamic elements
    dynamic_elements = Column(JSON, default={})  # {location}, {time}, {weather}
    personalization_variables = Column(JSON, default=[])
    
    # Files
    master_audio_url = Column(String(500))
    preview_url = Column(String(500))
    transcript_url = Column(String(500))
    
    # Interactive elements
    is_interactive = Column(Boolean, default=False)
    voice_commands = Column(JSON, default=[])  # for smart speakers
    response_actions = Column(JSON, default={})
    
    # Performance
    play_count = Column(Integer, default=0)
    completion_rate = Column(Float, default=0.0)
    engagement_rate = Column(Float, default=0.0)
    quality_score = Column(Float, default=0.0)  # 0-100
    
    # A/B testing
    is_variant = Column(Boolean, default=False)
    variant_group = Column(String(50))
    performance_rank = Column(Integer)
    
    # Status
    status = Column(String(50), default="draft")
    approval_status = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("AudioCampaign", back_populates="creatives")
    variants = relationship("AudioCreativeVariant", back_populates="creative", cascade="all, delete-orphan")


class AudioCreativeVariant(Base):
    """AI-generated creative variants for testing"""
    __tablename__ = "audio_creative_variants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    creative_id = Column(UUID(as_uuid=True), ForeignKey("audio_creatives.id"), nullable=False)
    
    # Variant details
    variant_name = Column(String(255))
    variant_type = Column(String(50))  # voice, script, music, timing
    
    # Changes
    changes_made = Column(JSON, default={})
    ai_reasoning = Column(Text)
    
    # Performance prediction
    predicted_performance = Column(Float)  # 0-100
    confidence_score = Column(Float)  # 0-100
    
    # Actual performance
    impressions = Column(Integer, default=0)
    completion_rate = Column(Float, default=0.0)
    engagement_rate = Column(Float, default=0.0)
    conversion_rate = Column(Float, default=0.0)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_winner = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    creative = relationship("AudioCreative", back_populates="variants")


class AudioPlacement(Base):
    """Audio ad placements across platforms"""
    __tablename__ = "audio_placements"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("audio_campaigns.id"), nullable=False)
    
    # Platform details
    platform = Column(String(50), nullable=False)
    platform_account_id = Column(String(255))
    
    # Placement settings
    placement_type = Column(String(100))  # pre-roll, mid-roll, post-roll
    content_categories = Column(JSON, default=[])  # music genres, podcast types
    
    # Targeting refinements
    dayparting = Column(JSON, default={})  # hour-by-hour scheduling
    frequency_cap = Column(Integer)
    
    # Contextual targeting
    mood_targeting = Column(JSON, default=[])  # happy, sad, energetic
    activity_targeting = Column(JSON, default=[])  # working out, commuting
    weather_targeting = Column(JSON, default={})
    
    # Budget allocation
    budget_percentage = Column(Float, default=0.0)
    spend_amount = Column(Float, default=0.0)
    
    # Performance
    impressions = Column(Integer, default=0)
    reach = Column(Integer, default=0)
    frequency = Column(Float, default=0.0)
    completion_rate = Column(Float, default=0.0)
    cpm = Column(Float, default=0.0)
    
    # Status
    is_active = Column(Boolean, default=True)
    platform_status = Column(String(50))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    campaign = relationship("AudioCampaign", back_populates="placements")


class VoiceSearchOptimization(Base):
    """Voice search optimization for audio ads"""
    __tablename__ = "voice_search_optimizations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workspace_id = Column(UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False)
    
    # Target queries
    target_voice_queries = Column(JSON, default=[])
    target_question_types = Column(JSON, default=[])  # what, where, how
    target_intents = Column(JSON, default=[])  # buy, find, learn
    
    # Optimization
    conversational_keywords = Column(JSON, default=[])
    long_tail_phrases = Column(JSON, default=[])
    natural_language_patterns = Column(JSON, default=[])
    
    # Content
    voice_response_script = Column(Text)
    follow_up_prompts = Column(JSON, default=[])
    
    # Schema markup
    structured_data = Column(JSON, default={})
    
    # Performance
    voice_impressions = Column(Integer, default=0)
    voice_clicks = Column(Integer, default=0)
    position_average = Column(Float, default=0.0)
    
    # AI insights
    query_analysis = Column(JSON, default={})
    optimization_suggestions = Column(JSON, default=[])
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AudioAnalytics(Base):
    """Advanced audio advertising analytics"""
    __tablename__ = "audio_analytics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("audio_campaigns.id"), nullable=False)
    
    # Listening metrics
    total_listens = Column(Integer, default=0)
    unique_listeners = Column(Integer, default=0)
    average_listen_duration = Column(Float, default=0.0)
    skip_rate = Column(Float, default=0.0)
    
    # Engagement metrics
    voice_interactions = Column(Integer, default=0)
    brand_mentions = Column(Integer, default=0)
    share_rate = Column(Float, default=0.0)
    save_rate = Column(Float, default=0.0)
    
    # Audience insights
    listener_demographics = Column(JSON, default={})
    listening_devices = Column(JSON, default={})
    listening_contexts = Column(JSON, default={})  # commute, workout, etc.
    peak_listening_times = Column(JSON, default={})
    
    # Attribution
    audio_attributed_conversions = Column(Integer, default=0)
    cross_device_conversions = Column(Integer, default=0)
    offline_impact_score = Column(Float, default=0.0)
    
    # Brand lift
    brand_awareness_lift = Column(Float, default=0.0)
    consideration_lift = Column(Float, default=0.0)
    purchase_intent_lift = Column(Float, default=0.0)
    
    # Competitive metrics
    share_of_voice = Column(Float, default=0.0)  # in category
    competitive_win_rate = Column(Float, default=0.0)
    
    # AI insights
    performance_insights = Column(JSON, default=[])
    optimization_opportunities = Column(JSON, default=[])
    predicted_outcomes = Column(JSON, default={})
    
    calculated_at = Column(DateTime, default=datetime.utcnow)


class PodcastAdInsertion(Base):
    """Dynamic podcast ad insertion"""
    __tablename__ = "podcast_ad_insertions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("audio_campaigns.id"), nullable=False)
    
    # Podcast targeting
    podcast_names = Column(JSON, default=[])
    podcast_categories = Column(JSON, default=[])
    episode_keywords = Column(JSON, default=[])
    
    # Insertion settings
    insertion_type = Column(String(50))  # dynamic, baked-in, programmatic
    insertion_points = Column(JSON, default=[])  # pre, mid, post
    
    # Host read settings
    is_host_read = Column(Boolean, default=False)
    host_talking_points = Column(JSON, default=[])
    host_read_guidelines = Column(Text)
    
    # Contextual matching
    content_matching = Column(Boolean, default=True)
    sentiment_matching = Column(Boolean, default=True)
    topic_relevance_threshold = Column(Float, default=0.7)
    
    # Performance
    downloads_reached = Column(Integer, default=0)
    completion_rate = Column(Float, default=0.0)
    engagement_rate = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SmartSpeakerCampaign(Base):
    """Voice assistant and smart speaker campaigns"""
    __tablename__ = "smart_speaker_campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("audio_campaigns.id"), nullable=False)
    
    # Platform settings
    voice_platforms = Column(JSON, default=[])  # alexa, google, siri
    
    # Skill/Action details
    skill_name = Column(String(255))
    invocation_phrases = Column(JSON, default=[])
    
    # Interaction design
    conversation_flows = Column(JSON, default={})
    response_variations = Column(JSON, default={})
    fallback_responses = Column(JSON, default=[])
    
    # Commerce integration
    voice_commerce_enabled = Column(Boolean, default=False)
    product_catalog = Column(JSON, default=[])
    voice_ordering_flow = Column(JSON, default={})
    
    # Analytics
    skill_invocations = Column(Integer, default=0)
    conversation_completions = Column(Integer, default=0)
    voice_purchases = Column(Integer, default=0)
    average_session_duration = Column(Float, default=0.0)
    
    # AI features
    nlp_model = Column(String(100))
    intent_recognition_accuracy = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)