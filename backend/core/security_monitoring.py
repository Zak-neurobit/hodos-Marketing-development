"""Comprehensive Security Monitoring System.

Real-time security monitoring with metrics, alerting, and analytics.
"""

import asyncio
import json
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Optional

import redis.asyncio as redis
from loguru import logger
from prometheus_client import Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel


class SecurityEventType(str, Enum):
    """Types of security events to monitor."""

    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    INJECTION_ATTEMPT = "injection_attempt"
    XSS_ATTEMPT = "xss_attempt"
    CSRF_VIOLATION = "csrf_violation"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    API_KEY_ABUSE = "api_key_abuse"
    SESSION_HIJACK_ATTEMPT = "session_hijack_attempt"
    DDOS_ATTACK = "ddos_attack"
    BRUTE_FORCE = "brute_force"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    DATA_BREACH_ATTEMPT = "data_breach_attempt"


class ThreatLevel(str, Enum):
    """Security threat levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityEvent(BaseModel):
    """Security event model."""

    event_type: SecurityEventType
    threat_level: ThreatLevel
    timestamp: datetime
    source_ip: str
    user_id: str | None = None
    endpoint: Optional[str] = None
    details: dict[str, Any] = {}
    blocked: bool = False


# Prometheus metrics
security_events_total = Counter(
    "security_events_total",
    "Total security events",
    ["event_type", "threat_level", "blocked"],
)

active_threats = Gauge(
    "active_threats",
    "Currently active security threats",
    ["threat_level"],
)

security_response_time = Histogram(
    "security_response_time_seconds",
    "Time to respond to security events",
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0],
)

blocked_attacks_total = Counter(
    "blocked_attacks_total",
    "Total blocked security attacks",
    ["attack_type"],
)

security_health_score = Gauge(
    "security_health_score",
    "Overall security health score (0-100)",
)

suspicious_ips = Gauge(
    "suspicious_ips_count",
    "Number of IPs flagged as suspicious",
)

failed_auth_rate = Gauge(
    "failed_auth_rate",
    "Failed authentication attempts per minute",
)

api_abuse_incidents = Counter(
    "api_abuse_incidents_total",
    "Total API abuse incidents detected",
)


class SecurityMonitor:
    """Comprehensive security monitoring system."""

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self.redis_client: redis.Redis | None = None
        self.alert_thresholds = {
            "failed_logins": 5,  # Alert after 5 failed logins
            "rate_limit_violations": 10,  # Alert after 10 rate limit hits
            "injection_attempts": 1,  # Alert on first injection attempt
            "suspicious_ips": 20,  # Alert when 20+ suspicious IPs
        }
        self.threat_scores = defaultdict(int)
        self.event_buffer: list[SecurityEvent] = []

    async def initialize(self):
        """Initialize Redis connection and monitoring."""
        if not self.redis_client:
            self.redis_client = await redis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )

        # Start background monitoring tasks
        asyncio.create_task(self._monitor_threats())
        asyncio.create_task(self._calculate_health_score())
        asyncio.create_task(self._cleanup_old_events())

    async def log_event(
        self,
        event_type: SecurityEventType,
        source_ip: str,
        threat_level: ThreatLevel = ThreatLevel.LOW,
        user_id: str | None = None,
        endpoint: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        blocked: bool = False,
    ) -> None:
        """Log a security event."""
        start_time = time.time()

        event = SecurityEvent(
            event_type=event_type,
            threat_level=threat_level,
            timestamp=datetime.now(UTC),
            source_ip=source_ip,
            user_id=user_id,
            endpoint=endpoint,
            details=details or {},
            blocked=blocked,
        )

        # Update metrics
        security_events_total.labels(
            event_type=event_type.value,
            threat_level=threat_level.value,
            blocked=str(blocked),
        ).inc()

        if blocked:
            blocked_attacks_total.labels(attack_type=event_type.value).inc()

        # Store in Redis
        event_key = f"security_event:{event.timestamp.timestamp()}"
        await self.redis_client.setex(
            event_key,
            86400,  # Keep for 24 hours
            event.model_dump_json(),
        )

        # Add to threat tracking
        await self._track_threat(event)

        # Check for alerts
        await self._check_alerts(event)

        # Log to system
        logger.warning(
            f"Security Event: {event_type.value} from {source_ip} "
            f"(threat_level: {threat_level.value}, blocked: {blocked})",
        )

        # Record response time
        security_response_time.observe(time.time() - start_time)

    async def _track_threat(self, event: SecurityEvent) -> None:
        """Track threat patterns and scores."""
        # Update IP threat score
        ip_key = f"threat_score:{event.source_ip}"

        score_increment = {
            ThreatLevel.LOW: 1,
            ThreatLevel.MEDIUM: 5,
            ThreatLevel.HIGH: 10,
            ThreatLevel.CRITICAL: 20,
        }[event.threat_level]

        await self.redis_client.hincrby(ip_key, "score", score_increment)
        await self.redis_client.expire(ip_key, 3600)  # Reset after 1 hour

        # Track patterns
        pattern_key = f"pattern:{event.event_type.value}"
        await self.redis_client.hincrby(pattern_key, event.source_ip, 1)
        await self.redis_client.expire(pattern_key, 300)  # 5 minute window

    async def _check_alerts(self, event: SecurityEvent) -> None:
        """Check if event should trigger alerts."""
        # Count recent events of this type
        pattern_key = f"pattern:{event.event_type.value}"
        pattern_data = await self.redis_client.hgetall(pattern_key)
        total_events = sum(int(v) for v in pattern_data.values())

        # Check thresholds
        should_alert = False
        alert_reason = ""

        if event.threat_level == ThreatLevel.CRITICAL:
            should_alert = True
            alert_reason = "Critical threat detected"
        elif event.event_type in [
            SecurityEventType.INJECTION_ATTEMPT,
            SecurityEventType.XSS_ATTEMPT,
            SecurityEventType.DATA_BREACH_ATTEMPT,
        ]:
            should_alert = True
            alert_reason = f"Attack attempt: {event.event_type.value}"
        elif total_events >= self.alert_thresholds.get(event.event_type.value, 100):
            should_alert = True
            alert_reason = f"Threshold exceeded for {event.event_type.value}"

        if should_alert:
            await self._send_alert(event, alert_reason)

    async def _send_alert(self, event: SecurityEvent, reason: str) -> None:
        """Send security alert."""
        alert = {
            "timestamp": event.timestamp.isoformat(),
            "reason": reason,
            "event_type": event.event_type.value,
            "threat_level": event.threat_level.value,
            "source_ip": event.source_ip,
            "endpoint": event.endpoint,
            "blocked": event.blocked,
        }

        # Store alert
        await self.redis_client.lpush("security_alerts", json.dumps(alert))
        await self.redis_client.ltrim("security_alerts", 0, 999)

        # Log critical alert
        logger.critical(f"SECURITY ALERT: {reason} - {json.dumps(alert)}")

    async def _monitor_threats(self) -> None:
        """Background task to monitor active threats."""
        while True:
            try:
                # Count threats by level
                threat_counts = defaultdict(int)

                # Get all threat scores
                keys = await self.redis_client.keys("threat_score:*")
                for key in keys:
                    data = await self.redis_client.hgetall(key)
                    score = int(data.get("score", 0))

                    if score >= 20:
                        threat_counts[ThreatLevel.CRITICAL] += 1
                    elif score >= 10:
                        threat_counts[ThreatLevel.HIGH] += 1
                    elif score >= 5:
                        threat_counts[ThreatLevel.MEDIUM] += 1
                    else:
                        threat_counts[ThreatLevel.LOW] += 1

                # Update metrics
                for level in ThreatLevel:
                    active_threats.labels(threat_level=level.value).set(
                        threat_counts[level],
                    )

                suspicious_ips.set(len(keys))

                await asyncio.sleep(10)  # Update every 10 seconds

            except Exception as e:
                logger.error(f"Error monitoring threats: {e}")
                await asyncio.sleep(30)

    async def _calculate_health_score(self) -> None:
        """Calculate overall security health score."""
        while True:
            try:
                score = 100.0

                # Get recent security events
                keys = await self.redis_client.keys("security_event:*")
                recent_events = []

                for key in keys[-100:]:  # Last 100 events
                    event_data = await self.redis_client.get(key)
                    if event_data:
                        recent_events.append(json.loads(event_data))

                # Deduct points for security events
                for event in recent_events:
                    threat_level = event.get("threat_level", "low")
                    blocked = event.get("blocked", False)

                    if not blocked:
                        deduction = {
                            "low": 0.1,
                            "medium": 0.5,
                            "high": 2.0,
                            "critical": 5.0,
                        }.get(threat_level, 0)
                        score -= deduction

                # Ensure score stays in range
                score = max(0, min(100, score))

                # Update metric
                security_health_score.set(score)

                await asyncio.sleep(30)  # Update every 30 seconds

            except Exception as e:
                logger.error(f"Error calculating health score: {e}")
                await asyncio.sleep(60)

    async def _cleanup_old_events(self) -> None:
        """Clean up old security events."""
        while True:
            try:
                # Remove events older than 24 hours
                cutoff = datetime.now(UTC) - timedelta(hours=24)
                cutoff_timestamp = cutoff.timestamp()

                keys = await self.redis_client.keys("security_event:*")
                for key in keys:
                    timestamp = float(key.split(":")[-1])
                    if timestamp < cutoff_timestamp:
                        await self.redis_client.delete(key)

                await asyncio.sleep(3600)  # Run hourly

            except Exception as e:
                logger.error(f"Error cleaning up events: {e}")
                await asyncio.sleep(7200)

    async def get_security_status(self) -> dict[str, Any]:
        """Get current security status."""
        # Get metrics
        alerts = await self.redis_client.lrange("security_alerts", 0, 9)
        threat_keys = await self.redis_client.keys("threat_score:*")

        # Calculate failed auth rate
        auth_events = await self.redis_client.keys("pattern:login_failure")
        failed_auth_count = 0
        for key in auth_events:
            data = await self.redis_client.hgetall(key)
            failed_auth_count += sum(int(v) for v in data.values())

        failed_auth_rate.set(failed_auth_count)

        return {
            "health_score": security_health_score._value.get(),
            "active_threats": len(threat_keys),
            "recent_alerts": [json.loads(a) for a in alerts],
            "failed_auth_rate": failed_auth_count,
            "monitoring_active": True,
        }

    def get_metrics(self) -> bytes:
        """Get Prometheus metrics."""
        return generate_latest()


# Global monitor instance
security_monitor = SecurityMonitor()


async def track_security_event(
    event_type: SecurityEventType,
    source_ip: str,
    **kwargs,
) -> None:
    """Convenience function to track security events."""
    if not security_monitor.redis_client:
        await security_monitor.initialize()

    await security_monitor.log_event(event_type, source_ip, **kwargs)
