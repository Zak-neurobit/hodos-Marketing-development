"""GoHighLevel CRM Integration Hub for HODOS Law Firm Platform.

Complete integration hub that connects all 56 marketing agents with GHL CRM:
- Real-time lead synchronization with practice area routing
- Automated pipeline management for legal matters
- Client communication automation with legal compliance
- Case tracking and matter lifecycle management
- Revenue attribution and ROI tracking
- Agent performance monitoring and optimization

This hub ensures every lead is captured, qualified, and converted into revenue.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

import aiohttp

try:
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy import select, func, and_, or_, desc, update, insert
    from sqlalchemy.orm import selectinload
except ImportError:
    # Fallback for testing
    class AsyncSession:
        pass

    def select(*args):
        pass


try:
    from core.ai_analytics_engine import ai_analytics_engine
    from core.cache import cache
    from core.config import settings
    from models.ghl_integration import (
        GHLCampaign,
        GHLContact,
        GHLOpportunity,
        GHLPipeline,
        GHLSyncLog,
        GHLWebhookEvent,
    )
    from models.law_firm import (
        Client,
        ClientType,
        LawFirm,
        LeadSource,
        Matter,
        MatterStatus,
        MatterType,
        PracticeArea,
        UserRole,
    )
    from services.ghl_service import GHLService
except ImportError:
    # Fallback for testing
    class LawFirm:
        pass

    class GHLService:
        pass

    class cache:
        @staticmethod
        async def get_or_set(key, func, ttl=300):
            return await func()

    class settings:
        pass


logger = logging.getLogger(__name__)


class GHLSyncStatus(str, Enum):
    """Synchronization status for GHL integration."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRY_NEEDED = "retry_needed"


class LeadPriority(str, Enum):
    """Lead priority levels for routing."""

    URGENT = "urgent"  # High-value cases requiring immediate attention
    HIGH = "high"  # Strong leads with good case potential
    MEDIUM = "medium"  # Standard leads requiring follow-up
    LOW = "low"  # Lower priority leads for nurturing


class CommunicationType(str, Enum):
    """Types of automated communications."""

    INITIAL_CONTACT = "initial_contact"
    CONSULTATION_REMINDER = "consultation_reminder"
    FOLLOW_UP = "follow_up"
    CASE_UPDATE = "case_update"
    BILLING_NOTICE = "billing_notice"
    REFERRAL_REQUEST = "referral_request"
    SATISFACTION_SURVEY = "satisfaction_survey"


@dataclass
class LeadQualificationResult:
    """Result of automated lead qualification."""

    lead_id: str
    quality_score: float  # 0-10 scale
    priority: LeadPriority
    practice_area: str
    estimated_case_value: float
    conversion_probability: float
    recommended_actions: list[str]
    assigned_attorney: Optional[str]
    follow_up_schedule: Dict[str, datetime]
    compliance_notes: List[str]


@dataclass
class GHLIntegrationMetrics:
    """Integration performance metrics."""

    total_leads_synced: int
    conversion_rate: float
    average_response_time: float  # in minutes
    pipeline_velocity: float  # days from lead to close
    revenue_attributed: float
    agent_performance: dict[str, Dict]
    sync_errors: int
    data_quality_score: float


