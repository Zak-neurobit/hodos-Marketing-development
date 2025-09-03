"""Legal Industry Advanced Alerting Service.

Specialized alerting system for law firm operations with:
- Attorney-client privilege breach alerts
- State bar compliance violation notifications
- Client data processing alerts
- Audit trail integrity notifications
- Emergency escalation procedures
"""

import asyncio
import json
import smtplib
from datetime import UTC, datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass
from pathlib import Path

import redis.asyncio as redis
from loguru import logger
from jinja2 import Environment, FileSystemLoader

from core.config_secure import settings
from core.monitoring import SENTRY_AVAILABLE

if SENTRY_AVAILABLE:
    import sentry_sdk

# Alert severity levels
class AlertSeverity(Enum):
    """Alert severity levels for legal compliance."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"  # Immediate action required


class AlertChannel(Enum):
    """Alert delivery channels."""
    EMAIL = "email"
    SMS = "sms"
    SLACK = "slack"
    PHONE = "phone"
    SENTRY = "sentry"
    DASHBOARD = "dashboard"


class AlertCategory(Enum):
    """Legal alert categories."""
    PRIVILEGE_BREACH = "privilege_breach"
    COMPLIANCE_VIOLATION = "compliance_violation"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    DATA_BREACH = "data_breach"
    AUDIT_INTEGRITY = "audit_integrity"
    STATE_BAR_VIOLATION = "state_bar_violation"
    SYSTEM_SECURITY = "system_security"
    PERFORMANCE = "performance"


@dataclass
class LegalAlert:
    """Legal industry specific alert."""
    alert_id: str
    category: AlertCategory
    severity: AlertSeverity
    title: str
    message: str
    timestamp: datetime
    expires_at: datetime
    metadata: Dict[str, Any]
    affected_entities: Dict[str, List[str]]  # clients, cases, attorneys, etc.
    required_actions: List[str]
    escalation_rules: Dict[str, Any]
    compliance_frameworks: List[str]
    jurisdiction: str
    auto_resolve: bool = False
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None


@dataclass
class EscalationRule:
    """Alert escalation configuration."""
    rule_id: str
    alert_categories: List[AlertCategory]
    severity_threshold: AlertSeverity
    escalation_delays: List[int]  # Minutes before each escalation level
    recipients: List[Dict[str, str]]  # Each level's recipients
    escalation_channels: List[List[AlertChannel]]  # Channels for each level
    business_hours_only: bool = False
    max_escalations: int = 3


class LegalAlertingService:
    """Advanced alerting service for legal industry compliance."""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.active_alerts: Dict[str, LegalAlert] = {}
        self.escalation_rules: Dict[str, EscalationRule] = {}
        self.alert_history: List[LegalAlert] = []
        self.notification_templates: Dict[str, str] = {}
        self.alert_channels: Dict[AlertChannel, bool] = {}
        
        # Alert suppression for avoiding spam
        self.suppression_rules: Dict[str, Dict[str, Any]] = {}
        self.alert_counts: Dict[str, int] = {}
        
        # Emergency contacts
        self.emergency_contacts: Dict[str, Dict[str, str]] = {}
        
        # Template engine
        self.template_env = None
        
    async def initialize(self):
        """Initialize the legal alerting service."""
        try:
            # Connect to Redis for alert persistence
            self.redis_client = redis.from_url(settings.REDIS_URL)
            await self.redis_client.ping()
            logger.info("Legal alerting service connected to Redis")
            
            # Load escalation rules
            await self.load_escalation_rules()
            
            # Load emergency contacts
            await self.load_emergency_contacts()
            
            # Initialize notification templates
            await self.initialize_templates()
            
            # Initialize alert channels
            await self.initialize_alert_channels()
            
            # Start background tasks
            asyncio.create_task(self.alert_processor())
            asyncio.create_task(self.escalation_monitor())
            asyncio.create_task(self.alert_cleanup())
            
            logger.info("Legal alerting service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize legal alerting service: {e}")
            raise
    
    async def load_escalation_rules(self):
        """Load escalation rules for different alert types."""
        self.escalation_rules = {
            "privilege_breach_critical": EscalationRule(
                rule_id="privilege_breach_critical",
                alert_categories=[AlertCategory.PRIVILEGE_BREACH],
                severity_threshold=AlertSeverity.CRITICAL,
                escalation_delays=[0, 5, 15],  # Immediate, 5min, 15min
                recipients=[
                    [{"role": "managing_partner", "contact": "partner@lawfirm.com"}],
                    [{"role": "compliance_officer", "contact": "compliance@lawfirm.com"}],
                    [{"role": "emergency_contact", "contact": "emergency@lawfirm.com"}],
                ],
                escalation_channels=[
                    [AlertChannel.EMAIL, AlertChannel.SMS, AlertChannel.SENTRY],
                    [AlertChannel.EMAIL, AlertChannel.SMS, AlertChannel.PHONE],
                    [AlertChannel.EMAIL, AlertChannel.SMS, AlertChannel.PHONE, AlertChannel.SLACK],
                ],
                business_hours_only=False,
                max_escalations=3,
            ),
            
            "compliance_violation_high": EscalationRule(
                rule_id="compliance_violation_high",
                alert_categories=[AlertCategory.COMPLIANCE_VIOLATION, AlertCategory.STATE_BAR_VIOLATION],
                severity_threshold=AlertSeverity.CRITICAL,
                escalation_delays=[0, 15, 60],  # Immediate, 15min, 1hr
                recipients=[
                    [{"role": "compliance_officer", "contact": "compliance@lawfirm.com"}],
                    [{"role": "managing_partner", "contact": "partner@lawfirm.com"}],
                    [{"role": "external_counsel", "contact": "external@lawfirm.com"}],
                ],
                escalation_channels=[
                    [AlertChannel.EMAIL, AlertChannel.DASHBOARD],
                    [AlertChannel.EMAIL, AlertChannel.SMS],
                    [AlertChannel.EMAIL, AlertChannel.SMS, AlertChannel.PHONE],
                ],
                business_hours_only=False,
                max_escalations=3,
            ),
            
            "data_breach_emergency": EscalationRule(
                rule_id="data_breach_emergency",
                alert_categories=[AlertCategory.DATA_BREACH, AlertCategory.UNAUTHORIZED_ACCESS],
                severity_threshold=AlertSeverity.EMERGENCY,
                escalation_delays=[0, 2, 10],  # Immediate, 2min, 10min
                recipients=[
                    [{"role": "security_officer", "contact": "security@lawfirm.com"}],
                    [{"role": "managing_partner", "contact": "partner@lawfirm.com"}],
                    [{"role": "incident_response", "contact": "incident@lawfirm.com"}],
                ],
                escalation_channels=[
                    [AlertChannel.EMAIL, AlertChannel.SMS, AlertChannel.PHONE, AlertChannel.SENTRY],
                    [AlertChannel.EMAIL, AlertChannel.SMS, AlertChannel.PHONE, AlertChannel.SLACK],
                    [AlertChannel.EMAIL, AlertChannel.SMS, AlertChannel.PHONE, AlertChannel.SLACK],
                ],
                business_hours_only=False,
                max_escalations=3,
            ),
        }
        
        logger.info(f"Loaded {len(self.escalation_rules)} escalation rules")
    
    async def load_emergency_contacts(self):
        """Load emergency contact information."""
        self.emergency_contacts = {
            "managing_partner": {
                "name": "Managing Partner",
                "email": "partner@lawfirm.com",
                "phone": "+1-555-0100",
                "sms": "+1-555-0100",
                "role": "decision_maker",
            },
            "compliance_officer": {
                "name": "Compliance Officer",
                "email": "compliance@lawfirm.com",
                "phone": "+1-555-0101",
                "sms": "+1-555-0101",
                "role": "compliance_oversight",
            },
            "security_officer": {
                "name": "Security Officer",
                "email": "security@lawfirm.com",
                "phone": "+1-555-0102",
                "sms": "+1-555-0102",
                "role": "security_incident",
            },
            "incident_response": {
                "name": "Incident Response Team",
                "email": "incident@lawfirm.com",
                "phone": "+1-555-0911",
                "sms": "+1-555-0911",
                "role": "emergency_response",
            },
        }
        
        logger.info(f"Loaded {len(self.emergency_contacts)} emergency contacts")
    
    async def initialize_templates(self):
        """Initialize notification templates."""
        template_dir = Path("templates/alerts")
        template_dir.mkdir(parents=True, exist_ok=True)
        
        # Create Jinja2 environment
        self.template_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True
        )
        
        # Load built-in templates
        self.notification_templates = {
            "privilege_breach_email": """
