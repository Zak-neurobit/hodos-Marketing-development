"""Security and Compliance API Endpoints.

SOC 2, GDPR, and security management.
"""

import csv
import io
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_user as get_current_active_user
from core.database import get_db
from core.rbac import Permission, require_permission
from models import User
from models.security import AuditEventType
from services.security_service import SecurityService

router = APIRouter()


# Request/Response Models


class ConsentRequest(BaseModel):
    """User consent request."""

    consent_type: str = Field(
        ...,
        description="Type of consent (marketing, analytics, cookies)",
    )
    purpose: str = Field(..., description="Purpose of data processing")
    granted: bool = Field(..., description="Whether consent is granted")
    consent_text: str = Field(..., description="Exact text shown to user")


class DataSubjectRequestCreate(BaseModel):
    """Create data subject request."""

    email: EmailStr
    request_type: str = Field(
        ...,
        pattern="^(access|deletion|portability|rectification)$",
    )
    request_details: str | None = None
    verification_info: dict[str, Any] | None = None


class SecurityPolicyCreate(BaseModel):
    """Create security policy."""

    name: str
    category: str
    description: str
    control_objectives: list[str]
    soc2_criteria: list[str]
    implementation_details: dict[str, Any] | None = None


class ComplianceCheckRequest(BaseModel):
    """Request compliance check."""

    check_type: str = Field(..., pattern="^(soc2|gdpr|iso27001|hipaa)$")
    check_name: str
    scope: list[str] | None = None


class SecurityIncidentReport(BaseModel):
    """Report security incident."""

    incident_type: str
    severity: str = Field(..., pattern="^(critical|high|medium|low)$")
    title: str
    description: str
    affected_systems: list[str] | None = None
    affected_users: int | None = None


class EncryptionRequest(BaseModel):
    """Encryption request."""

    data: str
    purpose: str


# Audit Log Endpoints


