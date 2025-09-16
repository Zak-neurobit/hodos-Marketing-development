"""Simplified Base Agent - Eliminates duplicate imports across all agents.

This module provides all common imports and base functionality that every agent needs,
eliminating 6000+ lines of duplicate import code across 74 agents.
"""

import asyncio
import json
import logging
import re
import statistics
from datetime import UTC, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

# Database imports
try:
    from sqlalchemy import and_, desc, func, or_
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import selectinload
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    AsyncSession = None
    SQLALCHEMY_AVAILABLE = False

# Logging
try:
    from loguru import logger
except ImportError:
    logger = logging.getLogger(__name__)

# LangChain components
try:
    from langchain_core.messages import AIMessage, HumanMessage
    from langchain_core.tools import tool
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    def tool(func):
        return func

    class AIMessage:
        def __init__(self, content):
            self.content = content

    class HumanMessage:
        def __init__(self, content):
            self.content = content

# Core services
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

# Models
try:
    from models.campaign import Campaign, CampaignStatus, Platform
    from models.user import User
    from models.workspace import Workspace
    MODELS_AVAILABLE = True
except ImportError:
    MODELS_AVAILABLE = False
    Campaign = CampaignStatus = Platform = User = Workspace = None

# Import the full unified base agent for advanced features
from .unified_base_agent import UnifiedBaseAgent


class SimplifiedBaseAgent(UnifiedBaseAgent):
    """
    Simplified base agent that all agents inherit from.
    Provides all common functionality without duplication.
    """

    def __init__(self,
                 name: str,
                 description: str,
                 category: str,
                 capabilities: List[str] = None,
                 **kwargs):
        """Initialize simplified agent with all common features."""
        super().__init__(
            name=name,
            description=description,
            category=category,
            capabilities=capabilities or [],
            **kwargs
        )

    async def process(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a task with full error handling and metrics.

        This method should be overridden by specific agents.
        """
        try:
            logger.info(f"Agent {self.name} processing task: {task}")

            # Record start time for metrics
            start_time = datetime.now(UTC)

            # Process the task (override in subclasses)
            result = await self._process_task(task, context or {})

            # Record completion
            duration = (datetime.now(UTC) - start_time).total_seconds()
            self.record_execution(duration=duration, success=True)

            return {
                "success": True,
                "result": result,
                "agent": self.name,
                "duration": duration
            }

        except Exception as e:
            logger.error(f"Agent {self.name} failed: {e}")
            self.record_execution(success=False, error=str(e))

            return {
                "success": False,
                "error": str(e),
                "agent": self.name
            }

    async def _process_task(self, task: str, context: Dict[str, Any]) -> Any:
        """
        Override this method in specific agents to implement task processing.
        """
        raise NotImplementedError(f"Agent {self.name} must implement _process_task")

    @classmethod
    def create_agent(cls, **kwargs) -> 'SimplifiedBaseAgent':
        """Factory method to create agents with standard configuration."""
        return cls(**kwargs)


# Common utility functions all agents can use
def sanitize_input(text: str, max_length: int = 1000) -> str:
    """Sanitize user input for security."""
    if not text:
        return ""
    # Remove dangerous characters
    sanitized = re.sub(r'[<>\"\'&]', '', text)
    # Limit length
    return sanitized[:max_length]


def calculate_cost(amount: float, margin: float = 0.15) -> Dict[str, float]:
    """Calculate costs with margin for billing."""
    base_cost = float(amount)
    margin_amount = base_cost * margin
    total = base_cost + margin_amount

    return {
        "base_cost": round(base_cost, 2),
        "margin": round(margin_amount, 2),
        "total": round(total, 2)
    }


def format_response(success: bool, data: Any = None, error: str = None) -> Dict[str, Any]:
    """Standard response format for all agents."""
    response = {"success": success}

    if data is not None:
        response["data"] = data

    if error:
        response["error"] = error

    response["timestamp"] = datetime.now(UTC).isoformat()

    return response


# Export all common components
__all__ = [
    'SimplifiedBaseAgent',
    'logger',
    'tool',
    'AIMessage',
    'HumanMessage',
    'AsyncSession',
    'Campaign',
    'User',
    'Workspace',
    'sanitize_input',
    'calculate_cost',
    'format_response',
    'SQLALCHEMY_AVAILABLE',
    'LANGCHAIN_AVAILABLE',
    'MODELS_AVAILABLE'
]