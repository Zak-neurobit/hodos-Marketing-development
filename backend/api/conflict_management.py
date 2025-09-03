"""HODOS Conflict Management API Endpoints.

API endpoints for legal conflict checking, attorney-client privilege protection,
and ethical wall management. Ensures compliance with legal ethics rules.
"""

from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.core.conflict_checker import (
    ConflictChecker,
    PrivilegeLevel,
    PrivilegeProtector,
)
from backend.core.database import get_db
from backend.models.conflict_management import (
    ConflictCheck,
    EthicsCompliance,
    InformationBarrier,
    PrivilegeAccess,
    ProspectiveClient,
)

router = APIRouter(prefix="/api/v1/conflict-management", tags=["conflict-management"])


# Pydantic models for API requests/responses
class ConflictCheckRequest(BaseModel):
    """Request model for conflict checking."""

    prospective_client_id: str = Field(..., description="ID of prospective client")
    matter_description: str = Field(
        ...,
        min_length=10,
        description="Description of the legal matter",
    )
    opposing_parties: Optional[list[str]] = Field(
        None, description="List of opposing party IDs"
    )
    related_parties: list[str] | None = Field(
        None, description="List of related party IDs"
    )
    practice_area: Optional[str] = Field(None, description="Practice area of law")


class ConflictCheckResponse(BaseModel):
    """Response model for conflict check results."""

    check_id: str
    has_conflict: bool
    severity: str
    conflict_type: str
    ethical_rules: list[str]
    conflicted_parties: list[str]
    affected_matters: list[str]
    can_waive: bool
    waiver_requirements: list[str]
    recommended_action: str
    details: str
    privilege_barriers: list[str]
    created_date: datetime


class InformationBarrierRequest(BaseModel):
    """Request model for creating information barriers."""

    matter_id: str = Field(..., description="Primary matter ID")
    conflicted_matter_id: str = Field(..., description="Conflicted matter ID")
    barrier_type: str = Field("ethical_wall", description="Type of barrier")
    restrictions: dict[str, Any] = Field(..., description="Barrier restrictions")
    authorized_personnel: list[str] | None = Field(
        None, description="Authorized personnel"
    )


class PrivilegeAccessRequest(BaseModel):
    """Request model for checking privilege access."""

    user_id: str = Field(..., description="User requesting access")
    matter_id: str = Field(..., description="Matter ID")
    document_id: str | None = Field(None, description="Specific document ID")
    access_type: str = Field(..., description="Type of access requested")


class ConflictReportRequest(BaseModel):
    """Request model for conflict reports."""

    start_date: datetime | None = Field(None, description="Report start date")
    end_date: Optional[datetime] = Field(None, description="Report end date")
    include_resolved: bool = Field(False, description="Include resolved conflicts")
    practice_area: Optional[str] = Field(None, description="Filter by practice area")
    severity_filter: str | None = Field(None, description="Filter by severity level")


class ProspectiveClientRequest(BaseModel):
    """Request model for prospective client tracking."""

    name: str = Field(..., min_length=2, description="Prospective client name")
    email: str | None = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    company: Optional[str] = Field(None, description="Company name")
    matter_description: str = Field(
        ...,
        min_length=10,
        description="Matter description",
    )
    practice_area: Optional[str] = Field(None, description="Practice area")
    confidential_information_shared: bool = Field(
        False,
        description="Was confidential info shared",
    )
    confidential_details: Optional[str] = Field(
        None, description="Details of confidential info"
    )


# Security dependency (placeholder - would integrate with actual auth system)
def get_current_attorney() -> str:
    """Get current attorney ID from authentication context."""
    # This would integrate with your actual authentication system
    return "current_attorney_id"


def verify_attorney_permissions(
    attorney_id: str = Depends(get_current_attorney),
) -> str:
    """Verify attorney has permissions for conflict management operations."""
    # Add permission verification logic here
    return attorney_id