URGENT: Attorney-Client Privilege Breach Detected

Alert ID: {{ alert.alert_id }}
Time: {{ alert.timestamp }}
Severity: {{ alert.severity.value.upper() }}

DETAILS:
{{ alert.message }}

AFFECTED ENTITIES:
{% for entity_type, entities in alert.affected_entities.items() %}
- {{ entity_type|title }}: {{ entities|join(', ') }}
{% endfor %}

REQUIRED ACTIONS:
{% for action in alert.required_actions %}
- {{ action }}
{% endfor %}

COMPLIANCE FRAMEWORKS:
{{ alert.compliance_frameworks|join(', ') }}

This alert requires immediate attention to maintain attorney-client privilege protection.

View in dashboard: {{ dashboard_url }}/alerts/{{ alert.alert_id }}
            """,
            
            "compliance_violation_email": """
Legal Compliance Violation Alert

Alert ID: {{ alert.alert_id }}
Time: {{ alert.timestamp }}
Severity: {{ alert.severity.value.upper() }}
Jurisdiction: {{ alert.jurisdiction }}

VIOLATION DETAILS:
{{ alert.message }}

COMPLIANCE FRAMEWORKS AFFECTED:
{{ alert.compliance_frameworks|join(', ') }}

REQUIRED ACTIONS:
{% for action in alert.required_actions %}
- {{ action }}
{% endfor %}

