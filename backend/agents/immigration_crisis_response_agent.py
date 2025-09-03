"""Immigration Crisis Response Agent - Emergency Legal Marketing System.

EMERGENCY RESPONSE CAPABILITIES:
- ICE raid response and emergency deportation defense marketing
- Family separation crisis communication and rapid client acquisition
- DACA renewal and protection campaign automation
- Emergency stay and bond hearing urgent marketing
- Detention center outreach and family support coordination
- Community organization partnerships for crisis response
- 24/7 multilingual crisis hotline integration and management
- Emergency legal intervention marketing and client triage

CRISIS COMMUNICATION FEATURES:
- Real-time emergency response campaign activation
- Multi-channel crisis communication (SMS, email, social media)
- Community alert systems and rapid notification networks
- Emergency consultation scheduling and intake automation
- Crisis-specific messaging and culturally sensitive outreach
- Family notification systems and support coordination
- Legal rights information dissemination during emergencies.
"""

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Dict, List

from langchain_core.tools import tool
from loguru import logger

from core.ai_service import AIService
from core.langgraph_base import BaseAgent


class ImmigrationCrisisType(Enum):
    """Types of immigration crises requiring immediate response."""

    ICE_RAID = "ice_raid"
    FAMILY_SEPARATION = "family_separation"
    DEPORTATION_ORDER = "deportation_order"
    DETENTION = "detention"
    DACA_EMERGENCY = "daca_emergency"
    POLICY_CHANGE = "policy_change"
    COURT_DEADLINE = "court_deadline"
    ASYLUM_DENIAL = "asylum_denial"
    BOND_HEARING = "bond_hearing"
    WORKPLACE_RAID = "workplace_raid"


class CrisisUrgencyLevel(Enum):
    """Crisis urgency levels for response prioritization."""

    CRITICAL = "critical"  # Immediate life/liberty threat
    HIGH = "high"  # Urgent deadline within 24-48 hours
    MODERATE = "moderate"  # Important deadline within 1 week
    STANDARD = "standard"  # Non-urgent but time-sensitive


class CrisisResponseChannel(Enum):
    """Communication channels for crisis response."""

    SMS = "sms"
    EMAIL = "email"
    SOCIAL_MEDIA = "social_media"
    COMMUNITY_ALERT = "community_alert"
    PHONE_TREE = "phone_tree"
    WEBSITE_BANNER = "website_banner"
    LOCAL_NEWS = "local_news"
    RADIO = "radio"


@dataclass
class ImmigrationCrisisData:
    """Immigration crisis response data structure."""

    crisis_type: ImmigrationCrisisType
    urgency_level: CrisisUrgencyLevel
    affected_communities: list[str] = field(default_factory=list)
    geographic_areas: List[str] = field(default_factory=list)
    response_channels: List[CrisisResponseChannel] = field(default_factory=list)
    estimated_affected_count: int = 0
    crisis_duration_hours: int = 24
    languages_needed: list[str] = field(default_factory=list)
    legal_services_required: List[str] = field(default_factory=list)
    emergency_contact_info: Dict[str, str] = field(default_factory=dict)


@dataclass
class CrisisResponseMetrics:
    """Metrics for tracking crisis response effectiveness."""

    response_time_minutes: int = 0
    calls_answered: int = 0
    consultations_scheduled: int = 0
    emergency_interventions: int = 0
    community_reach: int = 0
    languages_served: int = 0
    successful_outcomes: int = 0
    follow_up_needed: int = 0


