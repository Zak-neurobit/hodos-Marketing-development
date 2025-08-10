"""
Base classes and interfaces for platform connectors
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, date
from enum import Enum
from pydantic import BaseModel, Field
from decimal import Decimal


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
    """Platform ad account representation"""
    id: str
    name: str
    currency: str
    timezone: str
    status: str
    spend_cap: Optional[Decimal] = None
    balance: Optional[Decimal] = None


class Campaign(BaseModel):
    """Platform campaign representation"""
    id: Optional[str] = None
    name: str
    objective: CampaignObjective
    status: CampaignStatus = CampaignStatus.DRAFT
    budget_daily: Optional[Decimal] = None
    budget_lifetime: Optional[Decimal] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    bid_strategy: BidStrategy = BidStrategy.LOWEST_COST
    platform_data: Dict[str, Any] = Field(default_factory=dict)


class TargetingSpec(BaseModel):
    """Targeting specification for ads"""
    age_min: Optional[int] = 18
    age_max: Optional[int] = 65
    genders: Optional[List[str]] = None
    locations: List[Dict[str, Any]] = Field(default_factory=list)
    interests: List[Dict[str, Any]] = Field(default_factory=list)
    behaviors: List[Dict[str, Any]] = Field(default_factory=list)
    custom_audiences: List[str] = Field(default_factory=list)
    languages: List[str] = Field(default_factory=list)
    device_platforms: List[str] = Field(default_factory=list)
    platform_targeting: Dict[str, Any] = Field(default_factory=dict)


class AdSet(BaseModel):
    """Platform ad set representation"""
    id: Optional[str] = None
    campaign_id: str
    name: str
    status: CampaignStatus = CampaignStatus.DRAFT
    budget_daily: Optional[Decimal] = None
    budget_lifetime: Optional[Decimal] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    bid_amount: Optional[Decimal] = None
    targeting: TargetingSpec
    optimization_goal: str
    billing_event: str = "impressions"
    platform_data: Dict[str, Any] = Field(default_factory=dict)


class AdCreative(BaseModel):
    """Ad creative content"""
    name: str
    title: Optional[str] = None
    body: Optional[str] = None
    link_url: Optional[str] = None
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    call_to_action: Optional[str] = None
    platform_creative: Dict[str, Any] = Field(default_factory=dict)


class Ad(BaseModel):
    """Platform ad representation"""
    id: Optional[str] = None
    adset_id: str
    name: str
    status: CampaignStatus = CampaignStatus.DRAFT
    creative: AdCreative
    platform_data: Dict[str, Any] = Field(default_factory=dict)


class CampaignMetrics(BaseModel):
    """Campaign performance metrics"""
    campaign_id: str
    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    spend: Decimal = Decimal("0")
    cpc: Optional[Decimal] = None
    cpm: Optional[Decimal] = None
    ctr: Optional[float] = None
    conversion_rate: Optional[float] = None
    roas: Optional[float] = None
    date_start: date
    date_end: date


class PlatformConnector(ABC):
    """Abstract base class for platform connectors"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.initialize()
    
    @abstractmethod
    def initialize(self):
        """Initialize the platform connection"""
        pass
    
    @abstractmethod
    async def get_accounts(self) -> List[AdAccount]:
        """Get list of ad accounts"""
        pass
    
    @abstractmethod
    async def create_campaign(self, account_id: str, campaign: Campaign) -> Campaign:
        """Create a new campaign"""
        pass
    
    @abstractmethod
    async def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Campaign:
        """Update an existing campaign"""
        pass
    
    @abstractmethod
    async def get_campaign(self, campaign_id: str) -> Campaign:
        """Get campaign details"""
        pass
    
    @abstractmethod
    async def list_campaigns(self, account_id: str, status: Optional[CampaignStatus] = None) -> List[Campaign]:
        """List campaigns in an account"""
        pass
    
    @abstractmethod
    async def create_adset(self, adset: AdSet) -> AdSet:
        """Create a new ad set"""
        pass
    
    @abstractmethod
    async def update_adset(self, adset_id: str, updates: Dict[str, Any]) -> AdSet:
        """Update an existing ad set"""
        pass
    
    @abstractmethod
    async def create_ad(self, ad: Ad) -> Ad:
        """Create a new ad"""
        pass
    
    @abstractmethod
    async def update_ad(self, ad_id: str, updates: Dict[str, Any]) -> Ad:
        """Update an existing ad"""
        pass
    
    @abstractmethod
    async def get_campaign_metrics(
        self,
        campaign_id: str,
        date_start: date,
        date_end: date,
        metrics: Optional[List[str]] = None
    ) -> CampaignMetrics:
        """Get campaign performance metrics"""
        pass
    
    @abstractmethod
    async def pause_campaign(self, campaign_id: str) -> bool:
        """Pause a campaign"""
        pass
    
    @abstractmethod
    async def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a campaign"""
        pass
    
    @abstractmethod
    async def delete_campaign(self, campaign_id: str) -> bool:
        """Delete a campaign"""
        pass
    
    async def bulk_create_campaigns(self, account_id: str, campaigns: List[Campaign]) -> List[Campaign]:
        """Bulk create campaigns"""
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
        """Duplicate an existing campaign"""
        original = await self.get_campaign(campaign_id)
        original.id = None
        original.name = new_name
        original.status = CampaignStatus.DRAFT
        return await self.create_campaign(original.platform_data.get("account_id"), original)