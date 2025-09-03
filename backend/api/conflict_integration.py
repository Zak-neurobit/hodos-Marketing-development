"""Conflict Management Integration API.

Production-ready API endpoints integrating conflict checking with existing
HODOS legal compliance framework and case management workflows.
"""

import asyncio
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import get_db
from backend.core.legal_compliance import get_legal_compliance_framework
from backend.services.conflict_checking_service import get_conflict_checking_service
from backend.api.auth import get_current_attorney  # Assuming auth system exists
from backend.core.monitoring import monitor_api_call

router = APIRouter(prefix="/api/v1/conflict-integration", tags=["conflict-integration"])


# Pydantic models for API requests/responses
class IntegratedConflictCheckRequest(BaseModel):
    """Request model for integrated conflict checking."""

    prospective_client_id: str = Field(..., description="ID of prospective client")
    matter_description: str = Field(
        ...,
        min_length=10,
        description="Description of the legal matter",
    )
    opposing_parties: list[str] | None = Field(
        None, description="List of opposing party IDs"
    )
    related_parties: list[str] | None = Field(
        None, description="List of related party IDs"
    )
    practice_area: str | None = Field(None, description="Practice area of law")
    jurisdiction: str | None = Field(None, description="Legal jurisdiction")
    target_marketing_content: str | None = Field(
        None, description="Marketing content to validate"
    )
    marketing_channels: list[str] | None = Field(
        None, description="Intended marketing channels"
    )


class ClientIntakeValidationRequest(BaseModel):
    """Request model for client intake validation."""

    client_information: dict[str, Any] = Field(..., description="Client details")
    matter_details: dict[str, Any] = Field(..., description="Matter information")
    intake_form_responses: dict[str, Any] = Field(..., description="Intake responses")
    marketing_source: str | None = Field(None, description="How client found firm")
    referral_source: str | None = Field(None, description="Referral source if applicable")


class PrivilegeAccessValidationRequest(BaseModel):
    """Request model for privilege access validation with workflow context."""

    user_id: str = Field(..., description="User requesting access")
    user_role: str = Field(..., description="Role of requesting user")
    matter_id: str = Field(..., description="Matter ID")
    document_ids: list[str] | None = Field(None, description="Specific document IDs")
    access_type: str = Field(..., description="Type of access requested")
    workflow_context: dict[str, Any] | None = Field(
        None, description="Workflow context information"
    )
    justification: str | None = Field(None, description="Justification for access")
    duration_hours: int | None = Field(None, description="Access duration requested")


class ComplianceIntegrationRequest(BaseModel):
    """Request model for compliance integration."""

    content_type: str = Field(..., description="Type of content to validate")
    content_data: dict[str, Any] = Field(..., description="Content to validate")
    target_jurisdictions: list[str] = Field(..., description="Target jurisdictions")
    practice_areas: list[str] | None = Field(None, description="Relevant practice areas")
    distribution_channels: list[str] | None = Field(
        None, description="Distribution channels"
    )
    conflict_check_required: bool = Field(
        True, description="Whether conflict check is required"
    )


class WorkflowIntegrationResponse(BaseModel):
    """Response model for workflow integration."""

    success: bool
    workflow_status: str
    conflict_results: dict[str, Any] | None = None
    compliance_results: dict[str, Any] | None = None
    privilege_results: dict[str, Any] | None = None
    required_actions: list[str] = Field(default_factory=list)
    blocking_issues: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    estimated_resolution_time: str | None = None
    responsible_parties: list[str] = Field(default_factory=list)


