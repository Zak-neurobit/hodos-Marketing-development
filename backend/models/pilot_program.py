"""Pilot Program Models for HODOS Law Firm Validation Program.

Comprehensive pilot program management system for validating HODOS platform capabilities 
with real law firm clients while maintaining legal compliance and risk management.
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    DECIMAL,
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, ENUM, UUID
from sqlalchemy.orm import relationship, validates

from core.database import Base


class PilotStatus(str, Enum):
    """Pilot program status stages."""
    PLANNED = "planned"
    RECRUITING = "recruiting"
    ONBOARDING = "onboarding" 
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    TERMINATED = "terminated"


class ParticipantStatus(str, Enum):
    """Law firm participant status in pilot program."""
    APPLIED = "applied"
    SCREENING = "screening"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    ONBOARDING = "onboarding"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    COMPLETED = "completed"
    WITHDRAWN = "withdrawn"


class TestCategory(str, Enum):
    """Categories of testing performed in pilot."""
    PLATFORM_FUNCTIONALITY = "platform_functionality"
    LEGAL_COMPLIANCE = "legal_compliance"
    MARKETING_EFFECTIVENESS = "marketing_effectiveness"
    USER_EXPERIENCE = "user_experience"
    DATA_SECURITY = "data_security"
    ATTORNEY_CLIENT_PRIVILEGE = "attorney_client_privilege"
    STATE_REGULATIONS = "state_regulations"
    PERFORMANCE = "performance"


class ComplianceArea(str, Enum):
    """Legal compliance areas for validation."""
    ATTORNEY_ADVERTISING = "attorney_advertising"
    CLIENT_CONFIDENTIALITY = "client_confidentiality"
    CONFLICT_OF_INTEREST = "conflict_of_interest"
    PROFESSIONAL_LIABILITY = "professional_liability"
    DATA_PROTECTION = "data_protection"
    UNAUTHORIZED_PRACTICE = "unauthorized_practice"
    FEE_ARRANGEMENTS = "fee_arrangements"
    SOLICITATION_RULES = "solicitation_rules"


class RiskLevel(str, Enum):
    """Risk assessment levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SeverityLevel(str, Enum):
    """Issue severity classification."""
    INFORMATIONAL = "informational"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# Core Pilot Program Models
class PilotProgram(Base):
    """Main pilot program configuration and management."""
    
    __tablename__ = "pilot_programs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Program identification
    name = Column(String(255), nullable=False)
    version = Column(String(50), nullable=False)  # v1.0, v2.1, etc.
    description = Column(Text)
    
    # Program timeline
    planned_start_date = Column(Date, nullable=False)
    planned_end_date = Column(Date, nullable=False)
    actual_start_date = Column(Date)
    actual_end_date = Column(Date)
    
    # Program configuration
    max_participants = Column(Integer, nullable=False, default=5)
    target_practice_areas = Column(ARRAY(String(100)))
    target_firm_sizes = Column(ARRAY(String(20)))
    geographic_coverage = Column(ARRAY(String(100)))  # States/regions
    
    # Budget and resources
    total_budget = Column(DECIMAL(15, 2))
    allocated_support_hours = Column(Integer)
    dedicated_support_team = Column(JSON)  # Team member details
    
    # Status and progress
    status = Column(ENUM(PilotStatus), nullable=False, default=PilotStatus.PLANNED)
    current_participants = Column(Integer, default=0)
    completion_percentage = Column(DECIMAL(5, 2), default=0)
    
    # Success criteria
    success_metrics = Column(JSON)  # Defined success criteria and thresholds
    target_satisfaction_score = Column(DECIMAL(3, 2), default=4.0)  # Out of 5.0
    target_compliance_score = Column(DECIMAL(5, 2), default=95.0)  # Percentage
    
    # Risk management
    risk_assessment = Column(JSON)
    insurance_policy_number = Column(String(100))
    insurance_coverage_amount = Column(DECIMAL(15, 2))
    
    # Program manager and stakeholders
    program_manager_id = Column(UUID(as_uuid=True))
    legal_counsel_id = Column(UUID(as_uuid=True))
    stakeholders = Column(JSON)  # List of stakeholders and their roles
    
    # Documentation and reporting
    executive_summary = Column(Text)
    final_report_path = Column(String(500))
    lessons_learned = Column(Text)
    recommendations = Column(Text)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    participants = relationship(
        "PilotParticipant", 
        back_populates="program",
        cascade="all, delete-orphan"
    )
    test_plans = relationship(
        "TestPlan",
        back_populates="program", 
        cascade="all, delete-orphan"
    )
    compliance_validations = relationship(
        "ComplianceValidation",
        back_populates="program",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_pilot_programs_status", "status"),
        Index("ix_pilot_programs_dates", "planned_start_date", "planned_end_date"),
        CheckConstraint("max_participants > 0", name="valid_max_participants"),
        CheckConstraint("target_satisfaction_score >= 1.0 AND target_satisfaction_score <= 5.0", name="valid_satisfaction_range"),
    )


