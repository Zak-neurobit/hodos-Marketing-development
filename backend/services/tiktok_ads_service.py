"""
TikTok Ads API Service
Complete integration with TikTok Marketing API for campaign management
"""

import os
import json
import hashlib
import time
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from urllib.parse import urlencode
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from backend.core.logging import logger
from backend.core.config import settings
from backend.models.platform_integration import PlatformIntegration
from backend.models.campaign import Campaign as CampaignModel
from backend.services.websocket_hooks import WebSocketHooks


class TikTokAdsService:
    """TikTok Ads API integration service"""
    
    BASE_URL = "https://business-api.tiktok.com/open_api/v1.3"
    AUTH_URL = "https://business-api.tiktok.com/open_api/v1.3/oauth2"
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.app_id = settings.TIKTOK_APP_ID
        self.app_secret = settings.TIKTOK_APP_SECRET
    
    def _generate_signature(self, params: Dict[str, Any], path: str) -> str:
        """Generate request signature for TikTok API"""
        # Sort parameters
        sorted_params = sorted(params.items())
        
        # Build signature string
        sig_str = ""
        for key, value in sorted_params:
            if value is not None:
                sig_str += f"{key}{value}"
        
        # Add path and secret
        sig_str = path + sig_str + self.app_secret
        
        # Generate SHA256 hash
        return hashlib.sha256(sig_str.encode()).hexdigest()
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        access_token: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make authenticated request to TikTok API"""
        
        url = f"{self.BASE_URL}{endpoint}"
        
        headers = {
            "Access-Token": access_token,
            "Content-Type": "application/json"
        }
        
        # Add timestamp
        timestamp = str(int(time.time()))
        
        # Prepare request data
        request_params = params or {}
        request_params["timestamp"] = timestamp
        request_params["app_id"] = self.app_id
        
        # Generate signature
        signature = self._generate_signature(request_params, endpoint)
        request_params["sign"] = signature
        
        async with httpx.AsyncClient() as client:
            if method == "GET":
                response = await client.get(url, headers=headers, params=request_params)
            elif method == "POST":
                response = await client.post(url, headers=headers, params=request_params, json=data)
            elif method == "PUT":
                response = await client.put(url, headers=headers, params=request_params, json=data)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response_data = response.json()
            
            if response_data.get("code") != 0:
                error_msg = response_data.get("message", "Unknown error")
                logger.error(f"TikTok API error: {error_msg}")
                raise Exception(f"TikTok API error: {error_msg}")
            
            return response_data.get("data", {})
    
    async def get_auth_url(self, redirect_uri: str, state: str) -> str:
        """Generate OAuth authorization URL"""
        params = {
            "app_id": self.app_id,
            "redirect_uri": redirect_uri,
            "state": state,
            "response_type": "code"
        }
        
        return f"{self.AUTH_URL}/authorize?" + urlencode(params)
    
    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for access token"""
        
        params = {
            "app_id": self.app_id,
            "app_secret": self.app_secret,
            "auth_code": code,
            "grant_type": "authorization_code"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.AUTH_URL}/access_token",
                json=params
            )
            
            data = response.json()
            
            if data.get("code") != 0:
                raise Exception(f"Failed to exchange code: {data.get('message')}")
            
            return data.get("data", {})
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token"""
        
        params = {
            "app_id": self.app_id,
            "app_secret": self.app_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.AUTH_URL}/access_token",
                json=params
            )
            
            data = response.json()
            
            if data.get("code") != 0:
                raise Exception(f"Failed to refresh token: {data.get('message')}")
            
            return data.get("data", {})
    
    async def get_advertiser_info(self, integration: PlatformIntegration) -> Dict[str, Any]:
        """Get advertiser account information"""
        
        return await self._make_request(
            "GET",
            "/advertiser/info",
            integration.access_token,
            params={"advertiser_id": integration.platform_account_id}
        )
    
    async def create_campaign(
        self,
        integration: PlatformIntegration,
        campaign: CampaignModel
    ) -> Dict[str, Any]:
        """Create TikTok campaign"""
        
        campaign_data = {
            "advertiser_id": integration.platform_account_id,
            "campaign_name": campaign.name,
            "objective_type": self._map_objective(campaign.objective),
            "budget": int(campaign.budget * 100),  # Convert to cents
            "budget_mode": "BUDGET_MODE_DAY" if campaign.budget_type == "daily" else "BUDGET_MODE_TOTAL",
            "operation_status": "ENABLE" if campaign.status == "active" else "DISABLE"
        }
        
        result = await self._make_request(
            "POST",
            "/campaign/create",
            integration.access_token,
            data=campaign_data
        )
        
        # Update campaign with TikTok ID
        campaign.platform_campaign_id = result.get("campaign_id")
        await self.db.commit()
        
        # Send WebSocket update
        await WebSocketHooks.campaign_created(
            workspace_id=str(campaign.workspace_id),
            campaign={
                "id": str(campaign.id),
                "name": campaign.name,
                "platform": "tiktok",
                "platform_id": result.get("campaign_id")
            }
        )
        
        return result
    
    async def create_ad_group(
        self,
        integration: PlatformIntegration,
        campaign_id: str,
        ad_group_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create ad group (ad set in TikTok)"""
        
        data = {
            "advertiser_id": integration.platform_account_id,
            "campaign_id": campaign_id,
            "adgroup_name": ad_group_data["name"],
            "placement_type": "PLACEMENT_TYPE_AUTOMATIC",
            "location_ids": ad_group_data.get("location_ids", []),
            "gender": ad_group_data.get("gender", "GENDER_UNLIMITED"),
            "age_groups": ad_group_data.get("age_groups", []),
            "budget": int(ad_group_data.get("budget", 5000) * 100),  # Convert to cents
            "budget_mode": "BUDGET_MODE_DAY",
            "schedule_type": "SCHEDULE_START_END",
            "start_time": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "billing_event": "CPC",  # Cost per click
            "bid": int(ad_group_data.get("bid", 100)),  # Bid in cents
            "conversion_bid": int(ad_group_data.get("conversion_bid", 500)),
            "deep_bid_type": "DEEP_BID_MIN"
        }
        
        # Add interests if provided
        if "interests" in ad_group_data:
            data["interest_category_ids"] = ad_group_data["interests"]
        
        # Add behaviors if provided
        if "behaviors" in ad_group_data:
            data["behavior_ids"] = ad_group_data["behaviors"]
        
        return await self._make_request(
            "POST",
            "/adgroup/create",
            integration.access_token,
            data=data
        )
    
    async def create_ad(
        self,
        integration: PlatformIntegration,
        ad_group_id: str,
        ad_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create ad creative"""
        
        # Upload video/image first
        creative_id = await self._upload_creative(
            integration,
            ad_data.get("media_url"),
            ad_data.get("media_type", "video")
        )
        
        data = {
            "advertiser_id": integration.platform_account_id,
            "adgroup_id": ad_group_id,
            "creatives": [{
                "creative_id": creative_id,
                "ad_format": "SINGLE_VIDEO" if ad_data.get("media_type") == "video" else "SINGLE_IMAGE",
                "ad_name": ad_data["name"],
                "ad_text": ad_data["text"],
                "landing_page_url": ad_data["landing_page_url"],
                "call_to_action": ad_data.get("call_to_action", "LEARN_MORE"),
                "display_name": ad_data.get("display_name", "Brand"),
                "profile_image": ad_data.get("profile_image_url")
            }]
        }
        
        return await self._make_request(
            "POST",
            "/ad/create",
            integration.access_token,
            data=data
        )
    
    async def _upload_creative(
        self,
        integration: PlatformIntegration,
        media_url: str,
        media_type: str
    ) -> str:
        """Upload video or image creative to TikTok"""
        
        # Get upload URL
        upload_data = await self._make_request(
            "POST",
            f"/{media_type}/upload",
            integration.access_token,
            data={
                "advertiser_id": integration.platform_account_id,
                "upload_type": "UPLOAD_BY_URL",
                f"{media_type}_url": media_url
            }
        )
        
        return upload_data.get(f"{media_type}_id")
    
    async def get_campaign_metrics(
        self,
        integration: PlatformIntegration,
        campaign_id: str,
        date_start: datetime,
        date_end: datetime
    ) -> Dict[str, Any]:
        """Get campaign performance metrics"""
        
        params = {
            "advertiser_id": integration.platform_account_id,
            "filtering": json.dumps({
                "campaign_ids": [campaign_id]
            }),
            "start_date": date_start.strftime("%Y-%m-%d"),
            "end_date": date_end.strftime("%Y-%m-%d"),
            "metrics": [
                "spend", "impressions", "clicks", "ctr", "cpc",
                "conversions", "cost_per_conversion", "conversion_rate",
                "video_play_actions", "video_watched_2s", "video_watched_6s",
                "video_views_p25", "video_views_p50", "video_views_p75", "video_views_p100",
                "engagements", "likes", "comments", "shares"
            ],
            "group_by": ["STAT_GROUP_BY_FIELD_ID", "STAT_GROUP_BY_FIELD_STAT_TIME_DAY"],
            "page": 1,
            "page_size": 100
        }
        
        result = await self._make_request(
            "GET",
            "/report/integrated/get",
            integration.access_token,
            params=params
        )
        
        # Process and format metrics
        metrics = self._process_metrics(result.get("list", []))
        
        # Send real-time update
        if metrics:
            await WebSocketHooks.campaign_metrics_updated(
                workspace_id=str(integration.workspace_id),
                campaign_id=campaign_id,
                metrics=metrics
            )
        
        return metrics
    
    async def update_campaign_status(
        self,
        integration: PlatformIntegration,
        campaign_id: str,
        status: str
    ) -> Dict[str, Any]:
        """Update campaign status (pause/resume)"""
        
        tiktok_status = "ENABLE" if status == "active" else "DISABLE"
        
        result = await self._make_request(
            "POST",
            "/campaign/update/status",
            integration.access_token,
            data={
                "advertiser_id": integration.platform_account_id,
                "campaign_ids": [campaign_id],
                "operation_status": tiktok_status
            }
        )
        
        # Update local campaign
        campaign = await self.db.execute(
            select(CampaignModel).where(
                CampaignModel.platform_campaign_id == campaign_id
            )
        )
        campaign = campaign.scalar_one_or_none()
        
        if campaign:
            old_status = campaign.status
            campaign.status = status
            await self.db.commit()
            
            # Send WebSocket update
            await WebSocketHooks.campaign_status_changed(
                workspace_id=str(campaign.workspace_id),
                campaign_id=str(campaign.id),
                old_status=old_status,
                new_status=status
            )
        
        return result
    
    async def update_campaign_budget(
        self,
        integration: PlatformIntegration,
        campaign_id: str,
        budget: float,
        budget_mode: str = "daily"
    ) -> Dict[str, Any]:
        """Update campaign budget"""
        
        tiktok_budget_mode = "BUDGET_MODE_DAY" if budget_mode == "daily" else "BUDGET_MODE_TOTAL"
        
        return await self._make_request(
            "POST",
            "/campaign/update",
            integration.access_token,
            data={
                "advertiser_id": integration.platform_account_id,
                "campaign_id": campaign_id,
                "budget": int(budget * 100),  # Convert to cents
                "budget_mode": tiktok_budget_mode
            }
        )
    
    async def get_audience_insights(
        self,
        integration: PlatformIntegration,
        countries: List[str],
        objective: str
    ) -> Dict[str, Any]:
        """Get audience insights and recommendations"""
        
        params = {
            "advertiser_id": integration.platform_account_id,
            "countries": countries,
            "objective_type": self._map_objective(objective)
        }
        
        return await self._make_request(
            "GET",
            "/audience/insight",
            integration.access_token,
            params=params
        )
    
    async def get_interest_categories(
        self,
        integration: PlatformIntegration,
        language: str = "en"
    ) -> List[Dict[str, Any]]:
        """Get available interest categories for targeting"""
        
        result = await self._make_request(
            "GET",
            "/tool/interest_category",
            integration.access_token,
            params={
                "advertiser_id": integration.platform_account_id,
                "language": language
            }
        )
        
        return result.get("interest_categories", [])
    
    async def get_behaviors(
        self,
        integration: PlatformIntegration
    ) -> List[Dict[str, Any]]:
        """Get available behaviors for targeting"""
        
        result = await self._make_request(
            "GET",
            "/tool/behavior",
            integration.access_token,
            params={
                "advertiser_id": integration.platform_account_id
            }
        )
        
        return result.get("behaviors", [])
    
    async def create_pixel(
        self,
        integration: PlatformIntegration,
        pixel_name: str
    ) -> Dict[str, Any]:
        """Create TikTok pixel for conversion tracking"""
        
        return await self._make_request(
            "POST",
            "/pixel/create",
            integration.access_token,
            data={
                "advertiser_id": integration.platform_account_id,
                "pixel_name": pixel_name
            }
        )
    
    async def get_creative_insights(
        self,
        integration: PlatformIntegration,
        creative_ids: List[str]
    ) -> Dict[str, Any]:
        """Get creative performance insights"""
        
        params = {
            "advertiser_id": integration.platform_account_id,
            "filtering": json.dumps({
                "creative_ids": creative_ids
            }),
            "metrics": [
                "impressions", "clicks", "ctr", "video_play_actions",
                "video_views_p25", "video_views_p50", "video_views_p75", "video_views_p100",
                "engagements", "likes", "comments", "shares", "follows"
            ]
        }
        
        return await self._make_request(
            "GET",
            "/creative/report/get",
            integration.access_token,
            params=params
        )
    
    def _map_objective(self, objective: str) -> str:
        """Map internal objective to TikTok objective"""
        mapping = {
            "awareness": "REACH",
            "traffic": "TRAFFIC",
            "engagement": "VIDEO_VIEWS",
            "leads": "LEAD_GENERATION",
            "sales": "CONVERSIONS",
            "app_installs": "APP_INSTALLS"
        }
        
        return mapping.get(objective, "TRAFFIC")
    
    def _process_metrics(self, raw_metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Process raw metrics from TikTok API"""
        
        if not raw_metrics:
            return {}
        
        # Aggregate metrics
        totals = {
            "impressions": 0,
            "clicks": 0,
            "spend": 0.0,
            "conversions": 0,
            "video_plays": 0,
            "engagements": 0,
            "likes": 0,
            "comments": 0,
            "shares": 0
        }
        
        for metric in raw_metrics:
            m = metric.get("metrics", {})
            totals["impressions"] += int(m.get("impressions", 0))
            totals["clicks"] += int(m.get("clicks", 0))
            totals["spend"] += float(m.get("spend", 0))
            totals["conversions"] += int(m.get("conversions", 0))
            totals["video_plays"] += int(m.get("video_play_actions", 0))
            totals["engagements"] += int(m.get("engagements", 0))
            totals["likes"] += int(m.get("likes", 0))
            totals["comments"] += int(m.get("comments", 0))
            totals["shares"] += int(m.get("shares", 0))
        
        # Calculate rates
        ctr = (totals["clicks"] / totals["impressions"] * 100) if totals["impressions"] > 0 else 0
        cpc = (totals["spend"] / totals["clicks"]) if totals["clicks"] > 0 else 0
        cpm = (totals["spend"] / totals["impressions"] * 1000) if totals["impressions"] > 0 else 0
        cvr = (totals["conversions"] / totals["clicks"] * 100) if totals["clicks"] > 0 else 0
        
        return {
            **totals,
            "ctr": round(ctr, 2),
            "cpc": round(cpc, 2),
            "cpm": round(cpm, 2),
            "cvr": round(cvr, 2),
            "engagement_rate": round((totals["engagements"] / totals["impressions"] * 100), 2) if totals["impressions"] > 0 else 0
        }
    
    async def handle_webhook(
        self,
        event_type: str,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Handle TikTok webhook events"""
        
        logger.info(f"TikTok webhook: {event_type}", extra={"data": data})
        
        # Process different event types
        if event_type == "campaign.updated":
            await self._handle_campaign_update(data)
        elif event_type == "ad.reviewed":
            await self._handle_ad_review(data)
        elif event_type == "pixel.fired":
            await self._handle_conversion(data)
        
        return {"status": "processed"}
    
    async def _handle_campaign_update(self, data: Dict[str, Any]):
        """Handle campaign update webhook"""
        campaign_id = data.get("campaign_id")
        
        # Find local campaign
        campaign = await self.db.execute(
            select(CampaignModel).where(
                CampaignModel.platform_campaign_id == campaign_id
            )
        )
        campaign = campaign.scalar_one_or_none()
        
        if campaign:
            # Send alert if needed
            if data.get("status") == "OUT_OF_BUDGET":
                await WebSocketHooks.campaign_alert(
                    workspace_id=str(campaign.workspace_id),
                    campaign_id=str(campaign.id),
                    alert_type="budget_exhausted",
                    severity="high",
                    title="Campaign Out of Budget",
                    message=f"Your TikTok campaign '{campaign.name}' has exhausted its budget"
                )
    
    async def _handle_ad_review(self, data: Dict[str, Any]):
        """Handle ad review webhook"""
        ad_id = data.get("ad_id")
        status = data.get("status")
        
        if status == "REJECTED":
            # Send notification about ad rejection
            logger.warning(f"TikTok ad rejected: {ad_id}", extra={"reason": data.get("reason")})
    
    async def _handle_conversion(self, data: Dict[str, Any]):
        """Handle conversion event webhook"""
        campaign_id = data.get("campaign_id")
        conversion_value = data.get("value", 0)
        
        # Find campaign
        campaign = await self.db.execute(
            select(CampaignModel).where(
                CampaignModel.platform_campaign_id == campaign_id
            )
        )
        campaign = campaign.scalar_one_or_none()
        
        if campaign:
            # Send real-time conversion event
            await WebSocketHooks.conversion_event(
                workspace_id=str(campaign.workspace_id),
                campaign_id=str(campaign.id),
                conversion_type="purchase",
                value=conversion_value,
                details=data
            )


# Export
__all__ = ['TikTokAdsService']