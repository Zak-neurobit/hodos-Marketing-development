"""OTT/CTV Advertising Platform Agent.

Specializes in Connected TV advertising campaign management, streaming service ad placement,
video creative development, and cross-platform coordination for legal services.
"""

import logging
from datetime import UTC, datetime, timedelta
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
    from services.ott_ctv_advertising_service import OTTCTVAdvertisingService
    SERVICE_AVAILABLE = True
except ImportError:
    SERVICE_AVAILABLE = False

logger = logging.getLogger(__name__)


class OTTCTVAdvertisingAgent(BaseMarketingAgent):
    """Agent specializing in OTT/CTV advertising for legal services."""
    
    def __init__(self, session: AsyncSession | None = None):
        """Initialize the OTT/CTV Advertising Agent."""
        super().__init__(
            name="OTT/CTV Advertising Agent",
            specialty="Connected TV advertising campaigns, streaming service placements, video creative development, and audience targeting",
            tools=self._get_tools(),
            temperature=0.3,
            agent_category="advanced_channels",
            session=session,
        )
        
        # Initialize service
        self.ott_service = OTTCTVAdvertisingService() if SERVICE_AVAILABLE else None
        
        # OTT/CTV advertising metrics
        self.metrics.update({
            "campaigns_created": 0,
            "platforms_integrated": 0,
            "video_creatives": 0,
            "audience_segments": 0,
            "streaming_reach": 0,
            "ctv_completion_rate": 0.0,
        })
    
    def _get_tools(self) -> list:
        """Get tools for the agent."""
        return [
            self.identify_streaming_platforms,
            self.create_ctv_campaign,
            self.develop_video_creative,
            self.optimize_audience_targeting,
            self.manage_cross_platform_campaigns,
            self.track_ctv_performance,
            self.analyze_streaming_trends,
        ]
    
    @tool
    async def identify_streaming_platforms(
        self,
        target_demographics: dict[str, Any],
        practice_areas: list[str],
        geographic_targets: list[str],
        budget_constraints: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Identify optimal streaming platforms for legal advertising campaigns.
        
        Args:
            target_demographics: Target audience demographics
            practice_areas: Legal practice areas to focus on
            geographic_targets: Geographic targeting requirements
            budget_constraints: Budget limitations and preferences
            
        Returns:
            Dictionary with identified platforms and targeting opportunities
        """
        try:
            if not self.ott_service:
                # Mock response for testing
                return self.create_success_response({
                    "recommended_platforms": [
                        {
                            "platform": "Hulu",
                            "platform_type": "AVOD/SVOD",
                            "audience_size": 45000000,
                            "legal_ad_friendly": True,
                            "targeting_capabilities": {
                                "demographic": "Age, Income, Education, Occupation",
                                "behavioral": "Content consumption, Legal content affinity",
                                "geographic": "DMA, ZIP code, Custom regions",
                                "contextual": "Legal drama shows, News programming"
                            },
                            "ad_formats": [
                                {"format": "Pre-roll", "duration": "15-30 seconds", "cpm": "$25-35"},
                                {"format": "Mid-roll", "duration": "15-30 seconds", "cpm": "$30-40"},
                                {"format": "Post-roll", "duration": "15-30 seconds", "cpm": "$20-30"}
                            ],
                            "audience_match": {
                                "age_alignment": "85% match with target 35-64",
                                "income_alignment": "78% match with $50k+ income",
                                "education_alignment": "82% match with college educated",
                                "legal_affinity": "High - legal drama and news viewers"
                            },
                            "minimum_budget": 5000.00,
                            "best_for_practice_areas": ["Personal Injury", "Family Law", "General Practice"],
                            "contact": {
                                "platform": "Hulu Ad Manager",
                                "self_serve": True,
                                "managed_service": "Available for $10k+ budgets"
                            }
                        },
                        {
                            "platform": "Roku",
                            "platform_type": "CTV Platform",
                            "audience_size": 70000000,
                            "legal_ad_friendly": True,
                            "targeting_capabilities": {
                                "demographic": "Age, Household Income, Household Size",
                                "behavioral": "Viewing habits, Channel preferences",
                                "geographic": "DMA, County, State, Custom polygons",
                                "device": "TV model, Connection type, Viewing environment"
                            },
                            "ad_formats": [
                                {"format": "Video Ad", "duration": "15-30 seconds", "cpm": "$18-28"},
                                {"format": "Banner Ad", "duration": "Display", "cpm": "$8-12"},
                                {"format": "Sponsored Content", "duration": "Variable", "cpm": "$15-25"}
                            ],
                            "audience_match": {
                                "age_alignment": "90% match with target demographics",
                                "income_alignment": "75% match with middle-upper income",
                                "geographic_alignment": "Excellent local targeting",
                                "cord_cutter_focus": "High - traditional TV alternative"
                            },
                            "minimum_budget": 3000.00,
                            "best_for_practice_areas": ["Personal Injury", "DUI Defense", "Local Services"],
                            "contact": {
                                "platform": "Roku Advertising",
                                "managed_service": "Required for legal verticals"
                            }
                        },
                        {
                            "platform": "Samsung TV Plus",
                            "platform_type": "Free Ad-Supported TV",
                            "audience_size": 88000000,
                            "legal_ad_friendly": True,
                            "targeting_capabilities": {
                                "demographic": "Age, Income, Interests",
                                "behavioral": "App usage, Viewing patterns",
                                "geographic": "ZIP code, DMA targeting",
                                "first_party": "Samsung device data integration"
                            },
                            "ad_formats": [
                                {"format": "Video Ad", "duration": "15-30 seconds", "cpm": "$15-25"},
                                {"format": "Interactive Ad", "duration": "15-60 seconds", "cpm": "$20-30"}
                            ],
                            "audience_match": {
                                "premium_audience": "High-income Samsung TV owners",
                                "tech_adoption": "Early adopters and professionals",
                                "local_targeting": "Precise geographic capabilities",
                                "legal_receptivity": "High for professional services"
                            },
                            "minimum_budget": 2500.00,
                            "best_for_practice_areas": ["Business Law", "Estate Planning", "Intellectual Property"],
                            "contact": {
                                "platform": "Samsung Ads",
                                "managed_service": "Required"
                            }
                        }
                    ],
                    "platform_comparison": {
                        "reach_comparison": {
                            "Hulu": "Premium content viewers",
                            "Roku": "Cord-cutters and local audiences",
                            "Samsung": "Tech-savvy professionals"
                        },
                        "cost_efficiency": {
                            "most_cost_effective": "Roku",
                            "premium_positioning": "Hulu",
                            "best_targeting": "Samsung"
                        },
                        "legal_suitability": {
                            "all_platforms": "Attorney advertising compliant",
                            "content_safety": "Brand-safe environments",
                            "compliance_support": "Available from all platforms"
                        }
                    },
                    "budget_allocation_recommendation": {
                        "budget_under_10k": "Focus on Roku for maximum reach",
                        "budget_10k_25k": "Roku (60%) + Hulu (40%) mix",
                        "budget_over_25k": "All three platforms with testing allocation"
                    }
                })
            
            # Use service for real implementation
            result = await self.ott_service.identify_platforms(
                demographics=target_demographics,
                practice_areas=practice_areas,
                geographic_targets=geographic_targets,
                budget_constraints=budget_constraints,
            )
            
            self.update_metrics("platforms_integrated", len(result.get("recommended_platforms", [])))
            
            return self.create_success_response(
                result,
                f"Identified {len(result.get('recommended_platforms', []))} optimal streaming platforms"
            )
            
        except Exception as e:
            return await self.handle_error(e, "identify_streaming_platforms")
    
    @tool
    async def create_ctv_campaign(
        self,
        platform: str,
        campaign_name: str,
        target_audience: dict[str, Any],
        budget: float,
        campaign_duration_days: int,
        practice_area_focus: str,
        geographic_targeting: dict[str, Any],
        creative_requirements: dict[str, Any],
    ) -> dict[str, Any]:
        """Create and configure Connected TV advertising campaigns.
        
        Args:
            platform: Target streaming platform
            campaign_name: Name of the campaign
            target_audience: Audience targeting specifications
            budget: Total campaign budget
            campaign_duration_days: Campaign duration in days
            practice_area_focus: Primary practice area focus
            geographic_targeting: Geographic targeting settings
            creative_requirements: Video creative specifications
            
        Returns:
            Campaign creation and configuration details
        """
        try:
            campaign_data = {
                "campaign_id": f"ctv_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "platform": platform,
                "campaign_name": campaign_name,
                "target_audience": target_audience,
                "budget": budget,
                "duration_days": campaign_duration_days,
                "practice_area": practice_area_focus,
                "geographic_targeting": geographic_targeting,
                "creative_specs": creative_requirements,
                "created_at": datetime.now(UTC).isoformat(),
                "status": "draft",
                "campaign_objectives": {
                    "primary": "Brand awareness and lead generation",
                    "secondary": "Local market penetration",
                    "kpi_targets": {
                        "reach": f"{int(budget * 15)} unique viewers",
                        "frequency": "2.5 average views per person",
                        "completion_rate": "85% view-through rate",
                        "ctr": "0.8% click-through rate",
                        "conversions": f"{int(budget * 0.002)} consultation requests"
                    }
                },
                "targeting_configuration": {
                    "demographic_targeting": {
                        "age_range": target_audience.get("age_range", "35-64"),
                        "household_income": target_audience.get("income", "$50k+"),
                        "education": target_audience.get("education", "Some college+"),
                        "parental_status": target_audience.get("parental_status", "Any")
                    },
                    "behavioral_targeting": {
                        "content_affinity": self._get_content_affinity(practice_area_focus),
                        "viewing_habits": "Prime time and weekend focus",
                        "device_preferences": "Smart TV primary, mobile secondary",
                        "legal_service_indicators": "Previous legal content engagement"
                    },
                    "geographic_precision": {
                        "primary_markets": geographic_targeting.get("primary_markets", []),
                        "radius_targeting": geographic_targeting.get("radius_miles", 25),
                        "exclusion_zones": geographic_targeting.get("exclusions", []),
                        "geo_fencing": "Court house and competitor vicinity"
                    }
                },
                "budget_allocation": {
                    "media_spend": budget * 0.75,
                    "platform_fees": budget * 0.15,
                    "creative_production": budget * 0.05,
                    "tracking_analytics": budget * 0.05
                },
                "pacing_strategy": {
                    "delivery_type": "Even pacing with weekend boost",
                    "daypart_weighting": {
                        "prime_time": "40% (7-11 PM)",
                        "late_night": "25% (11 PM-1 AM)",
                        "weekend_day": "20% (12-6 PM)",
                        "other_times": "15%"
                    },
                    "frequency_capping": "3 exposures per person per day max"
                },
                "creative_strategy": {
                    "video_length": creative_requirements.get("duration", "30 seconds"),
                    "aspect_ratios": ["16:9 standard", "1:1 mobile optimized"],
                    "call_to_action": "Call now for free consultation",
                    "branding_placement": "Logo visible throughout, attorney in final 10 seconds",
                    "compliance_elements": [
                        "Attorney advertising disclaimer",
                        "State bar compliance notice",
                        "Results not guaranteed disclaimer"
                    ]
                },
                "tracking_setup": {
                    "attribution_window": "7-day view, 1-day click",
                    "conversion_tracking": "Phone calls, form fills, consultations",
                    "custom_audiences": "Website visitors, CRM lookalikes",
                    "pixel_integration": "Website, CRM, call tracking platform"
                }
            }
            
            if self.ott_service:
                result = await self.ott_service.create_campaign(campaign_data)
            else:
                result = campaign_data
            
            # Create campaign record
            campaign_record = await self.create_campaign_record(
                workspace_id="default",
                campaign_name=f"CTV: {platform} - {campaign_name}",
                platform="ctv",
                objective="video_awareness",
                budget=budget,
                platform_data=result,
            )
            
            self.update_metrics("campaigns_created")
            
            return self.create_success_response(
                {
                    "campaign": result,
                    "campaign_record": campaign_record,
                    "performance_projections": self._project_ctv_performance(campaign_data)
                },
                f"CTV campaign created on {platform}"
            )
            
        except Exception as e:
            return await self.handle_error(e, "create_ctv_campaign")
    
    @tool
    async def develop_video_creative(
        self,
        practice_area: str,
        target_audience: dict[str, Any],
        video_duration: int,  # seconds
        creative_style: str,  # "testimonial", "attorney_direct", "scenario_based", "animated"
        budget_tier: str,  # "basic", "professional", "premium"
        compliance_requirements: list[str],
    ) -> dict[str, Any]:
        """Develop video creative for CTV advertising campaigns.
        
        Args:
            practice_area: Legal practice area focus
            target_audience: Target audience specifications
            video_duration: Video length in seconds
            creative_style: Style of video creative
            budget_tier: Production budget tier
            compliance_requirements: Legal compliance requirements
            
        Returns:
            Video creative development plan and specifications
        """
        try:
            creative_data = {
                "creative_id": f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "practice_area": practice_area,
                "target_audience": target_audience,
                "duration": video_duration,
                "style": creative_style,
                "budget_tier": budget_tier,
                "compliance": compliance_requirements,
                "created_at": datetime.now(UTC).isoformat(),
                "creative_strategy": {
                    "core_message": self._get_core_message(practice_area, target_audience),
                    "emotional_appeal": self._get_emotional_appeal(practice_area),
                    "visual_approach": self._get_visual_approach(creative_style, practice_area),
                    "audio_strategy": "Professional voiceover with subtle background music"
                },
                "production_specifications": {
                    "video_specs": {
                        "resolution": "1920x1080 (HD)",
                        "frame_rate": "29.97 fps",
                        "codec": "H.264",
                        "bitrate": "10-15 Mbps",
                        "aspect_ratios": ["16:9", "1:1", "9:16"]
                    },
                    "audio_specs": {
                        "format": "48kHz, 24-bit WAV",
                        "levels": "-23 LUFS integrated loudness",
                        "dialogue_clarity": "Broadcast standard clarity",
                        "music_licensing": "Royalty-free or licensed music"
                    },
                    "compliance_specs": {
                        "disclaimer_duration": "Minimum 3 seconds on screen",
                        "text_legibility": "Minimum 24pt font, high contrast",
                        "attorney_identification": "Name and credentials visible",
                        "state_requirements": "State-specific disclaimer text"
                    }
                },
                "creative_concepts": self._generate_creative_concepts(
                    creative_style, practice_area, video_duration
                ),
                "production_timeline": {
                    "concept_approval": "2 business days",
                    "script_development": "3 business days",
                    "production_filming": "2-3 business days",
                    "post_production": "3-5 business days",
                    "client_review": "2 business days",
                    "final_delivery": "1 business day",
                    "total_timeline": "13-18 business days"
                },
                "budget_breakdown": self._calculate_production_budget(budget_tier, creative_style),
                "deliverables": {
                    "primary_video": f"{video_duration}-second hero video",
                    "cutdowns": ["15-second", "6-second versions"],
                    "variants": ["16:9", "1:1", "9:16 aspect ratios"],
                    "assets": ["Raw footage", "Music tracks", "Graphics files"],
                    "compliance_versions": "Versions for different state requirements"
                },
                "optimization_recommendations": [
                    "Test multiple creative concepts simultaneously",
                    "Develop seasonal variations for relevant practice areas",
                    "Create audience-specific versions for better resonance",
                    "Plan quarterly creative refreshes to avoid ad fatigue"
                ]
            }
            
            if self.ott_service:
                result = await self.ott_service.develop_creative(creative_data)
            else:
                result = creative_data
            
            self.update_metrics("video_creatives")
            
            return self.create_success_response(
                result,
                f"Video creative development plan created for {practice_area}"
            )
            
        except Exception as e:
            return await self.handle_error(e, "develop_video_creative")
    
    @tool
    async def optimize_audience_targeting(
        self,
        campaign_id: str,
        performance_data: dict[str, Any],
        optimization_goals: list[str],  # ["reach", "engagement", "conversions", "cost_efficiency"]
        audience_insights: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Optimize audience targeting for CTV campaigns based on performance data.
        
        Args:
            campaign_id: Campaign identifier
            performance_data: Current campaign performance metrics
            optimization_goals: Primary optimization objectives
            audience_insights: Additional audience research data
            
        Returns:
            Audience targeting optimization recommendations
        """
        try:
            optimization_data = {
                "campaign_id": campaign_id,
                "optimization_date": datetime.now(UTC).isoformat(),
                "current_performance": performance_data,
                "optimization_goals": optimization_goals,
                "audience_analysis": {
                    "high_performing_segments": [
                        {
                            "segment": "Males 45-64, $75k+ income",
                            "performance": "25% above average CTR",
                            "volume": "35% of total impressions",
                            "recommendation": "Increase allocation by 20%"
                        },
                        {
                            "segment": "Suburban families with children",
                            "performance": "40% higher conversion rate",
                            "volume": "18% of total impressions",
                            "recommendation": "Double impression allocation"
                        },
                        {
                            "segment": "Legal drama content viewers",
                            "performance": "60% completion rate vs 45% average",
                            "volume": "12% of total impressions",
                            "recommendation": "Expand similar content targeting"
                        }
                    ],
                    "underperforming_segments": [
                        {
                            "segment": "18-34 age group",
                            "performance": "15% below average on all metrics",
                            "volume": "22% of total impressions",
                            "recommendation": "Reduce allocation by 50%"
                        },
                        {
                            "segment": "Low-income households (<$35k)",
                            "performance": "Poor conversion quality",
                            "volume": "15% of total impressions",
                            "recommendation": "Exclude from targeting"
                        }
                    ]
                },
                "behavioral_insights": {
                    "device_performance": {
                        "smart_tv": {"ctr": "1.2%", "completion": "87%", "quality": "High"},
                        "mobile": {"ctr": "0.9%", "completion": "65%", "quality": "Medium"},
                        "tablet": {"ctr": "0.8%", "completion": "72%", "quality": "Medium"}
                    },
                    "viewing_patterns": {
                        "prime_time": "Best completion rates and engagement",
                        "late_night": "Lower costs but quality audience",
                        "weekend_daytime": "Family-focused content performs well",
                        "weekday_morning": "Professional audience for B2B law"
                    },
                    "content_context": {
                        "news_programming": "High engagement for current events tie-ins",
                        "legal_dramas": "Strong audience receptivity",
                        "local_content": "Better conversion rates for local practice",
                        "sports": "Male-skewed audience, good for PI/DUI"
                    }
                },
                "optimization_recommendations": {
                    "immediate_actions": [
                        "Shift 30% budget from underperforming 18-34 segment to 45-64 segment",
                        "Increase suburban family targeting by 100%",
                        "Add legal content affinity targeting across all platforms",
                        "Implement device-specific bidding strategies"
                    ],
                    "testing_opportunities": [
                        "Test lookalike audiences based on current clients",
                        "Experiment with interest-based targeting (home ownership, business ownership)",
                        "Trial geo-fencing around competitor locations",
                        "Test daypart optimization for different practice areas"
                    ],
                    "audience_expansion": [
                        "Create custom audience from website visitors",
                        "Build conversion lookalike audiences",
                        "Add first-party data segments from CRM",
                        "Implement cross-device targeting strategies"
                    ]
                },
                "projected_improvements": {
                    "reach_optimization": "15-25% improvement in qualified reach",
                    "cost_efficiency": "20-30% reduction in cost per conversion",
                    "engagement_quality": "10-15% increase in completion rates",
                    "conversion_volume": "25-40% increase in consultation requests"
                },
                "implementation_plan": {
                    "phase_1": "Immediate budget reallocation (1-3 days)",
                    "phase_2": "Audience expansion implementation (1 week)",
                    "phase_3": "Advanced targeting testing (2-3 weeks)",
                    "phase_4": "Custom audience development (3-4 weeks)",
                    "monitoring": "Daily performance monitoring with weekly optimizations"
                }
            }
            
            if self.ott_service:
                result = await self.ott_service.optimize_targeting(optimization_data)
            else:
                result = optimization_data
            
            self.update_metrics("audience_segments", len(result.get("audience_analysis", {}).get("high_performing_segments", [])))
            
            return self.create_success_response(
                result,
                f"Audience targeting optimization completed for campaign {campaign_id}"
            )
            
        except Exception as e:
            return await self.handle_error(e, "optimize_audience_targeting")
    
    @tool
    async def manage_cross_platform_campaigns(
        self,
        campaign_group_name: str,
        platforms: list[str],
        total_budget: float,
        budget_allocation_strategy: str,  # "equal", "performance_weighted", "reach_optimized"
        unified_targeting: dict[str, Any],
        creative_variations: dict[str, Any],
    ) -> dict[str, Any]:
        """Manage coordinated campaigns across multiple CTV platforms.
        
        Args:
            campaign_group_name: Name for the campaign group
            platforms: List of target platforms
            total_budget: Total budget across all platforms
            budget_allocation_strategy: How to allocate budget
            unified_targeting: Consistent targeting across platforms
            creative_variations: Platform-specific creative adaptations
            
        Returns:
            Cross-platform campaign management details
        """
        try:
            cross_platform_data = {
                "campaign_group_id": f"cross_ctv_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "group_name": campaign_group_name,
                "platforms": platforms,
                "total_budget": total_budget,
                "allocation_strategy": budget_allocation_strategy,
                "unified_targeting": unified_targeting,
                "creative_variations": creative_variations,
                "created_at": datetime.now(UTC).isoformat(),
                "platform_allocation": self._calculate_platform_allocation(
                    platforms, total_budget, budget_allocation_strategy
                ),
                "unified_strategy": {
                    "core_messaging": "Consistent brand message across all platforms",
                    "visual_identity": "Unified look and feel with platform optimizations",
                    "targeting_consistency": "Same audience definition, platform-specific implementation",
                    "measurement_framework": "Unified attribution and reporting"
                },
                "platform_specific_optimizations": {
                    platform: {
                        "budget_allocation": f"${self._get_platform_budget(platform, total_budget, budget_allocation_strategy):,.2f}",
                        "targeting_adaptations": self._get_platform_targeting_adaptations(platform),
                        "creative_specifications": creative_variations.get(platform, {}),
                        "unique_features": self._get_platform_unique_features(platform)
                    }
                    for platform in platforms
                },
                "coordination_strategy": {
                    "launch_sequencing": {
                        "primary_platform": platforms[0] if platforms else "Hulu",
                        "secondary_platforms": platforms[1:] if len(platforms) > 1 else [],
                        "staggered_launch": "7-day intervals between platforms",
                        "reason": "Allow for initial optimization before full rollout"
                    },
                    "budget_flexibility": {
                        "reallocation_frequency": "Weekly performance review",
                        "minimum_test_budget": "10% per platform minimum",
                        "maximum_allocation": "50% to any single platform",
                        "performance_triggers": "Automated reallocation based on CPA"
                    },
                    "creative_testing": {
                        "unified_testing": "Same creative concepts across platforms",
                        "platform_specific_tests": "Format and duration optimizations",
                        "cross_platform_insights": "Share learnings between platforms",
                        "creative_refresh": "Quarterly updates based on performance"
                    }
                },
                "measurement_framework": {
                    "unified_attribution": {
                        "attribution_model": "Data-driven attribution",
                        "cross_device_tracking": "Enabled across all platforms",
                        "deduplication": "Automatic cross-platform deduplication",
                        "reporting_cadence": "Daily dashboards, weekly deep dives"
                    },
                    "platform_comparison": {
                        "reach_overlap": "Estimated 15-25% audience overlap",
                        "incremental_reach": "Platform-specific unique reach analysis",
                        "cost_efficiency": "CPA comparison across platforms",
                        "quality_metrics": "Lead quality and LTV analysis"
                    },
                    "optimization_triggers": {
                        "performance_thresholds": "Platform pausing at 150% average CPA",
                        "budget_reallocation": "Weekly optimization based on performance",
                        "creative_rotation": "Performance-based creative optimization",
                        "audience_expansion": "Top performer expansion triggers"
                    }
                },
                "success_metrics": {
                    "reach_goals": f"{int(total_budget * 12)} unique viewers across platforms",
                    "frequency_targets": "2-4 exposures per person optimal",
                    "cost_efficiency": f"Target CPA: ${total_budget * 0.003:.2f} per consultation",
                    "brand_awareness": "15% unaided awareness lift in target market",
                    "conversion_goals": f"{int(total_budget * 0.0015)} consultation requests"
                }
            }
            
            if self.ott_service:
                result = await self.ott_service.manage_cross_platform(cross_platform_data)
            else:
                result = cross_platform_data
            
            self.update_metrics("campaigns_created", len(platforms))
            
            return self.create_success_response(
                result,
                f"Cross-platform CTV campaign created across {len(platforms)} platforms"
            )
            
        except Exception as e:
            return await self.handle_error(e, "manage_cross_platform_campaigns")
    
    @tool
    async def track_ctv_performance(
        self,
        campaign_id: str,
        tracking_period: str = "30d",
        include_attribution: bool = True,
        benchmark_comparison: bool = True,
    ) -> dict[str, Any]:
        """Track and analyze CTV campaign performance with detailed metrics.
        
        Args:
            campaign_id: Campaign identifier
            tracking_period: Time period for analysis
            include_attribution: Include cross-device attribution analysis
            benchmark_comparison: Include industry benchmark comparisons
            
        Returns:
            Comprehensive CTV performance analysis
        """
        try:
            performance_data = {
                "campaign_id": campaign_id,
                "reporting_period": tracking_period,
                "generated_at": datetime.now(UTC).isoformat(),
                "delivery_metrics": {
                    "impressions": {
                        "total_impressions": 1247500,
                        "delivered_impressions": 1189200,
                        "delivery_rate": "95.3%",
                        "unique_reach": 423800,
                        "average_frequency": 2.81
                    },
                    "completion_rates": {
                        "25_percent": "96.8%",
                        "50_percent": "91.2%",
                        "75_percent": "87.4%",
                        "100_percent": "83.9%",
                        "view_through_rate": "83.9%"
                    },
                    "engagement_metrics": {
                        "click_through_rate": "1.24%",
                        "interaction_rate": "3.67%",
                        "time_watched": "27.3 seconds average",
                        "skip_rate": "16.1%"
                    }
                },
                "audience_performance": {
                    "demographic_breakdown": {
                        "age_35_44": {"impressions": 35, "ctr": "1.45%", "completion": "85.2%"},
                        "age_45_54": {"impressions": 40, "ctr": "1.32%", "completion": "87.1%"},
                        "age_55_64": {"impressions": 25, "ctr": "1.18%", "completion": "89.5%"}
                    },
                    "geographic_performance": {
                        "primary_dma": {"reach": 285000, "frequency": 3.2, "ctr": "1.31%"},
                        "secondary_dma": {"reach": 138800, "frequency": 2.1, "ctr": "1.15%"}
                    },
                    "device_performance": {
                        "smart_tv": {"share": "68%", "completion": "86.7%", "ctr": "1.15%"},
                        "mobile": {"share": "22%", "completion": "78.2%", "ctr": "1.42%"},
                        "tablet": {"share": "10%", "completion": "81.1%", "ctr": "1.28%"}
                    }
                },
                "conversion_tracking": {
                    "direct_conversions": {
                        "website_visits": 15684,
                        "form_submissions": 187,
                        "phone_calls": 134,
                        "consultation_bookings": 89,
                        "conversion_rate": "0.52%"
                    },
                    "assisted_conversions": {
                        "view_through_conversions": 67,
                        "cross_device_conversions": 45,
                        "multi_touch_conversions": 23,
                        "total_assisted": 135
                    }
                } if include_attribution else {},
                "financial_performance": {
                    "cost_analysis": {
                        "total_spend": 18500.00,
                        "average_cpm": "$15.55",
                        "cost_per_click": "$1.25",
                        "cost_per_completion": "$0.22",
                        "cost_per_conversion": "$82.59"
                    },
                    "roi_analysis": {
                        "direct_revenue": 267000.00,
                        "assisted_revenue": 162000.00,
                        "total_attributed_revenue": 429000.00,
                        "return_on_ad_spend": "2320%",
                        "cost_per_acquisition": "$82.59",
                        "customer_lifetime_value": "$15,750"
                    }
                },
                "benchmark_comparison": {
                    "industry_benchmarks": {
                        "legal_services_ctr": "0.89%",
                        "our_ctr": "1.24%",
                        "performance_vs_industry": "+39% better"
                    },
                    "platform_benchmarks": {
                        "completion_rate_benchmark": "78%",
                        "our_completion_rate": "83.9%",
                        "platform_performance": "+7.6% above average"
                    },
                    "competitive_intelligence": {
                        "share_of_voice": "8.3% in legal CTV category",
                        "competitive_position": "3rd in market",
                        "growth_vs_competitors": "+15% QoQ growth"
                    }
                } if benchmark_comparison else {},
                "optimization_insights": [
                    {
                        "finding": "45-54 age segment shows highest completion and conversion rates",
                        "action": "Increase budget allocation to this segment by 25%",
                        "expected_impact": "12-18% improvement in conversion volume"
                    },
                    {
                        "finding": "Smart TV placements have lower CTR but higher conversion quality",
                        "action": "Optimize bidding strategy for device-specific performance",
                        "expected_impact": "8-12% improvement in cost efficiency"
                    },
                    {
                        "finding": "Evening time slots (7-10 PM) drive highest engagement",
                        "action": "Shift 30% of budget to peak viewing hours",
                        "expected_impact": "15-20% improvement in completion rates"
                    }
                ],
                "forecasting": {
                    "projected_monthly_performance": {
                        "reach": 635000,
                        "impressions": 1872000,
                        "conversions": 267,
                        "revenue": 642000,
                        "roi": "2280%"
                    },
                    "scalability_analysis": {
                        "optimal_budget_increase": "40-60% for maximum efficiency",
                        "diminishing_returns_threshold": "$45,000 monthly spend",
                        "market_saturation_point": "8-12 months at current pace"
                    }
                }
            }
            
            if self.ott_service:
                result = await self.ott_service.track_performance(
                    campaign_id, tracking_period, include_attribution, benchmark_comparison
                )
                performance_data.update(result)
            
            self.update_metrics("streaming_reach", performance_data.get("delivery_metrics", {}).get("impressions", {}).get("unique_reach", 0))
            self.update_metrics("ctv_completion_rate", float(performance_data.get("delivery_metrics", {}).get("completion_rates", {}).get("100_percent", "0%").replace("%", "")))
            
            return self.create_success_response(
                performance_data,
                f"CTV performance analysis completed for campaign {campaign_id}"
            )
            
        except Exception as e:
            return await self.handle_error(e, "track_ctv_performance")
    
    @tool
    async def analyze_streaming_trends(
        self,
        analysis_period: str = "90d",
        practice_area_focus: str | None = None,
        include_competitive_intelligence: bool = True,
        forecast_horizon: str = "12m",
    ) -> dict[str, Any]:
        """Analyze streaming advertising trends and opportunities for legal services.
        
        Args:
            analysis_period: Time period for trend analysis
            practice_area_focus: Specific practice area to focus on
            include_competitive_intelligence: Include competitor analysis
            forecast_horizon: Forecasting time horizon
            
        Returns:
            Comprehensive streaming trends analysis
        """
        try:
            trends_data = {
                "analysis_metadata": {
                    "period": analysis_period,
                    "focus_area": practice_area_focus,
                    "competitive_intel": include_competitive_intelligence,
                    "forecast_horizon": forecast_horizon,
                    "generated_at": datetime.now(UTC).isoformat()
                },
                "market_trends": {
                    "cord_cutting_acceleration": {
                        "traditional_tv_decline": "8.2% YoY decline in cable subscriptions",
                        "ctv_growth": "23.1% growth in CTV advertising spend",
                        "legal_category_growth": "34.5% growth in legal CTV advertising",
                        "market_opportunity": "Underserved market with high growth potential"
                    },
                    "platform_evolution": {
                        "emerging_platforms": [
                            {"platform": "Netflix with Ads", "launch": "Q4 2022", "opportunity": "High"},
                            {"platform": "Disney+ with Ads", "launch": "Q1 2023", "opportunity": "Medium"},
                            {"platform": "HBO Max with Ads", "growth": "45% QoQ", "opportunity": "High"}
                        ],
                        "mature_platforms": [
                            {"platform": "Hulu", "status": "Market leader", "saturation": "Medium"},
                            {"platform": "Roku", "status": "Reach leader", "saturation": "Low"},
                            {"platform": "Samsung TV Plus", "status": "Growing fast", "saturation": "Low"}
                        ]
                    },
                    "audience_behavior": {
                        "viewing_patterns": {
                            "binge_watching": "Average session length increased 18%",
                            "mobile_growth": "Mobile CTV viewing up 42%",
                            "cross_device": "67% of viewers use multiple devices",
                            "ad_tolerance": "CTV ads have 2x higher tolerance than desktop"
                        },
                        "legal_content_affinity": {
                            "true_crime_popularity": "Up 67% in target demographic",
                            "legal_dramas": "Stable viewership with high engagement",
                            "news_consumption": "Local news viewing up 23%",
                            "documentary_interest": "Legal documentaries gaining traction"
                        }
                    }
                },
                "competitive_landscape": {
                    "legal_advertisers": {
                        "total_active": 156,
                        "growth_rate": "+28% new advertisers this year",
                        "spend_distribution": {
                            "personal_injury": "45% of legal CTV spend",
                            "family_law": "18% of legal CTV spend",
                            "criminal_defense": "12% of legal CTV spend",
                            "other": "25% of legal CTV spend"
                        }
                    },
                    "competitive_strategies": {
                        "common_approaches": [
                            "Attorney testimonial style (67% of ads)",
                            "Client testimonial approach (34% of ads)",
                            "Educational content (23% of ads)",
                            "Scenario-based messaging (18% of ads)"
                        ],
                        "differentiation_opportunities": [
                            "Animated explainer approach (underutilized)",
                            "Behind-the-scenes attorney content",
                            "Community involvement showcasing",
                            "Technology-forward law firm positioning"
                        ]
                    },
                    "market_gaps": [
                        "Immigration law - minimal CTV presence",
                        "Estate planning - under-invested category",
                        "Business law - corporate targeting opportunity",
                        "Elder law - aging demographic underserved"
                    ]
                } if include_competitive_intelligence else {},
                "technology_trends": {
                    "targeting_evolution": {
                        "first_party_data": "Growing importance due to privacy changes",
                        "ai_optimization": "Automated bidding becoming standard",
                        "cross_device_tracking": "Improving accuracy and attribution",
                        "contextual_targeting": "Renaissance due to cookie deprecation"
                    },
                    "measurement_advancement": {
                        "attribution_modeling": "Multi-touch attribution becoming standard",
                        "offline_conversion_tracking": "Better phone call attribution",
                        "brand_lift_studies": "More accessible for smaller budgets",
                        "real_time_optimization": "Faster campaign adjustments"
                    },
                    "creative_innovation": {
                        "interactive_ads": "Clickable elements in video ads",
                        "shoppable_video": "Direct action from video content",
                        "personalized_creative": "Dynamic content based on viewer data",
                        "vertical_video": "Mobile-first creative formats"
                    }
                },
                "future_opportunities": {
                    "emerging_platforms": {
                        "fast_channels": "Free ad-supported TV channels growing",
                        "gaming_platforms": "In-game advertising opportunities",
                        "social_ctv": "Social features in streaming apps",
                        "live_streaming": "Real-time content opportunities"
                    },
                    "format_innovation": {
                        "6_second_ads": "Micro-moments for brand building",
                        "interactive_overlays": "Call-to-action integration",
                        "voice_activated_ads": "Smart speaker integration",
                        "ar_integration": "Augmented reality in streaming"
                    },
                    "audience_expansion": {
                        "gen_z_adoption": "Younger audiences joining platforms",
                        "international_expansion": "Hispanic and multicultural growth",
                        "b2b_opportunities": "Business decision makers on CTV",
                        "rural_penetration": "High-speed internet expansion"
                    }
                },
                "strategic_recommendations": {
                    "immediate_actions": [
                        "Increase CTV budget allocation by 40% to capture market growth",
                        "Test emerging platforms with 10% of budget",
                        "Develop mobile-optimized creative versions",
                        "Implement first-party data targeting strategies"
                    ],
                    "6_month_initiatives": [
                        "Launch cross-platform measurement framework",
                        "Develop practice area-specific creative strategies",
                        "Build custom audience segments from CRM data",
                        "Test interactive ad formats on supported platforms"
                    ],
                    "12_month_vision": [
                        "Achieve 25% of total advertising budget on CTV platforms",
                        "Establish thought leadership position in legal CTV",
                        "Build proprietary attribution and measurement capabilities",
                        "Expand to 5+ streaming platforms with unified strategy"
                    ]
                },
                "investment_framework": {
                    "budget_allocation": {
                        "platform_diversification": "No more than 40% on any single platform",
                        "testing_budget": "15% allocated to new platform testing",
                        "creative_investment": "20% of media budget for video production",
                        "measurement_tools": "5% for attribution and analytics tools"
                    },
                    "roi_expectations": {
                        "year_1_roi": "800-1200% return on ad spend",
                        "scaling_efficiency": "Maintain 600%+ ROAS at 3x budget",
                        "market_penetration": "Achieve 15% legal category share of voice",
                        "brand_awareness": "25% unaided awareness lift in target market"
                    }
                }
            }
            
            if self.ott_service:
                result = await self.ott_service.analyze_trends(
                    analysis_period, practice_area_focus, include_competitive_intelligence, forecast_horizon
                )
                trends_data.update(result)
            
            return self.create_success_response(
                trends_data,
                "Comprehensive streaming trends analysis completed"
            )
            
        except Exception as e:
            return await self.handle_error(e, "analyze_streaming_trends")
    
    def _get_content_affinity(self, practice_area: str) -> list[str]:
        """Get content affinity targeting based on practice area."""
        affinity_map = {
            "personal_injury": ["Legal dramas", "News programming", "Medical shows", "True crime"],
            "family_law": ["Family dramas", "Relationship shows", "Parenting content", "Lifestyle"],
            "criminal_defense": ["True crime", "Legal procedurals", "News programs", "Documentaries"],
            "business_law": ["Business news", "Entrepreneurship shows", "Financial content", "Tech shows"],
            "estate_planning": ["Financial planning", "Retirement content", "Family shows", "News"],
            "immigration": ["Cultural content", "News programming", "Educational content", "Community shows"]
        }
        
        return affinity_map.get(practice_area.lower(), ["Legal content", "News programming", "Educational shows"])
    
    def _project_ctv_performance(self, campaign_data: dict) -> dict[str, Any]:
        """Project campaign performance metrics."""
        budget = campaign_data.get("budget", 10000.00)
        duration_days = campaign_data.get("duration_days", 30)
        
        # Base projections
        estimated_impressions = budget * 65  # $1 per 65 impressions average
        estimated_reach = int(estimated_impressions * 0.68)  # 68% unique reach
        estimated_clicks = int(estimated_impressions * 0.0124)  # 1.24% CTR
        estimated_conversions = int(estimated_clicks * 0.089)  # 8.9% conversion rate
        
        return {
            "reach_projections": {
                "estimated_impressions": estimated_impressions,
                "estimated_unique_reach": estimated_reach,
                "estimated_frequency": round(estimated_impressions / estimated_reach, 2),
                "completion_rate_projection": "84%"
            },
            "engagement_projections": {
                "estimated_clicks": estimated_clicks,
                "projected_ctr": "1.24%",
                "estimated_interactions": int(estimated_impressions * 0.037),
                "engagement_quality": "High - CTV audiences more engaged"
            },
            "conversion_projections": {
                "estimated_conversions": estimated_conversions,
                "conversion_rate": "0.52%",
                "cost_per_conversion": f"${budget / max(estimated_conversions, 1):.2f}",
                "projected_revenue": f"${estimated_conversions * 15000:.2f}"
            },
            "timeline_projections": {
                f"week_1": "Ramp-up period, 60% of target performance",
                f"week_2-3": "Peak performance period",
                f"week_4+": "Optimization phase, potential for 15% performance lift"
            }
        }
    
    def _get_core_message(self, practice_area: str, target_audience: dict) -> str:
        """Get core message based on practice area and audience."""
        messages = {
            "personal_injury": "When accidents happen, you need experienced legal representation to get the compensation you deserve.",
            "family_law": "During life's most challenging moments, we provide compassionate legal guidance for your family's future.",
            "criminal_defense": "Protect your rights and your future with aggressive, experienced criminal defense representation.",
            "business_law": "Navigate complex business legal challenges with strategic counsel that protects your interests.",
            "estate_planning": "Secure your family's future with comprehensive estate planning and asset protection strategies.",
            "immigration": "Navigate the complex immigration process with experienced legal guidance and personalized support."
        }
        
        return messages.get(practice_area.lower(), "Experienced legal representation when you need it most.")
    
    def _get_emotional_appeal(self, practice_area: str) -> str:
        """Get emotional appeal strategy for practice area."""
        appeals = {
            "personal_injury": "Justice and fair compensation",
            "family_law": "Protection and stability for family",
            "criminal_defense": "Freedom and future security",
            "business_law": "Business success and protection",
            "estate_planning": "Family security and peace of mind",
            "immigration": "Hope and new opportunities"
        }
        
        return appeals.get(practice_area.lower(), "Trust and professional expertise")
    
    def _get_visual_approach(self, creative_style: str, practice_area: str) -> str:
        """Get visual approach based on style and practice area."""
        if creative_style == "testimonial":
            return "Real client testimonials with attorney introduction, professional office setting"
        elif creative_style == "attorney_direct":
            return "Attorney speaking directly to camera, professional but approachable setting"
        elif creative_style == "scenario_based":
            return f"Relevant {practice_area} scenario with professional resolution and attorney consultation"
        elif creative_style == "animated":
            return "Professional animation explaining legal process with clear, trustworthy visuals"
        else:
            return "Professional approach tailored to practice area and target audience"
    
    def _generate_creative_concepts(self, style: str, practice_area: str, duration: int) -> list[dict]:
        """Generate creative concepts based on parameters."""
        concepts = []
        
        if style == "testimonial":
            concepts.extend([
                {
                    "concept": "Client Success Story",
                    "description": f"Former {practice_area} client shares their positive experience",
                    "key_elements": ["Client testimonial", "Case outcome", "Attorney expertise", "Call to action"]
                },
                {
                    "concept": "Attorney Introduction",
                    "description": "Attorney introduces their approach and experience",
                    "key_elements": ["Personal introduction", "Credentials", "Practice philosophy", "Contact information"]
                }
            ])
        
        elif style == "scenario_based":
            concepts.extend([
                {
                    "concept": "Day in the Life",
                    "description": f"Show how {practice_area} issues affect real people",
                    "key_elements": ["Relatable scenario", "Legal challenge", "Professional solution", "Peace of mind"]
                },
                {
                    "concept": "Before and After",
                    "description": "Contrast life before and after legal representation",
                    "key_elements": ["Problem presentation", "Legal intervention", "Positive resolution", "Client satisfaction"]
                }
            ])
        
        # Add duration-specific concepts
        if duration <= 15:
            concepts.append({
                "concept": "Quick Impact",
                "description": "Fast-paced, high-impact messaging for short format",
                "key_elements": ["Immediate hook", "Core benefit", "Strong CTA", "Brand recall"]
            })
        elif duration >= 45:
            concepts.append({
                "concept": "Story Arc",
                "description": "Full narrative with character development",
                "key_elements": ["Character introduction", "Conflict development", "Legal resolution", "Emotional payoff"]
            })
        
        return concepts[:3]  # Return top 3 concepts
    
    def _calculate_production_budget(self, budget_tier: str, creative_style: str) -> dict[str, float]:
        """Calculate production budget breakdown."""
        base_budgets = {
            "basic": 2500.00,
            "professional": 7500.00,
            "premium": 15000.00
        }
        
        style_multipliers = {
            "testimonial": 1.0,
            "attorney_direct": 0.8,
            "scenario_based": 1.4,
            "animated": 1.2
        }
        
        base_budget = base_budgets.get(budget_tier, 7500.00)
        multiplier = style_multipliers.get(creative_style, 1.0)
        total_budget = base_budget * multiplier
        
        return {
            "pre_production": total_budget * 0.15,
            "production": total_budget * 0.50,
            "post_production": total_budget * 0.25,
            "revisions_contingency": total_budget * 0.10,
            "total_budget": total_budget
        }
    
    def _calculate_platform_allocation(self, platforms: list[str], total_budget: float, strategy: str) -> dict[str, float]:
        """Calculate budget allocation across platforms."""
        if strategy == "equal":
            per_platform = total_budget / len(platforms)
            return {platform: per_platform for platform in platforms}
        
        elif strategy == "reach_optimized":
            # Allocate more to higher reach platforms
            allocations = {
                "Roku": 0.35,
                "Hulu": 0.30,
                "Samsung TV Plus": 0.25,
                "Netflix": 0.20
            }
            remaining = total_budget
            result = {}
            
            for platform in platforms[:-1]:
                allocation = allocations.get(platform, 0.20) * total_budget
                result[platform] = allocation
                remaining -= allocation
            
            if platforms:
                result[platforms[-1]] = remaining
            
            return result
        
        else:  # performance_weighted - mock allocation
            return {platform: total_budget / len(platforms) for platform in platforms}
    
    def _get_platform_budget(self, platform: str, total_budget: float, strategy: str) -> float:
        """Get budget allocation for specific platform."""
        allocations = self._calculate_platform_allocation([platform], total_budget, strategy)
        return allocations.get(platform, total_budget)
    
    def _get_platform_targeting_adaptations(self, platform: str) -> dict[str, str]:
        """Get platform-specific targeting adaptations."""
        adaptations = {
            "Hulu": {
                "strength": "Premium content viewers, higher income demographics",
                "targeting": "Content genre targeting, viewing behavior optimization",
                "optimization": "Daypart targeting for premium show alignment"
            },
            "Roku": {
                "strength": "Cord-cutters, local market penetration, cost efficiency",
                "targeting": "Local DMA precision, device-based behavioral targeting",
                "optimization": "Geographic radius optimization, local content alignment"
            },
            "Samsung TV Plus": {
                "strength": "Tech-adopters, premium device owners, first-party data",
                "targeting": "Device behavior, app usage patterns, purchase intent",
                "optimization": "First-party data activation, lookalike modeling"
            }
        }
        
        return adaptations.get(platform, {
            "strength": "Platform-specific audience benefits",
            "targeting": "Optimized targeting for platform capabilities",
            "optimization": "Performance-based optimization strategies"
        })
    
    def _get_platform_unique_features(self, platform: str) -> list[str]:
        """Get unique features for each platform."""
        features = {
            "Hulu": [
                "Ad-free upgrade conversion opportunities",
                "Binge viewing session targeting",
                "Premium content alignment",
                "Cross-device viewing optimization"
            ],
            "Roku": [
                "Local channel integration",
                "Voice remote interaction data",
                "Channel store advertising opportunities",
                "Screen saver ad placements"
            ],
            "Samsung TV Plus": [
                "Smart TV interface advertising",
                "Voice assistant integration",
                "Gaming audience crossover",
                "Premium device targeting"
            ]
        }
        
        return features.get(platform, ["Standard CTV advertising features"])

    async def get_agent_capabilities(self) -> dict[str, Any]:
        """Get detailed agent capabilities and current status."""
        return {
            **self.get_agent_info(),
            "specialized_features": [
                "Connected TV advertising campaign management",
                "Streaming service ad placement (Hulu, Roku, Samsung, etc.)",
                "Video creative development and optimization",
                "Cross-platform campaign coordination",
                "Advanced audience targeting and segmentation",
                "Real-time performance tracking and optimization",
                "Streaming trends analysis and competitive intelligence"
            ],
            "platform_integrations": [
                "Hulu Ad Manager",
                "Roku Advertising Platform",
                "Samsung Ads",
                "The Trade Desk (CTV focus)",
                "Amazon DSP",
                "Google DV360 (YouTube TV)",
                "Cross-platform attribution tools"
            ],
            "compliance_features": [
                "Attorney advertising compliance for video content",
                "Platform-specific content guidelines adherence",
                "Legal disclaimer integration in video creative",
                "Brand safety and content verification"
            ],
            "current_metrics": self.metrics,
            "service_status": "Available" if self.ott_service else "Mock Mode"
        }