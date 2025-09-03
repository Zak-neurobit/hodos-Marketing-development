"""Agent Registry - Centralized Management System for HODOS Marketing Agents.

This module provides a comprehensive registry system for managing all marketing agents,
enabling dynamic discovery, routing, and orchestration of specialized agents.

Key Features:
- Dynamic agent registration and discovery
- Category-based agent organization
- Capability-based routing
- Performance monitoring and health checks
- Load balancing and failover
- Automated agent lifecycle management.
"""

import asyncio
import logging
import threading
from collections import defaultdict, deque
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Optional

from backend.agents.base.unified_base_agent import (
    AgentCapability,
    AgentCategory,
    PlatformType,
    UnifiedBaseAgent,
)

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


class RegistryStatus(Enum):
    """Registry operational status."""

    INITIALIZING = "initializing"
    ACTIVE = "active"
    MAINTENANCE = "maintenance"
    ERROR = "error"
    SHUTDOWN = "shutdown"


class AgentStatus(Enum):
    """Individual agent status in registry."""

    REGISTERED = "registered"
    ACTIVE = "active"
    BUSY = "busy"
    ERROR = "error"
    DEACTIVATED = "deactivated"


class LoadBalancingStrategy(Enum):
    """Load balancing strategies for agent selection."""

    ROUND_ROBIN = "round_robin"
    LEAST_BUSY = "least_busy"
    PERFORMANCE_BASED = "performance_based"
    RANDOM = "random"
    CAPABILITY_MATCH = "capability_match"


@dataclass
class AgentRecord:
    """Registry record for tracking agent metadata and performance."""

    agent: UnifiedBaseAgent
    status: AgentStatus = AgentStatus.REGISTERED
    registration_time: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_activity: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_health_check: datetime = field(default_factory=lambda: datetime.now(UTC))
    total_requests: int = 0
    active_requests: int = 0
    total_errors: int = 0
    avg_response_time: float = 0.0
    health_score: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.now(UTC)

    def start_request(self) -> None:
        """Track start of request processing."""
        self.active_requests += 1
        self.total_requests += 1
        self.update_activity()

    def end_request(self, success: bool = True, response_time: float = 0.0) -> None:
        """Track end of request processing."""
        self.active_requests = max(0, self.active_requests - 1)
        if not success:
            self.total_errors += 1

        # Update average response time with exponential moving average
        if self.avg_response_time == 0.0:
            self.avg_response_time = response_time
        else:
            self.avg_response_time = (self.avg_response_time * 0.8) + (
                response_time * 0.2
            )

        self.update_activity()
        self._calculate_health_score()

    def _calculate_health_score(self) -> None:
        """Calculate health score based on performance metrics."""
        if self.total_requests == 0:
            self.health_score = 1.0
            return

        # Base score from success rate
        success_rate = max(
            0.0,
            (self.total_requests - self.total_errors) / self.total_requests,
        )

        # Factor in response time (penalty for slow responses)
        response_penalty = min(1.0, self.avg_response_time / 10.0)  # 10s = max penalty

        # Factor in current load
        load_penalty = min(
            1.0,
            self.active_requests / 5.0,
        )  # 5 concurrent = max penalty

        # Calculate composite health score
        self.health_score = (
            success_rate * (1.0 - response_penalty * 0.3) * (1.0 - load_penalty * 0.2)
        )
        self.health_score = max(0.0, min(1.0, self.health_score))


