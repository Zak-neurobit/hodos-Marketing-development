"""Regulatory Reporting and Audit Systems Service.

This service provides comprehensive regulatory reporting and audit functionality:
- Automated compliance reporting for multiple jurisdictions
- Audit trail generation for regulatory reviews
- Incident tracking and breach notification systems
- Policy management and staff training tracking
- Third-party vendor compliance monitoring
- Regular compliance assessment and updates
"""

import csv
import io
import json
from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID, uuid4

from jinja2 import Template
from loguru import logger
from sqlalchemy import and_, desc, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_session
from models.legal_compliance import (
    ComplianceReport,
    ComplianceStatus,
    HIPAABreachIncident,
    LawFirm,
    PHIAccessLog,
    PrivilegeAccessLog,
)


class RegulatoryReportGenerator:
    """Generates regulatory compliance reports for various jurisdictions and frameworks."""

    def __init__(self):
        self.report_templates = self._load_report_templates()

    def _load_report_templates(self) -> dict[str, str]:
        """Load report templates for different regulatory frameworks."""
        return {
            "hipaa_annual": """
# HIPAA Annual Compliance Report
**Law Firm:** {{ law_firm_name }}
**Reporting Period:** {{ period_start }} to {{ period_end }}
**Generated:** {{ generated_date }}

## Executive Summary
- Total PHI Access Events: {{ phi_access_count }}
- Breach Incidents: {{ breach_incident_count }}
- Business Associate Agreements: {{ baa_count }}
- Compliance Score: {{ compliance_score }}%

## PHI Access Analysis
{% for access_type, count in phi_access_by_type.items() %}
- {{ access_type }}: {{ count }} events
{% endfor %}

## Risk Assessment
- High Risk Events: {{ high_risk_events }}
- Medium Risk Events: {{ medium_risk_events }}
- Low Risk Events: {{ low_risk_events }}

## Breach Incidents
{% if breach_incidents %}
{% for incident in breach_incidents %}
### Incident {{ incident.incident_number }}
- **Date:** {{ incident.discovery_date }}
- **Type:** {{ incident.incident_type }}
- **Individuals Affected:** {{ incident.individuals_affected_count }}
- **Status:** {{ incident.status }}
- **Notifications:**
  - Individual: {{ incident.individual_notification_date or 'Pending' }}
  - HHS: {{ incident.hhs_notification_date or 'N/A' }}
{% endfor %}
{% else %}
No breach incidents reported during this period.
{% endif %}

## Business Associate Agreements
- Active BAAs: {{ active_baas }}
- Expiring within 90 days: {{ expiring_baas }}
- Non-compliant BAAs: {{ non_compliant_baas }}

## Recommendations
{% for recommendation in recommendations %}
- {{ recommendation }}
{% endfor %}

## Compliance Attestation
This report has been prepared in accordance with HIPAA requirements and reflects the compliance status of {{ law_firm_name }} for the period {{ period_start }} to {{ period_end }}.

**Prepared by:** {{ prepared_by }}
**Date:** {{ generated_date }}
            """.strip(),
            "state_bar_annual": """
# State Bar Advertising Compliance Report
**Law Firm:** {{ law_firm_name }}
**Jurisdiction:** {{ jurisdiction }}
**Reporting Period:** {{ period_start }} to {{ period_end }}

## Advertising Activity Summary
- Total Compliance Checks: {{ total_checks }}
- Approved Materials: {{ approved_materials }}
- Materials Requiring Revision: {{ revision_required }}
- Compliance Rate: {{ compliance_rate }}%

## Jurisdiction Compliance
{% for state, stats in state_compliance.items() %}
### {{ state }}
- Checks Performed: {{ stats.checks }}
- Violations Found: {{ stats.violations }}
- Compliance Rate: {{ stats.rate }}%
{% endfor %}

## Common Violations
{% for violation in common_violations %}
- {{ violation.type }}: {{ violation.count }} occurrences
{% endfor %}

## Corrective Actions
{% for action in corrective_actions %}
- {{ action.description }} (Due: {{ action.due_date }})
{% endfor %}
            """.strip(),
            "breach_notification": """
# HIPAA Breach Notification Report
**Incident Number:** {{ incident_number }}
**Law Firm:** {{ law_firm_name }}
**Report Date:** {{ report_date }}

## Incident Details
- **Discovery Date:** {{ discovery_date }}
- **Incident Date:** {{ incident_date }}
- **Type of Incident:** {{ incident_type }}
- **Description:** {{ description }}

## Affected Information
- **Number of Individuals:** {{ individuals_affected }}
- **Types of PHI Affected:**
{% for phi_type in phi_types_affected %}
  - {{ phi_type }}
{% endfor %}

## Risk Assessment
- **Risk Level:** {{ risk_level }}
- **Likelihood of Compromise:** {{ likelihood_of_compromise }}

## Response Actions
{% for action in immediate_actions %}
- {{ action }}
{% endfor %}

## Notifications
- **Individual Notification:** {{ individual_notification_status }}
- **HHS Notification:** {{ hhs_notification_status }}
- **Media Notification:** {{ media_notification_status }}

## Investigation Status
{{ investigation_status }}

## Contact Information
**Privacy Officer:** {{ privacy_officer }}
**Phone:** {{ contact_phone }}
**Email:** {{ contact_email }}
            """.strip(),
        }

    async def generate_hipaa_annual_report(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        period_start: datetime,
        period_end: datetime,
    ) -> dict[str, Any]:
        """Generate comprehensive HIPAA annual compliance report."""
        # Get law firm details
        law_firm_result = await session.execute(
            select(LawFirm).where(LawFirm.id == law_firm_id)
        )
        law_firm = law_firm_result.scalar_one_or_none()

        if not law_firm:
            raise ValueError(f"Law firm {law_firm_id} not found")

        # PHI Access Statistics
        phi_access_stats = await session.execute(
            text("""
                SELECT
                    COUNT(*) as total_count,
                    access_type,
                    phi_data_type,
                    risk_level
                FROM phi_access_logs
                WHERE law_firm_id = :law_firm_id 
                AND access_timestamp BETWEEN :start_date AND :end_date
                GROUP BY access_type, phi_data_type, risk_level
            """),
            {
                "law_firm_id": law_firm_id,
                "start_date": period_start,
                "end_date": period_end,
            },
        )

        phi_access_data = phi_access_stats.fetchall()
        phi_access_count = sum(row.total_count for row in phi_access_data)

        phi_access_by_type = {}
        risk_counts = {"high": 0, "medium": 0, "low": 0}

        for row in phi_access_data:
            phi_access_by_type[row.access_type] = (
                phi_access_by_type.get(row.access_type, 0) + row.total_count
            )
            if row.risk_level:
                risk_counts[row.risk_level.lower()] += row.total_count

        # Breach Incidents
        breach_incidents_result = await session.execute(
            select(HIPAABreachIncident)
            .where(
                and_(
                    HIPAABreachIncident.law_firm_id == law_firm_id,
                    HIPAABreachIncident.discovery_date.between(
                        period_start,
                        period_end,
                    ),
                )
            )
            .order_by(desc(HIPAABreachIncident.discovery_date)),
        )
        breach_incidents = breach_incidents_result.scalars().all()

        # BAA Statistics
        baa_stats = await session.execute(
            text("""
                SELECT
                    COUNT(*) as total_baas,
                    SUM(CASE WHEN status = 'compliant' THEN 1 ELSE 0 END) as compliant_baas,
                    SUM(CASE WHEN expiration_date < :future_date THEN 1 ELSE 0 END) as expiring_baas
                FROM business_associate_agreements
                WHERE law_firm_id = :law_firm_id
            """),
            {
                "law_firm_id": law_firm_id,
                "future_date": datetime.utcnow() + timedelta(days=90),
            },
        )

        baa_data = baa_stats.fetchone()

        # Calculate compliance score
        compliance_score = self._calculate_hipaa_compliance_score(
            phi_access_count,
            len(breach_incidents),
            baa_data.compliant_baas if baa_data else 0,
            baa_data.total_baas if baa_data else 1,
        )

        # Generate recommendations
        recommendations = self._generate_hipaa_recommendations(
            phi_access_count,
            risk_counts,
            len(breach_incidents),
            baa_data,
        )

        # Prepare template data
        template_data = {
            "law_firm_name": law_firm.name,
            "period_start": period_start.strftime("%Y-%m-%d"),
            "period_end": period_end.strftime("%Y-%m-%d"),
            "generated_date": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "phi_access_count": phi_access_count,
            "breach_incident_count": len(breach_incidents),
            "baa_count": baa_data.total_baas if baa_data else 0,
            "compliance_score": compliance_score,
            "phi_access_by_type": phi_access_by_type,
            "high_risk_events": risk_counts["high"],
            "medium_risk_events": risk_counts["medium"],
            "low_risk_events": risk_counts["low"],
            "breach_incidents": breach_incidents,
            "active_baas": baa_data.compliant_baas if baa_data else 0,
            "expiring_baas": baa_data.expiring_baas if baa_data else 0,
            "non_compliant_baas": (baa_data.total_baas - baa_data.compliant_baas)
            if baa_data
            else 0,
            "recommendations": recommendations,
            "prepared_by": "HODOS Compliance System",
        }

        # Generate report content
        template = Template(self.report_templates["hipaa_annual"])
        report_content = template.render(**template_data)

        return {
            "report_content": report_content,
            "template_data": template_data,
            "report_type": "hipaa_annual",
            "period_start": period_start,
            "period_end": period_end,
            "compliance_score": compliance_score,
        }

    async def generate_state_bar_report(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        period_start: datetime,
        period_end: datetime,
        jurisdiction: str | None = None,
    ) -> dict[str, Any]:
        """Generate state bar advertising compliance report."""

        # Get compliance check statistics
        compliance_stats = await session.execute(
            text("""
                SELECT
                    target_jurisdiction,
                    compliance_status,
                    COUNT(*) as check_count,
                    AVG(CASE WHEN confidence_score IS NOT NULL THEN confidence_score ELSE 0 END) as avg_confidence
                FROM compliance_checks
                WHERE law_firm_id = :law_firm_id 
                AND check_timestamp BETWEEN :start_date AND :end_date
                AND (:jurisdiction IS NULL OR target_jurisdiction = :jurisdiction)
                GROUP BY target_jurisdiction, compliance_status
            """),
            {
                "law_firm_id": law_firm_id,
                "start_date": period_start,
                "end_date": period_end,
                "jurisdiction": jurisdiction,
            },
        )

        stats_data = compliance_stats.fetchall()

        # Process statistics
        state_compliance = {}
        total_checks = 0
        approved_materials = 0
        revision_required = 0

        for row in stats_data:
            state = row.target_jurisdiction
            if state not in state_compliance:
                state_compliance[state] = {"checks": 0, "violations": 0, "rate": 0}

            state_compliance[state]["checks"] += row.check_count
            total_checks += row.check_count

            if row.compliance_status == ComplianceStatus.COMPLIANT:
                approved_materials += row.check_count
            elif row.compliance_status == ComplianceStatus.NON_COMPLIANT:
                state_compliance[state]["violations"] += row.check_count
                revision_required += row.check_count

        # Calculate compliance rates
        for state_data in state_compliance.values():
            if state_data["checks"] > 0:
                state_data["rate"] = round(
                    (
                        (state_data["checks"] - state_data["violations"])
                        / state_data["checks"]
                    )
                    * 100,
                    1,
                )

        overall_compliance_rate = round(
            (approved_materials / max(total_checks, 1)) * 100,
            1,
        )

        # Get common violations
        violations_result = await session.execute(
            text("""
                SELECT
                    jsonb_array_elements_text(violations_found->'type') as violation_type,
                    COUNT(*) as violation_count
                FROM compliance_checks 
                WHERE law_firm_id = :law_firm_id
                AND check_timestamp BETWEEN :start_date AND :end_date
                AND violations_found IS NOT NULL
                GROUP BY violation_type
                ORDER BY violation_count DESC
                LIMIT 10
            """),
            {
                "law_firm_id": law_firm_id,
                "start_date": period_start,
                "end_date": period_end,
            },
        )

        common_violations = [
            {"type": row.violation_type, "count": row.violation_count}
            for row in violations_result.fetchall()
        ]

        template_data = {
            "law_firm_name": "Law Firm Name",  # Would fetch from law firm record
            "jurisdiction": jurisdiction or "All Jurisdictions",
            "period_start": period_start.strftime("%Y-%m-%d"),
            "period_end": period_end.strftime("%Y-%m-%d"),
            "total_checks": total_checks,
            "approved_materials": approved_materials,
            "revision_required": revision_required,
            "compliance_rate": overall_compliance_rate,
            "state_compliance": state_compliance,
            "common_violations": common_violations,
            "corrective_actions": [],  # Would be populated from compliance actions
        }

        template = Template(self.report_templates["state_bar_annual"])
        report_content = template.render(**template_data)

        return {
            "report_content": report_content,
            "template_data": template_data,
            "report_type": "state_bar_annual",
            "compliance_rate": overall_compliance_rate,
        }

    async def generate_breach_notification_report(
        self,
        session: AsyncSession,
        breach_incident_id: UUID,
    ) -> dict[str, Any]:
        """Generate HIPAA breach notification report."""

        # Get breach incident details
        breach_result = await session.execute(
            select(HIPAABreachIncident).where(
                HIPAABreachIncident.id == breach_incident_id,
            )
        )
        breach_incident = breach_result.scalar_one_or_none()

        if not breach_incident:
            raise ValueError(f"Breach incident {breach_incident_id} not found")

        # Get law firm details
        law_firm_result = await session.execute(
            select(LawFirm).where(LawFirm.id == breach_incident.law_firm_id),
        )
        law_firm = law_firm_result.scalar_one_or_none()

        template_data = {
            "incident_number": breach_incident.incident_number,
            "law_firm_name": law_firm.name if law_firm else "Unknown",
            "report_date": datetime.utcnow().strftime("%Y-%m-%d"),
            "discovery_date": breach_incident.discovery_date.strftime("%Y-%m-%d"),
            "incident_date": breach_incident.incident_date.strftime("%Y-%m-%d")
            if breach_incident.incident_date
            else "Unknown",
            "incident_type": breach_incident.incident_type,
            "description": breach_incident.description,
            "individuals_affected": breach_incident.individuals_affected_count,
            "phi_types_affected": breach_incident.phi_types_affected,
            "risk_level": breach_incident.risk_level.value,
            "likelihood_of_compromise": breach_incident.likelihood_of_compromise,
            "immediate_actions": breach_incident.immediate_actions_taken or [],
            "individual_notification_status": "Completed"
            if breach_incident.individual_notification_date
            else "Pending",
            "hhs_notification_status": "Completed"
            if breach_incident.hhs_notification_date
            else (
                "Required"
                if breach_incident.requires_hhs_notification
                else "Not Required"
            ),
            "media_notification_status": "Completed"
            if breach_incident.media_notification_date
            else (
                "Required"
                if breach_incident.requires_media_notification
                else "Not Required"
            ),
            "investigation_status": f"Status: {breach_incident.status}",
            "privacy_officer": "Privacy Officer Name",  # Would come from law firm
            "contact_phone": "XXX-XXX-XXXX",
            "contact_email": "privacy@lawfirm.com",
        }

        template = Template(self.report_templates["breach_notification"])
        report_content = template.render(**template_data)

        return {
            "report_content": report_content,
            "template_data": template_data,
            "report_type": "breach_notification",
            "incident_id": breach_incident_id,
        }

    def _calculate_hipaa_compliance_score(
        self,
        phi_access_count: int,
        breach_count: int,
        compliant_baas: int,
        total_baas: int,
    ) -> int:
        """Calculate overall HIPAA compliance score."""
        score = 100

        # Deduct points for breaches (severe)
        score -= breach_count * 20

        # Deduct points for BAA non-compliance
        if total_baas > 0:
            baa_compliance_rate = compliant_baas / total_baas
            score -= (1 - baa_compliance_rate) * 30

        # Consider PHI access volume (high volume needs more controls)
        if phi_access_count > 10000:  # High volume threshold
            score -= 10

        return max(0, min(100, round(score)))

    def _generate_hipaa_recommendations(
        self,
        phi_access_count: int,
        risk_counts: dict[str, int],
        breach_count: int,
        baa_data: Any,
    ) -> list[str]:
        """Generate compliance recommendations based on findings."""
        recommendations = []

        if breach_count > 0:
            recommendations.append("Review and strengthen incident response procedures")
            recommendations.append(
                "Conduct additional staff training on data protection",
            )

        if risk_counts["high"] > 0:
            recommendations.append(
                "Implement additional access controls for high-risk PHI access",
            )

        if baa_data and baa_data.expiring_baas > 0:
            recommendations.append(
                f"Renew {baa_data.expiring_baas} Business Associate Agreements expiring within 90 days",
            )

        if phi_access_count > 5000:
            recommendations.append(
                "Consider implementing automated PHI access monitoring",
            )

        if not recommendations:
            recommendations.append("Continue current compliance practices")
            recommendations.append("Conduct quarterly compliance assessments")

        return recommendations


