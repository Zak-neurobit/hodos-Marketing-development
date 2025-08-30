"""
Real-Time Agent Monitoring System
Provides WebSocket-based live monitoring of all agent activities
"""

from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime, UTC, timedelta
import asyncio
import json
from enum import Enum
import websockets
from websockets.server import WebSocketServerProtocol
import logging
from collections import defaultdict, deque
import numpy as np
from backend.core.langgraph_base import AgentState

logger = logging.getLogger(__name__)


class MetricType(Enum):
    """Types of metrics we track"""
    LATENCY = "latency"
    SUCCESS_RATE = "success_rate"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    COST = "cost"
    REVENUE = "revenue"
    ROI = "roi"
    SATISFACTION = "satisfaction"


@dataclass
class AgentMetrics:
    """Real-time metrics for an agent"""
    agent_id: str
    agent_name: str
    total_executions: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    average_latency_ms: float = 0.0
    min_latency_ms: float = float('inf')
    max_latency_ms: float = 0.0
    total_cost: float = 0.0
    total_revenue: float = 0.0
    error_types: Dict[str, int] = field(default_factory=dict)
    performance_score: float = 100.0
    last_execution: Optional[datetime] = None
    status: str = "idle"
    current_task: Optional[str] = None
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate"""
        if self.total_executions == 0:
            return 0.0
        return (self.successful_executions / self.total_executions) * 100
    
    @property
    def roi(self) -> float:
        """Calculate ROI"""
        if self.total_cost == 0:
            return 0.0
        return ((self.total_revenue - self.total_cost) / self.total_cost) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "total_executions": self.total_executions,
            "success_rate": self.success_rate,
            "average_latency_ms": self.average_latency_ms,
            "performance_score": self.performance_score,
            "roi": self.roi,
            "status": self.status,
            "current_task": self.current_task,
            "last_execution": self.last_execution.isoformat() if self.last_execution else None
        }


class RealtimeMonitor:
    """
    Real-time monitoring system for all agents
    Provides WebSocket interface for live dashboards
    """
    
    def __init__(self, port: int = 8765):
        self.port = port
        self.connected_clients: Set[WebSocketServerProtocol] = set()
        self.agent_metrics: Dict[str, AgentMetrics] = {}
        self.event_history: deque = deque(maxlen=10000)  # Last 10k events
        self.performance_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.alert_thresholds = self._initialize_thresholds()
        self.ml_optimizer = AgentMLOptimizer()
        self.server = None
        self._running = False
    
    def _initialize_thresholds(self) -> Dict[str, Dict[str, float]]:
        """Initialize alert thresholds"""
        return {
            "latency": {"warning": 1000, "critical": 5000},  # ms
            "success_rate": {"warning": 90, "critical": 80},  # percentage
            "error_rate": {"warning": 10, "critical": 20},  # percentage
            "performance_score": {"warning": 80, "critical": 60},  # score
            "cost": {"warning": 100, "critical": 500},  # dollars
        }
    
    async def start(self):
        """Start the WebSocket server"""
        try:
            logger.info(f"Starting real-time monitor on port {self.port}")
            self._running = True
            
            # Start WebSocket server
            self.server = await websockets.serve(
                self.handle_client,
                "localhost",
                self.port
            )
            
            # Start monitoring tasks
            await asyncio.gather(
                self._monitor_loop(),
                self._analytics_loop(),
                self._alert_loop()
            )
            
        except Exception as e:
            logger.error(f"Failed to start monitor: {e}")
            raise
    
    async def handle_client(self, websocket: WebSocketServerProtocol, path: str):
        """Handle WebSocket client connections"""
        try:
            # Register client
            self.connected_clients.add(websocket)
            logger.info(f"Client connected from {websocket.remote_address}")
            
            # Send initial state
            await self._send_initial_state(websocket)
            
            # Handle messages
            async for message in websocket:
                await self._handle_client_message(websocket, message)
                
        except websockets.exceptions.ConnectionClosed:
            logger.info("Client disconnected")
        finally:
            self.connected_clients.discard(websocket)
    
    async def _send_initial_state(self, websocket: WebSocketServerProtocol):
        """Send initial state to newly connected client"""
        state = {
            "type": "initial_state",
            "timestamp": datetime.now(UTC).isoformat(),
            "agents": [m.to_dict() for m in self.agent_metrics.values()],
            "recent_events": list(self.event_history)[-100:],  # Last 100 events
            "system_health": self._calculate_system_health()
        }
        
        await websocket.send(json.dumps(state))
    
    async def _handle_client_message(self, websocket: WebSocketServerProtocol, message: str):
        """Handle messages from clients"""
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "subscribe":
                # Client subscribing to specific agents
                agent_ids = data.get("agent_ids", [])
                await self._subscribe_client(websocket, agent_ids)
                
            elif message_type == "get_analytics":
                # Client requesting analytics
                await self._send_analytics(websocket, data)
                
            elif message_type == "set_threshold":
                # Client updating alert thresholds
                await self._update_threshold(data)
                
        except Exception as e:
            logger.error(f"Error handling client message: {e}")
            await websocket.send(json.dumps({"type": "error", "message": str(e)}))
    
    async def track_agent_execution(
        self,
        agent_id: str,
        agent_name: str,
        task: str,
        status: str,
        latency_ms: float,
        cost: float = 0.0,
        revenue: float = 0.0,
        error: Optional[str] = None
    ):
        """Track an agent execution"""
        # Update or create metrics
        if agent_id not in self.agent_metrics:
            self.agent_metrics[agent_id] = AgentMetrics(
                agent_id=agent_id,
                agent_name=agent_name
            )
        
        metrics = self.agent_metrics[agent_id]
        
        # Update metrics
        metrics.total_executions += 1
        metrics.last_execution = datetime.now(UTC)
        metrics.status = status
        metrics.current_task = task if status == "running" else None
        
        if status == "success":
            metrics.successful_executions += 1
        elif status == "failed":
            metrics.failed_executions += 1
            if error:
                metrics.error_types[error] = metrics.error_types.get(error, 0) + 1
        
        # Update latency
        metrics.average_latency_ms = (
            (metrics.average_latency_ms * (metrics.total_executions - 1) + latency_ms)
            / metrics.total_executions
        )
        metrics.min_latency_ms = min(metrics.min_latency_ms, latency_ms)
        metrics.max_latency_ms = max(metrics.max_latency_ms, latency_ms)
        
        # Update financials
        metrics.total_cost += cost
        metrics.total_revenue += revenue
        
        # Calculate performance score
        metrics.performance_score = self._calculate_performance_score(metrics)
        
        # Store in history
        self.performance_history[agent_id].append({
            "timestamp": datetime.now(UTC).isoformat(),
            "latency": latency_ms,
            "success": status == "success",
            "cost": cost,
            "revenue": revenue
        })
        
        # Create event
        event = {
            "type": "agent_execution",
            "timestamp": datetime.now(UTC).isoformat(),
            "agent_id": agent_id,
            "agent_name": agent_name,
            "task": task,
            "status": status,
            "latency_ms": latency_ms,
            "performance_score": metrics.performance_score
        }
        
        self.event_history.append(event)
        
        # Broadcast to clients
        await self._broadcast_update(event)
        
        # Check for alerts
        await self._check_alerts(metrics)
    
    async def _broadcast_update(self, update: Dict[str, Any]):
        """Broadcast update to all connected clients"""
        if self.connected_clients:
            message = json.dumps(update)
            
            # Send to all clients concurrently
            await asyncio.gather(
                *[client.send(message) for client in self.connected_clients],
                return_exceptions=True
            )
    
    def _calculate_performance_score(self, metrics: AgentMetrics) -> float:
        """Calculate overall performance score for an agent"""
        score = 100.0
        
        # Success rate impact (40% weight)
        success_weight = 0.4
        score -= (100 - metrics.success_rate) * success_weight
        
        # Latency impact (30% weight)
        latency_weight = 0.3
        if metrics.average_latency_ms > 1000:
            latency_penalty = min((metrics.average_latency_ms - 1000) / 100, 30)
            score -= latency_penalty
        
        # ROI impact (30% weight)
        roi_weight = 0.3
        if metrics.roi < 100:
            roi_penalty = (100 - metrics.roi) * 0.3
            score -= min(roi_penalty, 30)
        
        return max(score, 0.0)
    
    def _calculate_system_health(self) -> Dict[str, Any]:
        """Calculate overall system health"""
        if not self.agent_metrics:
            return {"status": "healthy", "score": 100.0}
        
        total_score = sum(m.performance_score for m in self.agent_metrics.values())
        avg_score = total_score / len(self.agent_metrics)
        
        if avg_score >= 90:
            status = "excellent"
        elif avg_score >= 80:
            status = "good"
        elif avg_score >= 70:
            status = "fair"
        elif avg_score >= 60:
            status = "poor"
        else:
            status = "critical"
        
        return {
            "status": status,
            "score": avg_score,
            "total_agents": len(self.agent_metrics),
            "active_agents": sum(1 for m in self.agent_metrics.values() if m.status == "running"),
            "failed_agents": sum(1 for m in self.agent_metrics.values() if m.status == "failed")
        }
    
    async def _check_alerts(self, metrics: AgentMetrics):
        """Check if metrics trigger any alerts"""
        alerts = []
        
        # Check latency
        if metrics.average_latency_ms > self.alert_thresholds["latency"]["critical"]:
            alerts.append({
                "type": "critical",
                "metric": "latency",
                "message": f"Agent {metrics.agent_name} latency critical: {metrics.average_latency_ms:.0f}ms"
            })
        elif metrics.average_latency_ms > self.alert_thresholds["latency"]["warning"]:
            alerts.append({
                "type": "warning",
                "metric": "latency",
                "message": f"Agent {metrics.agent_name} latency warning: {metrics.average_latency_ms:.0f}ms"
            })
        
        # Check success rate
        if metrics.success_rate < self.alert_thresholds["success_rate"]["critical"]:
            alerts.append({
                "type": "critical",
                "metric": "success_rate",
                "message": f"Agent {metrics.agent_name} success rate critical: {metrics.success_rate:.1f}%"
            })
        elif metrics.success_rate < self.alert_thresholds["success_rate"]["warning"]:
            alerts.append({
                "type": "warning",
                "metric": "success_rate",
                "message": f"Agent {metrics.agent_name} success rate warning: {metrics.success_rate:.1f}%"
            })
        
        # Broadcast alerts
        for alert in alerts:
            alert["timestamp"] = datetime.now(UTC).isoformat()
            alert["agent_id"] = metrics.agent_id
            await self._broadcast_update({"type": "alert", "alert": alert})
    
    async def _monitor_loop(self):
        """Main monitoring loop"""
        while self._running:
            try:
                # Collect system metrics
                system_metrics = {
                    "type": "system_metrics",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "health": self._calculate_system_health(),
                    "total_executions": sum(m.total_executions for m in self.agent_metrics.values()),
                    "average_success_rate": np.mean([m.success_rate for m in self.agent_metrics.values()]) if self.agent_metrics else 0,
                    "total_revenue": sum(m.total_revenue for m in self.agent_metrics.values()),
                    "total_cost": sum(m.total_cost for m in self.agent_metrics.values())
                }
                
                # Broadcast to clients
                await self._broadcast_update(system_metrics)
                
                # Sleep for 1 second
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
    
    async def _analytics_loop(self):
        """Analytics calculation loop"""
        while self._running:
            try:
                # Calculate trending metrics
                for agent_id, metrics in self.agent_metrics.items():
                    history = self.performance_history[agent_id]
                    if len(history) >= 10:
                        # Calculate trends
                        recent = list(history)[-10:]
                        trend_data = {
                            "type": "trend_update",
                            "agent_id": agent_id,
                            "timestamp": datetime.now(UTC).isoformat(),
                            "latency_trend": self._calculate_trend([h["latency"] for h in recent]),
                            "success_trend": self._calculate_trend([1 if h["success"] else 0 for h in recent]),
                            "roi_trend": self._calculate_trend([h["revenue"] - h["cost"] for h in recent])
                        }
                        
                        await self._broadcast_update(trend_data)
                
                # Sleep for 5 seconds
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"Error in analytics loop: {e}")
    
    async def _alert_loop(self):
        """Alert checking loop"""
        while self._running:
            try:
                # Check for stale agents (no execution in last 5 minutes)
                now = datetime.now(UTC)
                stale_threshold = timedelta(minutes=5)
                
                for agent_id, metrics in self.agent_metrics.items():
                    if metrics.last_execution:
                        time_since_last = now - metrics.last_execution
                        if time_since_last > stale_threshold and metrics.status != "idle":
                            alert = {
                                "type": "alert",
                                "alert": {
                                    "type": "warning",
                                    "metric": "availability",
                                    "message": f"Agent {metrics.agent_name} has been idle for {time_since_last.total_seconds() / 60:.1f} minutes",
                                    "timestamp": now.isoformat(),
                                    "agent_id": agent_id
                                }
                            }
                            await self._broadcast_update(alert)
                
                # Sleep for 30 seconds
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"Error in alert loop: {e}")
    
    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend from values"""
        if len(values) < 2:
            return "stable"
        
        # Simple linear regression
        x = np.arange(len(values))
        slope = np.polyfit(x, values, 1)[0]
        
        if slope > 0.1:
            return "increasing"
        elif slope < -0.1:
            return "decreasing"
        else:
            return "stable"
    
    async def stop(self):
        """Stop the monitoring system"""
        logger.info("Stopping real-time monitor")
        self._running = False
        
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        # Close all client connections
        if self.connected_clients:
            await asyncio.gather(
                *[client.close() for client in self.connected_clients],
                return_exceptions=True
            )


