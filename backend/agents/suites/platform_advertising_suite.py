"""Platform Advertising Suite - Consolidated Marketing Platform Agents.

This suite consolidates 8+ platform-specific advertising agents (Google, Facebook, Instagram,
LinkedIn, Twitter, TikTok, Pinterest, YouTube) into a unified system while preserving
all platform-specific functionality.

Consolidated Agents:
- GoogleAdsAgent -> Google Search, Display, Shopping campaigns
- FacebookAdsAgent -> Facebook advertising with Meta integration
- InstagramAdsAgent -> Instagram advertising via Meta Business
- LinkedInAdsAgent -> LinkedIn professional advertising
- TwitterAdsAgent -> Twitter/X advertising campaigns
- TikTokAdsAgent -> TikTok for Business advertising
- PinterestAdsAgent -> Pinterest business advertising
- YouTubeAdsAgent -> YouTube advertising via Google Ads
"""

import asyncio
import json
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from ..base.unified_base_agent import (
    AgentCapability,
    AgentCategory,
    PlatformType,
    UnifiedBaseAgent,
)
from ..mixins.platform_mixins import (
    AudienceTargetingMixin,
    BiddingStrategy,
    BudgetOptimizationMixin,
    CampaignManagementMixin,
    CampaignObjective,
    CreativeManagementMixin,
    PerformanceTrackingMixin,
)
from ..registry.agent_registry import register_agent

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    import logging

    logger = logging.getLogger(__name__)


class PlatformSpecialization(Enum):
    """Platform specializations within the advertising suite."""

    SEARCH_ADVERTISING = "search_advertising"  # Google Ads
    SOCIAL_MEDIA_ADVERTISING = "social_media_advertising"  # Facebook, Instagram
    PROFESSIONAL_ADVERTISING = "professional_advertising"  # LinkedIn
    VIDEO_ADVERTISING = "video_advertising"  # YouTube, TikTok
    VISUAL_DISCOVERY = "visual_discovery"  # Pinterest
    MICROBLOGGING_ADS = "microblogging_ads"  # Twitter/X


