"""Agent Registry Types and Enums.

Shared types, enums, and base classes for the agent registry system.
"""

from enum import Enum
from typing import Any, Dict, List, Optional

try:
    from sqlalchemy.ext.asyncio import AsyncSession
except ImportError:
    # Fallback for testing
    class AsyncSession:
        pass


try:
    from core.langgraph_base import BaseAgent, MarketingAgent
except ImportError:
    # Fallback for testing
    class BaseAgent:
        pass

    class MarketingAgent:
        def __init__(
            self,
            name: str,
            specialty: str,
            tools: List | None = None,
            temperature: float = 0.7,
            **kwargs,
        ):
            self.name = name
            self.specialty = specialty
            self.tools = tools or []
            self.temperature = temperature


class AgentCategory(Enum):
    """Agent categories for organization."""

    BRAND_STRATEGY = "brand_strategy"
    CAMPAIGN_MANAGEMENT = "campaign_management"
    PLATFORM_SPECIFIC = "platform_specific"
    ANALYTICS = "analytics"
    CONTENT = "content"
    OPTIMIZATION = "optimization"
    AUTOMATION = "automation"
    SPECIALIZED = "specialized"


class AgentCapability(Enum):
    """Agent capabilities."""

    LAW_FIRM_MARKETING = "law_firm_marketing"
    LUXURY_BRAND = "luxury_brand"
    BUDGET_OPTIMIZATION = "budget_optimization"
    MULTI_PLATFORM = "multi_platform"
    BRAND_FOUNDATION = "brand_foundation"
    CAMPAIGN_ORCHESTRATION = "campaign_orchestration"
    CONTENT_CREATION = "content_creation"
    PERFORMANCE_ANALYTICS = "performance_analytics"


# Type aliases for better readability
AgentMetadata = Dict[str, Any]
AgentDict = Dict[str, AgentMetadata]
