"""
Google Ads API Connector
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, date
from decimal import Decimal
import httpx
from loguru import logger

from .base import (
    PlatformConnector, AdAccount, Campaign, AdSet, Ad,
    CampaignStatus, CampaignObjective, CampaignMetrics, BidStrategy
)


class GoogleConnector(PlatformConnector):
    """Google Ads API connector"""
    
    API_VERSION = "v15"
    BASE_URL = "https://googleads.googleapis.com"
    
    # Map internal objectives to Google campaign types
    CAMPAIGN_TYPE_MAPPING = {
        CampaignObjective.CONVERSIONS: "SEARCH",
        CampaignObjective.TRAFFIC: "SEARCH",
        CampaignObjective.AWARENESS: "DISPLAY",
        CampaignObjective.ENGAGEMENT: "DISPLAY",
        CampaignObjective.APP_INSTALLS: "APP",
        CampaignObjective.LEAD_GENERATION: "SEARCH",
        CampaignObjective.VIDEO_VIEWS: "VIDEO",
        CampaignObjective.CATALOG_SALES: "SHOPPING"
    }
    
    # Map internal bid strategies to Google
    BID_STRATEGY_MAPPING = {
        BidStrategy.LOWEST_COST: "MAXIMIZE_CONVERSIONS",
        BidStrategy.TARGET_CPA: "TARGET_CPA",
        BidStrategy.TARGET_ROAS: "TARGET_ROAS",
        BidStrategy.MAXIMIZE_CLICKS: "MAXIMIZE_CLICKS",
        BidStrategy.MAXIMIZE_CONVERSIONS: "MAXIMIZE_CONVERSIONS"
    }
    
    def initialize(self):
        """Initialize Google Ads connection"""
        self.developer_token = self.config.get("developer_token")
        self.client_id = self.config.get("client_id")
        self.client_secret = self.config.get("client_secret")
        self.refresh_token = self.config.get("refresh_token")
        self.customer_id = self.config.get("customer_id")
        
        if not all([self.developer_token, self.refresh_token]):
            raise ValueError("Google Ads developer token and refresh token are required")
        
        # Get access token from refresh token
        self.access_token = None  # Would implement OAuth2 flow
        
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "developer-token": self.developer_token,
            "login-customer-id": self.customer_id
        }
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request to Google Ads"""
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
                logger.error(f"Google Ads API error: {error_data}")
                raise Exception(f"Google Ads API error: {error_data}")
            
            return response.json()
    
    async def get_accounts(self) -> List[AdAccount]:
        """Get list of ad accounts"""
        try:
            # Google Ads query to get accessible customers
            query = """
                SELECT
                    customer_client.id,
                    customer_client.descriptive_name,
                    customer_client.currency_code,
                    customer_client.time_zone
                FROM customer_client
                WHERE customer_client.status = 'ENABLED'
            """
            
            response = await self._make_request(
                "POST",
                f"customers/{self.customer_id}/googleAds:searchStream",
                json_data={"query": query}
            )
            
            accounts = []
            for result in response.get("results", []):
                customer = result["customerClient"]
                account = AdAccount(
                    id=str(customer["id"]),
                    name=customer["descriptiveName"],
                    currency=customer["currencyCode"],
                    timezone=customer["timeZone"],
                    status="active"
                )
                accounts.append(account)
            
            return accounts
            
        except Exception as e:
            logger.error(f"Error fetching Google Ads accounts: {e}")
            raise
    
    async def create_campaign(self, account_id: str, campaign: Campaign) -> Campaign:
        """Create a new campaign"""
        try:
            # Create campaign operation
            campaign_operation = {
                "create": {
                    "name": campaign.name,
                    "status": self._map_status_to_google(campaign.status),
                    "advertisingChannelType": self.CAMPAIGN_TYPE_MAPPING.get(
                        campaign.objective, "SEARCH"
                    ),
                    "campaignBudget": None  # Will be set after creating budget
                }
            }
            
            # First create campaign budget
            budget_amount = campaign.budget_daily or campaign.budget_lifetime
            if budget_amount:
                budget_operation = {
                    "create": {
                        "name": f"{campaign.name} Budget",
                        "amountMicros": str(int(budget_amount * 1_000_000)),
                        "deliveryMethod": "STANDARD"
                    }
                }
                
                budget_response = await self._make_request(
                    "POST",
                    f"customers/{account_id}/campaignBudgets:mutate",
                    json_data={"operations": [budget_operation]}
                )
                
                budget_resource = budget_response["results"][0]["resourceName"]
                campaign_operation["create"]["campaignBudget"] = budget_resource
            
            # Set bidding strategy
            if campaign.bid_strategy:
                strategy_type = self.BID_STRATEGY_MAPPING.get(
                    campaign.bid_strategy, "MAXIMIZE_CONVERSIONS"
                )
                campaign_operation["create"]["biddingStrategyType"] = strategy_type
            
            # Create campaign
            response = await self._make_request(
                "POST",
                f"customers/{account_id}/campaigns:mutate",
                json_data={"operations": [campaign_operation]}
            )
            
            campaign.id = response["results"][0]["resourceName"]
            campaign.platform_data["google_resource_name"] = campaign.id
            campaign.platform_data["account_id"] = account_id
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error creating Google Ads campaign: {e}")
            raise
    
    async def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Campaign:
        """Update an existing campaign"""
        try:
            update_operation = {
                "update": {
                    "resourceName": campaign_id
                },
                "updateMask": []
            }
            
            # Map updates
            if "name" in updates:
                update_operation["update"]["name"] = updates["name"]
                update_operation["updateMask"].append("name")
            
            if "status" in updates:
                update_operation["update"]["status"] = self._map_status_to_google(updates["status"])
                update_operation["updateMask"].append("status")
            
            # Extract customer ID from resource name
            customer_id = campaign_id.split("/")[1]
            
            await self._make_request(
                "POST",
                f"customers/{customer_id}/campaigns:mutate",
                json_data={"operations": [update_operation]}
            )
            
            return await self.get_campaign(campaign_id)
            
        except Exception as e:
            logger.error(f"Error updating Google Ads campaign: {e}")
            raise
    
    async def get_campaign(self, campaign_id: str) -> Campaign:
        """Get campaign details"""
        try:
            # Extract customer ID from resource name
            customer_id = campaign_id.split("/")[1]
            
            query = f"""
                SELECT
                    campaign.id,
                    campaign.name,
                    campaign.status,
                    campaign.advertising_channel_type,
                    campaign_budget.amount_micros,
                    campaign.start_date,
                    campaign.end_date
                FROM campaign
                WHERE campaign.resource_name = '{campaign_id}'
            """
            
            response = await self._make_request(
                "POST",
                f"customers/{customer_id}/googleAds:search",
                json_data={"query": query}
            )
            
            if not response.get("results"):
                raise Exception("Campaign not found")
            
            camp_data = response["results"][0]["campaign"]
            budget_data = response["results"][0].get("campaignBudget", {})
            
            campaign = Campaign(
                id=campaign_id,
                name=camp_data["name"],
                objective=self._map_channel_to_objective(camp_data.get("advertisingChannelType")),
                status=self._map_status_from_google(camp_data["status"]),
                budget_daily=Decimal(budget_data.get("amountMicros", 0)) / 1_000_000
            )
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error fetching Google Ads campaign: {e}")
            raise
    
    async def list_campaigns(self, account_id: str, status: Optional[CampaignStatus] = None) -> List[Campaign]:
        """List campaigns in an account"""
        try:
            query = """
                SELECT
                    campaign.id,
                    campaign.name,
                    campaign.status,
                    campaign.advertising_channel_type,
                    campaign_budget.amount_micros
                FROM campaign
            """
            
            if status:
                google_status = self._map_status_to_google(status)
                query += f" WHERE campaign.status = '{google_status}'"
            
            response = await self._make_request(
                "POST",
                f"customers/{account_id}/googleAds:searchStream",
                json_data={"query": query}
            )
            
            campaigns = []
            for result in response.get("results", []):
                camp_data = result["campaign"]
                budget_data = result.get("campaignBudget", {})
                
                campaign = Campaign(
                    id=f"customers/{account_id}/campaigns/{camp_data['id']}",
                    name=camp_data["name"],
                    objective=self._map_channel_to_objective(camp_data.get("advertisingChannelType")),
                    status=self._map_status_from_google(camp_data["status"]),
                    budget_daily=Decimal(budget_data.get("amountMicros", 0)) / 1_000_000
                )
                campaigns.append(campaign)
            
            return campaigns
            
        except Exception as e:
            logger.error(f"Error listing Google Ads campaigns: {e}")
            raise
    
    async def create_adset(self, adset: AdSet) -> AdSet:
        """Create a new ad group (Google's equivalent of ad set)"""
        try:
            # Extract customer ID from campaign ID
            customer_id = adset.campaign_id.split("/")[1]
            
            ad_group_operation = {
                "create": {
                    "name": adset.name,
                    "campaign": adset.campaign_id,
                    "status": self._map_status_to_google(adset.status),
                    "type": "SEARCH_STANDARD"  # Default type
                }
            }
            
            # Set bidding
            if adset.bid_amount:
                ad_group_operation["create"]["cpcBidMicros"] = str(int(adset.bid_amount * 1_000_000))
            
            response = await self._make_request(
                "POST",
                f"customers/{customer_id}/adGroups:mutate",
                json_data={"operations": [ad_group_operation]}
            )
            
            adset.id = response["results"][0]["resourceName"]
            return adset
            
        except Exception as e:
            logger.error(f"Error creating Google Ads ad group: {e}")
            raise
    
    async def update_adset(self, adset_id: str, updates: Dict[str, Any]) -> AdSet:
        """Update an existing ad group"""
        # Similar to update_campaign
        pass
    
    async def create_ad(self, ad: Ad) -> Ad:
        """Create a new ad"""
        try:
            # Extract customer ID from ad group ID
            customer_id = ad.adset_id.split("/")[1]
            
            # Create ad operation based on campaign type
            # This is a simplified version - actual implementation would vary by ad type
            ad_operation = {
                "create": {
                    "name": ad.name,
                    "adGroup": ad.adset_id,
                    "status": self._map_status_to_google(ad.status),
                    "responsiveSearchAd": {
                        "headlines": [
                            {"text": ad.creative.title or "Default Headline"}
                        ],
                        "descriptions": [
                            {"text": ad.creative.body or "Default Description"}
                        ]
                    },
                    "finalUrls": [ad.creative.link_url] if ad.creative.link_url else []
                }
            }
            
            response = await self._make_request(
                "POST",
                f"customers/{customer_id}/ads:mutate",
                json_data={"operations": [ad_operation]}
            )
            
            ad.id = response["results"][0]["resourceName"]
            return ad
            
        except Exception as e:
            logger.error(f"Error creating Google Ads ad: {e}")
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
            # Extract customer ID
            customer_id = campaign_id.split("/")[1]
            
            # Default metrics
            if not metrics:
                metrics = [
                    "impressions",
                    "clicks",
                    "conversions",
                    "cost_micros",
                    "average_cpc",
                    "average_cpm",
                    "ctr"
                ]
            
            query = f"""
                SELECT
                    campaign.id,
                    metrics.impressions,
                    metrics.clicks,
                    metrics.conversions,
                    metrics.cost_micros,
                    metrics.average_cpc,
                    metrics.average_cpm,
                    metrics.ctr
                FROM campaign
                WHERE campaign.resource_name = '{campaign_id}'
                    AND segments.date >= '{date_start}'
                    AND segments.date <= '{date_end}'
            """
            
            response = await self._make_request(
                "POST",
                f"customers/{customer_id}/googleAds:search",
                json_data={"query": query}
            )
            
            # Aggregate metrics
            total_impressions = 0
            total_clicks = 0
            total_conversions = 0
            total_cost = 0
            
            for result in response.get("results", []):
                metrics_data = result.get("metrics", {})
                total_impressions += metrics_data.get("impressions", 0)
                total_clicks += metrics_data.get("clicks", 0)
                total_conversions += metrics_data.get("conversions", 0)
                total_cost += metrics_data.get("costMicros", 0)
            
            return CampaignMetrics(
                campaign_id=campaign_id,
                impressions=total_impressions,
                clicks=total_clicks,
                conversions=int(total_conversions),
                spend=Decimal(total_cost) / 1_000_000,
                cpc=Decimal(total_cost / total_clicks) / 1_000_000 if total_clicks > 0 else None,
                cpm=Decimal(total_cost / total_impressions * 1000) / 1_000_000 if total_impressions > 0 else None,
                ctr=float(total_clicks / total_impressions * 100) if total_impressions > 0 else None,
                date_start=date_start,
                date_end=date_end
            )
            
        except Exception as e:
            logger.error(f"Error fetching Google Ads campaign metrics: {e}")
            raise
    
    async def pause_campaign(self, campaign_id: str) -> bool:
        """Pause a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.PAUSED})
            return True
        except Exception as e:
            logger.error(f"Error pausing Google Ads campaign: {e}")
            return False
    
    async def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.ACTIVE})
            return True
        except Exception as e:
            logger.error(f"Error resuming Google Ads campaign: {e}")
            return False
    
    async def delete_campaign(self, campaign_id: str) -> bool:
        """Delete (remove) a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.DELETED})
            return True
        except Exception as e:
            logger.error(f"Error deleting Google Ads campaign: {e}")
            return False
    
    # Helper methods
    def _map_status_to_google(self, status: CampaignStatus) -> str:
        """Map internal status to Google Ads status"""
        status_map = {
            CampaignStatus.ACTIVE: "ENABLED",
            CampaignStatus.PAUSED: "PAUSED",
            CampaignStatus.DELETED: "REMOVED",
            CampaignStatus.DRAFT: "PAUSED"
        }
        return status_map.get(status, "PAUSED")
    
    def _map_status_from_google(self, google_status: str) -> CampaignStatus:
        """Map Google Ads status to internal status"""
        status_map = {
            "ENABLED": CampaignStatus.ACTIVE,
            "PAUSED": CampaignStatus.PAUSED,
            "REMOVED": CampaignStatus.DELETED
        }
        return status_map.get(google_status, CampaignStatus.DRAFT)
    
    def _map_channel_to_objective(self, channel_type: str) -> CampaignObjective:
        """Map Google Ads channel type to internal objective"""
        channel_map = {
            "SEARCH": CampaignObjective.CONVERSIONS,
            "DISPLAY": CampaignObjective.AWARENESS,
            "SHOPPING": CampaignObjective.CATALOG_SALES,
            "VIDEO": CampaignObjective.VIDEO_VIEWS,
            "APP": CampaignObjective.APP_INSTALLS
        }
        return channel_map.get(channel_type, CampaignObjective.TRAFFIC)