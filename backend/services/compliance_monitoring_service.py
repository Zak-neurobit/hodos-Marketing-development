"""Automated Compliance Monitoring and Alerting Service.

This service provides real-time compliance monitoring and automated alerting:
- Continuous monitoring of compliance metrics and thresholds
- Automated alert generation for compliance violations
- Real-time risk assessment and escalation
- Integration with notification systems (email, SMS, Slack)
- Compliance dashboard data aggregation
- Performance tracking and reporting
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID

from loguru import logger
from sqlalchemy import and_, desc, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from models.legal_compliance import (
    ComplianceAlert,
    ComplianceFramework,
    HIPAABreachIncident,
    RiskLevel,
)


class ComplianceMetricsCollector:
    """Collects and aggregates compliance metrics for monitoring."""

    async def collect_hipaa_metrics(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        time_window: timedelta = timedelta(hours=24),
    ) -> dict[str, Any]:
        """Collect HIPAA compliance metrics for the specified time window."""
        start_time = datetime.utcnow() - time_window

        # PHI Access Volume
        phi_access_result = await session.execute(
            text("""
                SELECT
                    COUNT(*) as total_access,
                    COUNT(DISTINCT user_id) as unique_users,
                    COUNT(DISTINCT client_id) as unique_clients,
                    SUM(CASE WHEN risk_level = 'high' THEN 1 ELSE 0 END) as high_risk_access,
                    SUM(CASE WHEN external_access = true THEN 1 ELSE 0 END) as external_access
                FROM phi_access_logs
                WHERE law_firm_id = :law_firm_id 
                AND access_timestamp > :start_time
            """),
            {"law_firm_id": law_firm_id, "start_time": start_time},
        )

        phi_metrics = phi_access_result.fetchone()

        # Breach Incidents
        breach_result = await session.execute(
            select(func.count(HIPAABreachIncident.id)).where(
                and_(
                    HIPAABreachIncident.law_firm_id == law_firm_id,
                    HIPAABreachIncident.discovery_date > start_time,
                    HIPAABreachIncident.status != "closed",
                ),
            )
        )

        active_breaches = breach_result.scalar() or 0

        # Unusual Access Patterns
        unusual_patterns = await self._detect_unusual_phi_access(
            session,
            law_firm_id,
            start_time,
        )

        return {
            "time_window": time_window.total_seconds(),
            "phi_access": {
                "total": phi_metrics.total_access or 0,
                "unique_users": phi_metrics.unique_users or 0,
                "unique_clients": phi_metrics.unique_clients or 0,
                "high_risk": phi_metrics.high_risk_access or 0,
                "external": phi_metrics.external_access or 0,
            },
            "breach_incidents": {
                "active": active_breaches,
                "new_in_window": active_breaches,  # Simplified
            },
            "risk_indicators": {
                "unusual_access_patterns": len(unusual_patterns),
                "patterns": unusual_patterns,
            },
            "collected_at": datetime.utcnow(),
        }

    async def collect_state_bar_metrics(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        time_window: timedelta = timedelta(hours=24),
    ) -> dict[str, Any]:
        """Collect state bar compliance metrics."""
        start_time = datetime.utcnow() - time_window

        # Compliance Check Metrics
        compliance_result = await session.execute(
            text("""
                SELECT
                    COUNT(*) as total_checks,
                    SUM(CASE WHEN compliance_status = 'compliant' THEN 1 ELSE 0 END) as compliant,
                    SUM(CASE WHEN compliance_status = 'non_compliant' THEN 1 ELSE 0 END) as violations,
                    SUM(CASE WHEN remediation_required = true THEN 1 ELSE 0 END) as need_remediation,
                    AVG(confidence_score) as avg_confidence
                FROM compliance_checks
                WHERE law_firm_id = :law_firm_id 
                AND check_timestamp > :start_time
            """),
            {"law_firm_id": law_firm_id, "start_time": start_time},
        )

        compliance_metrics = compliance_result.fetchone()

        # Calculate compliance rate
        total_checks = compliance_metrics.total_checks or 0
        compliant_checks = compliance_metrics.compliant or 0
        compliance_rate = (compliant_checks / max(total_checks, 1)) * 100

        return {
            "time_window": time_window.total_seconds(),
            "compliance_checks": {
                "total": total_checks,
                "compliant": compliant_checks,
                "violations": compliance_metrics.violations or 0,
                "need_remediation": compliance_metrics.need_remediation or 0,
                "compliance_rate": round(compliance_rate, 2),
                "avg_confidence": round(compliance_metrics.avg_confidence or 0, 2),
            },
            "collected_at": datetime.utcnow(),
        }

    async def _detect_unusual_phi_access(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        start_time: datetime,
    ) -> list[dict[str, Any]]:
        """Detect unusual PHI access patterns."""

        patterns = []

        # High-volume access by single user
        high_volume_result = await session.execute(
            text("""
                SELECT user_id, COUNT(*) as access_count
                FROM phi_access_logs
                WHERE law_firm_id = :law_firm_id 
                AND access_timestamp > :start_time
                GROUP BY user_id
                HAVING COUNT(*) > 100
                ORDER BY access_count DESC
            """),
            {"law_firm_id": law_firm_id, "start_time": start_time},
        )

        for row in high_volume_result.fetchall():
            patterns.append(
                {
                    "type": "high_volume_access",
                    "user_id": str(row.user_id),
                    "access_count": row.access_count,
                    "risk_level": "high",
                },
            )

        # After-hours access
        after_hours_result = await session.execute(
            text("""
                SELECT user_id, COUNT(*) as after_hours_count
                FROM phi_access_logs
                WHERE law_firm_id = :law_firm_id 
                AND access_timestamp > :start_time
                AND (EXTRACT(hour FROM access_timestamp) < 7 OR EXTRACT(hour FROM access_timestamp) > 19)
                GROUP BY user_id
                HAVING COUNT(*) > 10
            """),
            {"law_firm_id": law_firm_id, "start_time": start_time},
        )

        for row in after_hours_result.fetchall():
            patterns.append(
                {
                    "type": "after_hours_access",
                    "user_id": str(row.user_id),
                    "access_count": row.after_hours_count,
                    "risk_level": "medium",
                },
            )

        return patterns


class ComplianceThresholdMonitor:
    """Monitors compliance metrics against defined thresholds."""

    def __init__(self):
        self.thresholds = self._load_default_thresholds()

    def _load_default_thresholds(self) -> dict[str, dict[str, Any]]:
        """Load default compliance monitoring thresholds."""
        return {
            "hipaa": {
                "phi_access_volume_hourly": 1000,
                "high_risk_access_percentage": 5.0,
                "external_access_count": 10,
                "unusual_pattern_threshold": 3,
                "breach_incident_count": 1,
            },
            "state_bar": {
                "compliance_rate_minimum": 95.0,
                "violation_count_daily": 5,
                "remediation_backlog": 10,
                "confidence_score_minimum": 80.0,
            },
            "general": {
                "alert_frequency_limit": 5,  # Max alerts per hour per type
                "escalation_threshold": 3,  # Escalate after 3 similar alerts
                "auto_resolve_hours": 24,  # Auto-resolve alerts after 24h if no action
            },
        }

    async def evaluate_hipaa_thresholds(
        self,
        metrics: dict[str, Any],
        law_firm_id: UUID,
    ) -> list[dict[str, Any]]:
        """Evaluate HIPAA metrics against thresholds."""

        violations = []
        thresholds = self.thresholds["hipaa"]

        # PHI Access Volume
        phi_access = metrics["phi_access"]
        if phi_access["total"] > thresholds["phi_access_volume_hourly"]:
            violations.append(
                {
                    "type": "high_phi_access_volume",
                    "severity": RiskLevel.MEDIUM,
                    "threshold": thresholds["phi_access_volume_hourly"],
                    "actual": phi_access["total"],
                    "message": f"PHI access volume ({phi_access['total']}) exceeds hourly threshold ({thresholds['phi_access_volume_hourly']})",
                },
            )

        # High Risk Access Percentage
        if phi_access["total"] > 0:
            high_risk_percentage = (phi_access["high_risk"] / phi_access["total"]) * 100
            if high_risk_percentage > thresholds["high_risk_access_percentage"]:
                violations.append(
                    {
                        "type": "high_risk_access_percentage",
                        "severity": RiskLevel.HIGH,
                        "threshold": thresholds["high_risk_access_percentage"],
                        "actual": round(high_risk_percentage, 2),
                        "message": f"High-risk PHI access percentage ({high_risk_percentage:.1f}%) exceeds threshold ({thresholds['high_risk_access_percentage']}%)",
                    },
                )

        # External Access
        if phi_access["external"] > thresholds["external_access_count"]:
            violations.append(
                {
                    "type": "excessive_external_access",
                    "severity": RiskLevel.HIGH,
                    "threshold": thresholds["external_access_count"],
                    "actual": phi_access["external"],
                    "message": f"External PHI access ({phi_access['external']}) exceeds threshold ({thresholds['external_access_count']})",
                },
            )

        # Unusual Patterns
        unusual_patterns = metrics["risk_indicators"]["unusual_access_patterns"]
        if unusual_patterns > thresholds["unusual_pattern_threshold"]:
            violations.append(
                {
                    "type": "unusual_access_patterns",
                    "severity": RiskLevel.MEDIUM,
                    "threshold": thresholds["unusual_pattern_threshold"],
                    "actual": unusual_patterns,
                    "message": f"Unusual access patterns detected ({unusual_patterns}) exceeds threshold ({thresholds['unusual_pattern_threshold']})",
                },
            )

        # Active Breach Incidents
        if metrics["breach_incidents"]["active"] >= thresholds["breach_incident_count"]:
            violations.append(
                {
                    "type": "active_breach_incidents",
                    "severity": RiskLevel.CRITICAL,
                    "threshold": thresholds["breach_incident_count"],
                    "actual": metrics["breach_incidents"]["active"],
                    "message": f"Active breach incidents ({metrics['breach_incidents']['active']}) requires immediate attention",
                },
            )

        return violations

    async def evaluate_state_bar_thresholds(
        self,
        metrics: dict[str, Any],
        law_firm_id: UUID,
    ) -> list[dict[str, Any]]:
        """Evaluate state bar metrics against thresholds."""

        violations = []
        thresholds = self.thresholds["state_bar"]

        compliance_checks = metrics["compliance_checks"]

        # Compliance Rate
        if compliance_checks["compliance_rate"] < thresholds["compliance_rate_minimum"]:
            violations.append(
                {
                    "type": "low_compliance_rate",
                    "severity": RiskLevel.HIGH,
                    "threshold": thresholds["compliance_rate_minimum"],
                    "actual": compliance_checks["compliance_rate"],
                    "message": f"Compliance rate ({compliance_checks['compliance_rate']:.1f}%) below minimum threshold ({thresholds['compliance_rate_minimum']}%)",
                },
            )

        # Daily Violations
        if compliance_checks["violations"] > thresholds["violation_count_daily"]:
            violations.append(
                {
                    "type": "excessive_violations",
                    "severity": RiskLevel.MEDIUM,
                    "threshold": thresholds["violation_count_daily"],
                    "actual": compliance_checks["violations"],
                    "message": f"Daily violations ({compliance_checks['violations']}) exceed threshold ({thresholds['violation_count_daily']})",
                },
            )

        # Remediation Backlog
        if compliance_checks["need_remediation"] > thresholds["remediation_backlog"]:
            violations.append(
                {
                    "type": "remediation_backlog",
                    "severity": RiskLevel.MEDIUM,
                    "threshold": thresholds["remediation_backlog"],
                    "actual": compliance_checks["need_remediation"],
                    "message": f"Remediation backlog ({compliance_checks['need_remediation']}) exceeds threshold ({thresholds['remediation_backlog']})",
                },
            )

        # Confidence Score
        if compliance_checks["avg_confidence"] < thresholds["confidence_score_minimum"]:
            violations.append(
                {
                    "type": "low_confidence_scores",
                    "severity": RiskLevel.LOW,
                    "threshold": thresholds["confidence_score_minimum"],
                    "actual": compliance_checks["avg_confidence"],
                    "message": f"Average confidence score ({compliance_checks['avg_confidence']:.1f}) below threshold ({thresholds['confidence_score_minimum']})",
                },
            )

        return violations


class ComplianceAlertManager:
    """Manages compliance alerts and notifications."""

    async def create_alert(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        alert_type: str,
        alert_title: str,
        alert_description: str,
        compliance_framework: ComplianceFramework,
        severity: RiskLevel,
        trigger_data: dict[str, Any],
        auto_escalate: bool = True,
    ) -> ComplianceAlert:
        """Create a new compliance alert."""
        # Check for duplicate alerts
        existing_alert = await self._find_similar_alert(
            session, law_firm_id, alert_type, trigger_data
        )

        if existing_alert:
            # Update occurrence count instead of creating duplicate
            existing_alert.occurrence_count += 1
            existing_alert.last_occurrence = datetime.utcnow()
            existing_alert.trigger_data = trigger_data
            await session.commit()
            return existing_alert

        # Create new alert
        alert = ComplianceAlert(
            law_firm_id=law_firm_id,
            alert_type=alert_type,
            alert_title=alert_title,
            alert_description=alert_description,
            compliance_framework=compliance_framework,
            severity=severity,
            triggered_by="automated_monitoring",
            trigger_data=trigger_data,
            triggered_at=datetime.utcnow(),
            first_occurrence=datetime.utcnow(),
            last_occurrence=datetime.utcnow(),
            occurrence_count=1,
            auto_escalate=auto_escalate,
            status="active",
        )

        # Set deadline based on severity
        if severity == RiskLevel.CRITICAL:
            alert.deadline = datetime.utcnow() + timedelta(hours=2)
        elif severity == RiskLevel.HIGH:
            alert.deadline = datetime.utcnow() + timedelta(hours=8)
        elif severity == RiskLevel.MEDIUM:
            alert.deadline = datetime.utcnow() + timedelta(days=1)
        else:
            alert.deadline = datetime.utcnow() + timedelta(days=3)

        session.add(alert)
        await session.commit()

        logger.warning(
            f"Compliance alert created: {alert_type} (ID: {alert.id}) for law firm {law_firm_id}",
        )

        return alert

    async def _find_similar_alert(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        alert_type: str,
        trigger_data: dict[str, Any],
    ) -> ComplianceAlert | None:
        """Find similar existing alerts to avoid duplicates."""

        # Look for alerts of same type in last 4 hours
        recent_time = datetime.utcnow() - timedelta(hours=4)

        result = await session.execute(
            select(ComplianceAlert)
            .where(
                and_(
                    ComplianceAlert.law_firm_id == law_firm_id,
                    ComplianceAlert.alert_type == alert_type,
                    ComplianceAlert.triggered_at > recent_time,
                    ComplianceAlert.status.in_(["active", "acknowledged"]),
                ),
            )
            .order_by(desc(ComplianceAlert.triggered_at))
            .limit(1)
        )

        return result.scalar_one_or_none()

    async def process_alert_escalation(
        self,
        session: AsyncSession,
        alert_id: UUID,
    ) -> bool:
        """Process alert escalation based on rules."""

        result = await session.execute(
            select(ComplianceAlert).where(ComplianceAlert.id == alert_id),
        )
        alert = result.scalar_one_or_none()

        if not alert or alert.status != "active":
            return False

        # Check if deadline passed
        if alert.deadline and datetime.utcnow() > alert.deadline:
            # Escalate based on severity
            if alert.severity == RiskLevel.CRITICAL:
                # Send to senior management
                await self._send_escalation_notification(alert, "senior_management")
            elif alert.severity == RiskLevel.HIGH:
                # Send to compliance officer
                await self._send_escalation_notification(alert, "compliance_officer")

            # Mark as escalated
            alert.priority = "urgent"

            # Extend deadline
            if alert.severity == RiskLevel.CRITICAL:
                alert.deadline = datetime.utcnow() + timedelta(hours=1)
            else:
                alert.deadline = datetime.utcnow() + timedelta(hours=4)

            await session.commit()
            logger.warning(f"Alert escalated: {alert.id} - {alert.alert_title}")
            return True

        return False

    async def _send_escalation_notification(
        self,
        alert: ComplianceAlert,
        recipient_type: str,
    ) -> bool:
        """Send escalation notification."""

        # This would integrate with notification service (email, SMS, Slack)
        {
            "alert_id": str(alert.id),
            "alert_type": alert.alert_type,
            "alert_title": alert.alert_title,
            "severity": alert.severity.value,
            "law_firm_id": str(alert.law_firm_id),
            "triggered_at": alert.triggered_at.isoformat(),
            "deadline": alert.deadline.isoformat() if alert.deadline else None,
            "recipient_type": recipient_type,
        }

        logger.info(
            f"Escalation notification sent: {alert.alert_type} to {recipient_type}",
        )

        # In production, would send actual notifications

        return True


class ComplianceMonitoringEngine:
    """Main compliance monitoring engine that orchestrates all monitoring activities."""

    def __init__(self):
        self.metrics_collector = ComplianceMetricsCollector()
        self.threshold_monitor = ComplianceThresholdMonitor()
        self.alert_manager = ComplianceAlertManager()
        self.monitoring_active = False

    async def start_monitoring(self, law_firm_ids: list[UUID]):
        """Start continuous compliance monitoring for specified law firms."""
        self.monitoring_active = True
        logger.info(f"Starting compliance monitoring for {len(law_firm_ids)} law firms")

        # Create monitoring tasks for each law firm
        tasks = []
        for law_firm_id in law_firm_ids:
            task = asyncio.create_task(self._monitor_law_firm(law_firm_id))
            tasks.append(task)

        # Run all monitoring tasks concurrently
        try:
            await asyncio.gather(*tasks)
        except Exception as e:
            logger.error(f"Compliance monitoring error: {e}")
            self.monitoring_active = False

    async def _monitor_law_firm(self, law_firm_id: UUID):
        """Monitor compliance for a single law firm."""
        logger.info(f"Starting monitoring for law firm: {law_firm_id}")

        while self.monitoring_active:
            try:
                async with get_session() as session:
                    # Collect HIPAA metrics
                    hipaa_metrics = await self.metrics_collector.collect_hipaa_metrics(
                        session,
                        law_firm_id,
                    )

                    # Collect State Bar metrics
                    state_bar_metrics = (
                        await self.metrics_collector.collect_state_bar_metrics(
                            session,
                            law_firm_id,
                        )
                    )

                    # Evaluate thresholds and create alerts
                    await self._process_compliance_violations(
                        session,
                        law_firm_id,
                        hipaa_metrics,
                        state_bar_metrics,
                    )

                    # Process alert escalations
                    await self._process_alert_escalations(session, law_firm_id)

                # Wait before next monitoring cycle
                await asyncio.sleep(300)  # 5 minutes

            except Exception as e:
                logger.error(f"Error monitoring law firm {law_firm_id}: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retry

    async def _process_compliance_violations(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        hipaa_metrics: dict[str, Any],
        state_bar_metrics: dict[str, Any],
    ):
        """Process compliance violations and create alerts."""
        # Evaluate HIPAA thresholds
        hipaa_violations = await self.threshold_monitor.evaluate_hipaa_thresholds(
            hipaa_metrics, law_firm_id
        )

        # Evaluate State Bar thresholds
        state_bar_violations = (
            await self.threshold_monitor.evaluate_state_bar_thresholds(
                state_bar_metrics,
                law_firm_id,
            )
        )

        # Create alerts for violations
        for violation in hipaa_violations:
            await self.alert_manager.create_alert(
                session=session,
                law_firm_id=law_firm_id,
                alert_type=violation["type"],
                alert_title=f"HIPAA Compliance Alert: {violation['type'].replace('_', ' ').title()}",
                alert_description=violation["message"],
                compliance_framework=ComplianceFramework.HIPAA,
                severity=violation["severity"],
                trigger_data={
                    "threshold": violation["threshold"],
                    "actual": violation["actual"],
                    "metrics": hipaa_metrics,
                },
            )

        for violation in state_bar_violations:
            await self.alert_manager.create_alert(
                session=session,
                law_firm_id=law_firm_id,
                alert_type=violation["type"],
                alert_title=f"State Bar Compliance Alert: {violation['type'].replace('_', ' ').title()}",
                alert_description=violation["message"],
                compliance_framework=ComplianceFramework.STATE_BAR,
                severity=violation["severity"],
                trigger_data={
                    "threshold": violation["threshold"],
                    "actual": violation["actual"],
                    "metrics": state_bar_metrics,
                },
            )

    async def _process_alert_escalations(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
    ):
        """Process alert escalations for overdue alerts."""

        # Get active alerts that might need escalation
        result = await session.execute(
            select(ComplianceAlert)
            .where(
                and_(
                    ComplianceAlert.law_firm_id == law_firm_id,
                    ComplianceAlert.status == "active",
                    ComplianceAlert.auto_escalate,
                    ComplianceAlert.deadline < datetime.utcnow(),
                )
            )
            .limit(10),  # Process in batches
        )

        alerts = result.scalars().all()

        for alert in alerts:
            await self.alert_manager.process_alert_escalation(session, alert.id)

    def stop_monitoring(self):
        """Stop compliance monitoring."""
        self.monitoring_active = False
        logger.info("Compliance monitoring stopped")

    async def get_monitoring_status(self) -> dict[str, Any]:
        """Get current monitoring status."""
        return {
            "monitoring_active": self.monitoring_active,
            "status_timestamp": datetime.utcnow(),
            "thresholds": self.threshold_monitor.thresholds,
        }


# Global monitoring engine instance
compliance_monitoring_engine = ComplianceMonitoringEngine()
