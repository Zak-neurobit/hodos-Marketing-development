"""Legal Compliance API Endpoints.

This module provides REST API endpoints for:
- HIPAA compliance management and BAA tracking
- State bar advertising compliance checking (all 50 states)
- Attorney-client privilege protection
- Compliance assessments and reporting
- Real-time compliance monitoring and alerts
"""

from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from loguru import logger
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.database import get_db
from core.legal_compliance import (
    AttorneyVerificationResult,
    LegalComplianceFramework,
    StateBarComplianceEngine,
    StateJurisdiction,
)
from core.security_middleware import SecurityEvent, SecurityLogger
from models.legal_compliance import (
    BusinessAssociateAgreement,
    Client,
    ComplianceAlert,
    ComplianceAssessment,
    ComplianceCheck,
    ComplianceFramework,
    ComplianceReport,
    ComplianceStatus,
    HIPAABreachIncident,
    LawFirm,
    LegalMatter,
    PHIAccessLog,
    PHIDataType,
    PrivilegeAccessLog,
    PrivilegeClassification,
    PrivilegeLevel,
    RiskLevel,
    StateBarRule,
)
from services.legal_compliance_service import compliance_service

router = APIRouter(prefix="/api/v1/compliance", tags=["Legal Compliance"])


# Pydantic models for request/response
class ComplianceCheckRequest(BaseModel):
    """Request model for compliance checking."""

    content_type: str = Field(
        ...,
        description="Type of content (ad_copy, website, brochure, etc.)",
    )
    content_title: Optional[str] = Field(None, description="Title of the content")
    content_text: str = Field(..., description="Content text to check")
    target_jurisdiction: str = Field(
        ...,
        description="Target state code (e.g., 'CA', 'NY')",
    )
    practice_area: Optional[str] = Field(
        None, description="Practice area (personal_injury, medical_malpractice, etc.)"
    )
    campaign_id: UUID | None = Field(None, description="Associated campaign ID")
    medical_information: bool = Field(
        False, description="Whether content contains medical information"
    )


class MultiStateComplianceRequest(BaseModel):
    """Request model for multi-state compliance checking."""

    content_type: str = Field(..., description="Type of content")
    content_title: str | None = Field(None, description="Content title")
    content_text: str = Field(..., description="Content to validate")
    target_states: list[str] = Field(
        ..., description="List of state codes to check against"
    )
    practice_area: str | None = Field(None, description="Practice area")
    medical_information: bool = Field(False, description="Contains medical information")
    urgent_review: bool = Field(False, description="Requires urgent review")


class AttorneyVerificationRequest(BaseModel):
    """Request model for attorney verification."""

    attorney_name: str = Field(..., description="Attorney full name")
    bar_numbers: dict[str, str] = Field(..., description="Bar numbers by state code")
    specializations: list[str] | None = Field(
        None, description="Attorney specializations"
    )
    check_disciplinary: bool = Field(True, description="Check disciplinary history")
    check_insurance: bool = Field(
        True,
        description="Check professional liability insurance",
    )


class ComplianceCheckResponse(BaseModel):
    """Response model for compliance check results."""

    id: UUID
    compliance_status: ComplianceStatus
    risk_level: RiskLevel
    confidence_score: int | None
    violations_found: List[Dict[str, Any]]
    warnings: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    required_disclaimers: list[Dict[str, Any]]
    remediation_required: bool
    remediation_deadline: Optional[datetime]
    created_at: datetime


class PHIAccessRequest(BaseModel):
    """Request model for PHI access logging."""

    phi_data_type: PHIDataType
    access_type: str = Field(
        ...,
        description="Type of access (view, edit, export, etc.)",
    )
    client_id: Optional[UUID] = Field(None, description="Client ID if applicable")
    matter_id: Optional[UUID] = Field(None, description="Matter ID if applicable")
    access_purpose: str = Field(..., description="Business justification for access")
    data_elements_accessed: Dict[str, Any] | None = Field(
        None, description="Specific PHI elements"
    )


class BreachIncidentRequest(BaseModel):
    """Request model for HIPAA breach incident reporting."""

    incident_type: str = Field(
        ...,
        description="Type of incident (theft, loss, unauthorized_access, etc.)",
    )
    description: str = Field(..., description="Detailed description of the incident")
    phi_types_affected: List[PHIDataType] = Field(
        ...,
        description="Types of PHI affected",
    )
    individuals_affected_count: int = Field(
        ..., description="Number of individuals affected"
    )
    discovery_date: datetime = Field(..., description="When the breach was discovered")
    incident_date: datetime | None = Field(
        None, description="When the breach occurred (if known)"
    )


