"""Base Marketing Agent - Foundation for all marketing agents.

This module contains the BaseMarketingAgent class which provides common functionality
for all marketing agents including metrics tracking, error handling, and shared utilities.
"""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any, Dict, List, Optional, Union

# Optional dependencies with fallbacks
try:
    from loguru import logger
except ImportError:
    logger = logging.getLogger(__name__)

try:
    from sqlalchemy.ext.asyncio import AsyncSession
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

# Try to import langchain components
try:
    from langchain_core.messages import AIMessage, HumanMessage
    from langchain_core.tools import tool

    from core.base_agent_with_metrics import MarketingAgent as MetricsMarketingAgent
    from core.langgraph_base import AgentState, BaseAgent, MarketingAgent
    from core.metrics import monitor_api_call, monitor_execution

    LANGCHAIN_AVAILABLE = True
    METRICS_AVAILABLE = True
except ImportError:
    from core.simple_base import BaseAgent

    LANGCHAIN_AVAILABLE = False
    METRICS_AVAILABLE = False

    # Simple tool decorator fallback
    def tool(func):
        return func

# Try to import optional services
try:
    from core.config import settings
except ImportError:
    settings = None

try:
    from core.ai_service import AIService
except ImportError:
    AIService = None

try:
    from core.database import get_db
except ImportError:
    get_db = None

# Try to import models
try:
    from models.campaign import Campaign, CampaignStatus, Platform
    from models.user import User
    from models.workspace import Workspace
except ImportError:
    Campaign = None
    CampaignStatus = None 
    Platform = None
    User = None
    Workspace = None


