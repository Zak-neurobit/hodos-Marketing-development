"""
Real-time Analytics Service
Provides live analytics data streaming and aggregation
"""

import asyncio
import json
import uuid
from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timedelta
from collections import defaultdict, deque
import numpy as np
from dataclasses import dataclass, asdict
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from loguru import logger
import aioredis

from models import Campaign, Workspace, User
from core.redis_client import redis_client
from core.websocket import manager as ws_manager


class MetricType(Enum):
    """Types of real-time metrics"""
    IMPRESSIONS = "impressions"
    CLICKS = "clicks"
    CONVERSIONS = "conversions"
    SPEND = "spend"
    CTR = "ctr"
    CPC = "cpc"
    CPA = "cpa"
    ROAS = "roas"


class AggregationInterval(Enum):
    """Time intervals for aggregation"""
    SECOND = 1
    MINUTE = 60
    FIVE_MINUTES = 300
    HOUR = 3600
    DAY = 86400


@dataclass
class MetricUpdate:
    """Real-time metric update"""
    workspace_id: str
    campaign_id: Optional[str]
    metric_type: MetricType
    value: float
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class AggregatedMetric:
    """Aggregated metric data"""
    metric_type: MetricType
    interval: AggregationInterval
    timestamp: datetime
    value: float
    count: int
    min_value: float
    max_value: float
    avg_value: float
    trend: float  # Percentage change from previous interval


class RealTimeBuffer:
    """Circular buffer for real-time data"""
    
    def __init__(self, max_size: int = 1000):
        self.buffer = deque(maxlen=max_size)
        self.lock = asyncio.Lock()
        
    async def add(self, item: Any):
        """Add item to buffer"""
        async with self.lock:
            self.buffer.append(item)
            
    async def get_recent(self, count: int) -> List[Any]:
        """Get recent items from buffer"""
        async with self.lock:
            return list(self.buffer)[-count:]
            
    async def get_all(self) -> List[Any]:
        """Get all items from buffer"""
        async with self.lock:
            return list(self.buffer)
            
    async def clear(self):
        """Clear buffer"""
        async with self.lock:
            self.buffer.clear()


class MetricAggregator:
    """Aggregates metrics over different time intervals"""
    
    def __init__(self):
        self.metrics: Dict[str, Dict[AggregationInterval, List[float]]] = defaultdict(
            lambda: defaultdict(list)
        )
        self.last_aggregation = defaultdict(lambda: defaultdict(datetime.utcnow))
        
    async def add_metric(self, key: str, value: float, timestamp: datetime):
        """Add metric for aggregation"""
        for interval in AggregationInterval:
            # Check if we need to start a new aggregation period
            last_agg = self.last_aggregation[key][interval]
            if (timestamp - last_agg).total_seconds() >= interval.value:
                # Calculate aggregated values for previous period
                if self.metrics[key][interval]:
                    await self._emit_aggregated_metric(
                        key, interval, self.metrics[key][interval], last_agg
                    )
                    # Clear for new period
                    self.metrics[key][interval] = []
                    self.last_aggregation[key][interval] = timestamp
                    
            # Add to current period
            self.metrics[key][interval].append(value)
            
    async def _emit_aggregated_metric(
        self,
        key: str,
        interval: AggregationInterval,
        values: List[float],
        timestamp: datetime
    ):
        """Emit aggregated metric"""
        if not values:
            return
            
        # Calculate aggregations
        aggregated = AggregatedMetric(
            metric_type=MetricType(key.split(":")[-1]),
            interval=interval,
            timestamp=timestamp,
            value=sum(values),
            count=len(values),
            min_value=min(values),
            max_value=max(values),
            avg_value=np.mean(values),
            trend=await self._calculate_trend(key, values, timestamp)
        )
        
        # Store in Redis for historical data
        redis_key = f"metrics:aggregated:{key}:{interval.name}"
        await redis_client.lpush(
            redis_key,
            json.dumps(asdict(aggregated), default=str)
        )
        await redis_client.ltrim(redis_key, 0, 999)  # Keep last 1000
        await redis_client.expire(redis_key, 86400 * 7)  # 7 days