class AgentMLOptimizer:
    """
    Machine learning optimizer for agent selection
    Uses reinforcement learning to improve agent selection over time
    """
    
    def __init__(self):
        self.performance_matrix = {}  # task_type -> agent_id -> performance
        self.selection_history = deque(maxlen=10000)
        self.learning_rate = 0.1
        self.exploration_rate = 0.1
    
    def get_best_agent(self, task_type: str, available_agents: List[str]) -> str:
        """Get the best agent for a task using ML"""
        if task_type not in self.performance_matrix:
            # No history, choose randomly
            return np.random.choice(available_agents)
        
        # Epsilon-greedy selection
        if np.random.random() < self.exploration_rate:
            # Explore
            return np.random.choice(available_agents)
        else:
            # Exploit
            scores = {}
            for agent in available_agents:
                if agent in self.performance_matrix[task_type]:
                    scores[agent] = self.performance_matrix[task_type][agent]
                else:
                    scores[agent] = 0.5  # Default score
            
            # Return agent with highest score
            return max(scores, key=scores.get)
    
    def update_performance(
        self,
        task_type: str,
        agent_id: str,
        success: bool,
        latency_ms: float,
        cost: float,
        revenue: float
    ):
        """Update performance matrix based on execution results"""
        # Calculate reward
        reward = self._calculate_reward(success, latency_ms, cost, revenue)
        
        # Initialize if needed
        if task_type not in self.performance_matrix:
            self.performance_matrix[task_type] = {}
        
        if agent_id not in self.performance_matrix[task_type]:
            self.performance_matrix[task_type][agent_id] = 0.5
        
        # Update using exponential moving average
        old_score = self.performance_matrix[task_type][agent_id]
        new_score = old_score + self.learning_rate * (reward - old_score)
        self.performance_matrix[task_type][agent_id] = new_score
        
        # Store in history
        self.selection_history.append({
            "timestamp": datetime.now(UTC).isoformat(),
            "task_type": task_type,
            "agent_id": agent_id,
            "reward": reward,
            "new_score": new_score
        })
    
    def _calculate_reward(
        self,
        success: bool,
        latency_ms: float,
        cost: float,
        revenue: float
    ) -> float:
        """Calculate reward for an execution"""
        reward = 0.0
        
        # Success/failure (50% weight)
        reward += 0.5 if success else -0.5
        
        # Latency (20% weight) - normalized
        if latency_ms < 100:
            reward += 0.2
        elif latency_ms < 1000:
            reward += 0.1
        elif latency_ms < 5000:
            reward += 0.0
        else:
            reward -= 0.1
        
        # ROI (30% weight)
        if cost > 0:
            roi = (revenue - cost) / cost
            reward += min(max(roi * 0.3, -0.3), 0.3)
        
        return max(min(reward, 1.0), -1.0)  # Clamp to [-1, 1]