class PilotParticipant(Base):
    """Law firm participants in the pilot program."""
    
    __tablename__ = "pilot_participants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    program_id = Column(UUID(as_uuid=True), ForeignKey("pilot_programs.id"), nullable=False)
    law_firm_id = Column(UUID(as_uuid=True), ForeignKey("law_firms.id"), nullable=False)
    
    # Application and selection
    application_date = Column(DateTime, nullable=False, default=func.now())
    selection_score = Column(DECIMAL(5, 2))  # Calculated selection score
    selection_criteria_met = Column(JSON)  # Which criteria were met
    rejection_reason = Column(Text)
    
    # Participant details
    primary_contact_id = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    secondary_contact_id = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    technical_contact_id = Column(UUID(as_uuid=True), ForeignKey("firm_users.id"))
    
    # Status and timeline
    status = Column(ENUM(ParticipantStatus), nullable=False, default=ParticipantStatus.APPLIED)
    onboarding_completed_date = Column(Date)
    pilot_start_date = Column(Date)
    pilot_end_date = Column(Date)
    
    # Agreements and compliance
    participation_agreement_signed = Column(Boolean, default=False)
    liability_waiver_signed = Column(Boolean, default=False)
    confidentiality_agreement_signed = Column(Boolean, default=False)
    insurance_verification_completed = Column(Boolean, default=False)
    
    # Categorization for diversity
    geographic_region = Column(String(100))
    firm_size_category = Column(String(20))
    primary_practice_area = Column(String(100))
    years_in_practice = Column(Integer)
    current_marketing_spend = Column(DECIMAL(12, 2))
    
    # Support and engagement
    assigned_support_specialist = Column(String(255))
    support_tier = Column(String(20), default="standard")  # basic, standard, premium
    training_completed = Column(Boolean, default=False)
    training_completion_date = Column(Date)
    
    # Performance tracking
    platform_usage_score = Column(DECIMAL(5, 2))  # 0-10 scale
    satisfaction_score = Column(DECIMAL(3, 2))  # 1-5 scale
    compliance_score = Column(DECIMAL(5, 2))  # Percentage
    issue_count = Column(Integer, default=0)
    critical_issue_count = Column(Integer, default=0)
    
    # Financial tracking
    marketing_budget_allocated = Column(DECIMAL(12, 2))
    marketing_spend_actual = Column(DECIMAL(12, 2))
    roi_achieved = Column(DECIMAL(8, 2))  # Return on investment
    
    # Feedback and evaluation
    mid_pilot_feedback = Column(Text)
    final_evaluation = Column(Text)
    would_recommend = Column(Boolean)
    continuation_interest = Column(Boolean)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    program = relationship("PilotProgram", back_populates="participants")
    law_firm = relationship("LawFirm")
    primary_contact = relationship("FirmUser", foreign_keys=[primary_contact_id])
    secondary_contact = relationship("FirmUser", foreign_keys=[secondary_contact_id])
    technical_contact = relationship("FirmUser", foreign_keys=[technical_contact_id])
    
    test_results = relationship(
        "TestResult",
        back_populates="participant",
        cascade="all, delete-orphan"
    )
    issues = relationship(
        "PilotIssue", 
        back_populates="participant",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_pilot_participants_program_status", "program_id", "status"),
        Index("ix_pilot_participants_law_firm", "law_firm_id"),
        Index("ix_pilot_participants_practice_area", "primary_practice_area"),
        UniqueConstraint("program_id", "law_firm_id", name="unique_program_participant"),
    )


