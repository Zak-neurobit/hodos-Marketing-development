"""Automated Metrics Collection and Alerting Service for HODOS Success Metrics.

Provides comprehensive automation for:
- Scheduled metrics calculation and updates
- Real-time alerting and notifications
- Automated reporting and insights generation  
- Integration with external data sources
- Escalation and incident management
- Performance monitoring and optimization
"""

import asyncio
import logging
from datetime import datetime, date, timedelta, time
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
import json
from dataclasses import dataclass, asdict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, desc, and_

from ..core.database import get_db
from ..core.metrics import metrics_manager
from ..models.success_metrics import (
    SuccessMetric,
    MetricMeasurement,
    Phase2Metrics,
    Phase3Metrics,
    RiskIndicator,
    RiskLevel,
    MetricStatus
)
from .success_metrics_service import SuccessMetricsService

logger = logging.getLogger(__name__)


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NotificationChannel(str, Enum):
    EMAIL = "email"
    SLACK = "slack"
    SMS = "sms"
    WEBHOOK = "webhook"
    DASHBOARD = "dashboard"


@dataclass
class MetricAlert:
    """Represents a metric alert/notification."""
    alert_id: str
    metric_id: str
    metric_name: str
    alert_type: str  # threshold, trend, anomaly
    severity: AlertSeverity
    message: str
    current_value: float
    threshold_value: Optional[float]
    triggered_at: datetime
    channels: List[NotificationChannel]
    metadata: Dict[str, Any]
    is_resolved: bool = False
    resolved_at: Optional[datetime] = None


@dataclass
class ScheduledTask:
    """Represents a scheduled metrics task."""
    task_id: str
    task_name: str
    task_function: str
    schedule_type: str  # hourly, daily, weekly, monthly
    schedule_time: time
    enabled: bool
    last_run: Optional[datetime]
    next_run: datetime
    parameters: Dict[str, Any]


