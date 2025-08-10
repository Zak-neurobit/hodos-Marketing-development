"""
Facebook Ads API Connector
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


class FacebookConnector(PlatformConnector):
    """Facebook Ads API connector"""
    
    API_VERSION = "v18.0"
    BASE_URL = "https://graph.facebook.com"
    
    # Map internal objectives to Facebook objectives
    OBJECTIVE_MAPPING = {
        CampaignObjective.CONVERSIONS: "OUTCOME_SALES",
        CampaignObjective.TRAFFIC: "OUTCOME_TRAFFIC",
        CampaignObjective.AWARENESS: "OUTCOME_AWARENESS",
        CampaignObjective.ENGAGEMENT: "OUTCOME_ENGAGEMENT",
        CampaignObjective.APP_INSTALLS: "OUTCOME_APP_PROMOTION",
        CampaignObjective.LEAD_GENERATION: "OUTCOME_LEADS",
        CampaignObjective.VIDEO_VIEWS: "VIDEO_VIEWS",
        CampaignObjective.CATALOG_SALES: "PRODUCT_CATALOG_SALES"
    }
    
    def initialize(self):
        """Initialize Facebook connection"""
        self.access_token = self.config.get("access_token")
        self.app_id = self.config.get("app_id")
        self.app_secret = self.config.get("app_secret")
        
        if not self.access_token:
            raise ValueError("Facebook access token is required")
        
        self.headers = {
            "Authorization": f"Bearer {self.access_token}"
        }
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request to Facebook"""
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
            
            if response.status_code >= 400:
                error_data = response.json()
                logger.error(f"Facebook API error: {error_data}")
                raise Exception(f"Facebook API error: {error_data.get('error', {}).get('message', 'Unknown error')}")
            
            return response.json()
    
    async def get_accounts(self) -> List[AdAccount]:
        """Get list of ad accounts"""
        try:
            # Get user's ad accounts
            response = await self._make_request(
                "GET",
                "me/adaccounts",
                params={
                    "fields": "id,name,currency,timezone_name,account_status,spend_cap,balance"
                }
            )
            
            accounts = []
            for acc_data in response.get("data", []):
                account = AdAccount(
                    id=acc_data["id"],
                    name=acc_data["name"],
                    currency=acc_data["currency"],
                    timezone=acc_data.get("timezone_name", "UTC"),
                    status=self._map_account_status(acc_data.get("account_status")),
                    spend_cap=Decimal(str(acc_data.get("spend_cap", 0))) if acc_data.get("spend_cap") else None,
                    balance=Decimal(str(acc_data.get("balance", 0))) / 100 if acc_data.get("balance") else None
                )
                accounts.append(account)
            
            return accounts
            
        except Exception as e:
            logger.error(f"Error fetching Facebook ad accounts: {e}")
            raise
    
    async def create_campaign(self, account_id: str, campaign: Campaign) -> Campaign:
        """Create a new campaign"""
        try:
            # Prepare campaign data
            campaign_data = {
                "name": campaign.name,
                "objective": self.OBJECTIVE_MAPPING.get(campaign.objective, "OUTCOME_TRAFFIC"),
                "status": campaign.status.value.upper(),
                "special_ad_categories": []  # Required field
            }
            
            # Add budget
            if campaign.budget_daily:
                campaign_data["daily_budget"] = int(campaign.budget_daily * 100)  # Convert to cents
            elif campaign.budget_lifetime:
                campaign_data["lifetime_budget"] = int(campaign.budget_lifetime * 100)
            
            # Add schedule
            if campaign.start_time:
                campaign_data["start_time"] = campaign.start_time.isoformat()
            if campaign.end_time:
                campaign_data["end_time"] = campaign.end_time.isoformat()
            
            # Create campaign
            response = await self._make_request(
                "POST",
                f"{account_id}/campaigns",
                json_data=campaign_data
            )
            
            campaign.id = response["id"]
            campaign.platform_data["account_id"] = account_id
            campaign.platform_data["facebook_id"] = response["id"]
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error creating Facebook campaign: {e}")
            raise
    
    async def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Campaign:
        """Update an existing campaign"""
        try:
            # Map updates to Facebook format
            fb_updates = {}
            
            if "name" in updates:
                fb_updates["name"] = updates["name"]
            
            if "status" in updates:
                fb_updates["status"] = updates["status"].upper()
            
            if "budget_daily" in updates:
                fb_updates["daily_budget"] = int(updates["budget_daily"] * 100)
            
            if "budget_lifetime" in updates:
                fb_updates["lifetime_budget"] = int(updates["budget_lifetime"] * 100)
            
            # Update campaign
            await self._make_request(
                "POST",
                campaign_id,
                json_data=fb_updates
            )
            
            # Fetch updated campaign
            return await self.get_campaign(campaign_id)
            
        except Exception as e:
            logger.error(f"Error updating Facebook campaign: {e}")
            raise
    
    async def get_campaign(self, campaign_id: str) -> Campaign:
        """Get campaign details"""
        try:
            response = await self._make_request(
                "GET",
                campaign_id,
                params={
                    "fields": "id,name,objective,status,daily_budget,lifetime_budget,start_time,stop_time"
                }
            )
            
            # Map Facebook campaign to our model
            campaign = Campaign(
                id=response["id"],
                name=response["name"],
                objective=self._map_objective(response.get("objective")),
                status=self._map_status(response.get("status")),
                budget_daily=Decimal(str(response.get("daily_budget", 0))) / 100 if response.get("daily_budget") else None,
                budget_lifetime=Decimal(str(response.get("lifetime_budget", 0))) / 100 if response.get("lifetime_budget") else None,
                start_time=datetime.fromisoformat(response["start_time"]) if response.get("start_time") else None,
                end_time=datetime.fromisoformat(response["stop_time"]) if response.get("stop_time") else None
            )
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error fetching Facebook campaign: {e}")
            raise
    
    async def list_campaigns(self, account_id: str, status: Optional[CampaignStatus] = None) -> List[Campaign]:
        """List campaigns in an account"""
        try:
            params = {
                "fields": "id,name,objective,status,daily_budget,lifetime_budget,start_time,stop_time",
                "limit": 100
            }
            
            if status:
                params["filtering"] = f'[{{"field":"status","operator":"IN","value":["{status.value.upper()}"]}}]'
            
            response = await self._make_request(
                "GET",
                f"{account_id}/campaigns",
                params=params
            )
            
            campaigns = []
            for camp_data in response.get("data", []):
                campaign = Campaign(
                    id=camp_data["id"],
                    name=camp_data["name"],
                    objective=self._map_objective(camp_data.get("objective")),
                    status=self._map_status(camp_data.get("status")),
                    budget_daily=Decimal(str(camp_data.get("daily_budget", 0))) / 100 if camp_data.get("daily_budget") else None,
                    budget_lifetime=Decimal(str(camp_data.get("lifetime_budget", 0))) / 100 if camp_data.get("lifetime_budget") else None
                )
                campaigns.append(campaign)
            
            return campaigns
            
        except Exception as e:
            logger.error(f"Error listing Facebook campaigns: {e}")
            raise
    
    async def create_adset(self, adset: AdSet) -> AdSet:
        """Create a new ad set"""
        try:
            # Prepare ad set data
            adset_data = {
                "name": adset.name,
                "campaign_id": adset.campaign_id,
                "status": adset.status.value.upper(),
                "billing_event": adset.billing_event.upper(),
                "optimization_goal": adset.optimization_goal.upper(),
                "targeting": self._format_targeting(adset.targeting)
            }
            
            # Add budget
            if adset.budget_daily:
                adset_data["daily_budget"] = int(adset.budget_daily * 100)
            elif adset.budget_lifetime:
                adset_data["lifetime_budget"] = int(adset.budget_lifetime * 100)
            
            # Add bid
            if adset.bid_amount:
                adset_data["bid_amount"] = int(adset.bid_amount * 100)
            
            # Create ad set
            campaign = await self.get_campaign(adset.campaign_id)
            account_id = campaign.platform_data.get("account_id")
            
            response = await self._make_request(
                "POST",
                f"{account_id}/adsets",
                json_data=adset_data
            )
            
            adset.id = response["id"]
            return adset
            
        except Exception as e:
            logger.error(f"Error creating Facebook ad set: {e}")
            raise
    
    async def update_adset(self, adset_id: str, updates: Dict[str, Any]) -> AdSet:
        """Update an existing ad set"""
        # Similar to update_campaign
        pass
    
    async def create_ad(self, ad: Ad) -> Ad:
        """Create a new ad"""
        try:
            # First, create the creative
            creative_data = {
                "name": ad.creative.name,
                "object_story_spec": {
                    "link_data": {
                        "link": ad.creative.link_url,
                        "message": ad.creative.body,
                        "name": ad.creative.title,
                        "call_to_action": {
                            "type": ad.creative.call_to_action or "LEARN_MORE"
                        }
                    }
                }
            }
            
            if ad.creative.image_url:
                creative_data["object_story_spec"]["link_data"]["picture"] = ad.creative.image_url
            
            # Get account ID from ad set
            adset_response = await self._make_request("GET", ad.adset_id, params={"fields": "account_id"})
            account_id = adset_response["account_id"]
            
            # Create creative
            creative_response = await self._make_request(
                "POST",
                f"{account_id}/adcreatives",
                json_data=creative_data
            )
            
            # Create ad
            ad_data = {
                "name": ad.name,
                "adset_id": ad.adset_id,
                "creative": {"creative_id": creative_response["id"]},
                "status": ad.status.value.upper()
            }
            
            response = await self._make_request(
                "POST",
                f"{account_id}/ads",
                json_data=ad_data
            )
            
            ad.id = response["id"]
            return ad
            
        except Exception as e:
            logger.error(f"Error creating Facebook ad: {e}")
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
            # Default metrics
            if not metrics:
                metrics = ["impressions", "clicks", "spend", "conversions", "cpc", "cpm", "ctr"]
            
            params = {
                "fields": ",".join(metrics),
                "time_range": {
                    "since": date_start.isoformat(),
                    "until": date_end.isoformat()
                }
            }
            
            response = await self._make_request(
                "GET",
                f"{campaign_id}/insights",
                params=params
            )
            
            data = response.get("data", [{}])[0]  # Facebook returns array
            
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
            logger.error(f"Error fetching Facebook campaign metrics: {e}")
            raise
    
    async def pause_campaign(self, campaign_id: str) -> bool:
        """Pause a campaign"""
        try:
            await self._make_request(
                "POST",
                campaign_id,
                json_data={"status": "PAUSED"}
            )
            return True
        except Exception as e:
            logger.error(f"Error pausing Facebook campaign: {e}")
            return False
    
    async def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a campaign"""
        try:
            await self._make_request(
                "POST",
                campaign_id,
                json_data={"status": "ACTIVE"}
            )
            return True
        except Exception as e:
            logger.error(f"Error resuming Facebook campaign: {e}")
            return False
    
    async def delete_campaign(self, campaign_id: str) -> bool:
        """Delete a campaign"""
        try:
            await self._make_request(
                "DELETE",
                campaign_id
            )
            return True
        except Exception as e:
            logger.error(f"Error deleting Facebook campaign: {e}")
            return False
    
    # Helper methods
    def _map_status(self, fb_status: str) -> CampaignStatus:
        """Map Facebook status to internal status"""
        status_map = {
            "ACTIVE": CampaignStatus.ACTIVE,
            "PAUSED": CampaignStatus.PAUSED,
            "DELETED": CampaignStatus.DELETED,
            "ARCHIVED": CampaignStatus.ARCHIVED
        }
        return status_map.get(fb_status, CampaignStatus.DRAFT)
    
    def _map_objective(self, fb_objective: str) -> CampaignObjective:
        """Map Facebook objective to internal objective"""
        # Reverse mapping
        for internal, fb in self.OBJECTIVE_MAPPING.items():
            if fb == fb_objective:
                return internal
        return CampaignObjective.TRAFFIC
    
    def _map_account_status(self, status_code: int) -> str:
        """Map Facebook account status code to string"""
        status_map = {
            1: "active",
            2: "disabled",
            3: "unsettled",
            7: "pending_risk_review",
            9: "in_grace_period"
        }
        return status_map.get(status_code, "unknown")
    
    def _format_targeting(self, targeting: Any) -> Dict[str, Any]:
        """Format targeting spec for Facebook"""
        fb_targeting = {
            "age_min": targeting.age_min,
            "age_max": targeting.age_max,
            "geo_locations": {
                "countries": [],
                "cities": [],
                "regions": []
            }
        }
        
        # Add genders
        if targeting.genders:
            fb_targeting["genders"] = [1 if g.lower() == "male" else 2 for g in targeting.genders]
        
        # Add locations
        for loc in targeting.locations:
            if loc.get("type") == "country":
                fb_targeting["geo_locations"]["countries"].append(loc.get("code"))
            elif loc.get("type") == "city":
                fb_targeting["geo_locations"]["cities"].append(loc.get("key"))
        
        # Add interests
        if targeting.interests:
            fb_targeting["interests"] = [{"id": i.get("id"), "name": i.get("name")} for i in targeting.interests]
        
        return fb_targeting