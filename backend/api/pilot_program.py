"""Pilot Program API Endpoints for HODOS Law Firm Validation Program.

Comprehensive API endpoints for managing law firm pilot program operations,
including participant management, testing, compliance, and reporting.
"""

from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from core.database import get_db
from models.pilot_program import (
    PilotProgram,
    PilotParticipant, 
    TestPlan,
    TestResult,
    ComplianceValidation,
    RiskAssessment,
    ParticipantStatus,
    TestCategory,
)
from services.pilot_selection_service import LawFirmSelectionFramework
from services.pilot_testing_framework import PilotTestingFramework
from services.pilot_risk_management import PilotRiskManager
from services.pilot_onboarding_service import PilotOnboardingService
from core.legal_compliance_pilot import LegalComplianceValidator


router = APIRouter(prefix="/pilot", tags=["Pilot Program"])


# Pydantic Models
class PilotProgramCreate(BaseModel):
    name: str = Field(..., description="Program name")
    version: str = Field(..., description="Program version")
    description: str = Field(None, description="Program description")
    max_participants: int = Field(5, ge=1, le=20)
    target_practice_areas: List[str] = Field(default_factory=list)
    target_firm_sizes: List[str] = Field(default_factory=list)
    geographic_coverage: List[str] = Field(default_factory=list)
    total_budget: Optional[float] = Field(None, ge=0)


class ParticipantApplicationData(BaseModel):
    monthly_marketing_budget: float = Field(..., ge=0)
    years_in_practice: int = Field(..., ge=0)
    primary_practice_area: str
    primary_state: str
    professional_liability_coverage: float = Field(..., ge=0)
    bar_standing_verified: bool
    technology_readiness_score: int = Field(..., ge=1, le=10)
    realistic_expectations_score: int = Field(7, ge=1, le=10)
    commitment_score: int = Field(8, ge=1, le=10)


class TestExecutionRequest(BaseModel):
    test_plan_id: UUID
    participant_id: UUID
    test_environment: str = "production"
    notes: Optional[str] = None


class ComplianceValidationRequest(BaseModel):
    participant_id: Optional[UUID] = None
    compliance_area: str
    state_jurisdiction: str
    validation_scope: str
    regulations_reviewed: List[str] = Field(default_factory=list)


# Program Management Endpoints
@router.post("/programs", response_model=Dict)
async def create_pilot_program(
    program_data: PilotProgramCreate,
    db: Session = Depends(get_db)
):
    """Create a new pilot program."""
    
    program = PilotProgram(
        name=program_data.name,
        version=program_data.version,
        description=program_data.description,
        max_participants=program_data.max_participants,
        target_practice_areas=program_data.target_practice_areas,
        target_firm_sizes=program_data.target_firm_sizes,
        geographic_coverage=program_data.geographic_coverage,
        total_budget=program_data.total_budget,
        planned_start_date=datetime.now().date(),
        planned_end_date=datetime.now().date(),  # Would be calculated
    )
    
    db.add(program)
    db.commit()
    db.refresh(program)
    
    return {
        "program_id": program.id,
        "message": "Pilot program created successfully",
        "status": program.status.value,
    }


