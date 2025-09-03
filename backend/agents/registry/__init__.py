"""Agent Registry - Central registration for all marketing agents.

This modular registry manages all 48+ AI agents and provides easy access 
for the orchestration system. The registry is organized into logical modules
for better maintainability and navigation.
"""

from typing import Any, Dict, Optional

from .analytics_agents import register_analytics_agents
from .automation_agents import register_automation_agents
from .marketing_agents import register_marketing_agents
from .platform_agents import register_platform_agents
from .specialized_agents import register_specialized_agents
from .types import (
    AgentCapability,
    AgentCategory,
    AgentDict,
    AgentMetadata,
    AsyncSession,
    BaseAgent,
)


class AgentRegistry:
    """Central registry for all marketing agents."""

    def __init__(self) -> None:
        """Initialize the agent registry."""
        self.agents: AgentDict = {}
        self._register_all_agents()

    def _register_all_agents(self) -> None:
        """Register all available agents from all modules."""
        # Register agents from all modules
        self.agents.update(register_platform_agents())
        self.agents.update(register_marketing_agents())
        self.agents.update(register_analytics_agents())
        self.agents.update(register_automation_agents())
        self.agents.update(register_specialized_agents())

    def get_agent(self, agent_id: str) -> Optional[AgentMetadata]:
        """Get agent metadata by ID."""
        return self.agents.get(agent_id)

    def get_agents_by_category(self, category: AgentCategory) -> AgentDict:
        """Get all agents in a category."""
        return {
            agent_id: agent_data
            for agent_id, agent_data in self.agents.items()
            if agent_data["category"] == category
        }

    def get_agents_by_capability(self, capability: AgentCapability) -> AgentDict:
        """Get all agents with a specific capability."""
        return {
            agent_id: agent_data
            for agent_id, agent_data in self.agents.items()
            if capability in agent_data["capabilities"]
        }

    def get_priority_agents(self, priority: int = 1) -> AgentDict:
        """Get agents by priority level."""
        return {
            agent_id: agent_data
            for agent_id, agent_data in self.agents.items()
            if agent_data["priority"] <= priority
        }

    async def load_agent(self, agent_id: str, session: AsyncSession) -> Optional[BaseAgent]:
        """Dynamically load an agent instance."""
        agent_data = self.get_agent(agent_id)
        if not agent_data:
            return None

        try:
            # Dynamic import
            module = __import__(f"agents.{agent_data['module']}", fromlist=[agent_data['class']])
            agent_class = getattr(module, agent_data['class'])

            # Create instance
            return agent_class(session)
        except Exception as e:
            print(f"Error loading agent {agent_id}: {e}")
            return None

    def get_all_agents(self) -> AgentDict:
        """Get all registered agents."""
        return self.agents

    def count_agents(self) -> int:
        """Get total number of registered agents."""
        return len(self.agents)

    def get_agent_stats(self) -> dict[str, Any]:
        """Get statistics about registered agents."""
        stats = {
            "total_agents": self.count_agents(),
            "by_category": {},
            "by_priority": {},
            "capabilities": {}
        }

        # Count by category
        for category in AgentCategory:
            agents = self.get_agents_by_category(category)
            stats["by_category"][category.value] = len(agents)

        # Count by priority
        for priority in range(1, 5):
            agents = self.get_priority_agents(priority)
            stats["by_priority"][f"priority_{priority}"] = len(agents)

        # Count by capability
        for capability in AgentCapability:
            agents = self.get_agents_by_capability(capability)
            stats["capabilities"][capability.value] = len(agents)

        return stats


# Global registry instance
agent_registry = AgentRegistry()


def get_registry() -> AgentRegistry:
    """Get the global agent registry."""
    return agent_registry


# Export main classes and functions for backward compatibility
__all__ = [
    "AgentRegistry",
    "AgentCategory",
    "AgentCapability",
    "agent_registry",
    "get_registry",
]