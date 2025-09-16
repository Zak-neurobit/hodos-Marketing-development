"""Criminal Defense Emergency Response Agent - Specialized for Crisis Marketing.

ELITE Criminal Defense Emergency Marketing Expert specializing in:
- DUI/DWI immediate response campaigns (24/7 activation)
- Arrest response marketing with geofencing around jails/courts
- White collar crime defense positioning
- Federal criminal defense specialization
- Drug crime defense campaigns
- Domestic violence defense (sensitive handling required)
- Crisis communication and reputation management

Emergency response capabilities:
- 5-minute campaign activation for arrests
- Geographic targeting within 1 mile of jails/courts
- 24/7/365 availability campaigns
- Mobile-first emergency intake funnels
- Crisis communication protocols
"""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

try:
    from langchain_core.tools import tool
    from langchain_core.messages import AIMessage, HumanMessage
except ImportError:
    # Fallback for testing without langchain_core
    def tool(func):
        return func

    class AIMessage:
        def __init__(self, content):
            self.content = content

    class HumanMessage:
        def __init__(self, content):
            self.content = content


try:
    from loguru import logger
except ImportError:
    # Fallback for testing without loguru
    import logging

    logger = logging.getLogger(__name__)

try:
    from sqlalchemy.ext.asyncio import AsyncSession
except ImportError:
    # Fallback for testing
    class AsyncSession:
        pass


try:
    from core.ai_service import AIService
    from core.config import settings
    from core.langgraph_base import AgentState, BaseAgent, MarketingAgent
except ImportError:
    # Fallback for testing without core modules
    class BaseAgent:
        def __init__(self, name, tools=None, temperature=0.7):
            self.name = name
            self.tools = tools or []

    class MarketingAgent:
        def __init__(self, name, specialty, tools=None, temperature=0.7, **kwargs):
            self.name = name
            self.specialty = specialty
            self.tools = tools or []
            self.temperature = temperature

    class AgentState:
        pass

    class Settings:
        pass

    settings = Settings()

    class AIService:
        def __init__(self):
            pass


class CriminalDefenseType(Enum):
    """Criminal defense case types for specialized marketing."""

    DUI_DWI = "dui_dwi"
    WHITE_COLLAR = "white_collar"
    DRUG_CRIMES = "drug_crimes"
    VIOLENT_CRIMES = "violent_crimes"
    DOMESTIC_VIOLENCE = "domestic_violence"
    FEDERAL_CRIMES = "federal_crimes"
    JUVENILE = "juvenile"
    TRAFFIC_VIOLATIONS = "traffic_violations"
    EXPUNGEMENT = "expungement"
    PROBATION_VIOLATIONS = "probation_violations"


class EmergencyLevel(Enum):
    """Emergency response levels for immediate activation."""

    CRITICAL = "critical"  # Arrest, jail booking - immediate response
    URGENT = "urgent"  # Court date within 48 hours
    HIGH = "high"  # Court date within 7 days
    STANDARD = "standard"  # Regular consultation request


class GeographicRadius(Enum):
    """Geographic targeting radius from jails/courts."""

    IMMEDIATE = 0.25  # Quarter mile - jail/courthouse
    CLOSE = 0.5  # Half mile - surrounding area
    LOCAL = 1.0  # One mile - local community
    EXTENDED = 2.0  # Two miles - broader area