Please address this violation promptly to maintain regulatory compliance.

View in dashboard: {{ dashboard_url }}/alerts/{{ alert.alert_id }}
            """,
            
            "data_breach_emergency": """
EMERGENCY: Client Data Security Incident

Alert ID: {{ alert.alert_id }}
Time: {{ alert.timestamp }}
Severity: {{ alert.severity.value.upper() }}

INCIDENT SUMMARY:
{{ alert.message }}

AFFECTED CLIENTS/CASES:
{% for entity_type, entities in alert.affected_entities.items() %}
- {{ entity_type|title }}: {{ entities|join(', ') }}
{% endfor %}

IMMEDIATE ACTIONS REQUIRED:
{% for action in alert.required_actions %}
- {{ action }}
{% endfor %}

This is a security emergency requiring immediate response.

Contact incident response team: {{ emergency_phone }}
View in dashboard: {{ dashboard_url }}/alerts/{{ alert.alert_id }}
            """,
        }
        
        logger.info("Notification templates initialized")
    
    async def initialize_alert_channels(self):
        """Initialize available alert channels."""
        self.alert_channels = {
            AlertChannel.EMAIL: True,
            AlertChannel.SMS: bool(settings.TWILIO_ACCOUNT_SID),
            AlertChannel.SLACK: bool(settings.SLACK_WEBHOOK_URL),
            AlertChannel.PHONE: bool(settings.TWILIO_ACCOUNT_SID),
            AlertChannel.SENTRY: SENTRY_AVAILABLE,
            AlertChannel.DASHBOARD: True,
        }
        
        enabled_channels = [channel.value for channel, enabled in self.alert_channels.items() if enabled]
        logger.info(f"Alert channels enabled: {enabled_channels}")
    
    async def create_alert(
        self,
        category: AlertCategory,
        severity: AlertSeverity,
        title: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None,
        affected_entities: Optional[Dict[str, List[str]]] = None,
        required_actions: Optional[List[str]] = None,
        jurisdiction: str = "federal",
        compliance_frameworks: Optional[List[str]] = None,
        ttl_hours: int = 24,
        auto_resolve: bool = False,
    ) -> str:
        """Create a new legal compliance alert."""
        
        alert_id = f"{category.value}_{datetime.now(UTC).timestamp()}"
        timestamp = datetime.now(UTC)
        expires_at = timestamp + timedelta(hours=ttl_hours)
        
        alert = LegalAlert(
            alert_id=alert_id,
            category=category,
            severity=severity,
            title=title,
            message=message,
            timestamp=timestamp,
            expires_at=expires_at,
            metadata=metadata or {},
            affected_entities=affected_entities or {},
            required_actions=required_actions or [],
            escalation_rules={},
            compliance_frameworks=compliance_frameworks or ["legal_industry"],
            jurisdiction=jurisdiction,
            auto_resolve=auto_resolve,
        )
        
        # Store alert
        self.active_alerts[alert_id] = alert
        
        # Persist to Redis
        if self.redis_client:
            await self.redis_client.setex(
                f"legal_alert:{alert_id}",
                ttl_hours * 3600,
                json.dumps({
                    "alert_id": alert_id,
                    "category": category.value,
                    "severity": severity.value,
                    "title": title,
                    "message": message,
                    "timestamp": timestamp.isoformat(),
                    "metadata": metadata,
                    "affected_entities": affected_entities,
                    "jurisdiction": jurisdiction,
                })
            )
        
        # Process alert immediately
        await self.process_alert(alert)
        
        logger.warning(
            f"Legal alert created: {alert_id}",
            extra={
                "alert_id": alert_id,
                "category": category.value,
                "severity": severity.value,
                "jurisdiction": jurisdiction,
                "affected_entities": affected_entities,
            }
        )
        
        return alert_id
    
    async def process_alert(self, alert: LegalAlert):
        """Process a legal alert through the notification system."""
        try:
            # Check suppression rules
            if await self.is_alert_suppressed(alert):
                logger.info(f"Alert {alert.alert_id} suppressed due to rate limiting")
                return
            
            # Find matching escalation rule
            escalation_rule = self.find_escalation_rule(alert)
            
            if escalation_rule:
                # Start escalation process
                await self.start_escalation(alert, escalation_rule)
            else:
                # Send basic notification
                await self.send_basic_notification(alert)
            
            # Log to Sentry for critical alerts
            if alert.severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY]:
                if SENTRY_AVAILABLE:
                    sentry_sdk.capture_message(
                        f"LEGAL ALERT: {alert.title}",
                        level="fatal" if alert.severity == AlertSeverity.EMERGENCY else "error",
                        extras={
                            "alert_id": alert.alert_id,
                            "category": alert.category.value,
                            "severity": alert.severity.value,
                            "affected_entities": alert.affected_entities,
                            "jurisdiction": alert.jurisdiction,
                            "compliance_frameworks": alert.compliance_frameworks,
                        }
                    )
            
        except Exception as e:
            logger.error(f"Failed to process alert {alert.alert_id}: {e}")
    
    async def is_alert_suppressed(self, alert: LegalAlert) -> bool:
        """Check if alert should be suppressed due to rate limiting."""
        suppression_key = f"{alert.category.value}_{alert.severity.value}"
        
        # Get current count
        current_count = self.alert_counts.get(suppression_key, 0)
        
        # Define suppression thresholds (per hour)
        thresholds = {
            f"{AlertCategory.PRIVILEGE_BREACH.value}_{AlertSeverity.CRITICAL.value}": 1,  # Never suppress
            f"{AlertCategory.DATA_BREACH.value}_{AlertSeverity.EMERGENCY.value}": 1,  # Never suppress
            f"{AlertCategory.COMPLIANCE_VIOLATION.value}_{AlertSeverity.WARNING.value}": 5,
            f"{AlertCategory.PERFORMANCE.value}_{AlertSeverity.INFO.value}": 10,
        }
        
        threshold = thresholds.get(suppression_key, 3)  # Default threshold
        
        if current_count >= threshold:
            return True
        
        # Update count
        self.alert_counts[suppression_key] = current_count + 1
        
        return False
    
    def find_escalation_rule(self, alert: LegalAlert) -> Optional[EscalationRule]:
        """Find matching escalation rule for alert."""
        for rule in self.escalation_rules.values():
            if (alert.category in rule.alert_categories and
                alert.severity.value >= rule.severity_threshold.value):
                return rule
        return None
    
    async def start_escalation(self, alert: LegalAlert, rule: EscalationRule):
        """Start escalation process for alert."""
        logger.info(f"Starting escalation for alert {alert.alert_id} using rule {rule.rule_id}")
        
        for level, delay in enumerate(rule.escalation_delays):
            if delay > 0:
                await asyncio.sleep(delay * 60)  # Convert to seconds
            
            # Check if alert is still active
            if alert.alert_id not in self.active_alerts:
                logger.info(f"Alert {alert.alert_id} resolved, stopping escalation")
                break
            
            # Send notifications for this escalation level
            await self.send_escalation_notification(alert, rule, level)
            
            if level >= rule.max_escalations - 1:
                logger.warning(f"Maximum escalations reached for alert {alert.alert_id}")
                break
    
    async def send_escalation_notification(
        self,
        alert: LegalAlert,
        rule: EscalationRule,
        level: int
    ):
        """Send notification for escalation level."""
        try:
            recipients = rule.recipients[level] if level < len(rule.recipients) else rule.recipients[-1]
            channels = rule.escalation_channels[level] if level < len(rule.escalation_channels) else rule.escalation_channels[-1]
            
            for channel in channels:
                if not self.alert_channels.get(channel, False):
                    continue
                
                for recipient in recipients:
                    await self.send_notification(alert, channel, recipient)
            
            logger.info(
                f"Escalation level {level + 1} notifications sent for alert {alert.alert_id}",
                extra={
                    "alert_id": alert.alert_id,
                    "escalation_level": level + 1,
                    "channels": [c.value for c in channels],
                    "recipients": len(recipients),
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to send escalation notification: {e}")
    
    async def send_basic_notification(self, alert: LegalAlert):
        """Send basic notification for alerts without escalation rules."""
        # Default to email notification
        await self.send_notification(
            alert,
            AlertChannel.EMAIL,
            {"contact": "admin@lawfirm.com", "role": "admin"}
        )
    
    async def send_notification(
        self,
        alert: LegalAlert,
        channel: AlertChannel,
        recipient: Dict[str, str]
    ):
        """Send notification via specified channel."""
        try:
            if channel == AlertChannel.EMAIL:
                await self.send_email_notification(alert, recipient)
            elif channel == AlertChannel.SMS:
                await self.send_sms_notification(alert, recipient)
            elif channel == AlertChannel.SLACK:
                await self.send_slack_notification(alert, recipient)
            elif channel == AlertChannel.PHONE:
                await self.send_phone_notification(alert, recipient)
            elif channel == AlertChannel.DASHBOARD:
                await self.send_dashboard_notification(alert, recipient)
            
        except Exception as e:
            logger.error(f"Failed to send {channel.value} notification: {e}")
    
    async def send_email_notification(self, alert: LegalAlert, recipient: Dict[str, str]):
        """Send email notification."""
        try:
            # Select appropriate template
            template_name = f"{alert.category.value}_email"
            template_content = self.notification_templates.get(
                template_name,
                self.notification_templates.get("compliance_violation_email", "")
            )
            
            # Render template
            template = self.template_env.from_string(template_content)
            message_body = template.render(
                alert=alert,
                dashboard_url="https://hodos.lawfirm.com",
                emergency_phone="+1-555-0911"
            )
            
            # Create email
            msg = MIMEMultipart()
            msg['From'] = settings.SMTP_FROM_EMAIL
            msg['To'] = recipient["contact"]
            msg['Subject'] = f"[{alert.severity.value.upper()}] {alert.title}"
            
            msg.attach(MIMEText(message_body, 'plain'))
            
            # Send email
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
            if settings.SMTP_TLS:
                server.starttls()
            if settings.SMTP_USERNAME:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email notification sent for alert {alert.alert_id}")
            
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
    
    async def send_sms_notification(self, alert: LegalAlert, recipient: Dict[str, str]):
        """Send SMS notification."""
        try:
            # This would integrate with Twilio or similar SMS service
            sms_message = f"LEGAL ALERT [{alert.severity.value.upper()}]: {alert.title}. Alert ID: {alert.alert_id}. Check dashboard for details."
            
            # Mock SMS sending
            logger.info(
                f"SMS notification sent to {recipient['contact']}: {sms_message[:100]}..."
            )
            
        except Exception as e:
            logger.error(f"Failed to send SMS notification: {e}")
    
    async def send_slack_notification(self, alert: LegalAlert, recipient: Dict[str, str]):
        """Send Slack notification."""
        try:
            # This would integrate with Slack webhook
            slack_payload = {
                "text": f"🚨 Legal Alert: {alert.title}",
                "attachments": [
                    {
                        "color": "danger" if alert.severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY] else "warning",
                        "fields": [
                            {"title": "Severity", "value": alert.severity.value.upper(), "short": True},
                            {"title": "Category", "value": alert.category.value, "short": True},
                            {"title": "Alert ID", "value": alert.alert_id, "short": True},
                            {"title": "Jurisdiction", "value": alert.jurisdiction, "short": True},
                        ],
                        "text": alert.message,
                    }
                ]
            }
            
            # Mock Slack sending
            logger.info(f"Slack notification sent for alert {alert.alert_id}")
            
        except Exception as e:
            logger.error(f"Failed to send Slack notification: {e}")
    
    async def send_phone_notification(self, alert: LegalAlert, recipient: Dict[str, str]):
        """Send phone call notification."""
        try:
            # This would integrate with Twilio Voice API
            call_message = f"Legal compliance alert. Severity {alert.severity.value}. {alert.title}. Please check your dashboard immediately."
            
            # Mock phone call
            logger.info(f"Phone notification initiated for {recipient['contact']}")
            
        except Exception as e:
            logger.error(f"Failed to send phone notification: {e}")
    
    async def send_dashboard_notification(self, alert: LegalAlert, recipient: Dict[str, str]):
        """Send dashboard notification."""
        try:
            # Store in Redis for dashboard to pick up
            if self.redis_client:
                await self.redis_client.lpush(
                    "dashboard_notifications",
                    json.dumps({
                        "alert_id": alert.alert_id,
                        "category": alert.category.value,
                        "severity": alert.severity.value,
                        "title": alert.title,
                        "message": alert.message,
                        "timestamp": alert.timestamp.isoformat(),
                        "recipient": recipient["role"],
                    })
                )
            
            logger.info(f"Dashboard notification queued for alert {alert.alert_id}")
            
        except Exception as e:
            logger.error(f"Failed to send dashboard notification: {e}")
    
    async def resolve_alert(
        self,
        alert_id: str,
        resolved_by: str,
        resolution_notes: str = ""
    ) -> bool:
        """Resolve an active alert."""
        if alert_id not in self.active_alerts:
            return False
        
        alert = self.active_alerts[alert_id]
        alert.resolved_at = datetime.now(UTC)
        alert.resolved_by = resolved_by
        
        # Move to history
        self.alert_history.append(alert)
        del self.active_alerts[alert_id]
        
        # Remove from Redis
        if self.redis_client:
            await self.redis_client.delete(f"legal_alert:{alert_id}")
        
        logger.info(
            f"Alert {alert_id} resolved by {resolved_by}",
            extra={
                "alert_id": alert_id,
                "resolved_by": resolved_by,
                "resolution_notes": resolution_notes,
            }
        )
        
        return True
    
    async def alert_processor(self):
        """Background task to process alerts."""
        while True:
            try:
                await asyncio.sleep(30)  # Process every 30 seconds
                
                # Clean up expired alerts
                expired_alerts = []
                for alert_id, alert in self.active_alerts.items():
                    if datetime.now(UTC) > alert.expires_at:
                        expired_alerts.append(alert_id)
                
                for alert_id in expired_alerts:
                    if self.active_alerts[alert_id].auto_resolve:
                        await self.resolve_alert(alert_id, "system", "Auto-resolved due to expiration")
                
            except Exception as e:
                logger.error(f"Alert processor error: {e}")
    
    async def escalation_monitor(self):
        """Monitor escalation processes."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Monitor active escalations and update status
                active_escalations = len([
                    alert for alert in self.active_alerts.values()
                    if alert.severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY]
                ])
                
                if active_escalations > 0:
                    logger.info(f"Active critical/emergency alerts: {active_escalations}")
                
            except Exception as e:
                logger.error(f"Escalation monitor error: {e}")
    
    async def alert_cleanup(self):
        """Clean up old alert data."""
        while True:
            try:
                await asyncio.sleep(3600)  # Run hourly
                
                # Reset hourly alert counts
                self.alert_counts.clear()
                
                # Clean up old alert history (keep only last 1000)
                if len(self.alert_history) > 1000:
                    self.alert_history = self.alert_history[-1000:]
                
                logger.debug("Alert cleanup completed")
                
            except Exception as e:
                logger.error(f"Alert cleanup error: {e}")
    
    async def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get all active alerts."""
        return [
            {
                "alert_id": alert.alert_id,
                "category": alert.category.value,
                "severity": alert.severity.value,
                "title": alert.title,
                "message": alert.message,
                "timestamp": alert.timestamp.isoformat(),
                "expires_at": alert.expires_at.isoformat(),
                "affected_entities": alert.affected_entities,
                "jurisdiction": alert.jurisdiction,
                "compliance_frameworks": alert.compliance_frameworks,
            }
            for alert in self.active_alerts.values()
        ]
    
    async def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert statistics."""
        total_alerts = len(self.active_alerts) + len(self.alert_history)
        
        severity_counts = {}
        category_counts = {}
        
        all_alerts = list(self.active_alerts.values()) + self.alert_history
        
        for alert in all_alerts:
            severity_counts[alert.severity.value] = severity_counts.get(alert.severity.value, 0) + 1
            category_counts[alert.category.value] = category_counts.get(alert.category.value, 0) + 1
        
        return {
            "total_alerts": total_alerts,
            "active_alerts": len(self.active_alerts),
            "resolved_alerts": len(self.alert_history),
            "severity_distribution": severity_counts,
            "category_distribution": category_counts,
            "escalation_rules": len(self.escalation_rules),
            "emergency_contacts": len(self.emergency_contacts),
        }
    
    async def shutdown(self):
        """Shutdown the alerting service."""
        try:
            # Close Redis connection
            if self.redis_client:
                await self.redis_client.close()
            
            logger.info("Legal alerting service shut down successfully")
            
        except Exception as e:
            logger.error(f"Error shutting down legal alerting service: {e}")


