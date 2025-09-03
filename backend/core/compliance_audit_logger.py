"""Comprehensive Audit Logging System for Legal Compliance.

This module provides enterprise-grade audit logging specifically designed for
legal compliance:
- Immutable audit trail generation
- Structured logging with compliance metadata
- Real-time audit event streaming
- Compliance-specific log retention policies
- Integration with external audit systems
- Performance monitoring and alerting
"""

import asyncio
import json
import threading
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from loguru import logger
from sqlalchemy import Column, DateTime, Index, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID as PGUUID
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import Base, get_session
from models.legal_compliance import ComplianceFramework, PrivilegeLevel, RiskLevel


class AuditEventType(str, Enum):
    """Types of audit events for legal compliance."""

    # HIPAA Events
    PHI_ACCESS = "phi_access"
    PHI_MODIFICATION = "phi_modification"
    PHI_DELETION = "phi_deletion"
    PHI_EXPORT = "phi_export"
    PHI_SHARING = "phi_sharing"
    BREACH_DETECTED = "breach_detected"
    BREACH_NOTIFICATION = "breach_notification"
    BAA_CREATED = "baa_created"
    BAA_MODIFIED = "baa_modified"
    BAA_EXPIRED = "baa_expired"

    # Attorney-Client Privilege Events
    PRIVILEGE_ACCESS = "privilege_access"
    PRIVILEGE_CLASSIFICATION = "privilege_classification"
    PRIVILEGE_DECLASSIFICATION = "privilege_declassification"
    PRIVILEGE_SHARING = "privilege_sharing"
    ETHICAL_WALL_BREACH = "ethical_wall_breach"
    CONFLICT_DETECTED = "conflict_detected"

    # State Bar Compliance Events
    COMPLIANCE_CHECK = "compliance_check"
    COMPLIANCE_VIOLATION = "compliance_violation"
    COMPLIANCE_APPROVAL = "compliance_approval"
    COMPLIANCE_REJECTION = "compliance_rejection"
    AD_CONTENT_REVIEW = "ad_content_review"

    # System Events
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    PERMISSION_CHANGE = "permission_change"
    SYSTEM_ACCESS = "system_access"
    DATA_BACKUP = "data_backup"
    DATA_RESTORATION = "data_restoration"

    # Alert Events
    ALERT_TRIGGERED = "alert_triggered"
    ALERT_ESCALATED = "alert_escalated"
    ALERT_RESOLVED = "alert_resolved"
    ALERT_DISMISSED = "alert_dismissed"


