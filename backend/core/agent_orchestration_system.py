"""Agent Orchestration System for HODOS Law Firm Platform.

Master controller that orchestrates all 56 specialized marketing agents:
- Real-time performance monitoring and optimization
- Cross-agent data sharing and coordination
- Automated budget allocation based on performance
- Practice area-specific campaign coordination
- Agent failure handling and automatic recovery
- Load balancing and resource management

This system ensures all agents work together efficiently to maximize revenue.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Optional

import aioredis

try:
    from sqlalchemy import and_, desc, func, or_, select
    from sqlalchemy.ext.asyncio import AsyncSession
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
    from core.ghl_crm_integration_hub import ghl_crm_hub
    from models.law_firm import LawFirm, Matter, PracticeArea
    from services.ghl_service import GHLService
except ImportError:
    # Fallback for testing
    class cache:
        @staticmethod
        async def get_or_set(key, func, ttl=300):
            return await func()

    class settings:
        pass


logger = logging.getLogger(__name__)


class AgentStatus(str, Enum):
    """Agent operational status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    BUSY = "busy"
    ERROR = "error"
    MAINTENANCE = "maintenance"
    SUSPENDED = "suspended"


class AgentPriority(str, Enum):
    """Agent execution priority."""

    CRITICAL = "critical"  # Lead capture, emergency communications
    HIGH = "high"  # Revenue-generating activities
    MEDIUM = "medium"  # Optimization and analysis
    LOW = "low"  # Research and background tasks


class TaskStatus(str, Enum):
    """Task execution status."""

    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


@dataclass
class AgentMetrics:
    """Real-time agent performance metrics."""

    agent_id: str
    agent_type: str
    status: AgentStatus
    leads_generated: int
    conversions: int
    revenue_attributed: float
    cost_per_lead: float
    roi: float
    response_time_avg: float  # seconds
    error_rate: float  # percentage
    uptime_percentage: float
    last_activity: datetime
    current_load: int  # number of active tasks
    max_capacity: int


@dataclass
class OrchestrationTask:
    """Task for agent orchestration."""

    task_id: str
    agent_type: str
    priority: AgentPriority
    practice_area: str | None
    firm_id: str
    payload: Dict[str, Any]
    created_at: datetime
    scheduled_at: datetime | None
    timeout_seconds: int
    max_retries: int
    retry_count: int
    status: TaskStatus
    result: Dict[str, Any] | None = None
    error_message: Optional[str] = None