@router.get("/programs/{program_id}", response_model=Dict)
async def get_pilot_program(
    program_id: UUID,
    db: Session = Depends(get_db)
):
    """Get pilot program details."""
    
    program = db.query(PilotProgram).filter(PilotProgram.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    return {
        "id": program.id,
        "name": program.name,
        "version": program.version,
        "status": program.status.value,
        "current_participants": program.current_participants,
        "max_participants": program.max_participants,
        "completion_percentage": float(program.completion_percentage),
        "created_at": program.created_at,
    }


@router.get("/programs", response_model=List[Dict])
async def list_pilot_programs(
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """List all pilot programs."""
    
    query = db.query(PilotProgram)
    if status:
        query = query.filter(PilotProgram.status == status)
    
    programs = query.all()
    
    return [
        {
            "id": p.id,
            "name": p.name,
            "status": p.status.value,
            "current_participants": p.current_participants,
            "max_participants": p.max_participants,
        }
        for p in programs
    ]


# Participant Management Endpoints
@router.post("/programs/{program_id}/participants/{law_firm_id}/evaluate")
async def evaluate_participant_application(
    program_id: UUID,
    law_firm_id: UUID,
    application_data: ParticipantApplicationData,
    db: Session = Depends(get_db)
):
    """Evaluate law firm application for pilot program."""
    
    from models.law_firm import LawFirm
    
    # Get law firm
    law_firm = db.query(LawFirm).filter(LawFirm.id == law_firm_id).first()
    if not law_firm:
        raise HTTPException(status_code=404, detail="Law firm not found")
    
    # Get program
    program = db.query(PilotProgram).filter(PilotProgram.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    # Evaluate application
    selection_framework = LawFirmSelectionFramework(db)
    evaluation = selection_framework.evaluate_applicant(
        law_firm, 
        application_data.dict()
    )
    
    return {
        "evaluation_id": evaluation.get("evaluation_id"),
        "total_score": evaluation.get("total_score"),
        "qualification_status": evaluation.get("qualification_status"),
        "recommendations": evaluation.get("recommendations"),
        "selection_priority": evaluation.get("selection_priority"),
        "diversity_contributions": evaluation.get("diversity_contributions"),
    }


@router.post("/programs/{program_id}/participants/{law_firm_id}/accept")
async def accept_participant(
    program_id: UUID,
    law_firm_id: UUID,
    db: Session = Depends(get_db)
):
    """Accept law firm as pilot participant."""
    
    # Check if participant already exists
    existing = db.query(PilotParticipant).filter(
        PilotParticipant.program_id == program_id,
        PilotParticipant.law_firm_id == law_firm_id
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Participant already exists")
    
    # Create new participant
    participant = PilotParticipant(
        program_id=program_id,
        law_firm_id=law_firm_id,
        status=ParticipantStatus.ACCEPTED,
        application_date=datetime.now(),
    )
    
    db.add(participant)
    db.commit()
    db.refresh(participant)
    
    # Initiate onboarding
    onboarding_service = PilotOnboardingService(db)
    onboarding_plan = onboarding_service.initiate_onboarding(participant.id)
    
    return {
        "participant_id": participant.id,
        "status": participant.status.value,
        "onboarding_plan": onboarding_plan,
        "message": "Participant accepted and onboarding initiated",
    }


@router.get("/programs/{program_id}/participants")
async def list_participants(
    program_id: UUID,
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """List pilot program participants."""
    
    query = db.query(PilotParticipant).filter(PilotParticipant.program_id == program_id)
    if status:
        query = query.filter(PilotParticipant.status == status)
    
    participants = query.all()
    
    return [
        {
            "id": p.id,
            "law_firm_id": p.law_firm_id,
            "status": p.status.value,
            "satisfaction_score": float(p.satisfaction_score) if p.satisfaction_score else None,
            "compliance_score": float(p.compliance_score) if p.compliance_score else None,
            "onboarding_completed": p.onboarding_completed_date is not None,
        }
        for p in participants
    ]


@router.get("/participants/{participant_id}")
async def get_participant_details(
    participant_id: UUID,
    db: Session = Depends(get_db)
):
    """Get detailed participant information."""
    
    participant = db.query(PilotParticipant).filter(
        PilotParticipant.id == participant_id
    ).first()
    
    if not participant:
        raise HTTPException(status_code=404, detail="Participant not found")
    
    return {
        "id": participant.id,
        "program_id": participant.program_id,
        "law_firm_id": participant.law_firm_id,
        "status": participant.status.value,
        "application_date": participant.application_date,
        "onboarding_completed_date": participant.onboarding_completed_date,
        "satisfaction_score": float(participant.satisfaction_score) if participant.satisfaction_score else None,
        "compliance_score": float(participant.compliance_score) if participant.compliance_score else None,
        "issue_count": participant.issue_count,
        "support_tier": participant.support_tier,
    }


# Testing Framework Endpoints
@router.post("/programs/{program_id}/test-plans")
async def create_test_plan(
    program_id: UUID,
    category: TestCategory,
    db: Session = Depends(get_db)
):
    """Create test plan for pilot program."""
    
    testing_framework = PilotTestingFramework(db)
    test_plan = testing_framework.create_test_plan(program_id, category)
    
    return {
        "test_plan_id": test_plan.id,
        "category": test_plan.category.value,
        "estimated_duration_hours": test_plan.estimated_duration_hours,
        "scenarios_count": len(test_plan.test_scenarios or []),
        "message": "Test plan created successfully",
    }


@router.post("/test-execution")
async def execute_test(
    request: TestExecutionRequest,
    db: Session = Depends(get_db)
):
    """Execute test scenario for participant."""
    
    test_plan = db.query(TestPlan).filter(TestPlan.id == request.test_plan_id).first()
    if not test_plan:
        raise HTTPException(status_code=404, detail="Test plan not found")
    
    participant = db.query(PilotParticipant).filter(
        PilotParticipant.id == request.participant_id
    ).first()
    if not participant:
        raise HTTPException(status_code=404, detail="Participant not found")
    
    testing_framework = PilotTestingFramework(db)
    
    # Execute all scenarios in the test plan
    results = []
    for scenario in test_plan.test_scenarios or []:
        test_result = testing_framework.execute_test_scenario(
            test_plan, participant, scenario, request.test_environment
        )
        results.append({
            "scenario_name": scenario.get("name"),
            "result": test_result.overall_result,
            "success_percentage": float(test_result.success_percentage),
            "issues_found": test_result.issues_found,
        })
    
    return {
        "test_plan_id": test_plan.id,
        "participant_id": participant.id,
        "scenario_results": results,
        "message": "Test execution completed",
    }


@router.get("/test-results/{participant_id}")
async def get_test_results(
    participant_id: UUID,
    category: Optional[TestCategory] = Query(None),
    db: Session = Depends(get_db)
):
    """Get test results for participant."""
    
    query = db.query(TestResult).join(TestPlan).filter(
        TestResult.participant_id == participant_id
    )
    if category:
        query = query.filter(TestPlan.category == category)
    
    results = query.all()
    
    return [
        {
            "id": r.id,
            "test_date": r.test_date,
            "category": r.test_plan.category.value,
            "overall_result": r.overall_result,
            "success_percentage": float(r.success_percentage),
            "issues_found": r.issues_found,
            "compliance_score": float(r.compliance_score) if r.compliance_score else None,
        }
        for r in results
    ]


# Compliance Validation Endpoints
@router.post("/compliance/validate")
async def validate_compliance(
    request: ComplianceValidationRequest,
    db: Session = Depends(get_db)
):
    """Perform compliance validation."""
    
    compliance_validator = LegalComplianceValidator(db)
    
    if request.participant_id:
        # Participant-specific validation
        participant = db.query(PilotParticipant).filter(
            PilotParticipant.id == request.participant_id
        ).first()
        if not participant:
            raise HTTPException(status_code=404, detail="Participant not found")
        
        # Get law firm for validation
        from models.law_firm import LawFirm
        law_firm = db.query(LawFirm).filter(LawFirm.id == participant.law_firm_id).first()
        
        validation_result = compliance_validator.validate_platform_compliance(
            law_firm, request.state_jurisdiction
        )
    else:
        # Program-level validation
        validation_result = {
            "validation_type": "program_level",
            "compliance_area": request.compliance_area,
            "state": request.state_jurisdiction,
            "validation_date": datetime.now(),
            "overall_score": 85,  # Simulated
        }
    
    return validation_result


@router.get("/compliance/validations/{program_id}")
async def get_compliance_validations(
    program_id: UUID,
    participant_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db)
):
    """Get compliance validations for program or participant."""
    
    query = db.query(ComplianceValidation).filter(
        ComplianceValidation.program_id == program_id
    )
    if participant_id:
        query = query.filter(ComplianceValidation.participant_id == participant_id)
    
    validations = query.all()
    
    return [
        {
            "id": v.id,
            "compliance_area": v.compliance_area.value,
            "state_jurisdiction": v.state_jurisdiction,
            "validation_date": v.validation_date,
            "compliance_status": v.compliance_status,
            "compliance_score": float(v.compliance_score) if v.compliance_score else None,
            "violations_found": v.violations_found,
        }
        for v in validations
    ]


# Risk Management Endpoints
@router.post("/programs/{program_id}/risk-assessment")
async def conduct_risk_assessment(
    program_id: UUID,
    participant_id: Optional[UUID] = Query(None),
    db: Session = Depends(get_db)
):
    """Conduct comprehensive risk assessment."""
    
    risk_manager = PilotRiskManager(db)
    assessment = risk_manager.conduct_comprehensive_risk_assessment(
        program_id, participant_id
    )
    
    return {
        "assessment_id": assessment["assessment_id"],
        "overall_risk_level": assessment["overall_risk_level"].value,
        "risk_scores": {
            category: {
                "score": scores["category_risk_score"],
                "level": scores["highest_risk_level"].value,
                "critical_risks": scores["critical_risks"],
            }
            for category, scores in assessment["risk_scores"].items()
        },
        "action_items": assessment["action_items"],
        "insurance_recommendations": assessment["insurance_recommendations"],
    }


@router.get("/programs/{program_id}/risk-dashboard")
async def get_risk_dashboard(
    program_id: UUID,
    db: Session = Depends(get_db)
):
    """Get risk management dashboard."""
    
    risk_manager = PilotRiskManager(db)
    dashboard = risk_manager.generate_risk_dashboard(program_id)
    
    return dashboard


# Monitoring and Reporting Endpoints
@router.get("/programs/{program_id}/metrics")
async def get_pilot_metrics(
    program_id: UUID,
    db: Session = Depends(get_db)
):
    """Get real-time pilot program metrics."""
    
    testing_framework = PilotTestingFramework(db)
    metrics = testing_framework.monitor_pilot_metrics(program_id)
    
    return metrics


@router.get("/programs/{program_id}/success-report")
async def get_success_report(
    program_id: UUID,
    db: Session = Depends(get_db)
):
    """Generate comprehensive success metrics report."""
    
    testing_framework = PilotTestingFramework(db)
    report = testing_framework.generate_success_report(program_id)
    
    return report


@router.get("/programs/{program_id}/onboarding-report")
async def get_onboarding_report(
    program_id: UUID,
    db: Session = Depends(get_db)
):
    """Get onboarding success report."""
    
    onboarding_service = PilotOnboardingService(db)
    report = onboarding_service.generate_onboarding_report(program_id)
    
    return report


# Support and Operations Endpoints
@router.post("/participants/{participant_id}/support")
async def create_support_request(
    participant_id: UUID,
    support_request: Dict,
    db: Session = Depends(get_db)
):
    """Create support request for participant."""
    
    onboarding_service = PilotOnboardingService(db)
    response = onboarding_service.provide_ongoing_support(participant_id, support_request)
    
    return response


@router.get("/participants/{participant_id}/onboarding-progress")
async def get_onboarding_progress(
    participant_id: UUID,
    db: Session = Depends(get_db)
):
    """Get onboarding progress for participant."""
    
    onboarding_service = PilotOnboardingService(db)
    progress = onboarding_service.track_onboarding_progress(participant_id)
    
    return progress


@router.post("/participants/{participant_id}/insurance/validate")
async def validate_insurance(
    participant_id: UUID,
    db: Session = Depends(get_db)
):
    """Validate participant's insurance coverage."""
    
    risk_manager = PilotRiskManager(db)
    validation = risk_manager.validate_insurance_coverage(participant_id)
    
    return validation


# Administrative Endpoints
@router.get("/programs/{program_id}/dashboard")
async def get_program_dashboard(
    program_id: UUID,
    db: Session = Depends(get_db)
):
    """Get comprehensive program dashboard."""
    
    program = db.query(PilotProgram).filter(PilotProgram.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    
    # Get summary statistics
    participants = db.query(PilotParticipant).filter(
        PilotParticipant.program_id == program_id
    ).all()
    
    active_participants = len([p for p in participants if p.status == ParticipantStatus.ACTIVE])
    completed_onboarding = len([p for p in participants if p.onboarding_completed_date])
    
    # Get recent test results
    recent_tests = db.query(TestResult).join(PilotParticipant).filter(
        PilotParticipant.program_id == program_id
    ).order_by(TestResult.test_date.desc()).limit(10).all()
    
    return {
        "program_info": {
            "id": program.id,
            "name": program.name,
            "status": program.status.value,
            "completion_percentage": float(program.completion_percentage),
        },
        "participant_summary": {
            "total": len(participants),
            "active": active_participants,
            "onboarding_completed": completed_onboarding,
            "completion_rate": (completed_onboarding / len(participants) * 100) if participants else 0,
        },
        "recent_activity": [
            {
                "type": "test_result",
                "participant_id": r.participant_id,
                "date": r.test_date,
                "result": r.overall_result,
                "category": r.test_plan.category.value,
            }
            for r in recent_tests
        ],
    }