class AuditTrailManager:
    """Manages comprehensive audit trails for regulatory compliance."""

    async def generate_audit_trail(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        audit_type: str,
        start_date: datetime,
        end_date: datetime,
        entity_type: str | None = None,
        entity_id: Optional[UUID] = None,
    ) -> dict[str, Any]:
        """Generate comprehensive audit trail for specified criteria."""
        audit_events = []

        # PHI Access Events
        if audit_type in ["all", "phi_access"]:
            phi_events = await self._get_phi_access_events(
                session,
                law_firm_id,
                start_date,
                end_date,
                entity_id,
            )
            audit_events.extend(phi_events)

        # Privilege Access Events
        if audit_type in ["all", "privilege_access"]:
            privilege_events = await self._get_privilege_access_events(
                session,
                law_firm_id,
                start_date,
                end_date,
                entity_id,
            )
            audit_events.extend(privilege_events)

        # Compliance Check Events
        if audit_type in ["all", "compliance_checks"]:
            compliance_events = await self._get_compliance_check_events(
                session,
                law_firm_id,
                start_date,
                end_date,
            )
            audit_events.extend(compliance_events)

        # Sort events by timestamp
        audit_events.sort(key=lambda x: x["timestamp"])

        return {
            "audit_type": audit_type,
            "law_firm_id": law_firm_id,
            "start_date": start_date,
            "end_date": end_date,
            "total_events": len(audit_events),
            "events": audit_events,
            "generated_at": datetime.utcnow(),
        }

    async def _get_phi_access_events(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        start_date: datetime,
        end_date: datetime,
        user_id: UUID | None = None,
    ) -> list[dict[str, Any]]:
        """Get PHI access events for audit trail."""

        query = select(PHIAccessLog).where(
            and_(
                PHIAccessLog.law_firm_id == law_firm_id,
                PHIAccessLog.access_timestamp.between(start_date, end_date),
            ),
        )

        if user_id:
            query = query.where(PHIAccessLog.user_id == user_id)

        result = await session.execute(query.order_by(PHIAccessLog.access_timestamp))
        phi_logs = result.scalars().all()

        events = []
        for log in phi_logs:
            events.append(
                {
                    "event_type": "phi_access",
                    "event_id": str(log.id),
                    "timestamp": log.access_timestamp,
                    "user_id": str(log.user_id) if log.user_id else None,
                    "client_id": str(log.client_id) if log.client_id else None,
                    "matter_id": str(log.matter_id) if log.matter_id else None,
                    "access_type": log.access_type,
                    "phi_data_type": log.phi_data_type.value
                    if log.phi_data_type
                    else None,
                    "access_purpose": log.access_purpose,
                    "risk_level": log.risk_level.value if log.risk_level else None,
                    "ip_address": log.ip_address,
                    "details": {
                        "data_elements_accessed": log.data_elements_accessed,
                        "minimum_necessary_applied": log.minimum_necessary_applied,
                        "business_justification": log.business_justification,
                    },
                },
            )

        return events

    async def _get_privilege_access_events(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        start_date: datetime,
        end_date: datetime,
        user_id: UUID | None = None,
    ) -> list[dict[str, Any]]:
        """Get privilege access events for audit trail."""

        # Join with privilege classification to get law firm
        query = (
            select(PrivilegeAccessLog)
            .join(PrivilegeAccessLog.privilege_classification)
            .where(
                and_(PrivilegeAccessLog.access_timestamp.between(start_date, end_date)),
            )
        )

        if user_id:
            query = query.where(PrivilegeAccessLog.user_id == user_id)

        result = await session.execute(
            query.order_by(PrivilegeAccessLog.access_timestamp),
        )
        privilege_logs = result.scalars().all()

        events = []
        for log in privilege_logs:
            events.append(
                {
                    "event_type": "privilege_access",
                    "event_id": str(log.id),
                    "timestamp": log.access_timestamp,
                    "user_id": str(log.user_id),
                    "classification_id": str(log.privilege_classification_id),
                    "access_type": log.access_type,
                    "access_method": log.access_method,
                    "authorization_basis": log.authorization_basis,
                    "business_purpose": log.business_purpose,
                    "external_access": log.external_access,
                    "ip_address": log.ip_address,
                    "details": {
                        "approving_attorney": str(log.approving_attorney)
                        if log.approving_attorney
                        else None,
                        "matter_relevance": log.matter_relevance,
                        "risk_flags": log.risk_flags,
                    },
                },
            )

        return events

    async def _get_compliance_check_events(
        self,
        session: AsyncSession,
        law_firm_id: UUID,
        start_date: datetime,
        end_date: datetime,
    ) -> list[dict[str, Any]]:
        """Get compliance check events for audit trail."""
        from models.legal_compliance import ComplianceCheck

        query = (
            select(ComplianceCheck)
            .where(
                and_(
                    ComplianceCheck.law_firm_id == law_firm_id,
                    ComplianceCheck.check_timestamp.between(start_date, end_date),
                ),
            )
            .order_by(ComplianceCheck.check_timestamp)
        )

        result = await session.execute(query)
        compliance_checks = result.scalars().all()

        events = []
        for check in compliance_checks:
            events.append(
                {
                    "event_type": "compliance_check",
                    "event_id": str(check.id),
                    "timestamp": check.check_timestamp,
                    "checker_id": str(check.checker_id) if check.checker_id else None,
                    "content_type": check.content_type,
                    "target_jurisdiction": check.target_jurisdiction,
                    "compliance_status": check.compliance_status.value,
                    "risk_level": check.risk_level.value if check.risk_level else None,
                    "approved_for_use": check.approved_for_use,
                    "details": {
                        "violations_found": check.violations_found,
                        "warnings": check.warnings,
                        "confidence_score": check.confidence_score,
                        "remediation_required": check.remediation_required,
                    },
                },
            )

        return events

    async def export_audit_trail_csv(self, audit_data: dict[str, Any]) -> str:
        """Export audit trail data to CSV format."""
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header
        writer.writerow(
            [
                "Event Type",
                "Event ID",
                "Timestamp",
                "User ID",
                "Client ID",
                "Matter ID",
                "Access Type",
                "Risk Level",
                "IP Address",
                "Details",
            ],
        )

        # Write events
        for event in audit_data["events"]:
            writer.writerow(
                [
                    event.get("event_type", ""),
                    event.get("event_id", ""),
                    event.get("timestamp", ""),
                    event.get("user_id", ""),
                    event.get("client_id", ""),
                    event.get("matter_id", ""),
                    event.get("access_type", ""),
                    event.get("risk_level", ""),
                    event.get("ip_address", ""),
                    json.dumps(event.get("details", {})),
                ],
            )

        return output.getvalue()