class SelectionCriteria(Base):
    """Selection criteria and scoring matrix for pilot participants."""
    
    __tablename__ = "selection_criteria"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    program_id = Column(UUID(as_uuid=True), ForeignKey("pilot_programs.id"), nullable=False)
    
    # Criteria definition
    category = Column(String(100), nullable=False)  # Diversity, Size, Technology, etc.
    criterion_name = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Scoring
    weight = Column(DECIMAL(3, 2), nullable=False)  # Weighting factor (0.1-1.0)
    max_score = Column(Integer, nullable=False, default=10)
    scoring_rubric = Column(JSON)  # Detailed scoring criteria
    
    # Requirements
    is_required = Column(Boolean, default=False)  # Must meet to participate
    minimum_score = Column(DECIMAL(5, 2))  # Minimum score if not required
    
    # Diversity targets
    target_count = Column(Integer)  # How many participants should meet this
    priority_level = Column(Integer, default=3)  # 1-5 priority scale
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("ix_selection_criteria_program", "program_id"),
        Index("ix_selection_criteria_category", "category"),
        CheckConstraint("weight > 0 AND weight <= 1.0", name="valid_weight"),
        CheckConstraint("max_score > 0", name="valid_max_score"),
    )


class TestPlan(Base):
    """Comprehensive testing framework for pilot validation."""
    
    __tablename__ = "test_plans"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    program_id = Column(UUID(as_uuid=True), ForeignKey("pilot_programs.id"), nullable=False)
    
    # Test plan identification
    name = Column(String(255), nullable=False)
    version = Column(String(20), nullable=False, default="1.0")
    category = Column(ENUM(TestCategory), nullable=False)
    
    # Test details
    description = Column(Text)
    objectives = Column(JSON)  # List of specific objectives
    success_criteria = Column(JSON)  # Measurable success criteria
    test_scenarios = Column(JSON)  # Detailed test scenarios
    
    # Execution parameters
    estimated_duration_hours = Column(Integer)
    required_participants = Column(Integer, default=1)
    prerequisites = Column(JSON)  # Requirements before test execution
    
    # Risk and compliance
    risk_level = Column(ENUM(RiskLevel), nullable=False, default=RiskLevel.MEDIUM)
    compliance_areas = Column(ARRAY(ENUM(ComplianceArea)))
    regulatory_requirements = Column(JSON)  # Specific regulations tested
    
    # Test resources
    required_data = Column(JSON)  # Test data requirements
    required_tools = Column(JSON)  # Tools and software needed
    support_resources = Column(JSON)  # Documentation, training materials
    
    # Scheduling
    planned_start_date = Column(Date)
    planned_completion_date = Column(Date)
    is_continuous = Column(Boolean, default=False)  # Ongoing monitoring vs point-in-time
    
    # Approval and authorization
    approved_by = Column(String(255))
    approval_date = Column(Date)
    legal_review_required = Column(Boolean, default=False)
    legal_review_completed = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships  
    program = relationship("PilotProgram", back_populates="test_plans")
    test_results = relationship(
        "TestResult",
        back_populates="test_plan",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("ix_test_plans_program_category", "program_id", "category"),
        Index("ix_test_plans_dates", "planned_start_date", "planned_completion_date"),
        Index("ix_test_plans_risk_level", "risk_level"),
    )


