"""
Platform Management API Endpoints
"""

from typing import List, Optional, Dict, Any
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
from loguru import logger

from core.database import get_db
from models import User, Workspace, PlatformAccount, Campaign, PlatformType
from services.campaign_manager import PlatformManager, CampaignManager
from services.platform_connectors import (
    Campaign as ConnectorCampaign,
    CampaignStatus,
    CampaignObjective
)
from .auth import get_current_user

router = APIRouter()

# Global platform manager instance
platform_manager = PlatformManager()
campaign_manager = CampaignManager(platform_manager)


class PlatformCredentials(BaseModel):
    """Platform API credentials"""
    platform: PlatformType
    credentials: Dict[str, str]
    workspace_id: UUID


class PlatformAccountResponse(BaseModel):
    """Platform account response"""
    id: str
    platform: PlatformType
    name: str
    account_id: str
    is_active: bool
    created_at: datetime


class ConnectPlatformRequest(BaseModel):
    """Request to connect a platform"""
    platform: PlatformType
    workspace_id: UUID
    credentials: Dict[str, str] = Field(..., description="Platform-specific credentials")
    account_name: Optional[str] = None


class CreateCampaignRequest(BaseModel):
    """Request to create a campaign"""
    platform: PlatformType
    account_id: str
    name: str
    objective: str
    budget_daily: Optional[float] = None
    budget_lifetime: Optional[float] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class MultiPlatformCampaignRequest(BaseModel):
    """Request to create campaign across multiple platforms"""
    name: str
    objective: str
    platforms: List[PlatformType]
    account_mapping: Dict[str, str]  # platform -> account_id
    budget_daily: Optional[float] = None
    budget_lifetime: Optional[float] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class CampaignMetricsRequest(BaseModel):
    """Request for campaign metrics"""
    platform: PlatformType
    campaign_id: str
    date_start: date
    date_end: date


class BudgetOptimizationRequest(BaseModel):
    """Request for budget optimization"""
    campaigns: List[Dict[str, Any]]
    total_budget: float
    optimization_metric: str = "roas"


