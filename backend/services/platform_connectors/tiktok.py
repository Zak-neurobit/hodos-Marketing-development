"""
TikTok Ads API Connector
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, date
from decimal import Decimal
import httpx
from loguru import logger

from .base import (
    PlatformConnector, AdAccount, Campaign, AdSet, Ad,
    CampaignStatus, CampaignObjective, CampaignMetrics
)


class TikTokConnector(PlatformConnector):
    """TikTok Ads API connector"""
    
    API_VERSION = "v1.3"
    BASE_URL = "https://business-api.tiktok.com/open_api"
    
    # Map internal objectives to TikTok objectives
    OBJECTIVE_MAPPING = {
        CampaignObjective.CONVERSIONS: "CONVERSIONS",
        CampaignObjective.TRAFFIC: "TRAFFIC",
        CampaignObjective.AWARENESS: "REACH",
        CampaignObjective.ENGAGEMENT: "VIDEO_VIEWS",
        CampaignObjective.APP_INSTALLS: "APP_INSTALLS",
        CampaignObjective.LEAD_GENERATION: "LEAD_GENERATION",
        CampaignObjective.VIDEO_VIEWS: "VIDEO_VIEWS",
        CampaignObjective.CATALOG_SALES: "CATALOG_SALES"
    }
    
    def initialize(self):
        """Initialize TikTok connection"""
        self.access_token = self.config.get("access_token")
        self.app_id = self.config.get("app_id")
        self.secret = self.config.get("secret")
        
        if not self.access_token:
            raise ValueError("TikTok access token is required")
        
        self.headers = {
            "Access-Token": self.access_token,
            "Content-Type": "application/json"
        }
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request to TikTok"""
        url = f"{self.BASE_URL}/{self.API_VERSION}/{endpoint}"
        
        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                headers=self.headers,
                timeout=30.0
            )
            
            data = response.json()
            
            if data.get("code") != 0:
                logger.error(f"TikTok API error: {data}")
                raise Exception(f"TikTok API error: {data.get('message', 'Unknown error')}")
            
            return data.get("data", {})
    
    async def get_accounts(self) -> List[AdAccount]:
        """Get list of ad accounts"""
        try:
            response = await self._make_request(
                "GET",
                "advertiser/get",
                params={
                    "app_id": self.app_id,
                    "secret": self.secret
                }
            )
            
            accounts = []
            for acc_data in response.get("list", []):
                account = AdAccount(
                    id=str(acc_data["advertiser_id"]),
                    name=acc_data["advertiser_name"],
                    currency=acc_data["currency"],
                    timezone=acc_data["timezone"],
                    status=acc_data["status"],
                    balance=Decimal(str(acc_data.get("balance", 0)))
                )
                accounts.append(account)
            
            return accounts
            
        except Exception as e:
            logger.error(f"Error fetching TikTok ad accounts: {e}")
            raise
    
    async def create_campaign(self, account_id: str, campaign: Campaign) -> Campaign:
        """Create a new campaign"""
        try:
            campaign_data = {
                "advertiser_id": account_id,
                "campaign_name": campaign.name,
                "objective_type": self.OBJECTIVE_MAPPING.get(campaign.objective, "TRAFFIC"),
                "budget_mode": "BUDGET_MODE_DAY" if campaign.budget_daily else "BUDGET_MODE_TOTAL"
            }
            
            # Add budget
            if campaign.budget_daily:
                campaign_data["budget"] = float(campaign.budget_daily)
            elif campaign.budget_lifetime:
                campaign_data["budget"] = float(campaign.budget_lifetime)
            
            response = await self._make_request(
                "POST",
                "campaign/create",
                json_data=campaign_data
            )
            
            campaign.id = str(response["campaign_id"])
            campaign.platform_data["advertiser_id"] = account_id
            campaign.platform_data["tiktok_id"] = response["campaign_id"]
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error creating TikTok campaign: {e}")
            raise
    
    async def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Campaign:
        """Update an existing campaign"""
        try:
            campaign = await self.get_campaign(campaign_id)
            advertiser_id = campaign.platform_data.get("advertiser_id")
            
            update_data = {
                "advertiser_id": advertiser_id,
                "campaign_id": campaign_id
            }
            
            if "name" in updates:
                update_data["campaign_name"] = updates["name"]
            
            if "budget_daily" in updates:
                update_data["budget_mode"] = "BUDGET_MODE_DAY"
                update_data["budget"] = float(updates["budget_daily"])
            
            if "status" in updates:
                # TikTok uses operation_status
                status_map = {
                    CampaignStatus.ACTIVE: "ENABLE",
                    CampaignStatus.PAUSED: "DISABLE",
                    CampaignStatus.DELETED: "DELETE"
                }
                update_data["operation_status"] = status_map.get(updates["status"], "DISABLE")
            
            await self._make_request(
                "POST",
                "campaign/update",
                json_data=update_data
            )
            
            return await self.get_campaign(campaign_id)
            
        except Exception as e:
            logger.error(f"Error updating TikTok campaign: {e}")
            raise
    
    async def get_campaign(self, campaign_id: str) -> Campaign:
        """Get campaign details"""
        try:
            # Need advertiser_id, so we'll fetch from all accounts
            accounts = await self.get_accounts()
            
            for account in accounts:
                response = await self._make_request(
                    "GET",
                    "campaign/get",
                    params={
                        "advertiser_id": account.id,
                        "campaign_ids": [campaign_id]
                    }
                )
                
                campaigns = response.get("list", [])
                if campaigns:
                    camp_data = campaigns[0]
                    
                    campaign = Campaign(
                        id=str(camp_data["campaign_id"]),
                        name=camp_data["campaign_name"],
                        objective=self._map_objective(camp_data.get("objective_type")),
                        status=self._map_status(camp_data.get("status")),
                        budget_daily=Decimal(str(camp_data.get("budget", 0))) if camp_data.get("budget_mode") == "BUDGET_MODE_DAY" else None,
                        budget_lifetime=Decimal(str(camp_data.get("budget", 0))) if camp_data.get("budget_mode") == "BUDGET_MODE_TOTAL" else None
                    )
                    campaign.platform_data["advertiser_id"] = account.id
                    
                    return campaign
            
            raise Exception("Campaign not found")
            
        except Exception as e:
            logger.error(f"Error fetching TikTok campaign: {e}")
            raise
    
    async def list_campaigns(self, account_id: str, status: Optional[CampaignStatus] = None) -> List[Campaign]:
        """List campaigns in an account"""
        try:
            params = {
                "advertiser_id": account_id,
                "page_size": 100
            }
            
            if status:
                status_map = {
                    CampaignStatus.ACTIVE: "STATUS_ENABLE",
                    CampaignStatus.PAUSED: "STATUS_DISABLE",
                    CampaignStatus.DELETED: "STATUS_DELETE"
                }
                params["primary_status"] = status_map.get(status)
            
            response = await self._make_request(
                "GET",
                "campaign/get",
                params=params
            )
            
            campaigns = []
            for camp_data in response.get("list", []):
                campaign = Campaign(
                    id=str(camp_data["campaign_id"]),
                    name=camp_data["campaign_name"],
                    objective=self._map_objective(camp_data.get("objective_type")),
                    status=self._map_status(camp_data.get("status")),
                    budget_daily=Decimal(str(camp_data.get("budget", 0))) if camp_data.get("budget_mode") == "BUDGET_MODE_DAY" else None,
                    budget_lifetime=Decimal(str(camp_data.get("budget", 0))) if camp_data.get("budget_mode") == "BUDGET_MODE_TOTAL" else None
                )
                campaigns.append(campaign)
            
            return campaigns
            
        except Exception as e:
            logger.error(f"Error listing TikTok campaigns: {e}")
            raise
    
    async def create_adset(self, adset: AdSet) -> AdSet:
        """Create a new ad group"""
        try:
            campaign = await self.get_campaign(adset.campaign_id)
            advertiser_id = campaign.platform_data.get("advertiser_id")
            
            adgroup_data = {
                "advertiser_id": advertiser_id,
                "campaign_id": adset.campaign_id,
                "adgroup_name": adset.name,
                "placement_type": "PLACEMENT_TYPE_AUTOMATIC",
                "budget_mode": "BUDGET_MODE_DAY" if adset.budget_daily else "BUDGET_MODE_TOTAL"
            }
            
            # Add budget
            if adset.budget_daily:
                adgroup_data["budget"] = float(adset.budget_daily)
            elif adset.budget_lifetime:
                adgroup_data["budget"] = float(adset.budget_lifetime)
            
            # Add targeting
            targeting_data = {
                "age": f"{adset.targeting.age_min}-{adset.targeting.age_max}",
                "gender": adset.targeting.genders[0] if adset.targeting.genders else "GENDER_UNLIMITED"
            }
            
            if adset.targeting.locations:
                targeting_data["location_ids"] = [loc.get("id") for loc in adset.targeting.locations]
            
            adgroup_data["targeting"] = targeting_data
            
            # Optimization goal
            adgroup_data["optimization_goal"] = adset.optimization_goal or "CLICK"
            
            # Bidding
            if adset.bid_amount:
                adgroup_data["bid_type"] = "BID_TYPE_CUSTOM"
                adgroup_data["bid"] = float(adset.bid_amount)
            
            response = await self._make_request(
                "POST",
                "adgroup/create",
                json_data=adgroup_data
            )
            
            adset.id = str(response["adgroup_id"])
            return adset
            
        except Exception as e:
            logger.error(f"Error creating TikTok ad group: {e}")
            raise
    
    async def update_adset(self, adset_id: str, updates: Dict[str, Any]) -> AdSet:
        """Update an existing ad group"""
        # Similar to update_campaign
        pass
    
    async def create_ad(self, ad: Ad) -> Ad:
        """Create a new ad"""
        try:
            # Get advertiser_id from ad group
            # This is simplified - would need proper implementation
            advertiser_id = None  # Would fetch from adgroup
            
            ad_data = {
                "advertiser_id": advertiser_id,
                "adgroup_id": ad.adset_id,
                "creatives": [{
                    "ad_name": ad.name,
                    "ad_text": ad.creative.body,
                    "call_to_action_id": self._map_cta(ad.creative.call_to_action),
                    "landing_page_url": ad.creative.link_url
                }]
            }
            
            # Add creative assets
            if ad.creative.image_url:
                ad_data["creatives"][0]["image_ids"] = [ad.creative.image_url]  # Would need to upload first
            
            if ad.creative.video_url:
                ad_data["creatives"][0]["video_id"] = ad.creative.video_url  # Would need to upload first
            
            response = await self._make_request(
                "POST",
                "ad/create",
                json_data=ad_data
            )
            
            ad.id = str(response["ad_ids"][0])
            return ad
            
        except Exception as e:
            logger.error(f"Error creating TikTok ad: {e}")
            raise
    
    async def update_ad(self, ad_id: str, updates: Dict[str, Any]) -> Ad:
        """Update an existing ad"""
        # Similar to update_campaign
        pass
    
    async def get_campaign_metrics(
        self,
        campaign_id: str,
        date_start: date,
        date_end: date,
        metrics: Optional[List[str]] = None
    ) -> CampaignMetrics:
        """Get campaign performance metrics"""
        try:
            campaign = await self.get_campaign(campaign_id)
            advertiser_id = campaign.platform_data.get("advertiser_id")
            
            # Default metrics
            if not metrics:
                metrics = [
                    "spend",
                    "impressions",
                    "clicks",
                    "conversions",
                    "cpc",
                    "cpm",
                    "ctr"
                ]
            
            response = await self._make_request(
                "GET",
                "report/integrated/get",
                params={
                    "advertiser_id": advertiser_id,
                    "report_type": "BASIC",
                    "dimensions": ["campaign_id"],
                    "metrics": metrics,
                    "filters": [{
                        "field_name": "campaign_id",
                        "filter_value": [campaign_id]
                    }],
                    "start_date": date_start.strftime("%Y-%m-%d"),
                    "end_date": date_end.strftime("%Y-%m-%d")
                }
            )
            
            data = response.get("list", [{}])[0].get("metrics", {})
            
            return CampaignMetrics(
                campaign_id=campaign_id,
                impressions=int(data.get("impressions", 0)),
                clicks=int(data.get("clicks", 0)),
                conversions=int(data.get("conversions", 0)),
                spend=Decimal(data.get("spend", "0")),
                cpc=Decimal(data.get("cpc", "0")) if data.get("cpc") else None,
                cpm=Decimal(data.get("cpm", "0")) if data.get("cpm") else None,
                ctr=float(data.get("ctr", 0)) if data.get("ctr") else None,
                date_start=date_start,
                date_end=date_end
            )
            
        except Exception as e:
            logger.error(f"Error fetching TikTok campaign metrics: {e}")
            raise
    
    async def pause_campaign(self, campaign_id: str) -> bool:
        """Pause a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.PAUSED})
            return True
        except Exception as e:
            logger.error(f"Error pausing TikTok campaign: {e}")
            return False
    
    async def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.ACTIVE})
            return True
        except Exception as e:
            logger.error(f"Error resuming TikTok campaign: {e}")
            return False
    
    async def delete_campaign(self, campaign_id: str) -> bool:
        """Delete a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.DELETED})
            return True
        except Exception as e:
            logger.error(f"Error deleting TikTok campaign: {e}")
            return False
    
    # Helper methods
    def _map_status(self, tiktok_status: str) -> CampaignStatus:
        """Map TikTok status to internal status"""
        status_map = {
            "STATUS_ENABLE": CampaignStatus.ACTIVE,
            "STATUS_DISABLE": CampaignStatus.PAUSED,
            "STATUS_DELETE": CampaignStatus.DELETED
        }
        return status_map.get(tiktok_status, CampaignStatus.DRAFT)
    
    def _map_objective(self, tiktok_objective: str) -> CampaignObjective:
        """Map TikTok objective to internal objective"""
        # Reverse mapping
        for internal, tiktok in self.OBJECTIVE_MAPPING.items():
            if tiktok == tiktok_objective:
                return internal
        return CampaignObjective.TRAFFIC
    
    def _map_cta(self, cta: Optional[str]) -> str:
        """Map call to action to TikTok CTA ID"""
        cta_map = {
            "LEARN_MORE": "1",
            "SHOP_NOW": "2",
            "DOWNLOAD": "3",
            "SIGN_UP": "4",
            "CONTACT_US": "5",
            "GET_QUOTE": "6",
            "APPLY_NOW": "7"
        }
        return cta_map.get(cta, "1")  # Default to LEARN_MORE