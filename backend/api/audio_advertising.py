"""
Audio Advertising API endpoints
Endpoints for managing audio advertising campaigns with Voice AI
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, File, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from pydantic import BaseModel, Field
import io

from core.database import get_db
from core.auth import get_current_user
from models import User, Campaign, Workspace
from models.audio_advertising import (
    AudioCampaign, AudioCreative, VoiceProfile,
    AudioPlacement, AudioAnalytics, VoiceInteraction,
    AudioPlatform, VoiceStyle, AudioAdType
)
from services.audio_advertising_service import AudioAdvertisingService
from agents.audio_strategist_agent import AudioStrategistAgent
from ml.models.audio_optimization import AudioOptimizationModel
from core.redis_client import redis_client
from loguru import logger


router = APIRouter()


class AudioCampaignCreate(BaseModel):
    """Schema for creating audio campaigns."""
    name: str = Field(..., description="Campaign name")
    workspace_id: str = Field(..., description="Workspace ID")
    platforms: List[AudioPlatform] = Field(..., description="Target audio platforms")
    budget: float = Field(..., description="Campaign budget")
    daily_budget: Optional[float] = Field(None, description="Daily budget cap")
    start_date: datetime = Field(..., description="Campaign start date")
    end_date: Optional[datetime] = Field(None, description="Campaign end date")
    targeting: Dict[str, Any] = Field(..., description="Audience targeting configuration")
    objectives: List[str] = Field(..., description="Campaign objectives")
    use_ai_optimization: bool = Field(True, description="Enable AI optimization")


class VoiceGenerationRequest(BaseModel):
    """Schema for AI voice generation."""
    script: str = Field(..., description="Script to convert to speech")
    voice_style: VoiceStyle = Field(..., description="Voice style")
    voice_config: Dict[str, Any] = Field(default_factory=dict, description="Voice configuration")
    language: str = Field("en-US", description="Language code")
    provider: str = Field("elevenlabs", description="Voice provider (elevenlabs/polly)")
    optimize_for_platform: Optional[AudioPlatform] = Field(None, description="Optimize for specific platform")


class SpotifyAdCreate(BaseModel):
    """Schema for creating Spotify ads."""
    campaign_id: str = Field(..., description="Parent campaign ID")
    name: str = Field(..., description="Ad name")
    audio_creative_id: str = Field(..., description="Audio creative ID")
    targeting: Dict[str, Any] = Field(..., description="Spotify targeting options")
    budget: float = Field(..., description="Ad budget")
    bid_amount: float = Field(..., description="CPM bid amount")
    schedule: Optional[Dict[str, Any]] = Field(None, description="Ad scheduling")


class PodcastAdCreate(BaseModel):
    """Schema for creating podcast ads."""
    campaign_id: str = Field(..., description="Parent campaign ID")
    name: str = Field(..., description="Ad name")
    ad_type: str = Field(..., description="host_read or dynamic_insertion")
    targeting: Dict[str, Any] = Field(..., description="Podcast targeting")
    categories: List[str] = Field(..., description="Podcast categories")
    shows: Optional[List[str]] = Field(None, description="Specific podcast shows")
    audio_creative_id: Optional[str] = Field(None, description="For dynamic insertion")
    host_talking_points: Optional[str] = Field(None, description="For host reads")


class VoiceAssistantAdCreate(BaseModel):
    """Schema for voice assistant ads."""
    campaign_id: str = Field(..., description="Parent campaign ID")
    name: str = Field(..., description="Ad name")
    platforms: List[str] = Field(..., description="alexa, google_assistant, siri")
    interaction_model: Dict[str, Any] = Field(..., description="Voice interaction configuration")
    audio_creative_id: str = Field(..., description="Audio creative ID")
    wake_phrases: List[str] = Field(..., description="Activation phrases")
    response_variations: List[str] = Field(..., description="Response variations")


class AudioOptimizationRequest(BaseModel):
    """Schema for campaign optimization."""
    campaign_id: str = Field(..., description="Campaign to optimize")
    optimization_goals: List[str] = Field(..., description="Optimization objectives")
    constraints: Optional[Dict[str, Any]] = Field(None, description="Optimization constraints")
    auto_apply: bool = Field(False, description="Automatically apply optimizations")


@router.post("/campaigns", response_model=Dict[str, Any])
async def create_audio_campaign(
    campaign: AudioCampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a new audio advertising campaign with AI optimization."""
    
    # Verify workspace access
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Initialize service
    audio_service = AudioAdvertisingService()
    
    try:
        # Create campaign
        result = await audio_service.create_audio_campaign(
            workspace_id=campaign.workspace_id,
            campaign_data={
                "name": campaign.name,
                "platforms": [p.value for p in campaign.platforms],
                "budget": campaign.budget,
                "daily_budget": campaign.daily_budget,
                "start_date": campaign.start_date,
                "end_date": campaign.end_date,
                "targeting": campaign.targeting,
                "objectives": campaign.objectives,
                "use_ai_optimization": campaign.use_ai_optimization
            },
            db=db
        )
        
        # Initialize AI strategist if enabled
        if campaign.use_ai_optimization:
            strategist = AudioStrategistAgent(db, result["campaign_id"])
            await strategist.create_optimization_task(
                optimization_frequency="daily",
                focus_areas=["creative_performance", "platform_efficiency"]
            )
        
        return result
        
    except Exception as e:
        logger.error(f"Error creating audio campaign: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/voice/generate", response_model=Dict[str, Any])
