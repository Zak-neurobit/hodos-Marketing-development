"""
LinkedIn Ads API Endpoints
Manage LinkedIn advertising campaigns for B2B marketing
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
from backend.services.linkedin_ads_service import LinkedInAdsService
from backend.schemas.campaign import CampaignCreate


router = APIRouter()


@router.post("/auth/url")
@monitor_endpoint("POST", "/api/v1/linkedin/auth/url")
async def get_linkedin_auth_url(
    workspace_id: str,
    redirect_uri: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Generate LinkedIn OAuth authorization URL"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    service = LinkedInAdsService(db)
    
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
@monitor_endpoint("POST", "/api/v1/linkedin/auth/callback")
async def handle_linkedin_callback(
    workspace_id: str,
    code: str,
    state: str,
    redirect_uri: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Handle LinkedIn OAuth callback"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Verify state
    # In production, check against stored state
    
    service = LinkedInAdsService(db)
    
    try:
        # Exchange code for tokens
        token_data = await service.exchange_code_for_token(code, redirect_uri)
        
        # Create integration
        integration = PlatformIntegration(
            workspace_id=workspace_id,
            platform="linkedin",
            access_token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            expires_at=datetime.utcnow() + timedelta(seconds=token_data.get("expires_in", 5183999))
        )
        
        # Get ad accounts
        ad_accounts = await service.get_ad_accounts(integration)
        
        if ad_accounts:
            # Use first account as default
            integration.platform_account_id = ad_accounts[0]["id"]
            integration.account_name = ad_accounts[0]["name"]
            integration.extra_data = {"ad_accounts": ad_accounts}
        
        db.add(integration)
        await db.commit()
        
        return {
            "status": "connected",
            "ad_accounts": ad_accounts
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/accounts")
async def get_linkedin_accounts(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get connected LinkedIn ad accounts"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get LinkedIn integrations
    integrations = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    
    accounts = []
    service = LinkedInAdsService(db)
    
    for integration in integrations.scalars().all():
        try:
            # Get updated account list
            ad_accounts = await service.get_ad_accounts(integration)
            
            for account in ad_accounts:
                accounts.append({
                    "id": account["id"],
                    "name": account["name"],
                    "type": account["type"],
                    "status": account["status"],
                    "currency": account["currency"],
                    "total_budget": account["total_budget"],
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
@monitor_endpoint("POST", "/api/v1/linkedin/campaigns")
async def create_linkedin_campaign(
    workspace_id: str,
    account_id: str,
    campaign: CampaignCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create LinkedIn advertising campaign"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn account not found")
    
    # Create campaign in database
    db_campaign = Campaign(
        workspace_id=workspace_id,
        name=campaign.name,
        platform="linkedin",
        objective=campaign.objective,
        budget=campaign.budget,
        budget_type=campaign.budget_type,
        status="draft",
        settings=campaign.settings or {}
    )
    
    db.add(db_campaign)
    await db.commit()
    
    # Create on LinkedIn
    service = LinkedInAdsService(db)
    
    try:
        result = await service.create_campaign(integration, account_id, db_campaign)
        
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


@router.post("/campaign-groups")
async def create_campaign_group(
    workspace_id: str,
    account_id: str,
    group_data: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create campaign group for organization"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    service = LinkedInAdsService(db)
    
    try:
        result = await service.create_campaign_group(
            integration,
            account_id,
            group_data
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/creatives")
async def create_creative(
    workspace_id: str,
    account_id: str,
    creative_data: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create ad creative"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    service = LinkedInAdsService(db)
    
    try:
        result = await service.create_creative(
            integration,
            account_id,
            creative_data
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/ads")
async def create_ad(
    campaign_id: str,
    creative_id: str,
    targeting: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create sponsored content ad"""
    
    # Get campaign to verify ownership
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
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    service = LinkedInAdsService(db)
    
    try:
        result = await service.create_ad(
            integration,
            campaign.platform_campaign_id,
            creative_id,
            targeting
        )
        
        return result
        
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
    """Get LinkedIn campaign performance metrics"""
    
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
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    # Default date range
    if not date_end:
        date_end = datetime.utcnow()
    if not date_start:
        date_start = date_end - timedelta(days=7)
    
    service = LinkedInAdsService(db)
    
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
    """Update LinkedIn campaign status"""
    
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
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    service = LinkedInAdsService(db)
    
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


@router.get("/targeting/facets/{facet_type}")
async def get_targeting_facets(
    facet_type: str,
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get available targeting facets (industries, job functions, etc.)"""
    
    valid_facets = [
        "industries", "jobFunctions", "seniorities", 
        "companySizes", "geographies", "degrees", 
        "fieldsOfStudy", "schools"
    ]
    
    if facet_type not in valid_facets:
        raise HTTPException(status_code=400, detail=f"Invalid facet type. Must be one of: {valid_facets}")
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    service = LinkedInAdsService(db)
    
    try:
        facets = await service.get_targeting_facets(integration, facet_type)
        
        return {
            "facet_type": facet_type,
            "facets": facets,
            "total": len(facets)
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/audience-insights")
async def get_audience_insights(
    workspace_id: str,
    targeting_criteria: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Get audience size and insights for targeting criteria"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    service = LinkedInAdsService(db)
    
    try:
        insights = await service.get_audience_insights(
            integration,
            targeting_criteria
        )
        
        return insights
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/conversions")
async def create_conversion(
    workspace_id: str,
    account_id: str,
    conversion_data: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_async_db)
):
    """Create conversion tracking"""
    
    # Verify workspace ownership
    workspace = await db.get(Workspace, workspace_id)
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Get integration
    integration = await db.execute(
        select(PlatformIntegration).where(
            PlatformIntegration.workspace_id == workspace_id,
            PlatformIntegration.platform == "linkedin",
            PlatformIntegration.is_active == True
        )
    )
    integration = integration.scalar_one_or_none()
    
    if not integration:
        raise HTTPException(status_code=404, detail="LinkedIn integration not found")
    
    service = LinkedInAdsService(db)
    
    try:
        result = await service.create_conversion(
            integration,
            account_id,
            conversion_data
        )
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Export router
__all__ = ['router']