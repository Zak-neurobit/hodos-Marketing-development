"""
LinkedIn Ads API Service
Complete integration with LinkedIn Marketing API for B2B campaign management
"""

import os
import json
import base64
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


class LinkedInAdsService:
    """LinkedIn Ads API integration service"""
    
    BASE_URL = "https://api.linkedin.com/v2"
    AUTH_URL = "https://www.linkedin.com/oauth/v2"
    ADS_URL = "https://api.linkedin.com/rest"
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.client_id = settings.LINKEDIN_CLIENT_ID
        self.client_secret = settings.LINKEDIN_CLIENT_SECRET
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        access_token: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        use_rest_api: bool = False
    ) -> Dict[str, Any]:
        """Make authenticated request to LinkedIn API"""
        
        base_url = self.ADS_URL if use_rest_api else self.BASE_URL
        url = f"{base_url}{endpoint}"
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0" if use_rest_api else None,
            "LinkedIn-Version": "202401" if use_rest_api else None
        }
        
        # Remove None headers
        headers = {k: v for k, v in headers.items() if v is not None}
        
        async with httpx.AsyncClient() as client:
            if method == "GET":
                response = await client.get(url, headers=headers, params=params)
            elif method == "POST":
                response = await client.post(url, headers=headers, json=data, params=params)
            elif method == "PUT":
                response = await client.put(url, headers=headers, json=data, params=params)
            elif method == "DELETE":
                response = await client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            if response.status_code >= 400:
                error_msg = f"LinkedIn API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            return response.json() if response.text else {}
    
    async def get_auth_url(self, redirect_uri: str, state: str) -> str:
        """Generate OAuth authorization URL"""
        
        scopes = [
            "r_organization_social",
            "w_organization_social",
            "r_ads",
            "w_ads",
            "r_ads_reporting",
            "r_organization_admin",
            "rw_ads"
        ]
        
        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "state": state,
            "scope": " ".join(scopes)
        }
        
        return f"{self.AUTH_URL}/authorization?" + urlencode(params)
    
    async def exchange_code_for_token(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange authorization code for access token"""
        
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": self.client_id,
            "client_secret": self.client_secret
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.AUTH_URL}/accessToken",
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to exchange code: {response.text}")
            
            return response.json()
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token"""
        
        data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": self.client_id,
            "client_secret": self.client_secret
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.AUTH_URL}/accessToken",
                data=data,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to refresh token: {response.text}")
            
            return response.json()
    
    async def get_ad_accounts(self, integration: PlatformIntegration) -> List[Dict[str, Any]]:
        """Get list of ad accounts user has access to"""
        
        response = await self._make_request(
            "GET",
            "/adAccounts?q=search&search=(status:(values:List(ACTIVE)))",
            integration.access_token,
            use_rest_api=True
        )
        
        accounts = []
        for element in response.get("elements", []):
            accounts.append({
                "id": element.get("id"),
                "name": element.get("name"),
                "type": element.get("type"),
                "status": element.get("status"),
                "currency": element.get("currency"),
                "total_budget": element.get("totalBudget", {}).get("amount", 0) / 100
            })
        
        return accounts
    
    async def create_campaign(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        campaign: CampaignModel
    ) -> Dict[str, Any]:
        """Create LinkedIn campaign"""
        
        # Map objectives
        objective_map = {
            "awareness": "BRAND_AWARENESS",
            "traffic": "WEBSITE_VISITS",
            "engagement": "ENGAGEMENT",
            "leads": "LEAD_GENERATION",
            "sales": "WEBSITE_CONVERSIONS",
            "app_installs": "JOB_APPLICANTS"  # LinkedIn specific
        }
        
        campaign_data = {
            "account": f"urn:li:sponsoredAccount:{ad_account_id}",
            "name": campaign.name,
            "objective": objective_map.get(campaign.objective, "WEBSITE_VISITS"),
            "costType": "CPM",  # or CPC
            "status": "ACTIVE" if campaign.status == "active" else "PAUSED",
            "dailyBudget": {
                "amount": str(int(campaign.budget * 100)),  # Convert to cents
                "currencyCode": "USD"
            } if campaign.budget_type == "daily" else None,
            "totalBudget": {
                "amount": str(int(campaign.budget * 100)),
                "currencyCode": "USD"
            } if campaign.budget_type == "total" else None,
            "runSchedule": {
                "start": int(datetime.utcnow().timestamp() * 1000),
                "end": int((datetime.utcnow() + timedelta(days=30)).timestamp() * 1000)
            },
            "locale": {
                "country": "US",
                "language": "en"
            },
            "optimizationTargetType": "MAX_CLICK",
            "campaignGroup": None  # Optional campaign group
        }
        
        # Remove None values
        campaign_data = {k: v for k, v in campaign_data.items() if v is not None}
        
        result = await self._make_request(
            "POST",
            "/adCampaigns",
            integration.access_token,
            data=campaign_data,
            use_rest_api=True
        )
        
        # Extract campaign ID from header
        campaign_id = result.get("id") or self._extract_id_from_location(result)
        
        # Update campaign with LinkedIn ID
        campaign.platform_campaign_id = campaign_id
        await self.db.commit()
        
        # Send WebSocket update
        await WebSocketHooks.campaign_created(
            workspace_id=str(campaign.workspace_id),
            campaign={
                "id": str(campaign.id),
                "name": campaign.name,
                "platform": "linkedin",
                "platform_id": campaign_id
            }
        )
        
        return {"campaign_id": campaign_id, "status": "created"}
    
    async def create_campaign_group(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        group_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create campaign group (for organization)"""
        
        data = {
            "account": f"urn:li:sponsoredAccount:{ad_account_id}",
            "name": group_data["name"],
            "status": "ACTIVE",
            "totalBudget": {
                "amount": str(int(group_data.get("budget", 10000) * 100)),
                "currencyCode": "USD"
            },
            "runSchedule": {
                "start": int(datetime.utcnow().timestamp() * 1000)
            }
        }
        
        result = await self._make_request(
            "POST",
            "/adCampaignGroups",
            integration.access_token,
            data=data,
            use_rest_api=True
        )
        
        return {"group_id": self._extract_id_from_location(result)}
    
    async def create_creative(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        creative_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create ad creative"""
        
        # First, upload media if needed
        media_asset = None
        if creative_data.get("media_url"):
            media_asset = await self._upload_media(
                integration,
                ad_account_id,
                creative_data["media_url"],
                creative_data.get("media_type", "image")
            )
        
        data = {
            "account": f"urn:li:sponsoredAccount:{ad_account_id}",
            "data": {
                "type": creative_data.get("type", "SPONSORED_UPDATE"),
                "content": {
                    "text": creative_data["text"],
                    "media": media_asset if media_asset else None,
                    "shareUrl": creative_data.get("landing_page_url"),
                    "callToAction": {
                        "labelType": creative_data.get("cta", "LEARN_MORE")
                    }
                }
            }
        }
        
        result = await self._make_request(
            "POST",
            "/adCreatives",
            integration.access_token,
            data=data,
            use_rest_api=True
        )
        
        return {"creative_id": self._extract_id_from_location(result)}
    
    async def create_ad(
        self,
        integration: PlatformIntegration,
        campaign_id: str,
        creative_id: str,
        targeting: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create sponsored content ad"""
        
        data = {
            "campaign": f"urn:li:sponsoredCampaign:{campaign_id}",
            "creative": f"urn:li:sponsoredCreative:{creative_id}",
            "status": "ACTIVE",
            "bid": {
                "amount": str(int(targeting.get("bid", 5.0) * 100)),
                "currencyCode": "USD"
            },
            "targetingCriteria": self._build_targeting_criteria(targeting)
        }
        
        result = await self._make_request(
            "POST",
            "/adInMailContents",
            integration.access_token,
            data=data,
            use_rest_api=True
        )
        
        return {"ad_id": self._extract_id_from_location(result)}
    
    def _build_targeting_criteria(self, targeting: Dict[str, Any]) -> Dict[str, Any]:
        """Build LinkedIn targeting criteria"""
        
        criteria = {
            "include": {},
            "exclude": {}
        }
        
        # Geographic targeting
        if targeting.get("locations"):
            criteria["include"]["and"] = [{
                "or": {
                    "urn:li:adTargetingFacet:locations": [
                        f"urn:li:geo:{loc}" for loc in targeting["locations"]
                    ]
                }
            }]
        
        # Company targeting
        if targeting.get("companies"):
            criteria["include"]["and"].append({
                "or": {
                    "urn:li:adTargetingFacet:companies": [
                        f"urn:li:organization:{comp}" for comp in targeting["companies"]
                    ]
                }
            })
        
        # Job title targeting
        if targeting.get("job_titles"):
            criteria["include"]["and"].append({
                "or": {
                    "urn:li:adTargetingFacet:jobFunctions": targeting["job_titles"]
                }
            })
        
        # Industry targeting
        if targeting.get("industries"):
            criteria["include"]["and"].append({
                "or": {
                    "urn:li:adTargetingFacet:industries": targeting["industries"]
                }
            })
        
        # Seniority targeting
        if targeting.get("seniorities"):
            criteria["include"]["and"].append({
                "or": {
                    "urn:li:adTargetingFacet:seniorities": targeting["seniorities"]
                }
            })
        
        # Company size targeting
        if targeting.get("company_sizes"):
            criteria["include"]["and"].append({
                "or": {
                    "urn:li:adTargetingFacet:companySizes": targeting["company_sizes"]
                }
            })
        
        return criteria
    
    async def get_campaign_metrics(
        self,
        integration: PlatformIntegration,
        campaign_id: str,
        date_start: datetime,
        date_end: datetime
    ) -> Dict[str, Any]:
        """Get campaign performance metrics"""
        
        params = {
            "q": "analytics",
            "pivot": "CAMPAIGN",
            "ids": f"urn:li:sponsoredCampaign:{campaign_id}",
            "dateRange.start.day": date_start.day,
            "dateRange.start.month": date_start.month,
            "dateRange.start.year": date_start.year,
            "dateRange.end.day": date_end.day,
            "dateRange.end.month": date_end.month,
            "dateRange.end.year": date_end.year,
            "fields": "dateRange,impressions,clicks,costInLocalCurrency,conversions,conversionValueInLocalCurrency,leads,videoViews,videoCompletions"
        }
        
        result = await self._make_request(
            "GET",
            "/adAnalytics",
            integration.access_token,
            params=params,
            use_rest_api=True
        )
        
        # Process metrics
        metrics = self._process_metrics(result.get("elements", []))
        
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
        """Update campaign status"""
        
        linkedin_status = "ACTIVE" if status == "active" else "PAUSED"
        
        data = {
            "patch": {
                "$set": {
                    "status": linkedin_status
                }
            }
        }
        
        await self._make_request(
            "POST",
            f"/adCampaigns/{campaign_id}",
            integration.access_token,
            data=data,
            use_rest_api=True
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
        
        return {"status": "updated"}
    
    async def get_targeting_facets(
        self,
        integration: PlatformIntegration,
        facet_type: str
    ) -> List[Dict[str, Any]]:
        """Get available targeting facets (industries, job functions, etc.)"""
        
        params = {
            "q": "facetType",
            "facetType": facet_type,
            "start": 0,
            "count": 100
        }
        
        result = await self._make_request(
            "GET",
            "/adTargetingFacets",
            integration.access_token,
            params=params,
            use_rest_api=True
        )
        
        facets = []
        for element in result.get("elements", []):
            facets.append({
                "id": element.get("id"),
                "name": element.get("name"),
                "urn": element.get("urn")
            })
        
        return facets
    
    async def create_conversion(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        conversion_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create conversion tracking"""
        
        data = {
            "account": f"urn:li:sponsoredAccount:{ad_account_id}",
            "name": conversion_data["name"],
            "conversionMethod": "IMAGE_PIXEL",
            "postClickAttributionWindowSize": 30,
            "viewThroughAttributionWindowSize": 1,
            "enabled": True,
            "associatedCampaigns": []
        }
        
        result = await self._make_request(
            "POST",
            "/conversions",
            integration.access_token,
            data=data,
            use_rest_api=True
        )
        
        conversion_id = self._extract_id_from_location(result)
        
        # Get conversion tracking code
        tracking_code = await self._make_request(
            "GET",
            f"/conversions/{conversion_id}",
            integration.access_token,
            use_rest_api=True
        )
        
        return {
            "conversion_id": conversion_id,
            "tracking_code": tracking_code.get("imagePixelTag")
        }
    
    async def get_audience_insights(
        self,
        integration: PlatformIntegration,
        targeting_criteria: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get audience size and insights for targeting criteria"""
        
        data = {
            "targetingCriteria": targeting_criteria
        }
        
        result = await self._make_request(
            "POST",
            "/adTargetingPredicates",
            integration.access_token,
            data=data,
            use_rest_api=True
        )
        
        return {
            "audience_size": result.get("audienceCount", {}).get("count", 0),
            "segments": result.get("segments", [])
        }
    
    async def _upload_media(
        self,
        integration: PlatformIntegration,
        ad_account_id: str,
        media_url: str,
        media_type: str
    ) -> Dict[str, Any]:
        """Upload media asset to LinkedIn"""
        
        # Download media
        async with httpx.AsyncClient() as client:
            response = await client.get(media_url)
            media_data = response.content
        
        # Initialize upload
        init_data = {
            "registerUploadRequest": {
                "owner": f"urn:li:sponsoredAccount:{ad_account_id}",
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                "serviceRelationships": [{
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent"
                }]
            }
        }
        
        upload_response = await self._make_request(
            "POST",
            "/assets?action=registerUpload",
            integration.access_token,
            data=init_data
        )
        
        # Upload media
        upload_url = upload_response["value"]["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
        
        async with httpx.AsyncClient() as client:
            await client.put(
                upload_url,
                content=media_data,
                headers={"Content-Type": "image/jpeg" if media_type == "image" else "video/mp4"}
            )
        
        return {
            "asset": upload_response["value"]["asset"],
            "mediaArtifact": upload_response["value"]["mediaArtifact"]
        }
    
    def _extract_id_from_location(self, response: Dict[str, Any]) -> str:
        """Extract ID from Location header or response"""
        if "id" in response:
            return response["id"]
        
        # LinkedIn often returns ID in headers
        # This would need to be extracted from response headers
        return response.get("value", {}).get("id", "")
    
    def _process_metrics(self, raw_metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Process raw metrics from LinkedIn API"""
        
        if not raw_metrics:
            return {}
        
        totals = {
            "impressions": 0,
            "clicks": 0,
            "spend": 0.0,
            "conversions": 0,
            "leads": 0,
            "video_views": 0,
            "video_completions": 0
        }
        
        for metric in raw_metrics:
            totals["impressions"] += metric.get("impressions", 0)
            totals["clicks"] += metric.get("clicks", 0)
            totals["spend"] += metric.get("costInLocalCurrency", {}).get("amount", 0) / 100
            totals["conversions"] += metric.get("conversions", 0)
            totals["leads"] += metric.get("leads", 0)
            totals["video_views"] += metric.get("videoViews", 0)
            totals["video_completions"] += metric.get("videoCompletions", 0)
        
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
            "cost_per_lead": round(totals["spend"] / totals["leads"], 2) if totals["leads"] > 0 else 0
        }


# Export
__all__ = ['LinkedInAdsService']