class RealTimeAnalyticsService:
    """Service for real-time analytics processing and streaming"""
    
    def __init__(self):
        self.buffers: Dict[str, RealTimeBuffer] = {}
        self.aggregator = MetricAggregator()
        self.active_subscriptions: Dict[str, Set[str]] = defaultdict(set)
        self._processing_task = None
        self._initialized = False
        
    async def initialize(self):
        """Initialize the service"""
        if self._initialized:
            return
            
        # Start background processing
        self._processing_task = asyncio.create_task(self._process_metrics())
        self._initialized = True
        logger.info("Real-time analytics service initialized")
        
    async def shutdown(self):
        """Shutdown the service"""
        if self._processing_task:
            self._processing_task.cancel()
            try:
                await self._processing_task
            except asyncio.CancelledError:
                pass
                
        self._initialized = False
        logger.info("Real-time analytics service shutdown")
        
    async def track_metric(self, update: MetricUpdate):
        """Track a real-time metric update"""
        # Add to workspace buffer
        workspace_key = f"workspace:{update.workspace_id}"
        if workspace_key not in self.buffers:
            self.buffers[workspace_key] = RealTimeBuffer()
        await self.buffers[workspace_key].add(update)
        
        # Add to campaign buffer if specified
        if update.campaign_id:
            campaign_key = f"campaign:{update.campaign_id}"
            if campaign_key not in self.buffers:
                self.buffers[campaign_key] = RealTimeBuffer()
            await self.buffers[campaign_key].add(update)
            
        # Add to aggregator
        metric_key = f"{workspace_key}:{update.metric_type.value}"
        await self.aggregator.add_metric(metric_key, update.value, update.timestamp)
        
        # Broadcast to subscribers
        await self._broadcast_update(update)
        
    async def _broadcast_update(self, update: MetricUpdate):
        """Broadcast update to WebSocket subscribers"""
        # Broadcast to workspace subscribers
        workspace_channel = f"analytics:{update.workspace_id}"
        await ws_manager.broadcast_to_channel(
            workspace_channel,
            {
                "type": "metric_update",
                "data": {
                    "workspace_id": update.workspace_id,
                    "campaign_id": update.campaign_id,
                    "metric": update.metric_type.value,
                    "value": update.value,
                    "timestamp": update.timestamp.isoformat(),
                    "metadata": update.metadata
                }
            }
        )
        
        # Broadcast to campaign subscribers if specified
        if update.campaign_id:
            campaign_channel = f"analytics:campaign:{update.campaign_id}"
            await ws_manager.broadcast_to_channel(
                campaign_channel,
                {
                    "type": "metric_update",
                    "data": {
                        "campaign_id": update.campaign_id,
                        "metric": update.metric_type.value,
                        "value": update.value,
                        "timestamp": update.timestamp.isoformat(),
                        "metadata": update.metadata
                    }
                }
            )
            
    async def get_real_time_metrics(
        self,
        workspace_id: str,
        campaign_id: Optional[str] = None,
        metric_types: Optional[List[MetricType]] = None,
        interval: AggregationInterval = AggregationInterval.MINUTE,
        duration: int = 3600  # Last hour by default
    ) -> Dict[str, Any]:
        """Get real-time metrics for a workspace or campaign"""
        
        # Determine key
        if campaign_id:
            key_prefix = f"campaign:{campaign_id}"
        else:
            key_prefix = f"workspace:{workspace_id}"
            
        # Get recent updates from buffer
        if key_prefix in self.buffers:
            recent_updates = await self.buffers[key_prefix].get_all()
        else:
            recent_updates = []
            
        # Filter by metric types if specified
        if metric_types:
            recent_updates = [
                u for u in recent_updates
                if u.metric_type in metric_types
            ]
            
        # Get aggregated metrics from Redis
        aggregated_metrics = {}
        for metric_type in metric_types or MetricType:
            redis_key = f"metrics:aggregated:{key_prefix}:{metric_type.value}:{interval.name}"
            
            # Get historical aggregated data
            data = await redis_client.lrange(redis_key, 0, -1)
            if data:
                aggregated_metrics[metric_type.value] = [
                    json.loads(d) for d in data
                ]
                
        # Calculate current statistics
        current_stats = self._calculate_current_stats(recent_updates)
        
        return {
            "workspace_id": workspace_id,
            "campaign_id": campaign_id,
            "interval": interval.name,
            "duration": duration,
            "current_stats": current_stats,
            "recent_updates": [
                {
                    "metric": u.metric_type.value,
                    "value": u.value,
                    "timestamp": u.timestamp.isoformat()
                }
                for u in recent_updates[-100:]  # Last 100 updates
            ],
            "aggregated_metrics": aggregated_metrics,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    def _calculate_current_stats(self, updates: List[MetricUpdate]) -> Dict[str, Any]:
        """Calculate current statistics from recent updates"""
        if not updates:
            return {}
            
        stats = {}
        
        # Group by metric type
        by_metric = defaultdict(list)
        for update in updates:
            by_metric[update.metric_type.value].append(update.value)
            
        # Calculate stats for each metric
        for metric_type, values in by_metric.items():
            if values:
                stats[metric_type] = {
                    "current": values[-1],
                    "total": sum(values),
                    "count": len(values),
                    "average": np.mean(values),
                    "min": min(values),
                    "max": max(values),
                    "trend": self._calculate_trend(values)
                }
                
        # Calculate derived metrics
        if "impressions" in stats and "clicks" in stats:
            impressions = stats["impressions"]["total"]
            clicks = stats["clicks"]["total"]
            if impressions > 0:
                stats["ctr"] = {
                    "current": (clicks / impressions) * 100,
                    "format": "percentage"
                }
                
        if "spend" in stats and "clicks" in stats:
            spend = stats["spend"]["total"]
            clicks = stats["clicks"]["total"]
            if clicks > 0:
                stats["cpc"] = {
                    "current": spend / clicks,
                    "format": "currency"
                }
                
        if "spend" in stats and "conversions" in stats:
            spend = stats["spend"]["total"]
            conversions = stats["conversions"]["total"]
            if conversions > 0:
                stats["cpa"] = {
                    "current": spend / conversions,
                    "format": "currency"
                }
                
        return stats
        
    def _calculate_trend(self, values: List[float]) -> float:
        """Calculate trend percentage"""
        if len(values) < 2:
            return 0.0
            
        # Compare last quarter with previous quarter
        mid = len(values) // 2
        if mid == 0:
            return 0.0
            
        first_half = np.mean(values[:mid])
        second_half = np.mean(values[mid:])
        
        if first_half == 0:
            return 100.0 if second_half > 0 else 0.0
            
        return ((second_half - first_half) / first_half) * 100
        
    async def subscribe_to_updates(
        self,
        workspace_id: str,
        user_id: str,
        campaign_id: Optional[str] = None
    ) -> str:
        """Subscribe to real-time updates"""
        # Create subscription channel
        if campaign_id:
            channel = f"analytics:campaign:{campaign_id}"
        else:
            channel = f"analytics:{workspace_id}"
            
        # Add to active subscriptions
        self.active_subscriptions[channel].add(user_id)
        
        # Subscribe to WebSocket channel
        await ws_manager.subscribe_to_channel(user_id, channel)
        
        return channel
        
    async def unsubscribe_from_updates(
        self,
        channel: str,
        user_id: str
    ):
        """Unsubscribe from real-time updates"""
        # Remove from active subscriptions
        if channel in self.active_subscriptions:
            self.active_subscriptions[channel].discard(user_id)
            
        # Unsubscribe from WebSocket channel
        await ws_manager.unsubscribe_from_channel(user_id, channel)
        
    async def _process_metrics(self):
        """Background task to process metrics"""
        while True:
            try:
                # Process any pending aggregations
                await asyncio.sleep(1)
                
                # Batch process metrics from queue
                await self._batch_process_metrics()
                
                # Run anomaly detection
                await self._detect_anomalies()
                
                # Check for alerts
                await self._check_alerts()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error processing metrics: {str(e)}")
                await asyncio.sleep(5)
                
    async def generate_dashboard_data(
        self,
        workspace_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Generate complete dashboard data"""
        
        # Get campaigns
        result = await db.execute(
            select(Campaign).where(
                Campaign.workspace_id == workspace_id,
                Campaign.status == "active"
            )
        )
        campaigns = result.scalars().all()
        
        # Get real-time metrics
        real_time_data = await self.get_real_time_metrics(
            workspace_id=workspace_id,
            interval=AggregationInterval.MINUTE,
            duration=3600  # Last hour
        )
        
        # Calculate performance indicators
        kpis = await self._calculate_kpis(workspace_id, campaigns)
        
        # Get trending metrics
        trending = await self._get_trending_metrics(workspace_id)
        
        return {
            "workspace_id": workspace_id,
            "summary": {
                "active_campaigns": len(campaigns),
                "total_spend_today": kpis.get("spend_today", 0),
                "total_conversions_today": kpis.get("conversions_today", 0),
                "average_roas": kpis.get("average_roas", 0),
                "trend": kpis.get("overall_trend", 0)
            },
            "real_time": real_time_data,
            "campaigns": [
                {
                    "id": str(campaign.id),
                    "name": campaign.name,
                    "platform": campaign.platform,
                    "status": campaign.status,
                    "metrics": await self._get_campaign_metrics(str(campaign.id))
                }
                for campaign in campaigns[:10]  # Top 10 campaigns
            ],
            "trending": trending,
            "alerts": await self._get_active_alerts(workspace_id),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    async def _calculate_kpis(
        self,
        workspace_id: str,
        campaigns: List[Campaign]
    ) -> Dict[str, float]:
        """Calculate key performance indicators"""
        # This would calculate from real data
        # For now, return sample data
        return {
            "spend_today": 5432.10,
            "conversions_today": 234,
            "average_roas": 4.2,
            "overall_trend": 12.5  # +12.5%
        }
        
    async def _get_campaign_metrics(self, campaign_id: str) -> Dict[str, Any]:
        """Get metrics for a specific campaign"""
        # This would get real metrics
        # For now, return sample data
        return {
            "impressions": 45000,
            "clicks": 1200,
            "conversions": 45,
            "spend": 890.50,
            "ctr": 2.67,
            "cpc": 0.74,
            "cpa": 19.79,
            "roas": 5.2
        }
        
    async def _get_trending_metrics(self, workspace_id: str) -> List[Dict[str, Any]]:
        """Get trending metrics"""
        # This would analyze trends
        # For now, return sample data
        return [
            {
                "metric": "conversions",
                "trend": "up",
                "percentage": 23.5,
                "description": "23.5% increase in last hour"
            },
            {
                "metric": "ctr",
                "trend": "up",
                "percentage": 8.2,
                "description": "CTR improved by 8.2%"
            },
            {
                "metric": "cpc",
                "trend": "down",
                "percentage": -5.1,
                "description": "CPC decreased by 5.1%"
            }
        ]
        
    async def _get_active_alerts(self, workspace_id: str) -> List[Dict[str, Any]]:
        """Get active alerts for workspace"""
        redis_client = self.redis
        alert_key = f"alerts:active:{workspace_id}"
        
        alerts = []
        alert_ids = await redis_client.smembers(alert_key)
        
        for alert_id in alert_ids:
            alert_data = await redis_client.get(f"alert:{alert_id}")
            if alert_data:
                alert = json.loads(alert_data)
                alerts.append(alert)
        
        return sorted(alerts, key=lambda x: x.get('timestamp', ''), reverse=True)[:10]
    
    async def _calculate_trend(self, key: str, values: List[float], timestamp: datetime) -> float:
        """Calculate trend percentage based on historical data"""
        redis_client = self.redis
        
        # Get historical data for comparison
        history_key = f"metrics:history:{key}"
        historical_data = await redis_client.lrange(history_key, 0, 100)
        
        if len(historical_data) < 2:
            return 0.0
        
        # Parse historical values
        historical_values = []
        for data in historical_data:
            try:
                parsed = json.loads(data)
                historical_values.append(parsed['value'])
            except:
                continue
        
        if len(historical_values) < 2:
            return 0.0
        
        # Calculate trend using linear regression
        x = np.arange(len(historical_values))
        y = np.array(historical_values)
        
        # Simple linear regression
        coeffs = np.polyfit(x, y, 1)
        slope = coeffs[0]
        
        # Calculate percentage change
        if historical_values[0] != 0:
            trend_pct = (slope / abs(historical_values[0])) * 100
        else:
            trend_pct = 0.0
        
        return round(trend_pct, 2)
    
    async def _batch_process_metrics(self):
        """Batch process metrics from the queue"""
        redis_client = self.redis
        batch_size = 100
        
        # Get all metric queues
        queue_pattern = "metrics:queue:*"
        queues = []
        async for queue in redis_client.scan_iter(match=queue_pattern):
            queues.append(queue)
        
        for queue in queues:
            # Process batch
            metrics = []
            for _ in range(batch_size):
                metric_data = await redis_client.lpop(queue)
                if not metric_data:
                    break
                metrics.append(json.loads(metric_data))
            
            if metrics:
                # Process metrics in batch
                await self._process_metric_batch(metrics)
    
    async def _process_metric_batch(self, metrics: List[Dict[str, Any]]):
        """Process a batch of metrics"""
        # Group by type and workspace
        grouped = {}
        for metric in metrics:
            key = f"{metric['workspace_id']}:{metric['type']}"
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(metric)
        
        # Process each group
        for key, group_metrics in grouped.items():
            workspace_id, metric_type = key.split(':')
            
            # Aggregate values
            values = [m['value'] for m in group_metrics]
            timestamp = datetime.utcnow()
            
            # Store aggregated data
            await self._store_aggregated_metric(
                workspace_id=workspace_id,
                metric_type=metric_type,
                values=values,
                timestamp=timestamp
            )
    
    async def _detect_anomalies(self):
        """Detect anomalies in metrics using statistical methods"""
        redis_client = self.redis
        
        # Get all active workspaces
        workspaces = await self._get_active_workspaces()
        
        for workspace_id in workspaces:
            # Check each metric type
            for metric_type in MetricType:
                await self._check_metric_anomaly(workspace_id, metric_type)
    
    async def _check_metric_anomaly(self, workspace_id: str, metric_type: MetricType):
        """Check for anomalies in a specific metric"""
        redis_client = self.redis
        
        # Get recent data points
        history_key = f"metrics:history:{workspace_id}:{metric_type.value}"
        data_points = await redis_client.lrange(history_key, 0, 50)
        
        if len(data_points) < 10:
            return  # Not enough data
        
        # Parse values
        values = []
        timestamps = []
        for dp in data_points:
            try:
                parsed = json.loads(dp)
                values.append(parsed['value'])
                timestamps.append(parsed['timestamp'])
            except:
                continue
        
        if len(values) < 10:
            return
        
        # Convert to numpy array
        values = np.array(values)
        
        # Calculate statistics
        mean = np.mean(values[1:])  # Exclude most recent
        std = np.std(values[1:])
        current = values[0]
        
        # Z-score method for anomaly detection
        if std > 0:
            z_score = abs((current - mean) / std)
            
            if z_score > 3:  # 3 standard deviations
                await self._create_anomaly_alert(
                    workspace_id=workspace_id,
                    metric_type=metric_type,
                    current_value=current,
                    mean_value=mean,
                    std_dev=std,
                    z_score=z_score
                )
    
    async def _create_anomaly_alert(
        self,
        workspace_id: str,
        metric_type: MetricType,
        current_value: float,
        mean_value: float,
        std_dev: float,
        z_score: float
    ):
        """Create an alert for detected anomaly"""
        redis_client = self.redis
        
        alert_id = str(uuid.uuid4())
        alert = {
            "id": alert_id,
            "workspace_id": workspace_id,
            "type": "anomaly",
            "metric_type": metric_type.value,
            "severity": "warning" if z_score < 4 else "critical",
            "message": f"Anomaly detected in {metric_type.value}: current value {current_value:.2f} is {z_score:.1f} standard deviations from mean {mean_value:.2f}",
            "details": {
                "current_value": current_value,
                "mean_value": mean_value,
                "std_dev": std_dev,
                "z_score": z_score
            },
            "timestamp": datetime.utcnow().isoformat(),
            "acknowledged": False
        }
        
        # Store alert
        await redis_client.set(
            f"alert:{alert_id}",
            json.dumps(alert),
            ex=86400 * 7  # 7 days
        )
        
        # Add to active alerts
        await redis_client.sadd(f"alerts:active:{workspace_id}", alert_id)
        
        # Send real-time notification
        await self._send_alert_notification(workspace_id, alert)
    
    async def _check_alerts(self):
        """Check and process alert conditions"""
        # Get all alert rules
        alert_rules = await self._get_alert_rules()
        
        for rule in alert_rules:
            await self._evaluate_alert_rule(rule)
    
    async def _get_alert_rules(self) -> List[Dict[str, Any]]:
        """Get configured alert rules"""
        # In production, this would fetch from database
        # For now, return default rules
        return [
            {
                "id": "rule_1",
                "metric_type": "clicks",
                "condition": "threshold",
                "operator": "<",
                "value": 100,
                "window": 3600  # 1 hour
            },
            {
                "id": "rule_2",
                "metric_type": "conversions",
                "condition": "rate_change",
                "operator": "<",
                "value": -20,  # 20% decrease
                "window": 7200  # 2 hours
            }
        ]
    
    async def _evaluate_alert_rule(self, rule: Dict[str, Any]):
        """Evaluate a single alert rule"""
        # Implementation would check metrics against rule conditions
        pass
    
    async def _send_alert_notification(self, workspace_id: str, alert: Dict[str, Any]):
        """Send alert notification through WebSocket"""
        from core.websocket import manager as ws_manager
        
        await ws_manager.send_to_channel(
            f"analytics_{workspace_id}",
            {
                "type": "alert",
                "data": alert
            }
        )
    
    async def _get_active_workspaces(self) -> List[str]:
        """Get list of active workspaces"""
        redis_client = self.redis
        
        # Get workspaces with recent activity
        workspaces = set()
        pattern = "metrics:queue:*"
        
        async for key in redis_client.scan_iter(match=pattern):
            parts = key.split(':')
            if len(parts) >= 3:
                workspaces.add(parts[2])
        
        return list(workspaces)
    
    async def _store_aggregated_metric(
        self,
        workspace_id: str,
        metric_type: str,
        values: List[float],
        timestamp: datetime
    ):
        """Store aggregated metric data"""
        redis_client = self.redis
        
        aggregated = {
            "workspace_id": workspace_id,
            "metric_type": metric_type,
            "timestamp": timestamp.isoformat(),
            "value": sum(values),
            "count": len(values),
            "min": min(values) if values else 0,
            "max": max(values) if values else 0,
            "avg": np.mean(values) if values else 0
        }
        
        # Store in history
        history_key = f"metrics:history:{workspace_id}:{metric_type}"
        await redis_client.lpush(
            history_key,
            json.dumps(aggregated)
        )
        await redis_client.ltrim(history_key, 0, 999)
        await redis_client.expire(history_key, 86400 * 30)  # 30 days


# Global service instance
realtime_analytics_service = RealTimeAnalyticsService()