class PrivilegeClassificationRequest(BaseModel):
    """Request model for document privilege classification."""

    matter_id: UUID
    client_id: UUID
    document_id: str = Field(..., description="Document identifier")
    document_type: str = Field(
        ...,
        description="Type of document (email, memo, contract, etc.)",
    )
    document_title: Optional[str] = Field(None, description="Document title")
    document_path: Optional[str] = Field(None, description="Path to document")
    privilege_level: PrivilegeLevel = Field(default=PrivilegeLevel.CONFIDENTIAL)


class ComplianceAssessmentRequest(BaseModel):
    """Request model for compliance assessments."""

    assessment_type: str = Field(
        ...,
        description="Type of assessment (annual, incident_response, audit_prep)",
    )
    assessment_title: str = Field(..., description="Assessment title")
    compliance_frameworks: List[ComplianceFramework] = Field(
        ...,
        description="Frameworks to assess",
    )
    assessment_scope: Optional[Dict[str, Any]] = Field(
        None, description="Scope of assessment"
    )


# Authentication dependency (simplified for example)
async def get_current_user_id() -> UUID:
    """Get current user ID from authentication context."""
    # In production, this would extract from JWT token or session
    return UUID("00000000-0000-0000-0000-000000000001")


async def get_current_law_firm_id() -> UUID:
    """Get current law firm ID from user context."""
    # In production, this would be derived from user's law firm association
    return UUID("00000000-0000-0000-0000-000000000002")


# State Bar Compliance Endpoints
@router.post("/advertising/check", response_model=ComplianceCheckResponse)
async def check_advertising_compliance(
    request: ComplianceCheckRequest,
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    user_id: UUID = Depends(get_current_user_id),
):
    """Check advertising content for state bar compliance with enhanced state-specific validation."""
    try:
        # Validate target jurisdiction
        valid_states = {
            "AL",
            "AK",
            "AZ",
            "AR",
            "CA",
            "CO",
            "CT",
            "DE",
            "FL",
            "GA",
            "HI",
            "ID",
            "IL",
            "IN",
            "IA",
            "KS",
            "KY",
            "LA",
            "ME",
            "MD",
            "MA",
            "MI",
            "MN",
            "MS",
            "MO",
            "MT",
            "NE",
            "NV",
            "NH",
            "NJ",
            "NM",
            "NY",
            "NC",
            "ND",
            "OH",
            "OK",
            "OR",
            "PA",
            "RI",
            "SC",
            "SD",
            "TN",
            "TX",
            "UT",
            "VT",
            "VA",
            "WA",
            "WV",
            "WI",
            "WY",
        }

        if request.target_jurisdiction not in valid_states:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid jurisdiction. Must be one of: {', '.join(valid_states)}",
            )

        # Initialize enhanced compliance framework
        compliance_framework = LegalComplianceFramework(db)

        # Perform comprehensive compliance check
        validation_result = await compliance_framework.validate_marketing_content(
            content=request.content_text,
            content_type=request.content_type,
            jurisdiction=request.target_jurisdiction,
            medical_information=request.medical_information,
            practice_area=request.practice_area,
        )

        if not validation_result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=validation_result.get("error", "Compliance check failed"),
            )

        compliance_data = validation_result["data"]

        # Create compliance check record
        compliance_check = ComplianceCheck(
            law_firm_id=law_firm_id,
            campaign_id=request.campaign_id,
            content_type=request.content_type,
            content_title=request.content_title,
            content_text=request.content_text,
            target_jurisdiction=request.target_jurisdiction,
            check_type="automated_enhanced",
            checker_id=user_id,
            compliance_status=ComplianceStatus.COMPLIANT
            if compliance_data["compliance_score"] >= 90
            else ComplianceStatus.NON_COMPLIANT,
            risk_level=RiskLevel.HIGH
            if compliance_data["blocking_violations"]
            else RiskLevel.MEDIUM
            if compliance_data["requires_review"]
            else RiskLevel.LOW,
            confidence_score=compliance_data["compliance_score"],
            violations_found=compliance_data["violations"],
            recommendations=compliance_data["recommendations"],
            remediation_required=compliance_data["requires_review"],
        )

        db.add(compliance_check)
        await db.commit()
        await db.refresh(compliance_check)

        logger.info(
            f"Compliance check completed: {compliance_check.id} for law firm {law_firm_id}",
        )

        return ComplianceCheckResponse(
            id=compliance_check.id,
            compliance_status=compliance_check.compliance_status,
            risk_level=compliance_check.risk_level,
            confidence_score=compliance_check.confidence_score,
            violations_found=compliance_check.violations_found or [],
            warnings=compliance_check.warnings or [],
            recommendations=compliance_check.recommendations or [],
            required_disclaimers=compliance_check.required_disclaimers or [],
            remediation_required=compliance_check.remediation_required,
            remediation_deadline=compliance_check.remediation_deadline,
            created_at=compliance_check.created_at,
        )

    except Exception as e:
        logger.error(f"Error in compliance check: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform compliance check",
        )


