"""
TikTok Ads API Endpoints
Manage TikTok advertising campaigns, creatives, and analytics
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.core.database import get_async_db
from backend.core.auth import get_current_user
from backend.core.monitoring import monitor_endpoint
from backend.models.user import User
from backend.models.workspace import Workspace
from backend.models.campaign import Campaign
from backend.models.platform_integration import PlatformIntegration
from backend.services.tiktok_ads_service import TikTokAdsService
from backend.schemas.campaign import CampaignCreate


router = APIRouter()


@router.post("/auth/url")
@monitor_endpoint("POST", "/api/v1/tiktok/auth/url")
async def get_tiktok_auth_url(
    workspace_id: str,
    redirect_uri: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Generate TikTok OAuth authorization URL"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    service = TikTokAdsService(db)
    
    # Generate state for security
    import secrets
    state = secrets.token_urlsafe(32)
    
    # Store state in cache for verification
    # In production, use Redis or similar
    
    auth_url = await service.get_auth_url(redirect_uri, state)
    
    return {
        "auth_url": auth_url,
        "state": state
    }


@router.post("/auth/callback")
@monitor_endpoint("POST", "/api/v1/tiktok/auth/callback")
async def handle_tiktok_callback(
    workspace_id: str,
    code: str,
    state: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Handle TikTok OAuth callback"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Verify state
    # In production, check against stored state
    
    service = TikTokAdsService(db)
    
    try:
        # Exchange code for tokens
        token_data = await service.exchange_code_for_token(code)
        
        # Get advertiser info
        integration = PlatformIntegration(
            workspace_id=workspace_id,
            platform="tiktok",
            access_token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            platform_account_id=token_data["advertiser_id"],
            expires_at=datetime.utcnow() + timedelta(seconds=token_data.get("expires_in", 86400))
        )
        
        advertiser_info = await service.get_advertiser_info(integration)
        
        # Save integration
        integration.account_name = advertiser_info.get("advertiser_name")
        integration.extra_data = advertiser_info
        
        db.add(integration)
        await db.commit()
        
        return {
            "status": "connected",
            "advertiser": {
                "id": integration.platform_account_id,
                "name": integration.account_name,
                "balance": advertiser_info.get("balance", 0) / 100  # Convert from cents
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/accounts")
async def get_tiktok_accounts(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get connected TikTok ad accounts"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get TikTok integrations
    integrations = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.is_active == True
        )
    )
    
    accounts = []
    service = TikTokAdsService(db)
    
    for integration in integrations.scalars().all():
        try:
            # Get updated account info
            info = await service.get_advertiser_info(integration)
            
            accounts.append({
                "id": integration.platform_account_id,
                "name": integration.account_name,
                "balance": info.get("balance", 0) / 100,
                "currency": info.get("currency"),
                "status": info.get("status"),
                "connected_at": integration.created_at.isoformat()
            })
        except Exception as e:
            # Log error but continue
            accounts.append({
                "id": integration.platform_account_id,
                "name": integration.account_name,
                "error": str(e),
                "connected_at": integration.created_at.isoformat()
            })
    
    return {"accounts": accounts}


@router.post("/campaigns")
@monitor_endpoint("POST", "/api/v1/tiktok/campaigns")
async def create_tiktok_campaign(
    workspace_id: str,
    account_id: str,
    campaign: CampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create TikTok advertising campaign"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.platform_account_id == account_id,
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok account not found")
    
    # Create campaign in database
    db_campaign = Campaign(
        workspace_id=workspace_id,
        name=campaign.name,
        platform="tiktok",
        objective=campaign.objective,
        budget=campaign.budget,
        budget_type=campaign.budget_type,
        status="draft",
        settings=campaign.settings or {}
    )
    
    db.add(db_campaign)
    await db.commit()
    
    # Create on TikTok
    service = TikTokAdsService(db)
    
    try:
        result = await service.create_campaign(integration, db_campaign)
        
        return {
            "id": str(db_campaign.id),
            "platform_id": result.get("campaign_id"),
            "name": db_campaign.name,
            "status": db_campaign.status,
            "created": True
        }
        
    except Exception as e:
        # Delete campaign on error
        await db.delete(db_campaign)
        await db.commit()
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/campaigns/{campaign_id}/ad-groups")
async def create_ad_group(
    campaign_id: str,
    ad_group_data: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create ad group for TikTok campaign"""
    
    # Get campaign
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == campaign.workspace_id,
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok integration not found")
    
    service = TikTokAdsService(db)
    
    try:
        result = await service.create_ad_group(
            integration,
            campaign.platform_campaign_id,
            ad_group_data
        )
        
        return {
            "ad_group_id": result.get("adgroup_id"),
            "status": "created"
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/ad-groups/{ad_group_id}/ads")
async def create_ad(
    ad_group_id: str,
    ad_data: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create ad creative for TikTok"""
    
    # For simplicity, assuming we can verify ownership through campaign
    # In production, store ad group references
    
    # Get integration (simplified)
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.is_active == True
        ).limit(1)
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok integration not found")
    
    service = TikTokAdsService(db)
    
    try:
        result = await service.create_ad(
            integration,
            ad_group_id,
            ad_data
        )
        
        return {
            "ad_id": result.get("ad_id"),
            "status": "created"
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/campaigns/{campaign_id}/metrics")
async def get_campaign_metrics(
    campaign_id: str,
    date_start: Optional[datetime] = Query(None),
    date_end: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get TikTok campaign performance metrics"""
    
    # Get campaign
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == campaign.workspace_id,
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok integration not found")
    
    # Default date range
    if not date_end:
        date_end = datetime.utcnow()
    if not date_start:
        date_start = date_end - timedelta(days=7)
    
    service = TikTokAdsService(db)
    
    try:
        metrics = await service.get_campaign_metrics(
            integration,
            campaign.platform_campaign_id,
            date_start,
            date_end
        )
        
        return {
            "campaign_id": campaign_id,
            "platform_id": campaign.platform_campaign_id,
            "date_range": {
                "start": date_start.isoformat(),
                "end": date_end.isoformat()
            },
            "metrics": metrics
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/campaigns/{campaign_id}/status")
async def update_campaign_status(
    campaign_id: str,
    status: str = Body(..., embed=True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Update TikTok campaign status"""
    
    if status not in ["active", "paused"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    # Get campaign
    campaign = await db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, campaign.workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == campaign.workspace_id,
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok integration not found")
    
    service = TikTokAdsService(db)
    
    try:
        result = await service.update_campaign_status(
            integration,
            campaign.platform_campaign_id,
            status
        )
        
        return {
            "campaign_id": campaign_id,
            "status": status,
            "updated": True
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/targeting/interests")
async def get_interest_categories(
    account_id: str,
    language: str = Query("en"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get available interest categories for targeting"""
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.platform_account_id == account_id,
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok account not found")
    
    service = TikTokAdsService(db)
    
    try:
        interests = await service.get_interest_categories(integration, language)
        
        return {
            "interests": interests,
            "total": len(interests)
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/targeting/behaviors")
async def get_behaviors(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get available behaviors for targeting"""
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.platform_account_id == account_id,
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok account not found")
    
    service = TikTokAdsService(db)
    
    try:
        behaviors = await service.get_behaviors(integration)
        
        return {
            "behaviors": behaviors,
            "total": len(behaviors)
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/insights/audience")
async def get_audience_insights(
    account_id: str,
    countries: List[str] = Query(...),
    objective: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get audience insights and recommendations"""
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.platform_account_id == account_id,
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok account not found")
    
    service = TikTokAdsService(db)
    
    try:
        insights = await service.get_audience_insights(
            integration,
            countries,
            objective
        )
        
        return insights
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/pixel")
async def create_pixel(
    account_id: str,
    pixel_name: str = Body(..., embed=True),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create TikTok pixel for conversion tracking"""
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.platform == "tiktok",
            PlatformIntegration.platform_account_id == account_id,
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="TikTok account not found")
    
    service = TikTokAdsService(db)
    
    try:
        result = await service.create_pixel(integration, pixel_name)
        
        return {
            "pixel_id": result.get("pixel_id"),
            "pixel_code": result.get("pixel_code"),
            "status": "created"
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/webhook")
async def handle_webhook(
    event_type: str = Body(...),
    data: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_async_db)
):
    """Handle TikTok webhook events"""
    
    service = TikTokAdsService(db)
    
    try:
        result = await service.handle_webhook(event_type, data)
        return result
        
    except Exception as e:
        # Log error but return success to prevent retries
        logger.error(f"TikTok webhook error: {e}")
        return {"status": "error", "message": str(e)}


# Export router
__all__ = ['router']