class ImmigrationCrisisResponseAgent(BaseAgent):
    """Immigration Crisis Response Agent for emergency legal marketing.

    Handles comprehensive immigration crisis response with:
    - Real-time emergency campaign activation
    - Multi-channel crisis communication systems
    - Community partnership and rapid response networks
    - Emergency consultation and legal triage
    - Crisis-specific messaging and cultural sensitivity
    - Family notification and support coordination
    """

    def __init__(self):
        super().__init__(
            name="Immigration Crisis Response Agent",
            description="Specialized agent for immigration emergency response and crisis marketing",
            version="1.0.0",
        )
        self.ai_service = AIService()
        self._initialize_crisis_templates()

    def _initialize_crisis_templates(self):
        """Initialize crisis-specific response templates."""
        self.crisis_response_templates = {
            ImmigrationCrisisType.ICE_RAID: {
                "urgent_messages": [
                    "EMERGENCY: ICE Raid Response Available",
                    "Know Your Rights During ICE Raids",
                    "Immediate Legal Help Available",
                    "Protect Your Family - Call Now",
                ],
                "action_items": [
                    "Activate 24/7 emergency hotline",
                    "Deploy rapid response legal team",
                    "Notify community organizations",
                    "Prepare know-your-rights materials",
                    "Set up family notification system",
                ],
                "legal_priorities": [
                    "Emergency stays of removal",
                    "Bond hearings for detained individuals",
                    "Family notification and support",
                    "Document preservation",
                    "Rights advisement",
                ],
                "community_messaging": {
                    "safety": "Stay calm, know your rights, help is available",
                    "action": "Do not open doors without warrant, call emergency line",
                    "support": "Free consultations, experienced attorneys, multilingual support",
                },
            },
            ImmigrationCrisisType.FAMILY_SEPARATION: {
                "urgent_messages": [
                    "Family Separation Crisis Response",
                    "Reunite Your Family - Legal Help Available",
                    "Emergency Family Immigration Services",
                    "Protect Family Unity - Act Now",
                ],
                "action_items": [
                    "Establish family tracing system",
                    "Coordinate with detention centers",
                    "Prepare family reunification petitions",
                    "Connect with social services",
                    "Document separation circumstances",
                ],
                "legal_priorities": [
                    "Family reunification proceedings",
                    "Child welfare coordination",
                    "Emergency custody arrangements",
                    "Trauma-informed legal services",
                    "Cross-border family coordination",
                ],
                "community_messaging": {
                    "hope": "Families belong together, we will fight for reunification",
                    "support": "Comprehensive family services, child-friendly legal support",
                    "action": "Document everything, maintain family contact, seek immediate help",
                },
            },
            ImmigrationCrisisType.DACA_EMERGENCY: {
                "urgent_messages": [
                    "DACA Renewal Deadline Approaching",
                    "Protect Your DACA Status - Act Now",
                    "DACA Legal Services Available",
                    "Don't Lose Your Protection",
                ],
                "action_items": [
                    "Process DACA renewal applications",
                    "Prepare alternative protection strategies",
                    "Document DACA recipient contributions",
                    "Coordinate with advocacy organizations",
                    "Plan for policy changes",
                ],
                "legal_priorities": [
                    "Timely DACA renewals",
                    "Alternative immigration pathways",
                    "Employment authorization continuity",
                    "Educational support services",
                    "Community impact documentation",
                ],
                "community_messaging": {
                    "urgency": "Deadlines are critical, don't wait until last minute",
                    "empowerment": "Your contributions matter, your future is important",
                    "support": "Experienced DACA attorneys, affordable services, community backing",
                },
            },
            ImmigrationCrisisType.DEPORTATION_ORDER: {
                "urgent_messages": [
                    "STOP Deportation - Emergency Legal Help",
                    "Final Removal Order - Act Immediately",
                    "Deportation Defense Available Now",
                    "Emergency Stay of Removal Services",
                ],
                "action_items": [
                    "File emergency stays of removal",
                    "Prepare reopening motions",
                    "Coordinate with consulates",
                    "Arrange family affairs",
                    "Document compelling circumstances",
                ],
                "legal_priorities": [
                    "Emergency judicial stays",
                    "Administrative appeals",
                    "Prosecutorial discretion requests",
                    "Family unity considerations",
                    "Due process violations review",
                ],
                "community_messaging": {
                    "hope": "Even with a removal order, options may still exist",
                    "urgency": "Time is critical, every hour counts",
                    "expertise": "Experienced deportation defense, proven track record",
                },
            },
        }

        self.crisis_communication_templates = {
            CrisisResponseChannel.SMS: {
                "character_limit": 160,
                "urgency_prefixes": ["URGENT:", "EMERGENCY:", "ALERT:"],
                "call_to_action": ["Call now", "Text HELP", "Visit website"],
            },
            CrisisResponseChannel.EMAIL: {
                "subject_templates": [
                    "EMERGENCY: Immigration Legal Help Available",
                    "URGENT: Know Your Rights - Free Consultation",
                    "CRISIS RESPONSE: Immigration Attorney Ready to Help",
                ],
                "content_structure": [
                    "crisis_overview",
                    "rights_information",
                    "action_steps",
                    "contact_info",
                ],
            },
            CrisisResponseChannel.SOCIAL_MEDIA: {
                "hashtags": [
                    "#ImmigrationRights",
                    "#KnowYourRights",
                    "#EmergencyHelp",
                    "#ImmigrationCrisis",
                ],
                "platforms": [
                    "Facebook",
                    "Twitter",
                    "Instagram",
                    "WhatsApp",
                    "Telegram",
                ],
                "content_types": ["text", "infographic", "video", "live_stream"],
            },
        }

    async def activate_crisis_response(
        self, crisis_data: ImmigrationCrisisData, client_context: dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Activate comprehensive immigration crisis response campaign.

        Args:
            crisis_data: Details of the immigration crisis
            client_context: Law firm and regional context

        Returns:
            Dict containing activated response campaigns and metrics

        """
        try:
            logger.info(
                f"Activating crisis response for: {crisis_data.crisis_type.value}",
            )

            # Get crisis-specific templates
            crisis_template = self.crisis_response_templates.get(
                crisis_data.crisis_type,
                {},
            )

            # Generate crisis response campaigns
            response_campaigns = {}

            # Create multi-channel crisis communications
            for channel in crisis_data.response_channels:
                channel_campaign = await self._create_crisis_channel_campaign(
                    crisis_data,
                    channel,
                    crisis_template,
                    client_context,
                )
                response_campaigns[channel.value] = channel_campaign

            # Set up emergency response infrastructure
            emergency_infrastructure = await self._setup_emergency_infrastructure(
                crisis_data,
                client_context,
            )

            # Create community outreach strategy
            community_strategy = await self._create_crisis_community_strategy(
                crisis_data,
                crisis_template,
            )

            # Generate legal response checklist
            legal_checklist = await self._create_legal_response_checklist(
                crisis_data,
                crisis_template,
            )

            return {
                "status": "activated",
                "crisis_type": crisis_data.crisis_type.value,
                "urgency_level": crisis_data.urgency_level.value,
                "response_campaigns": response_campaigns,
                "emergency_infrastructure": emergency_infrastructure,
                "community_strategy": community_strategy,
                "legal_checklist": legal_checklist,
                "activation_time": datetime.now(UTC).isoformat(),
                "estimated_reach": self._calculate_estimated_reach(crisis_data),
            }

        except Exception as e:
            logger.error(f"Error activating crisis response: {e!s}")
            return {"status": "error", "error": str(e)}

    async def _create_crisis_channel_campaign(
        self,
        crisis_data: ImmigrationCrisisData,
        channel: CrisisResponseChannel,
        crisis_template: dict[str, Any],
        client_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Create crisis communication campaign for specific channel."""
        channel_template = self.crisis_communication_templates.get(channel, {})

        if channel == CrisisResponseChannel.SMS:
            return await self._create_sms_crisis_campaign(
                crisis_data,
                crisis_template,
                channel_template,
                client_context,
            )
        elif channel == CrisisResponseChannel.EMAIL:
            return await self._create_email_crisis_campaign(
                crisis_data,
                crisis_template,
                channel_template,
                client_context,
            )
        elif channel == CrisisResponseChannel.SOCIAL_MEDIA:
            return await self._create_social_crisis_campaign(
                crisis_data,
                crisis_template,
                channel_template,
                client_context,
            )
        else:
            return {"channel": channel.value, "status": "not_implemented"}

    async def _create_sms_crisis_campaign(
        self,
        crisis_data: ImmigrationCrisisData,
        crisis_template: dict[str, Any],
        channel_template: Dict[str, Any],
        client_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Create SMS-based crisis response campaign."""
        urgent_messages = crisis_template.get("urgent_messages", [])
        char_limit = channel_template.get("character_limit", 160)

        # Create concise, urgent SMS messages
        sms_messages = []
        for message in urgent_messages[:3]:  # Limit to top 3 most urgent
            # Ensure message fits SMS character limit
            if len(message) > char_limit - 50:  # Leave room for contact info
                message = message[: char_limit - 53] + "..."

            # Add firm contact info
            firm_name = client_context.get("firm_name", "Immigration Law Firm")
            phone = client_context.get("emergency_phone", "Call 911")

            full_message = f"{message} - {firm_name} {phone}"
            sms_messages.append(full_message[:char_limit])

        return {
            "channel": "SMS",
            "messages": sms_messages,
            "character_limits_met": True,
            "urgency_indicators": channel_template.get("urgency_prefixes", []),
            "call_to_actions": channel_template.get("call_to_action", []),
            "estimated_delivery_time": "immediate",
        }

    async def _create_email_crisis_campaign(
        self,
        crisis_data: ImmigrationCrisisData,
        crisis_template: dict[str, Any],
        channel_template: Dict[str, Any],
        client_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Create email-based crisis response campaign."""
        subject_templates = channel_template.get("subject_templates", [])
        urgent_messages = crisis_template.get("urgent_messages", [])
        community_messaging = crisis_template.get("community_messaging", {})

        # Generate crisis email content
        email_content = await self._generate_crisis_email_content(
            crisis_data,
            urgent_messages,
            community_messaging,
            client_context,
        )

        return {
            "channel": "Email",
            "subject_lines": subject_templates,
            "content": email_content,
            "urgency_level": crisis_data.urgency_level.value,
            "languages": crisis_data.languages_needed,
            "estimated_send_time": "5-10 minutes",
        }

    async def _create_social_crisis_campaign(
        self,
        crisis_data: ImmigrationCrisisData,
        crisis_template: dict[str, Any],
        channel_template: Dict[str, Any],
        client_context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Create social media crisis response campaign."""
        hashtags = channel_template.get("hashtags", [])
        platforms = channel_template.get("platforms", [])
        urgent_messages = crisis_template.get("urgent_messages", [])

        social_content = {}

        # Create platform-specific content
        for platform in platforms:
            if platform == "Facebook":
                content = await self._create_facebook_crisis_content(
                    crisis_data,
                    urgent_messages,
                    hashtags,
                )
            elif platform == "Twitter":
                content = await self._create_twitter_crisis_content(
                    crisis_data,
                    urgent_messages,
                    hashtags,
                )
            elif platform == "Instagram":
                content = await self._create_instagram_crisis_content(
                    crisis_data,
                    urgent_messages,
                    hashtags,
                )
            else:
                content = {"platform": platform, "status": "basic_content_ready"}

            social_content[platform.lower()] = content

        return {
            "channel": "Social Media",
            "platform_content": social_content,
            "hashtags": hashtags,
            "crisis_type": crisis_data.crisis_type.value,
            "estimated_reach": crisis_data.estimated_affected_count
            * 3,  # Multiplier for social sharing
        }

    async def _setup_emergency_infrastructure(
        self, crisis_data: ImmigrationCrisisData, client_context: dict[str, Any]
    ) -> Dict[str, Any]:
        """Set up emergency response infrastructure."""
        return {
            "emergency_hotline": {
                "phone_numbers": client_context.get("emergency_phones", []),
                "languages_supported": crisis_data.languages_needed,
                "hours": "24/7 during crisis",
                "backup_systems": ["voicemail", "text_response", "callback_queue"],
            },
            "consultation_scheduling": {
                "emergency_slots": "every 30 minutes",
                "consultation_types": [
                    "phone",
                    "video",
                    "in_person",
                    "detention_center",
                ],
                "intake_forms": "multilingual",
                "priority_triage": crisis_data.urgency_level.value,
            },
            "legal_team_activation": {
                "attorneys_on_call": client_context.get("attorney_count", 5),
                "specializations_covered": crisis_data.legal_services_required,
                "response_time_commitment": "within 2 hours",
                "backup_attorney_network": "regional partners activated",
            },
            "documentation_systems": {
                "crisis_case_tracking": "activated",
                "emergency_contact_database": "ready",
                "family_notification_system": "operational",
                "media_communication_protocol": "prepared",
            },
        }

    async def _create_crisis_community_strategy(
        self, crisis_data: ImmigrationCrisisData, crisis_template: dict[str, Any]
    ) -> Dict[str, Any]:
        """Create community outreach strategy for crisis response."""
        return {
            "community_partnerships": {
                "religious_organizations": "activated for outreach",
                "ethnic_community_centers": "emergency communication channels opened",
                "advocacy_groups": "coordinated response activated",
                "social_service_agencies": "referral networks established",
            },
            "community_education": {
                "know_your_rights_sessions": "emergency workshops scheduled",
                "multilingual_materials": "distributed through community networks",
                "social_media_education": "crisis-specific content released",
                "community_leaders": "briefed and equipped with information",
            },
            "trust_building_initiatives": {
                "transparency": "regular community updates provided",
                "accessibility": "multiple communication channels maintained",
                "cultural_sensitivity": "community-specific messaging deployed",
                "success_stories": "hope-building narratives shared appropriately",
            },
            "ongoing_support": {
                "follow_up_services": "post-crisis support planned",
                "community_healing": "trauma-informed services prepared",
                "policy_advocacy": "community impact documentation initiated",
                "prevention_education": "future crisis preparedness training",
            },
        }

    async def _create_legal_response_checklist(
        self, crisis_data: ImmigrationCrisisData, crisis_template: dict[str, Any]
    ) -> Dict[str, Any]:
        """Create legal response checklist for crisis management."""
        legal_priorities = crisis_template.get("legal_priorities", [])
        action_items = crisis_template.get("action_items", [])

        return {
            "immediate_actions": {
                "first_24_hours": action_items[:3],
                "legal_filings": legal_priorities[:3],
                "client_communications": [
                    "emergency consultations",
                    "rights advisement",
                    "action planning",
                ],
                "documentation": [
                    "crisis circumstances",
                    "client impact",
                    "legal options assessment",
                ],
            },
            "ongoing_legal_work": {
                "case_preparation": legal_priorities,
                "court_appearances": "emergency scheduling activated",
                "agency_coordination": "USCIS/ICE communication protocols",
                "inter_agency_advocacy": "policy impact documentation",
            },
            "quality_assurance": {
                "legal_review": "senior attorney oversight for all emergency cases",
                "ethics_compliance": "crisis response within ethical bounds",
                "client_protection": "confidentiality and safety protocols activated",
                "outcome_tracking": "success metrics and lessons learned documentation",
            },
            "resource_management": {
                "attorney_allocation": "crisis specialization assignments",
                "support_staff": "emergency response team activation",
                "financial_planning": "pro bono and reduced fee crisis work",
                "community_resources": "referral networks and support services",
            },
        }

    def _calculate_estimated_reach(
        self,
        crisis_data: ImmigrationCrisisData,
    ) -> Dict[str, int]:
        """Calculate estimated reach of crisis response campaign."""
        base_reach = crisis_data.estimated_affected_count

        # Channel multipliers based on typical reach
        channel_multipliers = {
            CrisisResponseChannel.SMS: 0.9,  # High open rate but limited to contact list
            CrisisResponseChannel.EMAIL: 0.6,  # Moderate open rate
            CrisisResponseChannel.SOCIAL_MEDIA: 3.0,  # High sharing potential
            CrisisResponseChannel.COMMUNITY_ALERT: 2.0,  # Community network effect
            CrisisResponseChannel.PHONE_TREE: 1.5,  # Personal connection effect
            CrisisResponseChannel.LOCAL_NEWS: 5.0,  # High reach but selective uptake
        }

        total_estimated_reach = 0
        channel_reach = {}

        for channel in crisis_data.response_channels:
            multiplier = channel_multipliers.get(channel, 1.0)
            reach = int(base_reach * multiplier)
            channel_reach[channel.value] = reach
            total_estimated_reach += reach

        return {
            "total_estimated_reach": total_estimated_reach,
            "channel_breakdown": channel_reach,
            "geographic_areas": len(crisis_data.geographic_areas),
            "languages_served": len(crisis_data.languages_needed),
        }

    async def monitor_crisis_response(
        self,
        crisis_id: str,
        response_metrics: CrisisResponseMetrics,
    ) -> Dict[str, Any]:
        """Monitor and analyze crisis response effectiveness."""
        try:
            # Calculate response effectiveness
            effectiveness_score = await self._calculate_response_effectiveness(
                response_metrics,
            )

            # Identify areas for improvement
            improvement_areas = await self._identify_improvement_areas(response_metrics)

            # Generate real-time recommendations
            recommendations = await self._generate_crisis_recommendations(
                response_metrics,
                effectiveness_score,
            )

            return {
                "crisis_id": crisis_id,
                "effectiveness_score": effectiveness_score,
                "current_metrics": {
                    "response_time": response_metrics.response_time_minutes,
                    "calls_answered": response_metrics.calls_answered,
                    "consultations_scheduled": response_metrics.consultations_scheduled,
                    "community_reach": response_metrics.community_reach,
                },
                "improvement_areas": improvement_areas,
                "recommendations": recommendations,
                "monitoring_status": "active",
            }

        except Exception as e:
            logger.error(f"Error monitoring crisis response: {e!s}")
            return {"status": "monitoring_error", "error": str(e)}

    async def _calculate_response_effectiveness(
        self,
        metrics: CrisisResponseMetrics,
    ) -> float:
        """Calculate overall crisis response effectiveness score."""
        # Weighted scoring system
        weights = {
            "response_time": 0.25,  # Speed of initial response
            "consultation_conversion": 0.30,  # Calls to consultations
            "successful_outcomes": 0.25,  # Positive case outcomes
            "community_reach": 0.20,  # Breadth of community impact
        }

        # Normalize metrics to 0-100 scale
        response_time_score = max(
            0,
            100 - (metrics.response_time_minutes / 60 * 100),
        )  # Lower is better
        consultation_rate = (
            (metrics.consultations_scheduled / max(metrics.calls_answered, 1)) * 100
            if metrics.calls_answered > 0
            else 0
        )
        success_rate = (
            (metrics.successful_outcomes / max(metrics.emergency_interventions, 1))
            * 100
            if metrics.emergency_interventions > 0
            else 0
        )
        reach_score = min(
            100,
            (metrics.community_reach / 1000) * 100,
        )  # Scale based on community size

        # Calculate weighted effectiveness score
        effectiveness = (
            response_time_score * weights["response_time"]
            + consultation_rate * weights["consultation_conversion"]
            + success_rate * weights["successful_outcomes"]
            + reach_score * weights["community_reach"]
        )

        return round(effectiveness, 2)

    # Tool methods for external integration
    @tool
    async def activate_ice_raid_response(
        self,
        affected_areas: list[str],
        estimated_count: int = 50,
        languages_needed: List[str] = None,
    ) -> str:
        """Activate emergency response for ICE raid crisis.

        Args:
            affected_areas: Geographic areas affected by ICE activity
            estimated_count: Estimated number of people affected
            languages_needed: Languages needed for crisis response

        """
        try:
            crisis_data = ImmigrationCrisisData(
                crisis_type=ImmigrationCrisisType.ICE_RAID,
                urgency_level=CrisisUrgencyLevel.CRITICAL,
                geographic_areas=affected_areas,
                estimated_affected_count=estimated_count,
                languages_needed=languages_needed or ["en", "es"],
                response_channels=[
                    CrisisResponseChannel.SMS,
                    CrisisResponseChannel.COMMUNITY_ALERT,
                    CrisisResponseChannel.SOCIAL_MEDIA,
                ],
                legal_services_required=[
                    "deportation_defense",
                    "bond_hearings",
                    "family_notification",
                ],
            )

            result = await self.activate_crisis_response(
                crisis_data=crisis_data,
                client_context={"firm_name": "Immigration Defense Law Firm"},
            )

            return json.dumps(result, indent=2)

        except Exception as e:
            return f"Error activating ICE raid response: {e!s}"

    @tool
    async def activate_daca_emergency_response(
        self,
        renewal_deadline: str,
        affected_count: int = 100,
        geographic_focus: list[str] = None,
    ) -> str:
        """
        Activate emergency DACA renewal campaign.

        Args:
            renewal_deadline: DACA renewal deadline date
            affected_count: Estimated DACA recipients needing help
            geographic_focus: Geographic areas to focus outreach

        """
        try:
            crisis_data = ImmigrationCrisisData(
                crisis_type=ImmigrationCrisisType.DACA_EMERGENCY,
                urgency_level=CrisisUrgencyLevel.HIGH,
                geographic_areas=geographic_focus or ["nationwide"],
                estimated_affected_count=affected_count,
                languages_needed=["en", "es"],
                response_channels=[
                    CrisisResponseChannel.EMAIL,
                    CrisisResponseChannel.SOCIAL_MEDIA,
                    CrisisResponseChannel.COMMUNITY_ALERT,
                ],
                legal_services_required=[
                    "daca_renewal",
                    "alternative_pathways",
                    "employment_authorization",
                ],
            )

            result = await self.activate_crisis_response(
                crisis_data=crisis_data,
                client_context={"firm_name": "DACA Legal Services"},
            )

            return json.dumps(result, indent=2)

        except Exception as e:
            return f"Error activating DACA emergency response: {e!s}"

    @tool
    async def create_family_separation_response(
        self,
        separation_locations: list[str],
        children_count: int = 20,
        languages_needed: List[str] = None,
    ) -> str:
        """Create family separation crisis response campaign.

        Args:
            separation_locations: Locations where family separations occurred
            children_count: Number of children affected
            languages_needed: Languages needed for family communication

        """
        try:
            crisis_data = ImmigrationCrisisData(
                crisis_type=ImmigrationCrisisType.FAMILY_SEPARATION,
                urgency_level=CrisisUrgencyLevel.CRITICAL,
                geographic_areas=separation_locations,
                estimated_affected_count=children_count * 2,  # Estimate family members
                languages_needed=languages_needed or ["en", "es"],
                response_channels=[
                    CrisisResponseChannel.PHONE_TREE,
                    CrisisResponseChannel.COMMUNITY_ALERT,
                    CrisisResponseChannel.EMAIL,
                ],
                legal_services_required=[
                    "family_reunification",
                    "child_welfare_coordination",
                    "emergency_custody",
                    "trauma_services",
                ],
            )

            result = await self.activate_crisis_response(
                crisis_data=crisis_data,
                client_context={"firm_name": "Family Immigration Law Center"},
            )

            return json.dumps(result, indent=2)

        except Exception as e:
            return f"Error creating family separation response: {e!s}"

    async def get_agent_tools(self) -> list[Any]:
        """Return available tools for the agent."""
        return [
            self.activate_ice_raid_response,
            self.activate_daca_emergency_response,
            self.create_family_separation_response,
        ]

    def get_agent_config(self) -> dict[str, Any]:
        """Return agent configuration."""
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "capabilities": [
                "ICE raid emergency response",
                "Family separation crisis management",
                "DACA emergency campaigns",
                "24/7 crisis hotline integration",
                "Multi-channel crisis communication",
                "Community emergency partnerships",
                "Emergency legal triage",
                "Crisis response monitoring",
            ],
            "supported_crisis_types": [
                crisis.value for crisis in ImmigrationCrisisType
            ],
            "urgency_levels": [level.value for level in CrisisUrgencyLevel],
            "response_channels": [channel.value for channel in CrisisResponseChannel],
        }

    # Helper methods that need to be implemented
    async def _generate_crisis_email_content(
        self,
        crisis_data: ImmigrationCrisisData,
        urgent_messages: list[str],
        community_messaging: Dict[str, str],
        client_context: Dict[str, Any],
    ) -> Dict[str, str]:
        """Generate comprehensive crisis email content."""
        return {
            "subject": f"EMERGENCY: {crisis_data.crisis_type.value.replace('_', ' ').title()} - Legal Help Available",
            "preview_text": urgent_messages[0]
            if urgent_messages
            else "Emergency immigration legal assistance available",
            "main_content": f"""
            <h2>Emergency Immigration Legal Services</h2>
            <p><strong>Crisis Type:</strong> {crisis_data.crisis_type.value.replace("_", " ").title()}</p>
            <p><strong>Urgency Level:</strong> {crisis_data.urgency_level.value.title()}</p>

            <h3>Immediate Actions:</h3>
            <ul>
                <li>Know your rights during immigration encounters</li>
                <li>Contact our emergency hotline immediately</li>
                <li>Do not sign any documents without legal representation</li>
                <li>Maintain contact with family members</li>
            </ul>

            <h3>Legal Services Available:</h3>
            <ul>
                {"".join(f"<li>{service.replace('_', ' ').title()}</li>" for service in crisis_data.legal_services_required)}
            </ul>

            <h3>Contact Information:</h3>
            <p><strong>Emergency Hotline:</strong> {client_context.get("emergency_phone", "Available 24/7")}</p>
            <p><strong>Languages:</strong> {", ".join(crisis_data.languages_needed)}</p>
            """,
            "call_to_action": "Call our emergency hotline now for immediate legal assistance",
        }

    async def _create_facebook_crisis_content(
        self,
        crisis_data: ImmigrationCrisisData,
        urgent_messages: list[str],
        hashtags: List[str],
    ) -> Dict[str, str]:
        """Create Facebook-specific crisis content."""
        return {
            "post_text": f"""
🚨 EMERGENCY IMMIGRATION LEGAL SERVICES 🚨

{urgent_messages[0] if urgent_messages else "Crisis response activated"}

✅ 24/7 Emergency Hotline
✅ Experienced Immigration Attorneys
✅ Multilingual Support ({", ".join(crisis_data.languages_needed)})
✅ Free Emergency Consultations

Know Your Rights. Get Help Now.

{" ".join(hashtags[:5])}
            """.strip(),
            "link_preview": "Emergency immigration legal services - Free consultation available",
            "call_to_action_button": "Call Now",
        }

    async def _create_twitter_crisis_content(
        self,
        crisis_data: ImmigrationCrisisData,
        urgent_messages: list[str],
        hashtags: List[str],
    ) -> Dict[str, str]:
        """Create Twitter-specific crisis content."""
        tweet_text = f"""
🚨 {urgent_messages[0][:100] if urgent_messages else "EMERGENCY"}...

24/7 Legal Help Available
• Free Emergency Consultations  
• {len(crisis_data.languages_needed)} Languages Supported
• Experienced Immigration Attorneys

Call Now: [EMERGENCY_NUMBER]

{" ".join(hashtags[:3])}
        """.strip()

        return {
            "tweet_text": tweet_text[:280],
            "thread_continuation": "Additional resources and rights information available",
        }

    async def _create_instagram_crisis_content(
        self,
        crisis_data: ImmigrationCrisisData,
        urgent_messages: list[str],
        hashtags: List[str],
    ) -> Dict[str, str]:
        """Create Instagram-specific crisis content."""
        return {
            "caption": f"""
🚨 EMERGENCY IMMIGRATION LEGAL SERVICES

{urgent_messages[0] if urgent_messages else "Crisis response activated"}

💙 We're here to help during this difficult time
⚖️ Experienced immigration attorneys standing by
🗣️ Multilingual support available
📞 24/7 emergency hotline active

Know your rights. You are not alone.

{" ".join(hashtags)}
            """.strip(),
            "story_content": "Emergency legal services - swipe up to get help",
            "highlight_category": "Emergency Resources",
        }

    async def _identify_improvement_areas(
        self,
        metrics: CrisisResponseMetrics,
    ) -> List[str]:
        """Identify areas for improving crisis response."""
        improvements = []

        if metrics.response_time_minutes > 30:
            improvements.append(
                "Reduce initial response time - target under 30 minutes",
            )

        if (
            metrics.calls_answered > 0
            and (metrics.consultations_scheduled / metrics.calls_answered) < 0.5
        ):
            improvements.append("Improve call-to-consultation conversion rate")

        if metrics.languages_served < 3:
            improvements.append("Expand multilingual support capabilities")

        if metrics.community_reach < metrics.calls_answered * 2:
            improvements.append("Increase community outreach and awareness")

        return improvements

    async def _generate_crisis_recommendations(
        self,
        metrics: CrisisResponseMetrics,
        effectiveness_score: float,
    ) -> List[str]:
        """Generate real-time crisis response recommendations."""
        recommendations = []

        if effectiveness_score < 70:
            recommendations.append(
                "Activate additional response channels to improve reach",
            )

        if metrics.emergency_interventions > metrics.successful_outcomes * 2:
            recommendations.append(
                "Review case triage process to improve success rates",
            )

        if metrics.follow_up_needed > 10:
            recommendations.append(
                "Allocate additional resources for follow-up services",
            )

        recommendations.extend(
            [
                "Continue monitoring community feedback for response adjustments",
                "Document lessons learned for future crisis preparedness",
                "Maintain regular communication with community partners",
            ],
        )

        return recommendations