@router.post("/advertising/multi-state-check")
async def multi_state_compliance_check(
    request: MultiStateComplianceRequest,
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    user_id: UUID = Depends(get_current_user_id),
):
    """Perform comprehensive compliance check across multiple states simultaneously."""
    try:
        # Initialize enhanced compliance framework
        compliance_framework = LegalComplianceFramework(db)

        # Perform comprehensive multi-state check
        validation_result = await compliance_framework.comprehensive_compliance_check(
            content=request.content_text,
            content_type=request.content_type,
            target_states=request.target_states,
            practice_area=request.practice_area,
            medical_information=request.medical_information,
        )

        if not validation_result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=validation_result.get(
                    "error",
                    "Multi-state compliance check failed",
                ),
            )

        compliance_data = validation_result["data"]

        # Log the comprehensive check
        for state_code in request.target_states:
            if state_code in compliance_data["state_results"]:
                state_result = compliance_data["state_results"][state_code]

                compliance_check = ComplianceCheck(
                    law_firm_id=law_firm_id,
                    content_type=request.content_type,
                    content_title=request.content_title,
                    content_text=request.content_text,
                    target_jurisdiction=state_code,
                    check_type="multi_state_automated",
                    checker_id=user_id,
                    compliance_status=ComplianceStatus.COMPLIANT
                    if state_result["compliance_score"] >= 90
                    else ComplianceStatus.NON_COMPLIANT,
                    risk_level=RiskLevel.CRITICAL
                    if any(
                        v["severity"] == "blocking" for v in state_result["violations"]
                    )
                    else RiskLevel.HIGH,
                    confidence_score=state_result["compliance_score"],
                    violations_found=state_result["violations"],
                    recommendations=state_result["recommendations"],
                    remediation_required=state_result["requires_review"],
                )

                db.add(compliance_check)

        await db.commit()

        return {
            "success": True,
            "overall_compliance_score": compliance_data["overall_compliance_score"],
            "marketing_approved": compliance_data["marketing_approved"],
            "requires_legal_review": compliance_data["requires_legal_review"],
            "states_checked": len(request.target_states),
            "blocking_violations_count": len(compliance_data["blocking_violations"]),
            "critical_violations_count": len(compliance_data["critical_violations"]),
            "auto_fixable_issues_count": len(compliance_data["auto_fixable_issues"]),
            "state_results": compliance_data["state_results"],
            "recommendations": compliance_data["recommendations"],
            "timestamp": validation_result["timestamp"],
        }

    except Exception as e:
        logger.error(f"Error in multi-state compliance check: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform multi-state compliance check",
        )


@router.post("/attorney/verify")
async def verify_attorney_credentials(
    request: AttorneyVerificationRequest,
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    user_id: UUID = Depends(get_current_user_id),
):
    """Verify attorney credentials and licensing status across multiple states."""
    try:
        # Initialize enhanced compliance framework
        compliance_framework = LegalComplianceFramework(db)

        # Prepare attorney information
        attorney_info = {
            "name": request.attorney_name,
            "bar_numbers": request.bar_numbers,
            "specializations": request.specializations or [],
        }

        # Verify credentials across all states
        verification_result = await compliance_framework.verify_attorney_credentials(
            attorney_info=attorney_info,
        )

        if not verification_result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=verification_result.get("error", "Attorney verification failed"),
            )

        verification_data = verification_result["data"]

        logger.info(
            f"Attorney verification completed for {request.attorney_name}: {verification_data['overall_status']}",
        )

        return {
            "success": True,
            "attorney_name": verification_data["attorney_name"],
            "overall_status": verification_data["overall_status"],
            "states_verified": len(verification_data["verification_results"]),
            "verification_results": verification_data["verification_results"],
            "warnings": verification_data["warnings"],
            "blocking_issues": verification_data["blocking_issues"],
            "can_practice_marketing": verification_data["overall_status"] == "verified",
            "timestamp": verification_result["timestamp"],
        }

    except Exception as e:
        logger.error(f"Error verifying attorney credentials: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify attorney credentials",
        )


