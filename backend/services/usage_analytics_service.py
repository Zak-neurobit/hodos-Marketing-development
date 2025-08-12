"""
Usage Analytics Service
Tracks and analyzes API usage patterns for billing and insights
"""

import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from loguru import logger
import json
from collections import defaultdict
import pandas as pd
import numpy as np

from core.config import settings
from core.database import get_db
from models import User, Workspace
from services.crewai_service import CrewAIService


class UsageMetric(str, Enum):
    """Types of usage metrics tracked"""
    API_CALLS = "api_calls"
    AI_REQUESTS = "ai_requests"
    ML_PREDICTIONS = "ml_predictions"
    WEBHOOK_DELIVERIES = "webhook_deliveries"
    STORAGE_BYTES = "storage_bytes"
    BANDWIDTH_BYTES = "bandwidth_bytes"
    COMPUTE_SECONDS = "compute_seconds"
    CAMPAIGNS_ACTIVE = "campaigns_active"
    EMAILS_SENT = "emails_sent"
    SMS_SENT = "sms_sent"


class UsagePeriod(str, Enum):
    """Time periods for usage aggregation"""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class UsageAnalyticsService:
    """Service for tracking and analyzing API usage"""
    
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        self.crew_service = CrewAIService()
        self.aggregation_interval = 300  # 5 minutes
        self.retention_days = {
            UsagePeriod.HOURLY: 7,
            UsagePeriod.DAILY: 90,
            UsagePeriod.WEEKLY: 365,
            UsagePeriod.MONTHLY: 730,
            UsagePeriod.YEARLY: 3650
        }
        
    async def initialize(self):
        """Initialize the usage analytics service"""
        self.redis = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            decode_responses=True
        )
        
        # Start aggregation worker
        asyncio.create_task(self._aggregation_worker())
        
        # Start cleanup worker
        asyncio.create_task(self._cleanup_worker())
        
        logger.info("Usage analytics service initialized")
        
    async def track_usage(
        self,
        workspace_id: str,
        metric: UsageMetric,
        value: float,
        metadata: Optional[Dict[str, Any]] = None,
        timestamp: Optional[datetime] = None
    ):
        """Track a usage event"""
        
        if timestamp is None:
            timestamp = datetime.utcnow()
            
        # Store raw usage event
        event_key = f"usage:events:{workspace_id}:{metric.value}:{timestamp.strftime('%Y%m%d%H')}"
        event_data = {
            "value": value,
            "timestamp": timestamp.isoformat(),
            "metadata": json.dumps(metadata or {})
        }
        
        await self.redis.zadd(
            event_key,
            {json.dumps(event_data): timestamp.timestamp()}
        )
        await self.redis.expire(event_key, 86400 * 7)  # 7 days
        
        # Update real-time counters
        for period in [UsagePeriod.HOURLY, UsagePeriod.DAILY]:
            counter_key = self._get_counter_key(workspace_id, metric, period, timestamp)
            await self.redis.hincrbyfloat(counter_key, "total", value)
            await self.redis.hincrby(counter_key, "count", 1)
            
            # Set expiry
            ttl = self.retention_days[period] * 86400
            await self.redis.expire(counter_key, ttl)
            
    async def get_usage_summary(
        self,
        workspace_id: str,
        period: UsagePeriod = UsagePeriod.DAILY,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        metrics: Optional[List[UsageMetric]] = None
    ) -> Dict[str, Any]:
        """Get usage summary for a workspace"""
        
        if end_date is None:
            end_date = datetime.utcnow()
        if start_date is None:
            if period == UsagePeriod.HOURLY:
                start_date = end_date - timedelta(days=1)
            elif period == UsagePeriod.DAILY:
                start_date = end_date - timedelta(days=30)
            elif period == UsagePeriod.WEEKLY:
                start_date = end_date - timedelta(days=90)
            elif period == UsagePeriod.MONTHLY:
                start_date = end_date - timedelta(days=365)
            else:
                start_date = end_date - timedelta(days=365)
                
        if metrics is None:
            metrics = list(UsageMetric)
            
        summary = {
            "workspace_id": workspace_id,
            "period": period.value,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "metrics": {}
        }
        
        for metric in metrics:
            metric_data = await self._get_metric_data(
                workspace_id, metric, period, start_date, end_date
            )
            
            summary["metrics"][metric.value] = {
                "total": sum(d["value"] for d in metric_data),
                "count": len(metric_data),
                "average": np.mean([d["value"] for d in metric_data]) if metric_data else 0,
                "peak": max([d["value"] for d in metric_data]) if metric_data else 0,
                "data": metric_data
            }
            
        # Add AI insights
        summary["insights"] = await self._generate_usage_insights(summary)
        
        return summary
        
    async def get_usage_trends(
        self,
        workspace_id: str,
        metric: UsageMetric,
        period: UsagePeriod = UsagePeriod.DAILY,
        lookback_days: int = 30
    ) -> Dict[str, Any]:
        """Analyze usage trends for a specific metric"""
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=lookback_days)
        
        # Get historical data
        data = await self._get_metric_data(
            workspace_id, metric, period, start_date, end_date
        )
        
        if not data:
            return {
                "metric": metric.value,
                "trend": "stable",
                "change_percentage": 0,
                "forecast": []
            }
            
        # Convert to pandas for analysis
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.set_index('timestamp', inplace=True)
        df.sort_index(inplace=True)
        
        # Calculate trend
        if len(df) < 2:
            trend = "stable"
            change_percentage = 0
        else:
            # Linear regression for trend
            x = np.arange(len(df))
            y = df['value'].values
            slope, intercept = np.polyfit(x, y, 1)
            
            if slope > 0.1:
                trend = "increasing"
            elif slope < -0.1:
                trend = "decreasing"
            else:
                trend = "stable"
                
            # Calculate percentage change
            first_half_mean = df['value'][:len(df)//2].mean()
            second_half_mean = df['value'][len(df)//2:].mean()
            
            if first_half_mean > 0:
                change_percentage = ((second_half_mean - first_half_mean) / first_half_mean) * 100
            else:
                change_percentage = 100 if second_half_mean > 0 else 0
                
        # Simple forecast (next 7 periods)
        forecast = []
        if len(df) >= 7:
            # Use simple moving average
            last_values = df['value'].tail(7).values
            avg = np.mean(last_values)
            std = np.std(last_values)
            
            for i in range(7):
                forecast_date = end_date + timedelta(days=i+1)
                forecast_value = avg + (slope * i) if trend != "stable" else avg
                
                forecast.append({
                    "timestamp": forecast_date.isoformat(),
                    "value": max(0, forecast_value),
                    "confidence_low": max(0, forecast_value - std),
                    "confidence_high": forecast_value + std
                })
                
        return {
            "metric": metric.value,
            "period": period.value,
            "trend": trend,
            "change_percentage": round(change_percentage, 2),
            "current_value": df['value'].iloc[-1] if len(df) > 0 else 0,
            "average_value": df['value'].mean(),
            "peak_value": df['value'].max(),
            "forecast": forecast
        }
        
    async def get_usage_breakdown(
        self,
        workspace_id: str,
        group_by: str = "endpoint",
        period: UsagePeriod = UsagePeriod.DAILY,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Get usage breakdown by various dimensions"""
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)
        
        breakdown_key = f"usage:breakdown:{workspace_id}:{group_by}:{period.value}"
        cached = await self.redis.get(breakdown_key)
        
        if cached:
            return json.loads(cached)
            
        breakdown = {
            "group_by": group_by,
            "period": period.value,
            "data": []
        }
        
        if group_by == "endpoint":
            # Get endpoint usage from rate limiter data
            pattern = f"usage:analytics:{workspace_id}:*"
            endpoint_usage = defaultdict(int)
            
            async for key in self.redis.scan_iter(match=pattern):
                data = await self.redis.hgetall(key)
                if "endpoints" in data:
                    endpoints = json.loads(data["endpoints"])
                    for endpoint, count in endpoints.items():
                        endpoint_usage[endpoint] += count
                        
            # Sort and limit
            sorted_endpoints = sorted(
                endpoint_usage.items(),
                key=lambda x: x[1],
                reverse=True
            )[:limit]
            
            total = sum(count for _, count in sorted_endpoints)
            
            for endpoint, count in sorted_endpoints:
                breakdown["data"].append({
                    "name": endpoint,
                    "value": count,
                    "percentage": (count / total * 100) if total > 0 else 0
                })
                
        elif group_by == "metric":
            # Get usage by metric type
            for metric in UsageMetric:
                metric_data = await self._get_metric_data(
                    workspace_id, metric, period, start_date, end_date
                )
                total = sum(d["value"] for d in metric_data)
                
                if total > 0:
                    breakdown["data"].append({
                        "name": metric.value,
                        "value": total,
                        "count": len(metric_data)
                    })
                    
            # Sort by value
            breakdown["data"].sort(key=lambda x: x["value"], reverse=True)
            breakdown["data"] = breakdown["data"][:limit]
            
        elif group_by == "time":
            # Get usage by time of day
            hourly_usage = defaultdict(lambda: {"count": 0, "value": 0})
            
            for metric in [UsageMetric.API_CALLS, UsageMetric.AI_REQUESTS]:
                metric_data = await self._get_metric_data(
                    workspace_id, metric, UsagePeriod.HOURLY, start_date, end_date
                )
                
                for item in metric_data:
                    hour = datetime.fromisoformat(item["timestamp"]).hour
                    hourly_usage[hour]["count"] += 1
                    hourly_usage[hour]["value"] += item["value"]
                    
            for hour in range(24):
                data = hourly_usage[hour]
                breakdown["data"].append({
                    "hour": hour,
                    "value": data["value"],
                    "count": data["count"],
                    "average": data["value"] / data["count"] if data["count"] > 0 else 0
                })
                
        # Cache for 1 hour
        await self.redis.setex(
            breakdown_key,
            3600,
            json.dumps(breakdown, default=str)
        )
        
        return breakdown
        
    async def get_usage_alerts(
        self,
        workspace_id: str
    ) -> List[Dict[str, Any]]:
        """Get usage alerts and anomalies"""
        
        alerts = []
        
        # Check for quota approaching
        quota_alerts = await self._check_quota_alerts(workspace_id)
        alerts.extend(quota_alerts)
        
        # Check for unusual spikes
        spike_alerts = await self._check_usage_spikes(workspace_id)
        alerts.extend(spike_alerts)
        
        # Check for trending issues
        trend_alerts = await self._check_trend_alerts(workspace_id)
        alerts.extend(trend_alerts)
        
        # Sort by severity
        severity_order = {"critical": 0, "warning": 1, "info": 2}
        alerts.sort(key=lambda x: severity_order.get(x["severity"], 3))
        
        return alerts
        
    async def export_usage_data(
        self,
        workspace_id: str,
        format: str = "csv",
        period: UsagePeriod = UsagePeriod.DAILY,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> bytes:
        """Export usage data in various formats"""
        
        summary = await self.get_usage_summary(
            workspace_id, period, start_date, end_date
        )
        
        if format == "csv":
            # Create CSV data
            rows = []
            headers = ["Timestamp", "Metric", "Value", "Count"]
            rows.append(",".join(headers))
            
            for metric_name, metric_data in summary["metrics"].items():
                for item in metric_data["data"]:
                    row = [
                        item["timestamp"],
                        metric_name,
                        str(item["value"]),
                        "1"
                    ]
                    rows.append(",".join(row))
                    
            return "\n".join(rows).encode()
            
        elif format == "json":
            return json.dumps(summary, indent=2, default=str).encode()
            
        else:
            raise ValueError(f"Unsupported format: {format}")
            
    async def _get_metric_data(
        self,
        workspace_id: str,
        metric: UsageMetric,
        period: UsagePeriod,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """Get metric data for a time range"""
        
        data = []
        current = start_date
        
        while current <= end_date:
            counter_key = self._get_counter_key(workspace_id, metric, period, current)
            counter_data = await self.redis.hgetall(counter_key)
            
            if counter_data:
                value = float(counter_data.get("total", 0))
                count = int(counter_data.get("count", 0))
                
                if value > 0:
                    data.append({
                        "timestamp": current.isoformat(),
                        "value": value,
                        "count": count
                    })
                    
            # Move to next period
            if period == UsagePeriod.HOURLY:
                current += timedelta(hours=1)
            elif period == UsagePeriod.DAILY:
                current += timedelta(days=1)
            elif period == UsagePeriod.WEEKLY:
                current += timedelta(weeks=1)
            elif period == UsagePeriod.MONTHLY:
                current += timedelta(days=30)
            else:
                current += timedelta(days=365)
                
        return data
        
    def _get_counter_key(
        self,
        workspace_id: str,
        metric: UsageMetric,
        period: UsagePeriod,
        timestamp: datetime
    ) -> str:
        """Generate Redis key for usage counter"""
        
        if period == UsagePeriod.HOURLY:
            time_key = timestamp.strftime("%Y%m%d%H")
        elif period == UsagePeriod.DAILY:
            time_key = timestamp.strftime("%Y%m%d")
        elif period == UsagePeriod.WEEKLY:
            time_key = timestamp.strftime("%Y%W")
        elif period == UsagePeriod.MONTHLY:
            time_key = timestamp.strftime("%Y%m")
        else:
            time_key = timestamp.strftime("%Y")
            
        return f"usage:counter:{workspace_id}:{metric.value}:{period.value}:{time_key}"
        
    async def _generate_usage_insights(
        self,
        summary: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate AI-powered usage insights"""
        
        insights = []
        
        # Analyze patterns with CrewAI
        analysis_prompt = f"""
        Analyze the following API usage data and provide insights:
        
        Period: {summary['period']}
        Timeframe: {summary['start_date']} to {summary['end_date']}
        
        Metrics Summary:
        {json.dumps(summary['metrics'], indent=2)}
        
        Please identify:
        1. Unusual patterns or anomalies
        2. Optimization opportunities
        3. Cost-saving recommendations
        4. Performance insights
        """
        
        ai_insights = await self.crew_service.analyze_data(
            data=summary,
            analysis_type="usage_patterns",
            prompt=analysis_prompt
        )
        
        # Parse AI insights
        if ai_insights.get("patterns"):
            for pattern in ai_insights["patterns"]:
                insights.append({
                    "type": "pattern",
                    "title": pattern.get("title", "Usage Pattern Detected"),
                    "description": pattern.get("description"),
                    "severity": pattern.get("severity", "info"),
                    "recommendations": pattern.get("recommendations", [])
                })
                
        # Add standard insights based on data
        for metric_name, metric_data in summary["metrics"].items():
            if metric_data["total"] > 0:
                # Check for high usage
                if metric_name == "api_calls" and metric_data["average"] > 1000:
                    insights.append({
                        "type": "high_usage",
                        "title": "High API Usage Detected",
                        "description": f"Average of {metric_data['average']:.0f} API calls per period",
                        "severity": "warning",
                        "recommendations": [
                            "Consider implementing caching",
                            "Review API call patterns for optimization",
                            "Upgrade to a higher tier for better limits"
                        ]
                    })
                    
        return insights
        
    async def _check_quota_alerts(
        self,
        workspace_id: str
    ) -> List[Dict[str, Any]]:
        """Check for quota-related alerts"""
        
        alerts = []
        
        # TODO: Get actual quotas from workspace/subscription
        quotas = {
            UsageMetric.API_CALLS: 100000,
            UsageMetric.AI_REQUESTS: 1000,
            UsageMetric.WEBHOOK_DELIVERIES: 10000
        }
        
        for metric, quota in quotas.items():
            # Get current month usage
            current_usage = await self._get_current_month_usage(workspace_id, metric)
            
            usage_percentage = (current_usage / quota * 100) if quota > 0 else 0
            
            if usage_percentage >= 90:
                alerts.append({
                    "type": "quota",
                    "severity": "critical",
                    "title": f"{metric.value} Quota Almost Exceeded",
                    "description": f"Used {usage_percentage:.1f}% of monthly quota ({current_usage}/{quota})",
                    "metric": metric.value,
                    "current_usage": current_usage,
                    "quota": quota,
                    "percentage": usage_percentage
                })
            elif usage_percentage >= 75:
                alerts.append({
                    "type": "quota",
                    "severity": "warning",
                    "title": f"{metric.value} Quota Warning",
                    "description": f"Used {usage_percentage:.1f}% of monthly quota",
                    "metric": metric.value,
                    "current_usage": current_usage,
                    "quota": quota,
                    "percentage": usage_percentage
                })
                
        return alerts
        
    async def _check_usage_spikes(
        self,
        workspace_id: str
    ) -> List[Dict[str, Any]]:
        """Check for unusual usage spikes"""
        
        alerts = []
        
        for metric in [UsageMetric.API_CALLS, UsageMetric.AI_REQUESTS]:
            # Get last 24 hours of hourly data
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=1)
            
            data = await self._get_metric_data(
                workspace_id, metric, UsagePeriod.HOURLY, start_date, end_date
            )
            
            if len(data) < 3:
                continue
                
            values = [d["value"] for d in data]
            mean = np.mean(values)
            std = np.std(values)
            
            # Check for spikes (> 3 standard deviations)
            for item in data[-3:]:  # Check last 3 hours
                if item["value"] > mean + (3 * std):
                    alerts.append({
                        "type": "spike",
                        "severity": "warning",
                        "title": f"Unusual {metric.value} Spike Detected",
                        "description": f"Usage of {item['value']:.0f} is {((item['value'] - mean) / mean * 100):.1f}% above average",
                        "metric": metric.value,
                        "timestamp": item["timestamp"],
                        "value": item["value"],
                        "average": mean
                    })
                    
        return alerts
        
    async def _check_trend_alerts(
        self,
        workspace_id: str
    ) -> List[Dict[str, Any]]:
        """Check for concerning trends"""
        
        alerts = []
        
        for metric in UsageMetric:
            trends = await self.get_usage_trends(workspace_id, metric)
            
            # Alert on rapid increases
            if trends["trend"] == "increasing" and trends["change_percentage"] > 50:
                alerts.append({
                    "type": "trend",
                    "severity": "info",
                    "title": f"Rapid {metric.value} Growth",
                    "description": f"Usage increased by {trends['change_percentage']:.1f}% over the last 30 days",
                    "metric": metric.value,
                    "trend": trends["trend"],
                    "change_percentage": trends["change_percentage"]
                })
                
        return alerts
        
    async def _get_current_month_usage(
        self,
        workspace_id: str,
        metric: UsageMetric
    ) -> float:
        """Get current month's usage for a metric"""
        
        start_date = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
        end_date = datetime.utcnow()
        
        data = await self._get_metric_data(
            workspace_id, metric, UsagePeriod.DAILY, start_date, end_date
        )
        
        return sum(d["value"] for d in data)
        
    async def _aggregation_worker(self):
        """Worker to aggregate usage data periodically"""
        
        while True:
            try:
                await asyncio.sleep(self.aggregation_interval)
                
                # Aggregate hourly data into daily
                await self._aggregate_period(UsagePeriod.HOURLY, UsagePeriod.DAILY)
                
                # Aggregate daily data into weekly
                await self._aggregate_period(UsagePeriod.DAILY, UsagePeriod.WEEKLY)
                
                # Aggregate weekly data into monthly
                await self._aggregate_period(UsagePeriod.WEEKLY, UsagePeriod.MONTHLY)
                
            except Exception as e:
                logger.error(f"Error in aggregation worker: {str(e)}")
                
    async def _aggregate_period(
        self,
        source_period: UsagePeriod,
        target_period: UsagePeriod
    ):
        """Aggregate data from one period to another"""
        
        # Implementation depends on specific aggregation logic
        pass
        
    async def _cleanup_worker(self):
        """Worker to clean up old usage data"""
        
        while True:
            try:
                # Run cleanup once per day
                await asyncio.sleep(86400)
                
                for period, retention_days in self.retention_days.items():
                    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
                    
                    # Delete old data
                    pattern = f"usage:counter:*:{period.value}:*"
                    deleted = 0
                    
                    async for key in self.redis.scan_iter(match=pattern):
                        # Extract timestamp from key
                        parts = key.split(":")
                        if len(parts) >= 5:
                            time_key = parts[-1]
                            
                            # Check if it's older than retention period
                            # (Implementation depends on time_key format)
                            
                            # Delete if old
                            # await self.redis.delete(key)
                            # deleted += 1
                            
                    logger.info(f"Cleaned up {deleted} old {period.value} usage records")
                    
            except Exception as e:
                logger.error(f"Error in cleanup worker: {str(e)}")


# Global usage analytics service instance
usage_analytics_service = UsageAnalyticsService()