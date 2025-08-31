"""
Simple Base Agent
A simple base class for agents that doesn't require external dependencies like LangGraph.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime, UTC

class SimpleBaseAgent:
    """Simple base class for all agents without external dependencies"""
    
    def __init__(self, name: str, **kwargs):
        self.name = name
        self.model = kwargs.get("model", "gpt-4")
        self.temperature = kwargs.get("temperature", 0.7)
        self.tools = []
        self.created_at = datetime.now(UTC).isoformat()
    
    def initialize_tools(self):
        """Initialize agent-specific tools - to be implemented by subclasses"""
        pass
    
    async def run(self, task: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Basic run method for agents"""
        return {
            "agent": self.name,
            "task": task,
            "context": context or {},
            "status": "completed",
            "timestamp": datetime.now(UTC).isoformat()
        }
    
    def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities"""
        return [tool.__name__ for tool in self.tools if hasattr(tool, '__name__')]


# For backward compatibility, alias as BaseAgent
BaseAgent = SimpleBaseAgent