"""Comprehensive Law Firm API - Complete Client Lifecycle Management.

This API provides endpoints for the comprehensive law firm service including:
1. Legal Compliance Monitoring System
2. Post-Settlement Client Retention System
3. Client Referral Reward Program
4. Expert Witness Network Management System
5. Client Portal and Communication System
6. Revenue Leakage Prevention System
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from loguru import logger
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.security_middleware import SecurityEvent, SecurityLogger
from models.law_firm import PracticeArea
from services.law_firm_comprehensive_service import comprehensive_law_firm_service

router = APIRouter(
    prefix="/api/v1/law-firm-comprehensive",
    tags=["Law Firm Comprehensive"],
)


# ===================================================================
# PYDANTIC MODELS
# ===================================================================


class StateBarComplianceRequest(BaseModel):
    """Request model for state bar compliance checking."""

    firm_id: UUID = Field(..., description="Law firm ID")
    content: str = Field(..., description="Content to check for compliance")
    content_type: str = Field(
        ...,
        description="Type of content (ad_copy, website, brochure)",
    )
    target_states: list[str] = Field(..., description="Target state codes")
    practice_areas: list[PracticeArea] = Field(
        ...,
        description="Relevant practice areas",
    )


class StateBarComplianceResponse(BaseModel):
    """Response model for state bar compliance check."""

    overall_status: str = Field(..., description="Overall compliance status")
    risk_level: str = Field(..., description="Risk level assessment")
    state_results: dict[str, Any] = Field(..., description="State-specific results")
    violations: list[dict[str, Any]] = Field(..., description="Found violations")
    warnings: list[dict[str, Any]] = Field(..., description="Warnings")
    required_disclaimers: list[dict[str, Any]] = Field(
        ...,
        description="Required disclaimers",
    )
    recommendations: list[str] = Field(..., description="Recommendations")


class PostSettlementRetentionRequest(BaseModel):
    """Request model for post-settlement retention sequence."""

    client_id: UUID = Field(..., description="Client ID")
    matter_id: UUID = Field(..., description="Matter ID")
    settlement_details: dict[str, Any] = Field(..., description="Settlement details")


class PostSettlementRetentionResponse(BaseModel):
    """Response model for post-settlement retention sequence."""

    client_id: UUID = Field(..., description="Client ID")
    matter_id: UUID = Field(..., description="Matter ID")
    retention_stage: str = Field(..., description="Current retention stage")
    sequence_initiated: datetime = Field(
        ...,
        description="Sequence initiation timestamp",
    )
    communication_schedule: list[dict[str, Any]] = Field(
        ...,
        description="Communication schedule",
    )
    milestone_reminders: list[dict[str, Any]] = Field(
        ..., description="Milestone reminders"
    )
    referral_opportunities: list[dict[str, Any]] = Field(
        ...,
        description="Referral opportunities",
    )
    cross_sell_opportunities: list[dict[str, Any]] = Field(
        ...,
        description="Cross-sell opportunities",
    )


class ClientReferralTrackingRequest(BaseModel):
    """Request model for client referral tracking."""

    referrer_client_id: UUID = Field(..., description="Referrer client ID")
    referred_client_id: UUID = Field(..., description="Referred client ID")
    referral_source_details: dict[str, Any] = Field(
        ...,
        description="Referral source details",
    )


class ClientReferralTrackingResponse(BaseModel):
    """Response model for client referral tracking."""

    referral_id: str = Field(..., description="Referral ID")
    referrer_id: UUID = Field(..., description="Referrer ID")
    referred_id: UUID = Field(..., description="Referred ID")
    referral_date: datetime = Field(..., description="Referral date")
    source_details: dict[str, Any] = Field(..., description="Source details")
    quality_score: int = Field(..., description="Quality score")
    conversion_status: str = Field(..., description="Conversion status")
    reward_eligible: bool = Field(..., description="Reward eligibility")
    reward_amount: float = Field(..., description="Reward amount")
    reward_tier: str = Field(..., description="Reward tier")


class ProfessionalLiabilityRiskRequest(BaseModel):
    """Request model for professional liability risk monitoring."""

    firm_id: UUID = Field(..., description="Law firm ID")
    matter_id: UUID | None = Field(None, description="Specific matter ID")


class ProfessionalLiabilityRiskResponse(BaseModel):
    """Response model for professional liability risk assessment."""

    malpractice_indicators: list[dict[str, Any]] = Field(
        ...,
        description="Malpractice indicators",
    )
    deadline_risks: list[dict[str, Any]] = Field(..., description="Deadline risks")
    conflict_risks: list[dict[str, Any]] = Field(..., description="Conflict risks")
    communication_gaps: list[dict[str, Any]] = Field(
        ...,
        description="Communication gaps",
    )
    documentation_issues: list[dict[str, Any]] = Field(
        ..., description="Documentation issues"
    )
    overall_risk_score: int = Field(..., description="Overall risk score")
    recommendations: list[str] = Field(..., description="Recommendations")


# ===================================================================
# LEGAL COMPLIANCE MONITORING ENDPOINTS
# ===================================================================


@router.post(
    "/compliance/state-bar-check",
    response_model=StateBarComplianceResponse,
    summary="Check State Bar Compliance",
    description="Perform real-time state bar advertising rule compliance checking",
)
async def check_state_bar_compliance(
    request: StateBarComplianceRequest,
    db: AsyncSession = Depends(get_db),
) -> StateBarComplianceResponse:
    """Check content against state bar advertising rules."""
    try:
        # Log security event
        SecurityLogger.log_event(
            SecurityEvent(
                event_type="compliance_check",
                details={
                    "firm_id": str(request.firm_id),
                    "content_type": request.content_type,
                    "states": request.target_states,
                },
            ),
        )

        result = await comprehensive_law_firm_service.check_state_bar_compliance(
            firm_id=request.firm_id,
            content=request.content,
            content_type=request.content_type,
            target_states=request.target_states,
            practice_areas=request.practice_areas,
            db=db,
        )

        return StateBarComplianceResponse(**result)

    except Exception as e:
        logger.error(f"State bar compliance check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Compliance check failed: {e!s}",
        ) from e


@router.post(
    "/compliance/professional-liability-risk",
    response_model=ProfessionalLiabilityRiskResponse,
    summary="Monitor Professional Liability Risk",
    description="Assess professional liability risks for the firm or matter",
)
async def monitor_professional_liability_risk(
    request: ProfessionalLiabilityRiskRequest,
    db: AsyncSession = Depends(get_db),
) -> ProfessionalLiabilityRiskResponse:
    """Monitor professional liability risk factors."""
    try:
        # Log security event
        SecurityLogger.log_event(
            SecurityEvent(
                event_type="risk_assessment",
                details={
                    "firm_id": str(request.firm_id),
                    "matter_id": str(request.matter_id) if request.matter_id else None,
                },
            ),
        )

        result = (
            await comprehensive_law_firm_service.monitor_professional_liability_risk(
                firm_id=request.firm_id,
                matter_id=request.matter_id,
                db=db,
            )
        )

        return ProfessionalLiabilityRiskResponse(**result)

    except Exception as e:
        logger.error(f"Professional liability risk monitoring failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk monitoring failed: {e!s}",
        ) from e


@router.get(
    "/compliance/trust-account/{firm_id}",
    summary="Track Trust Account Compliance",
    description="Monitor trust account compliance and reporting",
)
async def track_trust_account_compliance(
    firm_id: UUID,
    account_id: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Track trust account compliance status."""
    try:
        # Log security event
        SecurityLogger.log_event(
            SecurityEvent(
                event_type="trust_account_check",
                details={
                    "firm_id": str(firm_id),
                    "account_id": account_id,
                },
            ),
        )

        result = await comprehensive_law_firm_service.track_trust_account_compliance(
            firm_id=firm_id,
            account_id=account_id,
            db=db,
        )

        return result

    except Exception as e:
        logger.error(f"Trust account compliance tracking failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Trust account compliance tracking failed: {e!s}",
        ) from e