class TestResult(Base):
    """Results from pilot testing execution."""
    
    __tablename__ = "test_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    test_plan_id = Column(UUID(as_uuid=True), ForeignKey("test_plans.id"), nullable=False)
    participant_id = Column(UUID(as_uuid=True), ForeignKey("pilot_participants.id"), nullable=False)
    
    # Test execution details
    test_date = Column(Date, nullable=False)
    test_duration_minutes = Column(Integer)
    tester_name = Column(String(255))
    test_environment = Column(String(100))  # production, staging, sandbox
    
    # Results
    overall_result = Column(String(20), nullable=False)  # PASS, FAIL, PARTIAL, BLOCKED
    success_percentage = Column(DECIMAL(5, 2))  # Percentage of criteria met
    scenario_results = Column(JSON)  # Detailed results for each scenario
    
    # Metrics captured
    performance_metrics = Column(JSON)  # Response times, throughput, etc.
    user_satisfaction_score = Column(DECIMAL(3, 2))  # 1-5 scale
    ease_of_use_score = Column(DECIMAL(3, 2))  # 1-5 scale
    
    # Issues identified
    issues_found = Column(Integer, default=0)
    critical_issues = Column(Integer, default=0)
    medium_issues = Column(Integer, default=0)  
    low_issues = Column(Integer, default=0)
    
    # Compliance validation
    compliance_score = Column(DECIMAL(5, 2))  # Percentage compliance
    regulatory_violations = Column(JSON)  # Any violations found
    recommendations = Column(Text)
    
    # Documentation
    test_notes = Column(Text)
    evidence_files = Column(ARRAY(String(500)))  # Paths to supporting files
    screenshots = Column(ARRAY(String(500)))  # Screenshot paths
    
    # Follow-up actions
    requires_retest = Column(Boolean, default=False)
    retest_reason = Column(Text)
    escalation_required = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    test_plan = relationship("TestPlan", back_populates="test_results")
    participant = relationship("PilotParticipant", back_populates="test_results")
    
    __table_args__ = (
        Index("ix_test_results_test_plan", "test_plan_id"),
        Index("ix_test_results_participant", "participant_id"),
        Index("ix_test_results_date", "test_date"),
        Index("ix_test_results_overall_result", "overall_result"),
    )


class ComplianceValidation(Base):
    """Legal compliance validation tracking for pilot program."""
    
    __tablename__ = "compliance_validations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    program_id = Column(UUID(as_uuid=True), ForeignKey("pilot_programs.id"), nullable=False)
    participant_id = Column(UUID(as_uuid=True), ForeignKey("pilot_participants.id"))
    
    # Validation details
    compliance_area = Column(ENUM(ComplianceArea), nullable=False)
    state_jurisdiction = Column(String(2))  # State code
    validation_date = Column(Date, nullable=False)
    validator_name = Column(String(255), nullable=False)  # Legal expert
    validator_credentials = Column(Text)
    
    # Validation scope
    description = Column(Text, nullable=False)
    regulations_reviewed = Column(JSON)  # Specific rules/regulations
    test_scenarios = Column(JSON)  # Scenarios tested for compliance
    
    # Results
    compliance_status = Column(String(20), nullable=False)  # COMPLIANT, NON_COMPLIANT, PARTIAL, NEEDS_REVIEW
    compliance_score = Column(DECIMAL(5, 2))  # Percentage score
    violations_found = Column(Integer, default=0)
    
    # Detailed findings
    compliant_areas = Column(JSON)  # Areas that passed
    violation_details = Column(JSON)  # Specific violations found
    risk_assessment = Column(JSON)  # Risk analysis for each violation
    
    # Recommendations
    corrective_actions = Column(JSON)  # Required fixes
    recommendations = Column(Text)
    timeline_for_corrections = Column(Integer)  # Days to fix issues
    
    # Documentation
    legal_analysis = Column(Text)
    supporting_documentation = Column(ARRAY(String(500)))
    expert_opinion = Column(Text)
    
    # Follow-up
    requires_revalidation = Column(Boolean, default=False)
    revalidation_date = Column(Date)
    escalation_required = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    program = relationship("PilotProgram", back_populates="compliance_validations")
    
    __table_args__ = (
        Index("ix_compliance_validations_program", "program_id"),
        Index("ix_compliance_validations_area_state", "compliance_area", "state_jurisdiction"),
        Index("ix_compliance_validations_status", "compliance_status"),
        Index("ix_compliance_validations_date", "validation_date"),
    )