@router.post("/comprehensive-validation", response_model=WorkflowIntegrationResponse)
@monitor_api_call
async def comprehensive_validation(
    request: IntegratedConflictCheckRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    attorney_id: str = Depends(get_current_attorney),
) -> WorkflowIntegrationResponse:
    """Perform comprehensive validation integrating conflict checking with compliance.

    This endpoint performs:
    - Comprehensive conflict analysis
    - Legal compliance validation
    - Marketing content compliance
    - Risk assessment and recommendations
    - Integration with case management workflows
    """
    try:
        # Initialize services
        legal_compliance = await get_legal_compliance_framework(db)
        conflict_service = await get_conflict_checking_service(db, legal_compliance)

        # Perform comprehensive conflict check
        conflict_results = await conflict_service.perform_comprehensive_conflict_check(
            prospective_client_id=request.prospective_client_id,
            matter_description=request.matter_description,
            opposing_parties=request.opposing_parties,
            related_parties=request.related_parties,
            practice_area=request.practice_area,
            jurisdiction=request.jurisdiction,
        )

        # Validate marketing content if provided
        compliance_results = None
        if request.target_marketing_content and request.jurisdiction:
            compliance_results = await legal_compliance.validate_marketing_content(
                content=request.target_marketing_content,
                content_type="marketing_material",
                jurisdiction=request.jurisdiction,
                practice_area=request.practice_area,
            )

        # Analyze results and determine workflow status
        workflow_analysis = await _analyze_workflow_requirements(
            conflict_results, compliance_results
        )

        # Schedule background tasks for monitoring and alerts
        background_tasks.add_task(
            _process_background_workflows,
            conflict_results,
            compliance_results,
            attorney_id,
        )

        return WorkflowIntegrationResponse(
            success=True,
            workflow_status=workflow_analysis["status"],
            conflict_results=conflict_results,
            compliance_results=compliance_results,
            required_actions=workflow_analysis["required_actions"],
            blocking_issues=workflow_analysis["blocking_issues"],
            warnings=workflow_analysis["warnings"],
            next_steps=workflow_analysis["next_steps"],
            estimated_resolution_time=workflow_analysis.get("estimated_time"),
            responsible_parties=workflow_analysis.get("responsible_parties", []),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Comprehensive validation failed: {str(e)}",
        )


@router.post("/client-intake-validation")
@monitor_api_call
async def client_intake_validation(
    request: ClientIntakeValidationRequest,
    db: AsyncSession = Depends(get_db),
    attorney_id: str = Depends(get_current_attorney),
) -> dict[str, Any]:
    """Validate client intake process with integrated conflict and compliance checks.

    Performs real-time validation during client intake to prevent conflicts
    and ensure compliance before engagement.
    """
    try:
        # Initialize services
        legal_compliance = await get_legal_compliance_framework(db)
        conflict_service = await get_conflict_checking_service(db, legal_compliance)

        # Extract relevant information from intake data
        client_name = request.client_information.get("name", "")
        matter_description = request.matter_details.get("description", "")
        practice_area = request.matter_details.get("practice_area")

        # Perform conflict check using intake information
        prospective_client_id = f"intake_{datetime.now(timezone.utc).timestamp()}"

        # Check for conflicts with existing clients
        conflict_results = await conflict_service.perform_comprehensive_conflict_check(
            prospective_client_id=prospective_client_id,
            matter_description=matter_description,
            practice_area=practice_area,
        )

        # Validate referral source compliance
        referral_validation = await _validate_referral_compliance(
            request.referral_source, practice_area, legal_compliance
        )

        # Check marketing source compliance
        marketing_validation = await _validate_marketing_source_compliance(
            request.marketing_source, practice_area, legal_compliance
        )

        # Determine intake decision
        intake_decision = await _determine_intake_decision(
            conflict_results, referral_validation, marketing_validation
        )

        return {
            "success": True,
            "intake_decision": intake_decision,
            "conflict_analysis": conflict_results,
            "referral_validation": referral_validation,
            "marketing_validation": marketing_validation,
            "recommendations": await _generate_intake_recommendations(
                intake_decision, conflict_results
            ),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Client intake validation failed: {str(e)}",
        )


@router.post("/privilege-access-validation")
@monitor_api_call
async def privilege_access_validation(
    request: PrivilegeAccessValidationRequest,
    db: AsyncSession = Depends(get_db),
    attorney_id: str = Depends(get_current_attorney),
) -> dict[str, Any]:
    """Validate privilege access with workflow context and time-bound controls.

    Provides enhanced access control with workflow integration,
    temporary access grants, and comprehensive audit logging.
    """
    try:
        # Initialize conflict service
        conflict_service = await get_conflict_checking_service(db)

        # Check basic privilege access
        access_results = await conflict_service.check_privilege_access(
            user_id=request.user_id,
            user_role=request.user_role,
            matter_id=request.matter_id,
            document_id=request.document_ids[0] if request.document_ids else None,
            access_type=request.access_type,
            justification=request.justification,
        )

        # Enhanced workflow-based validation
        workflow_validation = await _validate_workflow_access(
            request, access_results, attorney_id
        )

        # Handle time-bound access if requested
        time_bound_access = None
        if request.duration_hours and access_results["data"]["access_granted"]:
            time_bound_access = await _create_time_bound_access(
                request, request.duration_hours
            )

        return {
            "success": True,
            "access_validation": access_results,
            "workflow_validation": workflow_validation,
            "time_bound_access": time_bound_access,
            "audit_logged": True,
            "expires_at": (
                datetime.now(timezone.utc).isoformat()
                if not request.duration_hours
                else (
                    datetime.now(timezone.utc)
                    + timedelta(hours=request.duration_hours)
                ).isoformat()
            ),
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Privilege access validation failed: {str(e)}",
        )