@router.post("/check", response_model=ConflictCheckResponse)
async def check_conflicts(
    request: ConflictCheckRequest,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Perform comprehensive conflict check for new representation.

    This endpoint performs a complete conflict analysis including:
    - Direct adverse conflicts (Rule 1.7)
    - Former client conflicts (Rule 1.9)
    - Imputed conflicts (Rule 1.10)
    - Prospective client conflicts (Rule 1.18)

    Returns detailed conflict analysis with recommendations.
    """
    try:
        # Initialize conflict checker
        checker = ConflictChecker(db)

        # Perform conflict check
        result = checker.check_conflicts(
            prospective_client_id=request.prospective_client_id,
            matter_description=request.matter_description,
            opposing_parties=request.opposing_parties,
            related_parties=request.related_parties,
            practice_area=request.practice_area,
        )

        # Create conflict check record in database
        check_record = ConflictCheck(
            id=f"cc_{datetime.now().isoformat()}_{request.prospective_client_id}",
            prospective_client_id=request.prospective_client_id,
            matter_description=request.matter_description,
            opposing_parties=request.opposing_parties or [],
            related_parties=request.related_parties or [],
            practice_area=request.practice_area,
            conflict_result="conflict" if result.has_conflict else "no_conflict",
            severity=result.severity,
            conflict_type=result.conflict_type,
            ethical_rules=[rule.value for rule in result.ethical_rules],
            conflicted_parties=result.conflicted_parties,
            affected_matters=result.affected_matters,
            can_waive=result.can_waive,
            waiver_requirements=result.waiver_requirements,
            recommended_action=result.recommended_action,
            details=result.details,
            privilege_barriers=result.privilege_barriers,
            created_by=attorney_id,
            performed_by=attorney_id,
        )

        db.add(check_record)
        db.commit()
        db.refresh(check_record)

        return ConflictCheckResponse(
            check_id=check_record.id,
            has_conflict=result.has_conflict,
            severity=result.severity.value,
            conflict_type=result.conflict_type.value,
            ethical_rules=[rule.value for rule in result.ethical_rules],
            conflicted_parties=result.conflicted_parties,
            affected_matters=result.affected_matters,
            can_waive=result.can_waive,
            waiver_requirements=result.waiver_requirements,
            recommended_action=result.recommended_action,
            details=result.details,
            privilege_barriers=result.privilege_barriers,
            created_date=check_record.created_date,
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Conflict check failed: {e!s}",
        )


@router.get("/checks/{check_id}")
async def get_conflict_check(
    check_id: str,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Retrieve a specific conflict check by ID."""
    check = db.query(ConflictCheck).filter(ConflictCheck.id == check_id).first()

    if not check:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conflict check not found",
        )

    return check