class PilotIssue(Base):
    """Issue tracking and resolution for pilot program."""
    
    __tablename__ = "pilot_issues"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    participant_id = Column(UUID(as_uuid=True), ForeignKey("pilot_participants.id"), nullable=False)
    test_result_id = Column(UUID(as_uuid=True), ForeignKey("test_results.id"))
    
    # Issue identification
    issue_number = Column(String(50), nullable=False)  # Unique tracking number
    title = Column(String(255), nullable=False)
    category = Column(ENUM(TestCategory), nullable=False)
    severity = Column(ENUM(SeverityLevel), nullable=False, default=SeverityLevel.MEDIUM)
    
    # Issue details
    description = Column(Text, nullable=False)
    steps_to_reproduce = Column(Text)
    expected_behavior = Column(Text)
    actual_behavior = Column(Text)
    
    # Impact assessment
    business_impact = Column(Text)
    affected_functionality = Column(JSON)  # List of affected features
    user_impact_level = Column(String(20))  # LOW, MEDIUM, HIGH
    
    # Legal/compliance implications
    compliance_risk = Column(ENUM(RiskLevel))
    legal_implications = Column(Text)
    regulatory_impact = Column(Text)
    requires_legal_review = Column(Boolean, default=False)
    
    # Technical details
    environment = Column(String(100))
    browser_version = Column(String(100))
    device_information = Column(JSON)
    error_logs = Column(Text)
    
    # Assignment and tracking
    assigned_to = Column(String(255))
    assigned_team = Column(String(100))  # DEV, QA, LEGAL, SUPPORT
    priority = Column(Integer, default=3)  # 1-5 scale
    
    # Status tracking
    status = Column(String(20), nullable=False, default="OPEN")  # OPEN, IN_PROGRESS, RESOLVED, CLOSED
    resolution = Column(Text)
    resolution_date = Column(Date)
    
    # Timeline
    discovered_date = Column(Date, nullable=False, default=func.current_date())
    target_resolution_date = Column(Date)
    escalated_date = Column(Date)
    
    # Documentation
    supporting_files = Column(ARRAY(String(500)))
    screenshots = Column(ARRAY(String(500)))
    workaround_available = Column(Boolean, default=False)
    workaround_description = Column(Text)
    
    # Communication tracking
    client_notified = Column(Boolean, default=False)
    client_notification_date = Column(Date)
    communication_log = Column(JSON)  # History of communications
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    participant = relationship("PilotParticipant", back_populates="issues")
    test_result = relationship("TestResult")
    
    __table_args__ = (
        Index("ix_pilot_issues_participant", "participant_id"),
        Index("ix_pilot_issues_severity_status", "severity", "status"),
        Index("ix_pilot_issues_category", "category"),
        Index("ix_pilot_issues_priority", "priority", "discovered_date"),
        UniqueConstraint("issue_number", name="unique_issue_number"),
    )


class SupportInteraction(Base):
    """Customer support interactions during pilot program."""
    
    __tablename__ = "support_interactions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    participant_id = Column(UUID(as_uuid=True), ForeignKey("pilot_participants.id"), nullable=False)
    
    # Interaction details
    ticket_number = Column(String(50), nullable=False)
    interaction_type = Column(String(50), nullable=False)  # EMAIL, PHONE, CHAT, MEETING
    subject = Column(String(255), nullable=False)
    
    # Participants
    client_contact = Column(String(255))  # Who from law firm
    support_agent = Column(String(255), nullable=False)
    escalated_to = Column(String(255))
    
    # Content
    description = Column(Text, nullable=False)
    resolution_provided = Column(Text)
    follow_up_required = Column(Boolean, default=False)
    
    # Categorization
    category = Column(String(100))  # TECHNICAL, BILLING, TRAINING, etc.
    subcategory = Column(String(100))
    priority = Column(String(20), default="MEDIUM")  # LOW, MEDIUM, HIGH, URGENT
    
    # Timeline
    initiated_date = Column(DateTime, nullable=False, default=func.now())
    first_response_time = Column(Integer)  # Minutes to first response
    resolution_time = Column(Integer)  # Minutes to resolution
    closed_date = Column(DateTime)
    
    # Satisfaction
    client_satisfaction_score = Column(DECIMAL(3, 2))  # 1-5 scale
    feedback = Column(Text)
    would_recommend_support = Column(Boolean)
    
    # Internal tracking
    internal_notes = Column(Text)
    knowledge_base_article = Column(String(500))  # Link to KB article
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    participant = relationship("PilotParticipant")
    
    __table_args__ = (
        Index("ix_support_interactions_participant", "participant_id"),
        Index("ix_support_interactions_category", "category", "initiated_date"),
        Index("ix_support_interactions_priority", "priority", "initiated_date"),
        UniqueConstraint("ticket_number", name="unique_ticket_number"),
    )


