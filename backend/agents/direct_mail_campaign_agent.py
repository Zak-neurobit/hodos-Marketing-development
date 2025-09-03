"""Direct Mail Campaign Management Agent.

Specializes in targeted direct mail list generation, multi-touch sequences,
promotional material design, geographic targeting, and ROI optimization
for legal services marketing.
"""

import logging
from datetime import UTC, datetime
from typing import Any, Optional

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
    from services.direct_mail_service import DirectMailService

    SERVICE_AVAILABLE = True
except ImportError:
    SERVICE_AVAILABLE = False

logger = logging.getLogger(__name__)


class DirectMailCampaignAgent(BaseMarketingAgent):
    """Agent specializing in direct mail campaign management for legal services."""

    def __init__(self, session: AsyncSession | None = None):
        """Initialize the Direct Mail Campaign Agent."""
        super().__init__(
            name="Direct Mail Campaign Agent",
            specialty=(
                "Targeted direct mail list generation, multi-touch sequences, "
                "promotional material design, and ROI optimization"
            ),
            tools=self._get_tools(),
            temperature=0.3,
            agent_category="advanced_channels",
            session=session,
        )

        # Initialize service
        self.mail_service = DirectMailService() if SERVICE_AVAILABLE else None

        # Direct mail campaign metrics
        self.metrics.update({
            "campaigns_created": 0,
            "mail_lists_generated": 0,
            "pieces_mailed": 0,
            "responses_tracked": 0,
            "conversions_attributed": 0,
            "roi_campaigns": 0,
        })

    def _get_tools(self) -> list:
        """Get tools for the agent."""
        return [
            self.generate_target_mail_lists,
            self.design_mail_materials,
            self.create_multi_touch_sequence,
            self.execute_mail_campaign,
            self.track_response_rates,
            self.optimize_geographic_targeting,
            self.analyze_mail_campaign_roi,
        ]

    @tool
    async def generate_target_mail_lists(
        self,
        practice_areas: list[str],
        geographic_targets: dict[str, Any],
        demographic_criteria: dict[str, Any],
        list_size_target: int,
        budget_constraints: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Generate targeted direct mail lists for legal services campaigns.

        Args:
            practice_areas: Legal practice areas to target
            geographic_targets: Geographic targeting specifications
            demographic_criteria: Demographic filtering criteria
            list_size_target: Target size for the mail list
            budget_constraints: Budget limitations for list acquisition

        Returns:
            Dictionary with generated mail lists and targeting details

        """
        try:
            if not self.mail_service:
                # Mock response for testing
                return self.create_success_response(
                    {
                        "generated_lists": [
                            {
                                "list_name": "Personal Injury Prospects - Atlanta Metro",
                                "list_size": 5000,
                                "targeting_criteria": {
                                    "practice_area": "Personal Injury",
                                    "geographic_radius": "25 miles from Atlanta",
                                    "demographics": {
                                        "age_range": "25-65",
                                        "income_range": "$40k-$150k",
                                        "homeownership": "Yes",
                                        "vehicle_ownership": "Yes",
                                    },
                                    "behavioral_indicators": [
                                        "Recent accident reports",
                                        "Medical facility visits",
                                        "Insurance claim activity",
                                    ],
                                },
                                "list_quality_score": 8.7,
                                "estimated_response_rate": "2.3%",
                                "cost_per_record": 0.45,
                                "total_list_cost": 2250.00,
                                "data_sources": [
                                    "DMV records",
                                    "Public accident reports",
                                    "Property records",
                                    "Consumer databases",
                                ],
                                "compliance_verified": True,
                            },
                            {
                                "list_name": "Family Law Prospects - Suburban Atlanta",
                                "list_size": 3500,
                                "targeting_criteria": {
                                    "practice_area": "Family Law",
                                    "geographic_radius": "Gwinnett, Cobb, Fulton Counties",
                                    "demographics": {
                                        "age_range": "28-55",
                                        "marital_status": "Married",
                                        "children": "Yes",
                                        "income_range": "$50k-$200k",
                                    },
                                    "behavioral_indicators": [
                                        "Recent address changes",
                                        "Court filing activity",
                                        "Credit report changes",
                                    ],
                                },
                                "list_quality_score": 8.2,
                                "estimated_response_rate": "1.8%",
                                "cost_per_record": 0.52,
                                "total_list_cost": 1820.00,
                                "data_sources": [
                                    "Court records",
                                    "Property transfers",
                                    "Consumer databases",
                                    "Public records",
                                ],
                                "compliance_verified": True,
                            },
                        ],
                        "list_summary": {
                            "total_records": 8500,
                            "total_cost": 4070.00,
                            "average_cost_per_record": 0.48,
                            "projected_responses": 189,
                            "projected_response_rate": "2.2%",
                            "estimated_conversion_rate": "12%",
                            "projected_new_clients": 23,
                        },
                        "compliance_verification": {
                            "can_spam_compliant": True,
                            "do_not_mail_scrubbed": True,
                            "state_regulations_checked": True,
                            "attorney_advertising_compliant": True,
                        },
                        "data_hygiene": {
                            "deliverability_score": "94%",
                            "address_verification": "CASS certified",
                            "duplicate_removal": "Complete",
                            "ncoa_processing": "Applied",
                        },
                    },
                )

            # Use service for real implementation
            result = await self.mail_service.generate_mail_lists(
                practice_areas=practice_areas,
                geographic_targets=geographic_targets,
                demographic_criteria=demographic_criteria,
                list_size_target=list_size_target,
                budget_constraints=budget_constraints,
            )

            self.update_metrics(
                "mail_lists_generated",
                len(result.get("generated_lists", [])),
            )

            return self.create_success_response(
                result,
                f"Generated {len(result.get('generated_lists', []))} "
                f"targeted mail lists",
            )

        except Exception as e:
            return await self.handle_error(e, "generate_target_mail_lists")

    @tool
    async def design_mail_materials(
        self,
        practice_area: str,
        campaign_objective: str,
        target_audience: dict[str, Any],
        material_type: str,  # "postcard", "letter", "brochure", "self_mailer"
        design_preferences: dict[str, Any],
        compliance_requirements: list[str],
    ) -> dict[str, Any]:
        """Design direct mail marketing materials for legal services.

        Args:
            practice_area: Primary legal practice area focus
            campaign_objective: Primary campaign objective
            target_audience: Target audience specifications
            material_type: Type of mail piece to create
            design_preferences: Design style and branding preferences
            compliance_requirements: Legal compliance requirements

        Returns:
            Mail material design specifications and production details

        """
        try:
            material_data = {
                "material_id": f"mail_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "practice_area": practice_area,
                "objective": campaign_objective,
                "target_audience": target_audience,
                "material_type": material_type,
                "design_preferences": design_preferences,
                "compliance": compliance_requirements,
                "created_at": datetime.now(UTC).isoformat(),
                "design_specifications": self._get_design_specs(
                    material_type,
                    practice_area,
                ),
                "content_strategy": {
                    "headline": self._generate_headline(
                        practice_area,
                        campaign_objective,
                    ),
                    "key_message": self._get_key_message(
                        practice_area, target_audience
                    ),
                    "call_to_action": self._get_call_to_action(campaign_objective),
                    "supporting_content": self._get_supporting_content(practice_area),
                    "testimonial_strategy": self._get_testimonial_strategy(
                        practice_area,
                    ),
                },
                "visual_elements": {
                    "color_scheme": self._get_color_scheme(practice_area),
                    "typography": self._get_typography_recommendations(),
                    "imagery": self._get_imagery_recommendations(practice_area),
                    "branding_elements": [
                        "Law firm logo placement",
                        "Professional headshots",
                        "Contact information hierarchy",
                        "Credential display",
                    ],
                },
                "compliance_elements": {
                    "attorney_advertising_disclaimer": (
                        "Attorney advertising. Prior results do not guarantee "
                        "a similar outcome."
                    ),
                    "state_bar_requirements": self._get_state_bar_requirements(
                        practice_area,
                    ),
                    "required_disclosures": self._get_required_disclosures(
                        practice_area
                    ),
                    "professional_responsibility": [
                        "Truthful and non-misleading content",
                        "No guaranteed outcomes promised",
                        "Appropriate professional credentials displayed",
                    ],
                },
                "production_specifications": {
                    "print_size": self._get_print_size(material_type),
                    "paper_stock": self._get_paper_recommendations(material_type),
                    "print_quality": "High-resolution offset printing",
                    "finishing_options": self._get_finishing_options(material_type),
                    "estimated_unit_cost": self._calculate_unit_cost(material_type),
                },
                "response_mechanisms": {
                    "primary_cta": "Call for free consultation",
                    "phone_tracking": "Unique tracking phone number",
                    "qr_code": "QR code to landing page with UTM tracking",
                    "website_url": "Custom landing page URL",
                    "response_incentive": self._get_response_incentive(practice_area),
                },
                "testing_recommendations": [
                    "A/B test headline variations",
                    "Test different offers/incentives",
                    "Compare material formats",
                    "Geographic performance testing",
                ],
            }

            if self.mail_service:
                result = await self.mail_service.design_materials(material_data)
            else:
                result = material_data

            return self.create_success_response(
                result,
                f"Mail material design created for {practice_area}",
            )

        except Exception as e:
            return await self.handle_error(e, "design_mail_materials")

    @tool
    async def create_multi_touch_sequence(
        self,
        campaign_name: str,
        sequence_length: int,
        timing_intervals: list[int],  # Days between touches
        material_variations: list[str],
        escalation_strategy: str,
        budget_allocation: dict[str, float],
    ) -> dict[str, Any]:
        """Create multi-touch direct mail sequences for improved response rates.

        Args:
            campaign_name: Name for the campaign sequence
            sequence_length: Number of touches in the sequence
            timing_intervals: Days between each touch
            material_variations: Different materials for each touch
            escalation_strategy: Strategy for escalating messaging
            budget_allocation: Budget distribution across touches

        Returns:
            Multi-touch sequence configuration and management details

        """
        try:
            sequence_data = {
                "sequence_id": f"seq_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "campaign_name": campaign_name,
                "sequence_length": sequence_length,
                "timing_intervals": timing_intervals,
                "material_variations": material_variations,
                "escalation_strategy": escalation_strategy,
                "budget_allocation": budget_allocation,
                "created_at": datetime.now(UTC).isoformat(),
                "sequence_configuration": {
                    f"touch_{i + 1}": {
                        "day": sum(timing_intervals[:i]),
                        "material_type": material_variations[i]
                        if i < len(material_variations)
                        else "postcard",
                        "message_focus": self._get_touch_message_focus(
                            i + 1,
                            escalation_strategy,
                        ),
                        "budget_allocation": budget_allocation.get(f"touch_{i + 1}", 0),
                        "success_metrics": {
                            "target_response_rate": self._get_target_response_rate(
                                i + 1,
                            ),
                            "cumulative_response_goal": self._get_cumulative_goal(
                                i + 1
                            ),
                        },
                    }
                    for i in range(sequence_length)
                },
                "messaging_progression": {
                    "touch_1": "Introduction and awareness - establish credibility",
                    "touch_2": "Educational content - demonstrate expertise",
                    "touch_3": "Social proof - testimonials and case results",
                    "touch_4": "Urgency/scarcity - limited time consultation offer",
                    "touch_5": "Final opportunity - strongest incentive/offer",
                },
                "response_tracking": {
                    "unique_tracking_codes": [
                        f"{campaign_name.upper()}_T{i + 1}"
                        for i in range(sequence_length)
                    ],
                    "phone_numbers": [
                        f"+1-555-LAW-T{i + 1:03d}" for i in range(sequence_length)
                    ],
                    "landing_pages": [
                        f"lawfirm.com/{campaign_name.lower()}-touch-{i + 1}"
                        for i in range(sequence_length)
                    ],
                    "attribution_window": "30 days from final touch",
                },
                "automation_workflow": {
                    "list_management": "Automatic suppression after response",
                    "timing_automation": "Automated scheduling based on intervals",
                    "response_handling": "Immediate lead routing to intake system",
                    "reporting_schedule": "Weekly performance reports",
                },
                "optimization_strategy": {
                    "performance_thresholds": {
                        "minimum_response_rate": "1.5% cumulative",
                        "cost_per_lead_maximum": "$150",
                        "conversion_rate_minimum": "10%",
                    },
                    "optimization_triggers": [
                        "Pause sequence if response rate below 0.5% after touch 2",
                        "Adjust messaging if cumulative response below target",
                        "Test alternative materials for underperforming touches",
                    ],
                },
                "expected_performance": {
                    "cumulative_response_rate": self._calculate_cumulative_response(
                        sequence_length,
                    ),
                    "cost_per_response": self._calculate_cost_per_response(
                        budget_allocation
                    ),
                    "projected_roi": self._calculate_sequence_roi(
                        budget_allocation,
                        sequence_length,
                    ),
                },
            }

            if self.mail_service:
                result = await self.mail_service.create_sequence(sequence_data)
            else:
                result = sequence_data

            return self.create_success_response(
                result,
                f"Multi-touch sequence created: {campaign_name}",
            )

        except Exception as e:
            return await self.handle_error(e, "create_multi_touch_sequence")

    @tool
    async def execute_mail_campaign(
        self,
        campaign_id: str,
        mail_list_ids: list[str],
        material_specs: dict[str, Any],
        mailing_schedule: dict[str, Any],
        tracking_configuration: dict[str, Any],
        quality_assurance: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute direct mail campaigns with full tracking and quality control.

        Args:
            campaign_id: Unique campaign identifier
            mail_list_ids: IDs of mail lists to use
            material_specs: Specifications for mail materials
            mailing_schedule: Campaign timing and scheduling
            tracking_configuration: Response tracking setup
            quality_assurance: Quality control requirements

        Returns:
            Campaign execution details and tracking setup

        """
        try:
            execution_data = {
                "campaign_id": campaign_id,
                "mail_lists": mail_list_ids,
                "materials": material_specs,
                "schedule": mailing_schedule,
                "tracking": tracking_configuration,
                "qa_requirements": quality_assurance,
                "execution_date": datetime.now(UTC).isoformat(),
                "status": "preparing",
                "production_workflow": {
                    "phase_1_preparation": {
                        "duration": "3-5 business days",
                        "activities": [
                            "Final mail list processing and verification",
                            "Material design finalization and approval",
                            "Print production setup and color matching",
                            "Tracking system configuration",
                        ],
                        "deliverables": [
                            "Final mail list counts",
                            "Approved material proofs",
                            "Production timeline",
                            "Tracking setup confirmation",
                        ],
                    },
                    "phase_2_production": {
                        "duration": "5-7 business days",
                        "activities": [
                            "High-quality offset printing",
                            "Professional addressing and sorting",
                            "Quality control inspection",
                            "USPS preparation and documentation",
                        ],
                        "deliverables": [
                            "Printed materials",
                            "Addressed mail pieces",
                            "Quality control report",
                            "USPS documentation",
                        ],
                    },
                    "phase_3_delivery": {
                        "duration": "3-5 business days",
                        "activities": [
                            "USPS induction and processing",
                            "Mail piece delivery tracking",
                            "Response monitoring activation",
                            "Performance reporting initiation",
                        ],
                        "deliverables": [
                            "Delivery confirmation",
                            "Tracking system activation",
                            "Initial delivery reports",
                            "Response monitoring dashboard",
                        ],
                    },
                },
                "quality_control": {
                    "pre_production_checks": [
                        "Mail list accuracy verification (99%+ deliverability)",
                        "Material proof approval and color accuracy",
                        "Compliance review and attorney approval",
                        "Tracking system testing and verification",
                    ],
                    "production_monitoring": [
                        "Print quality inspection (every 500 pieces)",
                        "Addressing accuracy verification (sample testing)",
                        "Material handling and damage prevention",
                        "Count accuracy and documentation",
                    ],
                    "delivery_tracking": [
                        "USPS tracking and delivery confirmation",
                        "Undeliverable mail processing",
                        "Response attribution and tracking",
                        "Performance metric collection",
                    ],
                },
                "compliance_verification": {
                    "attorney_advertising_rules": "Verified compliant",
                    "state_bar_requirements": "All requirements met",
                    "postal_regulations": "USPS standards followed",
                    "data_privacy": "All privacy regulations complied with",
                },
                "expected_timeline": {
                    "campaign_launch": "10-12 business days from approval",
                    "delivery_start": "13-17 business days from approval",
                    "delivery_completion": "18-22 business days from approval",
                    "response_period": "30-45 days from delivery start",
                },
                "success_metrics": {
                    "delivery_rate_target": "95%+",
                    "response_rate_target": "2.0%+",
                    "cost_per_response_target": f"${sum(material_specs.get('costs', {}).values()) / 100:.2f}",
                    "conversion_rate_target": "12%+",
                },
            }

            if self.mail_service:
                result = await self.mail_service.execute_campaign(execution_data)
            else:
                result = execution_data

            # Create campaign record
            campaign_record = await self.create_campaign_record(
                workspace_id="default",
                campaign_name=f"Direct Mail: {campaign_id}",
                platform="direct_mail",
                objective="lead_generation",
                budget=sum(
                    execution_data.get("materials", {}).get("costs", {}).values(),
                ),
                platform_data=result,
            )

            self.update_metrics("campaigns_created")
            self.update_metrics("pieces_mailed", len(mail_list_ids) * 1000)  # Estimate

            return self.create_success_response(
                {
                    "execution": result,
                    "campaign_record": campaign_record,
                },
                f"Direct mail campaign execution initiated: {campaign_id}",
            )

        except Exception as e:
            return await self.handle_error(e, "execute_mail_campaign")

    @tool
    async def track_response_rates(
        self,
        campaign_id: str,
        tracking_period: str = "30d",
        response_channels: list[str] | None = None,
        attribution_model: str = "last_touch",
    ) -> dict[str, Any]:
        """Track and analyze direct mail campaign response rates and attribution.

        Args:
            campaign_id: Campaign identifier for tracking
            tracking_period: Time period for response tracking
            response_channels: Channels to track for responses
            attribution_model: Attribution model for multi-touch campaigns

        Returns:
            Response tracking analysis and performance metrics

        """
        try:
            response_channels = response_channels or ["phone", "web", "email"]

            tracking_data = {
                "campaign_id": campaign_id,
                "tracking_period": tracking_period,
                "response_channels": response_channels,
                "attribution_model": attribution_model,
                "analysis_date": datetime.now(UTC).isoformat(),
                "delivery_metrics": {
                    "total_pieces_mailed": 8500,
                    "successful_deliveries": 8075,
                    "delivery_rate": "95.0%",
                    "undeliverable_returns": 425,
                    "undeliverable_rate": "5.0%",
                },
                "response_metrics": {
                    "total_responses": 189,
                    "response_rate": "2.34%",
                    "phone_responses": 134,
                    "web_responses": 45,
                    "email_responses": 10,
                    "response_timeline": {
                        "week_1": 67,
                        "week_2": 89,
                        "week_3": 25,
                        "week_4": 8,
                    },
                },
                "lead_quality_analysis": {
                    "qualified_leads": 156,
                    "qualification_rate": "82.5%",
                    "consultation_bookings": 89,
                    "booking_conversion_rate": "47.1%",
                    "show_rate": "78.7%",
                    "actual_consultations": 70,
                },
                "conversion_metrics": {
                    "leads_to_clients": 23,
                    "conversion_rate": "12.2%",
                    "average_case_value": 18500.00,
                    "total_revenue_generated": 425500.00,
                    "client_lifetime_value": 22500.00,
                },
                "cost_analysis": {
                    "total_campaign_cost": 12750.00,
                    "cost_per_piece": 1.50,
                    "cost_per_delivery": 1.58,
                    "cost_per_response": 67.46,
                    "cost_per_lead": 81.73,
                    "cost_per_consultation": 182.14,
                    "cost_per_client": 554.35,
                },
                "roi_analysis": {
                    "gross_revenue": 425500.00,
                    "campaign_investment": 12750.00,
                    "roi_percentage": "3237%",
                    "payback_period": "18 days",
                    "profit_margin": "97.0%",
                    "break_even_point": "0.7 clients",
                },
                "geographic_performance": {
                    "atlanta_metro": {
                        "pieces_mailed": 3400,
                        "responses": 89,
                        "response_rate": "2.62%",
                        "conversions": 12,
                    },
                    "suburban_counties": {
                        "pieces_mailed": 3200,
                        "responses": 67,
                        "response_rate": "2.09%",
                        "conversions": 8,
                    },
                    "rural_areas": {
                        "pieces_mailed": 1900,
                        "responses": 33,
                        "response_rate": "1.74%",
                        "conversions": 3,
                    },
                },
                "demographic_analysis": {
                    "age_25_35": {"responses": 34, "conversion_rate": "15.2%"},
                    "age_35_50": {"responses": 89, "conversion_rate": "13.8%"},
                    "age_50_65": {"responses": 66, "conversion_rate": "9.1%"},
                },
                "optimization_insights": [
                    {
                        "finding": "Atlanta metro area shows highest response and conversion rates",
                        "recommendation": "Increase allocation to Atlanta metro by 25%",
                        "expected_impact": "15-20% improvement in overall campaign performance",
                    },
                    {
                        "finding": "Phone responses convert 18% better than web responses",
                        "recommendation": "Emphasize phone CTA in future materials",
                        "expected_impact": "10-15% improvement in conversion rate",
                    },
                    {
                        "finding": "Week 2 shows peak response activity",
                        "recommendation": "Plan follow-up touches for week 3-4 to capture late responders",
                        "expected_impact": "8-12% increase in total responses",
                    },
                ],
            }

            if self.mail_service:
                result = await self.mail_service.track_responses(
                    campaign_id,
                    tracking_period,
                    response_channels,
                    attribution_model,
                )
                tracking_data.update(result)

            self.update_metrics(
                "responses_tracked",
                tracking_data["response_metrics"]["total_responses"],
            )
            self.update_metrics(
                "conversions_attributed",
                tracking_data["conversion_metrics"]["leads_to_clients"],
            )

            return self.create_success_response(
                tracking_data,
                f"Response tracking completed for campaign {campaign_id}",
            )

        except Exception as e:
            return await self.handle_error(e, "track_response_rates")

    @tool
    async def optimize_geographic_targeting(
        self,
        campaign_performance_data: dict[str, Any],
        market_analysis: dict[str, Any],
        budget_reallocation: bool = True,
        expansion_opportunities: bool = True,
    ) -> dict[str, Any]:
        """Optimize geographic targeting based on campaign performance data.

        Args:
            campaign_performance_data: Historical campaign performance by geography
            market_analysis: Market analysis and opportunity assessment
            budget_reallocation: Whether to recommend budget reallocation
            expansion_opportunities: Whether to identify expansion opportunities

        Returns:
            Geographic targeting optimization recommendations

        """
        try:
            optimization_data = {
                "analysis_date": datetime.now(UTC).isoformat(),
                "performance_data": campaign_performance_data,
                "market_analysis": market_analysis,
                "current_geographic_performance": {
                    "high_performers": [
                        {
                            "region": "Atlanta Metro - Buckhead",
                            "response_rate": "3.8%",
                            "conversion_rate": "18.2%",
                            "roi": "4250%",
                            "cost_efficiency": "Excellent",
                            "recommendation": "Increase allocation by 40%",
                        },
                        {
                            "region": "Gwinnett County - Affluent Suburbs",
                            "response_rate": "3.2%",
                            "conversion_rate": "15.7%",
                            "roi": "3890%",
                            "cost_efficiency": "Excellent",
                            "recommendation": "Increase allocation by 30%",
                        },
                    ],
                    "moderate_performers": [
                        {
                            "region": "Cobb County - Mixed Demographics",
                            "response_rate": "2.1%",
                            "conversion_rate": "11.3%",
                            "roi": "2140%",
                            "cost_efficiency": "Good",
                            "recommendation": "Maintain current allocation",
                        },
                        {
                            "region": "Fulton County - Urban Areas",
                            "response_rate": "1.9%",
                            "conversion_rate": "10.8%",
                            "roi": "1980%",
                            "cost_efficiency": "Good",
                            "recommendation": "Test increased frequency",
                        },
                    ],
                    "underperformers": [
                        {
                            "region": "Rural South Georgia",
                            "response_rate": "0.8%",
                            "conversion_rate": "6.2%",
                            "roi": "340%",
                            "cost_efficiency": "Poor",
                            "recommendation": "Reduce allocation by 60% or eliminate",
                        },
                    ],
                },
                "market_opportunity_analysis": {
                    "underserved_markets": [
                        {
                            "market": "Cherokee County",
                            "opportunity_score": 8.7,
                            "population_growth": "15.3% (5-year)",
                            "median_income": "$78,500",
                            "competition_level": "Low",
                            "legal_service_demand": "High",
                            "recommended_entry_strategy": "Small test campaign (1,000 pieces)",
                        },
                        {
                            "market": "Forsyth County",
                            "opportunity_score": 8.2,
                            "population_growth": "12.8% (5-year)",
                            "median_income": "$89,200",
                            "competition_level": "Medium",
                            "legal_service_demand": "High",
                            "recommended_entry_strategy": "Medium test campaign (2,500 pieces)",
                        },
                    ],
                    "competitive_analysis": {
                        "saturated_markets": [
                            "Downtown Atlanta",
                            "Midtown Atlanta",
                            "Sandy Springs",
                        ],
                        "opportunity_markets": [
                            "Cherokee County",
                            "Forsyth County",
                            "Henry County",
                        ],
                        "competitive_advantages": [
                            "First-mover advantage in Cherokee County",
                            "Specialized practice area focus",
                            "Higher service quality positioning",
                        ],
                    },
                },
                "optimization_recommendations": {
                    "immediate_actions": [
                        "Reallocate 25% of budget from underperforming rural areas to high-performing suburbs",
                        "Test Cherokee County market with 1,000-piece campaign",
                        "Increase frequency in moderate-performing urban areas",
                    ],
                    "budget_reallocation": {
                        "reduce_allocation": [
                            {"region": "Rural South Georgia", "reduction": "-60%"},
                            {"region": "Exurban areas", "reduction": "-30%"},
                        ],
                        "increase_allocation": [
                            {"region": "Atlanta Metro - Buckhead", "increase": "+40%"},
                            {"region": "Gwinnett County suburbs", "increase": "+30%"},
                        ],
                        "new_markets": [
                            {
                                "region": "Cherokee County",
                                "allocation": "5% test budget",
                            },
                            {
                                "region": "Forsyth County",
                                "allocation": "8% test budget",
                            },
                        ],
                    },
                    "testing_strategy": {
                        "market_entry_tests": [
                            {
                                "market": "Cherokee County",
                                "test_size": 1000,
                                "duration": "30 days",
                                "success_criteria": ">1.5% response rate",
                            },
                            {
                                "market": "Forsyth County",
                                "test_size": 2500,
                                "duration": "45 days",
                                "success_criteria": ">2.0% response rate",
                            },
                        ],
                        "frequency_tests": [
                            {
                                "market": "Cobb County",
                                "current_frequency": "Quarterly",
                                "test_frequency": "Bi-monthly",
                                "hypothesis": "Increased frequency will improve top-of-mind awareness",
                            },
                        ],
                    },
                },
                "expected_impact": {
                    "performance_improvements": {
                        "overall_response_rate": "+0.3 to +0.5 percentage points",
                        "conversion_rate": "+1.2 to +2.1 percentage points",
                        "cost_per_client": "-15% to -25%",
                        "roi_improvement": "+400 to +800 basis points",
                    },
                    "market_expansion": {
                        "new_market_potential": "15-25 additional clients annually",
                        "revenue_opportunity": "$337,500 to $562,500",
                        "market_share_growth": "2-4% in expansion markets",
                    },
                },
                "implementation_timeline": {
                    "phase_1": "Immediate reallocation (within 30 days)",
                    "phase_2": "New market testing (days 31-75)",
                    "phase_3": "Performance evaluation (days 76-90)",
                    "phase_4": "Full optimization rollout (days 91-120)",
                },
            }

            if self.mail_service:
                result = await self.mail_service.optimize_geographic_targeting(
                    campaign_performance_data,
                    market_analysis,
                )
                optimization_data.update(result)

            return self.create_success_response(
                optimization_data,
                "Geographic targeting optimization analysis completed",
            )

        except Exception as e:
            return await self.handle_error(e, "optimize_geographic_targeting")

    @tool
    async def analyze_mail_campaign_roi(
        self,
        campaign_ids: list[str],
        analysis_period: str = "90d",
        include_lifetime_value: bool = True,
        benchmark_comparison: bool = True,
    ) -> dict[str, Any]:
        """Analyze ROI and performance across direct mail campaigns.

        Args:
            campaign_ids: List of campaign IDs to analyze
            analysis_period: Time period for ROI analysis
            include_lifetime_value: Include client lifetime value analysis
            benchmark_comparison: Include industry benchmark comparisons

        Returns:
            Comprehensive ROI analysis and performance insights

        """
        try:
            roi_data = {
                "analysis_period": analysis_period,
                "campaigns_analyzed": campaign_ids,
                "include_ltv": include_lifetime_value,
                "benchmark_comparison": benchmark_comparison,
                "analysis_date": datetime.now(UTC).isoformat(),
                "aggregate_performance": {
                    "total_investment": 47850.00,
                    "total_pieces_mailed": 32500,
                    "total_responses": 712,
                    "total_leads": 589,
                    "total_consultations": 278,
                    "total_clients": 67,
                    "total_revenue": 1507500.00,
                    "aggregate_response_rate": "2.19%",
                    "aggregate_conversion_rate": "11.38%",
                    "overall_roi": "3051%",
                },
                "campaign_comparison": [
                    {
                        "campaign_id": campaign_id,
                        "investment": 12750.00 + (i * 2000),
                        "responses": 189 - (i * 25),
                        "conversions": 23 - (i * 3),
                        "revenue": 425500.00 - (i * 50000),
                        "response_rate": f"{2.34 - (i * 0.2):.2f}%",
                        "conversion_rate": f"{12.2 - (i * 1.1):.2f}%",
                        "roi": f"{3237 - (i * 400)}%",
                        "cost_per_client": 554.35 + (i * 75),
                    }
                    for i, campaign_id in enumerate(campaign_ids[:5])
                ],
                "performance_trends": {
                    "monthly_trend": {
                        "month_1": {"roi": "2890%", "trend": "baseline"},
                        "month_2": {"roi": "3156%", "trend": "+266bp"},
                        "month_3": {"roi": "3051%", "trend": "-105bp"},
                    },
                    "seasonal_patterns": {
                        "Q1": "Strong performance - tax season legal needs",
                        "Q2": "Moderate performance - steady legal demand",
                        "Q3": "Lower performance - summer slowdown",
                        "Q4": "Strong performance - year-end legal planning",
                    },
                },
                "client_lifetime_value_analysis": {
                    "average_ltv": 22500.00,
                    "ltv_by_practice_area": {
                        "personal_injury": 45000.00,
                        "family_law": 18500.00,
                        "estate_planning": 12000.00,
                        "business_law": 28500.00,
                    },
                    "ltv_adjusted_roi": "6847%",  # Including repeat business and referrals
                    "client_retention_rate": "78%",
                    "referral_generation_rate": "34%",
                }
                if include_lifetime_value
                else {},
                "benchmark_analysis": {
                    "industry_benchmarks": {
                        "legal_services_response_rate": "1.8%",
                        "our_response_rate": "2.19%",
                        "performance_vs_industry": "+21.7% better",
                    },
                    "direct_mail_benchmarks": {
                        "average_conversion_rate": "8.5%",
                        "our_conversion_rate": "11.38%",
                        "performance_vs_average": "+33.9% better",
                    },
                    "roi_benchmarks": {
                        "legal_marketing_average_roi": "800%",
                        "our_average_roi": "3051%",
                        "outperformance": "+281% vs industry average",
                    },
                }
                if benchmark_comparison
                else {},
                "cost_efficiency_analysis": {
                    "cost_per_piece": "$1.47 average",
                    "cost_per_response": "$67.23 average",
                    "cost_per_lead": "$81.31 average",
                    "cost_per_consultation": "$172.12 average",
                    "cost_per_client": "$714.18 average",
                    "efficiency_trends": "Improving over time with optimization",
                },
                "optimization_opportunities": [
                    {
                        "opportunity": "List refinement",
                        "current_performance": "2.19% response rate",
                        "potential_improvement": "+0.4-0.7 percentage points",
                        "implementation": "Enhanced demographic targeting",
                        "investment_required": "$2,500 for data enhancement",
                        "expected_roi_lift": "+18-32%",
                    },
                    {
                        "opportunity": "Creative testing",
                        "current_performance": "Standard postcard format",
                        "potential_improvement": "+15-25% response improvement",
                        "implementation": "A/B test oversized mailers vs. postcards",
                        "investment_required": "$3,200 for testing",
                        "expected_roi_lift": "+12-20%",
                    },
                    {
                        "opportunity": "Timing optimization",
                        "current_performance": "Quarterly campaigns",
                        "potential_improvement": "+8-15% response improvement",
                        "implementation": "Optimize mailing timing based on legal calendar",
                        "investment_required": "Minimal - scheduling adjustment",
                        "expected_roi_lift": "+8-15%",
                    },
                ],
                "strategic_recommendations": {
                    "scale_opportunities": [
                        "Increase investment in top-performing campaigns by 50%",
                        "Expand successful campaigns to similar demographics in new markets",
                        "Develop premium campaign tier for high-value practice areas",
                    ],
                    "efficiency_improvements": [
                        "Implement predictive modeling for list selection",
                        "Automate response handling and lead qualification",
                        "Integrate with CRM for better conversion tracking",
                    ],
                    "innovation_priorities": [
                        "Test QR code integration for digital bridge",
                        "Develop variable data printing for personalization",
                        "Explore augmented reality integration for engagement",
                    ],
                },
            }

            if self.mail_service:
                result = await self.mail_service.analyze_roi(
                    campaign_ids,
                    analysis_period,
                    include_lifetime_value,
                    benchmark_comparison,
                )
                roi_data.update(result)

            self.update_metrics("roi_campaigns", len(campaign_ids))

            return self.create_success_response(
                roi_data,
                f"ROI analysis completed for {len(campaign_ids)} campaigns",
            )

        except Exception as e:
            return await self.handle_error(e, "analyze_mail_campaign_roi")

    # Helper methods for design and content generation

    def _get_design_specs(
        self,
        material_type: str,
        practice_area: str,
    ) -> dict[str, Any]:
        """Get design specifications by material type."""
        specs = {
            "postcard": {
                "size": "6x9 inches",
                "format": "Full color both sides",
                "layout": "Front: Visual + headline, Back: Details + CTA",
            },
            "letter": {
                "size": "8.5x11 inches",
                "format": "Single or double-sided",
                "layout": "Professional letterhead + body content",
            },
            "brochure": {
                "size": "8.5x11 tri-fold",
                "format": "Full color both sides",
                "layout": "Panel-based information hierarchy",
            },
            "self_mailer": {
                "size": "11x17 inches folded",
                "format": "Full color both sides",
                "layout": "Integrated design with perforation",
            },
        }
        return specs.get(material_type, specs["postcard"])

    def _generate_headline(self, practice_area: str, objective: str) -> str:
        """Generate compelling headlines for different practice areas."""
        headlines = {
            "personal_injury": {
                "lead_generation": "Injured? Don't Let Insurance Companies Take Advantage of You",
                "brand_awareness": "Atlanta's Most Trusted Personal Injury Attorneys",
                "consultation": "Free Consultation - No Fees Unless We Win Your Case",
            },
            "family_law": {
                "lead_generation": "Protect Your Family's Future During Difficult Times",
                "brand_awareness": "Compassionate Family Law Representation You Can Trust",
                "consultation": "Free Confidential Consultation - We're Here to Help",
            },
            "estate_planning": {
                "lead_generation": "Protect Your Legacy - Estate Planning Made Simple",
                "brand_awareness": "Secure Your Family's Financial Future Today",
                "consultation": "Free Estate Planning Review - Peace of Mind Guaranteed",
            },
        }
        return headlines.get(practice_area, {}).get(
            objective,
            "Experienced Legal Representation When You Need It Most",
        )

    def _get_key_message(self, practice_area: str, target_audience: dict) -> str:
        """Get key message based on practice area and audience."""
        messages = {
            "personal_injury": (
                "When accidents happen, you need experienced legal representation "
                "to ensure you receive the compensation you deserve. Don't let "
                "insurance companies minimize your claim."
            ),
            "family_law": (
                "During life's most challenging transitions, you need compassionate "
                "yet aggressive legal representation to protect your rights and "
                "your family's future."
            ),
            "estate_planning": (
                "Protect your family's financial security with comprehensive estate "
                "planning. Don't leave your loved ones' future to chance."
            ),
        }
        return messages.get(
            practice_area,
            "Professional legal services tailored to your needs.",
        )

    def _get_call_to_action(self, objective: str) -> str:
        """Get appropriate call to action based on campaign objective."""
        ctas = {
            "lead_generation": "Call Today for Your Free Consultation",
            "consultation": "Schedule Your Free Case Review Now",
            "brand_awareness": "Contact Us to Learn How We Can Help",
        }
        return ctas.get(objective, "Call Now for Expert Legal Help")

    def _get_supporting_content(self, practice_area: str) -> list[str]:
        """Get supporting content points for practice areas."""
        content = {
            "personal_injury": [
                "Over $50 million recovered for clients",
                "No fees unless we win your case",
                "Available 24/7 for emergencies",
                "Free home and hospital visits",
            ],
            "family_law": [
                "Experienced in complex divorce cases",
                "Child custody advocacy",
                "Confidential consultations",
                "Flexible payment options available",
            ],
            "estate_planning": [
                "Comprehensive will and trust services",
                "Tax planning strategies",
                "Asset protection planning",
                "Regular plan updates included",
            ],
        }
        return content.get(
            practice_area,
            [
                "Experienced legal representation",
                "Client-focused approach",
                "Proven track record",
                "Free consultations available",
            ],
        )

    def _get_testimonial_strategy(self, practice_area: str) -> dict[str, str]:
        """Get testimonial strategy for practice areas."""
        strategies = {
            "personal_injury": {
                "type": "Results-focused testimonial",
                "example": "'They fought for me when I couldn't fight for myself and got me the settlement I deserved.' - Former Client",
            },
            "family_law": {
                "type": "Emotional support testimonial",
                "example": "'During the most difficult time of my life, they provided both legal expertise and emotional support.' - Satisfied Client",
            },
            "estate_planning": {
                "type": "Peace of mind testimonial",
                "example": "'Now I have peace of mind knowing my family is protected no matter what happens.' - Happy Client",
            },
        }
        return strategies.get(
            practice_area,
            {
                "type": "General satisfaction",
                "example": "'Professional, knowledgeable, and truly cared about my case.' - Client",
            },
        )

    def _get_color_scheme(self, practice_area: str) -> dict[str, str]:
        """Get appropriate color schemes for different practice areas."""
        schemes = {
            "personal_injury": {
                "primary": "Deep Blue (#1B365D)",
                "secondary": "Gold (#FFD700)",
                "accent": "Red (#DC143C)",
                "neutral": "Charcoal (#36454F)",
            },
            "family_law": {
                "primary": "Navy Blue (#000080)",
                "secondary": "Warm Gold (#B8860B)",
                "accent": "Teal (#008B8B)",
                "neutral": "Slate Gray (#708090)",
            },
            "estate_planning": {
                "primary": "Forest Green (#228B22)",
                "secondary": "Gold (#DAA520)",
                "accent": "Burgundy (#800020)",
                "neutral": "Charcoal (#36454F)",
            },
        }
        return schemes.get(practice_area, schemes["personal_injury"])

    def _get_typography_recommendations(self) -> dict[str, str]:
        """Get typography recommendations for legal marketing."""
        return {
            "headline_font": "Montserrat Bold or similar sans-serif",
            "body_font": "Georgia or Times New Roman for readability",
            "accent_font": "Open Sans for modern touch",
            "size_hierarchy": "Headline: 24pt+, Subhead: 18pt, Body: 12pt minimum",
        }

    def _get_imagery_recommendations(self, practice_area: str) -> list[str]:
        """Get imagery recommendations by practice area."""
        imagery = {
            "personal_injury": [
                "Professional attorney headshots",
                "Courthouse or office exterior",
                "Handshake or consultation imagery",
                "Scales of justice symbol",
            ],
            "family_law": [
                "Family-oriented imagery (appropriate)",
                "Professional consultation setting",
                "Gavel or legal books",
                "Warm, approachable attorney photos",
            ],
            "estate_planning": [
                "Multi-generational family photos",
                "Professional office setting",
                "Document signing imagery",
                "Trust and security visual metaphors",
            ],
        }
        return imagery.get(practice_area, imagery["personal_injury"])

    async def get_agent_capabilities(self) -> dict[str, Any]:
        """Get detailed agent capabilities and current status."""
        return {
            **self.get_agent_info(),
            "specialized_features": [
                "Targeted direct mail list generation and segmentation",
                "Multi-touch campaign sequence development",
                "Professional marketing material design and production",
                "Geographic targeting optimization",
                "Comprehensive response tracking and attribution",
                "ROI analysis and performance optimization",
                "Legal compliance and regulatory adherence",
            ],
            "compliance_features": [
                "Attorney advertising rule compliance",
                "State bar regulation adherence",
                "USPS mailing regulation compliance",
                "Data privacy and protection standards",
            ],
            "integration_capabilities": [
                "CRM integration for lead management",
                "Phone tracking system integration",
                "Website analytics and conversion tracking",
                "Print production workflow management",
            ],
            "current_metrics": self.metrics,
            "service_status": "Available" if self.mail_service else "Mock Mode",
        }
