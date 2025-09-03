"""Customer Onboarding Orchestrator for HODOS Enterprise Platform.

Comprehensive 60-day onboarding automation system for law firm clients:
- Structured workflow management with automated milestones
- Legal compliance setup with state-specific configurations
- Practice management system integrations
- Automated training delivery and tracking
- Progress monitoring and success metrics
- Integration with sales automation and GHL CRM

Designed to scale from Phase 2 (25 law firms) to Phase 3 (100+ law firms) with
minimal manual intervention and maximum client satisfaction.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
from jinja2 import Template

try:
    from sqlalchemy import and_, desc, func, or_, select, update
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload
except ImportError:
    # Fallback for testing
    class AsyncSession:
        pass
    def select(*args): pass

try:
    from core.ai_analytics_engine import ai_analytics_engine
    from core.cache import cache
    from core.config import settings
    from core.ghl_crm_integration_hub import ghl_crm_hub
    from core.sales_automation_engine import sales_automation_engine
    from models.enterprise_sales import (
        CustomerOnboarding,
        OnboardingStatus,
        SalesOpportunity,
    )
    from models.law_firm import LawFirm, PracticeArea, UserRole
    from services.ghl_service import GHLService
    from services.notification_service import NotificationService
except ImportError:
    # Fallback for testing
    class cache:
        @staticmethod
        async def get_or_set(key, func, ttl=300):
            return await func()
    class settings:
        pass

logger = logging.getLogger(__name__)


class OnboardingMilestone(str, Enum):
    """Onboarding workflow milestones."""
    KICKOFF = "kickoff"
    COMPLIANCE_SETUP = "compliance_setup"
    SYSTEM_INTEGRATION = "system_integration"
    TRAINING = "training"
    TESTING = "testing"
    GO_LIVE = "go_live"


class ComplianceRegion(str, Enum):
    """Legal compliance regions."""
    FEDERAL = "federal"
    STATE_SPECIFIC = "state_specific"
    LOCAL_JURISDICTION = "local_jurisdiction"
    INTERNATIONAL = "international"


class IntegrationType(str, Enum):
    """Practice management system integration types."""
    CLIO = "clio"
    MYCASE = "mycase"
    PRACTICE_PANTHER = "practice_panther"
    TIMESOLV = "timesolv"
    LAWGRO = "lawgro"
    SMOKEBALL = "smokeball"
    CUSTOM = "custom"


class TrainingModule(str, Enum):
    """Training program modules."""
    PLATFORM_OVERVIEW = "platform_overview"
    CAMPAIGN_SETUP = "campaign_setup"
    LEAD_MANAGEMENT = "lead_management"
    ANALYTICS_REPORTING = "analytics_reporting"
    COMPLIANCE_MANAGEMENT = "compliance_management"
    ADVANCED_FEATURES = "advanced_features"
    ADMIN_TRAINING = "admin_training"


@dataclass
class OnboardingWorkflow:
    """60-day onboarding workflow definition."""
    total_days: int = 60
    milestones: Dict[str, int]  # milestone -> target day
    dependencies: Dict[str, List[str]]  # milestone -> required predecessors
    automated_tasks: Dict[str, List[str]]  # milestone -> automated tasks
    manual_tasks: Dict[str, List[str]]  # milestone -> manual tasks


@dataclass
class ComplianceConfiguration:
    """Legal compliance configuration."""
    states: List[str]
    practice_areas: List[str]
    advertising_rules: Dict[str, Any]
    ethical_requirements: List[str]
    mandatory_disclaimers: Dict[str, str]
    review_requirements: List[str]


@dataclass
class IntegrationConfiguration:
    """System integration configuration."""
    integration_type: IntegrationType
    api_credentials: Dict[str, str]
    data_mapping: Dict[str, str]
    sync_settings: Dict[str, Any]
    custom_fields: List[str]


@dataclass
class TrainingPlan:
    """Personalized training plan."""
    user_role: UserRole
    required_modules: List[TrainingModule]
    optional_modules: List[TrainingModule]
    estimated_hours: int
    delivery_schedule: Dict[str, datetime]
    assessment_requirements: List[str]


@dataclass
class OnboardingProgress:
    """Real-time onboarding progress tracking."""
    overall_completion: float  # 0-100%
    milestone_status: Dict[str, bool]
    days_elapsed: int
    days_remaining: int
    current_milestone: OnboardingMilestone
    blockers: List[str]
    at_risk_factors: List[str]
    success_indicators: Dict[str, float]


class CustomerOnboardingOrchestrator:
    """Enterprise customer onboarding orchestration system."""

    def __init__(self):
        """Initialize the onboarding orchestrator."""
        self.ghl_service = GHLService()
        self.notification_service = NotificationService()
        self.session: Optional[aiohttp.ClientSession] = None
        self.cache_ttl = 3600  # 1 hour cache

        # Initialize standard 60-day workflow
        self.standard_workflow = OnboardingWorkflow(
            total_days=60,
            milestones={
                OnboardingMilestone.KICKOFF.value: 1,
                OnboardingMilestone.COMPLIANCE_SETUP.value: 10,
                OnboardingMilestone.SYSTEM_INTEGRATION.value: 21,
                OnboardingMilestone.TRAINING.value: 35,
                OnboardingMilestone.TESTING.value: 50,
                OnboardingMilestone.GO_LIVE.value: 60,
            },
            dependencies={
                OnboardingMilestone.COMPLIANCE_SETUP.value: [OnboardingMilestone.KICKOFF.value],
                OnboardingMilestone.SYSTEM_INTEGRATION.value: [OnboardingMilestone.COMPLIANCE_SETUP.value],
                OnboardingMilestone.TRAINING.value: [OnboardingMilestone.SYSTEM_INTEGRATION.value],
                OnboardingMilestone.TESTING.value: [OnboardingMilestone.TRAINING.value],
                OnboardingMilestone.GO_LIVE.value: [OnboardingMilestone.TESTING.value],
            },
            automated_tasks={
                OnboardingMilestone.KICKOFF.value: [
                    "Send welcome email with timeline",
                    "Create project workspace",
                    "Schedule kickoff call",
                    "Assign customer success manager",
                ],
                OnboardingMilestone.COMPLIANCE_SETUP.value: [
                    "Generate state-specific compliance templates",
                    "Configure advertising rule validation",
                    "Setup ethical wall configurations",
                    "Create mandatory disclaimer templates",
                ],
                OnboardingMilestone.SYSTEM_INTEGRATION.value: [
                    "Initiate API connections",
                    "Map data fields",
                    "Configure sync schedules",
                    "Test integration endpoints",
                ],
                OnboardingMilestone.TRAINING.value: [
                    "Assign training modules",
                    "Schedule training sessions",
                    "Create user accounts",
                    "Generate training materials",
                ],
                OnboardingMilestone.TESTING.value: [
                    "Setup test environment",
                    "Generate test campaigns",
                    "Configure monitoring",
                    "Schedule UAT sessions",
                ],
                OnboardingMilestone.GO_LIVE.value: [
                    "Activate production environment",
                    "Enable live campaigns",
                    "Setup monitoring alerts",
                    "Schedule post-launch review",
                ],
            },
            manual_tasks={
                OnboardingMilestone.KICKOFF.value: [
                    "Conduct kickoff call",
                    "Gather detailed requirements",
                    "Review contract terms",
                    "Introduce team members",
                ],
                OnboardingMilestone.COMPLIANCE_SETUP.value: [
                    "Review state-specific requirements",
                    "Approve compliance templates",
                    "Configure ethical guidelines",
                    "Legal review signoff",
                ],
                OnboardingMilestone.SYSTEM_INTEGRATION.value: [
                    "Provide API credentials",
                    "Review data mapping",
                    "Test integration functionality",
                    "Approve sync configuration",
                ],
                OnboardingMilestone.TRAINING.value: [
                    "Attend training sessions",
                    "Complete assessments",
                    "Practice exercises",
                    "Q&A sessions",
                ],
                OnboardingMilestone.TESTING.value: [
                    "Execute test scenarios",
                    "Report issues",
                    "Validate functionality",
                    "Sign off on testing",
                ],
                OnboardingMilestone.GO_LIVE.value: [
                    "Final approval",
                    "Launch monitoring",
                    "Initial campaign review",
                    "Success metrics validation",
                ],
            }
        )

    async def initialize_session(self):
        """Initialize HTTP session for API calls."""
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30)
            )

    async def close_session(self):
        """Close HTTP session."""
        if self.session:
            await self.session.close()
            self.session = None

    async def start_onboarding_process(
        self,
        sales_opportunity_id: str,
        custom_requirements: Dict[str, Any] = None,
        db: AsyncSession = None
    ) -> str:
        """Initiate the 60-day onboarding process for a new client."""
        try:
            # Get sales opportunity details
            opportunity = await self._get_sales_opportunity(sales_opportunity_id, db)
            if not opportunity:
                raise ValueError(f"Sales opportunity {sales_opportunity_id} not found")

            # Create onboarding record
            onboarding = await self._create_onboarding_record(
                opportunity, custom_requirements, db
            )

            # Generate compliance configuration
            compliance_config = await self._generate_compliance_configuration(
                opportunity, db
            )

            # Plan system integrations
            integration_config = await self._plan_system_integrations(
                opportunity, custom_requirements, db
            )

            # Create personalized training plan
            training_plan = await self._create_training_plan(
                opportunity, db
            )

            # Initialize automated workflow
            await self._initialize_automated_workflow(
                onboarding.id, compliance_config, integration_config, training_plan, db
            )

            # Start first milestone (Kickoff)
            await self._execute_milestone_tasks(
                onboarding.id, OnboardingMilestone.KICKOFF, db
            )

            # Sync with GHL CRM
            await self._sync_onboarding_with_ghl(onboarding, opportunity)

            # Schedule milestone reminders
            await self._schedule_milestone_reminders(onboarding.id, db)

            logger.info(f"Started onboarding process for opportunity {sales_opportunity_id}")
            return str(onboarding.id)

        except Exception as e:
            logger.error(f"Failed to start onboarding for opportunity {sales_opportunity_id}: {e}")
            raise

    async def progress_onboarding_milestone(
        self,
        onboarding_id: str,
        milestone: OnboardingMilestone,
        completion_data: Dict[str, Any] = None,
        db: AsyncSession = None
    ) -> OnboardingProgress:
        """Progress to the next onboarding milestone."""
        try:
            # Get current onboarding record
            onboarding = await self._get_onboarding_record(onboarding_id, db)
            if not onboarding:
                raise ValueError(f"Onboarding {onboarding_id} not found")

            # Validate milestone progression
            await self._validate_milestone_progression(onboarding, milestone, db)

            # Complete current milestone tasks
            await self._complete_milestone_tasks(
                onboarding_id, milestone, completion_data, db
            )

            # Update milestone status
            await self._update_milestone_status(
                onboarding_id, milestone, True, db
            )

            # Check for milestone completion
            milestone_complete = await self._check_milestone_completion(
                onboarding_id, milestone, db
            )

            if milestone_complete:
                # Trigger next milestone
                next_milestone = await self._get_next_milestone(milestone)
                if next_milestone:
                    await self._trigger_next_milestone(
                        onboarding_id, next_milestone, db
                    )

                # Send completion notifications
                await self._send_milestone_completion_notifications(
                    onboarding_id, milestone, db
                )

            # Calculate progress
            progress = await self._calculate_onboarding_progress(onboarding_id, db)

            # Update GHL CRM
            await self._update_ghl_onboarding_status(onboarding, progress)

            # Check for at-risk factors
            await self._assess_onboarding_risks(onboarding_id, progress, db)

            return progress

        except Exception as e:
            logger.error(f"Failed to progress onboarding {onboarding_id} to {milestone}: {e}")
            raise

    async def automate_compliance_setup(
        self,
        onboarding_id: str,
        firm_details: Dict[str, Any],
        db: AsyncSession
    ) -> ComplianceConfiguration:
        """Automate legal compliance setup for the law firm."""
        try:
            # Identify required compliance configurations
            states = firm_details.get("service_states", [])
            practice_areas = firm_details.get("practice_areas", [])

            # Generate state-specific advertising rules
            advertising_rules = {}
            for state in states:
                rules = await self._get_state_advertising_rules(state)
                advertising_rules[state] = rules

            # Generate ethical requirements
            ethical_requirements = await self._generate_ethical_requirements(
                states, practice_areas
            )

            # Create mandatory disclaimers
            mandatory_disclaimers = await self._generate_mandatory_disclaimers(
                states, practice_areas
            )

            # Determine review requirements
            review_requirements = await self._determine_review_requirements(
                states, practice_areas
            )

            compliance_config = ComplianceConfiguration(
                states=states,
                practice_areas=practice_areas,
                advertising_rules=advertising_rules,
                ethical_requirements=ethical_requirements,
                mandatory_disclaimers=mandatory_disclaimers,
                review_requirements=review_requirements
            )

            # Store compliance configuration
            await self._store_compliance_configuration(
                onboarding_id, compliance_config, db
            )

            # Generate compliance templates
            await self._generate_compliance_templates(
                onboarding_id, compliance_config, db
            )

            # Setup validation rules
            await self._setup_compliance_validation(
                onboarding_id, compliance_config, db
            )

            logger.info(f"Automated compliance setup for onboarding {onboarding_id}")
            return compliance_config

        except Exception as e:
            logger.error(f"Failed to setup compliance for onboarding {onboarding_id}: {e}")
            raise

    async def orchestrate_system_integration(
        self,
        onboarding_id: str,
        integration_configs: List[IntegrationConfiguration],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Orchestrate practice management system integrations."""
        try:
            integration_results = {}

            for config in integration_configs:
                try:
                    # Validate integration prerequisites
                    await self._validate_integration_prerequisites(config)

                    # Establish API connection
                    connection = await self._establish_api_connection(config)

                    # Map data fields
                    field_mapping = await self._map_integration_fields(config)

                    # Configure data synchronization
                    sync_config = await self._configure_data_sync(
                        config, field_mapping
                    )

                    # Test integration
                    test_results = await self._test_integration(
                        connection, sync_config
                    )

                    if test_results["success"]:
                        # Activate integration
                        await self._activate_integration(
                            onboarding_id, config, connection, db
                        )

                        integration_results[config.integration_type.value] = {
                            "status": "success",
                            "connection_id": connection["id"],
                            "sync_config": sync_config,
                            "test_results": test_results
                        }
                    else:
                        integration_results[config.integration_type.value] = {
                            "status": "failed",
                            "error": test_results.get("error", "Unknown error"),
                            "retry_scheduled": True
                        }

                except Exception as e:
                    logger.error(f"Integration failed for {config.integration_type}: {e}")
                    integration_results[config.integration_type.value] = {
                        "status": "error",
                        "error": str(e),
                        "retry_scheduled": True
                    }

            # Update onboarding record
            await self._update_integration_status(
                onboarding_id, integration_results, db
            )

            # Schedule retry for failed integrations
            await self._schedule_integration_retries(
                onboarding_id, integration_results, db
            )

            return integration_results

        except Exception as e:
            logger.error(f"Failed to orchestrate integrations for onboarding {onboarding_id}: {e}")
            raise

    async def deliver_personalized_training(
        self,
        onboarding_id: str,
        training_plans: List[TrainingPlan],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Deliver personalized training programs."""
        try:
            training_results = {}

            for plan in training_plans:
                user_training_result = {
                    "user_role": plan.user_role.value,
                    "modules_completed": [],
                    "modules_in_progress": [],
                    "overall_progress": 0,
                    "assessment_scores": {},
                    "estimated_completion": None
                }

                # Create user training record
                await self._create_user_training_record(onboarding_id, plan, db)

                # Schedule training modules
                for module in plan.required_modules:
                    try:
                        # Generate personalized training content
                        content = await self._generate_training_content(
                            module, plan.user_role
                        )

                        # Schedule delivery
                        delivery_date = plan.delivery_schedule.get(
                            module.value, datetime.now(UTC)
                        )
                        
                        await self._schedule_training_delivery(
                            onboarding_id, plan.user_role, module, content, delivery_date
                        )

                        user_training_result["modules_in_progress"].append(module.value)

                    except Exception as e:
                        logger.error(f"Failed to schedule training module {module}: {e}")

                # Setup assessments
                for assessment in plan.assessment_requirements:
                    await self._setup_training_assessment(
                        onboarding_id, plan.user_role, assessment
                    )

                training_results[plan.user_role.value] = user_training_result

            # Create training dashboard
            await self._create_training_dashboard(onboarding_id, training_results, db)

            # Schedule progress tracking
            await self._schedule_training_progress_tracking(onboarding_id, db)

            return training_results

        except Exception as e:
            logger.error(f"Failed to deliver training for onboarding {onboarding_id}: {e}")
            raise

    async def monitor_onboarding_progress(
        self,
        onboarding_id: str,
        db: AsyncSession
    ) -> OnboardingProgress:
        """Monitor real-time onboarding progress."""
        try:
            cache_key = f"onboarding_progress:{onboarding_id}"

            async def compute_progress():
                onboarding = await self._get_onboarding_record(onboarding_id, db)
                if not onboarding:
                    raise ValueError(f"Onboarding {onboarding_id} not found")

                # Calculate overall completion
                milestone_completion = await self._get_milestone_completion_status(
                    onboarding_id, db
                )
                
                total_milestones = len(self.standard_workflow.milestones)
                completed_milestones = sum(1 for completed in milestone_completion.values() if completed)
                overall_completion = (completed_milestones / total_milestones) * 100

                # Calculate time metrics
                days_elapsed = (datetime.now(UTC).date() - onboarding.start_date).days
                days_remaining = max(0, self.standard_workflow.total_days - days_elapsed)

                # Determine current milestone
                current_milestone = await self._get_current_milestone(onboarding_id, db)

                # Identify blockers
                blockers = await self._identify_current_blockers(onboarding_id, db)

                # Assess at-risk factors
                at_risk_factors = await self._assess_at_risk_factors(
                    onboarding, days_elapsed, milestone_completion
                )

                # Calculate success indicators
                success_indicators = await self._calculate_success_indicators(
                    onboarding_id, db
                )

                return OnboardingProgress(
                    overall_completion=round(overall_completion, 1),
                    milestone_status=milestone_completion,
                    days_elapsed=days_elapsed,
                    days_remaining=days_remaining,
                    current_milestone=current_milestone,
                    blockers=blockers,
                    at_risk_factors=at_risk_factors,
                    success_indicators=success_indicators
                )

            return await cache.get_or_set(cache_key, compute_progress, ttl=300)  # 5 min cache

        except Exception as e:
            logger.error(f"Failed to monitor onboarding progress {onboarding_id}: {e}")
            raise

    async def generate_onboarding_analytics(
        self,
        date_range: Tuple[date, date] = None,
        db: AsyncSession = None
    ) -> Dict[str, Any]:
        """Generate comprehensive onboarding analytics."""
        try:
            if not date_range:
                end_date = datetime.now(UTC).date()
                start_date = end_date - timedelta(days=90)  # Last 90 days
                date_range = (start_date, end_date)

            # Get all onboardings in date range
            onboardings = await self._get_onboardings_in_date_range(date_range, db)

            analytics = {
                "period": f"{date_range[0]} to {date_range[1]}",
                "total_onboardings": len(onboardings),
                "completion_metrics": {},
                "timeline_metrics": {},
                "success_metrics": {},
                "risk_metrics": {},
                "milestone_analytics": {},
                "training_metrics": {},
                "integration_metrics": {}
            }

            if not onboardings:
                return analytics

            # Calculate completion metrics
            completed_count = len([o for o in onboardings if o.onboarding_status == OnboardingStatus.COMPLETED])
            analytics["completion_metrics"] = {
                "completion_rate": round((completed_count / len(onboardings)) * 100, 1),
                "average_completion_time": await self._calculate_average_completion_time(onboardings),
                "on_time_completion_rate": await self._calculate_on_time_completion_rate(onboardings),
                "completion_by_tier": await self._calculate_completion_by_tier(onboardings, db)
            }

            # Calculate timeline metrics
            analytics["timeline_metrics"] = {
                "average_milestone_duration": await self._calculate_milestone_durations(onboardings, db),
                "bottleneck_milestones": await self._identify_bottleneck_milestones(onboardings, db),
                "timeline_variance": await self._calculate_timeline_variance(onboardings)
            }

            # Calculate success metrics
            analytics["success_metrics"] = {
                "client_satisfaction": await self._calculate_client_satisfaction(onboardings),
                "first_campaign_success_rate": await self._calculate_first_campaign_success(onboardings, db),
                "retention_rate": await self._calculate_onboarding_retention(onboardings, db),
                "expansion_revenue": await self._calculate_onboarding_expansion_revenue(onboardings, db)
            }

            return analytics

        except Exception as e:
            logger.error(f"Failed to generate onboarding analytics: {e}")
            raise

    # Helper methods for internal operations
    async def _get_sales_opportunity(self, opportunity_id: str, db: AsyncSession):
        """Get sales opportunity by ID."""
        # Implementation would query the database
        pass

    async def _create_onboarding_record(
        self, opportunity, custom_requirements, db: AsyncSession
    ):
        """Create new onboarding record."""
        # Implementation would create database record
        pass

    async def _generate_compliance_configuration(
        self, opportunity, db: AsyncSession
    ) -> ComplianceConfiguration:
        """Generate compliance configuration based on firm details."""
        # Implementation would analyze firm requirements and generate config
        pass

    # ... Additional helper methods would be implemented here
    # (Continuing with remaining implementation details)


# Global onboarding orchestrator instance
onboarding_orchestrator = CustomerOnboardingOrchestrator()

# Export main classes and functions
__all__ = [
    "ComplianceConfiguration",
    "CustomerOnboardingOrchestrator", 
    "IntegrationConfiguration",
    "OnboardingProgress",
    "OnboardingWorkflow",
    "TrainingPlan",
    "onboarding_orchestrator",
]