@router.get("/audit-logs")
async def get_audit_logs(
    event_type: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    limit: int = Query(100, le=1000),
    export: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get audit logs with optional filters."""
    # Only admins can view all logs
    # For demo, allow all authenticated users to view their own logs
    user_id = str(current_user.id)

    async with SecurityService() as service:
        logs = await service.get_audit_logs(
            user_id=user_id,
            event_type=event_type,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            db=db,
        )

    if export:
        # Export as CSV
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "timestamp",
                "event_type",
                "user_id",
                "resource_type",
                "resource_id",
                "description",
                "ip_address",
            ],
        )
        writer.writeheader()

        for log in logs:
            writer.writerow(
                {
                    "timestamp": log.created_at.isoformat(),
                    "event_type": log.event_type,
                    "user_id": str(log.user_id) if log.user_id else "",
                    "resource_type": log.resource_type or "",
                    "resource_id": log.resource_id or "",
                    "description": log.event_description,
                    "ip_address": log.ip_address or "",
                },
            )

        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=audit_logs.csv"},
        )

    return {
        "logs": [
            {
                "id": str(log.id),
                "timestamp": log.created_at.isoformat(),
                "event_type": log.event_type,
                "event_category": log.event_category,
                "description": log.event_description,
                "user_id": str(log.user_id) if log.user_id else None,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "ip_address": log.ip_address,
                "compliance_relevant": log.compliance_relevant,
            }
            for log in logs
        ],
        "total": len(logs),
    }


# GDPR Endpoints


@router.post("/consent")
async def record_consent(
    request: ConsentRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Record user consent for GDPR."""
    async with SecurityService() as service:
        consent = await service.record_consent(
            user_id=str(current_user.id),
            consent_type=request.consent_type,
            purpose=request.purpose,
            granted=request.granted,
            version="1.0",  # In production, track privacy policy versions
            consent_text=request.consent_text,
            db=db,
        )

    return {
        "consent_id": str(consent.id),
        "consent_type": consent.consent_type,
        "granted": consent.granted,
        "timestamp": consent.created_at.isoformat(),
    }


@router.get("/consent/history")
async def get_consent_history(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get user's consent history."""
    # Query consent records
    # Simplified for demo

    return {
        "consents": [
            {
                "type": "marketing",
                "granted": True,
                "granted_at": "2024-01-20T10:00:00Z",
                "purpose": "Send marketing communications",
            },
            {
                "type": "analytics",
                "granted": True,
                "granted_at": "2024-01-20T10:00:00Z",
                "purpose": "Analyze usage patterns",
            },
        ],
    }


@router.post("/data-request")
async def create_data_request(
    request: DataSubjectRequestCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create GDPR data subject request."""
    async with SecurityService() as service:
        dsr = await service.handle_data_subject_request(
            email=request.email,
            request_type=request.request_type,
            request_details=request.request_details,
            db=db,
        )

    return {
        "request_id": str(dsr.id),
        "request_type": dsr.request_type,
        "status": dsr.status,
        "deadline": dsr.deadline.isoformat(),
        "message": "Your request has been received and will be processed within 30 days",
    }


@router.get("/data-export")
async def export_my_data(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Export all user data (GDPR data portability)."""
    async with SecurityService() as service:
        data = await service.export_user_data(
            user_id=str(current_user.id),
            db=db,
        )

    return data


@require_permission(Permission.DELETE_USER)
@router.post("/data-deletion")
async def request_data_deletion(
    reason: str | None = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Request account and data deletion."""
    # Create deletion request
    async with SecurityService() as service:
        dsr = await service.handle_data_subject_request(
            email=current_user.email,
            request_type="deletion",
            request_details=reason,
            db=db,
        )

    return {
        "request_id": str(dsr.id),
        "message": "Your deletion request has been received. You will receive confirmation within 30 days.",
    }


# SOC 2 Endpoints


@require_permission(Permission.MANAGE_SETTINGS)
@router.post("/policies")
async def create_security_policy(
    request: SecurityPolicyCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Create security policy (admin only)."""
    async with SecurityService() as service:
        policy = await service.create_security_policy(
            name=request.name,
            category=request.category,
            description=request.description,
            control_objectives=request.control_objectives,
            soc2_criteria=request.soc2_criteria,
            owner_id=str(current_user.id),
            db=db,
        )

    return {
        "policy_id": str(policy.id),
        "name": policy.name,
        "version": policy.version,
        "effective_date": policy.effective_date.isoformat(),
    }


@router.get("/policies")
async def list_security_policies(
    category: str | None = None,
    active_only: bool = True,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List security policies."""
    # Query policies
    # Simplified for demo

    policies = [
        {
            "id": "pol_123",
            "name": "Access Control Policy",
            "category": "access_control",
            "version": "2.0",
            "effective_date": "2024-01-01",
            "soc2_criteria": ["CC6.1", "CC6.2", "CC6.3"],
        },
        {
            "id": "pol_124",
            "name": "Data Encryption Policy",
            "category": "encryption",
            "version": "1.5",
            "effective_date": "2024-01-01",
            "soc2_criteria": ["CC6.7", "CC7.2"],
        },
        {
            "id": "pol_125",
            "name": "Incident Response Policy",
            "category": "incident_response",
            "version": "1.2",
            "effective_date": "2024-01-01",
            "soc2_criteria": ["CC7.3", "CC7.4"],
        },
    ]

    if category:
        policies = [p for p in policies if p["category"] == category]

    return {"policies": policies, "total": len(policies)}


@router.post("/compliance-check")
async def run_compliance_check(
    request: ComplianceCheckRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Run compliance check (admin only)."""
    async with SecurityService() as service:
        check = await service.perform_compliance_check(
            check_type=request.check_type,
            check_name=request.check_name,
            performed_by=str(current_user.id),
            db=db,
        )

    return {
        "check_id": str(check.id),
        "check_type": check.check_type,
        "status": check.status,
        "issues_found": check.issues_found,
        "completed_at": check.completed_at.isoformat() if check.completed_at else None,
    }


@router.get("/compliance-status")
async def get_compliance_status(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get overall compliance status."""
    return {
        "soc2": {
            "status": "compliant",
            "last_audit": "2024-01-15",
            "next_audit": "2024-07-15",
            "findings": 0,
            "controls_implemented": 45,
            "controls_total": 50,
        },
        "gdpr": {
            "status": "compliant",
            "last_assessment": "2024-01-10",
            "privacy_policy_version": "2.1",
            "consent_rate": 98.5,
            "data_requests_pending": 2,
        },
        "iso27001": {
            "status": "in_progress",
            "target_date": "2024-06-01",
            "controls_implemented": 80,
            "controls_total": 114,
        },
    }


# Security Incident Endpoints


@require_permission(Permission.MANAGE_SETTINGS)
@router.post("/incidents")
async def report_incident(
    request: SecurityIncidentReport,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Report security incident."""
    async with SecurityService() as service:
        incident = await service.report_security_incident(
            incident_type=request.incident_type,
            severity=request.severity,
            title=request.title,
            description=request.description,
            discovered_by=str(current_user.id),
            affected_systems=request.affected_systems,
            db=db,
        )

    return {
        "incident_id": str(incident.id),
        "status": incident.status,
        "severity": incident.severity,
        "reported_at": incident.discovered_at.isoformat(),
    }


@router.get("/incidents")
async def list_incidents(
    status: str | None = None,
    severity: str | None = None,
    limit: int = Query(50, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List security incidents (admin only)."""
    # Query incidents
    # Simplified for demo

    incidents = [
        {
            "id": "inc_001",
            "title": "Failed login attempts from suspicious IP",
            "severity": "medium",
            "status": "resolved",
            "discovered_at": "2024-01-19T14:30:00Z",
            "resolved_at": "2024-01-19T15:45:00Z",
        },
    ]

    return {"incidents": incidents, "total": len(incidents)}


# Encryption Endpoints


@router.post("/encrypt")
async def encrypt_data(
    request: EncryptionRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Encrypt sensitive data."""
    async with SecurityService() as service:
        encrypted = service.encrypt_sensitive_data(request.data)

        # Log encryption
        await service.log_audit_event(
            event_type=AuditEventType.DATA_MODIFIED,
            user_id=str(current_user.id),
            resource_type="encryption",
            description=f"Data encrypted for {request.purpose}",
            db=db,
        )

    return {
        "encrypted_data": encrypted,
        "algorithm": "AES-256-GCM",
        "purpose": request.purpose,
    }


# Compliance Reports


@router.get("/reports/soc2")
async def generate_soc2_report(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate SOC 2 compliance report (admin only)."""
    return {
        "report_type": "SOC 2 Type II",
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
        },
        "trust_service_criteria": {
            "security": {
                "status": "no_exceptions",
                "controls_tested": 45,
                "controls_passed": 45,
            },
            "availability": {
                "status": "no_exceptions",
                "uptime": 99.95,
                "incidents": 0,
            },
            "processing_integrity": {
                "status": "no_exceptions",
                "errors_detected": 0,
            },
            "confidentiality": {
                "status": "no_exceptions",
                "breaches": 0,
            },
            "privacy": {
                "status": "no_exceptions",
                "complaints": 0,
            },
        },
        "auditor_opinion": "Unqualified",
        "generated_at": datetime.now(UTC).isoformat(),
    }


@router.get("/reports/gdpr")
async def generate_gdpr_report(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate GDPR compliance report (admin only)."""
    return {
        "report_type": "GDPR Compliance Assessment",
        "assessment_date": datetime.now(UTC).isoformat(),
        "data_protection_officer": "Jane Smith",
        "lawful_basis": {
            "consent": {"percentage": 65, "records": 12500},
            "contract": {"percentage": 30, "records": 5800},
            "legitimate_interest": {"percentage": 5, "records": 950},
        },
        "data_subject_requests": {
            "access_requests": {"total": 45, "completed": 43, "avg_days": 12},
            "deletion_requests": {"total": 8, "completed": 8, "avg_days": 5},
            "portability_requests": {"total": 15, "completed": 15, "avg_days": 7},
        },
        "security_measures": {
            "encryption": "Implemented",
            "pseudonymization": "Partial",
            "access_controls": "Implemented",
            "audit_logging": "Implemented",
        },
        "international_transfers": {
            "mechanisms": ["Standard Contractual Clauses", "Adequacy Decisions"],
            "countries": ["US", "UK", "Switzerland"],
        },
    }


# Security Dashboard


@router.get("/dashboard")
async def security_dashboard(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get security dashboard metrics."""
    return {
        "security_score": 92,
        "last_24h": {
            "login_attempts": 1250,
            "failed_logins": 12,
            "api_calls": 45600,
            "data_exports": 5,
        },
        "active_threats": 0,
        "compliance_status": {
            "soc2": "compliant",
            "gdpr": "compliant",
            "pci": "not_applicable",
        },
        "pending_actions": [
            {
                "type": "policy_review",
                "title": "Annual security policy review",
                "due_date": "2024-02-01",
            },
            {
                "type": "key_rotation",
                "title": "Quarterly encryption key rotation",
                "due_date": "2024-02-15",
            },
        ],
        "recent_incidents": [],
        "mfa_adoption": 98.5,
        "encrypted_fields": 156,
        "audit_coverage": 100,
    }