@router.get("/advertising/rules/{state}")
async def get_state_bar_rules(
    state: str,
    db: AsyncSession = Depends(get_db),
    practice_area: str | None = Query(None, description="Filter by practice area"),
):
    """Get comprehensive state bar advertising rules for a specific state."""

    try:
        query = select(StateBarRule).where(StateBarRule.state == state.upper())

        if practice_area:
            query = query.where(StateBarRule.practice_areas.contains([practice_area]))

        query = query.order_by(StateBarRule.effective_date.desc())
        result = await db.execute(query)
        rules = result.scalars().all()

        return [
            {
                "id": rule.id,
                "rule_number": rule.rule_number,
                "rule_title": rule.rule_title,
                "effective_date": rule.effective_date,
                "applies_to_marketing": rule.applies_to_marketing,
                "applies_to_advertising": rule.applies_to_advertising,
                "key_requirements": rule.key_requirements,
                "mandatory_disclaimers": rule.mandatory_disclaimers,
            }
            for rule in rules
        ]

    except Exception as e:
        logger.error(f"Error fetching state bar rules for {state}: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch state bar rules",
        )


@router.get("/advertising/checks")
async def get_compliance_checks(
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    status: ComplianceStatus | None = Query(
        None, description="Filter by compliance status"
    ),
    limit: int = Query(50, le=100, description="Number of results to return"),
    offset: int = Query(0, description="Number of results to skip"),
):
    """Get compliance check history for the law firm."""
    try:
        query = select(ComplianceCheck).where(
            ComplianceCheck.law_firm_id == law_firm_id
        )

        if status:
            query = query.where(ComplianceCheck.compliance_status == status)

        query = (
            query.order_by(desc(ComplianceCheck.check_timestamp))
            .offset(offset)
            .limit(limit)
        )

        result = await db.execute(query)
        checks = result.scalars().all()

        return [
            {
                "id": check.id,
                "content_type": check.content_type,
                "content_title": check.content_title,
                "target_jurisdiction": check.target_jurisdiction,
                "compliance_status": check.compliance_status,
                "risk_level": check.risk_level,
                "check_timestamp": check.check_timestamp,
                "remediation_required": check.remediation_required,
                "approved_for_use": check.approved_for_use,
            }
            for check in checks
        ]

    except Exception as e:
        logger.error(f"Error fetching compliance checks: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch compliance checks",
        )


# HIPAA Compliance Endpoints
@router.post("/hipaa/phi-access")
async def log_phi_access(
    request: PHIAccessRequest,
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    user_id: UUID = Depends(get_current_user_id),
):
    """Log PHI access for HIPAA compliance monitoring."""
    try:
        # Log the PHI access
        access_log = await compliance_service.hipaa_engine.log_phi_access(
            session=db,
            law_firm_id=law_firm_id,
            user_id=user_id,
            phi_data_type=request.phi_data_type,
            access_type=request.access_type,
            client_id=request.client_id,
            matter_id=request.matter_id,
            access_purpose=request.access_purpose,
            data_elements_accessed=request.data_elements_accessed,
        )

        logger.info(f"PHI access logged: {access_log.id} for user {user_id}")

        return {
            "id": access_log.id,
            "access_timestamp": access_log.access_timestamp,
            "risk_level": access_log.risk_level,
            "message": "PHI access logged successfully",
        }

    except Exception as e:
        logger.error(f"Error logging PHI access: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to log PHI access",
        )


@router.post("/hipaa/breach-incident")
async def report_breach_incident(
    request: BreachIncidentRequest,
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    user_id: UUID = Depends(get_current_user_id),
):
    """Report a HIPAA breach incident."""
    try:
        # Create breach incident
        breach_incident = await compliance_service.hipaa_engine.create_breach_incident(
            session=db,
            law_firm_id=law_firm_id,
            incident_type=request.incident_type,
            description=request.description,
            phi_types_affected=request.phi_types_affected,
            individuals_affected_count=request.individuals_affected_count,
            discovery_date=request.discovery_date,
            created_by=user_id,
            incident_date=request.incident_date,
        )

        logger.critical(
            f"HIPAA breach incident reported: {breach_incident.incident_number}",
        )

        return {
            "id": breach_incident.id,
            "incident_number": breach_incident.incident_number,
            "requires_hhs_notification": breach_incident.requires_hhs_notification,
            "requires_media_notification": breach_incident.requires_media_notification,
            "risk_level": breach_incident.risk_level,
            "status": breach_incident.status,
        }

    except Exception as e:
        logger.error(f"Error reporting breach incident: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to report breach incident",
        )


