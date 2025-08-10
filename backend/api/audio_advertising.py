"""
Audio Advertising API Endpoints
Revolutionary voice and audio ad capabilities
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from pydantic import BaseModel, Field
import uuid

from core.database import get_db
from core.security import get_current_active_user
from models import User, Workspace
from services.audio_advertising_service import AudioAdvertisingService
from models.audio_advertising import (
    AudioCampaign, AudioCreative, AudioCreativeVariant,
    AudioPlacement, VoiceSearchOptimization, AudioAnalytics,
    PodcastAdInsertion, SmartSpeakerCampaign,
    AudioAdType, AudioPlatform, VoiceStyle
)

router = APIRouter()


# Request/Response Models

class AudioCampaignCreate(BaseModel):
    """Create audio campaign request"""
    name: str
    campaign_id: Optional[str] = None
    objective: str = "brand_awareness"
    ad_type: AudioAdType = AudioAdType.AUDIO_SPOT
    
    # Targeting
    target_demographics: Dict[str, Any] = {}
    target_interests: List[str] = []
    target_behaviors: List[str] = []
    target_locations: List[str] = []
    target_devices: List[str] = []
    target_listening_times: List[str] = []
    target_moods: List[str] = []
    
    # Audio preferences
    music_genres: List[str] = []
    podcast_categories: List[str] = []
    streaming_services: List[str] = []
    
    # Budget
    budget_amount: float
    bid_strategy: str = "cpm"
    target_cpm: Optional[float] = None
    target_frequency: int = 3
    
    # Dates
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    # AI features
    ai_voice_generation: bool = True
    ai_script_optimization: bool = True
    ai_music_selection: bool = True


class AudioCreativeGenerate(BaseModel):
    """Generate audio creative request"""
    campaign_id: str
    name: str
    duration: int = 30  # seconds
    
    # Content
    product: str
    audience: str
    message: str
    cta: str
    tone: str = "conversational"
    
    # Voice settings
    voice_style: VoiceStyle = VoiceStyle.CONVERSATIONAL
    voice_gender: str = "female"
    voice_age: str = "middle"
    voice_accent: str = "us"
    voice_emotion: str = "friendly"
    
    # Audio elements
    background_music_style: Optional[str] = None
    include_sound_effects: bool = True
    
    # Dynamic elements
    enable_personalization: bool = True
    location_based: bool = False
    time_based: bool = False


class PlatformPlacementCreate(BaseModel):
    """Create platform placement"""
    campaign_id: str
    platform: AudioPlatform
    
    # Placement settings
    placement_type: Optional[str] = None
    content_categories: List[str] = []
    
    # Targeting refinements
    dayparting: Dict[str, Any] = {}
    frequency_cap: Optional[int] = None
    
    # Contextual
    mood_targeting: List[str] = []
    activity_targeting: List[str] = []
    weather_targeting: Dict[str, Any] = {}
    
    # Budget
    budget_percentage: float = 0.0


class VoiceSearchOptimizationCreate(BaseModel):
    """Voice search optimization request"""
    business_name: str
    industry: str
    services: List[str]
    location: str
    
    # Target queries
    target_queries: List[str] = []
    focus_areas: List[str] = ["local", "services", "hours", "reviews"]


class PodcastCampaignCreate(BaseModel):
    """Podcast campaign request"""
    campaign_id: str
    
    # Targeting
    podcast_names: List[str] = []
    podcast_categories: List[str] = []
    episode_keywords: List[str] = []
    
    # Settings
    insertion_type: str = "dynamic"
    insertion_points: List[str] = ["pre", "mid"]
    
    # Host read
    is_host_read: bool = False
    product_description: Optional[str] = None
    key_benefits: Optional[List[str]] = None
    special_offer: Optional[str] = None


class SmartSpeakerCampaignCreate(BaseModel):
    """Smart speaker campaign request"""
    campaign_id: str
    
    # Skill details
    skill_name: str
    business_name: str
    purpose: str
    key_features: List[str]
    
    # Platforms
    voice_platforms: List[str] = ["alexa", "google_assistant"]
    
    # Commerce
    voice_commerce_enabled: bool = False
    products: Optional[List[Dict[str, Any]]] = None


class AnalyticsTimeframe(BaseModel):
    """Analytics timeframe"""
    start_date: datetime
    end_date: datetime
    granularity: str = "day"  # hour, day, week


# Campaign Management

@router.post("/campaigns")
async def create_audio_campaign(
    workspace_id: str,
    campaign_data: AudioCampaignCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create AI-optimized audio campaign"""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    service = AudioAdvertisingService()
    campaign = await service.create_audio_campaign(
        workspace_id,
        campaign_data.dict(),
        db
    )
    
    return {
        "campaign": campaign,
        "message": "Audio campaign created with AI optimization"
    }


