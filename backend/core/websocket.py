"""
WebSocket Manager for Real-time Updates
Handles live campaign metrics, agent status, and notifications
"""

from typing import Dict, List, Set, Optional, Any
from datetime import datetime
import json
import asyncio
from contextlib import asynccontextmanager

from fastapi import WebSocket, WebSocketDisconnect, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis

from backend.core.logging import logger
from backend.core.config import settings
from backend.core.database import get_async_db
from backend.core.auth import decode_token
from backend.models.user import User
from backend.models.workspace import Workspace


class ConnectionManager:
    """Manages WebSocket connections and message broadcasting"""
    
    def __init__(self):
        # Active connections by user ID
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Active connections by workspace ID
        self.workspace_connections: Dict[str, Set[str]] = {}
        # Redis for pub/sub across multiple servers
        self.redis_client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.client.PubSub] = None
        self._subscription_task: Optional[asyncio.Task] = None
    
    async def initialize(self):
        """Initialize Redis connection for scaling"""
        try:
            self.redis_client = await redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
            self.pubsub = self.redis_client.pubsub()
            await self.pubsub.subscribe("websocket:broadcast")
            
            # Start listening for Redis messages
            self._subscription_task = asyncio.create_task(self._redis_listener())
            logger.info("WebSocket manager initialized with Redis")
        except Exception as e:
            logger.error(f"Failed to initialize Redis for WebSocket: {e}")
    
    async def shutdown(self):
        """Cleanup connections on shutdown"""
        if self._subscription_task:
            self._subscription_task.cancel()
        
        if self.pubsub:
            await self.pubsub.unsubscribe()
            await self.pubsub.close()
        
        if self.redis_client:
            await self.redis_client.close()
        
        # Close all active connections
        for user_id, connections in self.active_connections.items():
            for connection in connections:
                await connection.close()
    
    async def _redis_listener(self):
        """Listen for messages from Redis to broadcast"""
        try:
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    data = json.loads(message["data"])
                    await self._handle_redis_message(data)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Redis listener error: {e}")
    
    async def _handle_redis_message(self, data: Dict[str, Any]):
        """Handle messages received from Redis"""
        message_type = data.get("type")
        
        if message_type == "user":
            await self._send_to_user(data["user_id"], data["message"])
        elif message_type == "workspace":
            await self._send_to_workspace(data["workspace_id"], data["message"])
        elif message_type == "broadcast":
            await self._broadcast_to_all(data["message"])
    
    async def connect(self, websocket: WebSocket, user_id: str, workspace_id: Optional[str] = None):
        """Accept new WebSocket connection"""
        await websocket.accept()
        
        # Add to user connections
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        
        # Add to workspace connections if provided
        if workspace_id:
            if workspace_id not in self.workspace_connections:
                self.workspace_connections[workspace_id] = set()
            self.workspace_connections[workspace_id].add(user_id)
        
        # Send welcome message
        await self.send_personal_message(
            {
                "type": "connection",
                "status": "connected",
                "timestamp": datetime.utcnow().isoformat(),
                "user_id": user_id,
                "workspace_id": workspace_id
            },
            websocket
        )
        
        logger.info(f"User {user_id} connected via WebSocket")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """Remove WebSocket connection"""
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                
                # Remove from all workspace connections
                for workspace_id, users in self.workspace_connections.items():
                    if user_id in users:
                        users.remove(user_id)
        
        logger.info(f"User {user_id} disconnected from WebSocket")
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to specific WebSocket connection"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
    
    async def send_user_message(self, message: dict, user_id: str):
        """Send message to all connections of a specific user"""
        if user_id in self.active_connections:
            await self._send_to_user(user_id, message)
        
        # Also publish to Redis for other servers
        if self.redis_client:
            await self.redis_client.publish(
                "websocket:broadcast",
                json.dumps({
                    "type": "user",
                    "user_id": user_id,
                    "message": message
                })
            )
    
    async def send_workspace_message(self, message: dict, workspace_id: str):
        """Send message to all users in a workspace"""
        if workspace_id in self.workspace_connections:
            await self._send_to_workspace(workspace_id, message)
        
        # Also publish to Redis for other servers
        if self.redis_client:
            await self.redis_client.publish(
                "websocket:broadcast",
                json.dumps({
                    "type": "workspace",
                    "workspace_id": workspace_id,
                    "message": message
                })
            )
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        await self._broadcast_to_all(message)
        
        # Also publish to Redis for other servers
        if self.redis_client:
            await self.redis_client.publish(
                "websocket:broadcast",
                json.dumps({
                    "type": "broadcast",
                    "message": message
                })
            )
    
    async def _send_to_user(self, user_id: str, message: dict):
        """Send message to all connections of a user"""
        if user_id in self.active_connections:
            dead_connections = []
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except:
                    dead_connections.append(connection)
            
            # Clean up dead connections
            for connection in dead_connections:
                self.active_connections[user_id].remove(connection)
    
    async def _send_to_workspace(self, workspace_id: str, message: dict):
        """Send message to all users in a workspace"""
        if workspace_id in self.workspace_connections:
            for user_id in self.workspace_connections[workspace_id]:
                await self._send_to_user(user_id, message)
    
    async def _broadcast_to_all(self, message: dict):
        """Broadcast to all connected users"""
        for user_id in list(self.active_connections.keys()):
            await self._send_to_user(user_id, message)