@router.get("/hipaa/phi-access-logs")
async def get_phi_access_logs(
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    client_id: UUID | None = Query(None, description="Filter by client"),
    user_id: Optional[UUID] = Query(None, description="Filter by user"),
    start_date: Optional[datetime] = Query(
        None, description="Start date for filtering"
    ),
    end_date: datetime | None = Query(None, description="End date for filtering"),
    limit: int = Query(50, le=100, description="Number of results to return"),
):
    """Get PHI access logs for compliance monitoring."""
    try:
        query = select(PHIAccessLog).where(PHIAccessLog.law_firm_id == law_firm_id)

        if client_id:
            query = query.where(PHIAccessLog.client_id == client_id)

        if user_id:
            query = query.where(PHIAccessLog.user_id == user_id)

        if start_date:
            query = query.where(PHIAccessLog.access_timestamp >= start_date)

        if end_date:
            query = query.where(PHIAccessLog.access_timestamp <= end_date)

        query = query.order_by(desc(PHIAccessLog.access_timestamp)).limit(limit)

        result = await db.execute(query)
        logs = result.scalars().all()

        return [
            {
                "id": log.id,
                "user_id": log.user_id,
                "client_id": log.client_id,
                "phi_data_type": log.phi_data_type,
                "access_type": log.access_type,
                "access_timestamp": log.access_timestamp,
                "access_purpose": log.access_purpose,
                "risk_level": log.risk_level,
                "ip_address": log.ip_address,
            }
            for log in logs
        ]

    except Exception as e:
        logger.error(f"Error fetching PHI access logs: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch PHI access logs",
        )


# Attorney-Client Privilege Endpoints
@router.post("/privilege/classify")
async def classify_document(
    request: PrivilegeClassificationRequest,
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    user_id: UUID = Depends(get_current_user_id),
):
    """Classify a document for attorney-client privilege protection."""
    try:
        classification = await compliance_service.privilege_engine.classify_document(
            session=db,
            law_firm_id=law_firm_id,
            matter_id=request.matter_id,
            client_id=request.client_id,
            document_id=request.document_id,
            document_type=request.document_type,
            document_title=request.document_title,
            document_path=request.document_path,
            classified_by=user_id,
            privilege_level=request.privilege_level,
        )

        logger.info(
            f"Document classified: {classification.id} with privilege level {request.privilege_level}",
        )

        return {
            "id": classification.id,
            "privilege_level": classification.privilege_level,
            "privilege_basis": classification.privilege_basis,
            "external_sharing_prohibited": classification.external_sharing_prohibited,
            "conflict_check_required": classification.conflict_check_required,
            "classification_date": classification.classification_date,
        }

    except Exception as e:
        logger.error(f"Error classifying document: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to classify document",
        )


