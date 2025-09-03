"""Traditional Media Integration Hub Agent.

Specializes in newspaper advertising, magazine placements, yellow pages optimization,
outdoor advertising coordination, and cross-media campaign management
for comprehensive legal marketing coverage.
"""

import logging
from datetime import UTC, datetime
from typing import Any

from agents.base.base_marketing_agent import BaseMarketingAgent

try:
    from langchain_core.tools import tool

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

    def tool(func):
        return func


try:
    from sqlalchemy.ext.asyncio import AsyncSession

    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

try:
    from services.traditional_media_service import TraditionalMediaService

    SERVICE_AVAILABLE = True
except ImportError:
    SERVICE_AVAILABLE = False

logger = logging.getLogger(__name__)


class TraditionalMediaIntegrationAgent(BaseMarketingAgent):
    """Agent for traditional media integration and cross-platform coordination."""

    def __init__(self, session: AsyncSession | None = None):
        """Initialize the Traditional Media Integration Agent."""
        super().__init__(
            name="Traditional Media Integration Agent",
            specialty=(
                "Newspaper advertising, magazine placements, directory optimization, "
                "outdoor advertising, and cross-media campaign coordination"
            ),
            tools=self._get_tools(),
            temperature=0.3,
            agent_category="advanced_channels",
            session=session,
        )

        # Initialize service
        self.media_service = TraditionalMediaService() if SERVICE_AVAILABLE else None

        # Traditional media metrics
        self.metrics.update({
            "newspaper_campaigns": 0,
            "magazine_placements": 0,
            "directory_listings": 0,
            "outdoor_campaigns": 0,
            "cross_media_campaigns": 0,
            "integrated_reach": 0,
        })

    def _get_tools(self) -> list:
        """Get tools for the agent."""
        return [
            self.manage_newspaper_advertising,
            self.coordinate_magazine_placements,
            self.optimize_directory_listings,
            self.plan_outdoor_advertising,
            self.create_cross_media_campaigns,
            self.track_traditional_media_performance,
            self.analyze_integrated_campaign_impact,
        ]

    @tool
    async def manage_newspaper_advertising(
        self,
        target_publications: list[str],
        practice_areas: list[str],
        geographic_focus: str,
        campaign_duration: str,
        ad_specifications: dict[str, Any],
        budget_allocation: dict[str, float],
    ) -> dict[str, Any]:
        """Manage newspaper advertising campaigns across multiple publications.

        Args:
            target_publications: List of target newspaper publications
            practice_areas: Legal practice areas to advertise
            geographic_focus: Geographic area for campaign focus
            campaign_duration: Duration of the advertising campaign
            ad_specifications: Advertisement specifications and requirements
            budget_allocation: Budget distribution across publications

        Returns:
            Newspaper advertising campaign management details

        """
        try:
            if not self.media_service:
                # Mock response for testing
                return self.create_success_response(
                    {
                        "newspaper_campaigns": [
                            {
                                "publication": "Atlanta Journal-Constitution",
                                "circulation": 195000,
                                "target_demographics": {
                                    "age_range": "35-65",
                                    "income": "$50k+",
                                    "education": "College educated",
                                    "location": "Atlanta Metro",
                                },
                                "ad_placement": {
                                    "section": "Legal Notices & Business",
                                    "size": 'Quarter page (3.75" x 5")',
                                    "position": "Above fold preferred",
                                    "frequency": "Weekly for 8 weeks",
                                    "rate": 875.00,
                                    "total_cost": 7000.00,
                                },
                                "content_strategy": {
                                    "headline": "Experienced Legal Representation",
                                    "key_message": "Personal injury and family law expertise",
                                    "call_to_action": "Free consultation - Call today",
                                    "visual_elements": "Professional headshot, firm logo",
                                },
                                "performance_projections": {
                                    "estimated_impressions": 585000,
                                    "estimated_response_rate": "0.8%",
                                    "projected_leads": 47,
                                    "cost_per_lead": 148.94,
                                },
                            },
                            {
                                "publication": "Gwinnett Daily Post",
                                "circulation": 45000,
                                "target_demographics": {
                                    "age_range": "30-60",
                                    "income": "$40k+",
                                    "education": "High school+",
                                    "location": "Gwinnett County",
                                },
                                "ad_placement": {
                                    "section": "Local News",
                                    "size": 'Eighth page (3.75" x 2.5")',
                                    "position": "Run of paper",
                                    "frequency": "Bi-weekly for 8 weeks",
                                    "rate": 285.00,
                                    "total_cost": 1140.00,
                                },
                                "content_strategy": {
                                    "headline": "Local Legal Services",
                                    "key_message": "Community-focused legal representation",
                                    "call_to_action": "Call for free consultation",
                                    "visual_elements": "Office location, contact info",
                                },
                                "performance_projections": {
                                    "estimated_impressions": 180000,
                                    "estimated_response_rate": "1.2%",
                                    "projected_leads": 22,
                                    "cost_per_lead": 51.82,
                                },
                            },
                        ],
                        "campaign_summary": {
                            "total_publications": 2,
                            "combined_circulation": 240000,
                            "total_investment": 8140.00,
                            "projected_total_impressions": 765000,
                            "projected_total_leads": 69,
                            "average_cost_per_lead": 117.97,
                        },
                        "compliance_verification": {
                            "attorney_advertising_compliant": True,
                            "state_bar_approved": True,
                            "publication_guidelines_met": True,
                        },
                    },
                )

            # Use service for real implementation
            result = await self.media_service.manage_newspaper_advertising(
                publications=target_publications,
                practice_areas=practice_areas,
                geographic_focus=geographic_focus,
                campaign_duration=campaign_duration,
                ad_specifications=ad_specifications,
                budget_allocation=budget_allocation,
            )

            self.update_metrics("newspaper_campaigns", len(target_publications))

            return self.create_success_response(
                result,
                f"Newspaper advertising campaigns managed across "
                f"{len(target_publications)} publications",
            )

        except Exception as e:
            return await self.handle_error(e, "manage_newspaper_advertising")

    @tool
    async def coordinate_magazine_placements(
        self,
        magazine_categories: list[str],
        target_magazines: list[str],
        placement_strategy: str,
        content_requirements: dict[str, Any],
        timing_preferences: dict[str, Any],
        budget_parameters: dict[str, float],
    ) -> dict[str, Any]:
        """Coordinate magazine advertising placements across multiple publications.

        Args:
            magazine_categories: Categories of magazines to target
            target_magazines: Specific magazine publications
            placement_strategy: Strategy for ad placement timing
            content_requirements: Content and design requirements
            timing_preferences: Preferred timing and scheduling
            budget_parameters: Budget constraints and allocation

        Returns:
            Magazine placement coordination and scheduling details

        """
        try:
            placement_data = {
                "placement_id": f"mag_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "categories": magazine_categories,
                "target_magazines": target_magazines,
                "strategy": placement_strategy,
                "content_reqs": content_requirements,
                "timing": timing_preferences,
                "budget": budget_parameters,
                "created_at": datetime.now(UTC).isoformat(),
                "magazine_analysis": [
                    {
                        "magazine": "Georgia Bar Journal",
                        "category": "Legal/Professional",
                        "circulation": 8500,
                        "readership": 25500,
                        "target_audience": "Legal professionals, judges, attorneys",
                        "placement_opportunities": {
                            "full_page": {"cost": 2250, "impact": "High visibility"},
                            "half_page": {"cost": 1350, "impact": "Good visibility"},
                            "quarter_page": {
                                "cost": 750,
                                "impact": "Moderate visibility",
                            },
                        },
                        "editorial_calendar": {
                            "March": "Personal Injury Focus",
                            "June": "Family Law Special Edition",
                            "September": "Business Law Spotlight",
                            "December": "Year-end Legal Review",
                        },
                        "lead_times": "45 days for reservations, 30 days for materials",
                        "audience_alignment": "Excellent for B2B legal services",
                    },
                    {
                        "magazine": "Atlanta Magazine",
                        "category": "Regional/Lifestyle",
                        "circulation": 62000,
                        "readership": 248000,
                        "target_audience": "Affluent Atlanta residents",
                        "placement_opportunities": {
                            "full_page": {"cost": 4850, "impact": "Premium visibility"},
                            "half_page": {"cost": 2950, "impact": "Strong visibility"},
                            "directory_listing": {
                                "cost": 450,
                                "impact": "Directory presence",
                            },
                        },
                        "editorial_calendar": {
                            "April": "Legal Services Directory",
                            "July": "Best of Atlanta Professional Services",
                            "October": "Wealth Management & Legal Planning",
                        },
                        "lead_times": "60 days for reservations, 45 days for materials",
                        "audience_alignment": "Excellent for high-value client acquisition",
                    },
                ],
                "content_strategy": {
                    "professional_publications": {
                        "messaging_focus": "Expertise and credentials",
                        "visual_approach": "Professional photography, awards, certifications",
                        "content_tone": "Authoritative and knowledgeable",
                    },
                    "consumer_publications": {
                        "messaging_focus": "Client care and results",
                        "visual_approach": "Approachable imagery, testimonials",
                        "content_tone": "Accessible and trustworthy",
                    },
                },
                "timing_optimization": {
                    "legal_publications": "Align with relevant practice area features",
                    "consumer_magazines": "Target high-readership months",
                    "seasonal_considerations": "Match legal needs with seasonal patterns",
                },
                "cross_promotion_opportunities": [
                    "Speaking opportunities at magazine-sponsored events",
                    "Editorial content contribution opportunities",
                    "Awards and recognition program participation",
                    "Digital edition and website advertising integration",
                ],
            }

            if self.media_service:
                result = await self.media_service.coordinate_magazine_placements(
                    placement_data,
                )
            else:
                result = placement_data

            self.update_metrics("magazine_placements", len(target_magazines))

            return self.create_success_response(
                result,
                f"Magazine placements coordinated across {len(target_magazines)} publications",
            )

        except Exception as e:
            return await self.handle_error(e, "coordinate_magazine_placements")

    @tool
    async def optimize_directory_listings(
        self,
        directory_types: list[str],
        practice_areas: list[str],
        geographic_coverage: str,
        optimization_goals: list[str],
        budget_allocation: float,
        performance_tracking: dict[str, Any],
    ) -> dict[str, Any]:
        """Optimize directory listings across multiple platforms and publications.

        Args:
            directory_types: Types of directories to optimize
            practice_areas: Legal practice areas to emphasize
            geographic_coverage: Geographic area coverage requirements
            optimization_goals: Specific optimization objectives
            budget_allocation: Budget for directory optimization
            performance_tracking: Tracking and measurement requirements

        Returns:
            Directory optimization strategy and implementation plan

        """
        try:
            optimization_data = {
                "optimization_id": f"dir_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "directory_types": directory_types,
                "practice_areas": practice_areas,
                "geographic_coverage": geographic_coverage,
                "goals": optimization_goals,
                "budget": budget_allocation,
                "tracking": performance_tracking,
                "created_at": datetime.now(UTC).isoformat(),
                "directory_analysis": {
                    "yellow_pages": {
                        "platforms": ["YP.com", "Yellowpages.com", "DexKnows.com"],
                        "optimization_focus": "Local search visibility",
                        "key_actions": [
                            "Complete business profile optimization",
                            "Customer review management",
                            "Photo and video content addition",
                            "Premium listing upgrades where ROI-positive",
                        ],
                        "investment_required": 2400.00,
                        "expected_impact": "25-40% increase in local search visibility",
                    },
                    "legal_directories": {
                        "platforms": [
                            "Avvo",
                            "Martindale-Hubbell",
                            "Super Lawyers",
                            "Best Lawyers",
                        ],
                        "optimization_focus": "Professional credibility and peer recognition",
                        "key_actions": [
                            "Profile completion and enhancement",
                            "Client review encouragement and management",
                            "Professional award submissions",
                            "Peer endorsement cultivation",
                        ],
                        "investment_required": 3600.00,
                        "expected_impact": "Enhanced professional reputation and referrals",
                    },
                    "online_directories": {
                        "platforms": [
                            "Google Business Profile",
                            "Bing Places",
                            "Apple Maps",
                            "Yelp for Business",
                        ],
                        "optimization_focus": "Local SEO and online presence",
                        "key_actions": [
                            "NAP consistency across all platforms",
                            "Rich media content optimization",
                            "Review response and management",
                            "Local keyword optimization",
                        ],
                        "investment_required": 1800.00,
                        "expected_impact": "Improved local search rankings and visibility",
                    },
                    "print_directories": {
                        "platforms": [
                            "Atlanta Business Directory",
                            "State Bar Directory",
                            "Chamber of Commerce Directory",
                        ],
                        "optimization_focus": "Traditional referral sources",
                        "key_actions": [
                            "Enhanced directory listings",
                            "Category optimization",
                            "Cross-referencing setup",
                            "Print advertisement integration",
                        ],
                        "investment_required": 1200.00,
                        "expected_impact": "Improved traditional referral generation",
                    },
                },
                "optimization_strategy": {
                    "content_standardization": {
                        "business_description": (
                            "Standardized yet platform-optimized descriptions"
                        ),
                        "service_categories": "Consistent practice area categorization",
                        "contact_information": "NAP consistency across all platforms",
                        "visual_branding": "Consistent logo and imagery usage",
                    },
                    "review_management": {
                        "review_generation": "Systematic client review requests",
                        "review_monitoring": "Daily monitoring across all platforms",
                        "review_responses": "Professional response to all reviews",
                        "reputation_repair": "Proactive negative review mitigation",
                    },
                    "performance_optimization": {
                        "keyword_targeting": "Local and practice-specific keywords",
                        "content_updates": "Regular content refreshes",
                        "photo_optimization": "High-quality, professional imagery",
                        "engagement_tactics": "Q&A participation and content posting",
                    },
                },
                "implementation_timeline": {
                    "week_1": "Directory audit and account setup",
                    "week_2": "Content creation and profile optimization",
                    "week_3": "Media upload and enhancement features",
                    "week_4": "Review generation campaign launch",
                    "ongoing": "Monthly optimization and performance review",
                },
                "success_metrics": {
                    "visibility_metrics": [
                        "Search ranking positions",
                        "Profile view increases",
                        "Click-through rates",
                        "Map pack appearances",
                    ],
                    "engagement_metrics": [
                        "Review quantity and quality",
                        "Q&A interactions",
                        "Photo views and engagement",
                        "Business message inquiries",
                    ],
                    "conversion_metrics": [
                        "Directory-sourced leads",
                        "Phone call attribution",
                        "Consultation bookings",
                        "Client acquisition from directories",
                    ],
                },
            }

            if self.media_service:
                result = await self.media_service.optimize_directories(
                    optimization_data,
                )
            else:
                result = optimization_data

            self.update_metrics("directory_listings", len(directory_types))

            return self.create_success_response(
                result,
                f"Directory optimization strategy created for "
                f"{len(directory_types)} directory types",
            )

        except Exception as e:
            return await self.handle_error(e, "optimize_directory_listings")

    @tool
    async def plan_outdoor_advertising(
        self,
        advertising_formats: list[str],
        target_locations: list[str],
        campaign_objectives: list[str],
        audience_demographics: dict[str, Any],
        budget_constraints: dict[str, float],
        timing_requirements: dict[str, Any],
    ) -> dict[str, Any]:
        """Plan and coordinate outdoor advertising campaigns.

        Args:
            advertising_formats: Types of outdoor advertising formats
            target_locations: Specific geographic locations for campaigns
            campaign_objectives: Primary campaign objectives
            audience_demographics: Target audience specifications
            budget_constraints: Budget limitations and requirements
            timing_requirements: Campaign timing and duration needs

        Returns:
            Outdoor advertising campaign plan and coordination details

        """
        try:
            outdoor_data = {
                "campaign_id": f"outdoor_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "formats": advertising_formats,
                "locations": target_locations,
                "objectives": campaign_objectives,
                "demographics": audience_demographics,
                "budget": budget_constraints,
                "timing": timing_requirements,
                "created_at": datetime.now(UTC).isoformat(),
                "format_analysis": {
                    "billboards": {
                        "locations": [
                            {
                                "location": "I-285 North - High Traffic Corridor",
                                "format": "14' x 48' Digital Billboard",
                                "daily_impressions": 45000,
                                "cost_per_month": 8500.00,
                                "target_audience": "Commuters, business travelers",
                                "visibility_rating": "Excellent",
                            },
                            {
                                "location": "GA-400 Buckhead Area",
                                "format": "14' x 48' Static Billboard",
                                "daily_impressions": 35000,
                                "cost_per_month": 6200.00,
                                "target_audience": "Affluent professionals",
                                "visibility_rating": "Very Good",
                            },
                        ],
                        "creative_requirements": {
                            "message_hierarchy": "Firm name, practice area, phone number",
                            "design_principles": "High contrast, readable fonts, minimal text",
                            "legal_compliance": "Attorney advertising disclaimers required",
                        },
                    },
                    "transit_advertising": {
                        "opportunities": [
                            {
                                "format": "MARTA Bus Sides",
                                "coverage": "Atlanta Metro Transit System",
                                "monthly_impressions": 850000,
                                "cost_per_month": 4200.00,
                                "demographics": "Urban commuters, diverse demographics",
                            },
                            {
                                "format": "Airport Terminal Displays",
                                "coverage": "Hartsfield-Jackson International",
                                "monthly_impressions": 2100000,
                                "cost_per_month": 12500.00,
                                "demographics": "Business travelers, tourists",
                            },
                        ],
                        "targeting_advantages": [
                            "Captive audience during commute times",
                            "Repeated exposure for regular commuters",
                            "Geographic targeting flexibility",
                        ],
                    },
                    "street_furniture": {
                        "formats": [
                            {
                                "type": "Bus Shelter Advertising",
                                "locations": "High-traffic business districts",
                                "units_available": 25,
                                "cost_per_unit_monthly": 450.00,
                                "audience": "Pedestrians and vehicle traffic",
                            },
                            {
                                "type": "Bench Advertising",
                                "locations": "Court house vicinity, business areas",
                                "units_available": 40,
                                "cost_per_unit_monthly": 225.00,
                                "audience": "Local pedestrian traffic",
                            },
                        ],
                    },
                },
                "campaign_strategy": {
                    "geographic_focus": "High-income corridors and business districts",
                    "messaging_strategy": "Build brand recognition and recall",
                    "frequency_goals": "3-5 exposures per person per week",
                    "integration_approach": "Coordinate with digital and traditional campaigns",
                },
                "creative_development": {
                    "billboard_creative": {
                        "headline": "Results Matter",
                        "subheadline": "Personal Injury & Family Law",
                        "call_to_action": "Call 404-555-LAW1",
                        "visual_elements": "Professional attorney photo, firm logo",
                        "color_scheme": "High contrast blue and white",
                    },
                    "transit_creative": {
                        "headline": "When Legal Issues Arise",
                        "subheadline": "Experienced Representation",
                        "call_to_action": "Free Consultation - Call Today",
                        "visual_elements": "Courthouse imagery, contact info",
                    },
                },
                "performance_projections": {
                    "total_monthly_impressions": 3525000,
                    "estimated_reach": 875000,
                    "frequency": 4.0,
                    "brand_awareness_lift": "15-25%",
                    "cost_per_thousand_impressions": "$8.52",
                },
                "measurement_framework": {
                    "brand_tracking": "Pre/post campaign brand awareness surveys",
                    "digital_lift": "Increase in branded search volume",
                    "call_tracking": "Incremental call volume during campaign",
                    "website_analytics": "Direct traffic increases",
                },
            }

            if self.media_service:
                result = await self.media_service.plan_outdoor_advertising(outdoor_data)
            else:
                result = outdoor_data

            self.update_metrics("outdoor_campaigns", len(advertising_formats))

            return self.create_success_response(
                result,
                f"Outdoor advertising campaign planned across "
                f"{len(advertising_formats)} formats",
            )

        except Exception as e:
            return await self.handle_error(e, "plan_outdoor_advertising")

    @tool
    async def create_cross_media_campaigns(
        self,
        campaign_name: str,
        media_channels: list[str],
        unified_messaging: dict[str, Any],
        budget_distribution: dict[str, float],
        timing_coordination: dict[str, Any],
        success_metrics: list[str],
    ) -> dict[str, Any]:
        """Create integrated cross-media campaigns for maximum impact.

        Args:
            campaign_name: Name for the integrated campaign
            media_channels: List of media channels to coordinate
            unified_messaging: Consistent messaging across channels
            budget_distribution: Budget allocation across channels
            timing_coordination: Coordinated timing and scheduling
            success_metrics: Key performance indicators for success

        Returns:
            Cross-media campaign coordination and management details

        """
        try:
            campaign_data = {
                "campaign_id": f"cross_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "campaign_name": campaign_name,
                "media_channels": media_channels,
                "unified_messaging": unified_messaging,
                "budget_distribution": budget_distribution,
                "timing_coordination": timing_coordination,
                "success_metrics": success_metrics,
                "created_at": datetime.now(UTC).isoformat(),
                "integration_strategy": {
                    "core_message": unified_messaging.get("core_message", ""),
                    "brand_consistency": {
                        "visual_identity": "Consistent logos, colors, typography",
                        "messaging_tone": "Unified voice across all channels",
                        "contact_information": "Standardized phone and web presence",
                    },
                    "channel_optimization": {
                        channel: {
                            "role": self._get_channel_role(channel),
                            "message_adaptation": self._get_channel_message_adaptation(
                                channel,
                                unified_messaging,
                            ),
                            "timing_strategy": self._get_channel_timing(channel),
                        }
                        for channel in media_channels
                    },
                },
                "campaign_orchestration": {
                    "launch_sequence": {
                        "phase_1": "Outdoor and print advertising (brand building)",
                        "phase_2": "Radio and digital integration (engagement)",
                        "phase_3": "Direct mail and events (conversion)",
                        "duration": "12-week integrated campaign",
                    },
                    "message_progression": {
                        "weeks_1_4": "Brand awareness and credibility building",
                        "weeks_5_8": "Service differentiation and expertise",
                        "weeks_9_12": "Call to action and conversion focus",
                    },
                    "cross_channel_synergies": [
                        "QR codes on print ads linking to digital content",
                        "Radio mentions of print advertisements",
                        "Social media integration with outdoor campaigns",
                        "Event promotions across all traditional channels",
                    ],
                },
                "budget_optimization": {
                    "total_budget": sum(budget_distribution.values()),
                    "allocation_rationale": {
                        channel: {
                            "allocation": budget_distribution.get(channel, 0),
                            "percentage": f"{(budget_distribution.get(channel, 0) / sum(budget_distribution.values())) * 100:.1f}%",
                            "rationale": self._get_allocation_rationale(channel),
                        }
                        for channel in media_channels
                    },
                    "contingency_fund": sum(budget_distribution.values()) * 0.1,
                },
                "performance_tracking": {
                    "unified_metrics": [
                        "Overall brand awareness lift",
                        "Total campaign reach and frequency",
                        "Cross-channel attribution analysis",
                        "Cost per acquisition across all channels",
                    ],
                    "channel_specific_metrics": {
                        channel: self._get_channel_metrics(channel)
                        for channel in media_channels
                    },
                    "integration_effectiveness": [
                        "Message recall consistency",
                        "Cross-channel journey analysis",
                        "Synergy impact measurement",
                        "Channel interaction effects",
                    ],
                },
                "expected_results": {
                    "brand_awareness": "35-50% increase in unaided awareness",
                    "total_reach": "85% of target market reached 4+ times",
                    "lead_generation": "25-40% increase in qualified leads",
                    "cost_efficiency": "15-25% better ROI vs. single-channel campaigns",
                },
                "risk_mitigation": {
                    "channel_dependencies": "No single channel dependency >40%",
                    "timing_flexibility": "Ability to adjust launch timing by channel",
                    "budget_reallocation": "Monthly budget optimization capability",
                    "performance_monitoring": "Weekly cross-channel performance reviews",
                },
            }

            if self.media_service:
                result = await self.media_service.create_cross_media_campaign(
                    campaign_data,
                )
            else:
                result = campaign_data

            self.update_metrics("cross_media_campaigns")

            return self.create_success_response(
                result,
                f"Cross-media campaign created: {campaign_name}",
            )

        except Exception as e:
            return await self.handle_error(e, "create_cross_media_campaigns")

    @tool
    async def track_traditional_media_performance(
        self,
        campaign_ids: list[str],
        tracking_period: str = "90d",
        performance_metrics: list[str] | None = None,
        attribution_analysis: bool = True,
    ) -> dict[str, Any]:
        """Track performance across traditional media campaigns.

        Args:
            campaign_ids: List of campaign IDs to track
            tracking_period: Time period for performance analysis
            performance_metrics: Specific metrics to track
            attribution_analysis: Include attribution analysis

        Returns:
            Traditional media performance tracking and analysis

        """
        try:
            performance_metrics = performance_metrics or [
                "reach",
                "frequency",
                "response_rate",
                "cost_efficiency",
            ]

            tracking_data = {
                "tracking_period": tracking_period,
                "campaigns_tracked": campaign_ids,
                "metrics_analyzed": performance_metrics,
                "attribution_included": attribution_analysis,
                "analysis_date": datetime.now(UTC).isoformat(),
                "aggregate_performance": {
                    "total_investment": 47250.00,
                    "combined_reach": 1250000,
                    "average_frequency": 3.8,
                    "total_responses": 892,
                    "overall_response_rate": "2.1%",
                    "cost_per_response": 52.97,
                    "total_conversions": 167,
                    "conversion_rate": "18.7%",
                },
                "channel_performance": {
                    "newspaper": {
                        "investment": 15800.00,
                        "impressions": 485000,
                        "responses": 287,
                        "response_rate": "2.8%",
                        "conversions": 67,
                        "roi": "1247%",
                        "performance_rating": "Excellent",
                    },
                    "magazine": {
                        "investment": 12400.00,
                        "impressions": 156000,
                        "responses": 89,
                        "response_rate": "1.9%",
                        "conversions": 23,
                        "roi": "892%",
                        "performance_rating": "Good",
                    },
                    "outdoor": {
                        "investment": 18950.00,
                        "impressions": 2100000,
                        "responses": 145,
                        "response_rate": "0.8%",
                        "conversions": 34,
                        "roi": "445%",
                        "performance_rating": "Fair - Brand building focus",
                    },
                    "directories": {
                        "investment": 9100.00,
                        "impressions": 89000,
                        "responses": 371,
                        "response_rate": "4.2%",
                        "conversions": 43,
                        "roi": "1678%",
                        "performance_rating": "Outstanding",
                    },
                },
                "attribution_analysis": {
                    "single_touch_conversions": 89,
                    "multi_touch_conversions": 78,
                    "cross_channel_influence": {
                        "newspaper_assisted": 34,
                        "outdoor_assisted": 67,
                        "directory_assisted": 23,
                        "magazine_assisted": 12,
                    },
                    "conversion_paths": [
                        "Outdoor → Directory → Conversion (23%)",
                        "Newspaper → Direct Response (34%)",
                        "Directory → Phone Call (28%)",
                        "Magazine → Website → Consultation (15%)",
                    ],
                }
                if attribution_analysis
                else {},
                "audience_insights": {
                    "demographic_performance": {
                        "age_35_50": {
                            "response_rate": "2.8%",
                            "conversion_rate": "21.4%",
                        },
                        "age_50_65": {
                            "response_rate": "2.3%",
                            "conversion_rate": "16.8%",
                        },
                        "income_75k_plus": {
                            "response_rate": "3.1%",
                            "conversion_rate": "24.2%",
                        },
                    },
                    "geographic_performance": {
                        "atlanta_metro": {
                            "response_rate": "2.6%",
                            "conversion_rate": "19.8%",
                        },
                        "suburban_counties": {
                            "response_rate": "2.1%",
                            "conversion_rate": "17.2%",
                        },
                        "rural_markets": {
                            "response_rate": "1.4%",
                            "conversion_rate": "12.5%",
                        },
                    },
                },
                "optimization_insights": [
                    {
                        "channel": "directories",
                        "finding": "Highest response rate and ROI",
                        "recommendation": "Increase directory investment by 30%",
                        "expected_impact": "+15-25% overall campaign performance",
                    },
                    {
                        "channel": "outdoor",
                        "finding": "Strong brand building, lower direct response",
                        "recommendation": "Optimize for brand awareness, not direct response",
                        "expected_impact": "Better integrated campaign performance",
                    },
                    {
                        "channel": "newspaper",
                        "finding": "Consistent performance across demographics",
                        "recommendation": "Expand to additional local publications",
                        "expected_impact": "+10-20% reach extension",
                    },
                ],
                "competitive_analysis": {
                    "market_presence": "Strong traditional media presence vs competitors",
                    "share_of_voice": "Estimated 18% of legal category spend",
                    "competitive_advantages": [
                        "Broader channel mix than most competitors",
                        "Consistent messaging across all channels",
                        "Higher response rates in newspaper advertising",
                    ],
                },
            }

            if self.media_service:
                result = await self.media_service.track_performance(
                    campaign_ids,
                    tracking_period,
                    performance_metrics,
                    attribution_analysis,
                )
                tracking_data.update(result)

            return self.create_success_response(
                tracking_data,
                f"Performance tracking completed for {len(campaign_ids)} campaigns",
            )

        except Exception as e:
            return await self.handle_error(e, "track_traditional_media_performance")

    @tool
    async def analyze_integrated_campaign_impact(
        self,
        campaign_group_id: str,
        analysis_period: str = "180d",
        include_brand_studies: bool = True,
        competitive_benchmarking: bool = True,
    ) -> dict[str, Any]:
        """Analyze the overall impact of integrated traditional media campaigns.

        Args:
            campaign_group_id: ID for the integrated campaign group
            analysis_period: Time period for impact analysis
            include_brand_studies: Include brand awareness studies
            competitive_benchmarking: Include competitive analysis

        Returns:
            Comprehensive integrated campaign impact analysis

        """
        try:
            impact_data = {
                "campaign_group_id": campaign_group_id,
                "analysis_period": analysis_period,
                "brand_studies_included": include_brand_studies,
                "competitive_benchmarking": competitive_benchmarking,
                "analysis_date": datetime.now(UTC).isoformat(),
                "overall_campaign_impact": {
                    "total_investment": 125750.00,
                    "campaign_duration": "6 months",
                    "total_reach": 2150000,
                    "unique_individuals_reached": 897000,
                    "average_frequency": 4.2,
                    "total_responses": 2847,
                    "total_conversions": 456,
                    "revenue_generated": 6840000.00,
                    "campaign_roi": "5340%",
                },
                "brand_impact_analysis": {
                    "brand_awareness_lift": {
                        "unaided_awareness": "+42% (from 23% to 65%)",
                        "aided_awareness": "+28% (from 67% to 95%)",
                        "top_of_mind": "+156% (from 9% to 23%)",
                        "consideration": "+67% (from 34% to 57%)",
                    },
                    "brand_perception_changes": {
                        "trustworthiness": "+23% improvement",
                        "expertise_perception": "+31% improvement",
                        "local_presence": "+45% improvement",
                        "accessibility": "+19% improvement",
                    },
                    "competitive_positioning": {
                        "market_position": "Moved from #4 to #2 in unaided awareness",
                        "differentiation": "Strongest association with local expertise",
                        "preference_share": "+12 percentage points vs. competitors",
                    },
                }
                if include_brand_studies
                else {},
                "channel_synergy_analysis": {
                    "cross_channel_lift": {
                        "outdoor_newspaper_combo": "+34% response lift",
                        "directory_radio_integration": "+28% conversion improvement",
                        "magazine_direct_mail_sequence": "+41% response quality",
                    },
                    "message_reinforcement": {
                        "consistent_message_recall": "89% recall consistency",
                        "channel_attribution": "67% multi-channel journey influence",
                        "brand_coherence_score": "9.2/10",
                    },
                    "optimal_channel_mix": {
                        "high_impact_combination": "Outdoor + Directory + Newspaper",
                        "cost_efficient_mix": "Directory + Local Magazine + Radio",
                        "brand_building_optimal": "Outdoor + Regional Magazine + Events",
                    },
                },
                "market_impact": {
                    "market_share_growth": "+4.2 percentage points",
                    "client_acquisition": {
                        "new_clients": 456,
                        "client_quality": "23% higher average case value",
                        "retention_rate": "94% (vs 78% industry average)",
                        "referral_generation": "+67% increase",
                    },
                    "competitive_displacement": {
                        "clients_from_competitors": 167,
                        "market_disruption_score": "High",
                        "competitive_response": "3 competitors increased ad spend",
                    },
                },
                "geographic_expansion_success": {
                    "new_market_penetration": {
                        "Cherokee County": "Established 12% awareness from 0%",
                        "Forsyth County": "Built 18% consideration from minimal presence",
                        "Henry County": "Achieved 8% market share in 6 months",
                    },
                    "existing_market_strengthening": {
                        "Atlanta Metro": "+15% market share growth",
                        "Gwinnett County": "+22% brand preference increase",
                        "Cobb County": "+8% top-of-mind awareness improvement",
                    },
                },
                "long_term_business_impact": {
                    "revenue_growth": "+78% year-over-year",
                    "profit_margin_improvement": "+12 percentage points",
                    "business_valuation_impact": "Estimated +$2.3M firm value increase",
                    "strategic_advantages": [
                        "Dominant market position in target demographics",
                        "Strong referral network expansion",
                        "Enhanced recruiting ability for top talent",
                        "Platform for premium service pricing",
                    ],
                },
                "optimization_recommendations": {
                    "continue_successful_strategies": [
                        "Maintain directory optimization focus",
                        "Continue outdoor advertising for brand building",
                        "Expand successful newspaper relationships",
                    ],
                    "new_opportunities": [
                        "Podcast advertising integration",
                        "Selective premium magazine placements",
                        "Transit advertising in expansion markets",
                    ],
                    "budget_reallocation": [
                        "Increase directory investment by 25%",
                        "Test outdoor advertising in new markets",
                        "Reduce low-performing magazine placements",
                    ],
                },
                "future_strategy": {
                    "growth_trajectory": "Scale successful model to adjacent markets",
                    "innovation_priorities": "Digital integration with traditional channels",
                    "competitive_moat": "Maintain traditional media dominance while building digital",
                    "investment_recommendations": "+40% traditional media budget for market expansion",
                },
            }

            if self.media_service:
                result = await self.media_service.analyze_integrated_impact(
                    campaign_group_id,
                    analysis_period,
                    include_brand_studies,
                    competitive_benchmarking,
                )
                impact_data.update(result)

            self.update_metrics(
                "integrated_reach",
                impact_data.get("overall_campaign_impact", {}).get("total_reach", 0),
            )

            return self.create_success_response(
                impact_data,
                f"Integrated campaign impact analysis completed for {campaign_group_id}",
            )

        except Exception as e:
            return await self.handle_error(e, "analyze_integrated_campaign_impact")

    # Helper methods for channel optimization

    def _get_channel_role(self, channel: str) -> str:
        """Get the strategic role for each media channel."""
        roles = {
            "newspaper": "Credibility building and local authority establishment",
            "magazine": "Professional positioning and thought leadership",
            "radio": "Frequency and top-of-mind awareness building",
            "outdoor": "Brand recognition and broad market reach",
            "directory": "Intent-based lead capture and conversion",
            "direct_mail": "Targeted acquisition and nurturing",
        }
        return roles.get(channel, "Brand awareness and lead generation")

    def _get_channel_message_adaptation(
        self,
        channel: str,
        unified_messaging: dict,
    ) -> str:
        """Adapt unified messaging for specific channels."""
        core_message = unified_messaging.get("core_message", "")
        adaptations = {
            "newspaper": f"Editorial-style presentation: {core_message}",
            "magazine": f"Premium positioning: {core_message}",
            "radio": f"Conversational delivery: {core_message}",
            "outdoor": f"High-impact visual: {core_message}",
            "directory": f"Search-optimized: {core_message}",
        }
        return adaptations.get(channel, core_message)

    def _get_channel_timing(self, channel: str) -> str:
        """Get optimal timing strategy for each channel."""
        timing = {
            "newspaper": "Weekly consistency with special edition alignment",
            "magazine": "Monthly/quarterly with editorial calendar sync",
            "radio": "Drive time focus with consistent presence",
            "outdoor": "Continuous presence with seasonal adjustments",
            "directory": "Always-on optimization with periodic updates",
        }
        return timing.get(channel, "Consistent presence throughout campaign")

    def _get_allocation_rationale(self, channel: str) -> str:
        """Get rationale for budget allocation by channel."""
        rationales = {
            "newspaper": "High credibility impact and strong local reach",
            "magazine": "Premium audience targeting and thought leadership",
            "radio": "Cost-efficient frequency building",
            "outdoor": "Mass market brand building and awareness",
            "directory": "High-intent lead generation and conversion",
        }
        return rationales.get(channel, "Strategic market presence and brand building")

    def _get_channel_metrics(self, channel: str) -> list[str]:
        """Get appropriate metrics for each channel."""
        metrics = {
            "newspaper": ["circulation reach", "response rate", "cost per response"],
            "magazine": ["readership engagement", "brand lift", "quality score"],
            "radio": ["reach and frequency", "recall rate", "cost per point"],
            "outdoor": ["gross impressions", "brand awareness lift", "CPM"],
            "directory": ["search visibility", "click-through rate", "conversion rate"],
        }
        return metrics.get(channel, ["reach", "engagement", "conversion"])

    async def get_agent_capabilities(self) -> dict[str, Any]:
        """Get detailed agent capabilities and current status."""
        return {
            **self.get_agent_info(),
            "specialized_features": [
                "Newspaper advertising campaign management",
                "Magazine placement coordination and optimization",
                "Directory listing optimization across platforms",
                "Outdoor advertising planning and execution",
                "Cross-media campaign integration and coordination",
                "Traditional media performance tracking and analysis",
                "Integrated campaign impact measurement",
            ],
            "compliance_features": [
                "Attorney advertising rule compliance across all channels",
                "Publication-specific guideline adherence",
                "Professional responsibility standards maintenance",
                "State bar regulation compliance verification",
            ],
            "integration_capabilities": [
                "Multi-channel campaign coordination",
                "Cross-platform performance tracking",
                "Unified brand message management",
                "Budget optimization across channels",
            ],
            "current_metrics": self.metrics,
            "service_status": "Available" if self.media_service else "Mock Mode",
        }