class MetricsAutomationService:
    """Automated metrics collection and alerting service."""

    def __init__(self):
        self.scheduled_tasks: Dict[str, ScheduledTask] = {}
        self.alert_handlers: Dict[AlertSeverity, List[Callable]] = {
            AlertSeverity.LOW: [],
            AlertSeverity.MEDIUM: [],
            AlertSeverity.HIGH: [],
            AlertSeverity.CRITICAL: []
        }
        self.notification_channels: Dict[NotificationChannel, Callable] = {}
        self.is_running = False
        self._setup_default_tasks()
        self._setup_default_handlers()

    def _setup_default_tasks(self):
        """Set up default scheduled tasks."""
        now = datetime.now()
        
        # Daily metrics calculation at 6 AM
        self.scheduled_tasks["daily_metrics"] = ScheduledTask(
            task_id="daily_metrics",
            task_name="Daily Metrics Calculation",
            task_function="calculate_daily_metrics",
            schedule_type="daily",
            schedule_time=time(6, 0),
            enabled=True,
            last_run=None,
            next_run=self._calculate_next_run("daily", time(6, 0)),
            parameters={}
        )

        # Hourly BI updates
        self.scheduled_tasks["hourly_bi"] = ScheduledTask(
            task_id="hourly_bi",
            task_name="Hourly Business Intelligence Update",
            task_function="update_business_intelligence",
            schedule_type="hourly",
            schedule_time=time(0, 0),  # Every hour at :00
            enabled=True,
            last_run=None,
            next_run=now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1),
            parameters={}
        )

        # Risk assessment every 4 hours
        self.scheduled_tasks["risk_assessment"] = ScheduledTask(
            task_id="risk_assessment",
            task_name="Risk Assessment",
            task_function="assess_risks",
            schedule_type="periodic",
            schedule_time=time(0, 0),
            enabled=True,
            last_run=None,
            next_run=now + timedelta(hours=4),
            parameters={"interval_hours": 4}
        )

        # Weekly strategic reports
        self.scheduled_tasks["weekly_report"] = ScheduledTask(
            task_id="weekly_report",
            task_name="Weekly Strategic Report",
            task_function="generate_weekly_report",
            schedule_type="weekly",
            schedule_time=time(8, 0),  # Monday 8 AM
            enabled=True,
            last_run=None,
            next_run=self._calculate_next_run("weekly", time(8, 0)),
            parameters={"day_of_week": 0}  # Monday
        )

    def _setup_default_handlers(self):
        """Set up default alert handlers."""
        # Critical alerts require immediate attention
        self.alert_handlers[AlertSeverity.CRITICAL].append(self._handle_critical_alert)
        
        # High alerts need prompt attention
        self.alert_handlers[AlertSeverity.HIGH].append(self._handle_high_alert)
        
        # Medium alerts for monitoring
        self.alert_handlers[AlertSeverity.MEDIUM].append(self._handle_medium_alert)
        
        # Low alerts for logging
        self.alert_handlers[AlertSeverity.LOW].append(self._handle_low_alert)

    def _calculate_next_run(self, schedule_type: str, schedule_time: time) -> datetime:
        """Calculate next run time for a scheduled task."""
        now = datetime.now()
        
        if schedule_type == "daily":
            next_run = now.replace(
                hour=schedule_time.hour,
                minute=schedule_time.minute,
                second=0,
                microsecond=0
            )
            if next_run <= now:
                next_run += timedelta(days=1)
                
        elif schedule_type == "weekly":
            # For weekly tasks, assume Monday = 0
            days_ahead = 0 - now.weekday()  # Monday
            if days_ahead <= 0:
                days_ahead += 7
            next_run = now.replace(
                hour=schedule_time.hour,
                minute=schedule_time.minute,
                second=0,
                microsecond=0
            ) + timedelta(days=days_ahead)
            
        elif schedule_type == "hourly":
            next_run = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
            
        else:  # periodic
            next_run = now + timedelta(hours=1)  # Default to 1 hour
            
        return next_run

    async def start_automation(self):
        """Start the automated metrics collection service."""
        if self.is_running:
            logger.warning("Metrics automation service is already running")
            return

        self.is_running = True
        logger.info("Starting metrics automation service...")

        try:
            await asyncio.gather(
                self._run_scheduler(),
                self._run_health_monitor(),
                return_exceptions=True
            )
        except Exception as e:
            logger.error(f"Error in metrics automation: {e}")
            self.is_running = False
            raise

    async def stop_automation(self):
        """Stop the automated metrics collection service."""
        logger.info("Stopping metrics automation service...")
        self.is_running = False

    async def _run_scheduler(self):
        """Main scheduler loop."""
        while self.is_running:
            try:
                current_time = datetime.now()
                
                # Check each scheduled task
                for task in self.scheduled_tasks.values():
                    if task.enabled and current_time >= task.next_run:
                        await self._execute_scheduled_task(task)

                # Sleep for 60 seconds before next check
                await asyncio.sleep(60)

            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                await asyncio.sleep(60)

    async def _execute_scheduled_task(self, task: ScheduledTask):
        """Execute a scheduled task."""
        try:
            logger.info(f"Executing scheduled task: {task.task_name}")
            
            async with get_db() as db:
                metrics_service = SuccessMetricsService(db)
                
                if task.task_function == "calculate_daily_metrics":
                    await metrics_service.run_daily_metrics_update()
                    
                elif task.task_function == "update_business_intelligence":
                    await metrics_service.update_business_intelligence()
                    
                elif task.task_function == "assess_risks":
                    risks = await metrics_service.assess_risks()
                    await self._process_risk_alerts(risks)
                    
                elif task.task_function == "generate_weekly_report":
                    await self._generate_weekly_report(metrics_service)

            # Update task timing
            task.last_run = datetime.now()
            task.next_run = self._calculate_next_task_run(task)
            
            logger.info(f"Successfully executed task: {task.task_name}")

        except Exception as e:
            logger.error(f"Error executing task {task.task_name}: {e}")
            # Don't update timing on error, will retry

    def _calculate_next_task_run(self, task: ScheduledTask) -> datetime:
        """Calculate the next run time for a task."""
        current_time = datetime.now()
        
        if task.schedule_type == "daily":
            return current_time.replace(
                hour=task.schedule_time.hour,
                minute=task.schedule_time.minute,
                second=0,
                microsecond=0
            ) + timedelta(days=1)
            
        elif task.schedule_type == "hourly":
            return current_time.replace(
                minute=0, second=0, microsecond=0
            ) + timedelta(hours=1)
            
        elif task.schedule_type == "weekly":
            return current_time + timedelta(weeks=1)
            
        elif task.schedule_type == "periodic":
            interval_hours = task.parameters.get("interval_hours", 4)
            return current_time + timedelta(hours=interval_hours)
            
        else:
            return current_time + timedelta(hours=24)  # Default to daily

    async def _process_risk_alerts(self, risks: List[Dict[str, Any]]):
        """Process risk assessments and generate alerts."""
        for risk in risks:
            severity = AlertSeverity(risk.get("severity", "medium"))
            
            alert = MetricAlert(
                alert_id=f"risk_{datetime.now().timestamp()}",
                metric_id="risk_assessment",
                metric_name="Risk Assessment",
                alert_type="risk",
                severity=severity,
                message=risk["message"],
                current_value=risk.get("financial_impact", 0),
                threshold_value=None,
                triggered_at=datetime.now(),
                channels=[NotificationChannel.EMAIL, NotificationChannel.DASHBOARD],
                metadata={
                    "risk_type": risk["risk_type"],
                    "recommended_action": risk["recommended_action"]
                }
            )

            await self._send_alert(alert)

    async def _generate_weekly_report(self, metrics_service: SuccessMetricsService):
        """Generate weekly strategic report."""
        try:
            # Get system health
            health = await metrics_service.get_system_health()
            
            # Get latest metrics
            async with get_db() as db:
                phase2_query = select(Phase2Metrics).order_by(desc(Phase2Metrics.measurement_date)).limit(1)
                phase2_result = await db.execute(phase2_query)
                latest_phase2 = phase2_result.scalar_one_or_none()

            report_data = {
                "report_date": date.today().isoformat(),
                "system_health": health,
                "key_metrics": {
                    "law_firms": latest_phase2.total_law_firms_acquired if latest_phase2 else 0,
                    "mrr": float(latest_phase2.monthly_recurring_revenue) if latest_phase2 else 0,
                    "satisfaction": float(latest_phase2.customer_satisfaction_score) if latest_phase2 and latest_phase2.customer_satisfaction_score else 0
                },
                "recommendations": await self._generate_weekly_recommendations(latest_phase2)
            }

            # Send weekly report
            await self._send_weekly_report(report_data)

        except Exception as e:
            logger.error(f"Error generating weekly report: {e}")

    async def _generate_weekly_recommendations(self, phase2_metrics: Optional[Phase2Metrics]) -> List[str]:
        """Generate weekly strategic recommendations."""
        recommendations = []

        if not phase2_metrics:
            recommendations.append("Insufficient data for analysis - ensure metrics collection is working")
            return recommendations

        # Analyze firm acquisition
        if phase2_metrics.total_law_firms_acquired < 10:
            recommendations.append("Accelerate sales efforts - firm acquisition below target trajectory")
        elif phase2_metrics.total_law_firms_acquired > 20:
            recommendations.append("Excellent firm acquisition progress - prepare for Phase 3 expansion")

        # Analyze revenue
        target_mrr = 250000
        current_mrr = float(phase2_metrics.monthly_recurring_revenue)
        mrr_progress = (current_mrr / target_mrr) * 100

        if mrr_progress < 50:
            recommendations.append("Revenue significantly below target - focus on expansion revenue and higher-value clients")
        elif mrr_progress > 80:
            recommendations.append("Revenue on track - consider accelerating Phase 3 planning")

        # Analyze satisfaction
        if phase2_metrics.customer_satisfaction_score and phase2_metrics.customer_satisfaction_score < 90:
            recommendations.append("Customer satisfaction needs attention - conduct satisfaction surveys and improve support")

        # Analyze platform performance
        if phase2_metrics.uptime_percentage and phase2_metrics.uptime_percentage < 99:
            recommendations.append("Platform performance issues detected - immediate infrastructure review required")

        return recommendations

    async def _run_health_monitor(self):
        """Monitor system health continuously."""
        while self.is_running:
            try:
                async with get_db() as db:
                    metrics_service = SuccessMetricsService(db)
                    health = await metrics_service.get_system_health()

                    # Check for critical health issues
                    if health.get("overall_status") == "critical":
                        alert = MetricAlert(
                            alert_id=f"health_critical_{datetime.now().timestamp()}",
                            metric_id="system_health",
                            metric_name="System Health",
                            alert_type="health",
                            severity=AlertSeverity.CRITICAL,
                            message="System health is critical - immediate attention required",
                            current_value=0,
                            threshold_value=1,
                            triggered_at=datetime.now(),
                            channels=[NotificationChannel.EMAIL, NotificationChannel.SMS],
                            metadata=health
                        )
                        await self._send_alert(alert)

                    # Check for stale data
                    data_freshness = health.get("data_freshness", {})
                    stale_systems = [k for k, v in data_freshness.items() if v == "stale"]
                    
                    if stale_systems:
                        alert = MetricAlert(
                            alert_id=f"data_stale_{datetime.now().timestamp()}",
                            metric_id="data_freshness",
                            metric_name="Data Freshness",
                            alert_type="data_quality",
                            severity=AlertSeverity.HIGH,
                            message=f"Stale data detected in: {', '.join(stale_systems)}",
                            current_value=len(stale_systems),
                            threshold_value=0,
                            triggered_at=datetime.now(),
                            channels=[NotificationChannel.EMAIL, NotificationChannel.DASHBOARD],
                            metadata={"stale_systems": stale_systems}
                        )
                        await self._send_alert(alert)

                # Sleep for 5 minutes between health checks
                await asyncio.sleep(300)

            except Exception as e:
                logger.error(f"Error in health monitor: {e}")
                await asyncio.sleep(60)

    async def _send_alert(self, alert: MetricAlert):
        """Send an alert through configured channels."""
        try:
            logger.info(f"Sending {alert.severity} alert: {alert.message}")

            # Execute alert handlers
            handlers = self.alert_handlers.get(alert.severity, [])
            for handler in handlers:
                try:
                    await handler(alert)
                except Exception as e:
                    logger.error(f"Error in alert handler: {e}")

            # Send through notification channels
            for channel in alert.channels:
                handler = self.notification_channels.get(channel)
                if handler:
                    try:
                        await handler(alert)
                    except Exception as e:
                        logger.error(f"Error sending to {channel}: {e}")

            # Record alert metrics
            metrics_manager.record_business_metric(
                "alert", "automation_service", 1,
                {
                    "severity": alert.severity,
                    "type": alert.alert_type,
                    "metric": alert.metric_name
                }
            )

        except Exception as e:
            logger.error(f"Error sending alert: {e}")

    async def _send_weekly_report(self, report_data: Dict[str, Any]):
        """Send weekly strategic report."""
        try:
            logger.info("Sending weekly strategic report")
            
            # In a real implementation, this would send via email, Slack, etc.
            # For now, just log the report summary
            logger.info(f"Weekly Report Summary: {json.dumps(report_data, indent=2, default=str)}")

            # Record reporting metrics
            metrics_manager.record_business_metric(
                "report", "automation_service", 1,
                {"type": "weekly", "status": "sent"}
            )

        except Exception as e:
            logger.error(f"Error sending weekly report: {e}")

    # Alert Handlers
    async def _handle_critical_alert(self, alert: MetricAlert):
        """Handle critical alerts - require immediate attention."""
        logger.critical(f"CRITICAL ALERT: {alert.message}")
        
        # In production, this would:
        # - Send SMS to executives
        # - Create PagerDuty incident
        # - Send urgent emails
        # - Post to critical Slack channel

    async def _handle_high_alert(self, alert: MetricAlert):
        """Handle high priority alerts."""
        logger.error(f"HIGH ALERT: {alert.message}")
        
        # In production, this would:
        # - Send email to management
        # - Post to team Slack channels
        # - Create tickets in tracking system

    async def _handle_medium_alert(self, alert: MetricAlert):
        """Handle medium priority alerts."""
        logger.warning(f"MEDIUM ALERT: {alert.message}")
        
        # In production, this would:
        # - Send summary emails
        # - Update dashboard notifications
        # - Log for weekly reviews

    async def _handle_low_alert(self, alert: MetricAlert):
        """Handle low priority alerts."""
        logger.info(f"LOW ALERT: {alert.message}")
        
        # In production, this would:
        # - Update dashboard
        # - Include in daily summaries
        # - Log for analysis

    # Configuration Methods
    def add_scheduled_task(self, task: ScheduledTask):
        """Add a new scheduled task."""
        self.scheduled_tasks[task.task_id] = task
        logger.info(f"Added scheduled task: {task.task_name}")

    def remove_scheduled_task(self, task_id: str):
        """Remove a scheduled task."""
        if task_id in self.scheduled_tasks:
            del self.scheduled_tasks[task_id]
            logger.info(f"Removed scheduled task: {task_id}")

    def enable_task(self, task_id: str):
        """Enable a scheduled task."""
        if task_id in self.scheduled_tasks:
            self.scheduled_tasks[task_id].enabled = True
            logger.info(f"Enabled task: {task_id}")

    def disable_task(self, task_id: str):
        """Disable a scheduled task."""
        if task_id in self.scheduled_tasks:
            self.scheduled_tasks[task_id].enabled = False
            logger.info(f"Disabled task: {task_id}")

    def add_alert_handler(self, severity: AlertSeverity, handler: Callable):
        """Add a custom alert handler."""
        self.alert_handlers[severity].append(handler)

    def add_notification_channel(self, channel: NotificationChannel, handler: Callable):
        """Add a notification channel handler."""
        self.notification_channels[channel] = handler

    # Status and Monitoring
    def get_automation_status(self) -> Dict[str, Any]:
        """Get current automation service status."""
        return {
            "is_running": self.is_running,
            "scheduled_tasks": [
                {
                    "task_id": task.task_id,
                    "task_name": task.task_name,
                    "enabled": task.enabled,
                    "next_run": task.next_run.isoformat() if task.next_run else None,
                    "last_run": task.last_run.isoformat() if task.last_run else None
                }
                for task in self.scheduled_tasks.values()
            ],
            "alert_handlers_count": {
                severity.value: len(handlers) 
                for severity, handlers in self.alert_handlers.items()
            },
            "notification_channels": list(self.notification_channels.keys())
        }

    async def trigger_manual_task(self, task_id: str) -> Dict[str, Any]:
        """Manually trigger a scheduled task."""
        if task_id not in self.scheduled_tasks:
            raise ValueError(f"Task {task_id} not found")

        task = self.scheduled_tasks[task_id]
        
        try:
            logger.info(f"Manually triggering task: {task.task_name}")
            await self._execute_scheduled_task(task)
            
            return {
                "status": "success",
                "task_id": task_id,
                "task_name": task.task_name,
                "executed_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error manually triggering task {task_id}: {e}")
            return {
                "status": "error",
                "task_id": task_id,
                "error": str(e),
                "attempted_at": datetime.now().isoformat()
            }


# Global automation service instance
automation_service = MetricsAutomationService()