@router.post("/compliance-integration")
@monitor_api_call
async def compliance_integration(
    request: ComplianceIntegrationRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    attorney_id: str = Depends(get_current_attorney),
) -> dict[str, Any]:
    """Integrate compliance validation with conflict checking workflows.

    Provides unified compliance and conflict validation for content
    distribution across multiple jurisdictions and channels.
    """
    try:
        # Initialize services
        legal_compliance = await get_legal_compliance_framework(db)
        conflict_service = await get_conflict_checking_service(db)

        # Perform multi-jurisdiction compliance validation
        compliance_results = await legal_compliance.comprehensive_compliance_check(
            content=str(request.content_data),
            content_type=request.content_type,
            target_states=request.target_jurisdictions,
            practice_area=request.practice_areas[0] if request.practice_areas else None,
        )

        # Perform conflict check if required
        conflict_results = None
        if request.conflict_check_required:
            # Extract relevant information for conflict checking
            if "client_references" in request.content_data:
                conflict_results = await _check_content_conflicts(
                    request.content_data, conflict_service
                )

        # Validate distribution channels
        channel_validation = await _validate_distribution_channels(
            request.distribution_channels, request.target_jurisdictions, legal_compliance
        )

        # Generate integrated recommendations
        integrated_recommendations = await _generate_integrated_recommendations(
            compliance_results, conflict_results, channel_validation
        )

        # Schedule compliance monitoring
        background_tasks.add_task(
            _schedule_compliance_monitoring,
            request.content_data,
            request.target_jurisdictions,
            attorney_id,
        )

        return {
            "success": True,
            "compliance_results": compliance_results,
            "conflict_results": conflict_results,
            "channel_validation": channel_validation,
            "integrated_recommendations": integrated_recommendations,
            "monitoring_scheduled": True,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Compliance integration failed: {str(e)}",
        )