@router.post("/connect")
async def connect_platform(
    request: ConnectPlatformRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> PlatformAccountResponse:
    """Connect a new platform account"""
    
    try:
        # Verify workspace access
        result = await db.execute(
            select(Workspace).where(
                Workspace.id == request.workspace_id,
                Workspace.owner_id == current_user.id
            )
        )
        workspace = result.scalar_one_or_none()
        
        if not workspace:
            raise HTTPException(status_code=403, detail="Access denied to workspace")
        
        # Initialize connector
        platform_manager.add_connector(request.platform, request.credentials)
        connector = platform_manager.get_connector(request.platform)
        
        # Get accounts from platform
        accounts = await connector.get_accounts()
        
        if not accounts:
            raise HTTPException(status_code=400, detail="No accounts found")
        
        # Use first account (in real app, user would select)
        platform_account = accounts[0]
        
        # Save to database
        db_account = PlatformAccount(
            workspace_id=request.workspace_id,
            platform=request.platform,
            account_name=request.account_name or platform_account.name,
            account_id=platform_account.id,
            credentials=request.credentials,  # In production, encrypt this
            is_active=True
        )
        
        db.add(db_account)
        await db.commit()
        await db.refresh(db_account)
        
        return PlatformAccountResponse(
            id=str(db_account.id),
            platform=db_account.platform,
            name=db_account.account_name,
            account_id=db_account.account_id,
            is_active=db_account.is_active,
            created_at=db_account.created_at
        )
        
    except Exception as e:
        logger.error(f"Error connecting platform: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts")
async def list_platform_accounts(
    workspace_id: UUID,
    platform: Optional[PlatformType] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[PlatformAccountResponse]:
    """List connected platform accounts"""
    
    # Verify workspace access
    result = await db.execute(
        select(Workspace).where(
            Workspace.id == workspace_id,
            Workspace.owner_id == current_user.id
        )
    )
    workspace = result.scalar_one_or_none()
    
    if not workspace:
        raise HTTPException(status_code=403, detail="Access denied to workspace")
    
    # Query platform accounts
    query = select(PlatformAccount).where(
        PlatformAccount.workspace_id == workspace_id,
        PlatformAccount.is_active == True
    )
    
    if platform:
        query = query.where(PlatformAccount.platform == platform)
    
    result = await db.execute(query)
    accounts = result.scalars().all()
    
    return [
        PlatformAccountResponse(
            id=str(account.id),
            platform=account.platform,
            name=account.account_name,
            account_id=account.account_id,
            is_active=account.is_active,
            created_at=account.created_at
        )
        for account in accounts
    ]


@router.post("/campaigns/create")
async def create_campaign(
    request: CreateCampaignRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create a campaign on a platform"""
    
    try:
        # Get platform account
        result = await db.execute(
            select(PlatformAccount).where(
                PlatformAccount.platform == request.platform,
                PlatformAccount.account_id == request.account_id,
                PlatformAccount.is_active == True
            )
        )
        platform_account = result.scalar_one_or_none()
        
        if not platform_account:
            raise HTTPException(status_code=404, detail="Platform account not found")
        
        # Initialize connector if not already done
        if not platform_manager.get_connector(request.platform):
            platform_manager.add_connector(request.platform, platform_account.credentials)
        
        # Create campaign
        campaign = ConnectorCampaign(
            name=request.name,
            objective=CampaignObjective(request.objective),
            budget_daily=Decimal(str(request.budget_daily)) if request.budget_daily else None,
            budget_lifetime=Decimal(str(request.budget_lifetime)) if request.budget_lifetime else None,
            start_time=request.start_time,
            end_time=request.end_time
        )
        
        result = await campaign_manager.create_campaign(
            request.platform,
            request.account_id,
            campaign
        )
        
        # Save to database
        db_campaign = Campaign(
            workspace_id=platform_account.workspace_id,
            platform=request.platform,
            platform_campaign_id=result.id,
            name=result.name,
            status="active",
            budget=request.budget_daily or request.budget_lifetime or 0,
            impressions=0,
            clicks=0,
            conversions=0,
            spend=0
        )
        
        db.add(db_campaign)
        await db.commit()
        
        return {
            "id": str(db_campaign.id),
            "platform_campaign_id": result.id,
            "name": result.name,
            "status": result.status.value,
            "platform": request.platform.value
        }
        
    except Exception as e:
        logger.error(f"Error creating campaign: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/multi-platform")
async def create_multi_platform_campaign(
    request: MultiPlatformCampaignRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Create campaign across multiple platforms"""
    
    try:
        # Verify all platform accounts
        for platform, account_id in request.account_mapping.items():
            result = await db.execute(
                select(PlatformAccount).where(
                    PlatformAccount.platform == platform,
                    PlatformAccount.account_id == account_id,
                    PlatformAccount.is_active == True
                )
            )
            platform_account = result.scalar_one_or_none()
            
            if not platform_account:
                raise HTTPException(
                    status_code=404,
                    detail=f"Platform account not found: {platform} - {account_id}"
                )
            
            # Initialize connector
            if not platform_manager.get_connector(PlatformType(platform)):
                platform_manager.add_connector(
                    PlatformType(platform),
                    platform_account.credentials
                )
        
        # Create campaigns
        campaign_data = {
            "name": request.name,
            "objective": request.objective,
            "budget_daily": request.budget_daily,
            "budget_lifetime": request.budget_lifetime,
            "start_time": request.start_time,
            "end_time": request.end_time
        }
        
        platform_mapping = {
            PlatformType(k): v for k, v in request.account_mapping.items()
        }
        
        results = await campaign_manager.create_multi_platform_campaign(
            campaign_data,
            request.platforms,
            platform_mapping
        )
        
        # Process results
        successful = {}
        failed = {}
        
        for platform, result in results.items():
            if isinstance(result, Exception):
                failed[platform.value] = str(result)
            else:
                successful[platform.value] = {
                    "id": result.id,
                    "name": result.name,
                    "status": result.status.value
                }
                
                # Save to database in background
                background_tasks.add_task(
                    save_campaign_to_db,
                    db,
                    platform,
                    result,
                    request.account_mapping[platform.value]
                )
        
        return {
            "successful": successful,
            "failed": failed,
            "total_requested": len(request.platforms),
            "total_created": len(successful)
        }
        
    except Exception as e:
        logger.error(f"Error creating multi-platform campaign: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/pause")
async def pause_campaigns(
    campaign_ids: List[str],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Pause multiple campaigns"""
    
    try:
        # Get campaign details from database
        result = await db.execute(
            select(Campaign).where(Campaign.id.in_(campaign_ids))
        )
        campaigns = result.scalars().all()
        
        if not campaigns:
            raise HTTPException(status_code=404, detail="No campaigns found")
        
        # Prepare campaign data for pause operation
        campaign_data = []
        for campaign in campaigns:
            # Get platform account for credentials
            result = await db.execute(
                select(PlatformAccount).where(
                    PlatformAccount.workspace_id == campaign.workspace_id,
                    PlatformAccount.platform == campaign.platform
                )
            )
            platform_account = result.scalar_one_or_none()
            
            if platform_account:
                # Initialize connector if needed
                if not platform_manager.get_connector(campaign.platform):
                    platform_manager.add_connector(
                        campaign.platform,
                        platform_account.credentials
                    )
                
                campaign_data.append({
                    "platform": campaign.platform.value,
                    "campaign_id": campaign.platform_campaign_id
                })
        
        # Pause campaigns
        results = await campaign_manager.pause_campaigns(campaign_data)
        
        # Update database
        for campaign in campaigns:
            key = f"{campaign.platform.value}:{campaign.platform_campaign_id}"
            if results.get(key, False):
                campaign.status = "paused"
        
        await db.commit()
        
        return {
            "total_requested": len(campaign_ids),
            "total_paused": sum(1 for v in results.values() if v),
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Error pausing campaigns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/metrics")
async def get_campaign_metrics(
    request: CampaignMetricsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get campaign metrics"""
    
    try:
        # Get platform account for credentials
        result = await db.execute(
            select(PlatformAccount).where(
                PlatformAccount.platform == request.platform,
                PlatformAccount.is_active == True
            ).limit(1)
        )
        platform_account = result.scalar_one_or_none()
        
        if not platform_account:
            raise HTTPException(status_code=404, detail="Platform account not found")
        
        # Initialize connector if needed
        if not platform_manager.get_connector(request.platform):
            platform_manager.add_connector(
                request.platform,
                platform_account.credentials
            )
        
        # Get metrics
        metrics = await campaign_manager.get_campaign_metrics(
            request.platform,
            request.campaign_id,
            request.date_start,
            request.date_end
        )
        
        return {
            "campaign_id": metrics.campaign_id,
            "impressions": metrics.impressions,
            "clicks": metrics.clicks,
            "conversions": metrics.conversions,
            "spend": float(metrics.spend),
            "cpc": float(metrics.cpc) if metrics.cpc else None,
            "cpm": float(metrics.cpm) if metrics.cpm else None,
            "ctr": metrics.ctr,
            "conversion_rate": metrics.conversion_rate,
            "roas": metrics.roas,
            "date_range": {
                "start": metrics.date_start.isoformat(),
                "end": metrics.date_end.isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching campaign metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/campaigns/optimize-budget")
async def optimize_campaign_budgets(
    request: BudgetOptimizationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Optimize budget allocation across campaigns"""
    
    try:
        # Initialize connectors for all platforms
        platforms_initialized = set()
        
        for campaign in request.campaigns:
            platform = PlatformType(campaign["platform"])
            
            if platform not in platforms_initialized:
                # Get platform credentials
                result = await db.execute(
                    select(PlatformAccount).where(
                        PlatformAccount.platform == platform,
                        PlatformAccount.is_active == True
                    ).limit(1)
                )
                platform_account = result.scalar_one_or_none()
                
                if platform_account:
                    platform_manager.add_connector(platform, platform_account.credentials)
                    platforms_initialized.add(platform)
        
        # Optimize budgets
        budget_allocation = await campaign_manager.optimize_campaign_budgets(
            request.campaigns,
            request.total_budget,
            request.optimization_metric
        )
        
        return {
            "total_budget": request.total_budget,
            "optimization_metric": request.optimization_metric,
            "allocations": {
                k: round(v, 2) for k, v in budget_allocation.items()
            }
        }
        
    except Exception as e:
        logger.error(f"Error optimizing budgets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Helper function
async def save_campaign_to_db(
    db: AsyncSession,
    platform: PlatformType,
    campaign: ConnectorCampaign,
    account_id: str
):
    """Save campaign to database (for background task)"""
    try:
        # Get platform account
        result = await db.execute(
            select(PlatformAccount).where(
                PlatformAccount.platform == platform,
                PlatformAccount.account_id == account_id
            )
        )
        platform_account = result.scalar_one_or_none()
        
        if platform_account:
            db_campaign = Campaign(
                workspace_id=platform_account.workspace_id,
                platform=platform,
                platform_campaign_id=campaign.id,
                name=campaign.name,
                status=campaign.status.value,
                budget=float(campaign.budget_daily or campaign.budget_lifetime or 0),
                impressions=0,
                clicks=0,
                conversions=0,
                spend=0
            )
            
            db.add(db_campaign)
            await db.commit()
            
    except Exception as e:
        logger.error(f"Error saving campaign to database: {e}")