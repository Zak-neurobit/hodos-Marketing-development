from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel

from core.database import get_db
from core.cache import cache_endpoint, cache_query, CacheInvalidator
from models import User, Campaign, Platform, WorkspaceMember
from .auth import get_current_user

router = APIRouter()


class PerformanceMetrics(BaseModel):
    impressions: int
    clicks: int
    conversions: int
    spend: float
    ctr: float  # Click-through rate
    cpc: float  # Cost per click
    cpa: float  # Cost per acquisition
    roas: float  # Return on ad spend


class CampaignPerformance(BaseModel):
    campaign_id: str
    campaign_name: str
    platform: Platform
    metrics: PerformanceMetrics
    period: str


class DashboardStats(BaseModel):
    total_campaigns: int
    active_campaigns: int
    total_spend: float
    total_conversions: int
    average_roas: float
    top_performing_campaigns: List[CampaignPerformance]


async def check_workspace_access(
    workspace_id: UUID,
    user: User,
    db: AsyncSession
) -> bool:
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id
        )
    )
    return result.scalar_one_or_none() is not None


def calculate_metrics(campaign: Campaign) -> PerformanceMetrics:
    ctr = (campaign.clicks / campaign.impressions * 100) if campaign.impressions > 0 else 0
    cpc = campaign.spend / campaign.clicks if campaign.clicks > 0 else 0
    cpa = campaign.spend / campaign.conversions if campaign.conversions > 0 else 0
    # For demo, assume revenue is 3x spend for conversions
    revenue = campaign.conversions * 150  # Assume $150 per conversion
    roas = revenue / campaign.spend if campaign.spend > 0 else 0
    
    return PerformanceMetrics(
        impressions=campaign.impressions,
        clicks=campaign.clicks,
        conversions=campaign.conversions,
        spend=campaign.spend,
        ctr=round(ctr, 2),
        cpc=round(cpc, 2),
        cpa=round(cpa, 2),
        roas=round(roas, 2)
    )


@router.get("/dashboard/{workspace_id}", response_model=DashboardStats)
@cache_endpoint(ttl=300, vary_by=["user", "query"])  # Cache for 5 minutes
async def get_dashboard_stats(
    workspace_id: UUID,
    period: Optional[str] = "7d",  # 7d, 30d, 90d
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check workspace access
    if not await check_workspace_access(workspace_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied to workspace")
    
    # Calculate date range
    days = {"7d": 7, "30d": 30, "90d": 90}.get(period, 7)
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get all campaigns
    result = await db.execute(
        select(Campaign).where(
            Campaign.workspace_id == workspace_id,
            Campaign.created_at >= start_date
        )
    )
    campaigns = result.scalars().all()
    
    # Calculate stats
    total_campaigns = len(campaigns)
    active_campaigns = len([c for c in campaigns if c.status == "active"])
    total_spend = sum(c.spend for c in campaigns)
    total_conversions = sum(c.conversions for c in campaigns)
    
    # Calculate average ROAS
    total_revenue = sum(c.conversions * 150 for c in campaigns)  # Assume $150 per conversion
    average_roas = total_revenue / total_spend if total_spend > 0 else 0
    
    # Get top performing campaigns
    sorted_campaigns = sorted(
        campaigns,
        key=lambda c: c.conversions * 150 / c.spend if c.spend > 0 else 0,
        reverse=True
    )[:5]
    
    top_performing = [
        CampaignPerformance(
            campaign_id=str(campaign.id),
            campaign_name=campaign.name,
            platform=campaign.platform,
            metrics=calculate_metrics(campaign),
            period=period
        )
        for campaign in sorted_campaigns
    ]
    
    return DashboardStats(
        total_campaigns=total_campaigns,
        active_campaigns=active_campaigns,
        total_spend=round(total_spend, 2),
        total_conversions=total_conversions,
        average_roas=round(average_roas, 2),
        top_performing_campaigns=top_performing
    )


@router.get("/campaigns/{campaign_id}/performance", response_model=CampaignPerformance)
@cache_endpoint(ttl=180, vary_by=["user", "query"])  # Cache for 3 minutes
async def get_campaign_performance(
    campaign_id: UUID,
    period: Optional[str] = "7d",
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id)
    )
    campaign = result.scalar_one_or_none()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    # Check workspace access
    if not await check_workspace_access(campaign.workspace_id, current_user, db):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return CampaignPerformance(
        campaign_id=str(campaign.id),
        campaign_name=campaign.name,
        platform=campaign.platform,
        metrics=calculate_metrics(campaign),
        period=period
    )