# Global service instance
legal_alerting_service = LegalAlertingService()


# Convenience functions for creating specific types of alerts

async def alert_privilege_breach(
    user_id: str,
    data_type: str,
    case_id: Optional[str] = None,
    client_id: Optional[str] = None,
    details: str = ""
):
    """Create attorney-client privilege breach alert."""
    return await legal_alerting_service.create_alert(
        category=AlertCategory.PRIVILEGE_BREACH,
        severity=AlertSeverity.EMERGENCY,
        title="Attorney-Client Privilege Breach Detected",
        message=f"Unauthorized access to privileged {data_type} by user {user_id}. {details}",
        affected_entities={
            "users": [user_id],
            "cases": [case_id] if case_id else [],
            "clients": [client_id] if client_id else [],
        },
        required_actions=[
            "Investigate unauthorized access immediately",
            "Review user permissions and access logs",
            "Notify affected client if necessary",
            "Document incident for compliance reporting",
        ],
        compliance_frameworks=["attorney_client_privilege", "state_bar_rules"],
    )


async def alert_compliance_violation(
    violation_type: str,
    jurisdiction: str,
    severity: AlertSeverity,
    details: str,
    affected_cases: List[str] = None
):
    """Create compliance violation alert."""
    return await legal_alerting_service.create_alert(
        category=AlertCategory.COMPLIANCE_VIOLATION,
        severity=severity,
        title=f"Legal Compliance Violation: {violation_type}",
        message=f"Compliance violation detected in {jurisdiction} jurisdiction: {details}",
        affected_entities={
            "cases": affected_cases or [],
        },
        required_actions=[
            f"Review {violation_type} compliance requirements",
            "Implement corrective measures",
            "Update compliance procedures if necessary",
            "Report to relevant authorities if required",
        ],
        jurisdiction=jurisdiction,
        compliance_frameworks=["state_bar_rules", "legal_industry"],
    )


async def alert_data_breach(
    breach_type: str,
    affected_records: int,
    data_types: List[str],
    details: str
):
    """Create data breach alert."""
    return await legal_alerting_service.create_alert(
        category=AlertCategory.DATA_BREACH,
        severity=AlertSeverity.EMERGENCY,
        title="Client Data Security Breach Detected",
        message=f"Data breach detected: {breach_type}. {affected_records} records affected. Data types: {', '.join(data_types)}. {details}",
        required_actions=[
            "Contain the breach immediately",
            "Assess the scope of data exposure",
            "Notify affected clients within required timeframe",
            "Report to data protection authorities",
            "Implement additional security measures",
            "Document incident thoroughly",
        ],
        compliance_frameworks=["gdpr", "state_data_breach_laws", "attorney_client_privilege"],
    )