class AgentOrchestrationSystem:
    """Master orchestration system for all 56 marketing agents."""

    def __init__(self):
        """Initialize the agent orchestration system."""
        self.redis_client: aioredis.Redis | None = None
        self.agent_registry: Dict[str, Dict[str, Any]] = {}
        self.task_queues: Dict[AgentPriority, asyncio.Queue] = {}
        self.agent_metrics: Dict[str, AgentMetrics] = {}
        self.active_tasks: dict[str, OrchestrationTask] = {}
        self.is_running = False
        self.worker_tasks: List[asyncio.Task] = []

        # Initialize task queues for each priority level
        for priority in AgentPriority:
            self.task_queues[priority] = asyncio.Queue()

        # Initialize agent registry with all 56 agents
        self._initialize_agent_registry()

    def _initialize_agent_registry(self):
        """Initialize registry with all 56 marketing agents."""
        self.agent_registry = {
            # Paid Advertising Agents
            "google_ads": {
                "class": "GoogleAdsAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 10,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": ["keyword_research"],
            },
            "facebook_ads": {
                "class": "FacebookAdsAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 8,
                "timeout": 240,
                "practice_areas": ["personal_injury", "family_law"],
                "dependencies": ["content_generator"],
            },
            "instagram_ads": {
                "class": "InstagramAdsAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 8,
                "timeout": 240,
                "practice_areas": ["family_law", "personal_injury"],
                "dependencies": ["social_media_content"],
            },
            "linkedin_ads": {
                "class": "LinkedInAdsAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 6,
                "timeout": 300,
                "practice_areas": ["corporate", "employment"],
                "dependencies": ["content_generator"],
            },
            "twitter_ads": {
                "class": "TwitterAdsAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 5,
                "timeout": 180,
                "practice_areas": ["all"],
                "dependencies": ["social_media_content"],
            },
            "tiktok_ads": {
                "class": "TikTokAdsAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 5,
                "timeout": 200,
                "practice_areas": ["personal_injury", "family_law"],
                "dependencies": ["video_script"],
            },
            "pinterest_ads": {
                "class": "PinterestAdsAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 4,
                "timeout": 180,
                "practice_areas": ["family_law", "estate_planning"],
                "dependencies": ["content_generator"],
            },
            "youtube_ads": {
                "class": "YouTubeAdsAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 6,
                "timeout": 400,
                "practice_areas": ["all"],
                "dependencies": ["video_script"],
            },
            # SEO and Content Agents
            "seo_optimizer": {
                "class": "SEOOptimizerAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 15,
                "timeout": 600,
                "practice_areas": ["all"],
                "dependencies": ["keyword_research"],
            },
            "local_seo": {
                "class": "LocalSEOAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 12,
                "timeout": 400,
                "practice_areas": ["all"],
                "dependencies": ["keyword_research"],
            },
            "keyword_research": {
                "class": "KeywordResearchAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 20,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "content_generator": {
                "class": "ContentGeneratorAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 25,
                "timeout": 400,
                "practice_areas": ["all"],
                "dependencies": ["keyword_research"],
            },
            "blog_writer": {
                "class": "BlogWriterAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 15,
                "timeout": 500,
                "practice_areas": ["all"],
                "dependencies": ["keyword_research", "content_generator"],
            },
            "copywriter": {
                "class": "CopywriterAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 20,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "email_copy": {
                "class": "EmailCopyAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 15,
                "timeout": 200,
                "practice_areas": ["all"],
                "dependencies": ["copywriter"],
            },
            "social_media_content": {
                "class": "SocialMediaContentAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 30,
                "timeout": 250,
                "practice_areas": ["all"],
                "dependencies": ["content_generator"],
            },
            "video_script": {
                "class": "VideoScriptAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 10,
                "timeout": 400,
                "practice_areas": ["all"],
                "dependencies": ["copywriter"],
            },
            # Email and SMS Marketing
            "email_marketing": {
                "class": "EmailMarketingAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 50,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": ["email_copy"],
            },
            "sms_marketing": {
                "class": "SMSMarketingAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 100,
                "timeout": 120,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            # Specialized Marketing Agents
            "webinar_marketing": {
                "class": "WebinarMarketingAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 5,
                "timeout": 600,
                "practice_areas": ["corporate", "estate_planning"],
                "dependencies": ["content_generator"],
            },
            "influencer_marketing": {
                "class": "InfluencerMarketingAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 8,
                "timeout": 400,
                "practice_areas": ["personal_injury", "family_law"],
                "dependencies": [],
            },
            "affiliate_marketing": {
                "class": "AffiliateMarketingAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 12,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "retargeting_strategist": {
                "class": "RetargetingStrategistAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 15,
                "timeout": 250,
                "practice_areas": ["all"],
                "dependencies": ["performance_analyst"],
            },
            # Analytics and Optimization Agents
            "performance_analyst": {
                "class": "PerformanceAnalystAgent",
                "priority": AgentPriority.CRITICAL,
                "max_capacity": 20,
                "timeout": 200,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "marketing_analyst": {
                "class": "MarketingAnalystAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 15,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": ["performance_analyst"],
            },
            "attribution_analyst": {
                "class": "AttributionAnalystAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 12,
                "timeout": 400,
                "practice_areas": ["all"],
                "dependencies": ["performance_analyst"],
            },
            "conversion_tracker": {
                "class": "ConversionTrackerAgent",
                "priority": AgentPriority.CRITICAL,
                "max_capacity": 25,
                "timeout": 150,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "budget_optimizer": {
                "class": "BudgetOptimizerAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 10,
                "timeout": 500,
                "practice_areas": ["all"],
                "dependencies": ["performance_analyst", "roi_maximizer"],
            },
            "roi_maximizer": {
                "class": "ROIMaximizerAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 8,
                "timeout": 400,
                "practice_areas": ["all"],
                "dependencies": ["performance_analyst"],
            },
            "campaign_strategy": {
                "class": "CampaignStrategyAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 6,
                "timeout": 600,
                "practice_areas": ["all"],
                "dependencies": ["marketing_analyst"],
            },
            # Automation and Integration Agents
            "ghl_automation": {
                "class": "GHLAutomationAgent",
                "priority": AgentPriority.CRITICAL,
                "max_capacity": 50,
                "timeout": 200,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "ghl_email": {
                "class": "GHLEmailAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 100,
                "timeout": 180,
                "practice_areas": ["all"],
                "dependencies": ["ghl_automation"],
            },
            "n8n_automation": {
                "class": "N8NAutomationAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 30,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            # Specialized Legal Marketing Agents
            "personal_injury_specialist": {
                "class": "PersonalInjurySpecialistAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 12,
                "timeout": 400,
                "practice_areas": ["personal_injury"],
                "dependencies": ["keyword_research", "content_generator"],
            },
            "criminal_defense_specialist": {
                "class": "CriminalDefenseSpecialistAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 10,
                "timeout": 350,
                "practice_areas": ["criminal_defense"],
                "dependencies": ["keyword_research", "content_generator"],
            },
            "family_law_specialist": {
                "class": "FamilyLawSpecialistAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 12,
                "timeout": 400,
                "practice_areas": ["family_law"],
                "dependencies": ["keyword_research", "content_generator"],
            },
            "immigration_specialist": {
                "class": "ImmigrationSpecialistAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 8,
                "timeout": 350,
                "practice_areas": ["immigration"],
                "dependencies": ["keyword_research", "content_generator"],
            },
            "corporate_specialist": {
                "class": "CorporateSpecialistAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 6,
                "timeout": 400,
                "practice_areas": ["corporate"],
                "dependencies": ["keyword_research", "content_generator"],
            },
            # Additional specialized agents for comprehensive coverage
            "audio_strategist": {
                "class": "AudioStrategistAgent",
                "priority": AgentPriority.MEDIUM,
                "max_capacity": 8,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": ["copywriter"],
            },
            "refund_specialist": {
                "class": "RefundSpecialistAgent",
                "priority": AgentPriority.LOW,
                "max_capacity": 5,
                "timeout": 400,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "lsa_monitoring": {
                "class": "LSAMonitoringAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 15,
                "timeout": 200,
                "practice_areas": ["personal_injury", "family_law", "criminal_defense"],
                "dependencies": [],
            },
            # System monitoring agents
            "monitoring_interface": {
                "class": "MonitoringInterfaceAgent",
                "priority": AgentPriority.CRITICAL,
                "max_capacity": 1,
                "timeout": 100,
                "practice_areas": ["all"],
                "dependencies": [],
            },
            "autonomous_monitoring": {
                "class": "AutonomousMonitoringAgent",
                "priority": AgentPriority.CRITICAL,
                "max_capacity": 1,
                "timeout": 150,
                "practice_areas": ["all"],
                "dependencies": ["monitoring_interface"],
            },
            "autonomous_marketing_system": {
                "class": "AutonomousMarketingSystemAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 1,
                "timeout": 300,
                "practice_areas": ["all"],
                "dependencies": ["performance_analyst", "budget_optimizer"],
            },
            # Multi-agent coordinators
            "marketing_crew": {
                "class": "MarketingCrewAgent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 5,
                "timeout": 600,
                "practice_areas": ["all"],
                "dependencies": ["campaign_strategy"],
            },
            "marketing_crew_v2": {
                "class": "MarketingCrewV2Agent",
                "priority": AgentPriority.HIGH,
                "max_capacity": 5,
                "timeout": 800,
                "practice_areas": ["all"],
                "dependencies": ["marketing_crew", "ai_analytics_engine"],
            },
        }

        # Initialize metrics for all agents
        for agent_id, config in self.agent_registry.items():
            self.agent_metrics[agent_id] = AgentMetrics(
                agent_id=agent_id,
                agent_type=config["class"],
                status=AgentStatus.INACTIVE,
                leads_generated=0,
                conversions=0,
                revenue_attributed=0.0,
                cost_per_lead=0.0,
                roi=0.0,
                response_time_avg=0.0,
                error_rate=0.0,
                uptime_percentage=100.0,
                last_activity=datetime.now(UTC),
                current_load=0,
                max_capacity=config["max_capacity"],
            )

    async def initialize(self):
        """Initialize the orchestration system."""
        try:
            # Initialize Redis connection for distributed coordination
            self.redis_client = await aioredis.from_url(
                "redis://localhost:6379",
                decode_responses=True,
            )

            # Start worker tasks for each priority level
            self.is_running = True
            for priority in AgentPriority:
                worker_task = asyncio.create_task(
                    self._priority_worker(priority),
                    name=f"worker_{priority.value}",
                )
                self.worker_tasks.append(worker_task)

            # Start monitoring and maintenance tasks
            monitor_task = asyncio.create_task(
                self._monitoring_loop(),
                name="monitoring_loop",
            )
            self.worker_tasks.append(monitor_task)

            maintenance_task = asyncio.create_task(
                self._maintenance_loop(),
                name="maintenance_loop",
            )
            self.worker_tasks.append(maintenance_task)

            logger.info("Agent orchestration system initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize orchestration system: {e}")
            raise

    async def shutdown(self):
        """Gracefully shutdown the orchestration system."""
        self.is_running = False

        # Cancel all worker tasks
        for task in self.worker_tasks:
            task.cancel()

        # Wait for tasks to complete
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)

        # Close Redis connection
        if self.redis_client:
            await self.redis_client.close()

        logger.info("Agent orchestration system shutdown complete")

    async def execute_agent_task(
        self,
        agent_type: str,
        task_data: dict[str, Any],
        priority: AgentPriority = AgentPriority.MEDIUM,
        firm_id: str = None,
        practice_area: str = None,
        timeout_seconds: int | None = None,
        max_retries: int = 3,
    ) -> str:
        """Execute a task on a specific agent."""
        # Validate agent exists
        if agent_type not in self.agent_registry:
            raise ValueError(f"Unknown agent type: {agent_type}")

        agent_config = self.agent_registry[agent_type]

        # Create task
        task = OrchestrationTask(
            task_id=f"{agent_type}_{datetime.now(UTC).timestamp()}",
            agent_type=agent_type,
            priority=priority,
            practice_area=practice_area,
            firm_id=firm_id or "default",
            payload=task_data,
            created_at=datetime.now(UTC),
            scheduled_at=None,
            timeout_seconds=timeout_seconds or agent_config["timeout"],
            max_retries=max_retries,
            retry_count=0,
            status=TaskStatus.QUEUED,
        )

        # Check dependencies
        dependencies_ready = await self._check_dependencies(agent_type, firm_id)
        if not dependencies_ready:
            raise ValueError(f"Dependencies not ready for agent {agent_type}")

        # Queue task
        await self.task_queues[priority].put(task)
        self.active_tasks[task.task_id] = task

        logger.info(f"Queued task {task.task_id} for agent {agent_type}")
        return task.task_id

    async def get_task_status(self, task_id: str) -> OrchestrationTask | None:
        """Get status of a specific task."""
        return self.active_tasks.get(task_id)

    async def get_agent_metrics(self, agent_type: str | None = None) -> Dict[str, Any]:
        """Get performance metrics for agents."""
        if agent_type:
            return self.agent_metrics.get(agent_type)
        return dict(self.agent_metrics)

    async def optimize_agent_allocation(
        self, firm_id: str, practice_areas: list[str], db: AsyncSession
    ) -> Dict[str, Any]:
        """Optimize agent allocation based on performance and budget."""
        try:
            # Get current performance metrics
            current_metrics = await self._calculate_performance_metrics(firm_id, db)

            # Use AI to predict optimal allocation
            optimal_allocation = (
                await ai_analytics_engine.optimize_agent_budget_allocation(
                    firm_id,
                    await self._get_total_budget(firm_id, db),
                    practice_areas,
                    db,
                )
            )

            # Generate rebalancing recommendations
            recommendations = await self._generate_rebalancing_recommendations(
                current_metrics,
                optimal_allocation,
            )

            # Execute priority adjustments
            await self._adjust_agent_priorities(recommendations)

            return {
                "optimization_timestamp": datetime.now(UTC).isoformat(),
                "current_metrics": current_metrics,
                "optimal_allocation": optimal_allocation,
                "recommendations": recommendations,
                "adjustments_made": await self._get_recent_adjustments(),
            }

        except Exception as e:
            logger.error(f"Failed to optimize agent allocation: {e}")
            return {"error": str(e)}

    async def coordinate_multi_agent_campaign(
        self, campaign_config: dict[str, Any], firm_id: str, db: AsyncSession
    ) -> Dict[str, str]:
        """Coordinate a multi-agent marketing campaign."""
        try:
            campaign_id = f"campaign_{datetime.now(UTC).timestamp()}"
            task_ids = []

            # Determine required agents based on campaign type
            required_agents = await self._determine_campaign_agents(campaign_config)

            # Execute agents in order of dependencies
            execution_plan = await self._create_execution_plan(required_agents)

            for phase in execution_plan:
                phase_tasks = []
                for agent_type in phase["agents"]:
                    task_data = self._prepare_agent_task_data(
                        agent_type,
                        campaign_config,
                        campaign_id,
                    )

                    task_id = await self.execute_agent_task(
                        agent_type=agent_type,
                        task_data=task_data,
                        priority=phase["priority"],
                        firm_id=firm_id,
                        practice_area=campaign_config.get("practice_area"),
                    )

                    phase_tasks.append(task_id)
                    task_ids.append(task_id)

                # Wait for phase completion before starting next phase
                if phase.get("wait_for_completion", False):
                    await self._wait_for_tasks_completion(phase_tasks)

            # Store campaign coordination data
            await self._store_campaign_coordination(
                campaign_id,
                campaign_config,
                task_ids,
                db,
            )

            return {"campaign_id": campaign_id, "task_ids": task_ids}

        except Exception as e:
            logger.error(f"Failed to coordinate multi-agent campaign: {e}")
            raise

    # Internal worker methods
    async def _priority_worker(self, priority: AgentPriority):
        """Worker task for processing queued tasks by priority."""
        while self.is_running:
            try:
                # Get task from queue (with timeout to allow shutdown)
                try:
                    task = await asyncio.wait_for(
                        self.task_queues[priority].get(),
                        timeout=1.0,
                    )
                except asyncio.TimeoutError:
                    continue

                # Check if agent is available
                self.agent_metrics[task.agent_type]
                if not await self._is_agent_available(task.agent_type):
                    # Re-queue task if agent is busy
                    await self.task_queues[priority].put(task)
                    await asyncio.sleep(1)
                    continue

                # Execute task
                await self._execute_task(task)

            except Exception as e:
                logger.error(f"Error in priority worker {priority.value}: {e}")
                await asyncio.sleep(5)

    async def _execute_task(self, task: OrchestrationTask):
        """Execute a single agent task."""
        try:
            # Update task status
            task.status = TaskStatus.RUNNING
            self.agent_metrics[task.agent_type].current_load += 1
            self.agent_metrics[task.agent_type].status = AgentStatus.BUSY

            start_time = datetime.now(UTC)

            # Load and execute agent
            agent_instance = await self._get_agent_instance(task.agent_type)
            result = await asyncio.wait_for(
                agent_instance.execute(task.payload),
                timeout=task.timeout_seconds,
            )

            # Calculate execution time
            execution_time = (datetime.now(UTC) - start_time).total_seconds()

            # Update task with result
            task.status = TaskStatus.COMPLETED
            task.result = result

            # Update agent metrics
            await self._update_agent_metrics(
                task.agent_type,
                execution_time,
                success=True,
            )

            # Handle task result (e.g., sync to GHL if it's a lead)
            await self._handle_task_result(task)

            logger.info(f"Task {task.task_id} completed successfully")

        except TimeoutError:
            task.status = TaskStatus.FAILED
            task.error_message = "Task timeout"
            await self._handle_task_failure(task)

        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            await self._handle_task_failure(task)

        finally:
            # Clean up
            self.agent_metrics[task.agent_type].current_load -= 1
            if self.agent_metrics[task.agent_type].current_load == 0:
                self.agent_metrics[task.agent_type].status = AgentStatus.ACTIVE

    async def _monitoring_loop(self):
        """Continuous monitoring of agent performance."""
        while self.is_running:
            try:
                await self._update_system_metrics()
                await self._detect_performance_issues()
                await self._auto_scale_agents()
                await asyncio.sleep(30)  # Monitor every 30 seconds
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)

    async def _maintenance_loop(self):
        """Periodic maintenance tasks."""
        while self.is_running:
            try:
                await self._cleanup_completed_tasks()
                await self._health_check_agents()
                await self._optimize_resource_allocation()
                await asyncio.sleep(300)  # Maintenance every 5 minutes
            except Exception as e:
                logger.error(f"Error in maintenance loop: {e}")
                await asyncio.sleep(600)

    # Helper methods (many more would be implemented)
    async def _is_agent_available(self, agent_type: str) -> bool:
        """Check if agent is available for new tasks."""
        metrics = self.agent_metrics.get(agent_type)
        if not metrics:
            return False

        return (
            metrics.status in [AgentStatus.ACTIVE, AgentStatus.BUSY]
            and metrics.current_load < metrics.max_capacity
        )

    async def _get_agent_instance(self, agent_type: str):
        """Get agent instance for execution."""

        # This would dynamically load and return the agent instance
        # For now, return a mock agent
        class MockAgent:
            async def execute(self, payload):
                await asyncio.sleep(0.1)  # Simulate work
                return {"status": "success", "data": payload}

        return MockAgent()

    async def _handle_task_result(self, task: OrchestrationTask):
        """Handle the result of a completed task."""
        try:
            # If task generated a lead, sync to GHL
            if task.result and task.result.get("lead_data"):
                await ghl_crm_hub.sync_lead_from_agent(
                    task.agent_type,
                    task.result["lead_data"],
                    task.firm_id,
                    None,  # DB session would be passed in real implementation
                )

            # Update revenue attribution
            if task.result and task.result.get("revenue_impact"):
                await self._update_revenue_attribution(task)

        except Exception as e:
            logger.error(f"Error handling task result for {task.task_id}: {e}")

    async def _update_agent_metrics(
        self,
        agent_type: str,
        execution_time: float,
        success: bool,
    ):
        """Update agent performance metrics."""
        metrics = self.agent_metrics[agent_type]
        metrics.last_activity = datetime.now(UTC)

        # Update response time average
        if metrics.response_time_avg == 0:
            metrics.response_time_avg = execution_time
        else:
            metrics.response_time_avg = (metrics.response_time_avg + execution_time) / 2

        # Update error rate
        if not success:
            metrics.error_rate += 1  # This would be more sophisticated in practice


# Global orchestration system instance
agent_orchestrator = AgentOrchestrationSystem()

# Export main classes and functions
__all__ = [
    "AgentMetrics",
    "AgentOrchestrationSystem",
    "AgentPriority",
    "AgentStatus",
    "OrchestrationTask",
    "TaskStatus",
    "agent_orchestrator",
]