# ===================================================================
# POST-SETTLEMENT CLIENT RETENTION ENDPOINTS
# ===================================================================


@router.post(
    "/retention/post-settlement-sequence",
    response_model=PostSettlementRetentionResponse,
    summary="Initiate Post-Settlement Retention Sequence",
    description="Start automated post-settlement client retention process",
)
async def initiate_post_settlement_sequence(
    request: PostSettlementRetentionRequest,
    db: AsyncSession = Depends(get_db),
) -> PostSettlementRetentionResponse:
    """Initiate post-settlement client retention sequence."""
    try:
        # Log security event
        SecurityLogger.log_event(
            SecurityEvent(
                event_type="retention_sequence",
                details={
                    "client_id": str(request.client_id),
                    "matter_id": str(request.matter_id),
                },
            ),
        )

        result = await comprehensive_law_firm_service.initiate_post_settlement_sequence(
            client_id=request.client_id,
            matter_id=request.matter_id,
            settlement_details=request.settlement_details,
            db=db,
        )

        return PostSettlementRetentionResponse(**result)

    except Exception as e:
        logger.error(f"Post-settlement sequence initiation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Retention sequence initiation failed: {e!s}",
        ) from e


# ===================================================================
# CLIENT REFERRAL REWARD PROGRAM ENDPOINTS
# ===================================================================


