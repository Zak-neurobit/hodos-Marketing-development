"""Real-Time Analytics System for HODOS Marketing Dashboard.

Provides WebSocket-based real-time data streaming with Redis pub/sub integration.
"""

import asyncio
import json
import zlib
from datetime import UTC, datetime
from typing import Any

import redis.asyncio as redis
from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger
from pydantic import BaseModel

from core.config import settings
from core.websocket import WebSocketService, manager


class RealtimeMetrics(BaseModel):
    """Real-time metrics data structure."""

    timestamp: datetime
    campaign_id: str | None = None
    workspace_id: str
    metric_type: str  # 'impressions', 'clicks', 'conversions', 'spend'
    value: float
    metadata: dict[str, Any] = {}


class AnalyticsEvent(BaseModel):
    """Analytics event for streaming."""

    event_type: str  # 'metric_update', 'campaign_status', 'alert', 'anomaly'
    workspace_id: str
    campaign_id: str | None = None
    data: Dict[str, Any]
    timestamp: datetime
    priority: str = "normal"  # 'low', 'normal', 'high', 'critical'


class RealtimeAnalyticsService:
    """Service for handling real-time analytics streaming."""

    def __init__(self):
        self.redis_client: redis.Redis | None = None
        self.pubsub: Optional[redis.client.PubSub] = None
        self.is_initialized = False
        self._listener_task: Optional[asyncio.Task] = None
        self._message_queue: dict[str, List[Dict[str, Any]]] = {}
        self._compression_threshold = 1024

    async def initialize(self):
        """Initialize Redis connection and start listening."""
        if self.is_initialized:
            return

        try:
            self.redis_client = await redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )

            self.pubsub = self.redis_client.pubsub()

            # Subscribe to analytics channels
            channels = [
                "analytics:metrics",
                "analytics:events",
                "analytics:alerts",
                "analytics:anomalies",
                "campaign:status",
                "conversion:events",
            ]

            for channel in channels:
                await self.pubsub.subscribe(channel)

            # Start listener task
            self._listener_task = asyncio.create_task(self._redis_listener())

            self.is_initialized = True
            logger.info("Real-time analytics service initialized")

        except Exception as e:
            logger.error(f"Failed to initialize real-time analytics: {e}")
            raise

    async def shutdown(self):
        """Cleanup connections on shutdown."""
        if self._listener_task:
            self._listener_task.cancel()

        if self.pubsub:
            await self.pubsub.unsubscribe()
            await self.pubsub.close()

        if self.redis_client:
            await self.redis_client.close()

        self.is_initialized = False
        logger.info("Real-time analytics service shutdown")

    async def _redis_listener(self):
        """Listen for Redis messages and route them."""
        try:
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    await self._handle_analytics_message(
                        message["channel"],
                        message["data"],
                    )
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Redis analytics listener error: {e}")

    async def _handle_analytics_message(self, channel: str, data: str):
        """Handle incoming analytics messages."""
        try:
            message_data = json.loads(data)

            # Decompress if needed
            if isinstance(message_data.get("data"), str) and message_data.get(
                "compressed",
            ):
                compressed_data = message_data["data"].encode()
                decompressed_data = zlib.decompress(compressed_data)
                message_data["data"] = json.loads(decompressed_data)

            # Route based on channel
            if channel == "analytics:metrics":
                await self._handle_metrics_update(message_data)
            elif channel == "analytics:events":
                await self._handle_analytics_event(message_data)
            elif channel == "analytics:alerts":
                await self._handle_alert(message_data)
            elif channel == "analytics:anomalies":
                await self._handle_anomaly(message_data)
            elif channel == "campaign:status":
                await self._handle_campaign_status(message_data)
            elif channel == "conversion:events":
                await self._handle_conversion_event(message_data)

        except Exception as e:
            logger.error(f"Error handling analytics message: {e}")

    async def _handle_metrics_update(self, data: dict[str, Any]):
        """Handle real-time metrics updates."""
        workspace_id = data.get("workspace_id")
        if not workspace_id:
            return

        # Create WebSocket message
        message = {
            "type": "metrics_update",
            "data": data,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        # Send to workspace
        await manager.send_workspace_message(message, workspace_id)

        # Queue for offline clients
        await self._queue_message(workspace_id, message)

    async def _handle_analytics_event(self, data: dict[str, Any]):
        """Handle analytics events."""
        workspace_id = data.get("workspace_id")
        if not workspace_id:
            return

        message = {
            "type": "analytics_event",
            "data": data,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        await manager.send_workspace_message(message, workspace_id)
        await self._queue_message(workspace_id, message)

    async def _handle_alert(self, data: dict[str, Any]):
        """Handle alerts and anomalies."""
        workspace_id = data.get("workspace_id")
        priority = data.get("priority", "normal")

        message = {
            "type": "alert",
            "data": data,
            "priority": priority,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        if workspace_id:
            await manager.send_workspace_message(message, workspace_id)
        else:
            # Broadcast system-wide alerts
            await manager.broadcast(message)

        await self._queue_message(workspace_id or "global", message)

    async def _handle_anomaly(self, data: dict[str, Any]):
        """Handle anomaly detection alerts."""
        workspace_id = data.get("workspace_id")

        message = {
            "type": "anomaly_detected",
            "data": data,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        await manager.send_workspace_message(message, workspace_id)
        await self._queue_message(workspace_id, message)

    async def _handle_campaign_status(self, data: dict[str, Any]):
        """Handle campaign status changes."""
        workspace_id = data.get("workspace_id")

        message = {
            "type": "campaign_status",
            "data": data,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        await manager.send_workspace_message(message, workspace_id)
        await self._queue_message(workspace_id, message)

    async def _handle_conversion_event(self, data: dict[str, Any]):
        """Handle real-time conversion events."""
        workspace_id = data.get("workspace_id")
        campaign_id = data.get("campaign_id")

        message = {
            "type": "conversion_event",
            "data": data,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        await manager.send_workspace_message(message, workspace_id)
        await self._queue_message(workspace_id, message)

        # Also send campaign-specific notification
        await WebSocketService.send_conversion_event(workspace_id, campaign_id, data)

    async def _queue_message(self, key: str, message: dict[str, Any]):
        """Queue message for offline clients with expiration."""
        try:
            queue_key = f"analytics_queue:{key}"

            # Add message to queue
            message_str = json.dumps(message)

            # Compress large messages
            if len(message_str) > self._compression_threshold:
                compressed = zlib.compress(message_str.encode())
                message_str = json.dumps(
                    {"compressed": True, "data": compressed.decode("latin1")},
                )

            # Use Redis list with expiration
            await self.redis_client.lpush(queue_key, message_str)
            await self.redis_client.ltrim(queue_key, 0, 99)  # Keep last 100 messages
            await self.redis_client.expire(queue_key, 3600)  # 1 hour expiration

        except Exception as e:
            logger.error(f"Error queuing message: {e}")

    async def get_queued_messages(self, workspace_id: str) -> list[Dict[str, Any]]:
        """Get queued messages for a workspace."""
        try:
            queue_key = f"analytics_queue:{workspace_id}"
            messages = await self.redis_client.lrange(queue_key, 0, -1)

            result = []
            for msg_str in reversed(messages):  # Oldest first
                try:
                    message = json.loads(msg_str)

                    # Decompress if needed
                    if message.get("compressed"):
                        compressed_data = message["data"].encode("latin1")
                        decompressed = zlib.decompress(compressed_data)
                        message = json.loads(decompressed)

                    result.append(message)
                except Exception as e:
                    logger.error(f"Error parsing queued message: {e}")

            # Clear queue after retrieval
            await self.redis_client.delete(queue_key)

            return result

        except Exception as e:
            logger.error(f"Error retrieving queued messages: {e}")
            return []

    async def publish_metric_update(self, workspace_id: str, metric: RealtimeMetrics):
        """Publish a metric update."""
        try:
            data = {
                "workspace_id": workspace_id,
                "campaign_id": metric.campaign_id,
                "metric_type": metric.metric_type,
                "value": metric.value,
                "metadata": metric.metadata,
                "timestamp": metric.timestamp.isoformat(),
            }

            # Compress large payloads
            data_str = json.dumps(data)
            if len(data_str) > self._compression_threshold:
                compressed = zlib.compress(data_str.encode())
                publish_data = json.dumps(
                    {
                        "compressed": True,
                        "data": compressed.decode("latin1"),
                        "workspace_id": workspace_id,
                    },
                )
            else:
                publish_data = data_str

            await self.redis_client.publish("analytics:metrics", publish_data)

        except Exception as e:
            logger.error(f"Error publishing metric update: {e}")

    async def publish_analytics_event(self, event: AnalyticsEvent):
        """Publish an analytics event."""
        try:
            data = {
                "event_type": event.event_type,
                "workspace_id": event.workspace_id,
                "campaign_id": event.campaign_id,
                "data": event.data,
                "priority": event.priority,
                "timestamp": event.timestamp.isoformat(),
            }

            await self.redis_client.publish("analytics:events", json.dumps(data))

        except Exception as e:
            logger.error(f"Error publishing analytics event: {e}")

    async def publish_alert(
        self,
        workspace_id: str | None,
        alert_type: str,
        message: str,
        data: Dict[str, Any],
        priority: str = "normal",
    ):
        """Publish an alert."""
        try:
            alert_data = {
                "workspace_id": workspace_id,
                "alert_type": alert_type,
                "message": message,
                "data": data,
                "priority": priority,
                "timestamp": datetime.now(UTC).isoformat(),
            }

            await self.redis_client.publish("analytics:alerts", json.dumps(alert_data))

        except Exception as e:
            logger.error(f"Error publishing alert: {e}")

    async def publish_conversion_event(
        self, workspace_id: str, campaign_id: str, conversion_data: dict[str, Any]
    ):
        """Publish a conversion event."""
        try:
            data = {
                "workspace_id": workspace_id,
                "campaign_id": campaign_id,
                "conversion_data": conversion_data,
                "timestamp": datetime.now(UTC).isoformat(),
            }

            await self.redis_client.publish("conversion:events", json.dumps(data))

        except Exception as e:
            logger.error(f"Error publishing conversion event: {e}")

    async def get_connection_stats(self) -> dict[str, Any]:
        """Get connection and performance stats."""
        try:
            # Get Redis info
            info = await self.redis_client.info()

            # Get active connections from WebSocket manager
            active_connections = len(manager.active_connections)
            workspace_connections = len(manager.workspace_connections)

            return {
                "active_websocket_connections": active_connections,
                "workspace_connections": workspace_connections,
                "redis_connected_clients": info.get("connected_clients", 0),
                "redis_total_commands": info.get("total_commands_processed", 0),
                "redis_memory_used": info.get("used_memory_human", "0"),
                "pubsub_channels": len(self.pubsub.channels) if self.pubsub else 0,
                "is_initialized": self.is_initialized,
            }

        except Exception as e:
            logger.error(f"Error getting connection stats: {e}")
            return {"error": str(e)}


class RealtimeConnectionManager:
    """Manages WebSocket connections with exponential backoff reconnection."""

    def __init__(self):
        self.connection_retry_delays = [1, 2, 4, 8, 16, 32]  # Exponential backoff
        self.max_retry_delay = 60
        self.heartbeat_interval = 30

    async def handle_connection_with_retry(
        self,
        websocket: WebSocket,
        workspace_id: str,
        user_id: str,
    ):
        """Handle WebSocket connection with automatic retry logic."""
        retry_count = 0

        while retry_count < len(self.connection_retry_delays):
            try:
                await self._handle_connection(websocket, workspace_id, user_id)
                # Connection successful, reset retry count
                retry_count = 0

            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for user {user_id}")
                break

            except Exception as e:
                logger.error(f"WebSocket connection error: {e}")
                retry_count += 1

                if retry_count < len(self.connection_retry_delays):
                    delay = min(
                        self.connection_retry_delays[retry_count],
                        self.max_retry_delay,
                    )
                    logger.info(f"Retrying connection in {delay} seconds...")
                    await asyncio.sleep(delay)
                else:
                    logger.error("Max retry attempts reached, giving up")
                    break

    async def _handle_connection(
        self,
        websocket: WebSocket,
        workspace_id: str,
        user_id: str,
    ):
        """Handle individual WebSocket connection."""
        # Connect to WebSocket manager
        await manager.connect(websocket, user_id, workspace_id)

        # Send any queued messages
        queued_messages = await realtime_service.get_queued_messages(workspace_id)
        for message in queued_messages:
            await manager.send_personal_message(message, websocket)

        # Start heartbeat
        heartbeat_task = asyncio.create_task(self._heartbeat_loop(websocket))

        try:
            # Listen for incoming messages
            while True:
                data = await websocket.receive_text()
                await self._handle_client_message(data, workspace_id, user_id)

        except WebSocketDisconnect:
            raise
        finally:
            # Cleanup
            heartbeat_task.cancel()
            manager.disconnect(websocket, user_id)

    async def _heartbeat_loop(self, websocket: WebSocket):
        """Send periodic heartbeat to keep connection alive."""
        try:
            while True:
                await asyncio.sleep(self.heartbeat_interval)
                await websocket.send_json(
                    {"type": "heartbeat", "timestamp": datetime.now(UTC).isoformat()},
                )
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Heartbeat error: {e}")

    async def _handle_client_message(self, data: str, workspace_id: str, user_id: str):
        """Handle incoming client messages."""
        try:
            message = json.loads(data)
            message_type = message.get("type")

            if message_type == "ping":
                # Respond to ping with pong
                response = {"type": "pong", "timestamp": datetime.now(UTC).isoformat()}
                await manager.send_user_message(response, user_id)

            elif message_type == "subscribe":
                # Handle subscription requests
                channels = message.get("channels", [])
                await self._handle_subscription(channels, workspace_id, user_id)

        except Exception as e:
            logger.error(f"Error handling client message: {e}")

    async def _handle_subscription(
        self, channels: list[str], workspace_id: str, user_id: str
    ):
        """Handle client subscription requests."""
        # For now, just acknowledge subscription
        # In a more complex system, you might track per-user subscriptions
        response = {
            "type": "subscription_confirmed",
            "channels": channels,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        await manager.send_user_message(response, user_id)


# Global instances
realtime_service = RealtimeAnalyticsService()
connection_manager = RealtimeConnectionManager()

# Export
__all__ = [
    "AnalyticsEvent",
    "RealtimeAnalyticsService",
    "RealtimeConnectionManager",
    "RealtimeMetrics",
    "connection_manager",
    "realtime_service",
]