# Global connection manager instance
manager = ConnectionManager()


class WebSocketAuth:
    """WebSocket authentication"""
    
    def __init__(self):
        self.bearer = HTTPBearer(auto_error=False)
    
    async def __call__(
        self,
        websocket: WebSocket,
        db: AsyncSession = Depends(get_async_db)
    ) -> Optional[User]:
        # Try to get token from query params first
        token = websocket.query_params.get("token")
        
        # If not in query params, try headers
        if not token:
            authorization = websocket.headers.get("Authorization")
            if authorization and authorization.startswith("Bearer "):
                token = authorization.split(" ")[1]
        
        if not token:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return None
        
        try:
            # Decode token
            payload = decode_token(token)
            user_id = payload.get("sub")
            
            # Get user from database
            user = await db.get(User, user_id)
            if not user or not user.is_active:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return None
            
            return user
            
        except Exception as e:
            logger.error(f"WebSocket auth error: {e}")
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return None


# WebSocket message types
class MessageType:
    # Campaign updates
    CAMPAIGN_METRICS = "campaign_metrics"
    CAMPAIGN_STATUS = "campaign_status"
    CAMPAIGN_ALERT = "campaign_alert"
    
    # AI Agent updates
    AGENT_STATUS = "agent_status"
    AGENT_TASK = "agent_task"
    AGENT_INSIGHT = "agent_insight"
    
    # System notifications
    NOTIFICATION = "notification"
    SYSTEM_ALERT = "system_alert"
    
    # Real-time analytics
    ANALYTICS_UPDATE = "analytics_update"
    CONVERSION_EVENT = "conversion_event"
    
    # Collaboration
    USER_ACTIVITY = "user_activity"
    WORKSPACE_UPDATE = "workspace_update"


class WebSocketService:
    """Service for sending WebSocket messages"""
    
    @staticmethod
    async def send_campaign_metrics(
        workspace_id: str,
        campaign_id: str,
        metrics: Dict[str, Any]
    ):
        """Send real-time campaign metrics"""
        message = {
            "type": MessageType.CAMPAIGN_METRICS,
            "workspace_id": workspace_id,
            "campaign_id": campaign_id,
            "metrics": metrics,
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.send_workspace_message(message, workspace_id)
    
    @staticmethod
    async def send_agent_status(
        workspace_id: str,
        agent_id: str,
        status: str,
        details: Optional[Dict[str, Any]] = None
    ):
        """Send AI agent status update"""
        message = {
            "type": MessageType.AGENT_STATUS,
            "workspace_id": workspace_id,
            "agent_id": agent_id,
            "status": status,
            "details": details or {},
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.send_workspace_message(message, workspace_id)
    
    @staticmethod
    async def send_notification(
        user_id: str,
        title: str,
        message: str,
        level: str = "info",
        action: Optional[Dict[str, Any]] = None
    ):
        """Send notification to user"""
        notification = {
            "type": MessageType.NOTIFICATION,
            "title": title,
            "message": message,
            "level": level,  # info, warning, error, success
            "action": action,  # Optional action button
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.send_user_message(notification, user_id)
    
    @staticmethod
    async def send_conversion_event(
        workspace_id: str,
        campaign_id: str,
        conversion_data: Dict[str, Any]
    ):
        """Send real-time conversion event"""
        message = {
            "type": MessageType.CONVERSION_EVENT,
            "workspace_id": workspace_id,
            "campaign_id": campaign_id,
            "conversion": conversion_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.send_workspace_message(message, workspace_id)
    
    @staticmethod
    async def broadcast_system_alert(
        title: str,
        message: str,
        severity: str = "info"
    ):
        """Broadcast system-wide alert"""
        alert = {
            "type": MessageType.SYSTEM_ALERT,
            "title": title,
            "message": message,
            "severity": severity,  # info, warning, critical
            "timestamp": datetime.utcnow().isoformat()
        }
        await manager.broadcast(alert)


# Export
__all__ = [
    'ConnectionManager',
    'manager',
    'WebSocketAuth',
    'MessageType',
    'WebSocketService'
]