class RiskAssessment(Base):
    """Risk assessment and management for pilot program."""
    
    __tablename__ = "risk_assessments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    program_id = Column(UUID(as_uuid=True), ForeignKey("pilot_programs.id"), nullable=False)
    participant_id = Column(UUID(as_uuid=True), ForeignKey("pilot_participants.id"))
    
    # Risk identification
    risk_category = Column(String(100), nullable=False)  # LEGAL, TECHNICAL, FINANCIAL, etc.
    risk_title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Risk assessment
    probability = Column(ENUM(RiskLevel), nullable=False)  # Likelihood of occurrence
    impact = Column(ENUM(RiskLevel), nullable=False)  # Impact if it occurs
    overall_risk_score = Column(DECIMAL(3, 2))  # Calculated risk score
    
    # Risk details
    potential_consequences = Column(Text)
    triggers = Column(JSON)  # What could trigger this risk
    early_warning_signs = Column(JSON)  # Indicators to watch for
    
    # Mitigation strategies
    prevention_measures = Column(JSON)  # How to prevent the risk
    mitigation_plan = Column(Text)  # What to do if it occurs
    contingency_plan = Column(Text)  # Backup plan
    
    # Responsible parties
    risk_owner = Column(String(255), nullable=False)  # Who manages this risk
    escalation_contact = Column(String(255))  # Who to escalate to
    
    # Monitoring
    monitoring_frequency = Column(String(50))  # DAILY, WEEKLY, MONTHLY
    last_reviewed_date = Column(Date)
    next_review_date = Column(Date)
    
    # Status
    status = Column(String(20), default="ACTIVE")  # ACTIVE, MITIGATED, CLOSED, REALIZED
    resolution_notes = Column(Text)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index("ix_risk_assessments_program", "program_id"),
        Index("ix_risk_assessments_category_level", "risk_category", "overall_risk_score"),
        Index("ix_risk_assessments_status", "status"),
    )


# Performance monitoring indexes
def create_pilot_performance_indexes(bind):
    """Create additional performance indexes for pilot program."""
    indexes = [
        # Multi-column indexes for common queries
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pilot_participants_performance ON pilot_participants (program_id, status, satisfaction_score DESC)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_test_results_performance ON test_results (test_plan_id, overall_result, test_date DESC)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pilot_issues_tracking ON pilot_issues (participant_id, severity, status, discovered_date DESC)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_compliance_validation_tracking ON compliance_validations (program_id, compliance_area, compliance_status)",
        # Full-text search indexes
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pilot_issues_search ON pilot_issues USING gin(to_tsvector('english', title || ' ' || description))",
        # Dashboard performance indexes  
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pilot_dashboard ON pilot_participants (program_id, status) INCLUDE (satisfaction_score, compliance_score, issue_count)",
        "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_support_metrics ON support_interactions (participant_id, initiated_date DESC) INCLUDE (client_satisfaction_score, resolution_time)",
    ]
    
    for index_sql in indexes:
        try:
            bind.execute(index_sql)
        except Exception as e:
            print(f"Warning: Could not create pilot index: {e}")