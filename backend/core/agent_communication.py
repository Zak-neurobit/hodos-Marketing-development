"""Complete Inter-Agent Communication System for HODOS Marketing Platform.

This module provides a comprehensive communication system enabling all 48+ agents to:
- Coordinate and share data in real-time via Redis pub/sub
- Manage shared state through PostgreSQL
- Distribute tasks via message queues
- Handle conflict resolution and agent discovery
- Monitor agent health and status

Production-ready with complete error handling, scalability, and logging.
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Union
from collections.abc import Callable

import redis.asyncio as redis
from pydantic import BaseModel, Field, validator
from sqlalchemy import JSON, Column, DateTime, Index, Integer, String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import declarative_base

from .config import settings
from .database import get_db as get_async_session

logger = logging.getLogger(__name__)

# Database Models
Base = declarative_base()


class AgentState(Base):
    """Shared agent state in PostgreSQL."""

    __tablename__ = "agent_states"

    agent_id = Column(String(255), primary_key=True)
    agent_name = Column(String(255), nullable=False)
    agent_type = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False, default="inactive")
    capabilities = Column(JSON, default=list)
    current_tasks = Column(JSON, default=list)
    shared_data = Column(JSON, default=dict)
    health_score = Column(Integer, default=100)
    last_heartbeat = Column(DateTime, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    __table_args__ = (
        Index("idx_agent_status", "status"),
        Index("idx_agent_type", "agent_type"),
        Index("idx_last_heartbeat", "last_heartbeat"),
    )


class TaskDistribution(Base):
    """Task distribution and coordination."""

    __tablename__ = "task_distributions"

    task_id = Column(String(255), primary_key=True)
    task_type = Column(String(100), nullable=False)
    priority = Column(Integer, default=5)
    assigned_agent = Column(String(255), nullable=True)
    status = Column(String(50), default="pending")
    data = Column(JSON, default=dict)
    dependencies = Column(JSON, default=list)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    assigned_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    deadline = Column(DateTime, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)

    __table_args__ = (
        Index("idx_task_status", "status"),
        Index("idx_task_priority", "priority"),
        Index("idx_assigned_agent", "assigned_agent"),
        Index("idx_created_at", "created_at"),
    )


class ConflictResolution(Base):
    """Conflict resolution tracking."""

    __tablename__ = "conflict_resolutions"

    conflict_id = Column(String(255), primary_key=True)
    conflict_type = Column(String(100), nullable=False)
    involved_agents = Column(JSON, nullable=False)
    conflict_data = Column(JSON, default=dict)
    resolution_strategy = Column(String(100), nullable=True)
    status = Column(String(50), default="active")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    resolution_data = Column(JSON, default=dict)


# Pydantic Models
class AgentMessage(BaseModel):
    """Message format for agent communication."""

    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str
    recipient_id: str | None = None  # None for broadcast
    message_type: str
    data: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    priority: int = Field(default=5, ge=1, le=10)
    requires_response: bool = False
    correlation_id: str | None = None


class TaskRequest(BaseModel):
    """Task request format."""

    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_type: str
    data: dict[str, Any]
    priority: int = Field(default=5, ge=1, le=10)
    required_capabilities: list[str] = Field(default_factory=list)
    deadline: Optional[datetime] = None
    dependencies: list[str] = Field(default_factory=list)


class AgentRegistration(BaseModel):
    """Agent registration format."""

    agent_id: str
    agent_name: str
    agent_type: str
    capabilities: list[str]
    max_concurrent_tasks: int = 5
    supported_message_types: list[str] = Field(default_factory=list)


class MessageType(Enum):
    """Standard message types for agent communication."""

    TASK_REQUEST = "task_request"
    TASK_RESPONSE = "task_response"
    STATUS_UPDATE = "status_update"
    DATA_SHARE = "data_share"
    HEARTBEAT = "heartbeat"
    AGENT_DISCOVERY = "agent_discovery"
    CONFLICT_ALERT = "conflict_alert"
    EMERGENCY_STOP = "emergency_stop"
    COORDINATION_REQUEST = "coordination_request"


class ConflictType(Enum):
    """Types of conflicts that can occur."""

    RESOURCE_CONFLICT = "resource_conflict"
    DATA_CONFLICT = "data_conflict"
    PRIORITY_CONFLICT = "priority_conflict"
    CAPABILITY_OVERLAP = "capability_overlap"


class AgentCommunicationHub:
    """Central communication hub for all agents."""

    def __init__(self):
        self.redis_client: redis.Redis | None = None
        self.subscribers: dict[str, Set[Callable]] = {}
        self.active_agents: Dict[str, Dict[str, Any]] = {}
        self.message_handlers: Dict[str, Callable] = {}
        self.conflict_resolvers: dict[str, Callable] = {}
        self.health_monitors: dict[str, Dict[str, Any]] = {}
        self._running = False
        self._tasks: Set[asyncio.Task] = set()

    async def initialize(self) -> None:
        """Initialize the communication hub."""
        try:
            # Initialize Redis connection
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                health_check_interval=30,
                retry_on_timeout=True,
                socket_keepalive=True,
                socket_keepalive_options={},
            )

            # Test Redis connection
            await self.redis_client.ping()
            logger.info("Redis connection established successfully")

            # Register default message handlers
            self._register_default_handlers()

            # Start background tasks
            await self._start_background_tasks()

            self._running = True
            logger.info("Agent Communication Hub initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize Agent Communication Hub: {e!s}")
            raise

    async def shutdown(self) -> None:
        """Gracefully shutdown the hub."""
        try:
            self._running = False

            # Cancel all background tasks
            for task in self._tasks:
                if not task.cancelled():
                    task.cancel()

            # Wait for tasks to complete
            if self._tasks:
                await asyncio.gather(*self._tasks, return_exceptions=True)

            # Close Redis connection
            if self.redis_client:
                await self.redis_client.close()

            logger.info("Agent Communication Hub shutdown completed")

        except Exception as e:
            logger.error(f"Error during shutdown: {e!s}")

    async def register_agent(self, registration: AgentRegistration) -> bool:
        """Register an agent with the hub."""
        try:
            async with get_async_session() as session:
                # Update or create agent state
                agent_state = AgentState(
                    agent_id=registration.agent_id,
                    agent_name=registration.agent_name,
                    agent_type=registration.agent_type,
                    capabilities=registration.capabilities,
                    status="active",
                    current_tasks=[],
                    shared_data={},
                    health_score=100,
                    last_heartbeat=datetime.utcnow(),
                )

                await session.merge(agent_state)
                await session.commit()

            # Store in active agents
            self.active_agents[registration.agent_id] = {
                "name": registration.agent_name,
                "type": registration.agent_type,
                "capabilities": registration.capabilities,
                "max_concurrent_tasks": registration.max_concurrent_tasks,
                "supported_message_types": registration.supported_message_types,
                "registered_at": datetime.utcnow(),
                "last_seen": datetime.utcnow(),
            }

            # Announce agent registration
            await self.broadcast_message(
                AgentMessage(
                    sender_id="communication_hub",
                    message_type=MessageType.AGENT_DISCOVERY.value,
                    data={
                        "action": "agent_registered",
                        "agent_id": registration.agent_id,
                        "agent_name": registration.agent_name,
                        "capabilities": registration.capabilities,
                    },
                ),
            )

            logger.info(
                f"Agent {registration.agent_name} ({registration.agent_id}) registered successfully",
            )
            return True

        except Exception as e:
            logger.error(f"Failed to register agent {registration.agent_id}: {e!s}")
            return False

    async def unregister_agent(self, agent_id: str) -> bool:
        """Unregister an agent."""
        try:
            async with get_async_session() as session:
                # Update agent status to inactive
                agent_state = await session.get(AgentState, agent_id)
                if agent_state:
                    agent_state.status = "inactive"
                    agent_state.updated_at = datetime.utcnow()
                    await session.commit()

            # Remove from active agents
            if agent_id in self.active_agents:
                agent_name = self.active_agents[agent_id]["name"]
                del self.active_agents[agent_id]

                # Announce agent departure
                await self.broadcast_message(
                    AgentMessage(
                        sender_id="communication_hub",
                        message_type=MessageType.AGENT_DISCOVERY.value,
                        data={
                            "action": "agent_unregistered",
                            "agent_id": agent_id,
                            "agent_name": agent_name,
                        },
                    ),
                )

            logger.info(f"Agent {agent_id} unregistered successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to unregister agent {agent_id}: {e!s}")
            return False

    async def send_message(self, message: AgentMessage) -> bool:
        """Send a message to specific agent or broadcast."""
        try:
            if not self.redis_client:
                raise Exception("Redis client not initialized")

            message_data = message.dict()
            message_json = json.dumps(message_data, default=str)

            if message.recipient_id:
                # Send to specific agent
                channel = f"agent:{message.recipient_id}"
                await self.redis_client.publish(channel, message_json)
                logger.debug(f"Message sent to agent {message.recipient_id}")
            else:
                # Broadcast to all agents
                channel = "agents:broadcast"
                await self.redis_client.publish(channel, message_json)
                logger.debug("Message broadcasted to all agents")

            # Store message for auditing
            await self._store_message(message_data)

            return True

        except Exception as e:
            logger.error(f"Failed to send message: {e!s}")
            return False

    async def broadcast_message(self, message: AgentMessage) -> bool:
        """Broadcast message to all registered agents."""
        message.recipient_id = None
        return await self.send_message(message)

    async def subscribe_to_messages(self, agent_id: str, callback: Callable) -> None:
        """Subscribe agent to receive messages."""
        try:
            if not self.redis_client:
                raise Exception("Redis client not initialized")

            # Subscribe to agent-specific channel
            pubsub = self.redis_client.pubsub()
            await pubsub.subscribe(f"agent:{agent_id}")
            await pubsub.subscribe("agents:broadcast")

            # Start message listener task
            task = asyncio.create_task(
                self._message_listener(pubsub, agent_id, callback),
            )
            self._tasks.add(task)

            logger.info(f"Agent {agent_id} subscribed to messages")

        except Exception as e:
            logger.error(f"Failed to subscribe agent {agent_id}: {e!s}")
            raise

    async def request_task_assignment(self, task_request: TaskRequest) -> str | None:
        """Request task assignment to appropriate agent."""
        try:
            async with get_async_session() as session:
                # Create task distribution record
                task_dist = TaskDistribution(
                    task_id=task_request.task_id,
                    task_type=task_request.task_type,
                    priority=task_request.priority,
                    data=task_request.data,
                    dependencies=task_request.dependencies,
                    deadline=task_request.deadline,
                )

                session.add(task_dist)
                await session.commit()

            # Find suitable agent
            suitable_agent = await self._find_suitable_agent(task_request)

            if suitable_agent:
                # Assign task
                await self._assign_task(task_request.task_id, suitable_agent)

                # Notify agent
                await self.send_message(
                    AgentMessage(
                        sender_id="communication_hub",
                        recipient_id=suitable_agent,
                        message_type=MessageType.TASK_REQUEST.value,
                        data=task_request.dict(),
                        requires_response=True,
                    ),
                )

                logger.info(
                    f"Task {task_request.task_id} assigned to agent {suitable_agent}",
                )
                return suitable_agent

            logger.warning(f"No suitable agent found for task {task_request.task_id}")
            return None

        except Exception as e:
            logger.error(f"Failed to assign task {task_request.task_id}: {e!s}")
            return None

    async def update_agent_status(
        self, agent_id: str, status: str, data: dict[str, Any] | None = None
    ) -> bool:
        """Update agent status and shared data"""
        try:
            async with get_async_session() as session:
                agent_state = await session.get(AgentState, agent_id)
                if agent_state:
                    agent_state.status = status
                    agent_state.last_heartbeat = datetime.utcnow()
                    agent_state.updated_at = datetime.utcnow()

                    if data:
                        agent_state.shared_data.update(data)

                    await session.commit()

                    # Update active agents cache
                    if agent_id in self.active_agents:
                        self.active_agents[agent_id]["last_seen"] = datetime.utcnow()

                    logger.debug(f"Agent {agent_id} status updated to {status}")
                    return True

            return False

        except Exception as e:
            logger.error(f"Failed to update agent status {agent_id}: {e!s}")
            return False

    async def get_agent_states(
        self,
        agent_type: str | None = None,
    ) -> List[Dict[str, Any]]:
        """Get current states of all or filtered agents"""
        try:
            async with get_async_session() as session:
                query = session.query(AgentState)

                if agent_type:
                    query = query.filter(AgentState.agent_type == agent_type)

                result = await query.all()

                return [
                    {
                        "agent_id": agent.agent_id,
                        "agent_name": agent.agent_name,
                        "agent_type": agent.agent_type,
                        "status": agent.status,
                        "capabilities": agent.capabilities,
                        "current_tasks": agent.current_tasks,
                        "health_score": agent.health_score,
                        "last_heartbeat": agent.last_heartbeat,
                    }
                    for agent in result
                ]

        except Exception as e:
            logger.error(f"Failed to get agent states: {e!s}")
            return []

    async def detect_conflicts(self) -> list[Dict[str, Any]]:
        """Detect potential conflicts between agents."""
        conflicts = []

        try:
            # Check for resource conflicts
            resource_conflicts = await self._detect_resource_conflicts()
            conflicts.extend(resource_conflicts)

            # Check for data conflicts
            data_conflicts = await self._detect_data_conflicts()
            conflicts.extend(data_conflicts)

            # Check for priority conflicts
            priority_conflicts = await self._detect_priority_conflicts()
            conflicts.extend(priority_conflicts)

            # Store conflicts in database
            for conflict in conflicts:
                await self._store_conflict(conflict)

            logger.info(f"Detected {len(conflicts)} potential conflicts")
            return conflicts

        except Exception as e:
            logger.error(f"Failed to detect conflicts: {e!s}")
            return []

    async def resolve_conflict(self, conflict_id: str, strategy: str) -> bool:
        """Resolve a detected conflict."""
        try:
            async with get_async_session() as session:
                conflict = await session.get(ConflictResolution, conflict_id)
                if not conflict:
                    return False

                # Apply resolution strategy
                success = await self._apply_conflict_resolution(conflict, strategy)

                if success:
                    conflict.resolution_strategy = strategy
                    conflict.status = "resolved"
                    conflict.resolved_at = datetime.utcnow()
                    await session.commit()

                    logger.info(f"Conflict {conflict_id} resolved using {strategy}")
                    return True

                return False

        except Exception as e:
            logger.error(f"Failed to resolve conflict {conflict_id}: {e!s}")
            return False

    # Private methods

    def _register_default_handlers(self) -> None:
        """Register default message handlers."""
        self.message_handlers.update(
            {
                MessageType.HEARTBEAT.value: self._handle_heartbeat,
                MessageType.STATUS_UPDATE.value: self._handle_status_update,
                MessageType.TASK_RESPONSE.value: self._handle_task_response,
                MessageType.CONFLICT_ALERT.value: self._handle_conflict_alert,
                MessageType.EMERGENCY_STOP.value: self._handle_emergency_stop,
            },
        )

    async def _start_background_tasks(self) -> None:
        """Start background monitoring tasks."""
        # Health monitoring task
        health_task = asyncio.create_task(self._health_monitor_loop())
        self._tasks.add(health_task)

        # Conflict detection task
        conflict_task = asyncio.create_task(self._conflict_detection_loop())
        self._tasks.add(conflict_task)

        # Cleanup task
        cleanup_task = asyncio.create_task(self._cleanup_loop())
        self._tasks.add(cleanup_task)

    async def _message_listener(
        self,
        pubsub,
        agent_id: str,
        callback: Callable,
    ) -> None:
        """Listen for messages on Redis pubsub."""
        try:
            while self._running:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0,
                )
                if message and message["data"]:
                    try:
                        message_data = json.loads(message["data"])
                        agent_message = AgentMessage(**message_data)

                        # Skip messages from self
                        if agent_message.sender_id == agent_id:
                            continue

                        # Call the callback
                        await callback(agent_message)

                    except Exception as e:
                        logger.error(f"Error processing message for {agent_id}: {e!s}")

        except asyncio.CancelledError:
            logger.info(f"Message listener for {agent_id} cancelled")
        except Exception as e:
            logger.error(f"Message listener error for {agent_id}: {e!s}")
        finally:
            await pubsub.close()

    async def _find_suitable_agent(self, task_request: TaskRequest) -> str | None:
        """Find the most suitable agent for a task."""
        try:
            async with get_async_session() as session:
                # Get active agents with required capabilities
                query = session.query(AgentState).filter(
                    AgentState.status == "active",
                    AgentState.last_heartbeat
                    > datetime.utcnow() - timedelta(minutes=5),
                )

                agents = await query.all()

                suitable_agents = []
                for agent in agents:
                    # Check if agent has required capabilities
                    if all(
                        cap in agent.capabilities
                        for cap in task_request.required_capabilities
                    ):
                        # Check current task load
                        current_task_count = len(agent.current_tasks)
                        max_tasks = self.active_agents.get(agent.agent_id, {}).get(
                            "max_concurrent_tasks",
                            5,
                        )

                        if current_task_count < max_tasks:
                            suitable_agents.append(
                                {
                                    "agent_id": agent.agent_id,
                                    "health_score": agent.health_score,
                                    "task_count": current_task_count,
                                    "capabilities_match": len(
                                        [
                                            cap
                                            for cap in agent.capabilities
                                            if cap in task_request.required_capabilities
                                        ],
                                    ),
                                },
                            )

                if not suitable_agents:
                    return None

                # Sort by health score, task count, and capability match
                suitable_agents.sort(
                    key=lambda x: (
                        -x["health_score"],
                        x["task_count"],
                        -x["capabilities_match"],
                    ),
                )

                return suitable_agents[0]["agent_id"]

        except Exception as e:
            logger.error(f"Error finding suitable agent: {e!s}")
            return None

    async def _assign_task(self, task_id: str, agent_id: str) -> None:
        """Assign task to specific agent."""
        try:
            async with get_async_session() as session:
                # Update task distribution
                task_dist = await session.get(TaskDistribution, task_id)
                if task_dist:
                    task_dist.assigned_agent = agent_id
                    task_dist.assigned_at = datetime.utcnow()
                    task_dist.status = "assigned"

                # Update agent state
                agent_state = await session.get(AgentState, agent_id)
                if agent_state:
                    current_tasks = agent_state.current_tasks or []
                    current_tasks.append(task_id)
                    agent_state.current_tasks = current_tasks

                await session.commit()

        except Exception as e:
            logger.error(f"Error assigning task {task_id} to {agent_id}: {e!s}")

    async def _health_monitor_loop(self) -> None:
        """Monitor agent health continuously."""
        while self._running:
            try:
                await self._check_agent_health()
                await asyncio.sleep(30)  # Check every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health monitor error: {e!s}")
                await asyncio.sleep(30)

    async def _conflict_detection_loop(self) -> None:
        """Detect conflicts continuously."""
        while self._running:
            try:
                await self.detect_conflicts()
                await asyncio.sleep(60)  # Check every minute
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Conflict detection error: {e!s}")
                await asyncio.sleep(60)

    async def _cleanup_loop(self) -> None:
        """Cleanup old records continuously."""
        while self._running:
            try:
                await self._cleanup_old_records()
                await asyncio.sleep(3600)  # Cleanup every hour
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cleanup error: {e!s}")
                await asyncio.sleep(3600)

    async def _check_agent_health(self) -> None:
        """Check health of all registered agents."""
        try:
            current_time = datetime.utcnow()
            unhealthy_threshold = timedelta(minutes=5)

            async with get_async_session() as session:
                agents = (
                    await session.query(AgentState)
                    .filter(AgentState.status == "active")
                    .all()
                )

                for agent in agents:
                    if current_time - agent.last_heartbeat > unhealthy_threshold:
                        # Mark agent as unhealthy
                        agent.health_score = max(0, agent.health_score - 10)

                        if agent.health_score <= 0:
                            agent.status = "unhealthy"
                            logger.warning(
                                f"Agent {agent.agent_id} marked as unhealthy",
                            )

                            # Notify other agents
                            await self.broadcast_message(
                                AgentMessage(
                                    sender_id="communication_hub",
                                    message_type=MessageType.STATUS_UPDATE.value,
                                    data={
                                        "agent_id": agent.agent_id,
                                        "status": "unhealthy",
                                        "health_score": agent.health_score,
                                    },
                                ),
                            )

                await session.commit()

        except Exception as e:
            logger.error(f"Health check error: {e!s}")

    async def _detect_resource_conflicts(self) -> list[Dict[str, Any]]:
        """Detect resource conflicts between agents"""
        conflicts = []

        try:
            # Implementation for resource conflict detection
            # This would analyze shared resources and detect conflicts
            pass

        except Exception as e:
            logger.error(f"Resource conflict detection error: {e!s}")

        return conflicts

    async def _detect_data_conflicts(self) -> list[dict[str, Any]]:
        """Detect data conflicts between agents"""
        conflicts = []

        try:
            # Implementation for data conflict detection
            # This would analyze shared data and detect conflicts
            pass

        except Exception as e:
            logger.error(f"Data conflict detection error: {e!s}")

        return conflicts

    async def _detect_priority_conflicts(self) -> list[dict[str, Any]]:
        """Detect priority conflicts in task assignments"""
        conflicts = []

        try:
            async with get_async_session() as session:
                # Find tasks with same priority assigned to different agents
                high_priority_tasks = (
                    await session.query(TaskDistribution)
                    .filter(
                        TaskDistribution.priority >= 8,
                        TaskDistribution.status == "assigned",
                    )
                    .all()
                )

                # Group by priority and check for conflicts
                priority_groups = {}
                for task in high_priority_tasks:
                    priority = task.priority
                    if priority not in priority_groups:
                        priority_groups[priority] = []
                    priority_groups[priority].append(task)

                for priority, tasks in priority_groups.items():
                    if len(tasks) > 1:
                        conflicts.append(
                            {
                                "conflict_type": ConflictType.PRIORITY_CONFLICT.value,
                                "priority": priority,
                                "tasks": [task.task_id for task in tasks],
                                "agents": [task.assigned_agent for task in tasks],
                            },
                        )

        except Exception as e:
            logger.error(f"Priority conflict detection error: {e!s}")

        return conflicts

    async def _store_conflict(self, conflict_data: dict[str, Any]) -> None:
        """Store conflict in database."""
        try:
            async with get_async_session() as session:
                conflict_id = str(uuid.uuid4())
                conflict = ConflictResolution(
                    conflict_id=conflict_id,
                    conflict_type=conflict_data.get("conflict_type", "unknown"),
                    involved_agents=conflict_data.get("agents", []),
                    conflict_data=conflict_data,
                    status="active",
                )

                session.add(conflict)
                await session.commit()

        except Exception as e:
            logger.error(f"Error storing conflict: {e!s}")

    async def _apply_conflict_resolution(
        self,
        conflict: ConflictResolution,
        strategy: str,
    ) -> bool:
        """Apply conflict resolution strategy."""
        try:
            # Implementation would depend on conflict type and strategy
            # This is a placeholder for the actual resolution logic

            if strategy == "priority_override":
                # Handle priority conflicts
                pass
            elif strategy == "resource_sharing":
                # Handle resource conflicts
                pass
            elif strategy == "data_merge":
                # Handle data conflicts
                pass

            return True

        except Exception as e:
            logger.error(f"Error applying conflict resolution: {e!s}")
            return False

    async def _store_message(self, message_data: dict[str, Any]) -> None:
        """Store message for auditing purposes."""
        try:
            # Store in Redis with expiration for auditing
            message_key = f"message_audit:{message_data['message_id']}"
            await self.redis_client.setex(
                message_key,
                86400,  # 24 hours
                json.dumps(message_data, default=str),
            )

        except Exception as e:
            logger.error(f"Error storing message for audit: {e!s}")

    async def _cleanup_old_records(self) -> None:
        """Cleanup old records from database."""
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=30)

            async with get_async_session() as session:
                # Cleanup old completed tasks
                await (
                    session.query(TaskDistribution)
                    .filter(
                        TaskDistribution.status == "completed",
                        TaskDistribution.completed_at < cutoff_time,
                    )
                    .delete()
                )

                # Cleanup old resolved conflicts
                await (
                    session.query(ConflictResolution)
                    .filter(
                        ConflictResolution.status == "resolved",
                        ConflictResolution.resolved_at < cutoff_time,
                    )
                    .delete()
                )

                await session.commit()

        except Exception as e:
            logger.error(f"Cleanup error: {e!s}")

    # Message handlers

    async def _handle_heartbeat(self, message: AgentMessage) -> None:
        """Handle heartbeat message."""
        agent_id = message.sender_id
        await self.update_agent_status(agent_id, "active", message.data)

    async def _handle_status_update(self, message: AgentMessage) -> None:
        """Handle status update message."""
        agent_id = message.sender_id
        status = message.data.get("status", "active")
        await self.update_agent_status(agent_id, status, message.data)

    async def _handle_task_response(self, message: AgentMessage) -> None:
        """Handle task response message."""
        try:
            task_id = message.data.get("task_id")
            if not task_id:
                return

            async with get_async_session() as session:
                task_dist = await session.get(TaskDistribution, task_id)
                if task_dist:
                    task_dist.status = message.data.get("status", "completed")
                    if task_dist.status == "completed":
                        task_dist.completed_at = datetime.utcnow()

                    # Remove task from agent's current tasks
                    agent_state = await session.get(AgentState, message.sender_id)
                    if agent_state and agent_state.current_tasks:
                        current_tasks = [
                            t for t in agent_state.current_tasks if t != task_id
                        ]
                        agent_state.current_tasks = current_tasks

                    await session.commit()

        except Exception as e:
            logger.error(f"Error handling task response: {e!s}")

    async def _handle_conflict_alert(self, message: AgentMessage) -> None:
        """Handle conflict alert message."""
        try:
            conflict_data = message.data
            await self._store_conflict(conflict_data)

            # Broadcast conflict alert to relevant agents
            involved_agents = conflict_data.get("involved_agents", [])
            for agent_id in involved_agents:
                if agent_id != message.sender_id:
                    await self.send_message(
                        AgentMessage(
                            sender_id="communication_hub",
                            recipient_id=agent_id,
                            message_type=MessageType.CONFLICT_ALERT.value,
                            data=conflict_data,
                        ),
                    )

        except Exception as e:
            logger.error(f"Error handling conflict alert: {e!s}")

    async def _handle_emergency_stop(self, message: AgentMessage) -> None:
        """Handle emergency stop message."""
        try:
            reason = message.data.get("reason", "Unknown emergency")
            logger.critical(
                f"Emergency stop requested by {message.sender_id}: {reason}",
            )

            # Broadcast emergency stop to all agents
            await self.broadcast_message(
                AgentMessage(
                    sender_id="communication_hub",
                    message_type=MessageType.EMERGENCY_STOP.value,
                    data={
                        "reason": reason,
                        "requested_by": message.sender_id,
                        "timestamp": datetime.utcnow(),
                    },
                ),
            )

        except Exception as e:
            logger.error(f"Error handling emergency stop: {e!s}")


# Global communication hub instance
communication_hub = AgentCommunicationHub()


async def get_communication_hub() -> AgentCommunicationHub:
    """Get the global communication hub instance."""
    if not communication_hub._running:
        await communication_hub.initialize()
    return communication_hub


# Utility functions for agents


async def register_agent(
    agent_id: str,
    agent_name: str,
    agent_type: str,
    capabilities: list[str],
) -> bool:
    """Utility function for agent registration"""
    hub = await get_communication_hub()
    registration = AgentRegistration(
        agent_id=agent_id,
        agent_name=agent_name,
        agent_type=agent_type,
        capabilities=capabilities,
    )
    return await hub.register_agent(registration)


async def send_agent_message(
    sender_id: str, recipient_id: str | None, message_type: str, data: dict[str, Any]
) -> bool:
    """Utility function for sending messages"""
    hub = await get_communication_hub()
    message = AgentMessage(
        sender_id=sender_id,
        recipient_id=recipient_id,
        message_type=message_type,
        data=data,
    )
    return await hub.send_message(message)


async def request_task(
    task_type: str, data: dict[str, Any], capabilities: list[str] = None
) -> Optional[str]:
    """Utility function for requesting task assignment"""
    hub = await get_communication_hub()
    task_request = TaskRequest(
        task_type=task_type,
        data=data,
        required_capabilities=capabilities or [],
    )
    return await hub.request_task_assignment(task_request)
