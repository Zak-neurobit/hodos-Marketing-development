"""
Webhook Service
Manages webhook subscriptions and deliveries for third-party integrations
"""

import asyncio
import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Set
from enum import Enum
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from loguru import logger
import redis.asyncio as redis
from pydantic import BaseModel, HttpUrl, Field
import uuid

from core.config import settings
from core.database import get_db
from models import Workspace, User


class WebhookEvent(str, Enum):
    """Supported webhook event types"""
    # Campaign events
    CAMPAIGN_CREATED = "campaign.created"
    CAMPAIGN_UPDATED = "campaign.updated"
    CAMPAIGN_DELETED = "campaign.deleted"
    CAMPAIGN_STARTED = "campaign.started"
    CAMPAIGN_PAUSED = "campaign.paused"
    CAMPAIGN_COMPLETED = "campaign.completed"
    
    # Ad events
    AD_CREATED = "ad.created"
    AD_UPDATED = "ad.updated"
    AD_DELETED = "ad.deleted"
    AD_APPROVED = "ad.approved"
    AD_REJECTED = "ad.rejected"
    
    # Analytics events
    ANALYTICS_THRESHOLD_REACHED = "analytics.threshold_reached"
    ANALYTICS_ANOMALY_DETECTED = "analytics.anomaly_detected"
    BUDGET_EXHAUSTED = "budget.exhausted"
    CONVERSION_MILESTONE = "conversion.milestone"
    
    # Lead events
    LEAD_CREATED = "lead.created"
    LEAD_QUALIFIED = "lead.qualified"
    LEAD_CONVERTED = "lead.converted"
    
    # Integration events
    INTEGRATION_CONNECTED = "integration.connected"
    INTEGRATION_DISCONNECTED = "integration.disconnected"
    INTEGRATION_ERROR = "integration.error"
    
    # Email events
    EMAIL_SENT = "email.sent"
    EMAIL_OPENED = "email.opened"
    EMAIL_CLICKED = "email.clicked"
    EMAIL_BOUNCED = "email.bounced"
    EMAIL_UNSUBSCRIBED = "email.unsubscribed"
    
    # Audio ad events
    AUDIO_AD_PLAYED = "audio.ad_played"
    AUDIO_AD_COMPLETED = "audio.ad_completed"
    AUDIO_AD_SKIPPED = "audio.ad_skipped"


class WebhookStatus(str, Enum):
    """Webhook subscription status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"
    SUSPENDED = "suspended"


class WebhookDeliveryStatus(str, Enum):
    """Webhook delivery attempt status"""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"


class WebhookSubscription(BaseModel):
    """Webhook subscription model"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    workspace_id: str
    name: str
    url: HttpUrl
    events: List[WebhookEvent]
    secret: str
    headers: Optional[Dict[str, str]] = None
    status: WebhookStatus = WebhookStatus.ACTIVE
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_triggered_at: Optional[datetime] = None
    failure_count: int = 0
    metadata: Optional[Dict[str, Any]] = None


