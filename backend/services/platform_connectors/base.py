"""Base classes and interfaces for platform connectors.
"""

from abc import ABC, abstractmethod
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class CampaignStatus(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    DELETED = "deleted"
    ARCHIVED = "archived"
    DRAFT = "draft"


class CampaignObjective(Enum):
    CONVERSIONS = "conversions"
    TRAFFIC = "traffic"
    AWARENESS = "awareness"
    ENGAGEMENT = "engagement"
    APP_INSTALLS = "app_installs"
    LEAD_GENERATION = "lead_generation"
    VIDEO_VIEWS = "video_views"
    CATALOG_SALES = "catalog_sales"


class BidStrategy(Enum):
    LOWEST_COST = "lowest_cost"
    COST_CAP = "cost_cap"
    BID_CAP = "bid_cap"
    TARGET_COST = "target_cost"
    MAXIMIZE_CONVERSIONS = "maximize_conversions"
    MAXIMIZE_CLICKS = "maximize_clicks"
    TARGET_CPA = "target_cpa"
    TARGET_ROAS = "target_roas"


class AdAccount(BaseModel):
    """Platform ad account representation."""

    id: str
    name: str
    currency: str
    timezone: str
    status: str
    spend_cap: Decimal | None = None
    balance: Decimal | None = None


class Campaign(BaseModel):
    """Platform campaign representation."""

    id: str | None = None
    name: str
    objective: CampaignObjective
    status: CampaignStatus = CampaignStatus.DRAFT
    budget_daily: Decimal | None = None
    budget_lifetime: Decimal | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    bid_strategy: BidStrategy = BidStrategy.LOWEST_COST
    platform_data: dict[str, Any] = Field(default_factory=dict)


class TargetingSpec(BaseModel):
    """Targeting specification for ads."""

    age_min: int | None = 18
    age_max: int | None = 65
    genders: list[str] | None = None
    locations: list[dict[str, Any]] = Field(default_factory=list)
    interests: list[dict[str, Any]] = Field(default_factory=list)
    behaviors: list[dict[str, Any]] = Field(default_factory=list)
    custom_audiences: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    device_platforms: list[str] = Field(default_factory=list)
    platform_targeting: dict[str, Any] = Field(default_factory=dict)


class AdSet(BaseModel):
    """Platform ad set representation."""

    id: str | None = None
    campaign_id: str
    name: str
    status: CampaignStatus = CampaignStatus.DRAFT
    budget_daily: Decimal | None = None
    budget_lifetime: Decimal | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    bid_amount: Decimal | None = None
    targeting: TargetingSpec
    optimization_goal: str
    billing_event: str = "impressions"
    platform_data: dict[str, Any] = Field(default_factory=dict)


class AdCreative(BaseModel):
    """Ad creative content."""

    name: str
    title: str | None = None
    body: str | None = None
    link_url: str | None = None
    image_url: str | None = None
    video_url: str | None = None
    call_to_action: str | None = None
    platform_creative: dict[str, Any] = Field(default_factory=dict)


class Ad(BaseModel):
    """Platform ad representation."""

    id: str | None = None
    adset_id: str
    name: str
    status: CampaignStatus = CampaignStatus.DRAFT
    creative: AdCreative
    platform_data: dict[str, Any] = Field(default_factory=dict)


class CampaignMetrics(BaseModel):
    """Campaign performance metrics."""

    campaign_id: str
    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    spend: Decimal = Decimal("0")
    cpc: Decimal | None = None
    cpm: Decimal | None = None
    ctr: float | None = None
    conversion_rate: float | None = None
    roas: float | None = None
    date_start: date
    date_end: date


class PlatformConnector(ABC):
    """Abstract base class for platform connectors."""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.initialize()

    @abstractmethod
    def initialize(self):
        """Initialize the platform connection."""

    @abstractmethod
    async def get_accounts(self) -> list[AdAccount]:
        """Get list of ad accounts."""

    @abstractmethod
    async def create_campaign(self, account_id: str, campaign: Campaign) -> Campaign:
        """Create a new campaign."""

    @abstractmethod
    async def update_campaign(self, campaign_id: str, updates: dict[str, Any]) -> Campaign:
        """Update an existing campaign."""

    @abstractmethod
    async def get_campaign(self, campaign_id: str) -> Campaign:
        """Get campaign details."""

    @abstractmethod
    async def list_campaigns(self, account_id: str, status: CampaignStatus | None = None) -> list[Campaign]:
        """List campaigns in an account."""

    @abstractmethod
    async def create_adset(self, adset: AdSet) -> AdSet:
        """Create a new ad set."""

    @abstractmethod
    async def update_adset(self, adset_id: str, updates: dict[str, Any]) -> AdSet:
        """Update an existing ad set."""

    @abstractmethod
    async def create_ad(self, ad: Ad) -> Ad:
        """Create a new ad."""

    @abstractmethod
    async def update_ad(self, ad_id: str, updates: dict[str, Any]) -> Ad:
        """Update an existing ad."""

    @abstractmethod
    async def get_campaign_metrics(
        self,
        campaign_id: str,
        date_start: date,
        date_end: date,
        metrics: list[str] | None = None,
    ) -> CampaignMetrics:
        """Get campaign performance metrics."""

    @abstractmethod
    async def pause_campaign(self, campaign_id: str) -> bool:
        """Pause a campaign."""

    @abstractmethod
    async def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a campaign."""

    @abstractmethod
    async def delete_campaign(self, campaign_id: str) -> bool:
        """Delete a campaign."""

    async def bulk_create_campaigns(self, account_id: str, campaigns: list[Campaign]) -> list[Campaign]:
        """Bulk create campaigns."""
        results = []
        for campaign in campaigns:
            try:
                result = await self.create_campaign(account_id, campaign)
                results.append(result)
            except Exception as e:
                # Log error but continue with other campaigns
                campaign.platform_data["error"] = str(e)
                results.append(campaign)
        return results

    async def duplicate_campaign(self, campaign_id: str, new_name: str) -> Campaign:
        """Duplicate an existing campaign."""
        original = await self.get_campaign(campaign_id)
        original.id = None
        original.name = new_name
        original.status = CampaignStatus.DRAFT
        return await self.create_campaign(original.platform_data.get("account_id"), original)
