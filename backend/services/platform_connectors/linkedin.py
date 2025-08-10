"""
LinkedIn Ads API Connector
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


class LinkedInConnector(PlatformConnector):
    """LinkedIn Ads API connector"""
    
    API_VERSION = "v2"
    BASE_URL = "https://api.linkedin.com"
    
    # Map internal objectives to LinkedIn objectives
    OBJECTIVE_MAPPING = {
        CampaignObjective.CONVERSIONS: "WEBSITE_CONVERSIONS",
        CampaignObjective.TRAFFIC: "WEBSITE_VISIT",
        CampaignObjective.AWARENESS: "BRAND_AWARENESS",
        CampaignObjective.ENGAGEMENT: "ENGAGEMENT",
        CampaignObjective.LEAD_GENERATION: "LEAD_GENERATION",
        CampaignObjective.VIDEO_VIEWS: "VIDEO_VIEWS",
        CampaignObjective.APP_INSTALLS: "WEBSITE_VISIT"  # LinkedIn doesn't have specific app objective
    }
    
    def initialize(self):
        """Initialize LinkedIn connection"""
        self.access_token = self.config.get("access_token")
        self.client_id = self.config.get("client_id")
        self.client_secret = self.config.get("client_secret")
        
        if not self.access_token:
            raise ValueError("LinkedIn access token is required")
        
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
        }
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request to LinkedIn"""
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
                logger.error(f"LinkedIn API error: {error_data}")
                raise Exception(f"LinkedIn API error: {error_data.get('message', 'Unknown error')}")
            
            return response.json()
    
    async def get_accounts(self) -> List[AdAccount]:
        """Get list of ad accounts"""
        try:
            # Get user's ad accounts
            response = await self._make_request(
                "GET",
                "adAccountsV2",
                params={
                    "q": "search",
                    "search.type.values[0]": "BUSINESS",
                    "fields": "id,name,currency,status,totalBudget"
                }
            )
            
            accounts = []
            for acc_data in response.get("elements", []):
                account = AdAccount(
                    id=str(acc_data["id"]),
                    name=acc_data.get("name", "LinkedIn Ad Account"),
                    currency=acc_data.get("currency", "USD"),
                    timezone="UTC",  # LinkedIn uses UTC
                    status=acc_data.get("status", "ACTIVE")
                )
                accounts.append(account)
            
            return accounts
            
        except Exception as e:
            logger.error(f"Error fetching LinkedIn ad accounts: {e}")
            raise
    
    async def create_campaign(self, account_id: str, campaign: Campaign) -> Campaign:
        """Create a new campaign group (LinkedIn's campaign container)"""
        try:
            # Create campaign group first
            campaign_group_data = {
                "account": f"urn:li:sponsoredAccount:{account_id}",
                "name": campaign.name,
                "status": self._map_status_to_linkedin(campaign.status),
                "runSchedule": {
                    "start": int(campaign.start_time.timestamp() * 1000) if campaign.start_time else None,
                    "end": int(campaign.end_time.timestamp() * 1000) if campaign.end_time else None
                }
            }
            
            # Add budget
            if campaign.budget_lifetime:
                campaign_group_data["totalBudget"] = {
                    "currencyCode": "USD",
                    "amount": str(campaign.budget_lifetime)
                }
            
            group_response = await self._make_request(
                "POST",
                "adCampaignGroupsV2",
                json_data=campaign_group_data
            )
            
            group_id = group_response.get("id")
            
            # Create actual campaign
            campaign_data = {
                "account": f"urn:li:sponsoredAccount:{account_id}",
                "campaignGroup": f"urn:li:sponsoredCampaignGroup:{group_id}",
                "name": f"{campaign.name} - Campaign",
                "type": "SPONSORED_UPDATES",
                "objectiveType": self.OBJECTIVE_MAPPING.get(campaign.objective, "WEBSITE_VISIT"),
                "status": self._map_status_to_linkedin(campaign.status),
                "costType": "CPC",
                "offsiteDeliveryEnabled": True
            }
            
            # Daily budget at campaign level
            if campaign.budget_daily:
                campaign_data["dailyBudget"] = {
                    "currencyCode": "USD",
                    "amount": str(campaign.budget_daily)
                }
            
            response = await self._make_request(
                "POST",
                "adCampaignsV2",
                json_data=campaign_data
            )
            
            campaign.id = str(response["id"])
            campaign.platform_data["account_id"] = account_id
            campaign.platform_data["campaign_group_id"] = group_id
            campaign.platform_data["linkedin_id"] = response["id"]
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error creating LinkedIn campaign: {e}")
            raise
    
    async def update_campaign(self, campaign_id: str, updates: Dict[str, Any]) -> Campaign:
        """Update an existing campaign"""
        try:
            update_data = {}
            
            if "name" in updates:
                update_data["name"] = updates["name"]
            
            if "status" in updates:
                update_data["status"] = self._map_status_to_linkedin(updates["status"])
            
            if "budget_daily" in updates:
                update_data["dailyBudget"] = {
                    "currencyCode": "USD",
                    "amount": str(updates["budget_daily"])
                }
            
            await self._make_request(
                "POST",
                f"adCampaignsV2/{campaign_id}",
                json_data=update_data
            )
            
            return await self.get_campaign(campaign_id)
            
        except Exception as e:
            logger.error(f"Error updating LinkedIn campaign: {e}")
            raise
    
    async def get_campaign(self, campaign_id: str) -> Campaign:
        """Get campaign details"""
        try:
            response = await self._make_request(
                "GET",
                f"adCampaignsV2/{campaign_id}",
                params={
                    "fields": "id,name,status,objectiveType,dailyBudget,campaignGroup"
                }
            )
            
            # Get campaign group for total budget
            group_id = response.get("campaignGroup", "").split(":")[-1]
            group_response = await self._make_request(
                "GET",
                f"adCampaignGroupsV2/{group_id}",
                params={"fields": "totalBudget"}
            )
            
            campaign = Campaign(
                id=str(response["id"]),
                name=response["name"],
                objective=self._map_objective(response.get("objectiveType")),
                status=self._map_status(response.get("status")),
                budget_daily=Decimal(response.get("dailyBudget", {}).get("amount", 0)),
                budget_lifetime=Decimal(group_response.get("totalBudget", {}).get("amount", 0))
            )
            
            return campaign
            
        except Exception as e:
            logger.error(f"Error fetching LinkedIn campaign: {e}")
            raise
    
    async def list_campaigns(self, account_id: str, status: Optional[CampaignStatus] = None) -> List[Campaign]:
        """List campaigns in an account"""
        try:
            params = {
                "q": "search",
                "search.account.values[0]": f"urn:li:sponsoredAccount:{account_id}",
                "fields": "id,name,status,objectiveType,dailyBudget"
            }
            
            if status:
                params["search.status.values[0]"] = self._map_status_to_linkedin(status)
            
            response = await self._make_request(
                "GET",
                "adCampaignsV2",
                params=params
            )
            
            campaigns = []
            for camp_data in response.get("elements", []):
                campaign = Campaign(
                    id=str(camp_data["id"]),
                    name=camp_data["name"],
                    objective=self._map_objective(camp_data.get("objectiveType")),
                    status=self._map_status(camp_data.get("status")),
                    budget_daily=Decimal(camp_data.get("dailyBudget", {}).get("amount", 0))
                )
                campaigns.append(campaign)
            
            return campaigns
            
        except Exception as e:
            logger.error(f"Error listing LinkedIn campaigns: {e}")
            raise
    
    async def create_adset(self, adset: AdSet) -> AdSet:
        """Create creative (LinkedIn's ad set equivalent)"""
        try:
            # LinkedIn combines targeting with campaigns, not separate ad sets
            # This creates a creative that can be used in ads
            creative_data = {
                "campaign": f"urn:li:sponsoredCampaign:{adset.campaign_id}",
                "status": self._map_status_to_linkedin(adset.status),
                "type": "SPONSORED_UPDATE_CREATIVE"
            }
            
            response = await self._make_request(
                "POST",
                "adCreativesV2",
                json_data=creative_data
            )
            
            adset.id = str(response["id"])
            return adset
            
        except Exception as e:
            logger.error(f"Error creating LinkedIn creative: {e}")
            raise
    
    async def update_adset(self, adset_id: str, updates: Dict[str, Any]) -> AdSet:
        """Update an existing creative"""
        # Similar to update_campaign
        pass
    
    async def create_ad(self, ad: Ad) -> Ad:
        """Create a new sponsored update"""
        try:
            # Create the actual ad creative content
            creative_data = {
                "campaign": f"urn:li:sponsoredCampaign:{ad.adset_id}",  # Using campaign ID
                "status": self._map_status_to_linkedin(ad.status),
                "type": "SPONSORED_STATUS_UPDATE",
                "variables": {
                    "data": {
                        "com.linkedin.ads.SponsoredUpdateCreativeVariables": {
                            "activity": None,  # Would need to create an activity/share first
                            "directSponsoredContent": True,
                            "share": {
                                "text": {
                                    "text": ad.creative.body
                                },
                                "content": {
                                    "contentEntities": [{
                                        "entityLocation": ad.creative.link_url,
                                        "thumbnails": [{
                                            "resolvedUrl": ad.creative.image_url
                                        }] if ad.creative.image_url else []
                                    }],
                                    "title": ad.creative.title,
                                    "description": ad.creative.body[:160]  # LinkedIn limit
                                }
                            }
                        }
                    }
                }
            }
            
            response = await self._make_request(
                "POST",
                "adCreativesV2",
                json_data=creative_data
            )
            
            ad.id = str(response["id"])
            return ad
            
        except Exception as e:
            logger.error(f"Error creating LinkedIn ad: {e}")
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
                metrics = [
                    "impressions",
                    "clicks",
                    "costInUsd",
                    "conversions",
                    "costPerClick",
                    "clickThroughRate"
                ]
            
            params = {
                "q": "analytics",
                "pivot": "CAMPAIGN",
                "timeGranularity": "DAILY",
                "campaigns[0]": f"urn:li:sponsoredCampaign:{campaign_id}",
                "dateRange.start.year": date_start.year,
                "dateRange.start.month": date_start.month,
                "dateRange.start.day": date_start.day,
                "dateRange.end.year": date_end.year,
                "dateRange.end.month": date_end.month,
                "dateRange.end.day": date_end.day,
                "fields": ",".join(metrics)
            }
            
            response = await self._make_request(
                "GET",
                "adAnalyticsV2",
                params=params
            )
            
            # Aggregate metrics
            total_impressions = 0
            total_clicks = 0
            total_cost = 0
            total_conversions = 0
            
            for element in response.get("elements", []):
                total_impressions += element.get("impressions", 0)
                total_clicks += element.get("clicks", 0)
                total_cost += element.get("costInUsd", 0)
                total_conversions += element.get("conversions", 0)
            
            return CampaignMetrics(
                campaign_id=campaign_id,
                impressions=total_impressions,
                clicks=total_clicks,
                conversions=total_conversions,
                spend=Decimal(str(total_cost)),
                cpc=Decimal(str(total_cost / total_clicks)) if total_clicks > 0 else None,
                cpm=Decimal(str(total_cost / total_impressions * 1000)) if total_impressions > 0 else None,
                ctr=float(total_clicks / total_impressions * 100) if total_impressions > 0 else None,
                date_start=date_start,
                date_end=date_end
            )
            
        except Exception as e:
            logger.error(f"Error fetching LinkedIn campaign metrics: {e}")
            raise
    
    async def pause_campaign(self, campaign_id: str) -> bool:
        """Pause a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.PAUSED})
            return True
        except Exception as e:
            logger.error(f"Error pausing LinkedIn campaign: {e}")
            return False
    
    async def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a campaign"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.ACTIVE})
            return True
        except Exception as e:
            logger.error(f"Error resuming LinkedIn campaign: {e}")
            return False
    
    async def delete_campaign(self, campaign_id: str) -> bool:
        """Archive a campaign (LinkedIn doesn't support deletion)"""
        try:
            await self.update_campaign(campaign_id, {"status": CampaignStatus.ARCHIVED})
            return True
        except Exception as e:
            logger.error(f"Error archiving LinkedIn campaign: {e}")
            return False
    
    # Helper methods
    def _map_status_to_linkedin(self, status: CampaignStatus) -> str:
        """Map internal status to LinkedIn status"""
        status_map = {
            CampaignStatus.ACTIVE: "ACTIVE",
            CampaignStatus.PAUSED: "PAUSED",
            CampaignStatus.ARCHIVED: "ARCHIVED",
            CampaignStatus.DRAFT: "DRAFT"
        }
        return status_map.get(status, "PAUSED")
    
    def _map_status(self, linkedin_status: str) -> CampaignStatus:
        """Map LinkedIn status to internal status"""
        status_map = {
            "ACTIVE": CampaignStatus.ACTIVE,
            "PAUSED": CampaignStatus.PAUSED,
            "ARCHIVED": CampaignStatus.ARCHIVED,
            "DRAFT": CampaignStatus.DRAFT
        }
        return status_map.get(linkedin_status, CampaignStatus.DRAFT)
    
    def _map_objective(self, linkedin_objective: str) -> CampaignObjective:
        """Map LinkedIn objective to internal objective"""
        objective_map = {
            "WEBSITE_CONVERSIONS": CampaignObjective.CONVERSIONS,
            "WEBSITE_VISIT": CampaignObjective.TRAFFIC,
            "BRAND_AWARENESS": CampaignObjective.AWARENESS,
            "ENGAGEMENT": CampaignObjective.ENGAGEMENT,
            "LEAD_GENERATION": CampaignObjective.LEAD_GENERATION,
            "VIDEO_VIEWS": CampaignObjective.VIDEO_VIEWS
        }
        return objective_map.get(linkedin_objective, CampaignObjective.TRAFFIC)