@router.post("/information-barriers")
async def create_information_barrier(
    request: InformationBarrierRequest,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Create an information barrier (ethical wall) between conflicted matters.

    Information barriers prevent information sharing between conflicted matters
    while allowing the firm to represent both clients under certain circumstances.
    """
    try:
        # Initialize conflict checker for barrier creation
        checker = ConflictChecker(db)

        # Create information barrier
        success = checker.create_information_barrier(
            matter_id=request.matter_id,
            conflicted_matter_id=request.conflicted_matter_id,
            barrier_type=request.barrier_type,
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create information barrier",
            )

        # Get the created barrier
        barrier = (
            db.query(InformationBarrier)
            .filter(
                InformationBarrier.matter_id == request.matter_id,
                InformationBarrier.conflicted_matter_id == request.conflicted_matter_id,
            )
            .first()
        )

        return {
            "barrier_id": barrier.id,
            "status": "created",
            "message": "Information barrier successfully established",
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create information barrier: {e!s}",
        )


@router.post("/check-privilege-access")
async def check_privilege_access(
    request: PrivilegeAccessRequest,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Check if user has access to privileged information.

    This endpoint verifies:
    - User's privilege clearance level
    - Information barrier restrictions
    - Attorney-client privilege protections
    - Document-level access controls
    """
    try:
        checker = ConflictChecker(db)

        # Check privilege access
        has_access = checker.check_privilege_access(
            user_id=request.user_id,
            matter_id=request.matter_id,
            document_id=request.document_id,
        )

        # Log access attempt for audit trail
        access_log = PrivilegeAccess(
            id=f"pa_{datetime.now().isoformat()}_{request.user_id}",
            user_id=request.user_id,
            client_id="",  # Would get from matter lookup
            matter_id=request.matter_id,
            document_id=request.document_id,
            access_type=request.access_type,
            access_granted=has_access,
            user_clearance_level=PrivilegeLevel.ATTORNEY_CLIENT,  # Would get from user
            required_clearance=PrivilegeLevel.CONFIDENTIAL,  # Would get from document
        )

        db.add(access_log)
        db.commit()

        return {
            "access_granted": has_access,
            "user_id": request.user_id,
            "matter_id": request.matter_id,
            "document_id": request.document_id,
            "access_type": request.access_type,
            "timestamp": datetime.now(),
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Privilege access check failed: {e!s}",
        )


@router.post("/reports/conflicts")
async def generate_conflict_report(
    request: ConflictReportRequest,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Generate comprehensive conflict analysis report.

    Provides detailed analytics on conflict checks performed,
    including trends, severity analysis, and compliance metrics.
    """
    try:
        checker = ConflictChecker(db)

        # Set date range if not provided
        date_range = None
        if request.start_date and request.end_date:
            date_range = (request.start_date, request.end_date)

        # Generate report
        report = checker.generate_conflict_report(
            date_range=date_range,
            include_resolved=request.include_resolved,
        )

        # Apply additional filters if requested
        if request.practice_area or request.severity_filter:
            filtered_results = []
            for result in report.get("detailed_results", []):
                if (
                    request.practice_area
                    and result.get("practice_area") != request.practice_area
                ):
                    continue
                if (
                    request.severity_filter
                    and result.get("severity") != request.severity_filter
                ):
                    continue
                filtered_results.append(result)

            report["detailed_results"] = filtered_results
            report["summary"]["filtered_count"] = len(filtered_results)

        return report

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Report generation failed: {e!s}",
        )


@router.post("/prospective-clients")
async def create_prospective_client(
    request: ProspectiveClientRequest,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Create a prospective client record for Rule 1.18 compliance.

    Tracks prospective clients who share confidential information
    during consultations to prevent future conflicts of interest.
    """
    try:
        prospective_client = ProspectiveClient(
            id=f"pc_{datetime.now().isoformat()}_{request.name.replace(' ', '_')}",
            name=request.name,
            email=request.email,
            phone=request.phone,
            company=request.company,
            consultation_date=datetime.now(),
            matter_description=request.matter_description,
            practice_area=request.practice_area,
            confidential_information_shared=request.confidential_information_shared,
            confidential_details=request.confidential_details,
            created_by=attorney_id,
            consulted_with=attorney_id,
        )

        db.add(prospective_client)
        db.commit()
        db.refresh(prospective_client)

        return {
            "prospective_client_id": prospective_client.id,
            "status": "created",
            "consultation_date": prospective_client.consultation_date,
            "message": "Prospective client record created for Rule 1.18 compliance",
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create prospective client record: {e!s}",
        )


@router.get("/prospective-clients/{client_id}")
async def get_prospective_client(
    client_id: str,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Retrieve prospective client information."""
    prospective_client = (
        db.query(ProspectiveClient).filter(ProspectiveClient.id == client_id).first()
    )

    if not prospective_client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prospective client not found",
        )

    return prospective_client


@router.get("/information-barriers")
async def list_information_barriers(
    matter_id: str | None = Query(None, description="Filter by matter ID"),
    status_filter: str = Query("active", description="Filter by status"),
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """List information barriers with optional filtering."""
    query = db.query(InformationBarrier).filter(
        InformationBarrier.status == status_filter,
    )

    if matter_id:
        query = query.filter(
            or_(
                InformationBarrier.matter_id == matter_id,
                InformationBarrier.conflicted_matter_id == matter_id,
            ),
        )

    barriers = query.all()

    return {
        "barriers": barriers,
        "count": len(barriers),
        "status_filter": status_filter,
    }


@router.post("/privilege/document-classification")
async def classify_document_privilege(
    document_content: str,
    context: dict[str, Any],
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Classify document privilege level using content analysis.

    Automatically determines the appropriate privilege level for documents
    based on content analysis and context information.
    """
    try:
        protector = PrivilegeProtector(db)

        privilege_level = protector.classify_document_privilege(
            document_content=document_content,
            context=context,
        )

        return {
            "privilege_level": privilege_level.value,
            "classification_date": datetime.now(),
            "classified_by": attorney_id,
            "recommendations": [
                "Review classification accuracy",
                "Apply appropriate access controls",
                "Monitor for privilege waiver risks",
            ],
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document privilege classification failed: {e!s}",
        )


@router.post("/privilege/waiver-risk")
async def detect_privilege_waiver_risk(
    action: str,
    document_id: str,
    recipients: list[str],
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Detect risk of inadvertent privilege waiver.

    Analyzes document sharing actions to prevent accidental
    waiver of attorney-client privilege.
    """
    try:
        protector = PrivilegeProtector(db)

        waiver_analysis = protector.detect_privilege_waiver_risk(
            action=action,
            document_id=document_id,
            recipients=recipients,
        )

        return {
            "analysis": waiver_analysis,
            "analyzed_by": attorney_id,
            "analysis_date": datetime.now(),
            "document_id": document_id,
            "recipients": recipients,
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Privilege waiver risk analysis failed: {e!s}",
        )


@router.get("/compliance/ethics")
async def get_ethics_compliance_status(
    matter_id: str | None = Query(None, description="Filter by matter ID"),
    rule_filter: Optional[str] = Query(None, description="Filter by ethical rule"),
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Get ethics compliance status and monitoring results."""
    query = db.query(EthicsCompliance)

    if matter_id:
        query = query.filter(EthicsCompliance.matter_id == matter_id)

    if rule_filter:
        query = query.filter(EthicsCompliance.ethical_rule == rule_filter)

    compliance_records = query.order_by(EthicsCompliance.assessment_date.desc()).all()

    # Summary statistics
    total_records = len(compliance_records)
    compliant_count = len(
        [r for r in compliance_records if r.compliance_status == "compliant"],
    )
    violations = len([r for r in compliance_records if r.violation_detected])

    return {
        "compliance_records": compliance_records,
        "summary": {
            "total_assessments": total_records,
            "compliant_percentage": (compliant_count / total_records * 100)
            if total_records > 0
            else 0,
            "violations_detected": violations,
            "compliance_rate": f"{compliant_count}/{total_records}",
        },
        "filters_applied": {
            "matter_id": matter_id,
            "rule_filter": rule_filter,
        },
    }


@router.post("/validate-representation")
async def validate_new_representation(
    client_id: str,
    matter_description: str,
    opposing_parties: list[str] | None = None,
    practice_area: Optional[str] = None,
    db: Session = Depends(get_db),
    attorney_id: str = Depends(verify_attorney_permissions),
):
    """Comprehensive validation for new client representation.

    Performs complete conflict checking and compliance validation
    before accepting new representation.
    """
    try:
        # Perform conflict check
        conflict_request = ConflictCheckRequest(
            prospective_client_id=client_id,
            matter_description=matter_description,
            opposing_parties=opposing_parties,
            practice_area=practice_area,
        )

        conflict_result = await check_conflicts(
            request=conflict_request,
            db=db,
            attorney_id=attorney_id,
        )

        # Additional validation steps
        validation_results = {
            "conflict_check": conflict_result,
            "can_proceed": True,
            "warnings": [],
            "requirements": [],
            "next_steps": [],
        }

        # Analyze results and provide guidance
        if conflict_result.has_conflict:
            validation_results["can_proceed"] = conflict_result.can_waive

            if conflict_result.severity in ["high", "absolute"]:
                validation_results["warnings"].append("High-severity conflict detected")

            if not conflict_result.can_waive:
                validation_results["can_proceed"] = False
                validation_results["warnings"].append(
                    "Non-waivable conflict - cannot proceed",
                )
            else:
                validation_results["requirements"].extend(
                    conflict_result.waiver_requirements,
                )
                validation_results["next_steps"].append("Obtain written client consent")

        # Information barrier recommendations
        if conflict_result.privilege_barriers:
            validation_results["next_steps"].append("Implement information barriers")
            validation_results["requirements"].extend(
                conflict_result.privilege_barriers,
            )

        return validation_results

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Representation validation failed: {e!s}",
        )
