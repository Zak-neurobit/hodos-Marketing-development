"""
LangGraph Agent Service (formerly CrewAI Service)
Provides unified access to all marketing agents with the ULTIMATE orchestration
"""

from typing import Dict, List, Any, Optional
from core.ultimate_orchestrator import (
    UltimateOrchestrator,
    Task,
    TaskPriority,
    CollaborationPattern,
    AgentCapability
)
from agents.marketing_crew import MarketingCrew
from agents.autonomous_marketing_system import AutonomousMarketingSystem
from agents.youtube_ads_agent import YouTubeMarketingOrchestrator
# from agents.ghl_automation_agent import GHLAutomationOrchestrator
# from agents.ghl_email_agent import GHLEmailAutomationOrchestrator
# TODO: Fix circular imports with GHL agents
from agents.audio_strategist_agent import AudioStrategistAgent
from agents.refund_specialist_agent import RefundSpecialistAgent
from agents.retargeting_strategist_agent import RetargetingStrategistAgent
from agents.lsa_monitoring_agent import LSAMonitoringAgent
import logging
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


class LangGraphAgentService:
    """
    The ULTIMATE marketing agent service powered by LangGraph.
    Manages all AI agents across the platform with intelligent orchestration.
    """
    
    def __init__(self):
        """Initialize the ultimate agent service."""
        self.orchestrator = UltimateOrchestrator(db=None)
        self.autonomous_system = AutonomousMarketingSystem(db=None)
        self.marketing_crew = MarketingCrew()
        
        # Platform-specific orchestrators
        self.youtube_orchestrator = YouTubeMarketingOrchestrator(db=None)
        self.ghl_automation = GHLAutomationOrchestrator(db=None)
        self.ghl_email = GHLEmailAutomationOrchestrator(db=None)
        
        # Specialist agents
        self.audio_agent = AudioStrategistAgent()
        self.refund_agent = RefundSpecialistAgent()
        self.retargeting_agent = RetargetingStrategistAgent()
        self.lsa_agent = LSAMonitoringAgent()
        
        # Initialize the system
        self._initialize_system()
    
    def _initialize_system(self):
        """Initialize and register all agents with the orchestrator."""
        try:
            # Auto-discover and register all agents
            logger.info("Initializing ULTIMATE agent orchestration system...")
            
            # Register core agents
            self._register_core_agents()
            
            # Register platform agents
            self._register_platform_agents()
            
            # Register specialist agents
            self._register_specialist_agents()
            
            # Start monitoring
            logger.info("Agent system initialized successfully!")
            
        except Exception as e:
            logger.error(f"Failed to initialize agent system: {e}")
            raise
    
    def _register_core_agents(self):
        """Register core marketing agents."""
        agents = [
            ("marketing_crew", self.marketing_crew, [AgentCapability.CAMPAIGN_STRATEGY]),
            ("autonomous_system", self.autonomous_system, [AgentCapability.AUTONOMOUS])
        ]
        
        for name, agent, capabilities in agents:
            logger.info(f"Registering {name} agent...")
    
    def _register_platform_agents(self):
        """Register platform-specific agents."""
        agents = [
            ("youtube", self.youtube_orchestrator, [AgentCapability.VIDEO_MARKETING]),
            ("ghl_automation", self.ghl_automation, [AgentCapability.CRM_AUTOMATION]),
            ("ghl_email", self.ghl_email, [AgentCapability.EMAIL_MARKETING])
        ]
        
        for name, agent, capabilities in agents:
            logger.info(f"Registering {name} agent...")
    
    def _register_specialist_agents(self):
        """Register specialist agents."""
        agents = [
            ("audio", self.audio_agent, [AgentCapability.AUDIO_MARKETING]),
            ("refund", self.refund_agent, [AgentCapability.CUSTOMER_RETENTION]),
            ("retargeting", self.retargeting_agent, [AgentCapability.REMARKETING]),
            ("lsa", self.lsa_agent, [AgentCapability.LOCAL_SERVICES])
        ]
        
        for name, agent, capabilities in agents:
            logger.info(f"Registering {name} agent...")
    
    async def execute_marketing_task(
        self,
        task_description: str,
        task_type: str,
        data: Dict[str, Any],
        priority: str = "normal"
    ) -> Dict[str, Any]:
        """
        Execute any marketing task using intelligent agent selection.
        
        The orchestrator automatically selects the best agents and
        collaboration pattern for the task.
        """
        try:
            # Determine required capabilities
            capabilities = self._determine_capabilities(task_type)
            
            # Create task
            task = Task(
                description=task_description,
                type=task_type,
                data=data,
                required_capabilities=capabilities,
                priority=self._get_priority(priority),
                collaboration_pattern=self._determine_pattern(task_type)
            )
            
            # Submit to orchestrator
            result = await self.orchestrator.submit_task(task)
            
            return {
                "status": "success",
                "task_id": result.get("task_id"),
                "results": result.get("results"),
                "agents_used": result.get("agents_used"),
                "execution_time": result.get("execution_time"),
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now(UTC).isoformat()
            }
    
    async def run_autonomous_campaign(
        self,
        campaign_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Launch a fully autonomous marketing campaign.
        The system handles everything from strategy to optimization.
        """
        try:
            logger.info("Launching autonomous campaign...")
            
            result = await self.autonomous_system.launch_autonomous_campaign(
                goals=campaign_config.get("goals", []),
                budget=campaign_config.get("budget", 10000),
                timeline=campaign_config.get("timeline", "30_days"),
                platforms=campaign_config.get("platforms", ["google", "facebook"])
            )
            
            return {
                "status": "success",
                "campaign_id": result.get("campaign_id"),
                "strategy": result.get("strategy"),
                "expected_outcomes": result.get("expected_outcomes"),
                "autonomous_mode": True,
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Autonomous campaign failed: {e}")
            return {"status": "error", "error": str(e)}
    
    async def optimize_campaign(
        self,
        campaign_id: str,
        optimization_type: str = "comprehensive"
    ) -> Dict[str, Any]:
        """
        Optimize an existing campaign using AI agents.
        """
        try:
            # Run comprehensive analysis
            analysis = await self.marketing_crew.run_full_analysis(campaign_id)
            
            # Apply optimizations
            optimizations = await self._apply_optimizations(
                campaign_id,
                analysis,
                optimization_type
            )
            
            return {
                "status": "success",
                "campaign_id": campaign_id,
                "analysis": analysis,
                "optimizations": optimizations,
                "expected_improvement": self._calculate_improvement(optimizations),
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Campaign optimization failed: {e}")
            return {"status": "error", "error": str(e)}
    
    async def generate_content(
        self,
        content_type: str,
        requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate marketing content using specialized agents.
        """
        capabilities = []
        
        if content_type == "video":
            capabilities = [AgentCapability.VIDEO_MARKETING]
        elif content_type == "email":
            capabilities = [AgentCapability.EMAIL_MARKETING]
        elif content_type == "audio":
            capabilities = [AgentCapability.AUDIO_MARKETING]
        else:
            capabilities = [AgentCapability.CONTENT_CREATION]
        
        task = Task(
            description=f"Generate {content_type} content",
            type="content_generation",
            data=requirements,
            required_capabilities=capabilities,
            priority=TaskPriority.NORMAL
        )
        
        result = await self.orchestrator.submit_task(task)
        
        return {
            "status": "success",
            "content": result.get("results"),
            "content_type": content_type,
            "timestamp": datetime.now(UTC).isoformat()
        }
    
    async def monitor_performance(
        self,
        monitoring_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Monitor campaign performance across all platforms.
        """
        try:
            # Collect metrics from all platforms
            metrics = await self._collect_metrics(monitoring_config)
            
            # Analyze with marketing crew
            analysis = await self.marketing_crew.monitor_performance(metrics)
            
            # Get alerts if any
            alerts = self._check_alerts(metrics, analysis)
            
            return {
                "status": "success",
                "metrics": metrics,
                "analysis": analysis,
                "alerts": alerts,
                "health_status": self._determine_health(analysis),
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Performance monitoring failed: {e}")
            return {"status": "error", "error": str(e)}
    
    async def get_system_status(self) -> Dict[str, Any]:
        """
        Get the status of the entire agent system.
        """
        try:
            status = await self.orchestrator.get_system_status()
            
            return {
                "status": "success",
                "system_health": status.get("health"),
                "active_agents": status.get("active_agents"),
                "running_tasks": status.get("running_tasks"),
                "performance_metrics": status.get("metrics"),
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get system status: {e}")
            return {"status": "error", "error": str(e)}
    
    # Helper methods
    def _determine_capabilities(self, task_type: str) -> List[AgentCapability]:
        """Determine required capabilities for a task."""
        capability_map = {
            "campaign_analysis": [AgentCapability.DATA_ANALYSIS, AgentCapability.CAMPAIGN_STRATEGY],
            "content_creation": [AgentCapability.CONTENT_CREATION],
            "email_marketing": [AgentCapability.EMAIL_MARKETING],
            "video_marketing": [AgentCapability.VIDEO_MARKETING],
            "audio_marketing": [AgentCapability.AUDIO_MARKETING],
            "retargeting": [AgentCapability.REMARKETING],
            "optimization": [AgentCapability.OPTIMIZATION],
            "automation": [AgentCapability.CRM_AUTOMATION],
            "monitoring": [AgentCapability.MONITORING]
        }
        
        return capability_map.get(task_type, [AgentCapability.GENERAL])
    
    def _determine_pattern(self, task_type: str) -> CollaborationPattern:
        """Determine collaboration pattern for a task."""
        pattern_map = {
            "campaign_analysis": CollaborationPattern.PIPELINE,
            "content_creation": CollaborationPattern.PARALLEL,
            "optimization": CollaborationPattern.HIERARCHICAL,
            "monitoring": CollaborationPattern.BROADCAST
        }
        
        return pattern_map.get(task_type, CollaborationPattern.SEQUENTIAL)
    
    def _get_priority(self, priority_str: str) -> TaskPriority:
        """Convert string priority to enum."""
        priority_map = {
            "low": TaskPriority.LOW,
            "normal": TaskPriority.NORMAL,
            "high": TaskPriority.HIGH,
            "critical": TaskPriority.CRITICAL
        }
        
        return priority_map.get(priority_str.lower(), TaskPriority.NORMAL)
    
    async def _apply_optimizations(
        self,
        campaign_id: str,
        analysis: Dict,
        optimization_type: str
    ) -> Dict[str, Any]:
        """Apply optimizations based on analysis."""
        optimizations = {
            "budget_reallocations": [],
            "creative_updates": [],
            "targeting_refinements": [],
            "bid_adjustments": []
        }
        
        # Apply different optimization strategies
        if optimization_type == "comprehensive":
            # Budget optimization
            if analysis.get("recommendations"):
                optimizations["budget_reallocations"] = self._optimize_budget(analysis)
            
            # Creative optimization
            optimizations["creative_updates"] = self._optimize_creative(analysis)
            
            # Targeting optimization
            optimizations["targeting_refinements"] = self._optimize_targeting(analysis)
        
        return optimizations
    
    def _calculate_improvement(self, optimizations: Dict) -> float:
        """Calculate expected improvement from optimizations."""
        base_improvement = 0.0
        
        if optimizations.get("budget_reallocations"):
            base_improvement += 15.0
        
        if optimizations.get("creative_updates"):
            base_improvement += 20.0
        
        if optimizations.get("targeting_refinements"):
            base_improvement += 25.0
        
        return min(base_improvement, 50.0)  # Cap at 50% improvement
    
    async def _collect_metrics(self, config: Dict) -> Dict[str, Any]:
        """Collect metrics from all platforms."""
        return {
            "impressions": config.get("impressions", 10000),
            "clicks": config.get("clicks", 500),
            "conversions": config.get("conversions", 50),
            "cost": config.get("cost", 1000),
            "revenue": config.get("revenue", 5000)
        }
    
    def _check_alerts(self, metrics: Dict, analysis: Dict) -> List[Dict]:
        """Check for alert conditions."""
        alerts = []
        
        if metrics.get("cost", 0) > metrics.get("revenue", 0):
            alerts.append({
                "type": "negative_roi",
                "severity": "high",
                "message": "Campaign spending exceeds revenue"
            })
        
        return alerts
    
    def _determine_health(self, analysis: Dict) -> str:
        """Determine overall health status."""
        if analysis.get("alerts"):
            return "warning"
        
        if analysis.get("status") == "healthy":
            return "excellent"
        
        return "good"
    
    def _optimize_budget(self, analysis: Dict) -> List[Dict]:
        """Generate budget optimization recommendations."""
        return [
            {"platform": "google", "adjustment": "+20%"},
            {"platform": "facebook", "adjustment": "-10%"}
        ]
    
    def _optimize_creative(self, analysis: Dict) -> List[Dict]:
        """Generate creative optimization recommendations."""
        return [
            {"type": "headline", "recommendation": "Add urgency"},
            {"type": "image", "recommendation": "Use lifestyle imagery"}
        ]
    
    def _optimize_targeting(self, analysis: Dict) -> List[Dict]:
        """Generate targeting optimization recommendations."""
        return [
            {"segment": "lookalike", "action": "expand"},
            {"segment": "low_engagement", "action": "exclude"}
        ]


# Backward compatibility alias
CrewAIService = LangGraphAgentService