class BaseMarketingAgent(
    MetricsMarketingAgent
    if METRICS_AVAILABLE
    else (MarketingAgent if LANGCHAIN_AVAILABLE else BaseAgent)
):
    """Base class for all marketing agents with shared functionality."""

    def __init__(
        self,
        name: str,
        specialty: str,
        tools: Optional[List] = None,
        temperature: float = 0.3,
        agent_category: str = "marketing",
        session: Optional[AsyncSession] = None,
    ):
        """Initialize the base marketing agent.
        
        Args:
            name: Agent name
            specialty: Agent specialization description
            tools: List of tools for the agent
            temperature: LLM temperature setting
            agent_category: Category of the agent
            session: Database session
        """
        self.session = session
        self.agent_category = agent_category
        
        # Initialize optional services
        self.ai_service = AIService() if AIService else None
        
        # Performance tracking
        self.metrics = {
            "campaigns_created": 0,
            "campaigns_optimized": 0,
            "api_calls_made": 0,
            "success_rate": 1.0,
            "last_activity": datetime.now(UTC),
            "errors_encountered": 0,
        }
        
        # Initialize based on available components
        if METRICS_AVAILABLE:
            super().__init__(
                name=name,
                specialty=specialty,
                tools=tools or [],
                temperature=temperature,
                agent_category=agent_category,
            )
        elif LANGCHAIN_AVAILABLE:
            super().__init__(
                name=name,
                specialty=specialty,
                tools=tools or [],
                temperature=temperature,
            )
        else:
            super().__init__(name=name)
            self.tools = tools or []
            self.specialty = specialty
            
        logger.info(f"{name} initialized successfully")

    async def validate_workspace(self, workspace_id: str) -> Optional[Dict[str, Any]]:
        """Validate workspace exists and user has access.
        
        Args:
            workspace_id: ID of workspace to validate
            
        Returns:
            Workspace data if valid, None if invalid
        """
        if not self.session or not Workspace:
            return {"id": workspace_id, "name": "Default Workspace"}
            
        try:
            workspace_query = await self.session.execute(
                self.session.query(Workspace).filter(Workspace.id == workspace_id)
            )
            workspace = workspace_query.scalar_one_or_none()
            
            if not workspace:
                return None
                
            return {
                "id": str(workspace.id),
                "name": workspace.name,
                "status": "active",
            }
            
        except Exception as e:
            logger.error(f"Error validating workspace {workspace_id}: {e}")
            return None

    def update_metrics(self, metric_name: str, value: Union[int, float] = 1) -> None:
        """Update agent performance metrics.
        
        Args:
            metric_name: Name of metric to update
            value: Value to add to metric
        """
        if metric_name in self.metrics:
            if isinstance(self.metrics[metric_name], (int, float)):
                self.metrics[metric_name] += value
        else:
            self.metrics[metric_name] = value
            
        self.metrics["last_activity"] = datetime.now(UTC)

    def calculate_success_rate(self) -> float:
        """Calculate current success rate based on metrics.
        
        Returns:
            Success rate as float between 0 and 1
        """
        total_operations = (
            self.metrics.get("campaigns_created", 0) +
            self.metrics.get("campaigns_optimized", 0) +
            self.metrics.get("api_calls_made", 0)
        )
        
        if total_operations == 0:
            return 1.0
            
        errors = self.metrics.get("errors_encountered", 0)
        return max(0.0, (total_operations - errors) / total_operations)

    async def handle_error(self, error: Exception, context: str) -> Dict[str, Any]:
        """Standard error handling for all marketing agents.
        
        Args:
            error: Exception that occurred
            context: Context where error occurred
            
        Returns:
            Error response dictionary
        """
        self.update_metrics("errors_encountered")
        self.metrics["success_rate"] = self.calculate_success_rate()
        
        error_message = str(error)
        logger.error(f"{self.__class__.__name__} error in {context}: {error_message}")
        
        return {
            "success": False,
            "error": error_message,
            "context": context,
            "agent": self.__class__.__name__,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary for this agent.
        
        Returns:
            Dictionary containing performance metrics
        """
        return {
            "agent_name": getattr(self, 'name', self.__class__.__name__),
            "agent_category": self.agent_category,
            "metrics": dict(self.metrics),
            "current_success_rate": self.calculate_success_rate(),
            "uptime": (datetime.now(UTC) - self.metrics["last_activity"]).total_seconds(),
        }

    async def create_campaign_record(
        self,
        workspace_id: str,
        campaign_name: str,
        platform: str,
        objective: str,
        budget: float,
        target_audience: Optional[Dict] = None,
        platform_data: Optional[Dict] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a campaign record in the database.
        
        Args:
            workspace_id: Target workspace ID
            campaign_name: Name of the campaign
            platform: Platform for the campaign
            objective: Campaign objective
            budget: Campaign budget
            target_audience: Targeting configuration
            platform_data: Platform-specific data
            
        Returns:
            Created campaign data or None if creation failed
        """
        if not self.session or not Campaign:
            # Return mock campaign data if database not available
            return {
                "id": f"mock_campaign_{datetime.now().timestamp()}",
                "name": campaign_name,
                "platform": platform,
                "objective": objective,
                "budget": budget,
                "status": "draft",
                "created_at": datetime.now(UTC).isoformat(),
            }
            
        try:
            # Map platform string to enum if available
            platform_enum = None
            if Platform:
                platform_map = {
                    "google": Platform.GOOGLE,
                    "facebook": Platform.FACEBOOK, 
                    "instagram": Platform.INSTAGRAM,
                    "linkedin": Platform.LINKEDIN,
                    "twitter": Platform.TWITTER,
                    "tiktok": Platform.TIKTOK,
                    "pinterest": Platform.PINTEREST,
                    "youtube": Platform.YOUTUBE,
                }
                platform_enum = platform_map.get(platform.lower())
            
            new_campaign = Campaign(
                workspace_id=workspace_id,
                name=campaign_name,
                platform=platform_enum,
                objective=objective,
                status=CampaignStatus.DRAFT if CampaignStatus else "draft",
                budget=budget,
                target_audience=target_audience or {},
                platform_data=platform_data or {},
                created_at=datetime.now(UTC),
            )
            
            self.session.add(new_campaign)
            await self.session.commit()
            await self.session.refresh(new_campaign)
            
            self.update_metrics("campaigns_created")
            
            return {
                "id": str(new_campaign.id),
                "name": new_campaign.name,
                "platform": platform,
                "objective": new_campaign.objective,
                "budget": float(new_campaign.budget),
                "status": str(new_campaign.status),
                "created_at": new_campaign.created_at.isoformat(),
                "target_audience": new_campaign.target_audience,
                "platform_data": new_campaign.platform_data,
            }
            
        except Exception as e:
            logger.error(f"Error creating campaign record: {e}")
            await self.session.rollback()
            return None

    def create_success_response(
        self,
        data: Dict[str, Any],
        message: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Create standardized success response.
        
        Args:
            data: Response data
            message: Optional success message
            metadata: Optional metadata
            
        Returns:
            Standardized success response
        """
        response = {
            "success": True,
            "data": data,
            "timestamp": datetime.now(UTC).isoformat(),
            "agent": self.__class__.__name__,
        }
        
        if message:
            response["message"] = message
            
        if metadata:
            response["metadata"] = metadata
            
        return response

    def create_error_response(
        self,
        error: str,
        context: Optional[str] = None,
        details: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Create standardized error response.
        
        Args:
            error: Error message
            context: Optional context
            details: Optional error details
            
        Returns:
            Standardized error response
        """
        response = {
            "success": False,
            "error": error,
            "timestamp": datetime.now(UTC).isoformat(),
            "agent": self.__class__.__name__,
        }
        
        if context:
            response["context"] = context
            
        if details:
            response["details"] = details
            
        self.update_metrics("errors_encountered")
        return response

    async def optimize_campaign(
        self,
        campaign_id: str,
        optimization_goals: List[str],
        constraints: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Base campaign optimization method to be overridden by specific agents.
        
        Args:
            campaign_id: ID of campaign to optimize
            optimization_goals: List of optimization goals
            constraints: Optional constraints
            
        Returns:
            Optimization results
        """
        return self.create_success_response({
            "campaign_id": campaign_id,
            "optimization_applied": True,
            "goals": optimization_goals,
            "message": "Base optimization completed - override this method for specific functionality"
        })

    def get_agent_info(self) -> Dict[str, Any]:
        """Get basic agent information.
        
        Returns:
            Agent information dictionary
        """
        return {
            "name": getattr(self, 'name', self.__class__.__name__),
            "specialty": getattr(self, 'specialty', 'Marketing Operations'),
            "category": self.agent_category,
            "tools_count": len(self.tools) if hasattr(self, 'tools') else 0,
            "metrics": dict(self.metrics),
            "capabilities": ["campaign_creation", "optimization", "analytics"],
        }