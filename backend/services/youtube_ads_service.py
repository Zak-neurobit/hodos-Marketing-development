"""
YouTube Ads Service - Google Ads API Integration
Complete YouTube advertising platform with AI optimization
"""

import asyncio
import httpx
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import json
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

from ..core.config import settings
from ..models.campaign import Campaign, CampaignStatus, CampaignType
from ..models.ad_creative import AdCreative
from ..services.ai_content_service import AIContentService


class YouTubeAdsService:
    """YouTube advertising service with Google Ads API v15"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.ai_service = AIContentService()
        
        # Initialize Google Ads client
        self.client = self._init_google_ads_client()
        
        # YouTube-specific constants
        self.VIDEO_CAMPAIGN_TYPES = {
            "skippable_instream": "Standard in-stream ads (skippable after 5s)",
            "non_skippable_instream": "Non-skippable in-stream ads (15-20s)",
            "video_discovery": "Video discovery ads (search & watch pages)",
            "bumper": "Bumper ads (6 seconds non-skippable)",
            "outstream": "Outstream ads (mobile-only)",
            "masthead": "YouTube masthead (homepage takeover)"
        }
        
        self.TARGETING_OPTIONS = {
            "demographics": ["age", "gender", "parental_status", "household_income"],
            "interests": ["affinity", "custom_affinity", "life_events", "in_market"],
            "behavior": ["video_remarketing", "search_history", "app_activity"],
            "placement": ["youtube_channels", "youtube_videos", "display_network"],
            "keywords": ["broad", "phrase", "exact"],
            "topics": ["category_targeting"],
            "devices": ["computer", "mobile", "tablet", "tv_screen"]
        }
    
    def _init_google_ads_client(self) -> GoogleAdsClient:
        """Initialize Google Ads client with credentials"""
        try:
            # Create credentials dict for Google Ads
            credentials = {
                "developer_token": settings.GOOGLE_ADS_DEVELOPER_TOKEN,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "refresh_token": settings.GOOGLE_ADS_REFRESH_TOKEN,
                "login_customer_id": settings.GOOGLE_ADS_LOGIN_CUSTOMER_ID
            }
            
            # Initialize client
            return GoogleAdsClient.load_from_dict(credentials)
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Ads client: {e}")
            raise
    
    async def create_video_campaign(
        self,
        customer_id: str,
        campaign_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create YouTube video campaign"""
        
        try:
            # Get services
            campaign_service = self.client.get_service("CampaignService")
            campaign_budget_service = self.client.get_service("CampaignBudgetService")
            
            # Create campaign budget
            campaign_budget_operation = self.client.get_type("CampaignBudgetOperation")
            campaign_budget = campaign_budget_operation.create
            campaign_budget.name = f"{campaign_data['name']} Budget"
            campaign_budget.amount_micros = int(campaign_data['daily_budget'] * 1_000_000)
            campaign_budget.delivery_method = self.client.enums.BudgetDeliveryMethodEnum.STANDARD
            
            # Add the budget
            budget_response = campaign_budget_service.mutate_campaign_budgets(
                customer_id=customer_id,
                operations=[campaign_budget_operation]
            )
            budget_id = budget_response.results[0].resource_name
            
            # Create campaign
            campaign_operation = self.client.get_type("CampaignOperation")
            campaign = campaign_operation.create
            campaign.name = campaign_data['name']
            campaign.advertising_channel_type = self.client.enums.AdvertisingChannelTypeEnum.VIDEO
            
            # Set campaign subtype based on video type
            if campaign_data['video_type'] == 'skippable_instream':
                campaign.advertising_channel_sub_type = self.client.enums.AdvertisingChannelSubTypeEnum.VIDEO_CUSTOM
            elif campaign_data['video_type'] == 'non_skippable_instream':
                campaign.advertising_channel_sub_type = self.client.enums.AdvertisingChannelSubTypeEnum.VIDEO_NON_SKIPPABLE
            elif campaign_data['video_type'] == 'bumper':
                campaign.advertising_channel_sub_type = self.client.enums.AdvertisingChannelSubTypeEnum.VIDEO_BUMPER
            
            # Set campaign budget
            campaign.campaign_budget = budget_id
            
            # Set bidding strategy
            if campaign_data['bidding_strategy'] == 'target_cpa':
                campaign.target_cpa.target_cpa_micros = int(campaign_data['target_cpa'] * 1_000_000)
            elif campaign_data['bidding_strategy'] == 'target_cpm':
                campaign.target_cpm.target_cpm_micros = int(campaign_data['target_cpm'] * 1_000_000)
            elif campaign_data['bidding_strategy'] == 'maximize_conversions':
                campaign.maximize_conversions.target_cpa_micros = int(campaign_data.get('target_cpa', 0) * 1_000_000)
            else:  # manual_cpv
                campaign.manual_cpv.enhanced_cpc_enabled = True
            
            # Set campaign dates
            campaign.start_date = campaign_data['start_date'].strftime('%Y%m%d')
            if campaign_data.get('end_date'):
                campaign.end_date = campaign_data['end_date'].strftime('%Y%m%d')
            
            # Set network settings
            campaign.network_settings.target_google_search = False
            campaign.network_settings.target_search_network = False
            campaign.network_settings.target_content_network = campaign_data.get('include_display_network', True)
            campaign.network_settings.target_partner_search_network = False
            
            # Add the campaign
            response = campaign_service.mutate_campaigns(
                customer_id=customer_id,
                operations=[campaign_operation]
            )
            
            campaign_id = response.results[0].resource_name.split('/')[-1]
            
            # Store in database
            db_campaign = Campaign(
                workspace_id=campaign_data['workspace_id'],
                name=campaign_data['name'],
                type=CampaignType.YOUTUBE,
                platform="youtube",
                platform_campaign_id=campaign_id,
                status=CampaignStatus.ACTIVE,
                budget=campaign_data['daily_budget'],
                settings={
                    "video_type": campaign_data['video_type'],
                    "bidding_strategy": campaign_data['bidding_strategy'],
                    "targeting": campaign_data.get('targeting', {})
                }
            )
            
            self.db.add(db_campaign)
            await self.db.commit()
            await self.db.refresh(db_campaign)
            
            return {
                "campaign": db_campaign,
                "google_campaign_id": campaign_id,
                "status": "created"
            }
            
        except GoogleAdsException as e:
            logger.error(f"Google Ads API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error creating YouTube campaign: {e}")
            raise
    
    async def create_video_ad(
        self,
        customer_id: str,
        campaign_id: str,
        ad_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create video ad in campaign"""
        
        try:
            # Get services
            ad_group_service = self.client.get_service("AdGroupService")
            ad_group_ad_service = self.client.get_service("AdGroupAdService")
            
            # Create ad group
            ad_group_operation = self.client.get_type("AdGroupOperation")
            ad_group = ad_group_operation.create
            ad_group.name = f"{ad_data['name']} - Ad Group"
            ad_group.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
            ad_group.type_ = self.client.enums.AdGroupTypeEnum.VIDEO_TRUE_VIEW_IN_STREAM
            ad_group.cpm_bid_micros = int(ad_data.get('max_cpv', 0.10) * 1_000_000)
            
            # Add the ad group
            ad_group_response = ad_group_service.mutate_ad_groups(
                customer_id=customer_id,
                operations=[ad_group_operation]
            )
            ad_group_id = ad_group_response.results[0].resource_name.split('/')[-1]
            
            # Create video ad
            ad_operation = self.client.get_type("AdGroupAdOperation")
            ad_group_ad = ad_operation.create
            ad_group_ad.ad_group = ad_group_response.results[0].resource_name
            
            # Set up the ad
            ad = ad_group_ad.ad
            ad.name = ad_data['name']
            
            # Video ad specific settings
            if ad_data['video_type'] == 'skippable_instream':
                ad.video_ad.in_stream.action_button_label = ad_data.get('cta_text', 'Learn More')
                ad.video_ad.in_stream.action_headline = ad_data.get('headline', '')
                ad.video_ad.in_stream.companion_banner.resource_name = ad_data.get('companion_banner', '')
            elif ad_data['video_type'] == 'bumper':
                ad.video_ad.bumper.companion_banner.resource_name = ad_data.get('companion_banner', '')
            elif ad_data['video_type'] == 'non_skippable_instream':
                ad.video_ad.non_skippable.action_button_label = ad_data.get('cta_text', 'Learn More')
                ad.video_ad.non_skippable.action_headline = ad_data.get('headline', '')
            
            # Set video
            ad.video_ad.video.resource_name = f"customers/{customer_id}/videos/{ad_data['video_id']}"
            
            # Set final URLs
            ad.final_urls.append(ad_data['landing_url'])
            ad.final_mobile_urls.append(ad_data.get('mobile_landing_url', ad_data['landing_url']))
            
            # Set tracking
            if ad_data.get('tracking_template'):
                ad.tracking_url_template = ad_data['tracking_template']
            
            # Add the ad
            response = ad_group_ad_service.mutate_ad_group_ads(
                customer_id=customer_id,
                operations=[ad_operation]
            )
            
            # Store creative in database
            db_creative = AdCreative(
                campaign_id=campaign_id,
                name=ad_data['name'],
                type="video",
                content={
                    "video_id": ad_data['video_id'],
                    "video_url": ad_data.get('video_url'),
                    "thumbnail_url": ad_data.get('thumbnail_url'),
                    "duration": ad_data.get('duration'),
                    "headline": ad_data.get('headline'),
                    "cta_text": ad_data.get('cta_text')
                },
                platform_creative_id=response.results[0].resource_name.split('/')[-1],
                is_active=True
            )
            
            self.db.add(db_creative)
            await self.db.commit()
            await self.db.refresh(db_creative)
            
            return {
                "ad_group_id": ad_group_id,
                "ad_id": response.results[0].resource_name.split('/')[-1],
                "creative": db_creative,
                "status": "created"
            }
            
        except GoogleAdsException as e:
            logger.error(f"Google Ads API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error creating video ad: {e}")
            raise
    
    async def set_video_targeting(
        self,
        customer_id: str,
        campaign_id: str,
        targeting_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Set advanced targeting for video campaign"""
        
        try:
            # Get campaign criterion service
            campaign_criterion_service = self.client.get_service("CampaignCriterionService")
            operations = []
            
            # Demographics targeting
            if targeting_data.get('demographics'):
                demo = targeting_data['demographics']
                
                # Age ranges
                if demo.get('age_ranges'):
                    for age_range in demo['age_ranges']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.age_range.type_ = self._get_age_range_type(age_range)
                        operations.append(operation)
                
                # Gender
                if demo.get('genders'):
                    for gender in demo['genders']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.gender.type_ = self._get_gender_type(gender)
                        operations.append(operation)
                
                # Parental status
                if demo.get('parental_status'):
                    operation = self.client.get_type("CampaignCriterionOperation")
                    criterion = operation.create
                    criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                    criterion.parental_status.type_ = self._get_parental_status_type(demo['parental_status'])
                    operations.append(operation)
            
            # Interest targeting
            if targeting_data.get('interests'):
                interests = targeting_data['interests']
                
                # Affinity audiences
                if interests.get('affinity_audiences'):
                    for audience_id in interests['affinity_audiences']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.user_interest.user_interest_category = f"customers/{customer_id}/userInterests/{audience_id}"
                        operations.append(operation)
                
                # Custom affinity audiences
                if interests.get('custom_affinity'):
                    for custom_audience in interests['custom_affinity']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.custom_affinity.custom_affinity = f"customers/{customer_id}/customAffinities/{custom_audience['id']}"
                        operations.append(operation)
                
                # In-market audiences
                if interests.get('in_market_audiences'):
                    for audience_id in interests['in_market_audiences']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.user_list.user_list = f"customers/{customer_id}/userLists/{audience_id}"
                        operations.append(operation)
            
            # Placement targeting (YouTube channels/videos)
            if targeting_data.get('placements'):
                placements = targeting_data['placements']
                
                # YouTube channels
                if placements.get('youtube_channels'):
                    for channel_id in placements['youtube_channels']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.youtube_channel.channel_id = channel_id
                        operations.append(operation)
                
                # YouTube videos
                if placements.get('youtube_videos'):
                    for video_id in placements['youtube_videos']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.youtube_video.video_id = video_id
                        operations.append(operation)
            
            # Keyword targeting
            if targeting_data.get('keywords'):
                for keyword_data in targeting_data['keywords']:
                    operation = self.client.get_type("CampaignCriterionOperation")
                    criterion = operation.create
                    criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                    criterion.keyword.text = keyword_data['text']
                    criterion.keyword.match_type = self._get_keyword_match_type(keyword_data.get('match_type', 'broad'))
                    operations.append(operation)
            
            # Topic targeting
            if targeting_data.get('topics'):
                for topic_id in targeting_data['topics']:
                    operation = self.client.get_type("CampaignCriterionOperation")
                    criterion = operation.create
                    criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                    criterion.topic.topic_constant = f"topicConstants/{topic_id}"
                    operations.append(operation)
            
            # Device targeting
            if targeting_data.get('devices'):
                devices = targeting_data['devices']
                
                # Device types
                if devices.get('types'):
                    for device_type in devices['types']:
                        operation = self.client.get_type("CampaignCriterionOperation")
                        criterion = operation.create
                        criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                        criterion.device.type_ = self._get_device_type(device_type)
                        
                        # Set bid modifier if specified
                        if devices.get('bid_modifiers', {}).get(device_type):
                            criterion.bid_modifier = devices['bid_modifiers'][device_type]
                        
                        operations.append(operation)
            
            # Location targeting
            if targeting_data.get('locations'):
                for location in targeting_data['locations']:
                    operation = self.client.get_type("CampaignCriterionOperation")
                    criterion = operation.create
                    criterion.campaign = f"customers/{customer_id}/campaigns/{campaign_id}"
                    
                    if location.get('geo_target_constant'):
                        criterion.location.geo_target_constant = f"geoTargetConstants/{location['geo_target_constant']}"
                    elif location.get('radius'):
                        # Radius targeting
                        criterion.proximity.address.address = location['address']
                        criterion.proximity.radius = location['radius']['distance']
                        criterion.proximity.radius_units = self._get_radius_unit(location['radius']['unit'])
                    
                    operations.append(operation)
            
            # Execute all targeting operations
            if operations:
                response = campaign_criterion_service.mutate_campaign_criteria(
                    customer_id=customer_id,
                    operations=operations
                )
                
                return {
                    "status": "success",
                    "criteria_added": len(response.results),
                    "targeting_summary": self._summarize_targeting(targeting_data)
                }
            else:
                return {
                    "status": "no_changes",
                    "message": "No targeting criteria to add"
                }
            
        except GoogleAdsException as e:
            logger.error(f"Google Ads API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error setting video targeting: {e}")
            raise
    
    async def upload_video(
        self,
        customer_id: str,
        video_url: str,
        video_metadata: Dict[str, Any]
    ) -> str:
        """Upload video to YouTube for ads"""
        
        try:
            # Get media file service
            media_file_service = self.client.get_service("MediaFileService")
            
            # Create media file operation
            operation = self.client.get_type("MediaFileOperation")
            media_file = operation.create
            media_file.name = video_metadata.get('name', 'Ad Video')
            media_file.type_ = self.client.enums.MediaTypeEnum.VIDEO
            media_file.source_url = video_url
            
            # Set video metadata
            media_file.video.youtube_video_id = video_metadata.get('youtube_video_id')
            
            # Upload the video
            response = media_file_service.mutate_media_files(
                customer_id=customer_id,
                operations=[operation]
            )
            
            video_id = response.results[0].resource_name.split('/')[-1]
            
            return video_id
            
        except GoogleAdsException as e:
            logger.error(f"Google Ads API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error uploading video: {e}")
            raise
    
    async def get_video_campaign_performance(
        self,
        customer_id: str,
        campaign_id: str,
        date_range: Dict[str, datetime]
    ) -> Dict[str, Any]:
        """Get video campaign performance metrics"""
        
        try:
            # Create query for video campaign metrics
            query = f"""
                SELECT
                    campaign.id,
                    campaign.name,
                    metrics.impressions,
                    metrics.video_views,
                    metrics.video_view_rate,
                    metrics.average_cpv,
                    metrics.video_quartile_p25_rate,
                    metrics.video_quartile_p50_rate,
                    metrics.video_quartile_p75_rate,
                    metrics.video_quartile_p100_rate,
                    metrics.clicks,
                    metrics.ctr,
                    metrics.conversions,
                    metrics.cost_micros,
                    metrics.cost_per_conversion,
                    metrics.view_through_conversions,
                    segments.date
                FROM campaign
                WHERE 
                    campaign.id = {campaign_id}
                    AND segments.date BETWEEN '{date_range['start_date'].strftime('%Y-%m-%d')}' 
                    AND '{date_range['end_date'].strftime('%Y-%m-%d')}'
                ORDER BY segments.date DESC
            """
            
            # Execute query
            ga_service = self.client.get_service("GoogleAdsService")
            response = ga_service.search_stream(
                customer_id=customer_id,
                query=query
            )
            
            # Process results
            daily_metrics = []
            total_metrics = {
                "impressions": 0,
                "video_views": 0,
                "clicks": 0,
                "conversions": 0,
                "cost": 0,
                "view_through_conversions": 0
            }
            
            for batch in response:
                for row in batch.results:
                    metrics = row.metrics
                    
                    daily_data = {
                        "date": row.segments.date,
                        "impressions": metrics.impressions,
                        "video_views": metrics.video_views,
                        "video_view_rate": metrics.video_view_rate,
                        "average_cpv": metrics.average_cpv,
                        "video_quartile_25": metrics.video_quartile_p25_rate,
                        "video_quartile_50": metrics.video_quartile_p50_rate,
                        "video_quartile_75": metrics.video_quartile_p75_rate,
                        "video_quartile_100": metrics.video_quartile_p100_rate,
                        "clicks": metrics.clicks,
                        "ctr": metrics.ctr,
                        "conversions": metrics.conversions,
                        "cost": metrics.cost_micros / 1_000_000,
                        "cost_per_conversion": metrics.cost_per_conversion,
                        "view_through_conversions": metrics.view_through_conversions
                    }
                    
                    daily_metrics.append(daily_data)
                    
                    # Update totals
                    total_metrics["impressions"] += metrics.impressions
                    total_metrics["video_views"] += metrics.video_views
                    total_metrics["clicks"] += metrics.clicks
                    total_metrics["conversions"] += metrics.conversions
                    total_metrics["cost"] += metrics.cost_micros / 1_000_000
                    total_metrics["view_through_conversions"] += metrics.view_through_conversions
            
            # Calculate aggregate metrics
            if total_metrics["impressions"] > 0:
                total_metrics["video_view_rate"] = (total_metrics["video_views"] / total_metrics["impressions"]) * 100
                total_metrics["ctr"] = (total_metrics["clicks"] / total_metrics["impressions"]) * 100
            
            if total_metrics["video_views"] > 0:
                total_metrics["average_cpv"] = total_metrics["cost"] / total_metrics["video_views"]
            
            if total_metrics["conversions"] > 0:
                total_metrics["cost_per_conversion"] = total_metrics["cost"] / total_metrics["conversions"]
            
            return {
                "campaign_id": campaign_id,
                "date_range": date_range,
                "total_metrics": total_metrics,
                "daily_metrics": daily_metrics,
                "performance_insights": self._generate_video_insights(total_metrics, daily_metrics)
            }
            
        except GoogleAdsException as e:
            logger.error(f"Google Ads API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting video campaign performance: {e}")
            raise
    
    async def optimize_video_campaign(
        self,
        customer_id: str,
        campaign_id: str,
        optimization_goals: Dict[str, Any]
    ) -> Dict[str, Any]:
        """AI-powered video campaign optimization"""
        
        try:
            # Get current performance
            performance = await self.get_video_campaign_performance(
                customer_id=customer_id,
                campaign_id=campaign_id,
                date_range={
                    "start_date": datetime.now() - timedelta(days=30),
                    "end_date": datetime.now()
                }
            )
            
            recommendations = []
            
            # Analyze view rate
            view_rate = performance["total_metrics"].get("video_view_rate", 0)
            if view_rate < 15:  # Below 15% is considered low
                recommendations.append({
                    "type": "creative",
                    "priority": "high",
                    "issue": f"Low view rate: {view_rate:.1f}%",
                    "recommendation": "Test new video creative with stronger hook in first 5 seconds",
                    "expected_impact": "Increase view rate by 5-10 percentage points"
                })
            
            # Analyze completion rate
            daily_metrics = performance.get("daily_metrics", [])
            if daily_metrics:
                avg_completion = sum(d.get("video_quartile_100", 0) for d in daily_metrics) / len(daily_metrics)
                if avg_completion < 25:  # Below 25% completion is low
                    recommendations.append({
                        "type": "creative",
                        "priority": "medium",
                        "issue": f"Low completion rate: {avg_completion:.1f}%",
                        "recommendation": "Shorten video length or improve pacing to maintain viewer attention",
                        "expected_impact": "Increase completion rate by 10-15 percentage points"
                    })
            
            # Analyze CPV
            avg_cpv = performance["total_metrics"].get("average_cpv", 0)
            target_cpv = optimization_goals.get("target_cpv", 0.10)
            if avg_cpv > target_cpv * 1.2:  # 20% above target
                recommendations.append({
                    "type": "bidding",
                    "priority": "high",
                    "issue": f"High CPV: ${avg_cpv:.2f} (target: ${target_cpv:.2f})",
                    "recommendation": "Refine targeting to focus on high-intent audiences",
                    "expected_impact": f"Reduce CPV to ${target_cpv:.2f}"
                })
            
            # Analyze CTR
            ctr = performance["total_metrics"].get("ctr", 0)
            if ctr < 0.5:  # Below 0.5% is low for video
                recommendations.append({
                    "type": "cta",
                    "priority": "medium",
                    "issue": f"Low CTR: {ctr:.2f}%",
                    "recommendation": "Test stronger CTAs and companion banners",
                    "expected_impact": "Increase CTR by 0.3-0.5 percentage points"
                })
            
            # Apply optimizations if requested
            if optimization_goals.get("auto_apply", False):
                applied_optimizations = await self._apply_video_optimizations(
                    customer_id=customer_id,
                    campaign_id=campaign_id,
                    recommendations=recommendations,
                    optimization_goals=optimization_goals
                )
                
                return {
                    "status": "optimized",
                    "recommendations": recommendations,
                    "applied_optimizations": applied_optimizations,
                    "performance_summary": performance["total_metrics"]
                }
            else:
                return {
                    "status": "analyzed",
                    "recommendations": recommendations,
                    "performance_summary": performance["total_metrics"],
                    "insights": performance["performance_insights"]
                }
            
        except Exception as e:
            logger.error(f"Error optimizing video campaign: {e}")
            raise
    
    async def create_video_remarketing_list(
        self,
        customer_id: str,
        remarketing_data: Dict[str, Any]
    ) -> str:
        """Create video remarketing audience"""
        
        try:
            # Get user list service
            user_list_service = self.client.get_service("UserListService")
            
            # Create user list operation
            operation = self.client.get_type("UserListOperation")
            user_list = operation.create
            user_list.name = remarketing_data['name']
            user_list.description = remarketing_data.get('description', '')
            user_list.membership_status = self.client.enums.UserListMembershipStatusEnum.OPEN
            user_list.membership_life_span = remarketing_data.get('membership_days', 30)
            
            # Set up YouTube users rule
            user_list.rule_based_user_list.prepopulation_status = (
                self.client.enums.UserListPrepopulationStatusEnum.REQUESTED
            )
            
            # Define flexible rule user list
            flexible_rule_user_list = user_list.rule_based_user_list.flexible_rule_user_list
            flexible_rule_user_list.inclusive_rule_operator = (
                self.client.enums.UserListFlexibleRuleOperatorEnum.AND
            )
            
            # Create rule for YouTube engagement
            rule_item = flexible_rule_user_list.inclusive_operands.add()
            
            # YouTube channel engagement
            if remarketing_data.get('youtube_channel_id'):
                rule_item.rule.name = f"YouTube Channel {remarketing_data['youtube_channel_id']}"
                rule_item_group = rule_item.rule_item_groups.add()
                rule_item = rule_item_group.rule_items.add()
                rule_item.name = "youtube_channel"
                rule_item.youtube_channel.channel_id = remarketing_data['youtube_channel_id']
            
            # YouTube video engagement
            if remarketing_data.get('youtube_video_ids'):
                for video_id in remarketing_data['youtube_video_ids']:
                    rule_item_group = rule_item.rule_item_groups.add()
                    rule_item = rule_item_group.rule_items.add()
                    rule_item.name = f"youtube_video_{video_id}"
                    rule_item.youtube_video.video_id = video_id
            
            # Add the user list
            response = user_list_service.mutate_user_lists(
                customer_id=customer_id,
                operations=[operation]
            )
            
            user_list_id = response.results[0].resource_name.split('/')[-1]
            
            return user_list_id
            
        except GoogleAdsException as e:
            logger.error(f"Google Ads API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error creating video remarketing list: {e}")
            raise
    
    # Helper methods
    
    def _get_age_range_type(self, age_range: str):
        """Convert age range string to Google Ads enum"""
        mapping = {
            "18-24": self.client.enums.AgeRangeTypeEnum.AGE_RANGE_18_24,
            "25-34": self.client.enums.AgeRangeTypeEnum.AGE_RANGE_25_34,
            "35-44": self.client.enums.AgeRangeTypeEnum.AGE_RANGE_35_44,
            "45-54": self.client.enums.AgeRangeTypeEnum.AGE_RANGE_45_54,
            "55-64": self.client.enums.AgeRangeTypeEnum.AGE_RANGE_55_64,
            "65+": self.client.enums.AgeRangeTypeEnum.AGE_RANGE_65_UP,
            "unknown": self.client.enums.AgeRangeTypeEnum.AGE_RANGE_UNDETERMINED
        }
        return mapping.get(age_range, self.client.enums.AgeRangeTypeEnum.AGE_RANGE_UNDETERMINED)
    
    def _get_gender_type(self, gender: str):
        """Convert gender string to Google Ads enum"""
        mapping = {
            "male": self.client.enums.GenderTypeEnum.MALE,
            "female": self.client.enums.GenderTypeEnum.FEMALE,
            "unknown": self.client.enums.GenderTypeEnum.UNDETERMINED
        }
        return mapping.get(gender.lower(), self.client.enums.GenderTypeEnum.UNDETERMINED)
    
    def _get_parental_status_type(self, status: str):
        """Convert parental status to Google Ads enum"""
        mapping = {
            "parent": self.client.enums.ParentalStatusTypeEnum.PARENT,
            "not_parent": self.client.enums.ParentalStatusTypeEnum.NOT_A_PARENT,
            "unknown": self.client.enums.ParentalStatusTypeEnum.UNDETERMINED
        }
        return mapping.get(status.lower(), self.client.enums.ParentalStatusTypeEnum.UNDETERMINED)
    
    def _get_keyword_match_type(self, match_type: str):
        """Convert keyword match type to Google Ads enum"""
        mapping = {
            "broad": self.client.enums.KeywordMatchTypeEnum.BROAD,
            "phrase": self.client.enums.KeywordMatchTypeEnum.PHRASE,
            "exact": self.client.enums.KeywordMatchTypeEnum.EXACT
        }
        return mapping.get(match_type.lower(), self.client.enums.KeywordMatchTypeEnum.BROAD)
    
    def _get_device_type(self, device: str):
        """Convert device type to Google Ads enum"""
        mapping = {
            "mobile": self.client.enums.DeviceEnum.MOBILE,
            "desktop": self.client.enums.DeviceEnum.DESKTOP,
            "tablet": self.client.enums.DeviceEnum.TABLET,
            "connected_tv": self.client.enums.DeviceEnum.CONNECTED_TV,
            "other": self.client.enums.DeviceEnum.OTHER
        }
        return mapping.get(device.lower(), self.client.enums.DeviceEnum.OTHER)
    
    def _get_radius_unit(self, unit: str):
        """Convert radius unit to Google Ads enum"""
        mapping = {
            "miles": self.client.enums.ProximityRadiusUnitsEnum.MILES,
            "kilometers": self.client.enums.ProximityRadiusUnitsEnum.KILOMETERS
        }
        return mapping.get(unit.lower(), self.client.enums.ProximityRadiusUnitsEnum.MILES)
    
    def _summarize_targeting(self, targeting_data: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize targeting configuration"""
        summary = {
            "demographics": [],
            "interests": [],
            "placements": [],
            "keywords": [],
            "locations": []
        }
        
        if targeting_data.get('demographics'):
            demo = targeting_data['demographics']
            if demo.get('age_ranges'):
                summary['demographics'].append(f"Ages: {', '.join(demo['age_ranges'])}")
            if demo.get('genders'):
                summary['demographics'].append(f"Genders: {', '.join(demo['genders'])}")
        
        if targeting_data.get('interests'):
            interests = targeting_data['interests']
            if interests.get('affinity_audiences'):
                summary['interests'].append(f"{len(interests['affinity_audiences'])} affinity audiences")
            if interests.get('in_market_audiences'):
                summary['interests'].append(f"{len(interests['in_market_audiences'])} in-market audiences")
        
        if targeting_data.get('placements'):
            placements = targeting_data['placements']
            if placements.get('youtube_channels'):
                summary['placements'].append(f"{len(placements['youtube_channels'])} YouTube channels")
            if placements.get('youtube_videos'):
                summary['placements'].append(f"{len(placements['youtube_videos'])} YouTube videos")
        
        if targeting_data.get('keywords'):
            summary['keywords'].append(f"{len(targeting_data['keywords'])} keywords")
        
        if targeting_data.get('locations'):
            summary['locations'].append(f"{len(targeting_data['locations'])} locations")
        
        return summary
    
    def _generate_video_insights(
        self,
        total_metrics: Dict[str, Any],
        daily_metrics: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate AI-powered insights from video metrics"""
        
        insights = []
        
        # View rate insight
        view_rate = total_metrics.get("video_view_rate", 0)
        if view_rate < 10:
            insights.append({
                "type": "critical",
                "metric": "view_rate",
                "message": f"Very low view rate ({view_rate:.1f}%) indicates poor creative-audience fit",
                "action": "Test new creative concepts or refine targeting"
            })
        elif view_rate > 30:
            insights.append({
                "type": "positive",
                "metric": "view_rate",
                "message": f"Excellent view rate ({view_rate:.1f}%) shows strong creative resonance",
                "action": "Scale this creative to similar audiences"
            })
        
        # Cost efficiency insight
        cpv = total_metrics.get("average_cpv", 0)
        if cpv > 0.15:
            insights.append({
                "type": "warning",
                "metric": "cpv",
                "message": f"High CPV (${cpv:.2f}) reducing campaign efficiency",
                "action": "Tighten targeting or test lower bids"
            })
        
        # Engagement funnel insight
        if daily_metrics:
            avg_q25 = sum(d.get("video_quartile_25", 0) for d in daily_metrics) / len(daily_metrics)
            avg_q100 = sum(d.get("video_quartile_100", 0) for d in daily_metrics) / len(daily_metrics)
            
            if avg_q25 > 0:
                completion_ratio = avg_q100 / avg_q25
                if completion_ratio < 0.3:
                    insights.append({
                        "type": "improvement",
                        "metric": "completion_rate",
                        "message": f"Only {completion_ratio*100:.0f}% of viewers who reach 25% complete the video",
                        "action": "Improve video pacing in the middle section"
                    })
        
        return insights
    
    async def _apply_video_optimizations(
        self,
        customer_id: str,
        campaign_id: str,
        recommendations: List[Dict[str, Any]],
        optimization_goals: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Apply automatic optimizations to video campaign"""
        
        applied = []
        
        for rec in recommendations:
            if rec["priority"] == "high" and rec["type"] == "bidding":
                # Adjust bidding strategy
                try:
                    campaign_service = self.client.get_service("CampaignService")
                    campaign_operation = self.client.get_type("CampaignOperation")
                    campaign = campaign_operation.update
                    campaign.resource_name = f"customers/{customer_id}/campaigns/{campaign_id}"
                    
                    # Lower target CPV
                    new_cpv = optimization_goals.get("target_cpv", 0.10) * 0.9
                    campaign.manual_cpv.enhanced_cpc_enabled = True
                    campaign_operation.update_mask.paths.append("manual_cpv.enhanced_cpc_enabled")
                    
                    response = campaign_service.mutate_campaigns(
                        customer_id=customer_id,
                        operations=[campaign_operation]
                    )
                    
                    applied.append({
                        "optimization": "bidding_adjustment",
                        "change": f"Enabled enhanced CPC with target CPV ${new_cpv:.2f}",
                        "status": "applied"
                    })
                    
                except Exception as e:
                    logger.error(f"Failed to apply bidding optimization: {e}")
                    applied.append({
                        "optimization": "bidding_adjustment",
                        "status": "failed",
                        "error": str(e)
                    })
        
        return applied