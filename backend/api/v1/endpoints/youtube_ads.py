"""
YouTube Ads API Endpoints
Complete video advertising management through Google Ads API
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from ....core.database import get_db
from ....core.security import get_current_user
from ....core.monitoring import track_request
from ....models.user import User
from ....models.campaign import Campaign
from ....services.youtube_ads_service import YouTubeAdsService
from ....schemas.youtube_ads import (
    YouTubeVideoCampaignCreate,
    YouTubeVideoAdCreate,
    YouTubeTargetingCreate,
    YouTubeOptimizationRequest,
    YouTubeRemarketingCreate,
    YouTubeCampaignResponse,
    YouTubePerformanceResponse
)

router = APIRouter()


@router.post("/campaigns", response_model=YouTubeCampaignResponse)
@track_request
async def create_youtube_campaign(
    campaign_data: YouTubeVideoCampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new YouTube video campaign"""
    youtube_service = YouTubeAdsService(db)
    
    try:
        # Add workspace ID to campaign data
        campaign_dict = campaign_data.dict()
        campaign_dict['workspace_id'] = current_user.active_workspace_id
        
        result = await youtube_service.create_video_campaign(
            customer_id=campaign_data.customer_id,
            campaign_data=campaign_dict
        )
        
        return YouTubeCampaignResponse(
            campaign_id=result['campaign'].id,
            google_campaign_id=result['google_campaign_id'],
            status=result['status'],
            message=f"YouTube campaign '{campaign_data.name}' created successfully"
        )
        
    except Exception as e:
        logger.error(f"Failed to create YouTube campaign: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/{campaign_id}/ads", response_model=Dict[str, Any])
