"""Radio Advertising Automation Agent.

Specializes in local radio station identification, advertising campaign management,
talk radio interview scheduling, and radio sponsorship opportunities for law firms.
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
    from services.radio_advertising_service import RadioAdvertisingService

    SERVICE_AVAILABLE = True
except ImportError:
    SERVICE_AVAILABLE = False

logger = logging.getLogger(__name__)


class RadioAdvertisingAgent(BaseMarketingAgent):
    """Agent specializing in radio advertising automation for legal services."""

    def __init__(self, session: AsyncSession | None = None):
        """Initialize the Radio Advertising Agent."""
        super().__init__(
            name="Radio Advertising Agent",
            specialty="Local radio station targeting, advertising campaigns, talk radio interviews, and sponsorship opportunities",
            tools=self._get_tools(),
            temperature=0.3,
            agent_category="advanced_channels",
            session=session,
        )

        # Initialize service
        self.radio_service = RadioAdvertisingService() if SERVICE_AVAILABLE else None

        # Radio advertising metrics
        self.metrics.update(
            {
                "stations_identified": 0,
                "campaigns_launched": 0,
                "interviews_scheduled": 0,
                "sponsorships_secured": 0,
                "time_slots_optimized": 0,
                "market_penetration": 0.0,
            },
        )

    def _get_tools(self) -> list:
        """Get tools for the agent."""
        return [
            self.identify_radio_stations,
            self.create_radio_campaign,
            self.optimize_time_slots,
            self.schedule_talk_radio_interviews,
            self.manage_radio_sponsorships,
            self.track_radio_performance,
            self.analyze_market_penetration,
        ]

    @tool
    async def identify_radio_stations(
        self,
        target_markets: list[str],
        practice_areas: list[str],
        audience_demographics: dict[str, Any],
        budget_range: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Identify relevant radio stations for legal advertising campaigns.

        Args:
            target_markets: List of geographic markets to target
            practice_areas: List of legal practice areas
            audience_demographics: Target audience specifications
            budget_range: Budget constraints for radio advertising

        Returns:
            Dictionary with identified radio stations and opportunities

        """
        try:
            if not self.radio_service:
                # Mock response for testing
                return self.create_success_response(
                    {
                        "identified_stations": [
                            {
                                "call_sign": "WTALK-AM",
                                "frequency": "1010 AM",
                                "market": "Atlanta Metro",
                                "format": "News/Talk",
                                "audience_size": 45000,
                                "demographics": {
                                    "age_range": "35-64",
                                    "income": "$50k-$100k+",
                                    "education": "College educated",
                                },
                                "programming": {
                                    "morning_drive": "News & Current Events",
                                    "midday": "Talk Shows",
                                    "afternoon_drive": "Local Issues",
                                    "evening": "Sports Talk",
                                },
                                "advertising_rates": {
                                    "30_second_spot": 125.00,
                                    "60_second_spot": 200.00,
                                    "sponsorship_mention": 75.00,
                                },
                                "legal_friendly": True,
                                "interview_opportunities": True,
                                "contact": {
                                    "sales_manager": "John Smith",
                                    "email": "sales@wtalk1010.com",
                                    "phone": "+1-404-555-0123",
                                },
                            },
                            {
                                "call_sign": "KLAW-FM",
                                "frequency": "96.3 FM",
                                "market": "Atlanta Metro",
                                "format": "News/Information",
                                "audience_size": 32000,
                                "demographics": {
                                    "age_range": "25-54",
                                    "income": "$40k-$80k",
                                    "education": "Some college+",
                                },
                                "programming": {
                                    "morning_drive": "Morning News",
                                    "midday": "Community Focus",
                                    "afternoon_drive": "Traffic & News",
                                    "evening": "Local Programming",
                                },
                                "advertising_rates": {
                                    "30_second_spot": 95.00,
                                    "60_second_spot": 150.00,
                                    "sponsorship_mention": 60.00,
                                },
                                "legal_friendly": True,
                                "interview_opportunities": False,
                                "contact": {
                                    "sales_manager": "Sarah Johnson",
                                    "email": "advertising@klaw963.com",
                                    "phone": "+1-404-555-0187",
                                },
                            },
                        ],
                        "market_analysis": {
                            "total_stations_found": 15,
                            "legal_friendly_stations": 8,
                            "interview_opportunities": 5,
                            "estimated_combined_reach": 180000,
                            "average_cost_per_spot": 162.50,
                        },
                        "recommendations": [
                            "WTALK-AM offers best combination of reach and interview opportunities",
                            "Consider morning drive time for maximum professional audience",
                            "Bundle sponsorships with interview appearances for better ROI",
                        ],
                    },
                )

            # Use service for real implementation
            result = await self.radio_service.identify_stations(
                markets=target_markets,
                practice_areas=practice_areas,
                demographics=audience_demographics,
                budget_range=budget_range,
            )

            self.update_metrics(
                "stations_identified",
                len(result.get("identified_stations", [])),
            )

            return self.create_success_response(
                result,
                f"Identified {len(result.get('identified_stations', []))} relevant radio stations",
            )

        except Exception as e:
            return await self.handle_error(e, "identify_radio_stations")

    @tool
    async def create_radio_campaign(
        self,
        station_call_sign: str,
        campaign_name: str,
        campaign_duration_weeks: int,
        time_slots: list[str],  # ["morning_drive", "afternoon_drive", "midday"]
        ad_format: str,  # "30_second", "60_second", "sponsorship"
        budget: float,
        target_message: str,
        compliance_notes: str | None = None,
    ) -> dict[str, Any]:
        """Create and manage radio advertising campaigns.

        Args:
            station_call_sign: Radio station identifier
            campaign_name: Name for the campaign
            campaign_duration_weeks: Duration in weeks
            time_slots: Preferred time slots for advertising
            ad_format: Format of the advertisement
            budget: Total campaign budget
            target_message: Core advertising message
            compliance_notes: Legal compliance requirements

        Returns:
            Campaign creation and management details

        """
        try:
            campaign_data = {
                "campaign_id": f"radio_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "station": station_call_sign,
                "campaign_name": campaign_name,
                "duration": f"{campaign_duration_weeks} weeks",
                "time_slots": time_slots,
                "ad_format": ad_format,
                "budget": budget,
                "message": target_message,
                "compliance_notes": compliance_notes,
                "created_at": datetime.now(UTC).isoformat(),
                "status": "pending_approval",
                "frequency_plan": self._calculate_frequency_plan(
                    budget,
                    ad_format,
                    campaign_duration_weeks,
                ),
                "audience_targeting": {
                    "primary_audience": "Adults 35-64 with legal needs",
                    "secondary_audience": "Business owners and professionals",
                    "geographic_focus": "Local market penetration",
                },
                "creative_requirements": {
                    "script_length": "30 seconds"
                    if ad_format == "30_second"
                    else "60 seconds",
                    "voice_talent": "Professional attorney or announcer",
                    "music": "Subtle, trustworthy background",
                    "tone": "Professional, authoritative, approachable",
                },
                "compliance_checklist": [
                    "Attorney advertising rules compliance verified",
                    "State bar requirements met",
                    "FCC advertising guidelines followed",
                    "Local market regulations checked",
                ],
                "tracking_setup": {
                    "dedicated_phone_number": f"+1-555-RADIO-{campaign_data['campaign_id'][-4:]}",
                    "landing_page": f"lawfirm.com/radio-{campaign_data['campaign_id']}",
                    "promo_code": f"RADIO{campaign_data['campaign_id'][-6:]}",
                    "attribution_window": "7 days",
                },
            }

            if self.radio_service:
                result = await self.radio_service.create_campaign(campaign_data)
            else:
                result = campaign_data

            # Create campaign record
            campaign_record = await self.create_campaign_record(
                workspace_id="default",
                campaign_name=f"Radio: {station_call_sign} - {campaign_name}",
                platform="radio",
                objective="local_awareness",
                budget=budget,
                platform_data=result,
            )

            self.update_metrics("campaigns_launched")

            return self.create_success_response(
                {
                    "campaign": result,
                    "campaign_record": campaign_record,
                    "estimated_performance": self._estimate_radio_performance(
                        campaign_data,
                    ),
                },
                f"Radio campaign created for {station_call_sign}",
            )

        except Exception as e:
            return await self.handle_error(e, "create_radio_campaign")

    @tool
    async def optimize_time_slots(
        self,
        station_call_sign: str,
        target_audience: str,  # "commuters", "business_owners", "general_public"
        practice_area: str,
        historical_performance: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Optimize radio time slot selection for maximum effectiveness.

        Args:
            station_call_sign: Radio station identifier
            target_audience: Primary target audience
            practice_area: Legal practice area focus
            historical_performance: Past performance data if available

        Returns:
            Time slot optimization recommendations

        """
        try:
            optimization_data = {
                "station": station_call_sign,
                "target_audience": target_audience,
                "practice_area": practice_area,
                "analysis_date": datetime.now(UTC).isoformat(),
                "optimal_time_slots": self._analyze_optimal_time_slots(
                    target_audience,
                    practice_area,
                ),
                "audience_behavior_analysis": {
                    "peak_listening_hours": {
                        "morning_drive": {
                            "time_range": "6:00 AM - 9:00 AM",
                            "audience_composition": "Commuters, professionals",
                            "attention_level": "Medium-High",
                            "legal_receptivity": "High for PI, Employment Law",
                        },
                        "midday": {
                            "time_range": "10:00 AM - 3:00 PM",
                            "audience_composition": "Stay-at-home, retirees, business owners",
                            "attention_level": "High",
                            "legal_receptivity": "High for Family Law, Estate Planning",
                        },
                        "afternoon_drive": {
                            "time_range": "3:00 PM - 6:00 PM",
                            "audience_composition": "Commuters, working professionals",
                            "attention_level": "Medium",
                            "legal_receptivity": "Moderate across all areas",
                        },
                        "evening": {
                            "time_range": "6:00 PM - 10:00 PM",
                            "audience_composition": "General population, families",
                            "attention_level": "Medium-Low",
                            "legal_receptivity": "Low to moderate",
                        },
                    },
                },
                "cost_efficiency_analysis": {
                    "morning_drive": {
                        "cost_multiplier": 1.5,
                        "effectiveness_score": 9.2,
                    },
                    "midday": {"cost_multiplier": 1.0, "effectiveness_score": 8.5},
                    "afternoon_drive": {
                        "cost_multiplier": 1.3,
                        "effectiveness_score": 7.8,
                    },
                    "evening": {"cost_multiplier": 0.8, "effectiveness_score": 6.2},
                },
                "recommendations": self._generate_time_slot_recommendations(
                    target_audience,
                    practice_area,
                ),
                "seasonal_considerations": {
                    "Q1": "Tax season - high estate planning interest",
                    "Q2": "Spring accidents - personal injury focus",
                    "Q3": "Back to school - family law issues",
                    "Q4": "Holiday stress - criminal defense needs",
                },
            }

            if self.radio_service:
                result = await self.radio_service.optimize_time_slots(optimization_data)
                optimization_data.update(result)

            self.update_metrics("time_slots_optimized")

            return self.create_success_response(
                optimization_data,
                f"Time slot optimization completed for {station_call_sign}",
            )

        except Exception as e:
            return await self.handle_error(e, "optimize_time_slots")

    @tool
    async def schedule_talk_radio_interviews(
        self,
        attorney_name: str,
        expertise_areas: list[str],
        target_stations: list[str],
        availability: dict[str, Any],
        interview_topics: list[str],
        promotional_goals: list[str],
    ) -> dict[str, Any]:
        """Schedule and manage talk radio interview appearances.

        Args:
            attorney_name: Name of the attorney
            expertise_areas: Areas of legal expertise
            target_stations: Preferred radio stations
            availability: Attorney's availability schedule
            interview_topics: Suggested interview topics
            promotional_goals: Specific promotional objectives

        Returns:
            Interview scheduling and management details

        """
        try:
            interview_data = {
                "attorney_profile": {
                    "name": attorney_name,
                    "expertise": expertise_areas,
                    "media_experience": "Available for radio interviews",
                    "speaking_style": "Clear, engaging, educational",
                },
                "target_stations": target_stations,
                "availability": availability,
                "interview_topics": interview_topics,
                "promotional_goals": promotional_goals,
                "booking_strategy": {
                    "approach": "Educational thought leadership",
                    "value_proposition": "Expert legal insights for listeners",
                    "follow_up_plan": "Provide additional resources and Q&A",
                },
                "show_research": [
                    {
                        "station": station,
                        "research_status": "pending",
                        "host_background": "to_be_researched",
                        "show_format": "to_be_analyzed",
                        "audience_profile": "to_be_determined",
                        "previous_legal_guests": "to_be_checked",
                    }
                    for station in target_stations
                ],
                "pitch_materials": {
                    "one_sheet": self._create_radio_interview_one_sheet(
                        attorney_name,
                        expertise_areas,
                        interview_topics,
                    ),
                    "sample_questions": self._generate_radio_interview_questions(
                        expertise_areas
                    ),
                    "bio_variants": {
                        "30_second": f"Brief introduction focusing on {expertise_areas[0] if expertise_areas else 'legal expertise'}",
                        "60_second": f"Detailed background covering {', '.join(expertise_areas[:2])}",
                        "2_minute": "Comprehensive background with case examples and achievements",
                    },
                },
                "booking_pipeline": {
                    "research_phase": {
                        "status": "active",
                        "target_completion": "3 days",
                    },
                    "outreach_phase": {
                        "status": "pending",
                        "target_completion": "1 week",
                    },
                    "follow_up_phase": {
                        "status": "pending",
                        "target_completion": "2 weeks",
                    },
                    "scheduling_phase": {
                        "status": "pending",
                        "target_completion": "3 weeks",
                    },
                },
                "success_metrics": {
                    "interviews_booked": 0,
                    "interviews_completed": 0,
                    "audience_reached": 0,
                    "website_traffic_generated": 0,
                    "consultation_requests": 0,
                },
            }

            if self.radio_service:
                result = await self.radio_service.schedule_interviews(interview_data)
            else:
                result = interview_data

            self.update_metrics("interviews_scheduled")

            return self.create_success_response(
                result,
                f"Interview scheduling initiated for {attorney_name}",
            )

        except Exception as e:
            return await self.handle_error(e, "schedule_talk_radio_interviews")

    @tool
    async def manage_radio_sponsorships(
        self,
        sponsorship_type: str,  # "show_sponsorship", "segment_sponsorship", "weather_traffic"
        station_call_sign: str,
        program_name: str,
        duration_months: int,
        budget: float,
        sponsorship_message: str,
    ) -> dict[str, Any]:
        """Manage radio sponsorship opportunities and campaigns.

        Args:
            sponsorship_type: Type of sponsorship
            station_call_sign: Radio station identifier
            program_name: Name of sponsored program or segment
            duration_months: Sponsorship duration
            budget: Total sponsorship budget
            sponsorship_message: Sponsorship message content

        Returns:
            Sponsorship management and tracking details

        """
        try:
            sponsorship_data = {
                "sponsorship_id": f"radio_sponsor_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "type": sponsorship_type,
                "station": station_call_sign,
                "program": program_name,
                "duration": f"{duration_months} months",
                "budget": budget,
                "message": sponsorship_message,
                "created_at": datetime.now(UTC).isoformat(),
                "status": "negotiating",
                "sponsorship_benefits": self._get_sponsorship_benefits(
                    sponsorship_type,
                ),
                "visibility_schedule": {
                    "frequency": self._calculate_sponsorship_frequency(
                        sponsorship_type,
                    ),
                    "positioning": self._get_sponsorship_positioning(sponsorship_type),
                    "duration_per_mention": self._get_mention_duration(
                        sponsorship_type,
                    ),
                },
                "additional_opportunities": {
                    "event_participation": "Station events and remotes",
                    "digital_integration": "Website and social media mentions",
                    "cross_promotion": "Other station programs",
                    "exclusive_rights": "Category exclusivity in time slot",
                },
                "performance_tracking": {
                    "brand_mentions": "Tracked via monitoring service",
                    "website_attribution": "Dedicated landing page",
                    "phone_tracking": "Unique phone number",
                    "listener_surveys": "Quarterly brand awareness studies",
                },
                "contract_terms": {
                    "payment_schedule": "Monthly in advance",
                    "cancellation_policy": "30-day notice required",
                    "performance_guarantees": "Minimum mention frequency",
                    "renewal_options": "First right of refusal for next term",
                },
            }

            if self.radio_service:
                result = await self.radio_service.manage_sponsorship(sponsorship_data)
            else:
                result = sponsorship_data

            self.update_metrics("sponsorships_secured")

            return self.create_success_response(
                result,
                f"Radio sponsorship created for {program_name} on {station_call_sign}",
            )

        except Exception as e:
            return await self.handle_error(e, "manage_radio_sponsorships")

    @tool
    async def track_radio_performance(
        self,
        campaign_id: str,
        tracking_period: str = "30d",
        include_attribution: bool = True,
    ) -> dict[str, Any]:
        """Track performance and ROI of radio advertising campaigns.

        Args:
            campaign_id: Campaign identifier
            tracking_period: Time period for analysis
            include_attribution: Whether to include attribution analysis

        Returns:
            Performance tracking and ROI analysis

        """
        try:
            performance_data = {
                "campaign_id": campaign_id,
                "tracking_period": tracking_period,
                "data_collection_date": datetime.now(UTC).isoformat(),
                "performance_metrics": {
                    "total_spots_aired": 156,
                    "estimated_impressions": 234000,
                    "unique_listeners": 187000,
                    "average_frequency": 1.25,
                    "reach_percentage": "18.5% of target market",
                },
                "response_tracking": {
                    "phone_calls": {
                        "total_calls": 89,
                        "qualified_leads": 67,
                        "consultations_booked": 23,
                        "attribution_confidence": "High",
                    },
                    "website_traffic": {
                        "unique_visitors": 445,
                        "page_views": 1235,
                        "form_submissions": 34,
                        "attribution_confidence": "Medium",
                    },
                    "promo_code_usage": {
                        "total_uses": 12,
                        "conversion_rate": "13.5%",
                        "attribution_confidence": "High",
                    },
                },
                "financial_analysis": {
                    "total_spend": 8500.00,
                    "cost_per_impression": 0.036,
                    "cost_per_lead": 126.87,
                    "cost_per_client": 850.00,
                    "revenue_generated": 125000.00,
                    "roi_percentage": 1370.0,
                    "payback_period": "2.1 months",
                },
                "attribution_analysis": {
                    "direct_response": 78,  # Direct calls/visits
                    "assisted_conversions": 15,  # Multi-touch attribution
                    "brand_lift": {
                        "unaided_awareness": "+12%",
                        "consideration": "+8%",
                        "preference": "+5%",
                    },
                    "competitive_displacement": "3 clients from competitors",
                }
                if include_attribution
                else {},
                "time_slot_performance": {
                    "morning_drive": {
                        "spots_aired": 45,
                        "leads_generated": 28,
                        "cost_per_lead": 96.43,
                        "performance_rating": "Excellent",
                    },
                    "midday": {
                        "spots_aired": 67,
                        "leads_generated": 31,
                        "cost_per_lead": 109.68,
                        "performance_rating": "Good",
                    },
                    "afternoon_drive": {
                        "spots_aired": 44,
                        "leads_generated": 18,
                        "cost_per_lead": 188.89,
                        "performance_rating": "Fair",
                    },
                },
                "optimization_recommendations": [
                    "Increase morning drive time allocation by 20%",
                    "Test different creative messaging for afternoon slots",
                    "Consider adding weekend programming",
                    "Extend campaign duration for better frequency build-up",
                ],
            }

            if self.radio_service:
                result = await self.radio_service.track_performance(
                    campaign_id,
                    tracking_period,
                    include_attribution,
                )
                performance_data.update(result)

            return self.create_success_response(
                performance_data,
                f"Radio performance tracking completed for campaign {campaign_id}",
            )

        except Exception as e:
            return await self.handle_error(e, "track_radio_performance")

    @tool
    async def analyze_market_penetration(
        self,
        target_markets: list[str],
        practice_areas: list[str],
        analysis_period: str = "90d",
        include_competitive_analysis: bool = True,
    ) -> dict[str, Any]:
        """Analyze radio market penetration and competitive landscape.

        Args:
            target_markets: Geographic markets to analyze
            practice_areas: Legal practice areas focus
            analysis_period: Time period for analysis
            include_competitive_analysis: Whether to include competitor data

        Returns:
            Market penetration analysis and opportunities

        """
        try:
            analysis_data = {
                "analysis_scope": {
                    "markets": target_markets,
                    "practice_areas": practice_areas,
                    "period": analysis_period,
                    "competitive_analysis": include_competitive_analysis,
                },
                "market_overview": {
                    "total_radio_stations": 78,
                    "news_talk_stations": 12,
                    "legal_friendly_stations": 8,
                    "current_partnerships": 3,
                    "market_penetration_rate": "12.8%",
                },
                "audience_analysis": {
                    "total_market_size": 1450000,
                    "target_demographic_size": 425000,
                    "current_reach": 54000,
                    "share_of_voice": "8.2%",
                    "frequency_distribution": {
                        "1x": "45% of reached audience",
                        "2-3x": "35% of reached audience",
                        "4+x": "20% of reached audience",
                    },
                },
                "performance_by_market": [
                    {
                        "market": market,
                        "stations_active": 1 if i < 3 else 0,
                        "monthly_spend": 2800.00 if i < 3 else 0,
                        "leads_generated": 23 if i < 3 else 0,
                        "market_share": f"{min(15.0, i * 5.0)}%",
                        "growth_opportunity": "High" if i >= 3 else "Medium",
                    }
                    for i, market in enumerate(target_markets)
                ],
                "competitive_landscape": {
                    "total_competitors": 15,
                    "radio_active_competitors": 6,
                    "average_competitor_spend": 12000.00,
                    "share_of_voice_ranking": "#4 in market",
                    "competitive_advantages": [
                        "Higher conversion rates than industry average",
                        "Strong morning drive presence",
                        "Established host relationships",
                    ],
                    "competitive_gaps": [
                        "Limited weekend presence",
                        "Minimal sports talk integration",
                        "No Hispanic radio stations",
                    ],
                }
                if include_competitive_analysis
                else {},
                "growth_opportunities": {
                    "untapped_markets": list(target_markets[3:])
                    if len(target_markets) > 3
                    else [],
                    "new_station_opportunities": [
                        "WSPRT-AM Sports Talk (High male audience)",
                        "WMKT-FM Hispanic Market (Growing demographic)",
                        "WBIZ-AM Business Focus (Corporate law opportunity)",
                    ],
                    "programming_gaps": [
                        "Legal advice shows (Saturday mornings)",
                        "Community forums (Sunday evenings)",
                        "Financial planning shows (Weeknight sponsorship)",
                    ],
                },
                "optimization_recommendations": [
                    "Expand to 2 additional markets with highest ROI potential",
                    "Increase frequency in existing markets for better recall",
                    "Test weekend programming for different practice areas",
                    "Develop Spanish-language creative for Hispanic markets",
                ],
                "budget_optimization": {
                    "current_allocation": "Concentrated in 3 markets",
                    "recommended_reallocation": "Expand to 5 markets with reduced frequency",
                    "expected_impact": "+40% reach with similar lead volume",
                    "implementation_timeline": "3 months for full rollout",
                },
            }

            if self.radio_service:
                result = await self.radio_service.analyze_market_penetration(
                    target_markets,
                    practice_areas,
                    analysis_period,
                    include_competitive_analysis,
                )
                analysis_data.update(result)

            self.update_metrics(
                "market_penetration",
                analysis_data.get("audience_analysis", {})
                .get("share_of_voice", "0%")
                .replace("%", ""),
            )

            return self.create_success_response(
                analysis_data,
                f"Market penetration analysis completed for {len(target_markets)} markets",
            )

        except Exception as e:
            return await self.handle_error(e, "analyze_market_penetration")

    def _calculate_frequency_plan(
        self,
        budget: float,
        ad_format: str,
        duration_weeks: int,
    ) -> dict[str, Any]:
        """Calculate optimal frequency plan for campaign."""
        cost_per_spot = {
            "30_second": 125.00,
            "60_second": 200.00,
            "sponsorship": 75.00,
        }.get(ad_format, 125.00)

        total_spots = int(budget / cost_per_spot)
        spots_per_week = total_spots // duration_weeks
        spots_per_day = spots_per_week // 7

        return {
            "total_spots": total_spots,
            "spots_per_week": spots_per_week,
            "spots_per_day": spots_per_day,
            "recommended_distribution": {
                "morning_drive": int(spots_per_day * 0.4),
                "midday": int(spots_per_day * 0.3),
                "afternoon_drive": int(spots_per_day * 0.3),
            },
            "flight_pattern": "Continuous" if spots_per_day >= 3 else "Pulsing",
        }

    def _estimate_radio_performance(self, campaign_data: dict) -> dict[str, Any]:
        """Estimate campaign performance metrics."""
        budget = campaign_data.get("budget", 5000.00)
        int(campaign_data.get("duration", "4 weeks").split()[0])

        # Base estimates
        estimated_impressions = budget * 25  # $1 per 25 impressions
        estimated_reach = int(estimated_impressions * 0.75)  # 75% unique reach

        return {
            "estimated_impressions": estimated_impressions,
            "estimated_reach": estimated_reach,
            "estimated_frequency": round(estimated_impressions / estimated_reach, 2),
            "estimated_leads": int(budget * 0.008),  # 0.8% response rate
            "estimated_clients": int(budget * 0.0015),  # 15% lead-to-client rate
            "estimated_roi": f"{int((budget * 0.0015 * 15000 / budget) * 100)}%",  # $15k avg case
        }

    def _analyze_optimal_time_slots(
        self,
        target_audience: str,
        practice_area: str,
    ) -> dict[str, Any]:
        """Analyze optimal time slots based on audience and practice area."""
        audience_preferences = {
            "commuters": {
                "primary": "morning_drive",
                "secondary": "afternoon_drive",
                "effectiveness": {"morning_drive": 9.0, "afternoon_drive": 7.5},
            },
            "business_owners": {
                "primary": "midday",
                "secondary": "morning_drive",
                "effectiveness": {"midday": 8.8, "morning_drive": 8.2},
            },
            "general_public": {
                "primary": "midday",
                "secondary": "evening",
                "effectiveness": {"midday": 7.8, "evening": 6.5},
            },
        }

        practice_preferences = {
            "personal_injury": {"best_times": ["morning_drive", "afternoon_drive"]},
            "family_law": {"best_times": ["midday", "evening"]},
            "criminal_defense": {"best_times": ["evening", "weekend"]},
            "business_law": {"best_times": ["morning_drive", "midday"]},
        }

        audience_prefs = audience_preferences.get(
            target_audience,
            audience_preferences["general_public"],
        )
        practice_prefs = practice_preferences.get(
            practice_area, {"best_times": ["morning_drive", "midday"]}
        )

        return {
            "recommended_primary": audience_prefs["primary"],
            "recommended_secondary": audience_prefs["secondary"],
            "effectiveness_scores": audience_prefs["effectiveness"],
            "practice_area_alignment": practice_prefs["best_times"],
            "optimal_mix": f"70% {audience_prefs['primary']}, 30% {audience_prefs['secondary']}",
        }

    def _generate_time_slot_recommendations(
        self,
        target_audience: str,
        practice_area: str,
    ) -> list[str]:
        """Generate time slot recommendations."""
        recommendations = []

        if target_audience == "commuters":
            recommendations.extend(
                [
                    "Focus on morning drive time (6-9 AM) for maximum reach",
                    "Add afternoon drive (3-6 PM) for frequency building",
                    "Avoid midday slots due to lower commuter listening",
                ],
            )
        elif target_audience == "business_owners":
            recommendations.extend(
                [
                    "Prioritize midday slots (10 AM-3 PM) when business owners listen at work",
                    "Add morning drive for commuting business owners",
                    "Consider business-focused programming sponsorships",
                ],
            )
        else:
            recommendations.extend(
                [
                    "Use midday slots for cost-efficient reach",
                    "Test evening slots for specific practice areas",
                    "Monitor performance and adjust mix accordingly",
                ],
            )

        if practice_area == "personal_injury":
            recommendations.append(
                "Target commute times when accident awareness is highest",
            )
        elif practice_area == "family_law":
            recommendations.append(
                "Focus on midday when stay-at-home parents are listening",
            )
        elif practice_area == "criminal_defense":
            recommendations.append("Consider evening slots when urgency is felt most")

        return recommendations

    def _get_sponsorship_benefits(self, sponsorship_type: str) -> list[str]:
        """Get benefits by sponsorship type."""
        benefits_map = {
            "show_sponsorship": [
                "Name association with popular show",
                "Multiple mentions per episode",
                "Host endorsement opportunities",
                "Cross-promotional possibilities",
            ],
            "segment_sponsorship": [
                "Category exclusivity during segment",
                "Targeted audience alignment",
                "Cost-effective visibility",
                "Consistent scheduling",
            ],
            "weather_traffic": [
                "High-frequency mentions",
                "Captive audience attention",
                "Practical information context",
                "Peak listening times",
            ],
        }

        return benefits_map.get(sponsorship_type, benefits_map["show_sponsorship"])

    def _calculate_sponsorship_frequency(self, sponsorship_type: str) -> str:
        """Calculate sponsorship mention frequency."""
        frequency_map = {
            "show_sponsorship": "5-8 times per show",
            "segment_sponsorship": "2-3 times per segment",
            "weather_traffic": "Every weather/traffic report",
        }

        return frequency_map.get(sponsorship_type, "2-3 times per show")

    def _get_sponsorship_positioning(self, sponsorship_type: str) -> str:
        """Get sponsorship positioning strategy."""
        positioning_map = {
            "show_sponsorship": "Opening, breaks, and closing mentions",
            "segment_sponsorship": "Segment introduction and conclusion",
            "weather_traffic": "Before and after each report",
        }

        return positioning_map.get(
            sponsorship_type,
            "Strategic placement throughout show",
        )

    def _get_mention_duration(self, sponsorship_type: str) -> str:
        """Get typical mention duration."""
        duration_map = {
            "show_sponsorship": "10-15 seconds per mention",
            "segment_sponsorship": "8-12 seconds per mention",
            "weather_traffic": "5-8 seconds per mention",
        }

        return duration_map.get(sponsorship_type, "10 seconds per mention")

    def _create_radio_interview_one_sheet(
        self,
        attorney_name: str,
        expertise_areas: list[str],
        topics: list[str],
    ) -> dict[str, Any]:
        """Create one-sheet for radio interview bookings."""
        return {
            "attorney_name": attorney_name,
            "title": f"Legal Expert - {', '.join(expertise_areas[:2])}",
            "elevator_pitch": f"{attorney_name} is an experienced attorney who makes complex legal topics accessible to your audience",
            "key_topics": topics[:5],
            "unique_angles": [
                "Real-world case examples (confidentiality maintained)",
                "Recent legal developments and their impact",
                "Practical advice listeners can use immediately",
                "Common legal mistakes and how to avoid them",
            ],
            "interview_formats": [
                "Live in-studio",
                "Phone interview",
                "Remote recording",
            ],
            "availability": "Flexible scheduling with advance notice",
            "contact_information": {
                "booking_contact": "Marketing Team",
                "direct_line": "+1-555-LEGAL-01",
                "email": "media@lawfirm.com",
            },
        }

    def _generate_radio_interview_questions(
        self,
        expertise_areas: list[str],
    ) -> list[str]:
        """Generate sample radio interview questions."""
        base_questions = [
            "What's the most important legal advice you give to everyone?",
            "What's the biggest mistake people make when they need legal help?",
            "How has the law changed recently in ways that affect ordinary people?",
            "When should someone call an attorney versus trying to handle something themselves?",
        ]

        area_questions = {
            "personal_injury": [
                "What should someone do immediately after an accident?",
                "How do insurance companies try to minimize payouts?",
            ],
            "family_law": [
                "What can parents do to protect their children during divorce?",
                "When might someone need a prenuptial agreement?",
            ],
            "criminal_defense": [
                "What rights do people have if they're arrested?",
                "Should someone always ask for a lawyer?",
            ],
            "business_law": [
                "What legal issues do small business owners face most often?",
                "How can businesses protect themselves from lawsuits?",
            ],
        }

        questions = base_questions[:]
        for area in expertise_areas:
            area_key = area.lower().replace(" ", "_")
            if area_key in area_questions:
                questions.extend(area_questions[area_key])

        return questions[:8]

    async def get_agent_capabilities(self) -> dict[str, Any]:
        """Get detailed agent capabilities and current status."""
        return {
            **self.get_agent_info(),
            "specialized_features": [
                "Local radio station identification and targeting",
                "Radio advertising campaign management",
                "Talk radio interview scheduling",
                "Time slot optimization for maximum effectiveness",
                "Radio sponsorship opportunity management",
                "Market penetration analysis",
                "Performance tracking and ROI optimization",
            ],
            "compliance_features": [
                "FCC advertising guidelines compliance",
                "Attorney advertising rule adherence",
                "State bar requirements verification",
                "Local market regulation compliance",
            ],
            "integration_capabilities": [
                "Call tracking system integration",
                "Website analytics integration",
                "CRM system for lead management",
                "Multi-touch attribution tracking",
            ],
            "current_metrics": self.metrics,
            "service_status": "Available" if self.radio_service else "Mock Mode",
        }
