"""Agent Registry - Central registration for all marketing agents.

This registry manages all 45+ AI agents and provides easy access for the orchestration system.
This file maintains backward compatibility while delegating to the new modular registry system.
"""

# Import everything from the new modular registry for backward compatibility
from .registry import (
    AgentCapability,
    AgentCategory,
    AgentRegistry,
    agent_registry,
    get_registry,
)

# Re-export the main classes and instances for backward compatibility
__all__ = [
    "AgentRegistry",
    "AgentCategory", 
    "AgentCapability",
    "agent_registry",
    "get_registry",
]