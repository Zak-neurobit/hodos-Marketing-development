"""
LangGraph Service (formerly CrewAI)
This file redirects to the new LangGraph implementation
Maintained for backward compatibility
"""

from backend.services.langgraph_service import LangGraphAgentService

# Backward compatibility - redirect everything to LangGraph
CrewAIService = LangGraphAgentService

__all__ = ['CrewAIService', 'LangGraphAgentService']

# Log deprecation warning
import logging
logger = logging.getLogger(__name__)
logger.warning(
    "CrewAIService is deprecated and redirects to LangGraphAgentService. "
    "Please update your imports to use 'from backend.services.langgraph_service import LangGraphAgentService'"
)