@track_request
async def create_youtube_video_ad(
    campaign_id: str,
    ad_data: YouTubeVideoAdCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a video ad in YouTube campaign"""
    youtube_service = YouTubeAdsService(db)
    
    # Verify campaign ownership
    campaign = await db.get(Campaign, campaign_id)
    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    try:
        result = await youtube_service.create_video_ad(
            customer_id=ad_data.customer_id,
            campaign_id=campaign.platform_campaign_id,
            ad_data=ad_data.dict()
        )
        
        return {
            "ad_group_id": result['ad_group_id'],
            "ad_id": result['ad_id'],
            "creative_id": result['creative'].id,
            "status": result['status'],
            "message": f"Video ad '{ad_data.name}' created successfully"
        }
        
    except Exception as e:
        logger.error(f"Failed to create video ad: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/{campaign_id}/targeting")
@track_request
async def set_youtube_targeting(
    campaign_id: str,
    targeting: YouTubeTargetingCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Set advanced targeting for YouTube campaign"""
    youtube_service = YouTubeAdsService(db)
    
    # Verify campaign ownership
    campaign = await db.get(Campaign, campaign_id)
    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    try:
        result = await youtube_service.set_video_targeting(
            customer_id=targeting.customer_id,
            campaign_id=campaign.platform_campaign_id,
            targeting_data=targeting.dict(exclude={'customer_id'})
        )
        
        return JSONResponse(content={
            "status": result['status'],
            "criteria_added": result.get('criteria_added', 0),
            "targeting_summary": result.get('targeting_summary', {}),
            "message": "Targeting updated successfully"
        })
        
    except Exception as e:
        logger.error(f"Failed to set YouTube targeting: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/videos/upload")
@track_request
async def upload_video_for_ads(
    customer_id: str = Body(...),
    video_url: str = Body(...),
    video_metadata: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload video to YouTube for advertising"""
    youtube_service = YouTubeAdsService(db)
    
    try:
        video_id = await youtube_service.upload_video(
            customer_id=customer_id,
            video_url=video_url,
            video_metadata=video_metadata
        )
        
        return JSONResponse(content={
            "video_id": video_id,
            "status": "uploaded",
            "message": "Video uploaded successfully for advertising"
        })
        
    except Exception as e:
        logger.error(f"Failed to upload video: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/campaigns/{campaign_id}/performance", response_model=YouTubePerformanceResponse)
async def get_youtube_campaign_performance(
    campaign_id: str,
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get YouTube campaign performance metrics"""
    youtube_service = YouTubeAdsService(db)
    
    # Verify campaign ownership
    campaign = await db.get(Campaign, campaign_id)
    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    try:
        performance = await youtube_service.get_video_campaign_performance(
            customer_id=campaign.settings.get('customer_id'),
            campaign_id=campaign.platform_campaign_id,
            date_range={
                "start_date": start_date,
                "end_date": end_date
            }
        )
        
        return YouTubePerformanceResponse(**performance)
        
    except Exception as e:
        logger.error(f"Failed to get YouTube performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/{campaign_id}/optimize")
@track_request
async def optimize_youtube_campaign(
    campaign_id: str,
    optimization_request: YouTubeOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """AI-powered YouTube campaign optimization"""
    youtube_service = YouTubeAdsService(db)
    
    # Verify campaign ownership
    campaign = await db.get(Campaign, campaign_id)
    if not campaign or campaign.workspace_id != current_user.active_workspace_id:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    try:
        result = await youtube_service.optimize_video_campaign(
            customer_id=campaign.settings.get('customer_id'),
            campaign_id=campaign.platform_campaign_id,
            optimization_goals=optimization_request.dict()
        )
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"Failed to optimize YouTube campaign: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/remarketing/create")
@track_request
async def create_youtube_remarketing_list(
    remarketing_data: YouTubeRemarketingCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create YouTube remarketing audience"""
    youtube_service = YouTubeAdsService(db)
    
    try:
        user_list_id = await youtube_service.create_video_remarketing_list(
            customer_id=remarketing_data.customer_id,
            remarketing_data=remarketing_data.dict(exclude={'customer_id'})
        )
        
        return JSONResponse(content={
            "user_list_id": user_list_id,
            "status": "created",
            "message": f"Remarketing list '{remarketing_data.name}' created successfully"
        })
        
    except Exception as e:
        logger.error(f"Failed to create remarketing list: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/targeting/options")
async def get_youtube_targeting_options(
    current_user: User = Depends(get_current_user)
):
    """Get available YouTube targeting options"""
    youtube_service = YouTubeAdsService(None)
    
    return JSONResponse(content={
        "video_campaign_types": youtube_service.VIDEO_CAMPAIGN_TYPES,
        "targeting_options": youtube_service.TARGETING_OPTIONS,
        "bidding_strategies": [
            {
                "id": "manual_cpv",
                "name": "Manual CPV",
                "description": "Set maximum cost-per-view manually"
            },
            {
                "id": "target_cpa",
                "name": "Target CPA",
                "description": "Optimize for conversions at target cost"
            },
            {
                "id": "target_cpm",
                "name": "Target CPM",
                "description": "Optimize for impressions at target cost"
            },
            {
                "id": "maximize_conversions",
                "name": "Maximize Conversions",
                "description": "Get the most conversions within budget"
            }
        ],
        "video_ad_formats": [
            {
                "id": "skippable_instream",
                "name": "Skippable In-Stream",
                "description": "Plays before, during, or after videos. Viewers can skip after 5 seconds.",
                "max_length": "No limit (recommend 3 minutes)",
                "billing": "CPV (when viewed 30s or clicked)"
            },
            {
                "id": "non_skippable_instream",
                "name": "Non-Skippable In-Stream",
                "description": "Must watch entire ad before video",
                "max_length": "15-20 seconds",
                "billing": "CPM (per 1000 impressions)"
            },
            {
                "id": "bumper",
                "name": "Bumper Ads",
                "description": "Short, non-skippable ads",
                "max_length": "6 seconds",
                "billing": "CPM (per 1000 impressions)"
            },
            {
                "id": "video_discovery",
                "name": "Video Discovery",
                "description": "Appear in search results and watch pages",
                "max_length": "No limit",
                "billing": "CPV (when clicked)"
            }
        ]
    })


@router.post("/ai/generate-video-script")
@track_request
async def generate_video_ad_script(
    business_info: Dict[str, Any] = Body(...),
    campaign_goal: str = Body(...),
    video_type: str = Body(...),
    target_audience: Dict[str, Any] = Body(...),
    duration: int = Body(..., description="Video duration in seconds"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate AI-powered video ad script"""
    from ....services.ai_content_service import AIContentService
    
    ai_service = AIContentService()
    
    try:
        script = await ai_service.generate_video_script(
            business_info=business_info,
            campaign_goal=campaign_goal,
            video_type=video_type,
            target_audience=target_audience,
            duration=duration
        )
        
        return JSONResponse(content={
            "status": "success",
            "script": script,
            "message": "Video script generated successfully"
        })
        
    except Exception as e:
        logger.error(f"Failed to generate video script: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/best-practices/{video_type}")
async def get_youtube_best_practices(
    video_type: str,
    current_user: User = Depends(get_current_user)
):
    """Get best practices for specific video ad type"""
    
    best_practices = {
        "skippable_instream": {
            "hook": "Capture attention in first 5 seconds before skip button",
            "length": "15-30 seconds optimal, 3 minutes max",
            "cta": "Include clear CTA throughout, not just at end",
            "tips": [
                "Front-load your key message",
                "Use pattern interrupts to maintain attention",
                "Show product/brand early",
                "Include captions for sound-off viewing"
            ]
        },
        "non_skippable_instream": {
            "hook": "Every second counts in 15-20 second format",
            "length": "15 seconds standard, 20 seconds max",
            "cta": "One clear message and CTA",
            "tips": [
                "Single focused message only",
                "Strong visual storytelling",
                "Brand from the start",
                "End with clear next step"
            ]
        },
        "bumper": {
            "hook": "6 seconds to make an impression",
            "length": "Exactly 6 seconds",
            "cta": "Reinforce brand or single message",
            "tips": [
                "Think of it as a billboard",
                "One simple message only",
                "Strong audio/visual combo",
                "Great for brand awareness"
            ]
        },
        "video_discovery": {
            "hook": "Thumbnail and title are crucial",
            "length": "2-4 minutes optimal for engagement",
            "cta": "Educational or entertaining content",
            "tips": [
                "Create compelling thumbnail",
                "Optimize title for search",
                "Deliver value upfront",
                "Include end screen elements"
            ]
        }
    }
    
    if video_type not in best_practices:
        raise HTTPException(status_code=404, detail="Video type not found")
    
    return JSONResponse(content={
        "video_type": video_type,
        "best_practices": best_practices[video_type],
        "technical_specs": {
            "aspect_ratios": ["16:9", "9:16 (vertical)", "1:1 (square)"],
            "resolution": "1080p or higher recommended",
            "file_formats": ["MP4", "MOV", "AVI"],
            "max_file_size": "128GB",
            "frame_rate": "24-60 fps"
        }
    })