@router.post("/privilege/access/{classification_id}")
async def log_privilege_access(
    classification_id: UUID,
    access_type: str,
    business_purpose: str,
    db: AsyncSession = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    """Log access to privileged documents."""
    try:
        access_log = await compliance_service.privilege_engine.log_privilege_access(
            session=db,
            privilege_classification_id=classification_id,
            user_id=user_id,
            access_type=access_type,
            business_purpose=business_purpose,
        )

        return {
            "id": access_log.id,
            "access_timestamp": access_log.access_timestamp,
            "authorization_basis": access_log.authorization_basis,
            "external_access": access_log.external_access,
        }

    except Exception as e:
        logger.error(f"Error logging privilege access: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to log privilege access",
        )


# Compliance Assessment and Reporting Endpoints
@router.post("/assessments")
async def create_compliance_assessment(
    request: ComplianceAssessmentRequest,
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    user_id: UUID = Depends(get_current_user_id),
):
    """Create a new compliance assessment."""
    try:
        assessment = await compliance_service.conduct_compliance_assessment(
            law_firm_id=law_firm_id,
            assessment_type=request.assessment_type,
            assessment_title=request.assessment_title,
            compliance_frameworks=request.compliance_frameworks,
            assessor_id=user_id,
            assessment_scope=request.assessment_scope,
        )

        logger.info(f"Compliance assessment created: {assessment.id}")

        return {
            "id": assessment.id,
            "assessment_title": assessment.assessment_title,
            "assessment_type": assessment.assessment_type,
            "compliance_frameworks": assessment.compliance_frameworks,
            "overall_status": assessment.overall_status,
            "assessment_date": assessment.assessment_date,
        }

    except Exception as e:
        logger.error(f"Error creating compliance assessment: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create compliance assessment",
        )


@router.get("/alerts")
async def get_compliance_alerts(
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
    status: str | None = Query("active", description="Alert status filter"),
    severity: Optional[RiskLevel] = Query(None, description="Severity filter"),
    limit: int = Query(20, le=50, description="Number of results to return"),
):
    """Get active compliance alerts for the law firm."""
    try:
        query = select(ComplianceAlert).where(
            ComplianceAlert.law_firm_id == law_firm_id
        )

        if status:
            query = query.where(ComplianceAlert.status == status)

        if severity:
            query = query.where(ComplianceAlert.severity == severity)

        query = query.order_by(desc(ComplianceAlert.triggered_at)).limit(limit)

        result = await db.execute(query)
        alerts = result.scalars().all()

        return [
            {
                "id": alert.id,
                "alert_type": alert.alert_type,
                "alert_title": alert.alert_title,
                "compliance_framework": alert.compliance_framework,
                "severity": alert.severity,
                "status": alert.status,
                "triggered_at": alert.triggered_at,
                "deadline": alert.deadline,
                "trigger_data": alert.trigger_data,
            }
            for alert in alerts
        ]

    except Exception as e:
        logger.error(f"Error fetching compliance alerts: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch compliance alerts",
        )


@router.put("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
    user_id: UUID = Depends(get_current_user_id),
):
    """Acknowledge a compliance alert."""
    try:
        result = await db.execute(
            select(ComplianceAlert).where(ComplianceAlert.id == alert_id)
        )
        alert = result.scalar_one_or_none()

        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found",
            )

        alert.status = "acknowledged"
        alert.acknowledged_by = user_id
        alert.acknowledgment_date = datetime.utcnow()

        await db.commit()

        logger.info(f"Alert acknowledged: {alert_id} by user {user_id}")

        return {"message": "Alert acknowledged successfully"}

    except Exception as e:
        logger.error(f"Error acknowledging alert: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to acknowledge alert",
        )


@router.get("/dashboard")
async def get_compliance_dashboard(
    db: AsyncSession = Depends(get_db),
    law_firm_id: UUID = Depends(get_current_law_firm_id),
):
    """Get compliance dashboard data for the law firm."""
    try:
        # Get recent compliance checks
        recent_checks = await db.execute(
            select(
                func.count(ComplianceCheck.id).label("count"),
                ComplianceCheck.compliance_status,
            )
            .where(
                and_(
                    ComplianceCheck.law_firm_id == law_firm_id,
                    ComplianceCheck.check_timestamp
                    >= datetime.utcnow() - timedelta(days=30),
                ),
            )
            .group_by(ComplianceCheck.compliance_status)
        )

        # Get active alerts by severity
        active_alerts = await db.execute(
            select(
                func.count(ComplianceAlert.id).label("count"),
                ComplianceAlert.severity,
            )
            .where(
                and_(
                    ComplianceAlert.law_firm_id == law_firm_id,
                    ComplianceAlert.status == "active",
                ),
            )
            .group_by(ComplianceAlert.severity)
        )

        # Get recent PHI access events
        phi_access_count = await db.execute(
            select(func.count(PHIAccessLog.id)).where(
                and_(
                    PHIAccessLog.law_firm_id == law_firm_id,
                    PHIAccessLog.access_timestamp
                    >= datetime.utcnow() - timedelta(days=7),
                ),
            )
        )

        compliance_checks_summary = {
            row.compliance_status.value: row.count for row in recent_checks
        }
        alerts_summary = {row.severity.value: row.count for row in active_alerts}

        return {
            "compliance_checks_last_30_days": compliance_checks_summary,
            "active_alerts_by_severity": alerts_summary,
            "phi_access_events_last_7_days": phi_access_count.scalar() or 0,
            "overall_compliance_score": 85,  # Would be calculated based on actual metrics
            "last_updated": datetime.utcnow(),
        }

    except Exception as e:
        logger.error(f"Error fetching compliance dashboard: {e!s}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch compliance dashboard",
        )
