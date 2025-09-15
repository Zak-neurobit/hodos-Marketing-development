"""Universal Platform Service - Replaces all 11 platform-specific agents.

This single service handles ALL advertising platforms (Google, Facebook, LinkedIn,
TikTok, etc.) with shared logic and platform-specific configurations.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
import asyncio

from core.database import get_db_session
from core.cache import cache
from services.platform_connectors.google import GoogleAdsConnector
from services.platform_connectors.facebook import FacebookConnector
from services.platform_connectors.linkedin import LinkedInConnector
from services.platform_connectors.tiktok import TikTokConnector


class Platform(str, Enum):
    """Supported advertising platforms."""
    GOOGLE = "google"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TIKTOK = "tiktok"
    TWITTER = "twitter"
    PINTEREST = "pinterest"
    YOUTUBE = "youtube"
    REDDIT = "reddit"
    SNAPCHAT = "snapchat"
    AMAZON = "amazon"


class UniversalPlatformService:
    """
    Single service that handles ALL platform operations.
    Replaces: GoogleAdsAgent, FacebookAdsAgent, InstagramAdsAgent, LinkedInAdsAgent,
    TwitterAdsAgent, TikTokAdsAgent, PinterestAdsAgent, YouTubeAdsAgent, etc.
    """

    def __init__(self):
        # Initialize platform connectors (shared by all clients)
        self.connectors = {
            Platform.GOOGLE: GoogleAdsConnector(),
            Platform.FACEBOOK: FacebookConnector(),
            Platform.LINKEDIN: LinkedInConnector(),
            Platform.TIKTOK: TikTokConnector(),
            # Add more connectors as needed
        }

        # Platform-specific configurations
        self.platform_configs = {
            Platform.GOOGLE: {
                'api_version': 'v15',
                'capabilities': ['search', 'display', 'shopping', 'video', 'app'],
                'bid_strategies': ['manual_cpc', 'target_cpa', 'target_roas', 'maximize_conversions'],
                'targeting_options': ['keywords', 'demographics', 'interests', 'remarketing'],
                'ad_formats': ['text', 'responsive', 'image', 'video'],
                'budget_types': ['daily', 'total'],
                'metrics': ['impressions', 'clicks', 'ctr', 'cpc', 'conversions', 'cpa', 'roas']
            },
            Platform.FACEBOOK: {
                'api_version': 'v18.0',
                'capabilities': ['feed', 'stories', 'reels', 'messenger', 'audience_network'],
                'bid_strategies': ['lowest_cost', 'cost_cap', 'bid_cap', 'target_cost'],
                'targeting_options': ['demographics', 'interests', 'behaviors', 'custom_audiences'],
                'ad_formats': ['single_image', 'carousel', 'video', 'collection', 'instant_experience'],
                'budget_types': ['daily', 'lifetime'],
                'metrics': ['reach', 'impressions', 'clicks', 'ctr', 'cpm', 'conversions', 'roas']
            },
            Platform.LINKEDIN: {
                'api_version': 'v2',
                'capabilities': ['sponsored_content', 'message_ads', 'dynamic_ads', 'text_ads'],
                'bid_strategies': ['manual', 'target_cost', 'max_delivery'],
                'targeting_options': ['job_title', 'company', 'industry', 'skills', 'education'],
                'ad_formats': ['single_image', 'carousel', 'video', 'text', 'message'],
                'budget_types': ['daily', 'total', 'lifetime'],
                'metrics': ['impressions', 'clicks', 'ctr', 'conversions', 'engagement_rate']
            },
            Platform.TIKTOK: {
                'api_version': 'v1.3',
                'capabilities': ['in_feed', 'top_view', 'brand_takeover', 'branded_effects'],
                'bid_strategies': ['lowest_cost', 'cost_cap', 'minimum_roas'],
                'targeting_options': ['demographics', 'interests', 'behaviors', 'device'],
                'ad_formats': ['video', 'spark_ads', 'collection', 'dynamic_showcase'],
                'budget_types': ['daily', 'total'],
                'metrics': ['impressions', 'clicks', 'video_views', 'engagement', 'conversions']
            }
        }

        # Universal optimization strategies (work across all platforms)
        self.optimization_strategies = {
            'performance': self._optimize_for_performance,
            'budget': self._optimize_for_budget,
            'reach': self._optimize_for_reach,
            'conversions': self._optimize_for_conversions
        }

    async def create_campaign(
        self,
        client_id: str,
        platform: Platform,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Universal campaign creation for any platform.

        Args:
            client_id: The client/law firm ID
            platform: The advertising platform
            params: Campaign parameters (budget, targeting, creative, etc.)

        Returns:
            Campaign creation result with ID and status
        """
        # 1. Validate platform and parameters
        self._validate_platform(platform)
        self._validate_campaign_params(platform, params)

        # 2. Get client's platform credentials
        credentials = await self._get_client_credentials(client_id, platform)
        if not credentials:
            raise ValueError(f"No {platform} credentials found for client {client_id}")

        # 3. Transform params to platform-specific format
        platform_params = self._transform_to_platform_format(platform, params)

        # 4. Get platform connector and execute
        connector = self.connectors.get(platform)
        if not connector:
            raise NotImplementedError(f"Platform {platform} connector not implemented")

        # 5. Create campaign with error handling
        try:
            with connector.authenticate(credentials):
                campaign_result = await connector.create_campaign(platform_params)
        except Exception as e:
            await self._log_platform_error(client_id, platform, str(e))
            raise

        # 6. Store campaign in unified format
        unified_campaign = self._transform_to_unified_format(platform, campaign_result)
        await self._store_campaign(client_id, platform, unified_campaign)

        # 7. Track usage for billing
        await self._track_usage(client_id, 'campaign_creation', platform)

        return unified_campaign

    async def optimize_campaign(
        self,
        client_id: str,
        campaign_id: str,
        optimization_type: str = 'performance'
    ) -> Dict[str, Any]:
        """
        Universal campaign optimization - works for ANY platform.

        Args:
            client_id: The client/law firm ID
            campaign_id: The campaign to optimize
            optimization_type: Type of optimization to apply

        Returns:
            Optimization results and applied changes
        """
        # 1. Get campaign details
        campaign = await self._get_campaign(campaign_id)
        platform = campaign['platform']

        # 2. Get performance metrics
        metrics = await self._get_campaign_metrics(campaign_id, days=7)

        # 3. Apply optimization strategy
        strategy = self.optimization_strategies.get(
            optimization_type,
            self._optimize_for_performance
        )
        optimizations = await strategy(campaign, metrics)

        # 4. Apply optimizations through platform connector
        connector = self.connectors[platform]
        credentials = await self._get_client_credentials(client_id, platform)

        with connector.authenticate(credentials):
            result = await connector.apply_optimizations(
                campaign['platform_campaign_id'],
                optimizations
            )

        # 5. Log optimization
        await self._log_optimization(client_id, campaign_id, optimizations, result)

        return {
            'campaign_id': campaign_id,
            'platform': platform,
            'optimizations_applied': optimizations,
            'result': result,
            'timestamp': datetime.utcnow().isoformat()
        }

    async def get_metrics(
        self,
        client_id: str,
        platform: Optional[Platform] = None,
        date_range: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """
        Get metrics across platforms or for specific platform.

        Args:
            client_id: The client/law firm ID
            platform: Optional specific platform
            date_range: Date range for metrics

        Returns:
            Unified metrics across platforms
        """
        if platform:
            platforms = [platform]
        else:
            # Get all platforms client has campaigns on
            platforms = await self._get_client_platforms(client_id)

        # Gather metrics from all platforms in parallel
        tasks = []
        for plat in platforms:
            tasks.append(self._get_platform_metrics(client_id, plat, date_range))

        platform_metrics = await asyncio.gather(*tasks)

        # Combine into unified metrics
        return self._combine_metrics(platform_metrics)

    async def _optimize_for_performance(
        self,
        campaign: Dict[str, Any],
        metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Performance optimization strategy - works across all platforms."""
        optimizations = {}

        # Universal optimization logic
        if metrics['ctr'] < 0.01:  # CTR below 1%
            optimizations['bid_adjustment'] = 1.1  # Increase bid by 10%
            optimizations['ad_rotation'] = 'optimize_for_clicks'

        if metrics['conversion_rate'] < 0.02:  # Below 2% conversion
            optimizations['targeting_expansion'] = False
            optimizations['audience_refinement'] = True

        if metrics['cpa'] > campaign.get('target_cpa', float('inf')):
            optimizations['bid_adjustment'] = 0.9  # Decrease bid by 10%

        return optimizations

    async def _optimize_for_budget(
        self,
        campaign: Dict[str, Any],
        metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Budget optimization strategy."""
        optimizations = {}

        spend_rate = metrics['spend'] / metrics['days']
        budget_daily = campaign['budget_daily']

        if spend_rate < budget_daily * 0.8:  # Underspending
            optimizations['bid_adjustment'] = 1.15
            optimizations['targeting_expansion'] = True
        elif spend_rate > budget_daily:  # Overspending
            optimizations['bid_adjustment'] = 0.85
            optimizations['dayparting'] = True

        return optimizations

    async def _optimize_for_reach(
        self,
        campaign: Dict[str, Any],
        metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Reach optimization strategy."""
        return {
            'targeting_expansion': True,
            'lookalike_audience': True,
            'placement_expansion': True,
            'bid_strategy': 'maximize_reach'
        }

    async def _optimize_for_conversions(
        self,
        campaign: Dict[str, Any],
        metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Conversion optimization strategy."""
        return {
            'bid_strategy': 'target_cpa',
            'conversion_window': '7_days_click_1_day_view',
            'audience_refinement': True,
            'negative_keywords': True
        }

    def _transform_to_platform_format(
        self,
        platform: Platform,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Transform universal params to platform-specific format."""
        # Platform-specific transformations
        if platform == Platform.GOOGLE:
            return {
                'campaign': {
                    'name': params['name'],
                    'budget': {
                        'amount_micros': int(params['budget'] * 1_000_000),
                        'delivery_method': 'STANDARD'
                    },
                    'bidding_strategy': params.get('bid_strategy', 'MAXIMIZE_CONVERSIONS'),
                    'targeting': self._transform_targeting_for_google(params.get('targeting', {}))
                }
            }
        elif platform == Platform.FACEBOOK:
            return {
                'name': params['name'],
                'objective': params.get('objective', 'CONVERSIONS'),
                'daily_budget': int(params['budget'] * 100),  # In cents
                'targeting': self._transform_targeting_for_facebook(params.get('targeting', {}))
            }
        # Add more platform transformations as needed

        return params

    def _transform_to_unified_format(
        self,
        platform: Platform,
        platform_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Transform platform-specific result to unified format."""
        unified = {
            'platform': platform,
            'created_at': datetime.utcnow().isoformat(),
            'status': 'active'
        }

        if platform == Platform.GOOGLE:
            unified.update({
                'platform_campaign_id': platform_result.get('resource_name'),
                'name': platform_result.get('name'),
                'budget': platform_result.get('campaign_budget', {}).get('amount_micros', 0) / 1_000_000
            })
        elif platform == Platform.FACEBOOK:
            unified.update({
                'platform_campaign_id': platform_result.get('id'),
                'name': platform_result.get('name'),
                'budget': platform_result.get('daily_budget', 0) / 100
            })

        return unified

    # Helper methods
    async def _get_client_credentials(self, client_id: str, platform: Platform) -> Dict[str, Any]:
        """Get client's platform credentials from secure storage."""
        # Implementation depends on your credential storage
        pass

    async def _store_campaign(self, client_id: str, platform: Platform, campaign: Dict[str, Any]):
        """Store campaign in database."""
        # Implementation depends on your database
        pass

    async def _track_usage(self, client_id: str, action: str, platform: Platform):
        """Track usage for billing purposes."""
        # Implementation depends on your billing system
        pass

    def _validate_platform(self, platform: Platform):
        """Validate platform is supported."""
        if platform not in self.platform_configs:
            raise ValueError(f"Platform {platform} not supported")

    def _validate_campaign_params(self, platform: Platform, params: Dict[str, Any]):
        """Validate campaign parameters for platform."""
        required = ['name', 'budget']
        for field in required:
            if field not in params:
                raise ValueError(f"Missing required field: {field}")