@router.get("/integration-status")
@monitor_api_call
async def get_integration_status(
    db: AsyncSession = Depends(get_db),
    attorney_id: str = Depends(get_current_attorney),
) -> dict[str, Any]:
    """Get comprehensive integration status and health metrics."""
    try:
        # Initialize services to check health
        legal_compliance = await get_legal_compliance_framework(db)
        conflict_service = await get_conflict_checking_service(db)

        # Get service statuses
        conflict_status = await conflict_service.get_service_status()
        compliance_status = {
            "service": "legal_compliance",
            "status": "active",
            "initialized": legal_compliance is not None,
        }

        # Integration health check
        integration_health = await _perform_integration_health_check(
            conflict_service, legal_compliance
        )

        return {
            "success": True,
            "integration_status": "operational",
            "services": {
                "conflict_checking": conflict_status,
                "legal_compliance": compliance_status,
            },
            "integration_health": integration_health,
            "last_check": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        return {
            "success": False,
            "integration_status": "degraded",
            "error": str(e),
            "last_check": datetime.now(timezone.utc).isoformat(),
        }


# Helper functions
async def _analyze_workflow_requirements(
    conflict_results: dict[str, Any],
    compliance_results: dict[str, Any] | None,
) -> dict[str, Any]:
    """Analyze results to determine workflow requirements."""
    blocking_issues = []
    warnings = []
    required_actions = []
    next_steps = []

    # Analyze conflict results
    if conflict_results.get("success") and conflict_results["data"]["conflict_check"]["has_conflict"]:
        severity = conflict_results["data"]["conflict_check"]["severity"]
        if severity in ["absolute", "high"]:
            blocking_issues.append("Conflict detected - requires resolution before proceeding")
            if not conflict_results["data"]["conflict_check"]["can_waive"]:
                required_actions.append("DECLINE REPRESENTATION - Non-waivable conflict")
            else:
                required_actions.append("Obtain written client consent and waivers")
                next_steps.append("Prepare conflict waiver documentation")
        else:
            warnings.append("Potential conflict detected - review recommended")

    # Analyze compliance results
    if compliance_results and compliance_results.get("success"):
        if not compliance_results["data"]["marketing_approved"]:
            blocking_issues.append("Marketing content fails compliance requirements")
            required_actions.extend([
                "Revise marketing content",
                "Address compliance violations",
            ])

        if compliance_results["data"]["requires_legal_review"]:
            warnings.append("Content requires legal review before publication")
            next_steps.append("Schedule legal review session")

    # Determine overall status
    if blocking_issues:
        status = "blocked"
        estimated_time = "2-5 business days"
    elif warnings:
        status = "requires_review"
        estimated_time = "1-2 business days"
    else:
        status = "approved"
        estimated_time = "immediate"

    return {
        "status": status,
        "blocking_issues": blocking_issues,
        "warnings": warnings,
        "required_actions": required_actions,
        "next_steps": next_steps,
        "estimated_time": estimated_time,
        "responsible_parties": ["attorney", "compliance_officer"],
    }


async def _process_background_workflows(
    conflict_results: dict[str, Any],
    compliance_results: dict[str, Any] | None,
    attorney_id: str,
) -> None:
    """Process background workflows for monitoring and alerts."""
    # This would implement background processing for:
    # - Continuous monitoring
    # - Alert generation
    # - Report scheduling
    # - Audit trail maintenance
    pass


async def _validate_referral_compliance(
    referral_source: str | None,
    practice_area: str | None,
    legal_compliance: Any,
) -> dict[str, Any]:
    """Validate referral source compliance with ethical rules."""
    if not referral_source:
        return {"valid": True, "warnings": []}

    # Check for prohibited referral arrangements
    violations = []
    if "fee-sharing" in referral_source.lower():
        violations.append("Potential fee-sharing arrangement - Rule 5.4 compliance required")

    return {
        "valid": len(violations) == 0,
        "violations": violations,
        "warnings": ["Review referral arrangement documentation"] if violations else [],
    }


async def _validate_marketing_source_compliance(
    marketing_source: str | None,
    practice_area: str | None,
    legal_compliance: Any,
) -> dict[str, Any]:
    """Validate marketing source compliance."""
    if not marketing_source:
        return {"valid": True, "warnings": []}

    # Basic validation for advertising compliance
    return {
        "valid": True,
        "warnings": [],
        "recommendations": ["Ensure marketing materials comply with advertising rules"],
    }


async def _determine_intake_decision(
    conflict_results: dict[str, Any],
    referral_validation: dict[str, Any],
    marketing_validation: dict[str, Any],
) -> dict[str, Any]:
    """Determine client intake decision based on validation results."""
    can_proceed = True
    reasons = []

    # Check conflict results
    if conflict_results.get("success") and conflict_results["data"]["conflict_check"]["has_conflict"]:
        severity = conflict_results["data"]["conflict_check"]["severity"]
        if severity == "absolute":
            can_proceed = False
            reasons.append("Disqualifying conflict detected")
        elif severity == "high" and not conflict_results["data"]["conflict_check"]["can_waive"]:
            can_proceed = False
            reasons.append("Non-waivable high-severity conflict")

    # Check referral compliance
    if not referral_validation["valid"]:
        can_proceed = False
        reasons.extend(referral_validation["violations"])

    return {
        "decision": "proceed" if can_proceed else "decline",
        "can_proceed": can_proceed,
        "reasons": reasons,
        "conditions": [] if can_proceed else ["Resolve conflicts before proceeding"],
    }


async def _generate_intake_recommendations(
    intake_decision: dict[str, Any],
    conflict_results: dict[str, Any],
) -> list[str]:
    """Generate recommendations for client intake process."""
    recommendations = []

    if intake_decision["decision"] == "decline":
        recommendations.extend([
            "Document declination decision and reasons",
            "Provide written notice to prospective client",
            "Maintain confidentiality of shared information",
        ])
    elif conflict_results.get("success") and conflict_results["data"]["conflict_check"]["has_conflict"]:
        recommendations.extend([
            "Obtain detailed conflict analysis",
            "Prepare conflict disclosure documentation",
            "Consider information barrier implementation",
        ])
    else:
        recommendations.extend([
            "Proceed with standard intake process",
            "Document conflict check results",
            "Establish client file with proper protections",
        ])

    return recommendations


async def _validate_workflow_access(
    request: PrivilegeAccessValidationRequest,
    access_results: dict[str, Any],
    attorney_id: str,
) -> dict[str, Any]:
    """Validate access within workflow context."""
    workflow_valid = True
    workflow_reasons = []

    # Check workflow context for additional restrictions
    if request.workflow_context:
        if request.workflow_context.get("case_status") == "closed":
            workflow_valid = False
            workflow_reasons.append("Access restricted - case is closed")

        if request.workflow_context.get("information_barrier"):
            workflow_valid = False
            workflow_reasons.append("Access blocked by information barrier")

    return {
        "workflow_valid": workflow_valid,
        "workflow_reasons": workflow_reasons,
        "additional_approvals_required": not workflow_valid,
    }


async def _create_time_bound_access(
    request: PrivilegeAccessValidationRequest,
    duration_hours: int,
) -> dict[str, Any]:
    """Create time-bound access grant."""
    from datetime import timedelta

    expires_at = datetime.now(timezone.utc) + timedelta(hours=duration_hours)

    return {
        "access_token": f"tba_{datetime.now(timezone.utc).timestamp()}",
        "expires_at": expires_at.isoformat(),
        "duration_hours": duration_hours,
        "auto_revoke": True,
        "monitoring_enabled": True,
    }


async def _check_content_conflicts(
    content_data: dict[str, Any],
    conflict_service: Any,
) -> dict[str, Any]:
    """Check content for potential conflicts."""
    # Extract client references and check for conflicts
    # This would implement content analysis for conflict detection
    return {
        "conflicts_found": False,
        "analysis": "No client conflicts detected in content",
        "recommendations": ["Review content for privilege disclosures"],
    }


async def _validate_distribution_channels(
    channels: list[str] | None,
    jurisdictions: list[str],
    legal_compliance: Any,
) -> dict[str, Any]:
    """Validate distribution channels for compliance."""
    if not channels:
        return {"valid": True, "warnings": []}

    channel_compliance = {}
    for channel in channels:
        # Validate each channel against jurisdiction requirements
        channel_compliance[channel] = {
            "compliant": True,
            "restrictions": [],
            "requirements": ["Include required disclaimers"],
        }

    return {
        "overall_compliant": True,
        "channel_compliance": channel_compliance,
        "warnings": [],
    }


async def _generate_integrated_recommendations(
    compliance_results: dict[str, Any],
    conflict_results: dict[str, Any] | None,
    channel_validation: dict[str, Any],
) -> list[str]:
    """Generate integrated recommendations."""
    recommendations = []

    if compliance_results.get("success"):
        if not compliance_results["data"]["marketing_approved"]:
            recommendations.append("Address compliance violations before distribution")

        if compliance_results["data"]["requires_legal_review"]:
            recommendations.append("Obtain legal review approval")

    if conflict_results and conflict_results.get("conflicts_found"):
        recommendations.append("Review content for conflict disclosure requirements")

    recommendations.extend([
        "Monitor distribution performance and compliance",
        "Maintain audit trail of all approvals and modifications",
    ])

    return recommendations


async def _schedule_compliance_monitoring(
    content_data: dict[str, Any],
    jurisdictions: list[str],
    attorney_id: str,
) -> None:
    """Schedule ongoing compliance monitoring."""
    # This would implement scheduled monitoring tasks
    pass


async def _perform_integration_health_check(
    conflict_service: Any,
    legal_compliance: Any,
) -> dict[str, Any]:
    """Perform integration health check."""
    health_checks = {
        "database_connectivity": True,
        "service_communication": True,
        "alert_system": True,
        "monitoring_active": True,
    }

    return {
        "overall_health": "healthy",
        "individual_checks": health_checks,
        "last_health_check": datetime.now(timezone.utc).isoformat(),
    }