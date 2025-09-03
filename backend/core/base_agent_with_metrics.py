"""Enhanced Base Agent with Prometheus Metrics Integration.

Extends the existing LangGraph base agent with comprehensive metrics tracking
for all agent operations, API calls, and business metrics.
"""

import time
import asyncio
from typing import Dict, List, Any, Optional, TypedDict, Annotated
from contextlib import asynccontextmanager

from .langgraph_base import BaseAgent as OriginalBaseAgent, AgentState
from .metrics import (
    metrics_manager,
    monitor_execution,
    monitor_api_call,
    track_agent_memory,
    AGENT_INIT_TIME,
    AGENT_ERRORS
)
from ..agents.registry.types import AgentCategory

import logging

logger = logging.getLogger(__name__)


class MetricsAgent(OriginalBaseAgent):
    """Enhanced base agent with comprehensive metrics tracking."""
    
    def __init__(
        self,
        name: str,
        agent_category: Optional[str] = None,
        **kwargs
    ):
        """Initialize agent with metrics tracking.
        
        Args:
            name: Agent name
            agent_category: Agent category for metrics grouping
            **kwargs: Additional arguments for base agent
        """
        self.agent_category = agent_category or 'unknown'
        
        # Track initialization time
        start_time = time.time()
        
        try:
            # Initialize base agent
            super().__init__(name=name, **kwargs)
            
            # Register with metrics manager
            metrics_manager.register_agent(self.name, self.agent_category)
            
            init_duration = time.time() - start_time
            AGENT_INIT_TIME.labels(
                agent_name=self.name,
                agent_category=self.agent_category
            ).observe(init_duration)
            
            logger.info(f"Initialized agent {self.name} with metrics in {init_duration:.3f}s")
            
        except Exception as e:
            AGENT_ERRORS.labels(
                agent_name=name,
                error_type=type(e).__name__,
                severity='critical'
            ).inc()
            logger.error(f"Failed to initialize agent {name}: {e}")
            raise
    
    @monitor_execution("process_node")
    def process_node(self, state: AgentState) -> AgentState:
        """Process node with metrics tracking."""
        with track_agent_memory(self.name, self.agent_category):
            return super().process_node(state)
    
    @monitor_execution("execute_tools_node")
    def execute_tools_node(self, state: AgentState) -> AgentState:
        """Execute tools node with metrics tracking."""
        with track_agent_memory(self.name, self.agent_category):
            return super().execute_tools_node(state)
    
    @monitor_execution("synthesize_node")
    def synthesize_node(self, state: AgentState) -> AgentState:
        """Synthesize node with metrics tracking."""
        with track_agent_memory(self.name, self.agent_category):
            return super().synthesize_node(state)
    
    @monitor_execution("run")
    async def run(self, input_message: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Run agent with comprehensive metrics tracking."""
        try:
            with track_agent_memory(self.name, self.agent_category):
                return await super().run(input_message, context)
        except Exception as e:
            AGENT_ERRORS.labels(
                agent_name=self.name,
                error_type=type(e).__name__,
                severity='high'
            ).inc()
            raise
    
    def record_business_metric(self, metric_type: str, value: float, **labels):
        """Record business metrics for this agent.
        
        Args:
            metric_type: Type of metric (lead, conversion, revenue, roi)
            value: Metric value
            **labels: Additional labels for the metric
        """
        metrics_manager.record_business_metric(
            metric_type=metric_type,
            agent_name=self.name,
            value=value,
            labels=labels
        )
    
    def record_api_call_metric(self, api_provider: str, endpoint: str, 
                              duration: float, status_code: int):
        """Record API call metrics.
        
        Args:
            api_provider: API provider name
            endpoint: API endpoint
            duration: Call duration in seconds
            status_code: HTTP status code
        """
        metrics_manager.record_api_call(
            agent_name=self.name,
            api_provider=api_provider,
            endpoint=endpoint,
            duration=duration,
            status_code=status_code
        )


class MarketingAgent(MetricsAgent):
    """Specialized marketing agent with marketing-specific metrics."""
    
    def __init__(
        self,
        name: str,
        specialty: str,
        tools: Optional[List] = None,
        temperature: float = 0.7,
        agent_category: str = 'marketing',
        **kwargs,
    ):
        """Initialize marketing agent.
        
        Args:
            name: Agent name
            specialty: Marketing specialty
            tools: Available tools
            temperature: LLM temperature
            agent_category: Agent category
            **kwargs: Additional arguments
        """
        self.specialty = specialty
        super().__init__(
            name=name,
            agent_category=agent_category,
            tools=tools,
            temperature=temperature,
            **kwargs
        )
    
    def record_lead(self, campaign_type: str, platform: str, 
                   quality_score: str = 'medium', count: int = 1):
        """Record lead generation metrics.
        
        Args:
            campaign_type: Type of marketing campaign
            platform: Marketing platform
            quality_score: Lead quality (low, medium, high)
            count: Number of leads
        """
        self.record_business_metric(
            'lead',
            count,
            campaign_type=campaign_type,
            platform=platform,
            quality_score=quality_score
        )
    
    def record_conversion(self, conversion_type: str, platform: str,
                         value_tier: str = 'medium', count: int = 1):
        """Record conversion metrics.
        
        Args:
            conversion_type: Type of conversion
            platform: Marketing platform
            value_tier: Value tier (low, medium, high)
            count: Number of conversions
        """
        self.record_business_metric(
            'conversion',
            count,
            conversion_type=conversion_type,
            platform=platform,
            value_tier=value_tier
        )
    
    def record_revenue(self, campaign_type: str, platform: str, amount: float):
        """Record revenue metrics.
        
        Args:
            campaign_type: Type of marketing campaign
            platform: Marketing platform
            amount: Revenue amount in dollars
        """
        self.record_business_metric(
            'revenue',
            amount,
            campaign_type=campaign_type,
            platform=platform
        )
    
    def record_roi(self, campaign_type: str, platform: str, roi_percentage: float):
        """Record ROI metrics.
        
        Args:
            campaign_type: Type of marketing campaign
            platform: Marketing platform
            roi_percentage: ROI as percentage
        """
        self.record_business_metric(
            'roi',
            roi_percentage,
            campaign_type=campaign_type,
            platform=platform
        )
    
    @monitor_api_call('openai', 'chat_completions')
    async def call_openai_api(self, messages: List[Dict], **kwargs) -> Dict:
        """Make OpenAI API call with metrics tracking."""
        try:
            # This would be the actual OpenAI API call
            response = await self.model.ainvoke(messages, **kwargs)
            return {"response": response, "status": "success"}
        except Exception as e:
            logger.error(f"OpenAI API call failed for {self.name}: {e}")
            raise
    
    @monitor_api_call('facebook', 'ads_api')
    async def call_facebook_api(self, endpoint: str, **kwargs) -> Dict:
        """Make Facebook API call with metrics tracking."""
        # Placeholder for Facebook API integration
        await asyncio.sleep(0.1)  # Simulate API call
        return {"status": "success", "endpoint": endpoint}
    
    @monitor_api_call('google', 'ads_api')
    async def call_google_ads_api(self, endpoint: str, **kwargs) -> Dict:
        """Make Google Ads API call with metrics tracking."""
        # Placeholder for Google Ads API integration
        await asyncio.sleep(0.1)  # Simulate API call
        return {"status": "success", "endpoint": endpoint}


class PlatformAgent(MetricsAgent):
    """Specialized platform agent for social media, email, etc."""
    
    def __init__(
        self,
        name: str,
        platform: str,
        agent_category: str = 'platform_specific',
        **kwargs,
    ):
        """Initialize platform agent.
        
        Args:
            name: Agent name
            platform: Target platform
            agent_category: Agent category
            **kwargs: Additional arguments
        """
        self.platform = platform
        super().__init__(
            name=name,
            agent_category=agent_category,
            **kwargs
        )
    
    def record_engagement(self, engagement_type: str, content_type: str, count: int = 1):
        """Record social media engagement metrics.
        
        Args:
            engagement_type: Type of engagement (like, share, comment, etc.)
            content_type: Type of content (post, video, story, etc.)
            count: Number of engagements
        """
        from .metrics import SOCIAL_MEDIA_ENGAGEMENT
        
        SOCIAL_MEDIA_ENGAGEMENT.labels(
            agent_name=self.name,
            platform=self.platform,
            engagement_type=engagement_type,
            content_type=content_type
        ).inc(count)
    
    def record_email_action(self, action_type: str, campaign_type: str, count: int = 1):
        """Record email marketing actions.
        
        Args:
            action_type: Type of action (sent, opened, clicked, etc.)
            campaign_type: Type of email campaign
            count: Number of actions
        """
        from .metrics import EMAIL_METRICS
        
        EMAIL_METRICS.labels(
            agent_name=self.name,
            action_type=action_type,
            campaign_type=campaign_type
        ).inc(count)


class AnalyticsAgent(MetricsAgent):
    """Specialized analytics agent for data processing and insights."""
    
    def __init__(
        self,
        name: str,
        analytics_type: str,
        agent_category: str = 'analytics',
        **kwargs,
    ):
        """Initialize analytics agent.
        
        Args:
            name: Agent name
            analytics_type: Type of analytics (performance, attribution, etc.)
            agent_category: Agent category
            **kwargs: Additional arguments
        """
        self.analytics_type = analytics_type
        super().__init__(
            name=name,
            agent_category=agent_category,
            **kwargs
        )
    
    def record_data_processing(self, data_size_bytes: int, processing_time: float):
        """Record data processing metrics.
        
        Args:
            data_size_bytes: Size of processed data in bytes
            processing_time: Processing time in seconds
        """
        from .metrics import AGENT_EXECUTION_TIME
        
        AGENT_EXECUTION_TIME.labels(
            agent_name=self.name,
            method_name='data_processing',
            agent_category=self.agent_category
        ).observe(processing_time)
        
        logger.info(
            f"Agent {self.name} processed {data_size_bytes} bytes in {processing_time:.3f}s"
        )


class AutomationAgent(MetricsAgent):
    """Specialized automation agent for workflow execution."""
    
    def __init__(
        self,
        name: str,
        automation_type: str,
        agent_category: str = 'automation',
        **kwargs,
    ):
        """Initialize automation agent.
        
        Args:
            name: Agent name
            automation_type: Type of automation
            agent_category: Agent category
            **kwargs: Additional arguments
        """
        self.automation_type = automation_type
        super().__init__(
            name=name,
            agent_category=agent_category,
            **kwargs
        )
    
    def record_workflow_execution(self, workflow_id: str, success: bool, duration: float):
        """Record workflow execution metrics.
        
        Args:
            workflow_id: Workflow identifier
            success: Whether execution was successful
            duration: Execution duration in seconds
        """
        status = 'success' if success else 'failed'
        
        metrics_manager.record_execution(
            agent_name=self.name,
            method_name=f'workflow_{workflow_id}',
            duration=duration,
            status=status
        )


# Utility functions for agent creation with automatic category detection
def create_agent_with_metrics(agent_type: str, name: str, **kwargs) -> MetricsAgent:
    """Create an agent with appropriate metrics tracking based on type.
    
    Args:
        agent_type: Type of agent (marketing, platform, analytics, automation)
        name: Agent name
        **kwargs: Additional agent arguments
        
    Returns:
        Configured agent with metrics
    """
    agent_classes = {
        'marketing': MarketingAgent,
        'platform': PlatformAgent,
        'analytics': AnalyticsAgent,
        'automation': AutomationAgent,
    }
    
    agent_class = agent_classes.get(agent_type, MetricsAgent)
    return agent_class(name=name, **kwargs)


def get_agent_category_from_name(agent_name: str) -> str:
    """Determine agent category from agent name.
    
    Args:
        agent_name: Name of the agent
        
    Returns:
        Agent category
    """
    name_lower = agent_name.lower()
    
    if any(keyword in name_lower for keyword in ['facebook', 'google', 'instagram', 'linkedin', 'twitter', 'tiktok', 'youtube', 'pinterest']):
        return 'platform_specific'
    elif any(keyword in name_lower for keyword in ['analytics', 'performance', 'attribution', 'conversion']):
        return 'analytics'
    elif any(keyword in name_lower for keyword in ['automation', 'ghl', 'n8n', 'workflow']):
        return 'automation'
    elif any(keyword in name_lower for keyword in ['content', 'copy', 'blog', 'video', 'email']):
        return 'content'
    elif any(keyword in name_lower for keyword in ['seo', 'budget', 'roi', 'optimizer']):
        return 'optimization'
    elif any(keyword in name_lower for keyword in ['campaign', 'strategy', 'marketing']):
        return 'campaign_management'
    elif any(keyword in name_lower for keyword in ['brand', 'foundation']):
        return 'brand_strategy'
    else:
        return 'specialized'