class WebhookDelivery(BaseModel):
    """Webhook delivery attempt model"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    subscription_id: str
    event: WebhookEvent
    payload: Dict[str, Any]
    status: WebhookDeliveryStatus = WebhookDeliveryStatus.PENDING
    attempts: int = 0
    next_retry_at: Optional[datetime] = None
    response_status: Optional[int] = None
    response_body: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    delivered_at: Optional[datetime] = None
    error_message: Optional[str] = None


class WebhookService:
    """Service for managing webhooks"""
    
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self.http_client: Optional[httpx.AsyncClient] = None
        self.delivery_queue: asyncio.Queue = asyncio.Queue()
        self.processing_tasks: Set[asyncio.Task] = set()
        self.max_retries = 5
        self.retry_delays = [60, 300, 900, 3600, 7200]  # Exponential backoff
        self.timeout = 30
        self.max_payload_size = 1024 * 512  # 512KB
        self.concurrent_deliveries = 10
        
    async def initialize(self):
        """Initialize the webhook service"""
        self.redis = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            decode_responses=True
        )
        
        self.http_client = httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
            limits=httpx.Limits(
                max_keepalive_connections=100,
                max_connections=1000
            )
        )
        
        # Start delivery workers
        for i in range(self.concurrent_deliveries):
            task = asyncio.create_task(self._delivery_worker(f"worker-{i}"))
            self.processing_tasks.add(task)
            
        # Start retry scheduler
        task = asyncio.create_task(self._retry_scheduler())
        self.processing_tasks.add(task)
        
        logger.info("Webhook service initialized")
        
    async def shutdown(self):
        """Shutdown the webhook service"""
        # Cancel all tasks
        for task in self.processing_tasks:
            task.cancel()
            
        # Wait for tasks to complete
        await asyncio.gather(*self.processing_tasks, return_exceptions=True)
        
        # Close connections
        if self.http_client:
            await self.http_client.aclose()
            
        if self.redis:
            await self.redis.close()
            
        logger.info("Webhook service shutdown complete")
        
    async def create_subscription(
        self,
        workspace_id: str,
        name: str,
        url: str,
        events: List[WebhookEvent],
        headers: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> WebhookSubscription:
        """Create a new webhook subscription"""
        # Generate secret for signature verification
        secret = self._generate_secret()
        
        # Create subscription
        subscription = WebhookSubscription(
            workspace_id=workspace_id,
            name=name,
            url=url,
            events=events,
            secret=secret,
            headers=headers or {},
            metadata=metadata or {}
        )
        
        # Store in Redis
        await self._store_subscription(subscription)
        
        # Send test webhook
        await self.trigger_event(
            workspace_id=workspace_id,
            event=WebhookEvent.INTEGRATION_CONNECTED,
            payload={
                "message": "Webhook subscription created successfully",
                "subscription_id": subscription.id,
                "events": [e.value for e in events]
            }
        )
        
        logger.info(f"Created webhook subscription: {subscription.id}")
        return subscription
        
    async def update_subscription(
        self,
        subscription_id: str,
        workspace_id: str,
        name: Optional[str] = None,
        url: Optional[str] = None,
        events: Optional[List[WebhookEvent]] = None,
        headers: Optional[Dict[str, str]] = None,
        status: Optional[WebhookStatus] = None
    ) -> Optional[WebhookSubscription]:
        """Update an existing webhook subscription"""
        subscription = await self.get_subscription(subscription_id, workspace_id)
        if not subscription:
            return None
            
        # Update fields
        if name is not None:
            subscription.name = name
        if url is not None:
            subscription.url = url
        if events is not None:
            subscription.events = events
        if headers is not None:
            subscription.headers = headers
        if status is not None:
            subscription.status = status
            
        subscription.updated_at = datetime.utcnow()
        
        # Store updated subscription
        await self._store_subscription(subscription)
        
        logger.info(f"Updated webhook subscription: {subscription_id}")
        return subscription
        
    async def delete_subscription(
        self,
        subscription_id: str,
        workspace_id: str
    ) -> bool:
        """Delete a webhook subscription"""
        key = f"webhook:subscription:{workspace_id}:{subscription_id}"
        result = await self.redis.delete(key)
        
        # Remove from events index
        subscription = await self.get_subscription(subscription_id, workspace_id)
        if subscription:
            for event in subscription.events:
                await self.redis.srem(
                    f"webhook:events:{workspace_id}:{event.value}",
                    subscription_id
                )
                
        logger.info(f"Deleted webhook subscription: {subscription_id}")
        return bool(result)
        
    async def get_subscription(
        self,
        subscription_id: str,
        workspace_id: str
    ) -> Optional[WebhookSubscription]:
        """Get a webhook subscription"""
        key = f"webhook:subscription:{workspace_id}:{subscription_id}"
        data = await self.redis.get(key)
        
        if not data:
            return None
            
        return WebhookSubscription.parse_raw(data)
        
    async def list_subscriptions(
        self,
        workspace_id: str,
        status: Optional[WebhookStatus] = None
    ) -> List[WebhookSubscription]:
        """List all webhook subscriptions for a workspace"""
        pattern = f"webhook:subscription:{workspace_id}:*"
        subscriptions = []
        
        async for key in self.redis.scan_iter(match=pattern):
            data = await self.redis.get(key)
            if data:
                subscription = WebhookSubscription.parse_raw(data)
                if status is None or subscription.status == status:
                    subscriptions.append(subscription)
                    
        return sorted(subscriptions, key=lambda x: x.created_at, reverse=True)
        
    async def trigger_event(
        self,
        workspace_id: str,
        event: WebhookEvent,
        payload: Dict[str, Any],
        campaign_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> List[str]:
        """Trigger a webhook event"""
        # Get subscriptions for this event
        subscription_ids = await self._get_event_subscriptions(workspace_id, event)
        
        # Build complete payload
        complete_payload = {
            "event": event.value,
            "workspace_id": workspace_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": payload
        }
        
        if campaign_id:
            complete_payload["campaign_id"] = campaign_id
        if user_id:
            complete_payload["user_id"] = user_id
            
        # Check payload size
        payload_size = len(json.dumps(complete_payload))
        if payload_size > self.max_payload_size:
            logger.warning(f"Payload too large ({payload_size} bytes) for event {event}")
            return []
            
        # Create deliveries
        delivery_ids = []
        for subscription_id in subscription_ids:
            subscription = await self.get_subscription(subscription_id, workspace_id)
            if subscription and subscription.status == WebhookStatus.ACTIVE:
                delivery = WebhookDelivery(
                    subscription_id=subscription_id,
                    event=event,
                    payload=complete_payload
                )
                
                # Store delivery
                await self._store_delivery(delivery)
                
                # Queue for processing
                await self.delivery_queue.put(delivery.id)
                delivery_ids.append(delivery.id)
                
        logger.info(f"Triggered {len(delivery_ids)} webhooks for event {event}")
        return delivery_ids
        
    async def get_delivery(self, delivery_id: str) -> Optional[WebhookDelivery]:
        """Get a webhook delivery"""
        data = await self.redis.get(f"webhook:delivery:{delivery_id}")
        if not data:
            return None
            
        return WebhookDelivery.parse_raw(data)
        
    async def list_deliveries(
        self,
        subscription_id: str,
        status: Optional[WebhookDeliveryStatus] = None,
        limit: int = 100
    ) -> List[WebhookDelivery]:
        """List webhook deliveries for a subscription"""
        pattern = f"webhook:delivery:*"
        deliveries = []
        
        async for key in self.redis.scan_iter(match=pattern):
            data = await self.redis.get(key)
            if data:
                delivery = WebhookDelivery.parse_raw(data)
                if delivery.subscription_id == subscription_id:
                    if status is None or delivery.status == status:
                        deliveries.append(delivery)
                        
        # Sort by created_at and limit
        deliveries.sort(key=lambda x: x.created_at, reverse=True)
        return deliveries[:limit]
        
    async def retry_delivery(self, delivery_id: str) -> bool:
        """Manually retry a failed delivery"""
        delivery = await self.get_delivery(delivery_id)
        if not delivery:
            return False
            
        delivery.status = WebhookDeliveryStatus.RETRYING
        delivery.next_retry_at = datetime.utcnow()
        
        await self._store_delivery(delivery)
        await self.delivery_queue.put(delivery_id)
        
        return True
        
    async def _delivery_worker(self, worker_id: str):
        """Worker to process webhook deliveries"""
        logger.info(f"Starting webhook delivery worker: {worker_id}")
        
        while True:
            try:
                # Get delivery from queue
                delivery_id = await self.delivery_queue.get()
                
                # Process delivery
                await self._process_delivery(delivery_id)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in delivery worker {worker_id}: {str(e)}")
                await asyncio.sleep(1)
                
    async def _process_delivery(self, delivery_id: str):
        """Process a single webhook delivery"""
        delivery = await self.get_delivery(delivery_id)
        if not delivery:
            return
            
        # Get subscription
        subscription = await self.get_subscription(
            delivery.subscription_id,
            delivery.payload.get("workspace_id", "")
        )
        
        if not subscription or subscription.status != WebhookStatus.ACTIVE:
            delivery.status = WebhookDeliveryStatus.FAILED
            delivery.error_message = "Subscription not found or inactive"
            await self._store_delivery(delivery)
            return
            
        try:
            # Prepare headers
            headers = {
                "Content-Type": "application/json",
                "X-HODOS-Event": delivery.event.value,
                "X-HODOS-Delivery": delivery.id,
                "X-HODOS-Timestamp": str(int(time.time())),
                "User-Agent": "HODOS-Webhook/1.0"
            }
            
            # Add custom headers
            if subscription.headers:
                headers.update(subscription.headers)
                
            # Generate signature
            signature = self._generate_signature(
                subscription.secret,
                json.dumps(delivery.payload)
            )
            headers["X-HODOS-Signature"] = signature
            
            # Send webhook
            response = await self.http_client.post(
                str(subscription.url),
                json=delivery.payload,
                headers=headers
            )
            
            # Update delivery
            delivery.attempts += 1
            delivery.response_status = response.status_code
            delivery.response_body = response.text[:1000]  # Store first 1000 chars
            
            if 200 <= response.status_code < 300:
                delivery.status = WebhookDeliveryStatus.SUCCESS
                delivery.delivered_at = datetime.utcnow()
                
                # Update subscription
                subscription.last_triggered_at = datetime.utcnow()
                subscription.failure_count = 0
                await self._store_subscription(subscription)
                
                logger.info(f"Webhook delivered successfully: {delivery.id}")
            else:
                raise Exception(f"HTTP {response.status_code}: {response.text[:200]}")
                
        except Exception as e:
            logger.error(f"Webhook delivery failed: {str(e)}")
            
            delivery.error_message = str(e)
            delivery.attempts += 1
            
            # Check if we should retry
            if delivery.attempts < self.max_retries:
                delivery.status = WebhookDeliveryStatus.RETRYING
                delay = self.retry_delays[min(delivery.attempts - 1, len(self.retry_delays) - 1)]
                delivery.next_retry_at = datetime.utcnow() + timedelta(seconds=delay)
                
                # Schedule retry
                await self._schedule_retry(delivery.id, delay)
            else:
                delivery.status = WebhookDeliveryStatus.FAILED
                
                # Update subscription failure count
                subscription.failure_count += 1
                
                # Suspend subscription if too many failures
                if subscription.failure_count >= 10:
                    subscription.status = WebhookStatus.SUSPENDED
                    logger.warning(f"Webhook subscription suspended: {subscription.id}")
                    
                await self._store_subscription(subscription)
                
        # Store updated delivery
        await self._store_delivery(delivery)
        
    async def _retry_scheduler(self):
        """Scheduler to process webhook retries"""
        logger.info("Starting webhook retry scheduler")
        
        while True:
            try:
                # Check for deliveries that need retry
                pattern = "webhook:retry:*"
                now = int(time.time())
                
                async for key in self.redis.scan_iter(match=pattern):
                    retry_time = await self.redis.get(key)
                    if retry_time and int(retry_time) <= now:
                        delivery_id = key.split(":")[-1]
                        
                        # Queue for delivery
                        await self.delivery_queue.put(delivery_id)
                        
                        # Remove retry key
                        await self.redis.delete(key)
                        
                # Sleep for a bit
                await asyncio.sleep(10)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in retry scheduler: {str(e)}")
                await asyncio.sleep(10)
                
    async def _store_subscription(self, subscription: WebhookSubscription):
        """Store webhook subscription in Redis"""
        key = f"webhook:subscription:{subscription.workspace_id}:{subscription.id}"
        await self.redis.setex(
            key,
            86400 * 30,  # 30 days TTL
            subscription.json()
        )
        
        # Index by events
        for event in subscription.events:
            await self.redis.sadd(
                f"webhook:events:{subscription.workspace_id}:{event.value}",
                subscription.id
            )
            
    async def _store_delivery(self, delivery: WebhookDelivery):
        """Store webhook delivery in Redis"""
        key = f"webhook:delivery:{delivery.id}"
        ttl = 86400 * 7  # 7 days for successful, 30 for failed
        
        if delivery.status == WebhookDeliveryStatus.FAILED:
            ttl = 86400 * 30
            
        await self.redis.setex(key, ttl, delivery.json())
        
    async def _get_event_subscriptions(
        self,
        workspace_id: str,
        event: WebhookEvent
    ) -> List[str]:
        """Get all subscriptions for an event"""
        key = f"webhook:events:{workspace_id}:{event.value}"
        return await self.redis.smembers(key) or []
        
    async def _schedule_retry(self, delivery_id: str, delay: int):
        """Schedule a delivery retry"""
        key = f"webhook:retry:{delivery_id}"
        retry_time = int(time.time()) + delay
        await self.redis.setex(key, delay + 60, str(retry_time))
        
    def _generate_secret(self) -> str:
        """Generate a webhook secret"""
        import secrets
        return secrets.token_urlsafe(32)
        
    def _generate_signature(self, secret: str, payload: str) -> str:
        """Generate HMAC signature for webhook payload"""
        signature = hmac.new(
            secret.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return f"sha256={signature}"
        
    async def verify_signature(
        self,
        secret: str,
        payload: str,
        signature: str
    ) -> bool:
        """Verify webhook signature"""
        expected = self._generate_signature(secret, payload)
        return hmac.compare_digest(expected, signature)
        
    async def get_statistics(
        self,
        workspace_id: str,
        subscription_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get webhook statistics"""
        stats = {
            "total_deliveries": 0,
            "successful_deliveries": 0,
            "failed_deliveries": 0,
            "pending_deliveries": 0,
            "average_response_time": 0,
            "events_triggered": {}
        }
        
        # Get all deliveries
        pattern = "webhook:delivery:*"
        response_times = []
        
        async for key in self.redis.scan_iter(match=pattern):
            data = await self.redis.get(key)
            if data:
                delivery = WebhookDelivery.parse_raw(data)
                
                # Filter by workspace and subscription
                if delivery.payload.get("workspace_id") != workspace_id:
                    continue
                    
                if subscription_id and delivery.subscription_id != subscription_id:
                    continue
                    
                stats["total_deliveries"] += 1
                
                # Count by status
                if delivery.status == WebhookDeliveryStatus.SUCCESS:
                    stats["successful_deliveries"] += 1
                    
                    # Calculate response time
                    if delivery.delivered_at and delivery.created_at:
                        response_time = (
                            delivery.delivered_at - delivery.created_at
                        ).total_seconds()
                        response_times.append(response_time)
                        
                elif delivery.status == WebhookDeliveryStatus.FAILED:
                    stats["failed_deliveries"] += 1
                elif delivery.status == WebhookDeliveryStatus.PENDING:
                    stats["pending_deliveries"] += 1
                    
                # Count by event
                event = delivery.event.value
                if event not in stats["events_triggered"]:
                    stats["events_triggered"][event] = 0
                stats["events_triggered"][event] += 1
                
        # Calculate average response time
        if response_times:
            stats["average_response_time"] = sum(response_times) / len(response_times)
            
        return stats


# Global webhook service instance
webhook_service = WebhookService()