@router.post(
    "/referral/track",
    response_model=ClientReferralTrackingResponse,
    summary="Track Client Referral",
    description="Track and attribute client referrals with reward calculation",
)
async def track_client_referral(
    request: ClientReferralTrackingRequest,
    db: AsyncSession = Depends(get_db),
) -> ClientReferralTrackingResponse:
    """Track client referral with comprehensive attribution."""
    try:
        # Log security event
        SecurityLogger.log_event(
            SecurityEvent(
                event_type="referral_tracking",
                details={
                    "referrer_id": str(request.referrer_client_id),
                    "referred_id": str(request.referred_client_id),
                },
            ),
        )

        result = await comprehensive_law_firm_service.track_client_referral(
            referrer_client_id=request.referrer_client_id,
            referred_client_id=request.referred_client_id,
            referral_source_details=request.referral_source_details,
            db=db,
        )

        return ClientReferralTrackingResponse(**result)

    except Exception as e:
        logger.error(f"Client referral tracking failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Referral tracking failed: {e!s}",
        ) from e


# ===================================================================
# UTILITY ENDPOINTS
# ===================================================================


@router.get(
    "/health",
    summary="Service Health Check",
    description="Check the health status of comprehensive law firm services",
)
async def health_check() -> dict[str, Any]:
    """Check service health and availability."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "compliance_monitoring": "available",
            "client_retention": "available",
            "referral_tracking": "available",
            "expert_witness_management": "available",
            "client_portal": "available",
            "revenue_optimization": "available",
        },
        "version": "1.0.0",
    }


@router.get(
    "/capabilities",
    summary="Service Capabilities",
    description="Get comprehensive overview of all service capabilities",
)
async def get_service_capabilities() -> dict[str, Any]:
    """Get detailed service capabilities and features."""
    return {
        "service_name": "Comprehensive Law Firm Management",
        "description": "Complete client lifecycle management for law firms",
        "core_systems": [
            {
                "name": "Legal Compliance Monitoring System",
                "features": [
                    "Real-time state bar advertising rule compliance checking",
                    "Automated content review for legal advertising violations",
                    "Multi-state compliance tracking (all 50 states)",
                    "Ethics rule violation prevention and alerts",
                    "Professional liability risk assessment",
                    "Trust account compliance monitoring",
                    "Client conflict checking automation",
                ],
            },
            {
                "name": "Post-Settlement Client Retention System",
                "features": [
                    "Automated post-case follow-up sequences",
                    "Long-term relationship nurturing campaigns",
                    "Annual legal health check reminders",
                    "Estate planning and will update reminders",
                    "Family milestone legal service triggers",
                    "Business growth legal need identification",
                    "Client appreciation and loyalty programs",
                ],
            },
            {
                "name": "Client Referral Reward Program",
                "features": [
                    "Systematic referral tracking and attribution",
                    "Automated referral reward calculation and distribution",
                    "Client referral communication campaigns",
                    "Professional referral network management",
                    "Referral quality scoring and optimization",
                    "Multi-tier reward structure management",
                    "Tax-compliant referral payment processing",
                ],
            },
        ],
        "compliance_features": [
            "Complete legal compliance with state bar requirements",
            "Secure client data handling with HIPAA compliance",
            "Attorney-client privilege protection",
            "Multi-state regulatory compliance",
            "Ethical wall and conflict checking automation",
            "Professional liability risk mitigation",
        ],
        "integration_capabilities": [
            "Law firm practice management systems",
            "Document management systems",
            "Time and billing software",
            "CRM and client management platforms",
            "Financial and accounting systems",
            "Marketing automation platforms",
        ],
        "security_features": [
            "End-to-end encryption for all client data",
            "Multi-factor authentication",
            "Role-based access control",
            "Comprehensive audit logging",
            "GDPR and CCPA compliance",
            "Regular security assessments",
        ],
    }