class CriminalDefenseEmergencyAgent(MarketingAgent):
    """Elite criminal defense emergency response specialist."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.ai_service = AIService()

        # Emergency response campaign templates
        self.emergency_templates = {
            "dui_dwi": {
                "emergency_headlines": [
                    "ARRESTED FOR DUI? Call Now - Free Consultation",
                    "DUI Defense - Former Prosecutor - Available 24/7",
                    "Keep Your License - DUI Attorney On Call",
                    "DUI Arrest? Don't Talk - Call Us First",
                ],
                "immediate_keywords": [
                    "DUI lawyer near me",
                    "arrested for DUI",
                    "DUI attorney 24/7",
                    "emergency DUI defense",
                    "DUI help now",
                ],
                "crisis_messaging": [
                    "Time is critical - Contact us immediately",
                    "Protect your rights - Don't talk to police alone",
                    "24/7 emergency hotline for arrests",
                    "Former prosecutors defending DUI cases",
                    "Free jail consultation available now",
                ],
                "compliance_notes": [
                    "Cannot guarantee outcomes",
                    "Must include attorney advertising disclaimer",
                    "Emphasize consultation, not guaranteed results",
                ],
            },
            "white_collar": {
                "emergency_headlines": [
                    "Federal Investigation? Elite White Collar Defense",
                    "Under Investigation? Confidential Consultation",
                    "Securities Fraud Defense - Former Federal Prosecutor",
                    "Corporate Crime Defense - Protect Your Future",
                ],
                "immediate_keywords": [
                    "white collar defense attorney",
                    "federal investigation lawyer",
                    "securities fraud defense",
                    "embezzlement attorney",
                    "corporate crime lawyer",
                ],
                "crisis_messaging": [
                    "Confidential consultation for investigations",
                    "Former federal prosecutors on your side",
                    "Protect your reputation and freedom",
                    "24/7 availability for urgent matters",
                    "Discreet handling of sensitive cases",
                ],
            },
            "domestic_violence": {
                "emergency_headlines": [
                    "Domestic Violence Charges? Compassionate Defense",
                    "False Accusations? Protect Your Rights",
                    "Domestic Violence Attorney - Available Now",
                    "Restraining Order Defense - Call Immediately",
                ],
                "immediate_keywords": [
                    "domestic violence attorney",
                    "restraining order defense",
                    "false accusation lawyer",
                    "domestic assault defense",
                    "emergency protection order",
                ],
                "crisis_messaging": [
                    "Sensitive handling of personal matters",
                    "Protect your family and future",
                    "Confidential consultation available",
                    "Understanding of complex family dynamics",
                    "24/7 support during crisis",
                ],
                "sensitivity_requirements": [
                    "Avoid victim-blaming language",
                    "Emphasize support for all parties",
                    "Focus on legal rights protection",
                    "Maintain confidentiality emphasis",
                ],
            },
            "federal_crimes": {
                "emergency_headlines": [
                    "Federal Charges? Elite Federal Defense Team",
                    "FBI Investigation? Former Federal Prosecutor",
                    "Federal Court Experience - Call Immediately",
                    "Federal Criminal Defense - Nationwide Representation",
                ],
                "immediate_keywords": [
                    "federal criminal defense",
                    "federal charges attorney",
                    "FBI investigation lawyer",
                    "federal court defense",
                    "federal prosecutor defense",
                ],
                "crisis_messaging": [
                    "Federal court experience essential",
                    "Former federal prosecutors defending you",
                    "Nationwide federal defense capability",
                    "Complex federal litigation experience",
                    "24/7 availability for federal matters",
                ],
            },
        }

        # Emergency response protocols
        self.emergency_protocols = {
            "5_minute_activation": "Automated campaign launch within 5 minutes of trigger",
            "geofencing_activation": "Location-based campaign activation near jails/courts",
            "crisis_hotline": "Dedicated emergency intake line with attorney availability",
            "mobile_optimization": "100% mobile-optimized emergency landing pages",
            "reputation_protection": "Immediate reputation management protocols",
        }

        # Geofencing locations (jail/court proximity marketing)
        self.geofence_targets = {
            "county_jail": {
                "radius": GeographicRadius.IMMEDIATE,
                "urgency": EmergencyLevel.CRITICAL,
                "messaging": "Just arrested? Call before talking to anyone else",
            },
            "courthouse": {
                "radius": GeographicRadius.CLOSE,
                "urgency": EmergencyLevel.URGENT,
                "messaging": "Court appearance today? Emergency consultation available",
            },
            "police_station": {
                "radius": GeographicRadius.LOCAL,
                "urgency": EmergencyLevel.HIGH,
                "messaging": "Police questioning? Protect your rights - call now",
            },
            "federal_building": {
                "radius": GeographicRadius.EXTENDED,
                "urgency": EmergencyLevel.CRITICAL,
                "messaging": "Federal investigation? Elite defense team available 24/7",
            },
        }

        tools = [
            self.create_emergency_response_campaign,
            self.activate_geofencing_campaign,
            self.generate_crisis_intake_funnel,
            self.create_reputation_management_protocol,
            self.analyze_criminal_defense_competition,
            self.optimize_emergency_keywords,
        ]

        super().__init__(
            name="CriminalDefenseEmergencyExpert",
            specialty="Criminal Defense Emergency Response Marketing",
            tools=tools,
            temperature=0.2,  # Very precise for legal emergencies
        )
        logger.info(
            "CriminalDefenseEmergencyAgent initialized - Elite Emergency Response Specialist",
        )

    @tool
    async def create_emergency_response_campaign(
        self,
        firm_name: str,
        defense_types: list[str],
        geographic_area: str,
        emergency_budget: float,
        response_time_requirement: str = "5_minutes",
        includes_24_7_availability: bool = True,
        has_jail_consultation_service: bool = True,
    ) -> dict[str, Any]:
        """
        Create comprehensive emergency response campaign for criminal defense.

        Args:
            firm_name: Criminal defense firm name
            defense_types: Types of criminal defense (DUI, white collar, etc.)
            geographic_area: Primary geographic coverage area
            emergency_budget: Emergency campaign budget
            response_time_requirement: Maximum response time for activation
            includes_24_7_availability: Whether firm offers 24/7 availability
            has_jail_consultation_service: Whether firm offers jail consultations

        Returns:
            Complete emergency response campaign strategy

        """
        try:
            logger.info(f"Creating emergency response campaign for {firm_name}")

            # Validate defense types
            validated_types = self._validate_defense_types(defense_types)
            emergency_level = self._determine_emergency_level(response_time_requirement)

            campaign = {
                "campaign_name": f"{firm_name} Emergency Criminal Defense Response",
                "activation_triggers": {},
                "geofencing_strategy": {},
                "emergency_channels": {},
                "crisis_messaging": {},
                "intake_optimization": {},
                "reputation_management": {},
                "compliance_framework": {},
                "automation_setup": {},
                "24_7_protocols": {},
                "projected_response_metrics": {},
            }

            # Set activation triggers
            campaign["activation_triggers"] = await self._setup_activation_triggers(
                validated_types,
                emergency_level,
                geographic_area,
            )

            # Configure geofencing strategy
            campaign["geofencing_strategy"] = await self._setup_geofencing_strategy(
                geographic_area,
                validated_types,
                emergency_budget,
            )

            # Determine emergency channels
            campaign["emergency_channels"] = await self._configure_emergency_channels(
                validated_types,
                emergency_budget,
                includes_24_7_availability,
            )

            # Create crisis messaging
            campaign["crisis_messaging"] = await self._create_crisis_messaging(
                firm_name,
                validated_types,
                includes_24_7_availability,
            )

            # Optimize intake process for emergencies
            campaign["intake_optimization"] = await self._optimize_emergency_intake(
                validated_types,
                has_jail_consultation_service,
                includes_24_7_availability,
            )

            # Setup reputation management
            campaign["reputation_management"] = await self._setup_reputation_management(
                firm_name,
                validated_types,
            )

            # Create compliance framework
            campaign["compliance_framework"] = await self._create_compliance_framework(
                validated_types,
                geographic_area,
            )

            # Configure automation
            campaign["automation_setup"] = await self._setup_emergency_automation(
                campaign["activation_triggers"],
                campaign["emergency_channels"],
            )

            # Setup 24/7 protocols
            if includes_24_7_availability:
                campaign["24_7_protocols"] = await self._setup_24_7_protocols(
                    validated_types,
                    has_jail_consultation_service,
                )

            # Project response metrics
            campaign[
                "projected_response_metrics"
            ] = await self._project_emergency_metrics(
                emergency_budget,
                validated_types,
                emergency_level,
            )

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "campaign": campaign,
                    "emergency_readiness_score": await self._calculate_readiness_score(
                        campaign,
                    ),
                    "activation_checklist": await self._create_activation_checklist(
                        campaign
                    ),
                    "compliance_status": await self._validate_compliance(
                        campaign,
                        geographic_area,
                    ),
                    "projected_emergency_leads": campaign["projected_response_metrics"][
                        "emergency_leads"
                    ],
                    "response_time_guarantee": response_time_requirement,
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error creating emergency response campaign: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def activate_geofencing_campaign(
        self,
        firm_name: str,
        target_locations: list[Dict[str, Any]],
        defense_types: List[str],
        geofence_budget: float,
        activation_hours: str = "24_7",
        radius_miles: float = 1.0,
    ) -> dict[str, Any]:
        """
        Activate geofencing campaigns around jails, courts, and police stations.

        Args:
            firm_name: Criminal defense firm name
            target_locations: List of locations to geofence
            defense_types: Types of criminal defense
            geofence_budget: Budget for geofencing campaigns
            activation_hours: Hours when geofencing is active
            radius_miles: Geofencing radius in miles

        Returns:
            Activated geofencing campaign configuration

        """
        try:
            logger.info(f"Activating geofencing campaigns for {firm_name}")

            validated_types = self._validate_defense_types(defense_types)
            self._convert_radius_to_enum(radius_miles)

            geofencing = {
                "active_geofences": {},
                "location_specific_messaging": {},
                "budget_allocation": {},
                "targeting_parameters": {},
                "activation_schedule": {},
                "performance_tracking": {},
                "emergency_escalation": {},
            }

            # Configure each geofenced location
            for location in target_locations:
                location_key = location.get("name", "unknown_location")

                geofencing["active_geofences"][location_key] = {
                    "coordinates": location.get("coordinates", {}),
                    "radius_miles": radius_miles,
                    "location_type": location.get("type", "courthouse"),
                    "priority_level": self._determine_location_priority(
                        location.get("type"),
                    ),
                    "activation_triggers": await self._setup_location_triggers(
                        location, validated_types
                    ),
                }

                # Create location-specific messaging
                geofencing["location_specific_messaging"][
                    location_key
                ] = await self._create_location_messaging(
                    location,
                    validated_types,
                    firm_name,
                )

                # Allocate budget per location
                location_priority = geofencing["active_geofences"][location_key][
                    "priority_level"
                ]
                budget_percentage = self._calculate_location_budget_percentage(
                    location_priority,
                    len(target_locations),
                )
                geofencing["budget_allocation"][location_key] = (
                    geofence_budget * budget_percentage
                )

            # Setup targeting parameters
            geofencing["targeting_parameters"] = await self._setup_geofence_targeting(
                validated_types,
                activation_hours,
                radius_miles,
            )

            # Configure activation schedule
            geofencing[
                "activation_schedule"
            ] = await self._configure_activation_schedule(
                activation_hours,
                target_locations,
            )

            # Setup performance tracking
            geofencing["performance_tracking"] = await self._setup_geofence_tracking(
                target_locations,
                validated_types,
            )

            # Configure emergency escalation
            geofencing["emergency_escalation"] = await self._setup_emergency_escalation(
                target_locations,
                validated_types,
            )

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "geofencing": geofencing,
                    "total_geofences": len(target_locations),
                    "coverage_area": f"{radius_miles} mile radius per location",
                    "activation_status": "ACTIVE",
                    "emergency_response_ready": True,
                    "compliance_verified": await self._verify_geofence_compliance(
                        geofencing,
                    ),
                    "projected_emergency_captures": await self._project_geofence_captures(
                        geofencing, geofence_budget
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error activating geofencing campaign: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def generate_crisis_intake_funnel(
        self,
        firm_name: str,
        defense_types: list[str],
        emergency_scenarios: List[str],
        includes_jail_consultation: bool = True,
        has_interpreter_services: bool = False,
        accepts_collect_calls: bool = True,
    ) -> dict[str, Any]:
        """
        Generate optimized crisis intake funnel for emergency situations.

        Args:
            firm_name: Criminal defense firm name
            defense_types: Types of criminal defense
            emergency_scenarios: Emergency scenarios to optimize for
            includes_jail_consultation: Whether firm offers jail consultations
            has_interpreter_services: Whether interpreter services available
            accepts_collect_calls: Whether firm accepts collect calls

        Returns:
            Complete crisis intake funnel optimization

        """
        try:
            logger.info(f"Generating crisis intake funnel for {firm_name}")

            validated_types = self._validate_defense_types(defense_types)

            intake_funnel = {
                "emergency_entry_points": {},
                "crisis_qualification": {},
                "urgency_routing": {},
                "emergency_forms": {},
                "jail_consultation_flow": {},
                "multilingual_support": {},
                "payment_emergency_options": {},
                "followup_protocols": {},
                "crisis_support_resources": {},
            }

            # Configure emergency entry points
            intake_funnel[
                "emergency_entry_points"
            ] = await self._configure_emergency_entry_points(
                validated_types,
                emergency_scenarios,
                accepts_collect_calls,
            )

            # Setup crisis qualification
            intake_funnel[
                "crisis_qualification"
            ] = await self._setup_crisis_qualification(
                validated_types,
                emergency_scenarios,
            )

            # Configure urgency routing
            intake_funnel["urgency_routing"] = await self._configure_urgency_routing(
                validated_types,
                includes_jail_consultation,
            )

            # Create emergency forms
            intake_funnel["emergency_forms"] = await self._create_emergency_forms(
                validated_types,
                emergency_scenarios,
            )

            # Setup jail consultation flow
            if includes_jail_consultation:
                intake_funnel[
                    "jail_consultation_flow"
                ] = await self._setup_jail_consultation_flow(validated_types)

            # Configure multilingual support
            if has_interpreter_services:
                intake_funnel[
                    "multilingual_support"
                ] = await self._configure_multilingual_support(
                    validated_types,
                    emergency_scenarios,
                )

            # Setup emergency payment options
            intake_funnel[
                "payment_emergency_options"
            ] = await self._setup_emergency_payment_options(validated_types)

            # Configure follow-up protocols
            intake_funnel[
                "followup_protocols"
            ] = await self._configure_followup_protocols(
                validated_types,
                emergency_scenarios,
            )

            # Setup crisis support resources
            intake_funnel[
                "crisis_support_resources"
            ] = await self._setup_crisis_support_resources(validated_types)

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "intake_funnel": intake_funnel,
                    "emergency_conversion_optimization": await self._optimize_emergency_conversion(
                        intake_funnel,
                    ),
                    "crisis_readiness_score": await self._calculate_crisis_readiness_score(
                        intake_funnel
                    ),
                    "jail_consultation_ready": includes_jail_consultation,
                    "multilingual_ready": has_interpreter_services,
                    "collect_call_enabled": accepts_collect_calls,
                    "projected_emergency_conversion_rate": await self._project_emergency_conversion_rate(
                        intake_funnel,
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error generating crisis intake funnel: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def create_reputation_management_protocol(
        self,
        firm_name: str,
        defense_types: list[str],
        crisis_scenarios: List[str],
        monitoring_intensity: str = "high",
        response_time_hours: int = 1,
    ) -> dict[str, Any]:
        """
        Create reputation management protocol for criminal defense crises.

        Args:
            firm_name: Criminal defense firm name
            defense_types: Types of criminal defense
            crisis_scenarios: Crisis scenarios to prepare for
            monitoring_intensity: Level of monitoring intensity
            response_time_hours: Maximum response time for reputation issues

        Returns:
            Complete reputation management protocol

        """
        try:
            logger.info(f"Creating reputation management protocol for {firm_name}")

            validated_types = self._validate_defense_types(defense_types)

            reputation_protocol = {
                "monitoring_setup": {},
                "crisis_response_plan": {},
                "proactive_content_strategy": {},
                "review_management": {},
                "media_relations": {},
                "client_communication": {},
                "legal_compliance": {},
                "escalation_procedures": {},
            }

            # Setup monitoring
            reputation_protocol[
                "monitoring_setup"
            ] = await self._setup_reputation_monitoring(
                firm_name,
                validated_types,
                monitoring_intensity,
            )

            # Create crisis response plan
            reputation_protocol[
                "crisis_response_plan"
            ] = await self._create_crisis_response_plan(
                firm_name,
                validated_types,
                crisis_scenarios,
                response_time_hours,
            )

            # Develop proactive content strategy
            reputation_protocol[
                "proactive_content_strategy"
            ] = await self._develop_proactive_content_strategy(
                firm_name,
                validated_types,
            )

            # Setup review management
            reputation_protocol[
                "review_management"
            ] = await self._setup_review_management(firm_name, validated_types)

            # Configure media relations
            reputation_protocol[
                "media_relations"
            ] = await self._configure_media_relations(
                firm_name,
                validated_types,
                crisis_scenarios,
            )

            # Setup client communication protocols
            reputation_protocol[
                "client_communication"
            ] = await self._setup_client_communication_protocols(validated_types)

            # Ensure legal compliance
            reputation_protocol[
                "legal_compliance"
            ] = await self._ensure_legal_compliance(validated_types, crisis_scenarios)

            # Create escalation procedures
            reputation_protocol[
                "escalation_procedures"
            ] = await self._create_escalation_procedures(
                crisis_scenarios,
                response_time_hours,
            )

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "reputation_protocol": reputation_protocol,
                    "monitoring_coverage": await self._calculate_monitoring_coverage(
                        reputation_protocol,
                    ),
                    "crisis_preparedness_score": await self._calculate_crisis_preparedness_score(
                        reputation_protocol
                    ),
                    "response_time_guarantee": f"{response_time_hours} hours",
                    "compliance_verified": await self._verify_compliance(
                        reputation_protocol,
                    ),
                    "activation_checklist": await self._create_reputation_activation_checklist(
                        reputation_protocol
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error creating reputation management protocol: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def analyze_criminal_defense_competition(
        self,
        firm_name: str,
        competitors: list[str],
        defense_types: List[str],
        geographic_area: str,
        analysis_focus: str = "emergency_response",
    ) -> dict[str, Any]:
        """
        Analyze criminal defense competition focusing on emergency response capabilities.

        Args:
            firm_name: Your criminal defense firm name
            competitors: List of competitor firms
            defense_types: Types of criminal defense to analyze
            geographic_area: Geographic market area
            analysis_focus: Focus area for analysis

        Returns:
            Comprehensive competitive analysis for criminal defense

        """
        try:
            logger.info(f"Analyzing criminal defense competition for {firm_name}")

            validated_types = self._validate_defense_types(defense_types)

            analysis = {
                "emergency_response_comparison": {},
                "availability_analysis": {},
                "reputation_comparison": {},
                "marketing_strategy_analysis": {},
                "pricing_analysis": {},
                "service_differentiation": {},
                "digital_presence_gaps": {},
                "opportunity_matrix": {},
                "competitive_advantages": {},
            }

            # Analyze emergency response capabilities
            for competitor in competitors:
                analysis["emergency_response_comparison"][
                    competitor
                ] = await self._analyze_competitor_emergency_response(
                    competitor,
                    validated_types,
                )

                # Analyze availability
                analysis["availability_analysis"][
                    competitor
                ] = await self._analyze_competitor_availability(
                    competitor,
                    validated_types,
                )

                # Compare reputation
                analysis["reputation_comparison"][
                    competitor
                ] = await self._analyze_competitor_reputation(
                    competitor,
                    validated_types,
                )

                # Analyze marketing strategies
                analysis["marketing_strategy_analysis"][
                    competitor
                ] = await self._analyze_competitor_marketing_strategies(
                    competitor,
                    validated_types,
                )

                # Analyze pricing
                analysis["pricing_analysis"][
                    competitor
                ] = await self._analyze_competitor_pricing(competitor, validated_types)

            # Identify service differentiation opportunities
            analysis[
                "service_differentiation"
            ] = await self._identify_service_differentiation_opportunities(
                analysis["emergency_response_comparison"],
                analysis["availability_analysis"],
                validated_types,
            )

            # Find digital presence gaps
            analysis["digital_presence_gaps"] = await self._find_digital_presence_gaps(
                competitors,
                validated_types,
                geographic_area,
            )

            # Create opportunity matrix
            analysis[
                "opportunity_matrix"
            ] = await self._create_criminal_defense_opportunity_matrix(
                analysis,
                validated_types,
            )

            # Identify competitive advantages
            analysis[
                "competitive_advantages"
            ] = await self._identify_criminal_defense_competitive_advantages(
                firm_name,
                analysis,
                validated_types,
            )

            return {
                "success": True,
                "data": {
                    "firm_name": firm_name,
                    "analysis": analysis,
                    "market_positioning_recommendations": await self._create_positioning_recommendations(
                        analysis,
                        validated_types,
                    ),
                    "emergency_response_gaps": await self._identify_emergency_response_gaps(
                        analysis
                    ),
                    "quick_win_opportunities": await self._identify_criminal_defense_quick_wins(
                        analysis,
                    ),
                    "long_term_strategy": await self._develop_long_term_competitive_strategy(
                        analysis, validated_types
                    ),
                    "market_domination_plan": await self._create_market_domination_plan(
                        analysis,
                        validated_types,
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error analyzing criminal defense competition: {e}")
            return {"success": False, "error": str(e)}

    @tool
    async def optimize_emergency_keywords(
        self,
        defense_types: list[str],
        geographic_area: str,
        emergency_scenarios: List[str],
        budget_allocation: Dict[str, float],
        bid_strategy: str = "target_impression_share",
    ) -> dict[str, Any]:
        """
        Optimize emergency keywords for immediate criminal defense response.

        Args:
            defense_types: Types of criminal defense
            geographic_area: Geographic targeting area
            emergency_scenarios: Emergency scenarios to optimize for
            budget_allocation: Budget allocation by defense type
            bid_strategy: Bidding strategy for emergency keywords

        Returns:
            Optimized emergency keyword strategy

        """
        try:
            logger.info("Optimizing emergency keywords for criminal defense")

            validated_types = self._validate_defense_types(defense_types)

            keyword_optimization = {
                "emergency_keyword_groups": {},
                "bid_optimization": {},
                "negative_keywords": {},
                "geographic_modifiers": {},
                "time_based_adjustments": {},
                "urgency_modifiers": {},
                "compliance_keywords": {},
                "performance_projections": {},
            }

            # Create emergency keyword groups
            for defense_type in validated_types:
                keyword_optimization["emergency_keyword_groups"][
                    defense_type.value
                ] = await self._create_emergency_keyword_group(
                    defense_type,
                    geographic_area,
                    emergency_scenarios,
                )

            # Optimize bids for emergency keywords
            keyword_optimization[
                "bid_optimization"
            ] = await self._optimize_emergency_bids(
                keyword_optimization["emergency_keyword_groups"],
                budget_allocation,
                bid_strategy,
            )

            # Identify negative keywords
            keyword_optimization[
                "negative_keywords"
            ] = await self._identify_emergency_negative_keywords(
                validated_types,
                emergency_scenarios,
            )

            # Add geographic modifiers
            keyword_optimization[
                "geographic_modifiers"
            ] = await self._add_geographic_modifiers(
                keyword_optimization["emergency_keyword_groups"],
                geographic_area,
            )

            # Configure time-based adjustments
            keyword_optimization[
                "time_based_adjustments"
            ] = await self._configure_time_based_adjustments(
                validated_types,
                emergency_scenarios,
            )

            # Add urgency modifiers
            keyword_optimization[
                "urgency_modifiers"
            ] = await self._add_urgency_modifiers(
                keyword_optimization["emergency_keyword_groups"],
            )

            # Ensure compliance keywords
            keyword_optimization[
                "compliance_keywords"
            ] = await self._ensure_compliance_keywords(validated_types, geographic_area)

            # Project performance
            keyword_optimization[
                "performance_projections"
            ] = await self._project_keyword_performance(
                keyword_optimization,
                budget_allocation,
            )

            return {
                "success": True,
                "data": {
                    "keyword_optimization": keyword_optimization,
                    "total_emergency_keywords": await self._count_total_keywords(
                        keyword_optimization,
                    ),
                    "projected_emergency_traffic": keyword_optimization[
                        "performance_projections"
                    ]["traffic"],
                    "projected_emergency_leads": keyword_optimization[
                        "performance_projections"
                    ]["leads"],
                    "emergency_readiness_score": await self._calculate_keyword_emergency_readiness_score(
                        keyword_optimization,
                    ),
                    "compliance_verified": await self._verify_keyword_compliance(
                        keyword_optimization, geographic_area
                    ),
                    "implementation_priority": await self._prioritize_keyword_implementation(
                        keyword_optimization,
                    ),
                    "created_at": datetime.now(UTC).isoformat(),
                },
            }

        except Exception as e:
            logger.error(f"Error optimizing emergency keywords: {e}")
            return {"success": False, "error": str(e)}

    # Helper methods (implementing key functionality)

    def _validate_defense_types(
        self, defense_types: list[str]
    ) -> List[CriminalDefenseType]:
        """Validate and convert defense types"""
        validated = []
        for defense_type in defense_types:
            try:
                validated.append(
                    CriminalDefenseType(defense_type.lower().replace(" ", "_")),
                )
            except ValueError:
                logger.warning(f"Unknown criminal defense type: {defense_type}")
        return validated if validated else [CriminalDefenseType.DUI_DWI]

    def _determine_emergency_level(
        self,
        response_time_requirement: str,
    ) -> EmergencyLevel:
        """Determine emergency level based on response time"""
        if (
            "immediate" in response_time_requirement.lower()
            or "5" in response_time_requirement
        ):
            return EmergencyLevel.CRITICAL
        elif (
            "urgent" in response_time_requirement.lower()
            or "30" in response_time_requirement
        ):
            return EmergencyLevel.URGENT
        elif (
            "high" in response_time_requirement.lower()
            or "60" in response_time_requirement
        ):
            return EmergencyLevel.HIGH
        else:
            return EmergencyLevel.STANDARD

    def _convert_radius_to_enum(self, radius_miles: float) -> GeographicRadius:
        """Convert radius miles to GeographicRadius enum."""
        if radius_miles <= 0.25:
            return GeographicRadius.IMMEDIATE
        elif radius_miles <= 0.5:
            return GeographicRadius.CLOSE
        elif radius_miles <= 1.0:
            return GeographicRadius.LOCAL
        else:
            return GeographicRadius.EXTENDED

    async def _setup_activation_triggers(
        self,
        defense_types: list[CriminalDefenseType],
        emergency_level: EmergencyLevel,
        geographic_area: str,
    ) -> Dict[str, Any]:
        """Setup campaign activation triggers."""
        triggers = {
            "time_based": {
                "immediate": "0-5 minutes",
                "urgent": "5-30 minutes",
                "standard": "30-60 minutes",
            },
            "location_based": {
                "jail_booking": "Immediate activation within 0.25 miles",
                "court_appearance": "Activate 2 hours before court time",
                "police_station": "Activate during questioning hours",
            },
            "keyword_based": {
                "emergency_terms": ["arrested", "jail", "booking", "charges", "help"],
                "urgency_indicators": ["now", "immediate", "tonight", "emergency"],
            },
            "automation_rules": {
                "budget_scaling": "Increase bids 200% during emergency hours",
                "geographic_expansion": "Expand radius during high-demand periods",
                "message_urgency": "Activate emergency messaging variants",
            },
        }

        return triggers

    async def _project_emergency_metrics(
        self,
        emergency_budget: float,
        defense_types: list[CriminalDefenseType],
        emergency_level: EmergencyLevel,
    ) -> Dict[str, Any]:
        """Project emergency response metrics"""
        # Emergency conversion rates are higher due to urgency
        emergency_multiplier = {
            EmergencyLevel.CRITICAL: 3.0,
            EmergencyLevel.URGENT: 2.5,
            EmergencyLevel.HIGH: 2.0,
            EmergencyLevel.STANDARD: 1.5,
        }

        base_conversion_rate = 0.15  # 15% base conversion for criminal defense
        emergency_conversion_rate = (
            base_conversion_rate * emergency_multiplier[emergency_level]
        )

        estimated_emergency_traffic = (
            emergency_budget * 50
        )  # Higher CPC for emergency keywords
        emergency_leads = estimated_emergency_traffic * emergency_conversion_rate

        return {
            "emergency_leads": int(emergency_leads),
            "emergency_conversion_rate": emergency_conversion_rate,
            "emergency_traffic": int(estimated_emergency_traffic),
            "average_response_time": "5 minutes",
            "crisis_capture_rate": 0.85,  # 85% of crisis inquiries captured
            "jail_consultation_requests": int(
                emergency_leads * 0.4,
            ),  # 40% need jail consultation
            "federal_case_inquiries": int(emergency_leads * 0.1)
            if CriminalDefenseType.FEDERAL_CRIMES in defense_types
            else 0,
        }

    async def _calculate_readiness_score(self, campaign: dict[str, Any]) -> int:
        """Calculate emergency readiness score"""
        score = 0

        # Activation triggers (+20 points)
        if campaign.get("activation_triggers", {}).get("time_based"):
            score += 20

        # Geofencing strategy (+20 points)
        if campaign.get("geofencing_strategy", {}):
            score += 20

        # 24/7 protocols (+20 points)
        if campaign.get("24_7_protocols", {}):
            score += 20

        # Crisis messaging (+15 points)
        if campaign.get("crisis_messaging", {}):
            score += 15

        # Compliance framework (+15 points)
        if campaign.get("compliance_framework", {}):
            score += 15

        # Automation setup (+10 points)
        if campaign.get("automation_setup", {}):
            score += 10

        return min(100, score)

    async def _create_activation_checklist(self, campaign: dict[str, Any]) -> List[str]:
        """Create emergency activation checklist"""
        checklist = [
            "✓ Emergency hotline number configured and tested",
            "✓ Geofencing campaigns activated around target locations",
            "✓ Crisis messaging approved by legal compliance",
            "✓ 24/7 intake staff trained on emergency protocols",
            "✓ Mobile landing pages optimized for emergency scenarios",
            "✓ Attorney availability confirmed for jail consultations",
            "✓ Automated bid adjustments configured for emergency keywords",
            "✓ Reputation monitoring alerts activated",
            "✓ Emergency budget allocation approved and funded",
            "✓ Collect call acceptance capability verified",
        ]

        return checklist


# Initialize the agent
async def get_criminal_defense_emergency_agent(
    session: AsyncSession,
) -> CriminalDefenseEmergencyAgent:
    """Factory function to create CriminalDefenseEmergencyAgent instance."""
    return CriminalDefenseEmergencyAgent(session)