async def generate_ai_voice(
    request: VoiceGenerationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Generate AI voiceover for audio ads."""
    
    audio_service = AudioAdvertisingService()
    
    try:
        # Generate voice
        result = await audio_service.generate_ai_voiceover(
            script=request.script,
            voice_config={
                "style": request.voice_style.value,
                "language": request.language,
                "provider": request.provider,
                **request.voice_config
            },
            optimize_for_platform=request.optimize_for_platform,
            db=db
        )
        
        # Cache the audio for quick retrieval
        cache_key = f"audio:voice:{result['audio_id']}"
        await redis_client.setex(
            cache_key,
            3600,  # 1 hour cache
            result["audio_url"]
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error generating AI voice: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/voice/audio/{audio_id}")
async def get_generated_audio(
    audio_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> StreamingResponse:
    """Stream generated audio file."""
    
    # Check cache first
    cache_key = f"audio:voice:{audio_id}"
    cached_url = await redis_client.get(cache_key)
    
    if cached_url:
        # Retrieve from storage
        audio_service = AudioAdvertisingService()
        audio_data = await audio_service._get_audio_from_storage(cached_url)
        
        return StreamingResponse(
            io.BytesIO(audio_data),
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f"attachment; filename=voice_{audio_id}.mp3"
            }
        )
    
    raise HTTPException(status_code=404, detail="Audio not found")


@router.post("/spotify/ads", response_model=Dict[str, Any])
async def create_spotify_ad(
    ad: SpotifyAdCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create Spotify advertising campaign."""
    
    # Verify campaign access
    campaign = await db.get(AudioCampaign, ad.campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    audio_service = AudioAdvertisingService()
    
    try:
        result = await audio_service.create_spotify_campaign(
            campaign_id=ad.campaign_id,
            ad_config={
                "name": ad.name,
                "audio_creative_id": ad.audio_creative_id,
                "targeting": ad.targeting,
                "budget": ad.budget,
                "bid_amount": ad.bid_amount,
                "schedule": ad.schedule
            },
            db=db
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error creating Spotify ad: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/podcasts/ads", response_model=Dict[str, Any])
async def create_podcast_ad(
    ad: PodcastAdCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create podcast advertising campaign."""
    
    # Verify campaign access
    campaign = await db.get(AudioCampaign, ad.campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    audio_service = AudioAdvertisingService()
    
    try:
        result = await audio_service.create_podcast_advertising(
            campaign_id=ad.campaign_id,
            podcast_config={
                "name": ad.name,
                "ad_type": ad.ad_type,
                "targeting": ad.targeting,
                "categories": ad.categories,
                "shows": ad.shows,
                "audio_creative_id": ad.audio_creative_id,
                "host_talking_points": ad.host_talking_points
            },
            db=db
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error creating podcast ad: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/voice-assistants/ads", response_model=Dict[str, Any])
async def create_voice_assistant_ad(
    ad: VoiceAssistantAdCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create voice assistant advertising (Alexa, Google Assistant)."""
    
    # Verify campaign access
    campaign = await db.get(AudioCampaign, ad.campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    audio_service = AudioAdvertisingService()
    
    try:
        result = await audio_service.create_voice_assistant_campaign(
            campaign_id=ad.campaign_id,
            assistant_config={
                "name": ad.name,
                "platforms": ad.platforms,
                "interaction_model": ad.interaction_model,
                "audio_creative_id": ad.audio_creative_id,
                "wake_phrases": ad.wake_phrases,
                "response_variations": ad.response_variations
            },
            db=db
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error creating voice assistant ad: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/{campaign_id}/optimize", response_model=Dict[str, Any])
async def optimize_audio_campaign(
    campaign_id: str,
    optimization: AudioOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Optimize audio campaign using AI."""
    
    # Verify campaign access
    campaign = await db.get(AudioCampaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    audio_service = AudioAdvertisingService()
    
    try:
        result = await audio_service.optimize_audio_campaign(
            campaign_id=campaign_id,
            optimization_params={
                "goals": optimization.optimization_goals,
                "constraints": optimization.constraints,
                "auto_apply": optimization.auto_apply
            },
            db=db
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error optimizing campaign: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/campaigns/{campaign_id}/analytics", response_model=Dict[str, Any])
async def get_audio_analytics(
    campaign_id: str,
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    platform: Optional[AudioPlatform] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get detailed audio campaign analytics."""
    
    # Verify campaign access
    campaign = await db.get(AudioCampaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    audio_service = AudioAdvertisingService()
    
    try:
        analytics = await audio_service.get_campaign_analytics(
            campaign_id=campaign_id,
            start_date=start_date,
            end_date=end_date,
            platform=platform,
            db=db
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Error getting analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/campaigns", response_model=Dict[str, Any])
async def list_audio_campaigns(
    workspace_id: str,
    status: Optional[str] = Query(None),
    platform: Optional[AudioPlatform] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """List audio campaigns for workspace."""
    
    # Verify workspace access
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Build query
    query = select(AudioCampaign).where(
        AudioCampaign.workspace_id == workspace_id
    )
    
    if status:
        query = query.where(AudioCampaign.status == status)
    
    if platform:
        query = query.where(AudioCampaign.platforms.contains([platform]))
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    # Get campaigns
    query = query.offset(skip).limit(limit).order_by(AudioCampaign.created_at.desc())
    result = await db.execute(query)
    campaigns = result.scalars().all()
    
    return {
        "total": total,
        "campaigns": [
            {
                "id": str(campaign.id),
                "name": campaign.name,
                "status": campaign.status,
                "platforms": campaign.platforms,
                "budget": campaign.budget,
                "spend": campaign.total_spend,
                "performance": {
                    "impressions": campaign.performance_metrics.get("impressions", 0),
                    "listens": campaign.performance_metrics.get("listens", 0),
                    "completion_rate": campaign.performance_metrics.get("completion_rate", 0)
                },
                "created_at": campaign.created_at.isoformat()
            }
            for campaign in campaigns
        ]
    }


@router.get("/voice/styles", response_model=Dict[str, Any])
async def get_available_voice_styles(
    provider: Optional[str] = Query(None),
    language: str = Query("en-US"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get available AI voice styles and options."""
    
    voice_styles = {
        "elevenlabs": {
            "styles": [
                {
                    "id": "conversational",
                    "name": "Conversational",
                    "description": "Natural, friendly conversation",
                    "use_cases": ["podcasts", "testimonials"]
                },
                {
                    "id": "professional",
                    "name": "Professional",
                    "description": "Clear, authoritative delivery",
                    "use_cases": ["corporate", "announcements"]
                },
                {
                    "id": "energetic",
                    "name": "Energetic",
                    "description": "Upbeat, enthusiastic tone",
                    "use_cases": ["promotions", "events"]
                },
                {
                    "id": "storytelling",
                    "name": "Storytelling",
                    "description": "Engaging narrative style",
                    "use_cases": ["brand stories", "testimonials"]
                }
            ],
            "voices": [
                {"id": "adam", "gender": "male", "age": "middle"},
                {"id": "emily", "gender": "female", "age": "young"},
                {"id": "james", "gender": "male", "age": "mature"},
                {"id": "sophia", "gender": "female", "age": "middle"}
            ]
        },
        "polly": {
            "styles": [
                {
                    "id": "neural",
                    "name": "Neural",
                    "description": "Most natural sounding",
                    "use_cases": ["all"]
                },
                {
                    "id": "standard",
                    "name": "Standard",
                    "description": "Traditional TTS",
                    "use_cases": ["simple messages"]
                }
            ],
            "voices": [
                {"id": "Matthew", "gender": "male", "neural": True},
                {"id": "Joanna", "gender": "female", "neural": True},
                {"id": "Kevin", "gender": "male", "neural": True}
            ]
        }
    }
    
    if provider:
        return {"provider": provider, **voice_styles.get(provider, {})}
    
    return {"providers": voice_styles}


@router.post("/campaigns/{campaign_id}/strategy", response_model=Dict[str, Any])
async def develop_campaign_strategy(
    campaign_id: str,
    business_goals: Dict[str, Any],
    target_audience: Dict[str, Any],
    budget: float,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Develop AI-powered audio campaign strategy."""
    
    # Verify campaign access
    campaign = await db.get(AudioCampaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Initialize strategist agent
    strategist = AudioStrategistAgent(db, campaign_id)
    
    try:
        strategy = await strategist.develop_audio_strategy(
            business_goals=business_goals,
            target_audience=target_audience,
            budget=budget
        )
        
        # Store strategy
        campaign.strategy = strategy
        await db.commit()
        
        return strategy
        
    except Exception as e:
        logger.error(f"Error developing strategy: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/platforms/{platform}/insights", response_model=Dict[str, Any])
async def get_platform_insights(
    platform: AudioPlatform,
    audience_segment: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get platform-specific insights and best practices."""
    
    insights = {
        "spotify": {
            "audience_size": "450M+ active users",
            "demographics": {
                "age_groups": {"18-24": 0.29, "25-34": 0.35, "35-44": 0.22},
                "gender": {"male": 0.56, "female": 0.44},
                "top_markets": ["US", "UK", "Brazil", "Germany", "Mexico"]
            },
            "best_practices": [
                "15-30 second ads perform best",
                "Target based on music genres and moods",
                "Peak listening: commute hours and evenings",
                "Podcast ads have 2x engagement"
            ],
            "ad_formats": [
                {"type": "audio_spot", "duration": "15-30s", "cpm": "$15-25"},
                {"type": "podcast_ad", "duration": "30-60s", "cpm": "$25-40"},
                {"type": "video_takeover", "duration": "30s", "cpm": "$30-50"}
            ]
        },
        "podcast": {
            "audience_size": "120M+ monthly listeners (US)",
            "demographics": {
                "age_groups": {"18-34": 0.48, "35-54": 0.39},
                "education": {"college+": 0.68},
                "income": {"$75k+": 0.45}
            },
            "best_practices": [
                "Host-read ads have 3x better recall",
                "60-90 second formats optimal",
                "Target by content categories",
                "Mid-roll performs better than pre-roll"
            ],
            "top_categories": [
                "Society & Culture",
                "Comedy",
                "News",
                "True Crime",
                "Business"
            ]
        }
    }
    
    platform_insights = insights.get(platform.value, {})
    
    if audience_segment:
        # Add segment-specific insights
        platform_insights["segment_insights"] = {
            "segment": audience_segment,
            "recommendations": [
                f"Focus on {audience_segment} interests",
                "Use conversational tone",
                "Include segment-specific references"
            ]
        }
    
    return {
        "platform": platform.value,
        "insights": platform_insights
    }


@router.post("/test/voice-interaction", response_model=Dict[str, Any])
async def test_voice_interaction(
    interaction_script: str,
    platform: str = Query(..., description="alexa or google_assistant"),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """Test voice assistant interaction flow."""
    
    # Simulate voice interaction
    test_results = {
        "platform": platform,
        "script": interaction_script,
        "simulation": {
            "wake_phrase_detection": 0.95,
            "intent_recognition": 0.88,
            "response_clarity": 0.92,
            "engagement_likelihood": 0.76
        },
        "recommendations": [
            "Simplify wake phrase for better recognition",
            "Add fallback responses for misunderstood intents",
            "Include brand name in opening response"
        ],
        "sample_interaction": {
            "user": "Alexa, tell me about [brand]",
            "assistant": interaction_script,
            "user_followup": "Tell me more",
            "assistant_followup": "Would you like me to send details to your phone?"
        }
    }
    
    return test_results


# Error handlers
@router.exception_handler(404)
async def not_found_handler(request, exc):
    return {"error": "Resource not found", "detail": str(exc)}


@router.exception_handler(500)
async def server_error_handler(request, exc):
    logger.error(f"Server error: {str(exc)}")
    return {"error": "Internal server error", "detail": "An unexpected error occurred"}