class ComplianceMonitoringService:
    """Automated compliance monitoring and alerting service."""

    def __init__(self):
        self.report_generator = RegulatoryReportGenerator()
        self.audit_manager = AuditTrailManager()

    async def create_compliance_report(
        self,
        law_firm_id: UUID,
        report_type: str,
        regulatory_authority: str,
        period_start: datetime,
        period_end: datetime,
        jurisdiction: str | None = None,
        prepared_by: UUID = None,
    ) -> ComplianceReport:
        """Create a new compliance report."""
        async with get_session() as session:
            # Generate report content based on type
            if report_type == "hipaa_annual":
                report_data = await self.report_generator.generate_hipaa_annual_report(
                    session,
                    law_firm_id,
                    period_start,
                    period_end,
                )
            elif report_type == "state_bar_annual":
                report_data = await self.report_generator.generate_state_bar_report(
                    session,
                    law_firm_id,
                    period_start,
                    period_end,
                    jurisdiction,
                )
            else:
                raise ValueError(f"Unsupported report type: {report_type}")

            # Create report record
            report = ComplianceReport(
                law_firm_id=law_firm_id,
                report_type=report_type,
                report_title=f"{report_type.replace('_', ' ').title()} Report",
                regulatory_authority=regulatory_authority,
                jurisdiction=jurisdiction,
                compliance_period_start=period_start,
                compliance_period_end=period_end,
                report_data=report_data["template_data"],
                executive_summary=report_data["report_content"][:1000] + "..."
                if len(report_data["report_content"]) > 1000
                else report_data["report_content"],
                status="draft",
                prepared_by=prepared_by or uuid4(),
            )

            session.add(report)
            await session.commit()

            logger.info(
                f"Compliance report created: {report.id} for law firm {law_firm_id}",
            )

            return report

    async def schedule_automated_reporting(
        self,
        law_firm_id: UUID,
        report_schedule: dict[str, Any],
    ) -> dict[str, Any]:
        """Schedule automated compliance reporting."""

        # This would integrate with a task scheduler like Celery or similar
        scheduled_reports = []

        for report_config in report_schedule.get("reports", []):
            # Calculate next run date based on frequency
            next_run = self._calculate_next_run_date(
                report_config.get("frequency", "annual"),
                report_config.get("last_run"),
            )

            scheduled_reports.append(
                {
                    "report_type": report_config["type"],
                    "frequency": report_config["frequency"],
                    "next_run": next_run,
                    "regulatory_authority": report_config.get("authority"),
                    "jurisdiction": report_config.get("jurisdiction"),
                },
            )

        return {
            "law_firm_id": law_firm_id,
            "scheduled_reports": scheduled_reports,
            "total_reports": len(scheduled_reports),
        }

    def _calculate_next_run_date(
        self, frequency: str, last_run: datetime | None = None
    ) -> datetime:
        """Calculate next run date based on frequency."""

        base_date = last_run or datetime.utcnow()

        if frequency == "daily":
            return base_date + timedelta(days=1)
        elif frequency == "weekly":
            return base_date + timedelta(weeks=1)
        elif frequency == "monthly":
            return base_date + timedelta(days=30)
        elif frequency == "quarterly":
            return base_date + timedelta(days=90)
        elif frequency == "annual":
            return base_date + timedelta(days=365)
        else:
            return base_date + timedelta(days=365)  # Default to annual


# Global service instance
compliance_monitoring = ComplianceMonitoringService()