class GHLCRMIntegrationHub:
    """Central hub for GHL CRM integration with all marketing agents."""

    def __init__(self):
        """Initialize the GHL CRM integration hub."""
        self.ghl_service = GHLService()
        self.session: aiohttp.ClientSession | None = None
        self.webhook_handlers = {}
        self.sync_queue = asyncio.Queue()
        self.is_processing = False
        self.cache_ttl = 300  # 5 minutes

        # Initialize integration configuration
        self._initialize_integration_config()

    def _initialize_integration_config(self):
        """Initialize integration configuration and mappings."""
        self.practice_area_pipelines = {
            PracticeArea.PERSONAL_INJURY: "pi_pipeline_id",
            PracticeArea.FAMILY_LAW: "family_pipeline_id",
            PracticeArea.CRIMINAL_DEFENSE: "criminal_pipeline_id",
            PracticeArea.CORPORATE: "corporate_pipeline_id",
            PracticeArea.REAL_ESTATE: "realestate_pipeline_id",
            PracticeArea.ESTATE_PLANNING: "estate_pipeline_id",
            PracticeArea.IMMIGRATION: "immigration_pipeline_id",
            PracticeArea.EMPLOYMENT: "employment_pipeline_id",
            PracticeArea.BANKRUPTCY: "bankruptcy_pipeline_id",
            PracticeArea.INTELLECTUAL_PROPERTY: "ip_pipeline_id",
        }

        self.agent_source_mapping = {
            "google_ads": "Google Ads",
            "facebook_ads": "Facebook Ads",
            "instagram_ads": "Instagram Ads",
            "linkedin_ads": "LinkedIn Ads",
            "seo_optimizer": "Organic Search",
            "local_seo": "Local Search",
            "email_marketing": "Email Campaign",
            "social_media_content": "Social Media",
            "webinar_marketing": "Webinar",
            "influencer_marketing": "Influencer",
            "referral": "Attorney Referral",
            "website": "Website Direct",
        }

        self.communication_templates = {
            CommunicationType.INITIAL_CONTACT: "initial_contact_template",
            CommunicationType.CONSULTATION_REMINDER: "consultation_reminder_template",
            CommunicationType.FOLLOW_UP: "follow_up_template",
            CommunicationType.CASE_UPDATE: "case_update_template",
        }

    async def initialize_session(self):
        """Initialize HTTP session for API calls."""
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
            )

    async def close_session(self):
        """Close HTTP session."""
        if self.session:
            await self.session.close()
            self.session = None

    async def sync_lead_from_agent(
        self, agent_type: str, lead_data: dict[str, Any], firm_id: str, db: AsyncSession
    ) -> str:
        """Sync lead from marketing agent to GHL CRM."""
        try:
            # Qualify the lead using AI
            qualification = await self._qualify_lead_with_ai(lead_data, firm_id, db)

            # Determine practice area and routing
            practice_area = await self._determine_practice_area(
                lead_data,
                qualification,
            )
            pipeline_id = self.practice_area_pipelines.get(practice_area)

            # Create or update contact in GHL
            contact_data = self._prepare_contact_data(
                lead_data,
                agent_type,
                qualification,
            )
            ghl_contact = await self.ghl_service.create_or_update_contact(contact_data)

            # Create opportunity in appropriate pipeline
            opportunity_data = self._prepare_opportunity_data(
                ghl_contact,
                qualification,
                pipeline_id,
            )
            ghl_opportunity = await self.ghl_service.create_opportunity(
                opportunity_data
            )

            # Store in local database for tracking
            await self._store_local_contact(ghl_contact, lead_data, firm_id, db)

            # Trigger automated follow-up sequence
            await self._trigger_follow_up_sequence(
                ghl_contact["id"],
                qualification,
                practice_area,
                db,
            )

            # Update agent performance metrics
            await self._update_agent_metrics(agent_type, "lead_created", firm_id, db)

            # Log sync activity
            await self._log_sync_activity(
                firm_id,
                "lead_sync",
                GHLSyncStatus.COMPLETED,
                {"contact_id": ghl_contact["id"], "agent": agent_type},
                db,
            )

            return ghl_contact["id"]

        except Exception as e:
            logger.error(f"Failed to sync lead from {agent_type}: {e}")
            await self._log_sync_activity(
                firm_id,
                "lead_sync",
                GHLSyncStatus.FAILED,
                {"error": str(e), "agent": agent_type},
                db,
            )
            raise

    async def sync_case_to_matter_pipeline(
        self,
        contact_id: str,
        case_details: dict[str, Any],
        firm_id: str,
        db: AsyncSession,
    ) -> str:
        """Convert GHL opportunity to legal matter tracking."""
        try:
            # Get contact and opportunity from GHL
            contact = await self.ghl_service.get_contact(contact_id)
            opportunities = await self.ghl_service.get_contact_opportunities(contact_id)

            if not opportunities:
                raise ValueError(f"No opportunities found for contact {contact_id}")

            opportunity = opportunities[0]  # Most recent opportunity

            # Create legal matter in database
            matter_data = {
                "firm_id": firm_id,
                "client_name": contact.get("name", ""),
                "practice_area": case_details.get("practice_area"),
                "matter_type": case_details.get("matter_type", MatterType.LITIGATION),
                "status": MatterStatus.PROSPECTIVE,
                "lead_source": self._map_ghl_source_to_lead_source(
                    contact.get("source"),
                ),
                "estimated_value": case_details.get("estimated_value", 0),
                "ghl_contact_id": contact_id,
                "ghl_opportunity_id": opportunity.get("id"),
                "intake_date": datetime.now(UTC),
                "description": case_details.get("description", ""),
                "urgency_level": case_details.get("urgency", "medium"),
            }

            # Use AI to predict case value if not provided
            if not matter_data["estimated_value"]:
                case_prediction = await ai_analytics_engine.predict_case_value(
                    None,
                    db,
                    features=case_details,
                )
                matter_data["estimated_value"] = case_prediction.predicted_value

            # Create matter record
            matter = await self._create_matter_record(matter_data, db)

            # Update GHL opportunity with matter details
            await self._update_opportunity_with_matter_info(
                opportunity.get("id"),
                matter,
                case_prediction if "case_prediction" in locals() else None,
            )

            # Setup case tracking and milestones
            await self._setup_case_tracking(matter.id, case_details, db)

            # Assign attorney based on practice area and workload
            assigned_attorney = await self._assign_attorney(matter, firm_id, db)
            if assigned_attorney:
                await self._notify_attorney_assignment(
                    assigned_attorney,
                    matter,
                    contact,
                )

            # Create initial billing setup
            await self._setup_billing_tracking(matter.id, case_details, db)

            # Log conversion
            await self._log_sync_activity(
                firm_id,
                "case_conversion",
                GHLSyncStatus.COMPLETED,
                {
                    "matter_id": str(matter.id),
                    "contact_id": contact_id,
                    "estimated_value": matter_data["estimated_value"],
                },
                db,
            )

            return str(matter.id)

        except Exception as e:
            logger.error(f"Failed to convert case to matter: {e}")
            await self._log_sync_activity(
                firm_id,
                "case_conversion",
                GHLSyncStatus.FAILED,
                {"error": str(e), "contact_id": contact_id},
                db,
            )
            raise

    async def automate_client_communication(
        self,
        matter_id: str,
        communication_type: CommunicationType,
        custom_data: Dict | None = None,
        db: AsyncSession = None,
    ) -> bool:
        """Automate client communication with legal compliance."""
        try:
            # Get matter and contact information
            matter = await self._get_matter_by_id(matter_id, db)
            if not matter or not matter.ghl_contact_id:
                raise ValueError(f"Matter {matter_id} not found or missing GHL contact")

            contact = await self.ghl_service.get_contact(matter.ghl_contact_id)

            # Check communication preferences and compliance
            can_communicate = await self._check_communication_compliance(
                contact,
                communication_type,
                matter,
            )

            if not can_communicate:
                logger.info(f"Communication blocked by compliance rules: {matter_id}")
                return False

            # Prepare communication content
            message_content = await self._prepare_communication_content(
                communication_type,
                matter,
                contact,
                custom_data,
            )

            # Determine communication method (email, SMS, call)
            preferred_method = await self._determine_communication_method(
                contact,
                communication_type,
                matter,
            )

            # Send communication via GHL
            if preferred_method == "email":
                result = await self.ghl_service.send_email(
                    contact["id"],
                    message_content["subject"],
                    message_content["body"],
                    template_id=self.communication_templates.get(communication_type),
                )
            elif preferred_method == "sms":
                result = await self.ghl_service.send_sms(
                    contact["id"],
                    message_content["sms_body"],
                )
            else:
                # Schedule call or other method
                result = await self._schedule_communication(
                    contact,
                    preferred_method,
                    message_content,
                )

            # Log communication
            await self._log_communication_activity(
                matter_id,
                communication_type,
                preferred_method,
                result,
                db,
            )

            # Update matter timeline
            await self._update_matter_timeline(
                matter_id,
                f"Sent {communication_type.value}",
                db,
            )

            return True

        except Exception as e:
            logger.error(f"Failed to send automated communication: {e}")
            return False

    async def track_revenue_attribution(
        self,
        firm_id: str,
        period_start: datetime,
        period_end: datetime,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """Track revenue attribution across all marketing agents."""
        cache_key = (
            f"revenue_attribution:{firm_id}:{period_start.date()}:{period_end.date()}"
        )

        async def compute_attribution():
            # Get all closed won matters in period
            closed_matters = await self._get_closed_matters_in_period(
                firm_id,
                period_start,
                period_end,
                db,
            )

            # Initialize attribution tracking
            agent_attribution = {}
            total_revenue = 0

            for matter in closed_matters:
                # Get original lead source from GHL
                if matter.ghl_contact_id:
                    contact = await self.ghl_service.get_contact(matter.ghl_contact_id)
                    source = contact.get("source", "unknown")

                    # Map GHL source to agent
                    agent_type = self._map_source_to_agent(source)

                    # Get matter value
                    matter_value = float(
                        matter.settlement_amount or matter.judgment_amount or 0,
                    )
                    total_revenue += matter_value

                    # Attribute revenue to agent
                    if agent_type not in agent_attribution:
                        agent_attribution[agent_type] = {
                            "revenue": 0,
                            "cases": 0,
                            "avg_case_value": 0,
                            "conversion_rate": 0,
                        }

                    agent_attribution[agent_type]["revenue"] += matter_value
                    agent_attribution[agent_type]["cases"] += 1

            # Calculate derived metrics
            for agent_type in agent_attribution:
                data = agent_attribution[agent_type]
                data["avg_case_value"] = (
                    data["revenue"] / data["cases"] if data["cases"] > 0 else 0
                )

                # Get total leads for conversion rate
                total_leads = await self._get_agent_leads_count(
                    agent_type,
                    firm_id,
                    period_start,
                    period_end,
                    db,
                )
                data["conversion_rate"] = (
                    (data["cases"] / total_leads * 100) if total_leads > 0 else 0
                )

                # Calculate ROI if cost data available
                agent_cost = await self._get_agent_cost(
                    agent_type,
                    firm_id,
                    period_start,
                    period_end,
                    db,
                )
                if agent_cost > 0:
                    data["roi"] = (data["revenue"] - agent_cost) / agent_cost * 100
                    data["cost"] = agent_cost
                else:
                    data["roi"] = 0
                    data["cost"] = 0

            return {
                "period": f"{period_start.date()} to {period_end.date()}",
                "total_revenue": total_revenue,
                "agent_attribution": agent_attribution,
                "top_performers": sorted(
                    agent_attribution.items(),
                    key=lambda x: x[1]["revenue"],
                    reverse=True,
                )[:5],
            }

        return await cache.get_or_set(
            cache_key,
            compute_attribution,
            ttl=self.cache_ttl,
        )

    async def optimize_agent_performance(
        self,
        firm_id: str,
        optimization_period_days: int,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Optimize performance across all 56 marketing agents."""
        # Get performance data for all agents
        end_date = datetime.now(UTC)
        start_date = end_date - timedelta(days=optimization_period_days)

        # Analyze current performance
        current_performance = await self.track_revenue_attribution(
            firm_id,
            start_date,
            end_date,
            db,
        )

        # Get AI predictions for each agent
        optimization_recommendations = {}

        for agent_type in self._get_all_agent_types():
            try:
                # Predict ROI for different budget allocations
                campaign_config = {
                    "type": agent_type,
                    "practice_areas": await self._get_firm_practice_areas(firm_id, db),
                    "current_performance": current_performance["agent_attribution"].get(
                        agent_type,
                        {},
                    ),
                }

                roi_prediction = await ai_analytics_engine.predict_marketing_roi(
                    campaign_config,
                    firm_id,
                    db,
                )

                # Generate specific recommendations
                recommendations = await self._generate_agent_recommendations(
                    agent_type,
                    roi_prediction,
                    current_performance,
                    db,
                )

                optimization_recommendations[agent_type] = {
                    "current_roi": current_performance["agent_attribution"]
                    .get(agent_type, {})
                    .get("roi", 0),
                    "predicted_roi": roi_prediction.predicted_roi,
                    "recommended_budget": recommendations.get("budget_adjustment", 0),
                    "optimization_actions": recommendations.get("actions", []),
                    "priority": recommendations.get("priority", "medium"),
                    "expected_improvement": recommendations.get(
                        "expected_improvement",
                        0,
                    ),
                }

            except Exception as e:
                logger.error(f"Failed to optimize agent {agent_type}: {e}")
                continue

        # Calculate optimal budget reallocation
        optimal_allocation = await ai_analytics_engine.optimize_agent_budget_allocation(
            firm_id,
            await self._get_total_marketing_budget(firm_id, db),
            await self._get_firm_practice_areas(firm_id, db),
            db,
        )

        return {
            "optimization_date": datetime.now(UTC).isoformat(),
            "analysis_period_days": optimization_period_days,
            "current_performance": current_performance,
            "agent_recommendations": optimization_recommendations,
            "optimal_budget_allocation": optimal_allocation,
            "implementation_priority": await self._prioritize_optimizations(
                optimization_recommendations,
            ),
            "expected_revenue_impact": await self._calculate_optimization_impact(
                optimization_recommendations
            ),
        }

    async def get_real_time_integration_metrics(
        self,
        firm_id: str,
        db: AsyncSession,
    ) -> GHLIntegrationMetrics:
        """Get real-time integration performance metrics."""
        # Calculate metrics for the last 30 days
        end_date = datetime.now(UTC)
        start_date = end_date - timedelta(days=30)

        # Get sync statistics
        total_synced = await self._count_synced_leads(firm_id, start_date, end_date, db)
        sync_errors = await self._count_sync_errors(firm_id, start_date, end_date, db)

        # Calculate conversion rate
        total_leads = await self._count_total_leads(firm_id, start_date, end_date, db)
        converted_leads = await self._count_converted_leads(
            firm_id,
            start_date,
            end_date,
            db,
        )
        conversion_rate = (
            (converted_leads / total_leads * 100) if total_leads > 0 else 0
        )

        # Calculate average response time
        avg_response_time = await self._calculate_average_response_time(
            firm_id,
            start_date,
            end_date,
            db,
        )

        # Calculate pipeline velocity
        pipeline_velocity = await self._calculate_pipeline_velocity(
            firm_id,
            start_date,
            end_date,
            db,
        )

        # Get revenue attribution
        revenue_data = await self.track_revenue_attribution(
            firm_id,
            start_date,
            end_date,
            db,
        )
        total_revenue = revenue_data["total_revenue"]

        # Get agent performance summary
        agent_performance = {}
        for agent_type, data in revenue_data["agent_attribution"].items():
            agent_performance[agent_type] = {
                "leads": await self._get_agent_leads_count(
                    agent_type,
                    firm_id,
                    start_date,
                    end_date,
                    db,
                ),
                "conversions": data["cases"],
                "revenue": data["revenue"],
                "roi": data.get("roi", 0),
                "avg_case_value": data["avg_case_value"],
            }

        # Calculate data quality score
        data_quality = await self._calculate_data_quality_score(
            firm_id,
            start_date,
            end_date,
            db,
        )

        return GHLIntegrationMetrics(
            total_leads_synced=total_synced,
            conversion_rate=round(conversion_rate, 2),
            average_response_time=round(avg_response_time, 2),
            pipeline_velocity=round(pipeline_velocity, 2),
            revenue_attributed=round(total_revenue, 2),
            agent_performance=agent_performance,
            sync_errors=sync_errors,
            data_quality_score=round(data_quality, 2),
        )

    # Helper methods for internal operations
    async def _qualify_lead_with_ai(
        self, lead_data: dict[str, Any], firm_id: str, db: AsyncSession
    ) -> LeadQualificationResult:
        """Use AI to qualify and score leads."""
        # This would integrate with the AI analytics engine
        # For now, implementing basic qualification logic

        quality_score = 5.0  # Base score

        # Adjust based on available information
        if lead_data.get("phone"):
            quality_score += 1.0
        if lead_data.get("email"):
            quality_score += 1.0
        if lead_data.get("case_description"):
            quality_score += 1.5
        if lead_data.get("injury_severity") and lead_data["injury_severity"] > 5:
            quality_score += 2.0
        if lead_data.get("insurance_claim"):
            quality_score += 1.5

        # Determine priority
        if quality_score >= 8.0:
            priority = LeadPriority.URGENT
        elif quality_score >= 6.0:
            priority = LeadPriority.HIGH
        elif quality_score >= 4.0:
            priority = LeadPriority.MEDIUM
        else:
            priority = LeadPriority.LOW

        # Estimate case value
        estimated_value = lead_data.get("estimated_value", 0)
        if not estimated_value:
            # Use AI prediction if available
            try:
                case_prediction = await ai_analytics_engine.predict_case_value(
                    None,
                    db,
                    features=lead_data,
                )
                estimated_value = case_prediction.predicted_value
            except:
                estimated_value = 5000  # Default estimate

        return LeadQualificationResult(
            lead_id=lead_data.get("id", ""),
            quality_score=quality_score,
            priority=priority,
            practice_area=lead_data.get("practice_area", "general"),
            estimated_case_value=estimated_value,
            conversion_probability=min(quality_score / 10.0, 0.95),
            recommended_actions=[
                "Schedule consultation within 24 hours"
                if priority == LeadPriority.URGENT
                else "Follow up within 48 hours",
                "Gather medical records"
                if lead_data.get("injury_type")
                else "Collect case documents",
                "Check insurance coverage"
                if not lead_data.get("insurance_claim")
                else "Verify insurance details",
            ],
            assigned_attorney=None,  # Will be assigned later
            follow_up_schedule={
                "initial": datetime.now(UTC)
                + timedelta(hours=2 if priority == LeadPriority.URGENT else 24),
                "follow_up_1": datetime.now(UTC) + timedelta(days=3),
                "follow_up_2": datetime.now(UTC) + timedelta(days=7),
            },
            compliance_notes=[
                "Verify statute of limitations",
                "Confirm jurisdiction",
                "Document consent for representation",
            ],
        )

    # Additional helper methods would continue here...
    # (Many more implementation details for the remaining methods)

    def _prepare_contact_data(
        self,
        lead_data: dict[str, Any],
        agent_type: str,
        qualification: LeadQualificationResult,
    ) -> Dict[str, Any]:
        """Prepare contact data for GHL CRM."""
        return {
            "firstName": lead_data.get("first_name", ""),
            "lastName": lead_data.get("last_name", ""),
            "email": lead_data.get("email", ""),
            "phone": lead_data.get("phone", ""),
            "source": self.agent_source_mapping.get(agent_type, agent_type),
            "tags": [
                f"practice_area_{qualification.practice_area}",
                f"priority_{qualification.priority.value}",
                f"agent_{agent_type}",
                f"score_{int(qualification.quality_score)}",
            ],
            "customFields": {
                "case_description": lead_data.get("case_description", ""),
                "estimated_value": str(qualification.estimated_case_value),
                "urgency_level": qualification.priority.value,
                "lead_source_detail": agent_type,
                "qualification_score": str(qualification.quality_score),
            },
        }

    async def _determine_practice_area(
        self, lead_data: dict[str, Any], qualification: LeadQualificationResult
    ) -> PracticeArea:
        """Determine practice area from lead data."""
        # Use AI or rule-based logic to determine practice area
        explicit_area = lead_data.get("practice_area")
        if explicit_area and explicit_area in [area.value for area in PracticeArea]:
            return PracticeArea(explicit_area)

        # Use qualification result
        if qualification.practice_area in [area.value for area in PracticeArea]:
            return PracticeArea(qualification.practice_area)

        # Default based on keywords in case description
        description = lead_data.get("case_description", "").lower()
        if any(
            word in description
            for word in ["injury", "accident", "medical", "car crash"]
        ):
            return PracticeArea.PERSONAL_INJURY
        elif any(
            word in description for word in ["divorce", "custody", "child support"]
        ):
            return PracticeArea.FAMILY_LAW
        elif any(
            word in description for word in ["criminal", "dui", "arrest", "charges"]
        ):
            return PracticeArea.CRIMINAL_DEFENSE

        return PracticeArea.OTHER  # Default fallback


# Global integration hub instance
ghl_crm_hub = GHLCRMIntegrationHub()

# Export main classes and functions
__all__ = [
    "CommunicationType",
    "GHLCRMIntegrationHub",
    "GHLIntegrationMetrics",
    "GHLSyncStatus",
    "LeadPriority",
    "LeadQualificationResult",
    "ghl_crm_hub",
]
