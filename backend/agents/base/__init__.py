"""Base agents package for HODOS Marketing platform.

This package contains base classes and shared functionality for all marketing agents.
"""

from .base_analytics_agent import BaseAnalyticsAgent
from .base_automation_agent import BaseAutomationAgent
from .base_marketing_agent import BaseMarketingAgent
from .base_platform_agent import BasePlatformAgent

__all__ = [
    "BaseAnalyticsAgent",
    "BaseAutomationAgent",
    "BaseMarketingAgent",
    "BasePlatformAgent",
]