class UnifiedPlatformAgent(
    UnifiedBaseAgent,
    AudienceTargetingMixin,
    CampaignManagementMixin,
    CreativeManagementMixin,
    PerformanceTrackingMixin,
    BudgetOptimizationMixin,
):
    """Unified agent for all advertising platforms with platform-specific optimization."""

    def __init__(
        self,
        platform: PlatformType,
        specialization: PlatformSpecialization,
        **kwargs,
    ):
        """Initialize unified platform agent."""
        self.platform = platform
        self.specialization = specialization

        # Platform-specific configuration
        platform_config = self._get_platform_config(platform)

        super().__init__(
            name=f"{platform.value}_ads_agent",
            specialty=f"{platform.value.title()} Advertising Specialist",
            category=AgentCategory.MARKETING_PLATFORMS,
            capabilities=self._get_platform_capabilities(platform),
            platforms=[platform],
            custom_config=platform_config,
            **kwargs,
        )

        # Platform-specific tools and services
        self.platform_api = self._initialize_platform_api(platform)
        self.creative_specs = self._load_creative_specifications(platform)
        self.targeting_options = self._load_targeting_options(platform)

        logger.info(
            f"Initialized {platform.value} advertising agent with "
            f"specialization: {specialization.value}",
        )

    def _get_platform_config(self, platform: PlatformType) -> Dict[str, Any]:
        """Get platform-specific configuration."""
        configs = {
            PlatformType.GOOGLE: {
                "api_version": "v15",
                "campaign_types": ["search", "display", "shopping", "performance_max"],
                "min_daily_budget": 10.0,
                "max_daily_budget": 50000.0,
                "supported_objectives": [
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.CONVERSIONS,
                    CampaignObjective.SALES,
                    CampaignObjective.LEAD_GENERATION,
                ],
                "bidding_strategies": [
                    BiddingStrategy.MAXIMIZE_CLICKS,
                    BiddingStrategy.MAXIMIZE_CONVERSIONS,
                    BiddingStrategy.TARGET_CPA,
                    BiddingStrategy.TARGET_ROAS,
                    BiddingStrategy.MANUAL_CPC,
                ],
            },
            PlatformType.FACEBOOK: {
                "api_version": "v18.0",
                "campaign_types": [
                    "reach",
                    "traffic",
                    "engagement",
                    "leads",
                    "conversions",
                ],
                "min_daily_budget": 1.0,
                "max_daily_budget": 25000.0,
                "supported_objectives": [
                    CampaignObjective.AWARENESS,
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.ENGAGEMENT,
                    CampaignObjective.LEAD_GENERATION,
                    CampaignObjective.CONVERSIONS,
                ],
                "placement_options": [
                    "facebook_feed",
                    "facebook_right_column",
                    "facebook_instant_articles",
                    "facebook_instream_videos",
                    "facebook_marketplace",
                    "facebook_stories",
                ],
            },
            PlatformType.INSTAGRAM: {
                "api_version": "v18.0",
                "campaign_types": [
                    "reach",
                    "traffic",
                    "engagement",
                    "leads",
                    "conversions",
                ],
                "min_daily_budget": 1.0,
                "max_daily_budget": 25000.0,
                "supported_objectives": [
                    CampaignObjective.BRAND_AWARENESS,
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.ENGAGEMENT,
                    CampaignObjective.CONVERSIONS,
                ],
                "placement_options": [
                    "instagram_feed",
                    "instagram_stories",
                    "instagram_reels",
                    "instagram_explore",
                    "instagram_shop",
                ],
                "creative_formats": ["image", "video", "carousel", "collection"],
            },
            PlatformType.LINKEDIN: {
                "api_version": "v2",
                "campaign_types": ["awareness", "consideration", "conversion"],
                "min_daily_budget": 10.0,
                "max_daily_budget": 10000.0,
                "supported_objectives": [
                    CampaignObjective.BRAND_AWARENESS,
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.LEAD_GENERATION,
                    CampaignObjective.CONVERSIONS,
                ],
                "targeting_specialties": [
                    "job_title",
                    "company_size",
                    "industry",
                    "skills",
                    "education",
                    "professional_interests",
                ],
            },
            PlatformType.TIKTOK: {
                "api_version": "v1.3",
                "campaign_types": ["reach", "traffic", "video_views", "conversions"],
                "min_daily_budget": 20.0,
                "max_daily_budget": 50000.0,
                "supported_objectives": [
                    CampaignObjective.REACH,
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.VIDEO_VIEWS,
                    CampaignObjective.CONVERSIONS,
                    CampaignObjective.APP_INSTALLS,
                ],
                "creative_requirements": {
                    "video_duration": {"min": 5, "max": 60},
                    "aspect_ratio": "9:16",
                    "resolution": "720x1280",
                },
            },
            PlatformType.YOUTUBE: {
                "api_version": "v15",  # Via Google Ads
                "campaign_types": ["video_reach", "video_action", "video_awareness"],
                "min_daily_budget": 10.0,
                "max_daily_budget": 50000.0,
                "supported_objectives": [
                    CampaignObjective.BRAND_AWARENESS,
                    CampaignObjective.REACH,
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.VIDEO_VIEWS,
                    CampaignObjective.CONVERSIONS,
                ],
                "ad_formats": [
                    "skippable_in_stream",
                    "non_skippable_in_stream",
                    "video_discovery",
                    "bumper",
                    "masthead",
                ],
            },
            PlatformType.PINTEREST: {
                "api_version": "v5",
                "campaign_types": ["awareness", "consideration", "conversion"],
                "min_daily_budget": 1.0,
                "max_daily_budget": 10000.0,
                "supported_objectives": [
                    CampaignObjective.BRAND_AWARENESS,
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.CONVERSIONS,
                ],
                "creative_formats": ["standard_pin", "carousel", "shopping", "video"],
            },
            PlatformType.TWITTER: {
                "api_version": "v2",
                "campaign_types": ["reach", "traffic", "engagement", "conversions"],
                "min_daily_budget": 1.0,
                "max_daily_budget": 25000.0,
                "supported_objectives": [
                    CampaignObjective.AWARENESS,
                    CampaignObjective.TRAFFIC,
                    CampaignObjective.ENGAGEMENT,
                    CampaignObjective.CONVERSIONS,
                ],
                "ad_formats": [
                    "promoted_tweets",
                    "promoted_accounts",
                    "promoted_trends",
                ],
            },
        }

        return configs.get(platform, {})

    def _get_platform_capabilities(
        self,
        platform: PlatformType,
    ) -> List[AgentCapability]:
        """Get platform-specific capabilities."""
        base_capabilities = [
            AgentCapability.CAMPAIGN_CREATION,
            AgentCapability.CAMPAIGN_OPTIMIZATION,
            AgentCapability.AUDIENCE_TARGETING,
            AgentCapability.PERFORMANCE_ANALYSIS,
            AgentCapability.BUDGET_OPTIMIZATION,
        ]

        platform_specific = {
            PlatformType.GOOGLE: [
                AgentCapability.KEYWORD_RESEARCH,
                AgentCapability.A_B_TESTING,
            ],
            PlatformType.FACEBOOK: [
                AgentCapability.CREATIVE_GENERATION,
                AgentCapability.A_B_TESTING,
            ],
            PlatformType.INSTAGRAM: [
                AgentCapability.CREATIVE_GENERATION,
                AgentCapability.CONTENT_CREATION,
            ],
            PlatformType.LINKEDIN: [
                AgentCapability.CONTENT_CREATION,
            ],
            PlatformType.TIKTOK: [
                AgentCapability.CREATIVE_GENERATION,
                AgentCapability.CONTENT_CREATION,
            ],
            PlatformType.YOUTUBE: [
                AgentCapability.CREATIVE_GENERATION,
                AgentCapability.CONTENT_CREATION,
            ],
        }

        return base_capabilities + platform_specific.get(platform, [])

    def _initialize_platform_api(self, platform: PlatformType) -> Any | None:
        """Initialize platform-specific API client."""
        # Mock API initialization - replace with actual API clients
        api_configs = {
            PlatformType.GOOGLE: "GoogleAdsAPI",
            PlatformType.FACEBOOK: "FacebookAPI",
            PlatformType.INSTAGRAM: "InstagramAPI",
            PlatformType.LINKEDIN: "LinkedInAPI",
            PlatformType.TIKTOK: "TikTokAPI",
            PlatformType.YOUTUBE: "YouTubeAPI",
            PlatformType.PINTEREST: "PinterestAPI",
            PlatformType.TWITTER: "TwitterAPI",
        }

        api_class = api_configs.get(platform)
        if api_class:
            logger.info(f"Initialized {api_class} for {platform.value}")
            return {"api_class": api_class, "initialized": True}

        return None

    def _load_creative_specifications(self, platform: PlatformType) -> dict[str, Any]:
        """Load platform-specific creative specifications."""
        specs = {
            PlatformType.GOOGLE: {
                "text_ads": {
                    "headlines": {"count": 3, "max_length": 30},
                    "descriptions": {"count": 2, "max_length": 90},
                },
                "image_ads": {
                    "formats": ["jpg", "png"],
                    "max_size": "5MB",
                    "dimensions": [(1200, 628), (300, 250), (728, 90)],
                },
            },
            PlatformType.FACEBOOK: {
                "image_ads": {
                    "formats": ["jpg", "png"],
                    "max_size": "30MB",
                    "recommended_resolution": (1080, 1080),
                    "text_overlay_limit": "20%",
                },
                "video_ads": {
                    "formats": ["mp4", "mov"],
                    "max_size": "4GB",
                    "max_duration": 240,
                    "recommended_duration": 15,
                },
            },
            PlatformType.INSTAGRAM: {
                "feed_posts": {
                    "aspect_ratios": ["1:1", "4:5", "16:9"],
                    "max_size": "30MB",
                },
                "stories": {
                    "aspect_ratio": "9:16",
                    "resolution": (1080, 1920),
                    "duration": {"min": 1, "max": 15},
                },
                "reels": {
                    "aspect_ratio": "9:16",
                    "duration": {"min": 3, "max": 90},
                    "resolution": (1080, 1920),
                },
            },
            PlatformType.LINKEDIN: {
                "sponsored_content": {
                    "image_formats": ["jpg", "png"],
                    "image_size": {"min": (1200, 627), "max": (1200, 627)},
                    "text_length": {"headline": 150, "description": 600},
                },
                "message_ads": {
                    "subject_length": 60,
                    "message_length": 500,
                },
            },
            PlatformType.TIKTOK: {
                "video_ads": {
                    "aspect_ratio": "9:16",
                    "resolution": {"min": (540, 960), "recommended": (720, 1280)},
                    "duration": {"min": 5, "max": 60},
                    "file_size": {"max": "500MB"},
                    "formats": ["mp4", "mov", "mpeg", "3gp", "avi"],
                },
            },
            PlatformType.YOUTUBE: {
                "video_ads": {
                    "skippable_instream": {"duration": {"min": 12, "max": None}},
                    "non_skippable_instream": {"duration": {"min": 6, "max": 15}},
                    "bumper": {"duration": 6},
                    "video_discovery": {"thumbnail_required": True},
                },
            },
            PlatformType.PINTEREST: {
                "standard_pins": {
                    "aspect_ratio": "2:3",
                    "resolution": (1000, 1500),
                    "file_size": {"max": "32MB"},
                },
                "video_pins": {
                    "aspect_ratios": ["1:1", "9:16", "2:3"],
                    "duration": {"min": 4, "max": 15},
                },
            },
            PlatformType.TWITTER: {
                "promoted_tweets": {
                    "text_limit": 280,
                    "image_formats": ["jpg", "png", "webp"],
                    "video_formats": ["mp4", "mov"],
                    "max_file_size": {"image": "5MB", "video": "512MB"},
                },
            },
        }

        return specs.get(platform, {})

    def _load_targeting_options(self, platform: PlatformType) -> dict[str, List[str]]:
        """Load platform-specific targeting options."""
        targeting = {
            PlatformType.GOOGLE: {
                "demographics": [
                    "age",
                    "gender",
                    "parental_status",
                    "household_income",
                ],
                "interests": [
                    "affinity_audiences",
                    "in_market_audiences",
                    "custom_intent",
                ],
                "keywords": [
                    "broad_match",
                    "phrase_match",
                    "exact_match",
                    "negative_keywords",
                ],
                "placements": ["search_network", "display_network", "youtube", "gmail"],
            },
            PlatformType.FACEBOOK: {
                "demographics": ["age", "gender", "education", "relationship", "work"],
                "interests": [
                    "business_industry",
                    "entertainment",
                    "fitness",
                    "food_drink",
                ],
                "behaviors": ["purchase_behavior", "device_usage", "travel"],
                "connections": ["friends_of_fans", "exclude_fans", "app_users"],
            },
            PlatformType.LINKEDIN: {
                "professional": [
                    "job_title",
                    "job_function",
                    "seniority",
                    "company_name",
                    "company_size",
                    "industry",
                    "skills",
                    "education",
                ],
                "demographics": ["age", "gender", "location"],
                "interests": ["member_groups", "member_interests"],
            },
            PlatformType.TIKTOK: {
                "demographics": ["age", "gender", "location"],
                "interests": ["business", "education", "entertainment", "fitness"],
                "behaviors": ["device_activity", "hashtag_interaction"],
                "custom_audiences": [
                    "customer_file",
                    "website_traffic",
                    "app_activity",
                ],
            },
        }

        return targeting.get(platform, {})

    async def create_platform_campaign(
        self,
        campaign_name: str,
        objective: CampaignObjective,
        budget: float,
        target_audience: dict[str, Any],
        creative_assets: Optional[Dict[str, Any]] = None,
        advanced_settings: Optional[Dict[str, Any]] = None,
        workspace_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create platform-specific campaign with optimizations."""
        try:
            # Validate platform-specific requirements
            validation_result = self._validate_campaign_requirements(
                objective,
                budget,
                target_audience,
                creative_assets,
            )

            if not validation_result["valid"]:
                return self.create_error_response(
                    f"Campaign validation failed: {validation_result['errors']}",
                    "create_platform_campaign",
                )

            # Create campaign structure
            campaign_structure = self.create_campaign_structure(
                campaign_name=campaign_name,
                objective=objective,
                budget_amount=budget,
                target_audiences=self._optimize_targeting_for_platform(target_audience),
            )

            # Add platform-specific optimizations
            optimized_campaign = await self._apply_platform_optimizations(
                campaign_structure,
                advanced_settings or {},
            )

            # Create campaign record
            campaign_record = await self.create_campaign_record(
                workspace_id or "default",
                optimized_campaign["campaign"],
            )

            if not campaign_record.get("success", True):
                return campaign_record

            # Track metrics
            self.update_metrics("campaigns_created")

            return self.create_success_response(
                {
                    "campaign_id": campaign_record["data"]["campaign_id"],
                    "platform": self.platform.value,
                    "campaign_structure": optimized_campaign,
                    "estimated_reach": self._estimate_campaign_reach(target_audience),
                    "optimization_applied": True,
                },
                f"Campaign created successfully on {self.platform.value}",
                {
                    "platform_api": self.platform_api is not None,
                    "creative_specs_validated": True,
                    "targeting_optimized": True,
                },
            )

        except Exception as e:
            logger.error(f"Platform campaign creation failed: {e}")
            return await self.handle_error(e, "create_platform_campaign")

    def _validate_campaign_requirements(
        self,
        objective: CampaignObjective,
        budget: float,
        target_audience: dict[str, Any],
        creative_assets: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Validate campaign meets platform requirements."""
        errors = []

        # Budget validation
        min_budget = self.custom_config.get("min_daily_budget", 1.0)
        max_budget = self.custom_config.get("max_daily_budget", 50000.0)

        if budget < min_budget:
            errors.append(
                f"Budget ${budget} below minimum ${min_budget} for {self.platform.value}",
            )
        elif budget > max_budget:
            errors.append(
                f"Budget ${budget} exceeds maximum ${max_budget} for {self.platform.value}",
            )

        # Objective validation
        supported_objectives = self.custom_config.get("supported_objectives", [])
        if supported_objectives and objective not in supported_objectives:
            errors.append(
                f"Objective {objective.value} not supported on {self.platform.value}",
            )

        # Audience validation
        if not target_audience:
            errors.append("Target audience is required")
        else:
            # Platform-specific audience validation
            platform_errors = self._validate_platform_audience(target_audience)
            errors.extend(platform_errors)

        # Creative validation
        if creative_assets:
            creative_errors = self._validate_creative_assets(creative_assets)
            errors.extend(creative_errors)

        return {
            "valid": len(errors) == 0,
            "errors": errors,
        }

    def _validate_platform_audience(self, audience: dict[str, Any]) -> List[str]:
        """Validate audience targeting for platform."""
        errors = []

        # Platform-specific audience validation logic
        if self.platform == PlatformType.LINKEDIN:
            # LinkedIn requires professional targeting
            if not any(
                key in audience for key in ["job_title", "company_size", "industry"]
            ):
                errors.append(
                    "LinkedIn campaigns should include professional targeting",
                )

        elif self.platform == PlatformType.TIKTOK:
            # TikTok has specific age restrictions
            if audience.get("demographics", {}).get("age_min", 18) < 13:
                errors.append("TikTok minimum age targeting is 13")

        return errors

    def _validate_creative_assets(self, creative_assets: dict[str, Any]) -> List[str]:
        """Validate creative assets meet platform specifications."""
        errors = []

        platform_specs = self.creative_specs

        if "images" in creative_assets:
            for image in creative_assets["images"]:
                # Validate image specifications
                if "format" in image and platform_specs.get("image_ads", {}).get(
                    "formats",
                ):
                    if image["format"] not in platform_specs["image_ads"]["formats"]:
                        errors.append(f"Image format {image['format']} not supported")

        if "videos" in creative_assets:
            for video in creative_assets["videos"]:
                # Validate video specifications
                if "duration" in video and platform_specs.get("video_ads", {}).get(
                    "max_duration",
                ):
                    if video["duration"] > platform_specs["video_ads"]["max_duration"]:
                        errors.append(
                            f"Video duration {video['duration']}s exceeds limit",
                        )

        return errors

    def _optimize_targeting_for_platform(
        self, target_audience: dict[str, Any]
    ) -> Dict[str, Any]:
        """Optimize targeting configuration for specific platform."""
        optimized = target_audience.copy()

        # Platform-specific targeting optimizations
        if self.platform == PlatformType.GOOGLE:
            # Add keyword-based targeting enhancements
            if "keywords" not in optimized:
                optimized["keywords"] = self._generate_keyword_suggestions(
                    target_audience,
                )

        elif self.platform == PlatformType.FACEBOOK:
            # Optimize Facebook audience targeting
            if "detailed_targeting" not in optimized:
                optimized["detailed_targeting"] = self._optimize_facebook_interests(
                    target_audience,
                )

        elif self.platform == PlatformType.LINKEDIN:
            # Focus on professional attributes
            if "professional" not in optimized:
                optimized["professional"] = self._extract_professional_targeting(
                    target_audience,
                )

        return optimized

    def _generate_keyword_suggestions(self, audience: dict[str, Any]) -> List[str]:
        """Generate keyword suggestions for Google Ads."""
        interests = audience.get("interests", [])
        demographics = audience.get("demographics", {})

        keywords = []

        # Add interest-based keywords
        for interest in interests[:5]:  # Limit to top 5
            keywords.extend(
                [
                    interest,
                    f"{interest} services",
                    f"best {interest}",
                    f"{interest} solutions",
                ],
            )

        # Add demographic-based keywords if relevant
        if "location" in demographics:
            location = demographics["location"]
            keywords.extend([f"{kw} {location}" for kw in keywords[:3]])

        return list(set(keywords))[:20]  # Return unique keywords, max 20

    def _optimize_facebook_interests(self, audience: dict[str, Any]) -> Dict[str, Any]:
        """Optimize Facebook detailed targeting."""
        interests = audience.get("interests", [])
        behaviors = audience.get("behaviors", [])

        return {
            "interests": interests[:10],  # Facebook limit
            "behaviors": behaviors[:5],
            "and_must_also_match": [],
            "exclude": [],
        }

    def _extract_professional_targeting(
        self, audience: dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract professional targeting attributes for LinkedIn."""
        return {
            "job_titles": audience.get("job_titles", []),
            "industries": audience.get("industries", []),
            "company_sizes": audience.get("company_sizes", []),
            "seniority_levels": audience.get("seniority_levels", []),
            "skills": audience.get("skills", []),
        }

    async def _apply_platform_optimizations(
        self, campaign_structure: dict[str, Any], advanced_settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply platform-specific optimizations to campaign."""
        optimized = campaign_structure.copy()

        # Apply platform-specific optimizations
        if self.platform == PlatformType.GOOGLE:
            optimized.update(
                self._apply_google_optimizations(campaign_structure, advanced_settings),
            )
        elif self.platform == PlatformType.FACEBOOK:
            optimized.update(
                self._apply_facebook_optimizations(
                    campaign_structure,
                    advanced_settings,
                )
            )
        elif self.platform == PlatformType.LINKEDIN:
            optimized.update(
                self._apply_linkedin_optimizations(
                    campaign_structure,
                    advanced_settings,
                )
            )

        # Add universal optimizations
        optimized.update(self._apply_universal_optimizations(campaign_structure))

        return optimized

    def _apply_google_optimizations(
        self, campaign: dict[str, Any], settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply Google Ads specific optimizations."""
        return {
            "google_optimizations": {
                "smart_bidding_enabled": True,
                "responsive_search_ads": True,
                "audience_expansion": settings.get("audience_expansion", True),
                "dynamic_search_ads": settings.get("dynamic_search_ads", False),
                "ad_extensions": {
                    "sitelink_extensions": True,
                    "callout_extensions": True,
                    "structured_snippet_extensions": True,
                },
            },
        }

    def _apply_facebook_optimizations(
        self, campaign: dict[str, Any], settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply Facebook/Meta specific optimizations."""
        return {
            "facebook_optimizations": {
                "campaign_budget_optimization": True,
                "automatic_placements": settings.get("automatic_placements", True),
                "audience_network": settings.get("audience_network", True),
                "instagram_placements": settings.get("instagram_placements", True),
                "dynamic_creative": settings.get("dynamic_creative", False),
            },
        }

    def _apply_linkedin_optimizations(
        self, campaign: dict[str, Any], settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply LinkedIn specific optimizations."""
        return {
            "linkedin_optimizations": {
                "audience_expansion": settings.get("audience_expansion", False),
                "conversation_ads_enabled": settings.get("conversation_ads", False),
                "lead_gen_forms": settings.get("lead_gen_forms", True),
                "matched_audiences": settings.get("matched_audiences", True),
            },
        }

    def _apply_universal_optimizations(
        self, campaign: dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply universal optimizations across all platforms."""
        return {
            "universal_optimizations": {
                "frequency_capping": True,
                "dayparting_enabled": False,  # Can be enabled based on performance data
                "device_targeting_optimized": True,
                "conversion_tracking_enabled": True,
                "attribution_modeling": "data_driven",
            },
        }

    def _estimate_campaign_reach(
        self, target_audience: dict[str, Any]
    ) -> Dict[str, Any]:
        """Estimate campaign reach based on targeting."""
        # Mock reach estimation (replace with actual platform API calls)
        base_reach = {
            PlatformType.GOOGLE: 4000000000,  # Google search users
            PlatformType.FACEBOOK: 2900000000,  # Facebook MAU
            PlatformType.INSTAGRAM: 2000000000,  # Instagram MAU
            PlatformType.LINKEDIN: 900000000,  # LinkedIn members
            PlatformType.TIKTOK: 1600000000,  # TikTok MAU
            PlatformType.YOUTUBE: 2700000000,  # YouTube MAU
            PlatformType.PINTEREST: 400000000,  # Pinterest MAU
            PlatformType.TWITTER: 450000000,  # Twitter MAU
        }

        platform_reach = base_reach.get(self.platform, 100000000)

        # Apply targeting factors (simplified estimation)
        targeting_factor = 1.0

        if target_audience.get("demographics"):
            targeting_factor *= 0.3  # Demographics narrow reach

        if target_audience.get("interests"):
            targeting_factor *= 0.2  # Interests narrow reach further

        if target_audience.get("location"):
            targeting_factor *= 0.1  # Location targeting

        estimated_reach = int(platform_reach * targeting_factor)

        return {
            "estimated_reach": estimated_reach,
            "platform_total_reach": platform_reach,
            "targeting_factor": targeting_factor,
            "reach_quality": "high" if targeting_factor < 0.1 else "medium",
        }

    async def optimize_existing_campaign(
        self,
        campaign_id: str,
        optimization_goals: list[str],
        performance_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Optimize existing campaign with platform-specific strategies."""
        try:
            if not performance_data:
                # Fetch performance data
                performance_data = await self._fetch_campaign_performance(campaign_id)

            # Apply optimization strategies
            optimizations = await self._generate_platform_optimizations(
                campaign_id,
                optimization_goals,
                performance_data,
            )

            # Implement optimizations
            implementation_result = await self._implement_optimizations(
                campaign_id,
                optimizations,
            )

            self.update_metrics("campaigns_optimized")

            return self.create_success_response(
                {
                    "campaign_id": campaign_id,
                    "optimizations_applied": optimizations,
                    "implementation_result": implementation_result,
                    "expected_improvement": self._calculate_expected_improvement(
                        optimizations,
                    ),
                },
                "Campaign optimization completed successfully",
            )

        except Exception as e:
            logger.error(f"Campaign optimization failed: {e}")
            return await self.handle_error(e, "optimize_existing_campaign")

    async def _fetch_campaign_performance(self, campaign_id: str) -> dict[str, Any]:
        """Fetch campaign performance data from platform."""
        # Mock performance data - replace with actual API calls
        return {
            "impressions": 10000,
            "clicks": 500,
            "ctr": 5.0,
            "cost": 250.0,
            "cpc": 0.50,
            "conversions": 25,
            "conversion_rate": 5.0,
            "roas": 3.2,
        }

    async def _generate_platform_optimizations(
        self,
        campaign_id: str,
        goals: list[str],
        performance: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Generate platform-specific optimization recommendations."""
        optimizations = []

        # Universal optimizations
        universal_opts = self.optimize_bidding_strategy(
            performance,
            "conversions",
            {"target_cpa": 50.0},
        )
        optimizations.append(
            {
                "type": "bidding_strategy",
                "recommendations": universal_opts,
            },
        )

        # Platform-specific optimizations
        if self.platform == PlatformType.GOOGLE:
            optimizations.extend(self._get_google_specific_optimizations(performance))
        elif self.platform == PlatformType.FACEBOOK:
            optimizations.extend(self._get_facebook_specific_optimizations(performance))

        return optimizations

    def _get_google_specific_optimizations(
        self, performance: dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get Google Ads specific optimization recommendations."""
        optimizations = []

        if performance.get("ctr", 0) < 2.0:
            optimizations.append(
                {
                    "type": "ad_copy_optimization",
                    "recommendation": "Improve ad copy and headlines for better CTR",
                    "expected_impact": "15-25% CTR improvement",
                },
            )

        if performance.get("quality_score", 5) < 7:
            optimizations.append(
                {
                    "type": "quality_score_improvement",
                    "recommendation": "Optimize landing pages and ad relevance",
                    "expected_impact": "10-20% cost reduction",
                },
            )

        return optimizations

    def _get_facebook_specific_optimizations(
        self, performance: dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get Facebook/Meta specific optimization recommendations."""
        optimizations = []

        if performance.get("frequency", 1) > 3:
            optimizations.append(
                {
                    "type": "audience_refresh",
                    "recommendation": "Expand audience or refresh creatives to reduce frequency",
                    "expected_impact": "10-15% performance improvement",
                },
            )

        if performance.get("relevance_score", 5) < 7:
            optimizations.append(
                {
                    "type": "creative_optimization",
                    "recommendation": "Test new creative formats and messaging",
                    "expected_impact": "20-30% engagement improvement",
                },
            )

        return optimizations

    async def _implement_optimizations(
        self, campaign_id: str, optimizations: list[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Implement optimization recommendations."""
        # Mock implementation - replace with actual API calls
        implemented = []
        failed = []

        for optimization in optimizations:
            try:
                # Simulate API call to implement optimization
                implemented.append(
                    {
                        "type": optimization["type"],
                        "status": "implemented",
                        "timestamp": datetime.now(UTC).isoformat(),
                    },
                )
            except Exception as e:
                failed.append(
                    {
                        "type": optimization["type"],
                        "error": str(e),
                    },
                )

        return {
            "implemented": implemented,
            "failed": failed,
            "success_rate": len(implemented) / len(optimizations)
            if optimizations
            else 1.0,
        }

    def _calculate_expected_improvement(
        self, optimizations: list[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate expected performance improvement from optimizations."""
        # Simplified improvement calculation
        total_impact = 0
        impact_areas = []

        for opt in optimizations:
            if "expected_impact" in opt:
                # Extract percentage from impact string
                impact_str = opt["expected_impact"]
                import re

                percentages = re.findall(r"(\d+)-?(\d+)?%", impact_str)
                if percentages:
                    avg_impact = (
                        int(percentages[0][0])
                        + int(percentages[0][1] or percentages[0][0])
                    ) / 2
                    total_impact += avg_impact
                    impact_areas.append(opt["type"])

        return {
            "total_expected_improvement": f"{total_impact:.1f}%",
            "impact_areas": impact_areas,
            "confidence_level": "medium",
            "implementation_timeline": "7-14 days for full impact",
        }


# Factory function to create platform-specific agents
def create_platform_agent(platform: PlatformType, **kwargs) -> UnifiedPlatformAgent:
    """Factory function to create platform-specific advertising agents."""
    specialization_mapping = {
        PlatformType.GOOGLE: PlatformSpecialization.SEARCH_ADVERTISING,
        PlatformType.FACEBOOK: PlatformSpecialization.SOCIAL_MEDIA_ADVERTISING,
        PlatformType.INSTAGRAM: PlatformSpecialization.SOCIAL_MEDIA_ADVERTISING,
        PlatformType.LINKEDIN: PlatformSpecialization.PROFESSIONAL_ADVERTISING,
        PlatformType.TWITTER: PlatformSpecialization.MICROBLOGGING_ADS,
        PlatformType.TIKTOK: PlatformSpecialization.VIDEO_ADVERTISING,
        PlatformType.YOUTUBE: PlatformSpecialization.VIDEO_ADVERTISING,
        PlatformType.PINTEREST: PlatformSpecialization.VISUAL_DISCOVERY,
    }

    specialization = specialization_mapping.get(
        platform,
        PlatformSpecialization.SOCIAL_MEDIA_ADVERTISING,
    )

    agent = UnifiedPlatformAgent(
        platform=platform,
        specialization=specialization,
        **kwargs,
    )

    # Register with global registry
    register_agent(agent, auto_activate=True)

    return agent


# Pre-configured platform agents for common use cases
def create_google_ads_agent(**kwargs) -> UnifiedPlatformAgent:
    """Create Google Ads agent with search advertising specialization."""
    return create_platform_agent(PlatformType.GOOGLE, **kwargs)


def create_facebook_ads_agent(**kwargs) -> UnifiedPlatformAgent:
    """Create Facebook Ads agent with social media advertising specialization."""
    return create_platform_agent(PlatformType.FACEBOOK, **kwargs)


def create_instagram_ads_agent(**kwargs) -> UnifiedPlatformAgent:
    """Create Instagram Ads agent with social media advertising specialization."""
    return create_platform_agent(PlatformType.INSTAGRAM, **kwargs)


def create_linkedin_ads_agent(**kwargs) -> UnifiedPlatformAgent:
    """Create LinkedIn Ads agent with professional advertising specialization."""
    return create_platform_agent(PlatformType.LINKEDIN, **kwargs)


def create_tiktok_ads_agent(**kwargs) -> UnifiedPlatformAgent:
    """Create TikTok Ads agent with video advertising specialization."""
    return create_platform_agent(PlatformType.TIKTOK, **kwargs)


def create_youtube_ads_agent(**kwargs) -> UnifiedPlatformAgent:
    """Create YouTube Ads agent with video advertising specialization."""
    return create_platform_agent(PlatformType.YOUTUBE, **kwargs)
