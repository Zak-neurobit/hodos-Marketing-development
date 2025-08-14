from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.permissions import (
    CampaignCreatePermission,
    CampaignEditPermission,
    CampaignViewPermission,
    Permission,
    check_resource_permission,
)
from models import Campaign, CampaignStatus, Platform, User, WorkspaceMember

from .auth import get_current_user

router = APIRouter()


class CampaignCreate(BaseModel):
    workspace_id: UUID
    name: str
    platform: Platform
    daily_budget: float | None = None
    lifetime_budget: float | None = None
    targeting: dict = {}
    config: dict = {}


class CampaignUpdate(BaseModel):
    name: str | None = None
    status: CampaignStatus | None = None
    daily_budget: float | None = None
    lifetime_budget: float | None = None
    targeting: dict | None = None


class CampaignResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    platform: Platform
    status: CampaignStatus
    daily_budget: float | None
    lifetime_budget: float | None
    impressions: int
    clicks: int
    conversions: int
    spend: float
    created_at: datetime
    updated_at: datetime


async def check_workspace_access(
    workspace_id: UUID,
    user: User,
    db: AsyncSession,
) -> bool:
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        ),
    )
    return result.scalar_one_or_none() is not None


@router.post("/", response_model=CampaignResponse)
async def create_campaign(
    campaign_data: CampaignCreate,
    current_user: User = Depends(get_current_user),
    _: User = CampaignCreatePermission,
    db: AsyncSession = Depends(get_db),
):
    # Check workspace access
    if not await check_resource_permission(
        current_user, "workspace", str(campaign_data.workspace_id),
        Permission.WORKSPACE_VIEW, db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    # Create campaign
    campaign = Campaign(
        workspace_id=campaign_data.workspace_id,
        name=campaign_data.name,
        platform=campaign_data.platform,
        daily_budget=campaign_data.daily_budget,
        lifetime_budget=campaign_data.lifetime_budget,
        targeting=campaign_data.targeting,
        config=campaign_data.config,
    )
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse(
        id=str(campaign.id),
        workspace_id=str(campaign.workspace_id),
        name=campaign.name,
        platform=campaign.platform,
        status=campaign.status,
        daily_budget=campaign.daily_budget,
        lifetime_budget=campaign.lifetime_budget,
        impressions=campaign.impressions,
        clicks=campaign.clicks,
        conversions=campaign.conversions,
        spend=campaign.spend,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
    )


@router.get("/", response_model=list[CampaignResponse])
async def list_campaigns(
    workspace_id: UUID,
    platform: Platform | None = None,
    status: CampaignStatus | None = None,
    limit: int = 10,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    _: User = CampaignViewPermission,
    db: AsyncSession = Depends(get_db),
):
    # Check workspace access
    if not await check_resource_permission(
        current_user, "workspace", str(workspace_id),
        Permission.WORKSPACE_VIEW, db,
    ):
        raise HTTPException(status_code=403, detail="Access denied to workspace")

    # Build query
    query = select(Campaign).where(Campaign.workspace_id == workspace_id)

    if platform:
        query = query.where(Campaign.platform == platform)
    if status:
        query = query.where(Campaign.status == status)

    query = query.limit(limit).offset(offset).order_by(Campaign.created_at.desc())

    result = await db.execute(query)
    campaigns = result.scalars().all()

    return [
        CampaignResponse(
            id=str(campaign.id),
            workspace_id=str(campaign.workspace_id),
            name=campaign.name,
            platform=campaign.platform,
            status=campaign.status,
            daily_budget=campaign.daily_budget,
            lifetime_budget=campaign.lifetime_budget,
            impressions=campaign.impressions,
            clicks=campaign.clicks,
            conversions=campaign.conversions,
            spend=campaign.spend,
            created_at=campaign.created_at,
            updated_at=campaign.updated_at,
        )
        for campaign in campaigns
    ]


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: UUID,
    current_user: User = Depends(get_current_user),
    _: User = CampaignViewPermission,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id),
    )
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Check resource-specific permission
    if not await check_resource_permission(
        current_user, "campaign", str(campaign_id),
        Permission.CAMPAIGN_VIEW, db,
    ):
        raise HTTPException(status_code=403, detail="Access denied")

    return CampaignResponse(
        id=str(campaign.id),
        workspace_id=str(campaign.workspace_id),
        name=campaign.name,
        platform=campaign.platform,
        status=campaign.status,
        daily_budget=campaign.daily_budget,
        lifetime_budget=campaign.lifetime_budget,
        impressions=campaign.impressions,
        clicks=campaign.clicks,
        conversions=campaign.conversions,
        spend=campaign.spend,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
    )


@router.patch("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: UUID,
    campaign_update: CampaignUpdate,
    current_user: User = Depends(get_current_user),
    _: User = CampaignEditPermission,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Campaign).where(Campaign.id == campaign_id),
    )
    campaign = result.scalar_one_or_none()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Check resource-specific permission
    if not await check_resource_permission(
        current_user, "campaign", str(campaign_id),
        Permission.CAMPAIGN_EDIT, db,
    ):
        raise HTTPException(status_code=403, detail="Access denied")

    # Update fields
    for field, value in campaign_update.dict(exclude_unset=True).items():
        setattr(campaign, field, value)

    campaign.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(campaign)

    return CampaignResponse(
        id=str(campaign.id),
        workspace_id=str(campaign.workspace_id),
        name=campaign.name,
        platform=campaign.platform,
        status=campaign.status,
        daily_budget=campaign.daily_budget,
        lifetime_budget=campaign.lifetime_budget,
        impressions=campaign.impressions,
        clicks=campaign.clicks,
        conversions=campaign.conversions,
        spend=campaign.spend,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
    )
