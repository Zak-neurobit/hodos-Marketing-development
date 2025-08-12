"""
Facebook Ads API integration service
"""

import aiohttp
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from decimal import Decimal
import hashlib
import hmac

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.config_secure import settings
from core.cache import cache, cached
from models.platform_integration import PlatformIntegration, AdAccount, SyncLog
from models.campaign import Campaign, CampaignStatus
from services.platform_connectors.base import (
    Campaign as CampaignModel,
    AdSet,
    Ad,
    CampaignMetrics,
    TargetingSpec
)


class FacebookAdsService:
    """Facebook Marketing API integration"""
    
    BASE_URL = "https://graph.facebook.com/v18.0"
    
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        access_token: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make authenticated request to Facebook API"""
        
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        url = f"{self.BASE_URL}{endpoint}"
        
        async with self.session.request(
            method,
            url,
            headers=headers,
            params=params,
            json=data
        ) as response:
            result = await response.json()
            
            if response.status != 200:
                error = result.get("error", {})
                raise Exception(f"Facebook API error: {error.get('message', 'Unknown error')}")
            
            return result
    
    async def verify_webhook(self, token: str, mode: str, challenge: str) -> str:
        """Verify Facebook webhook subscription"""
        
        if mode == "subscribe" and token == settings.FACEBOOK_WEBHOOK_TOKEN:
            return challenge
        raise ValueError("Invalid verification token")
    
    async def handle_webhook(
        self,
        db: AsyncSession,
        signature: str,
        payload: bytes
    ) -> Dict[str, Any]:
        """Process Facebook webhook events"""
        
        # Verify signature
        expected_sig = hmac.new(
            settings.FACEBOOK_APP_SECRET.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        if not hmac.compare_digest(f"sha256={expected_sig}", signature):
            raise ValueError("Invalid webhook signature")
        
        # Parse payload
        import json
        data = json.loads(payload)
        
        # Process entries
        for entry in data.get("entry", []):
            await self._process_webhook_entry(db, entry)
        
        return {"status": "success"}
    
    async def get_ad_accounts(
        self,
        integration: PlatformIntegration
    ) -> List[AdAccount]:
        """Get all ad accounts for integration"""
        
        # Get user's ad accounts
        result = await self._make_request(
            "GET",
            "/me/adaccounts",
            integration.access_token,
            params={
                "fields": "id,name,currency,timezone_id,spend_cap,amount_spent,balance"
            }
        )
        
        accounts = []
        for account_data in result.get("data", []):
            # Create or update ad account
            ad_account = AdAccount(
                integration_id=integration.id,
                platform="facebook",
                platform_account_id=account_data["id"],
                name=account_data["name"],
                currency=account_data["currency"],
                timezone=account_data.get("timezone_id", "UTC"),
                account_data={
                    "spend_cap": account_data.get("spend_cap"),
                    "amount_spent": account_data.get("amount_spent"),
                    "balance": account_data.get("balance")
                }
            )
            accounts.append(ad_account)
        
        return accounts
    
    async def create_campaign(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        campaign: CampaignModel
    ) -> Dict[str, Any]:
        """Create Facebook campaign"""
        
        # Map our objective to Facebook objective
        objective_map = {
            "conversions": "OUTCOME_SALES",
            "traffic": "OUTCOME_TRAFFIC",
            "awareness": "OUTCOME_AWARENESS",
            "engagement": "OUTCOME_ENGAGEMENT",
            "app_installs": "OUTCOME_APP_PROMOTION",
            "lead_generation": "OUTCOME_LEADS"
        }
        
        # Create campaign
        campaign_data = {
            "name": campaign.name,
            "objective": objective_map.get(campaign.objective, "OUTCOME_TRAFFIC"),
            "status": "PAUSED" if campaign.status == CampaignStatus.DRAFT else "ACTIVE",
            "special_ad_categories": [],  # Required field
        }
        
        if campaign.budget_daily:
            campaign_data["daily_budget"] = int(campaign.budget_daily * 100)  # Convert to cents
        elif campaign.budget_lifetime:
            campaign_data["lifetime_budget"] = int(campaign.budget_lifetime * 100)
        
        result = await self._make_request(
            "POST",
            f"/{ad_account_id}/campaigns",
            integration.access_token,
            data=campaign_data
        )
        
        return result
    
    async def create_adset(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        adset: AdSet
    ) -> Dict[str, Any]:
        """Create Facebook ad set"""
        
        # Build targeting
        targeting = {
            "age_min": adset.targeting.age_min,
            "age_max": adset.targeting.age_max,
            "genders": self._map_genders(adset.targeting.genders),
            "geo_locations": {
                "countries": [],
                "cities": [],
                "regions": []
            },
            "interests": [],
            "behaviors": []
        }
        
        # Process locations
        for location in adset.targeting.locations:
            if location.get("type") == "country":
                targeting["geo_locations"]["countries"].append(location["code"])
        
        # Process interests
        for interest in adset.targeting.interests:
            targeting["interests"].append({"id": interest["id"], "name": interest["name"]})
        
        # Create ad set
        adset_data = {
            "name": adset.name,
            "campaign_id": adset.campaign_id,
            "status": "PAUSED" if adset.status == CampaignStatus.DRAFT else "ACTIVE",
            "targeting": targeting,
            "optimization_goal": self._map_optimization_goal(adset.optimization_goal),
            "billing_event": adset.billing_event.upper(),
            "bid_strategy": "LOWEST_COST_WITHOUT_CAP"
        }
        
        if adset.budget_daily:
            adset_data["daily_budget"] = int(adset.budget_daily * 100)
        
        if adset.start_time:
            adset_data["start_time"] = adset.start_time.isoformat()
        
        if adset.end_time:
            adset_data["end_time"] = adset.end_time.isoformat()
        
        result = await self._make_request(
            "POST",
            f"/{ad_account_id}/adsets",
            integration.access_token,
            data=adset_data
        )
        
        return result
    
    async def create_ad(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        ad: Ad
    ) -> Dict[str, Any]:
        """Create Facebook ad"""
        
        # First create the creative
        creative_data = {
            "name": ad.creative.name,
            "object_story_spec": {
                "page_id": integration.platform_data.get("page_id"),  # Required
                "link_data": {
                    "message": ad.creative.body,
                    "link": ad.creative.link_url,
                    "name": ad.creative.title,
                    "call_to_action": {
                        "type": self._map_cta(ad.creative.call_to_action)
                    }
                }
            }
        }
        
        if ad.creative.image_url:
            # Upload image first
            image_hash = await self._upload_image(
                integration,
                ad_account_id,
                ad.creative.image_url
            )
            creative_data["object_story_spec"]["link_data"]["image_hash"] = image_hash
        
        # Create creative
        creative_result = await self._make_request(
            "POST",
            f"/{ad_account_id}/adcreatives",
            integration.access_token,
            data=creative_data
        )
        
        # Create ad
        ad_data = {
            "name": ad.name,
            "adset_id": ad.adset_id,
            "creative": {"creative_id": creative_result["id"]},
            "status": "PAUSED" if ad.status == CampaignStatus.DRAFT else "ACTIVE"
        }
        
        result = await self._make_request(
            "POST",
            f"/{ad_account_id}/ads",
            integration.access_token,
            data=ad_data
        )
        
        return result
    
    async def get_campaign_insights(
        self,
        integration: PlatformIntegration,
        campaign_id: str,
        date_start: datetime,
        date_end: datetime
    ) -> CampaignMetrics:
        """Get campaign performance metrics"""
        
        # Request insights
        params = {
            "fields": "impressions,clicks,spend,conversions,ctr,cpm,cpp,cpc",
            "time_range": {
                "since": date_start.strftime("%Y-%m-%d"),
                "until": date_end.strftime("%Y-%m-%d")
            },
            "level": "campaign"
        }
        
        result = await self._make_request(
            "GET",
            f"/{campaign_id}/insights",
            integration.access_token,
            params=params
        )
        
        # Parse metrics
        data = result.get("data", [{}])[0]
        
        metrics = CampaignMetrics(
            campaign_id=campaign_id,
            impressions=int(data.get("impressions", 0)),
            clicks=int(data.get("clicks", 0)),
            conversions=int(data.get("conversions", 0)),
            spend=Decimal(data.get("spend", "0")),
            cpc=Decimal(data.get("cpc", "0")) if data.get("cpc") else None,
            cpm=Decimal(data.get("cpm", "0")) if data.get("cpm") else None,
            ctr=float(data.get("ctr", 0)) if data.get("ctr") else None,
            date_start=date_start.date(),
            date_end=date_end.date()
        )
        
        # Calculate additional metrics
        if metrics.clicks > 0 and metrics.conversions > 0:
            metrics.conversion_rate = (metrics.conversions / metrics.clicks) * 100
        
        return metrics
    
    async def sync_campaigns(
        self,
        db: AsyncSession,
        integration: PlatformIntegration
    ) -> SyncLog:
        """Sync all campaigns from Facebook"""
        
        sync_log = SyncLog(
            integration_id=integration.id,
            sync_type="campaigns",
            status="started"
        )
        db.add(sync_log)
        await db.commit()
        
        try:
            # Get all ad accounts
            ad_accounts = await db.execute(
                select(AdAccount).where(
                    AdAccount.integration_id == integration.id,
                    AdAccount.is_active == True
                )
            )
            
            records_synced = 0
            records_failed = 0
            
            for ad_account in ad_accounts.scalars():
                try:
                    # Get campaigns
                    result = await self._make_request(
                        "GET",
                        f"/{ad_account.platform_account_id}/campaigns",
                        integration.access_token,
                        params={
                            "fields": "id,name,status,objective,daily_budget,lifetime_budget,created_time,updated_time"
                        }
                    )
                    
                    for campaign_data in result.get("data", []):
                        # Update or create campaign
                        await self._sync_campaign(db, ad_account, campaign_data)
                        records_synced += 1
                        
                except Exception as e:
                    records_failed += 1
                    sync_log.error_message = str(e)
            
            # Update sync log
            sync_log.status = "completed"
            sync_log.completed_at = datetime.utcnow()
            sync_log.records_synced = records_synced
            sync_log.records_failed = records_failed
            
            # Update integration sync time
            integration.last_sync_at = datetime.utcnow()
            
        except Exception as e:
            sync_log.status = "failed"
            sync_log.error_message = str(e)
            sync_log.completed_at = datetime.utcnow()
        
        await db.commit()
        return sync_log
    
    async def _upload_image(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        image_url: str
    ) -> str:
        """Upload image to Facebook and return hash"""
        
        # Download image
        async with self.session.get(image_url) as response:
            image_data = await response.read()
        
        # Upload to Facebook
        data = aiohttp.FormData()
        data.add_field("bytes", image_data)
        
        result = await self._make_request(
            "POST",
            f"/{ad_account_id}/adimages",
            integration.access_token,
            data=data
        )
        
        # Return image hash
        images = result.get("images", {})
        return list(images.values())[0]["hash"]
    
    def _map_genders(self, genders: Optional[List[str]]) -> List[int]:
        """Map gender strings to Facebook gender codes"""
        if not genders:
            return []
        
        gender_map = {
            "male": 1,
            "female": 2
        }
        
        return [gender_map.get(g.lower(), 0) for g in genders if g.lower() in gender_map]
    
    def _map_optimization_goal(self, goal: str) -> str:
        """Map optimization goal to Facebook goal"""
        goal_map = {
            "conversions": "OFFSITE_CONVERSIONS",
            "link_clicks": "LINK_CLICKS",
            "impressions": "IMPRESSIONS",
            "reach": "REACH",
            "engagement": "POST_ENGAGEMENT",
            "video_views": "THRUPLAY"
        }
        
        return goal_map.get(goal, "LINK_CLICKS")
    
    def _map_cta(self, cta: Optional[str]) -> str:
        """Map CTA to Facebook CTA type"""
        if not cta:
            return "LEARN_MORE"
        
        cta_map = {
            "shop_now": "SHOP_NOW",
            "learn_more": "LEARN_MORE",
            "sign_up": "SIGN_UP",
            "download": "DOWNLOAD",
            "get_offer": "GET_OFFER",
            "book_now": "BOOK_TRAVEL",
            "contact_us": "CONTACT_US"
        }
        
        return cta_map.get(cta.lower(), "LEARN_MORE")
    
    async def _sync_campaign(
        self,
        db: AsyncSession,
        ad_account: AdAccount,
        campaign_data: Dict[str, Any]
    ):
        """Sync individual campaign"""
        
        # Find existing campaign
        result = await db.execute(
            select(Campaign).where(
                Campaign.platform_campaign_id == campaign_data["id"]
            )
        )
        campaign = result.scalar_one_or_none()
        
        if not campaign:
            # Create new campaign
            campaign = Campaign(
                workspace_id=ad_account.integration.workspace_id,
                platform="facebook",
                platform_campaign_id=campaign_data["id"],
                ad_account_id=ad_account.id
            )
            db.add(campaign)
        
        # Update campaign data
        campaign.name = campaign_data["name"]
        campaign.status = self._map_campaign_status(campaign_data["status"])
        campaign.objective = self._map_objective(campaign_data.get("objective"))
        
        if campaign_data.get("daily_budget"):
            campaign.budget = Decimal(campaign_data["daily_budget"]) / 100
        elif campaign_data.get("lifetime_budget"):
            campaign.budget = Decimal(campaign_data["lifetime_budget"]) / 100
        
        await db.commit()
    
    def _map_campaign_status(self, fb_status: str) -> CampaignStatus:
        """Map Facebook status to our status"""
        status_map = {
            "ACTIVE": CampaignStatus.ACTIVE,
            "PAUSED": CampaignStatus.PAUSED,
            "DELETED": CampaignStatus.DELETED,
            "ARCHIVED": CampaignStatus.ARCHIVED
        }
        
        return status_map.get(fb_status, CampaignStatus.DRAFT)
    
    def _map_objective(self, fb_objective: str) -> str:
        """Map Facebook objective to our objective"""
        objective_map = {
            "OUTCOME_SALES": "conversions",
            "OUTCOME_TRAFFIC": "traffic",
            "OUTCOME_AWARENESS": "awareness",
            "OUTCOME_ENGAGEMENT": "engagement",
            "OUTCOME_APP_PROMOTION": "app_installs",
            "OUTCOME_LEADS": "lead_generation"
        }
        
        return objective_map.get(fb_objective, "traffic")
    
    async def _process_webhook_entry(self, db: AsyncSession, entry: Dict[str, Any]):
        """Process webhook entry"""
        
        # Handle different change types
        for change in entry.get("changes", []):
            field = change.get("field")
            value = change.get("value")
            
            if field == "ads_insights":
                # Update campaign metrics
                await self._update_campaign_metrics(db, value)
            
            elif field == "campaigns":
                # Update campaign status
                await self._update_campaign_status(db, value)
    
    @cached(ttl=300, key_prefix="fb_insights")
    async def get_account_insights(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        date_range: int = 7
    ) -> Dict[str, Any]:
        """Get account-level insights with caching"""
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=date_range)
        
        params = {
            "fields": "spend,impressions,clicks,conversions,ctr,cpm",
            "time_range": {
                "since": start_date.strftime("%Y-%m-%d"),
                "until": end_date.strftime("%Y-%m-%d")
            }
        }
        
        result = await self._make_request(
            "GET",
            f"/{ad_account_id}/insights",
            integration.access_token,
            params=params
        )
        
        return result.get("data", [{}])[0]


# Global instance
facebook_ads_service = FacebookAdsService()