class AuditSeverity(str, Enum):
    """Severity levels for audit events."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ComplianceAuditLog(Base):
    """Immutable audit log table for compliance events."""

    __tablename__ = "compliance_audit_logs"

    # Primary identification
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    event_id = Column(
        String(255),
        unique=True,
        nullable=False,
    )  # Unique event identifier

    # Event classification
    event_type = Column(String(50), nullable=False)
    event_category = Column(
        String(50),
        nullable=False,
    )  # hipaa, state_bar, privilege, system
    event_severity = Column(String(20), nullable=False)

    # Temporal information
    event_timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    event_timezone = Column(String(50), default="UTC")

    # Entity information
    law_firm_id = Column(PGUUID(as_uuid=True), nullable=False)
    user_id = Column(PGUUID(as_uuid=True))
    client_id = Column(PGUUID(as_uuid=True))
    matter_id = Column(PGUUID(as_uuid=True))

    # Event details
    event_description = Column(Text, nullable=False)
    event_details = Column(JSON)  # Structured event data
    compliance_metadata = Column(JSON)  # Compliance-specific metadata

    # Technical information
    source_system = Column(String(100), default="HODOS_COMPLIANCE")
    source_component = Column(String(100))
    request_id = Column(String(255))
    session_id = Column(String(255))
    ip_address = Column(String(45))
    user_agent = Column(Text)

    # Data integrity
    event_hash = Column(String(64))  # SHA-256 hash for integrity verification
    previous_event_hash = Column(String(64))  # Chain of custody

    # Compliance context
    compliance_framework = Column(String(50))  # HIPAA, state_bar, etc.
    regulatory_requirement = Column(String(255))  # Specific regulation reference
    retention_period_days = Column(String(10), default="2555")  # 7 years default

    # Risk and impact
    risk_level = Column(String(20))
    business_impact = Column(String(20))
    data_classification = Column(String(50))

    # Audit trail integrity (immutable after creation)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Indexes for performance
    __table_args__ = (
        Index("idx_audit_event_type", "event_type"),
        Index("idx_audit_event_timestamp", "event_timestamp"),
        Index("idx_audit_law_firm", "law_firm_id"),
        Index("idx_audit_user", "user_id"),
        Index("idx_audit_client", "client_id"),
        Index("idx_audit_matter", "matter_id"),
        Index("idx_audit_severity", "event_severity"),
        Index("idx_audit_framework", "compliance_framework"),
        Index("idx_audit_category", "event_category"),
        # Composite indexes for common queries
        Index("idx_audit_firm_timestamp", "law_firm_id", "event_timestamp"),
        Index("idx_audit_user_timestamp", "user_id", "event_timestamp"),
        Index("idx_audit_type_timestamp", "event_type", "event_timestamp"),
    )


class ComplianceAuditLogger:
    """High-performance audit logger with compliance features."""

    def __init__(self):
        self.buffer = []
        self.buffer_lock = threading.Lock()
        self.buffer_size = 100
        self.last_event_hash = None
        self.flush_interval = 10  # seconds
        self.background_task = None
        self.running = False

    def start(self):
        """Start the audit logger background task."""
        if not self.running:
            self.running = True
            self.background_task = asyncio.create_task(self._flush_periodically())
            logger.info("Compliance audit logger started")

    def stop(self):
        """Stop the audit logger background task."""
        self.running = False
        if self.background_task:
            self.background_task.cancel()
        asyncio.create_task(self._flush_buffer())
        logger.info("Compliance audit logger stopped")

    async def log_event(
        self,
        event_type: AuditEventType,
        event_description: str,
        law_firm_id: UUID,
        severity: AuditSeverity = AuditSeverity.INFO,
        user_id: UUID | None = None,
        client_id: Optional[UUID] = None,
        matter_id: Optional[UUID] = None,
        event_details: Optional[dict[str, Any]] = None,
        compliance_metadata: dict[str, Any] | None = None,
        request_context: Optional[dict[str, Any]] = None,
        compliance_framework: Optional[ComplianceFramework] = None,
        risk_level: Optional[RiskLevel] = None,
    ) -> str:
        """Log a compliance audit event."""
        # Generate unique event ID
        event_id = f"{event_type.value}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(uuid4())[:8]}"

        # Determine event category
        event_category = self._categorize_event(event_type)

        # Prepare event data
        event_data = {
            "event_id": event_id,
            "event_type": event_type.value,
            "event_category": event_category,
            "event_severity": severity.value,
            "event_timestamp": datetime.utcnow(),
            "event_timezone": "UTC",
            "law_firm_id": law_firm_id,
            "user_id": user_id,
            "client_id": client_id,
            "matter_id": matter_id,
            "event_description": event_description,
            "event_details": event_details or {},
            "compliance_metadata": compliance_metadata or {},
            "source_system": "HODOS_COMPLIANCE",
            "source_component": self._get_source_component(event_type),
            "compliance_framework": compliance_framework.value
            if compliance_framework
            else None,
            "risk_level": risk_level.value if risk_level else None,
            "business_impact": self._assess_business_impact(severity, event_type),
            "data_classification": self._classify_data_sensitivity(
                event_type,
                compliance_metadata,
            ),
        }

        # Add request context if provided
        if request_context:
            event_data.update(
                {
                    "request_id": request_context.get("request_id"),
                    "session_id": request_context.get("session_id"),
                    "ip_address": request_context.get("ip_address"),
                    "user_agent": request_context.get("user_agent"),
                },
            )

        # Generate event hash for integrity
        event_hash = self._generate_event_hash(event_data)
        event_data["event_hash"] = event_hash
        event_data["previous_event_hash"] = self.last_event_hash
        self.last_event_hash = event_hash

        # Add to buffer
        with self.buffer_lock:
            self.buffer.append(event_data)

            # Flush if buffer is full or critical event
            if (
                len(self.buffer) >= self.buffer_size
                or severity == AuditSeverity.CRITICAL
            ):
                asyncio.create_task(self._flush_buffer())

        # Log to application logger as well
        log_message = f"AUDIT: {event_type.value} - {event_description}"
        if severity == AuditSeverity.CRITICAL:
            logger.critical(log_message, extra={"audit_event_id": event_id})
        elif severity == AuditSeverity.ERROR:
            logger.error(log_message, extra={"audit_event_id": event_id})
        elif severity == AuditSeverity.WARNING:
            logger.warning(log_message, extra={"audit_event_id": event_id})
        else:
            logger.info(log_message, extra={"audit_event_id": event_id})

        return event_id

    async def _flush_buffer(self):
        """Flush audit events from buffer to database."""
        if not self.buffer:
            return

        with self.buffer_lock:
            events_to_flush = self.buffer.copy()
            self.buffer.clear()

        try:
            async with get_session() as session:
                for event_data in events_to_flush:
                    audit_log = ComplianceAuditLog(**event_data)
                    session.add(audit_log)

                await session.commit()

                logger.debug(f"Flushed {len(events_to_flush)} audit events to database")

        except Exception as e:
            logger.error(f"Failed to flush audit events: {e}")
            # Re-add events to buffer for retry
            with self.buffer_lock:
                self.buffer.extend(events_to_flush)

    async def _flush_periodically(self):
        """Periodically flush audit events."""
        while self.running:
            try:
                await asyncio.sleep(self.flush_interval)
                await self._flush_buffer()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in periodic audit flush: {e}")

    def _categorize_event(self, event_type: AuditEventType) -> str:
        """Categorize event type for compliance purposes."""
        hipaa_events = [
            AuditEventType.PHI_ACCESS,
            AuditEventType.PHI_MODIFICATION,
            AuditEventType.PHI_DELETION,
            AuditEventType.PHI_EXPORT,
            AuditEventType.PHI_SHARING,
            AuditEventType.BREACH_DETECTED,
            AuditEventType.BREACH_NOTIFICATION,
            AuditEventType.BAA_CREATED,
            AuditEventType.BAA_MODIFIED,
            AuditEventType.BAA_EXPIRED,
        ]

        privilege_events = [
            AuditEventType.PRIVILEGE_ACCESS,
            AuditEventType.PRIVILEGE_CLASSIFICATION,
            AuditEventType.PRIVILEGE_DECLASSIFICATION,
            AuditEventType.PRIVILEGE_SHARING,
            AuditEventType.ETHICAL_WALL_BREACH,
            AuditEventType.CONFLICT_DETECTED,
        ]

        state_bar_events = [
            AuditEventType.COMPLIANCE_CHECK,
            AuditEventType.COMPLIANCE_VIOLATION,
            AuditEventType.COMPLIANCE_APPROVAL,
            AuditEventType.COMPLIANCE_REJECTION,
            AuditEventType.AD_CONTENT_REVIEW,
        ]

        if event_type in hipaa_events:
            return "hipaa"
        elif event_type in privilege_events:
            return "privilege"
        elif event_type in state_bar_events:
            return "state_bar"
        else:
            return "system"

    def _get_source_component(self, event_type: AuditEventType) -> str:
        """Get source component based on event type."""
        component_mapping = {
            AuditEventType.PHI_ACCESS: "hipaa_service",
            AuditEventType.PRIVILEGE_ACCESS: "privilege_service",
            AuditEventType.COMPLIANCE_CHECK: "state_bar_service",
            AuditEventType.USER_LOGIN: "auth_service",
            AuditEventType.ALERT_TRIGGERED: "monitoring_service",
        }

        return component_mapping.get(event_type, "compliance_service")

    def _assess_business_impact(
        self,
        severity: AuditSeverity,
        event_type: AuditEventType,
    ) -> str:
        """Assess business impact of the event."""

        critical_events = [
            AuditEventType.BREACH_DETECTED,
            AuditEventType.ETHICAL_WALL_BREACH,
            AuditEventType.PRIVILEGE_SHARING,
        ]

        if event_type in critical_events or severity == AuditSeverity.CRITICAL:
            return "critical"
        elif severity == AuditSeverity.ERROR:
            return "high"
        elif severity == AuditSeverity.WARNING:
            return "medium"
        else:
            return "low"

    def _classify_data_sensitivity(
        self, event_type: AuditEventType, metadata: dict[str, Any] | None
    ) -> str:
        """Classify data sensitivity based on event type and metadata."""

        if event_type in [AuditEventType.PHI_ACCESS, AuditEventType.PHI_MODIFICATION]:
            return "phi"
        elif event_type in [
            AuditEventType.PRIVILEGE_ACCESS,
            AuditEventType.PRIVILEGE_CLASSIFICATION,
        ]:
            privilege_level = metadata.get("privilege_level") if metadata else None
            if privilege_level == PrivilegeLevel.HIGHLY_CONFIDENTIAL.value:
                return "highly_confidential"
            elif privilege_level == PrivilegeLevel.PRIVILEGED.value:
                return "privileged"
            else:
                return "confidential"
        else:
            return "internal"

    def _generate_event_hash(self, event_data: dict[str, Any]) -> str:
        """Generate SHA-256 hash for event integrity."""
        import hashlib

        # Create deterministic string from event data
        hash_data = {
            "event_id": event_data["event_id"],
            "event_type": event_data["event_type"],
            "event_timestamp": event_data["event_timestamp"].isoformat(),
            "law_firm_id": str(event_data["law_firm_id"]),
            "event_description": event_data["event_description"],
        }

        hash_string = json.dumps(hash_data, sort_keys=True)
        return hashlib.sha256(hash_string.encode()).hexdigest()


class ComplianceAuditAnalyzer:
    """Analyzes audit logs for compliance patterns and anomalies."""

    async def analyze_access_patterns(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        time_window: timedelta = timedelta(hours=24),
    ) -> dict[str, Any]:
        """Analyze access patterns for potential compliance issues."""
        start_time = datetime.utcnow() - time_window

        # Query recent access events
        from sqlalchemy import text

        result = await session.execute(
            text("""
                SELECT
                    event_type,
                    user_id,
                    client_id,
                    COUNT(*) as event_count,
                    MIN(event_timestamp) as first_access,
                    MAX(event_timestamp) as last_access,
                    ARRAY_AGG(DISTINCT ip_address) as ip_addresses
                FROM compliance_audit_logs
                WHERE law_firm_id = :law_firm_id 
                AND event_timestamp > :start_time
                AND event_category IN ('hipaa', 'privilege')
                GROUP BY event_type, user_id, client_id
                ORDER BY event_count DESC
            """),
            {"law_firm_id": law_firm_id, "start_time": start_time},
        )

        access_patterns = []
        for row in result.fetchall():
            pattern = {
                "event_type": row.event_type,
                "user_id": str(row.user_id) if row.user_id else None,
                "client_id": str(row.client_id) if row.client_id else None,
                "event_count": row.event_count,
                "first_access": row.first_access,
                "last_access": row.last_access,
                "ip_addresses": row.ip_addresses,
                "risk_score": self._calculate_access_risk_score(row),
            }
            access_patterns.append(pattern)

        # Identify anomalies
        anomalies = []
        for pattern in access_patterns:
            if pattern["risk_score"] > 75:
                anomalies.append(
                    {
                        "type": "high_risk_access_pattern",
                        "pattern": pattern,
                        "risk_factors": self._identify_risk_factors(pattern),
                    },
                )

        return {
            "time_window": time_window.total_seconds(),
            "total_patterns": len(access_patterns),
            "high_risk_patterns": len(anomalies),
            "patterns": access_patterns[:20],  # Limit for performance
            "anomalies": anomalies,
            "analyzed_at": datetime.utcnow(),
        }

    def _calculate_access_risk_score(self, access_row) -> int:
        """Calculate risk score for access pattern."""
        score = 0

        # High frequency access
        if access_row.event_count > 100:
            score += 30
        elif access_row.event_count > 50:
            score += 20
        elif access_row.event_count > 20:
            score += 10

        # Multiple IP addresses
        ip_count = len(access_row.ip_addresses) if access_row.ip_addresses else 0
        if ip_count > 5:
            score += 25
        elif ip_count > 2:
            score += 15

        # Time-based factors
        time_span = (access_row.last_access - access_row.first_access).total_seconds()
        if time_span < 300:  # 5 minutes
            score += 20  # Very rapid access pattern
        elif time_span < 3600:  # 1 hour
            score += 10

        return min(100, score)

    def _identify_risk_factors(self, pattern: dict[str, Any]) -> list[str]:
        """Identify specific risk factors in access pattern."""
        factors = []

        if pattern["event_count"] > 100:
            factors.append("excessive_access_frequency")

        if len(pattern["ip_addresses"]) > 5:
            factors.append("multiple_ip_addresses")

        time_span = (pattern["last_access"] - pattern["first_access"]).total_seconds()
        if time_span < 300:
            factors.append("rapid_sequential_access")

        # Check for after-hours access
        for timestamp in [pattern["first_access"], pattern["last_access"]]:
            if timestamp.hour < 7 or timestamp.hour > 19:
                factors.append("after_hours_access")
                break

        return factors


class ComplianceAuditReporter:
    """Generates compliance audit reports."""

    async def generate_audit_summary(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        period_start: datetime,
        period_end: datetime,
        compliance_framework: ComplianceFramework | None = None,
    ) -> dict[str, Any]:
        """Generate audit summary report."""

        from sqlalchemy import text

        # Base query conditions
        conditions = [
            "law_firm_id = :law_firm_id",
            "event_timestamp BETWEEN :period_start AND :period_end",
        ]
        params = {
            "law_firm_id": law_firm_id,
            "period_start": period_start,
            "period_end": period_end,
        }

        if compliance_framework:
            conditions.append("compliance_framework = :framework")
            params["framework"] = compliance_framework.value

        where_clause = " AND ".join(conditions)

        # Event summary by type
        event_summary_result = await session.execute(
            text(f"""
                SELECT
                    event_type,
                    event_category,
                    event_severity,
                    COUNT(*) as event_count,
                    COUNT(DISTINCT user_id) as unique_users,
                    COUNT(DISTINCT client_id) as unique_clients
                FROM compliance_audit_logs
                WHERE {where_clause}
                GROUP BY event_type, event_category, event_severity
                ORDER BY event_count DESC
            """),
            params,
        )

        event_summary = []
        for row in event_summary_result.fetchall():
            event_summary.append(
                {
                    "event_type": row.event_type,
                    "event_category": row.event_category,
                    "event_severity": row.event_severity,
                    "event_count": row.event_count,
                    "unique_users": row.unique_users,
                    "unique_clients": row.unique_clients,
                },
            )

        # Risk assessment
        risk_summary_result = await session.execute(
            text(f"""
                SELECT
                    risk_level,
                    COUNT(*) as event_count,
                    COUNT(DISTINCT user_id) as unique_users
                FROM compliance_audit_logs
                WHERE {where_clause} AND risk_level IS NOT NULL
                GROUP BY risk_level
            """),
            params,
        )

        risk_summary = {
            row.risk_level: row.event_count for row in risk_summary_result.fetchall()
        }

        # Calculate totals
        total_events = sum(item["event_count"] for item in event_summary)
        critical_events = sum(
            item["event_count"]
            for item in event_summary
            if item["event_severity"] == "critical"
        )

        return {
            "period_start": period_start,
            "period_end": period_end,
            "compliance_framework": compliance_framework.value
            if compliance_framework
            else "all",
            "total_events": total_events,
            "critical_events": critical_events,
            "event_summary": event_summary,
            "risk_summary": risk_summary,
            "compliance_score": self._calculate_compliance_score(event_summary),
            "generated_at": datetime.utcnow(),
        }

    def _calculate_compliance_score(self, event_summary: list[dict]) -> int:
        """Calculate compliance score based on audit events."""
        total_events = sum(item["event_count"] for item in event_summary)
        if total_events == 0:
            return 100

        critical_events = sum(
            item["event_count"]
            for item in event_summary
            if item["event_severity"] == "critical"
        )
        error_events = sum(
            item["event_count"]
            for item in event_summary
            if item["event_severity"] == "error"
        )

        # Start with perfect score
        score = 100

        # Deduct for critical events
        score -= (critical_events / total_events) * 50

        # Deduct for error events
        score -= (error_events / total_events) * 25

        return max(0, min(100, round(score)))


# Global audit logger instance
compliance_audit_logger = ComplianceAuditLogger()