class AgentRegistry:
    """Centralized registry for managing all HODOS Marketing agents."""

    _instance: Optional["AgentRegistry"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "AgentRegistry":
        """Singleton pattern implementation."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
            return cls._instance

    def __init__(self):
        """Initialize the agent registry."""
        if hasattr(self, "_initialized"):
            return

        self._initialized = True
        self.status = RegistryStatus.INITIALIZING

        # Core storage
        self._agents: dict[str, AgentRecord] = {}
        self._categories: dict[AgentCategory, set[str]] = defaultdict(set)
        self._capabilities: dict[AgentCapability, set[str]] = defaultdict(set)
        self._platforms: dict[PlatformType, set[str]] = defaultdict(set)

        # Load balancing
        self._load_balancing_strategy = LoadBalancingStrategy.PERFORMANCE_BASED
        self._round_robin_counters: dict[str, int] = defaultdict(int)

        # Health monitoring
        self._health_check_interval = 300  # 5 minutes
        self._health_check_task: asyncio.Task | None = None

        # Performance tracking
        self._request_history: deque = deque(maxlen=10000)
        self._registry_metrics = {
            "total_agents": 0,
            "active_agents": 0,
            "total_requests": 0,
            "total_errors": 0,
            "avg_response_time": 0.0,
            "last_health_check": datetime.now(UTC),
        }

        # Thread pool for async operations
        self._executor = ThreadPoolExecutor(
            max_workers=10,
            thread_name_prefix="agent-registry",
        )

        # Event hooks
        self._event_hooks: dict[str, list[Callable]] = defaultdict(list)

        self.status = RegistryStatus.ACTIVE
        logger.info("Agent registry initialized successfully")

    def register_agent(
        self,
        agent: UnifiedBaseAgent,
        metadata: dict[str, Any] | None = None,
        auto_activate: bool = True,
    ) -> bool:
        """Register an agent with the registry.

        Args:
            agent: Agent instance to register
            metadata: Additional metadata for the agent
            auto_activate: Whether to automatically activate the agent

        Returns:
            True if registration successful, False otherwise

        """
        if self.status not in [RegistryStatus.ACTIVE, RegistryStatus.INITIALIZING]:
            logger.error(f"Cannot register agent - registry status: {self.status}")
            return False

        agent_name = agent.name

        # Check for duplicate registration
        if agent_name in self._agents:
            logger.warning(f"Agent '{agent_name}' already registered - updating")
            self.unregister_agent(agent_name)

        try:
            # Create agent record
            record = AgentRecord(
                agent=agent,
                status=AgentStatus.ACTIVE if auto_activate else AgentStatus.REGISTERED,
                metadata=metadata or {},
            )

            # Store in main registry
            self._agents[agent_name] = record

            # Index by category
            self._categories[agent.category].add(agent_name)

            # Index by capabilities
            for capability in agent.capabilities:
                self._capabilities[capability].add(agent_name)

            # Index by platforms
            for platform in agent.platforms:
                self._platforms[platform].add(agent_name)

            # Update metrics
            self._registry_metrics["total_agents"] = len(self._agents)
            if auto_activate:
                self._registry_metrics["active_agents"] += 1

            # Trigger registration event
            self._trigger_event(
                "agent_registered",
                {
                    "agent_name": agent_name,
                    "category": agent.category.value,
                    "capabilities": [cap.value for cap in agent.capabilities],
                    "platforms": [plat.value for plat in agent.platforms],
                },
            )

            logger.info(
                f"Agent '{agent_name}' registered successfully - "
                f"Category: {agent.category.value}, "
                f"Capabilities: {len(agent.capabilities)}, "
                f"Status: {'Active' if auto_activate else 'Registered'}",
            )

            return True

        except Exception as e:
            logger.error(f"Failed to register agent '{agent_name}': {e}")
            return False

    def unregister_agent(self, agent_name: str) -> bool:
        """Unregister an agent from the registry.

        Args:
            agent_name: Name of agent to unregister

        Returns:
            True if unregistration successful, False otherwise

        """
        if agent_name not in self._agents:
            logger.warning(f"Agent '{agent_name}' not found for unregistration")
            return False

        try:
            record = self._agents[agent_name]
            agent = record.agent

            # Remove from indices
            self._categories[agent.category].discard(agent_name)

            for capability in agent.capabilities:
                self._capabilities[capability].discard(agent_name)

            for platform in agent.platforms:
                self._platforms[platform].discard(agent_name)

            # Remove from main registry
            del self._agents[agent_name]

            # Update metrics
            self._registry_metrics["total_agents"] = len(self._agents)
            if record.status == AgentStatus.ACTIVE:
                self._registry_metrics["active_agents"] = max(
                    0,
                    self._registry_metrics["active_agents"] - 1,
                )

            # Trigger unregistration event
            self._trigger_event(
                "agent_unregistered",
                {"agent_name": agent_name, "category": agent.category.value},
            )

            logger.info(f"Agent '{agent_name}' unregistered successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to unregister agent '{agent_name}': {e}")
            return False

    def get_agent(self, agent_name: str) -> UnifiedBaseAgent | None:
        """Get agent instance by name.

        Args:
            agent_name: Name of agent to retrieve

        Returns:
            Agent instance if found, None otherwise

        """
        record = self._agents.get(agent_name)
        return record.agent if record else None

    def get_agent_record(self, agent_name: str) -> AgentRecord | None:
        """Get full agent record by name.

        Args:
            agent_name: Name of agent to retrieve

        Returns:
            Agent record if found, None otherwise

        """
        return self._agents.get(agent_name)

    def find_agents_by_category(
        self,
        category: AgentCategory,
    ) -> list[UnifiedBaseAgent]:
        """Find all agents in a specific category.

        Args:
            category: Agent category to search for

        Returns:
            List of agents in the category

        """
        agent_names = self._categories.get(category, set())
        return [
            self._agents[name].agent for name in agent_names if name in self._agents
        ]

    def find_agents_by_capability(
        self,
        capability: AgentCapability,
    ) -> list[UnifiedBaseAgent]:
        """Find all agents with a specific capability.

        Args:
            capability: Capability to search for

        Returns:
            List of agents with the capability

        """
        agent_names = self._capabilities.get(capability, set())
        return [
            self._agents[name].agent for name in agent_names if name in self._agents
        ]

    def find_agents_by_platform(self, platform: PlatformType) -> list[UnifiedBaseAgent]:
        """Find all agents supporting a specific platform.

        Args:
            platform: Platform to search for

        Returns:
            List of agents supporting the platform

        """
        agent_names = self._platforms.get(platform, set())
        return [
            self._agents[name].agent for name in agent_names if name in self._agents
        ]

    def find_best_agent(
        self,
        category: AgentCategory | None = None,
        capabilities: list[AgentCapability] | None = None,
        platforms: list[PlatformType] | None = None,
        exclude_busy: bool = True,
        strategy: LoadBalancingStrategy | None = None,
    ) -> UnifiedBaseAgent | None:
        """Find the best agent matching the specified criteria.

        Args:
            category: Required agent category
            capabilities: Required capabilities
            platforms: Required platforms
            exclude_busy: Whether to exclude busy agents
            strategy: Load balancing strategy to use

        Returns:
            Best matching agent or None if no match found

        """
        candidates = self._find_candidate_agents(
            category,
            capabilities,
            platforms,
            exclude_busy,
        )

        if not candidates:
            return None

        strategy = strategy or self._load_balancing_strategy

        if strategy == LoadBalancingStrategy.PERFORMANCE_BASED:
            return self._select_by_performance(candidates)
        elif strategy == LoadBalancingStrategy.LEAST_BUSY:
            return self._select_least_busy(candidates)
        elif strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._select_round_robin(candidates)
        elif strategy == LoadBalancingStrategy.RANDOM:
            return self._select_random(candidates)
        else:
            return candidates[0].agent

    def _find_candidate_agents(
        self,
        category: AgentCategory | None,
        capabilities: list[AgentCapability] | None,
        platforms: list[PlatformType] | None,
        exclude_busy: bool,
    ) -> list[AgentRecord]:
        """Find candidate agents matching criteria."""
        candidates = []

        for record in self._agents.values():
            # Skip inactive agents
            if record.status not in [AgentStatus.ACTIVE, AgentStatus.REGISTERED]:
                continue

            # Skip busy agents if requested
            if exclude_busy and record.active_requests > 0:
                continue

            agent = record.agent

            # Check category match
            if category and agent.category != category:
                continue

            # Check capabilities match
            if capabilities:
                agent_caps = set(agent.capabilities)
                required_caps = set(capabilities)
                if not required_caps.issubset(agent_caps):
                    continue

            # Check platforms match
            if platforms:
                agent_platforms = set(agent.platforms)
                required_platforms = set(platforms)
                if not required_platforms.issubset(agent_platforms):
                    continue

            candidates.append(record)

        return candidates

    def _select_by_performance(self, candidates: list[AgentRecord]) -> UnifiedBaseAgent:
        """Select agent based on performance metrics."""
        best_record = max(
            candidates,
            key=lambda r: (r.health_score, -r.avg_response_time),
        )
        return best_record.agent

    def _select_least_busy(self, candidates: list[AgentRecord]) -> UnifiedBaseAgent:
        """Select least busy agent."""
        least_busy = min(candidates, key=lambda r: r.active_requests)
        return least_busy.agent

    def _select_round_robin(self, candidates: list[AgentRecord]) -> UnifiedBaseAgent:
        """Select agent using round-robin strategy."""
        if not candidates:
            return None

        # Use first agent's category for round-robin key
        category_key = candidates[0].agent.category.value
        counter = self._round_robin_counters[category_key]

        selected = candidates[counter % len(candidates)]
        self._round_robin_counters[category_key] = counter + 1

        return selected.agent

    def _select_random(self, candidates: list[AgentRecord]) -> UnifiedBaseAgent:
        """Select random agent."""
        import random

        return random.choice(candidates).agent

    async def execute_with_agent(
        self,
        task: str,
        context: dict[str, Any] | None = None,
        workspace_id: str | None = None,
        category: AgentCategory | None = None,
        capabilities: list[AgentCapability] | None = None,
        platforms: list[PlatformType] | None = None,
        agent_name: str | None = None,
        timeout: float = 300.0,
    ) -> dict[str, Any]:
        """Execute task with the best matching agent.

        Args:
            task: Task to execute
            context: Execution context
            workspace_id: Target workspace
            category: Required agent category
            capabilities: Required capabilities
            platforms: Required platforms
            agent_name: Specific agent name (overrides selection)
            timeout: Execution timeout

        Returns:
            Execution results

        """
        start_time = datetime.now(UTC)

        try:
            # Find or get specific agent
            if agent_name:
                agent = self.get_agent(agent_name)
                if not agent:
                    return {
                        "success": False,
                        "error": f"Agent '{agent_name}' not found",
                        "timestamp": start_time.isoformat(),
                    }
            else:
                agent = self.find_best_agent(category, capabilities, platforms)
                if not agent:
                    return {
                        "success": False,
                        "error": "No suitable agent found for task",
                        "criteria": {
                            "category": category.value if category else None,
                            "capabilities": [cap.value for cap in capabilities]
                            if capabilities
                            else None,
                            "platforms": [plat.value for plat in platforms]
                            if platforms
                            else None,
                        },
                        "timestamp": start_time.isoformat(),
                    }

            # Track request start
            record = self._agents[agent.name]
            record.start_request()

            # Execute with timeout
            try:
                result = await asyncio.wait_for(
                    agent.execute(task, context, workspace_id),
                    timeout=timeout,
                )

                # Track successful completion
                execution_time = (datetime.now(UTC) - start_time).total_seconds()
                record.end_request(
                    success=result.get("success", True),
                    response_time=execution_time,
                )

                # Add registry metadata
                result["registry_metadata"] = {
                    "selected_agent": agent.name,
                    "execution_time": execution_time,
                    "agent_health_score": record.health_score,
                    "selection_strategy": self._load_balancing_strategy.value,
                }

                return result

            except TimeoutError:
                record.end_request(success=False, response_time=timeout)
                return {
                    "success": False,
                    "error": f"Task execution timed out after {timeout}s",
                    "agent": agent.name,
                    "timestamp": start_time.isoformat(),
                }

        except Exception as e:
            logger.error(f"Agent execution failed: {e}")
            return {
                "success": False,
                "error": f"Execution failed: {e!s}",
                "timestamp": start_time.isoformat(),
            }

    def get_registry_status(self) -> dict[str, Any]:
        """Get comprehensive registry status and statistics."""
        active_agents = sum(
            1 for r in self._agents.values() if r.status == AgentStatus.ACTIVE
        )

        busy_agents = sum(1 for r in self._agents.values() if r.active_requests > 0)

        total_requests = sum(r.total_requests for r in self._agents.values())
        total_errors = sum(r.total_errors for r in self._agents.values())

        avg_health = (
            (sum(r.health_score for r in self._agents.values()) / len(self._agents))
            if self._agents
            else 0.0
        )

        return {
            "status": self.status.value,
            "agents": {
                "total": len(self._agents),
                "active": active_agents,
                "busy": busy_agents,
                "error": sum(
                    1 for r in self._agents.values() if r.status == AgentStatus.ERROR
                ),
            },
            "categories": {
                category.value: len(agents)
                for category, agents in self._categories.items()
            },
            "performance": {
                "total_requests": total_requests,
                "total_errors": total_errors,
                "success_rate": ((total_requests - total_errors) / total_requests)
                if total_requests > 0
                else 1.0,
                "average_health_score": avg_health,
            },
            "load_balancing_strategy": self._load_balancing_strategy.value,
            "uptime": (
                datetime.now(UTC)
                - min(r.registration_time for r in self._agents.values())
            ).total_seconds()
            if self._agents
            else 0.0,
        }

    def get_agent_status_summary(self) -> dict[str, dict[str, Any]]:
        """Get detailed status for all registered agents."""
        return {
            agent_name: {
                "status": record.status.value,
                "category": record.agent.category.value,
                "capabilities": [cap.value for cap in record.agent.capabilities],
                "platforms": [plat.value for plat in record.agent.platforms],
                "performance": {
                    "total_requests": record.total_requests,
                    "active_requests": record.active_requests,
                    "total_errors": record.total_errors,
                    "success_rate": (
                        (record.total_requests - record.total_errors)
                        / record.total_requests
                    )
                    if record.total_requests > 0
                    else 1.0,
                    "avg_response_time": record.avg_response_time,
                    "health_score": record.health_score,
                },
                "timestamps": {
                    "registered": record.registration_time.isoformat(),
                    "last_activity": record.last_activity.isoformat(),
                    "last_health_check": record.last_health_check.isoformat(),
                },
            }
            for agent_name, record in self._agents.items()
        }

    def _trigger_event(self, event_name: str, data: dict[str, Any]) -> None:
        """Trigger event hooks."""
        hooks = self._event_hooks.get(event_name, [])
        for hook in hooks:
            try:
                hook(data)
            except Exception as e:
                logger.error(f"Event hook failed for {event_name}: {e}")

    def add_event_hook(
        self,
        event_name: str,
        hook: Callable[[dict[str, Any]], None],
    ) -> None:
        """Add event hook for registry events."""
        self._event_hooks[event_name].append(hook)

    async def health_check_all_agents(self) -> dict[str, Any]:
        """Perform health checks on all registered agents."""
        results = {}

        for agent_name, record in self._agents.items():
            try:
                # Simple health check via agent info
                agent_info = record.agent.get_agent_info()

                # Update health check timestamp
                record.last_health_check = datetime.now(UTC)

                # Determine health status
                if agent_info["system_integration"]["llm_available"]:
                    record.status = AgentStatus.ACTIVE
                    health_status = "healthy"
                else:
                    record.status = AgentStatus.ERROR
                    health_status = "unhealthy"

                results[agent_name] = {
                    "status": health_status,
                    "health_score": record.health_score,
                    "last_activity": record.last_activity.isoformat(),
                    "active_requests": record.active_requests,
                }

            except Exception as e:
                record.status = AgentStatus.ERROR
                results[agent_name] = {
                    "status": "error",
                    "error": str(e),
                    "health_score": 0.0,
                }
                logger.error(f"Health check failed for agent '{agent_name}': {e}")

        return results

    def shutdown(self) -> None:
        """Shutdown the registry and cleanup resources."""
        self.status = RegistryStatus.SHUTDOWN

        # Cancel health check task
        if self._health_check_task and not self._health_check_task.done():
            self._health_check_task.cancel()

        # Shutdown thread pool
        self._executor.shutdown(wait=True)

        # Clear all data
        self._agents.clear()
        self._categories.clear()
        self._capabilities.clear()
        self._platforms.clear()

        logger.info("Agent registry shutdown completed")


# Global registry instance
_registry: AgentRegistry | None = None


def get_registry() -> AgentRegistry:
    """Get the global agent registry instance."""
    global _registry
    if _registry is None:
        _registry = AgentRegistry()
    return _registry


# Convenience functions for common operations
def register_agent(agent: UnifiedBaseAgent, **kwargs) -> bool:
    """Register agent with global registry."""
    return get_registry().register_agent(agent, **kwargs)


def find_agent(
    category: AgentCategory | None = None,
    capabilities: list[AgentCapability] | None = None,
    platforms: list[PlatformType] | None = None,
    **kwargs,
) -> UnifiedBaseAgent | None:
    """Find best agent matching criteria."""
    return get_registry().find_best_agent(category, capabilities, platforms, **kwargs)


async def execute_task(task: str, **kwargs) -> dict[str, Any]:
    """Execute task with best matching agent."""
    return await get_registry().execute_with_agent(task, **kwargs)