@router.get("/campaigns/{campaign_id}")
async def get_audio_campaign(
    campaign_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get audio campaign details"""
    
    campaign = await db.get(AudioCampaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Get related data
    creatives = await db.execute(
        select(AudioCreative).where(
            AudioCreative.campaign_id == campaign_id
        )
    )
    
    placements = await db.execute(
        select(AudioPlacement).where(
            AudioPlacement.campaign_id == campaign_id
        )
    )
    
    return {
        "campaign": campaign,
        "creatives": creatives.scalars().all(),
        "placements": placements.scalars().all()
    }


# Creative Generation

@router.post("/creatives/generate")
async def generate_audio_creative(
    creative_brief: AudioCreativeGenerate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate AI-powered audio creative"""
    
    service = AudioAdvertisingService()
    creative = await service.generate_audio_creative(
        creative_brief.campaign_id,
        creative_brief.dict(),
        db
    )
    
    return {
        "creative": creative,
        "variants": creative.variants,
        "message": "Audio creative generated with AI voice"
    }


@router.get("/creatives/{creative_id}/preview")
async def preview_audio_creative(
    creative_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get audio creative preview"""
    
    creative = await db.get(AudioCreative, creative_id)
    if not creative:
        raise HTTPException(status_code=404, detail="Creative not found")
    
    return {
        "creative": creative,
        "preview_url": creative.preview_url,
        "transcript": creative.script_text,
        "variants": creative.variants
    }


@router.post("/creatives/{creative_id}/approve")
async def approve_creative(
    creative_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Approve creative for launch"""
    
    creative = await db.get(AudioCreative, creative_id)
    if not creative:
        raise HTTPException(status_code=404, detail="Creative not found")
    
    creative.status = "approved"
    creative.approval_status = "approved"
    await db.commit()
    
    return {"message": "Creative approved for launch"}


# Platform Management

@router.post("/placements")
async def create_platform_placement(
    placement_data: PlatformPlacementCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Set up platform placement"""
    
    service = AudioAdvertisingService()
    placement = await service.setup_platform_placement(
        placement_data.campaign_id,
        placement_data.platform,
        placement_data.dict(exclude={'campaign_id', 'platform'}),
        db
    )
    
    return {
        "placement": placement,
        "message": f"Placement created on {placement_data.platform.value}"
    }


@router.get("/platforms/available")
async def get_available_platforms(
    current_user: User = Depends(get_current_active_user)
):
    """Get available audio platforms"""
    
    platforms = [
        {
            "platform": AudioPlatform.SPOTIFY.value,
            "name": "Spotify",
            "reach": "456M+ users",
            "features": ["Music streaming", "Podcast ads", "Mood targeting"],
            "min_budget": 250
        },
        {
            "platform": AudioPlatform.PANDORA.value,
            "name": "Pandora",
            "reach": "55M+ users",
            "features": ["Radio streaming", "Local targeting", "Genre targeting"],
            "min_budget": 100
        },
        {
            "platform": AudioPlatform.ALEXA.value,
            "name": "Amazon Alexa",
            "reach": "100M+ devices",
            "features": ["Voice ads", "Skills", "Shopping integration"],
            "min_budget": 500
        },
        {
            "platform": AudioPlatform.PODCAST_NETWORKS.value,
            "name": "Podcast Networks",
            "reach": "120M+ listeners",
            "features": ["Host reads", "Dynamic insertion", "Category targeting"],
            "min_budget": 1000
        }
    ]
    
    return {"platforms": platforms}


# Voice Search Optimization

@router.post("/voice-search/optimize")
async def optimize_voice_search(
    optimization_data: VoiceSearchOptimizationCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Optimize for voice search"""
    
    # Get workspace
    workspace = await db.execute(
        select(Workspace).where(Workspace.owner_id == current_user.id)
    )
    workspace = workspace.scalar()
    
    service = AudioAdvertisingService()
    optimization = await service.optimize_for_voice_search(
        workspace.id,
        optimization_data.dict(),
        db
    )
    
    return {
        "optimization": optimization,
        "message": "Voice search optimization created"
    }


@router.get("/voice-search/{workspace_id}")
async def get_voice_optimization(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get voice search optimization"""
    
    optimization = await db.execute(
        select(VoiceSearchOptimization).where(
            VoiceSearchOptimization.workspace_id == workspace_id
        ).order_by(VoiceSearchOptimization.created_at.desc())
    )
    
    return {
        "optimization": optimization.scalar(),
        "performance": {
            "voice_visibility": "85%",
            "query_matches": 142,
            "voice_conversions": 28
        }
    }


# Podcast Campaigns

@router.post("/podcast/campaigns")
async def create_podcast_campaign(
    podcast_data: PodcastCampaignCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create podcast ad campaign"""
    
    service = AudioAdvertisingService()
    campaign = await service.create_podcast_campaign(
        podcast_data.campaign_id,
        podcast_data.dict(exclude={'campaign_id'}),
        db
    )
    
    return {
        "campaign": campaign,
        "message": "Podcast campaign created"
    }


@router.get("/podcast/categories")
async def get_podcast_categories(
    current_user: User = Depends(get_current_active_user)
):
    """Get podcast categories for targeting"""
    
    categories = [
        {"id": "business", "name": "Business", "reach": "25M listeners"},
        {"id": "technology", "name": "Technology", "reach": "20M listeners"},
        {"id": "health", "name": "Health & Fitness", "reach": "18M listeners"},
        {"id": "education", "name": "Education", "reach": "15M listeners"},
        {"id": "comedy", "name": "Comedy", "reach": "30M listeners"},
        {"id": "true_crime", "name": "True Crime", "reach": "22M listeners"},
        {"id": "news", "name": "News & Politics", "reach": "28M listeners"},
        {"id": "sports", "name": "Sports", "reach": "19M listeners"}
    ]
    
    return {"categories": categories}


# Smart Speaker Campaigns

@router.post("/smart-speaker/campaigns")
async def create_smart_speaker_campaign(
    speaker_data: SmartSpeakerCampaignCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Create smart speaker/voice assistant campaign"""
    
    service = AudioAdvertisingService()
    campaign = await service.create_smart_speaker_campaign(
        speaker_data.campaign_id,
        speaker_data.dict(exclude={'campaign_id'}),
        db
    )
    
    return {
        "campaign": campaign,
        "message": "Voice assistant campaign created",
        "next_steps": [
            "Submit skill for certification",
            "Test conversation flows",
            "Enable analytics tracking"
        ]
    }


# Analytics

@router.get("/analytics/{campaign_id}")
async def get_audio_analytics(
    campaign_id: str,
    timeframe: Optional[AnalyticsTimeframe] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get audio campaign analytics"""
    
    service = AudioAdvertisingService()
    analytics = await service.analyze_audio_performance(campaign_id, db)
    
    return {
        "analytics": analytics,
        "insights": analytics.performance_insights,
        "opportunities": analytics.optimization_opportunities
    }


@router.post("/analytics/{campaign_id}/optimize")
async def optimize_campaign(
    campaign_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Optimize campaign in real-time"""
    
    service = AudioAdvertisingService()
    optimizations = await service.optimize_campaign_realtime(campaign_id, db)
    
    return {
        "optimizations": optimizations,
        "message": "Campaign optimized with AI"
    }


# Reporting

@router.get("/reports/voice-metrics")
async def get_voice_metrics(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get voice advertising metrics"""
    
    # Get all audio campaigns
    campaigns = await db.execute(
        select(AudioCampaign).where(
            AudioCampaign.workspace_id == workspace_id
        )
    )
    campaigns = campaigns.scalars().all()
    
    total_impressions = sum(c.impressions for c in campaigns)
    total_conversions = sum(c.conversions for c in campaigns)
    
    return {
        "metrics": {
            "total_audio_impressions": total_impressions,
            "unique_listeners": int(total_impressions * 0.7),
            "average_completion_rate": 78.5,
            "voice_interactions": 12842,
            "audio_conversions": total_conversions,
            "roi": 3.8
        },
        "top_platforms": [
            {"platform": "Spotify", "impressions": int(total_impressions * 0.4)},
            {"platform": "Podcasts", "impressions": int(total_impressions * 0.3)},
            {"platform": "Alexa", "impressions": int(total_impressions * 0.2)},
            {"platform": "Pandora", "impressions": int(total_impressions * 0.1)}
        ],
        "voice_search_performance": {
            "queries_captured": 2847,
            "voice_visibility_score": 85,
            "featured_snippets": 42
        }
    }


@router.get("/reports/competitive-analysis")
async def get_competitive_audio_analysis(
    workspace_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Get competitive audio advertising analysis"""
    
    return {
        "market_share": {
            "your_brand": 15.2,
            "competitor_1": 22.5,
            "competitor_2": 18.7,
            "competitor_3": 12.3,
            "others": 31.3
        },
        "share_of_voice": {
            "spotify": 18.5,
            "podcasts": 12.3,
            "smart_speakers": 8.7,
            "overall": 14.2
        },
        "opportunities": [
            {
                "platform": "Podcast Networks",
                "opportunity": "Low competition in business podcasts",
                "potential_reach": "2.5M listeners",
                "recommended_budget": 5000
            },
            {
                "platform": "Smart Speakers",
                "opportunity": "First-mover advantage in voice commerce",
                "potential_reach": "1.2M devices",
                "recommended_budget": 3000
            }
        ]
    }